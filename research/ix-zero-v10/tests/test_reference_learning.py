import tempfile
import unittest
from pathlib import Path
from copy import deepcopy
from ix_zero.adaptive import canonical, Authority, sign_measurements
from ix_zero.reference_learning import ReferenceEpisode, ReferenceExperience, term
from ix_zero.reference_workspace import ReferenceWorkspace

KEYS={'a':b'a'*32,'b':b'b'*32}
AUTH=Authority({k:(v,[k]) for k,v in KEYS.items()})
ARG=('arg',)


def signed(scope,rows):return [sign_measurements(k,v,scope,rows) for k,v in KEYS.items()]


def packet():
    docs={'a':{'concept':'total','expression':('add',('call','base',ARG),('const',3)),'explanation':'Combine base with three.'},
          'b':{'concept':'base','expression':('mul',ARG,('const',2)),'explanation':'Double the input.'},
          'c':{'concept':'base','expression':('mul',ARG,('const',5)),'explanation':'Alternative explanation.'},
          'd':{'concept':'unrelated','expression':ARG,'explanation':'Unrelated.'}}
    catalog=[{'id':k,'concept':v['concept'],'kind':'manual' if k=='b' else 'brief','bytes':len(canonical(v))} for k,v in docs.items()]
    return docs,catalog


class ReferenceTests(unittest.TestCase):
    def episode(self,**kwargs):
        docs,catalog=packet();return docs,ReferenceEpisode('test','total',catalog,list(range(6)),**kwargs)
    def acquire(self):
        docs,e=self.episode();r=e.tick(docs.__getitem__,lambda _,x:2*x+3,byte_budget=1000,queries=6,work=1000)
        self.assertEqual(r['status'],'candidate');return e
    def test_dependency_retrieval_and_application(self):
        e=self.acquire();self.assertNotIn('d',e.attempted);self.assertIsNone(e.predict(40));scope=e.freeze()
        self.assertTrue(e.audit(AUTH,signed(scope,[(x,2*x+3) for x in range(10,15)]))['promoted'])
        self.assertEqual(e.predict(40),83);self.assertEqual(set(e.report()['notebook']['definitions']),{'total','base'})
        self.assertFalse(e.challenge(40,99)['retained']);self.assertIsNone(e.predict(41))
    def test_reject_wrong_audit_and_overlap(self):
        e=self.acquire();scope=e.freeze()
        with self.assertRaises(ValueError):e.audit(AUTH,signed(scope,[(x,2*x+3) for x in range(5)]))
        self.assertFalse(e.audit(AUTH,signed(scope,[(x,9) for x in range(10,15)]))['promoted']);self.assertIsNone(e.predict(40));self.assertFalse(set(e.rows)&e.audit_inputs)
    def test_malformed_cycle_and_denial(self):
        for t in [('eval','bad'),('arg',3),('call','a'),('const',{'bad':1})]:
            with self.assertRaises(ValueError):term(t)
        docs,e=self.episode();docs['a']['expression']=('call','total',ARG);r=e.tick(docs.__getitem__,lambda *_:self.fail('cycle used'),byte_budget=1000,queries=6,work=1000);self.assertEqual(r['status'],'no_supported_explanation')
    def test_budget_and_invalid_doc(self):
        docs,e=self.episode();r=e.tick(docs.__getitem__,lambda *_:0,byte_budget=1,queries=1,work=1);self.assertEqual(r['bytes'],0);self.assertFalse(e.attempted)
        docs['a']['concept']='wrong';r=e.tick(docs.__getitem__,lambda *_:0,byte_budget=1000,queries=1,work=1);self.assertIn('a',e.attempted);self.assertFalse(e.cards)
    def test_policy_uses_checked_experience_only(self):
        m=ReferenceExperience()
        with self.assertRaises(ValueError):m.freeze()
        for i in range(6):
            e=self.acquire();e.key=str(i);scope=e.freeze();e.audit(AUTH,signed(scope,[(x,2*x+3) for x in range(10,15)]));m.record(e)
        self.assertGreater(m.freeze()['policy']['manual'],500)
        with self.assertRaises(ValueError):m.record(e)
    def test_workspace_replay(self):
        docs,catalog=packet()
        def observe(kind,x):return docs[x['id']] if kind=='reference_read' else 2*x['input']+3
        w=ReferenceWorkspace(observe,AUTH)
        w.execute({'command':'reference_register','key':'test','target':'total','catalog':catalog,'pool':list(range(6))})
        r=w.execute({'command':'initiative_tick','grant':{'allow_reference_inquiry':True,'byte_budget':1000,'queries':6,'work':1000}});self.assertEqual(r['result']['status'],'candidate')
        scope=w.execute({'command':'reference_freeze','key':'test'});w.execute({'command':'reference_audit','key':'test','receipts':signed(scope,[(x,2*x+3) for x in range(10,15)])})
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'checkpoint';head=w.save(p);v=ReferenceWorkspace.load(p,lambda *_:self.fail('live replay'),AUTH,expected_head=head);self.assertEqual(v.execute({'command':'reference_predict','key':'test','input':30})['prediction'],63)
    def test_packet_authorization(self):
        docs,e=self.episode()
        with self.assertRaises(ValueError):e.supply(['unknown'],docs.__getitem__,byte_budget=1000)
        r=e.supply(['a','b'],docs.__getitem__,byte_budget=1000);self.assertEqual(set(r['retrieved']),{'a','b'});self.assertEqual(e.tick(docs.__getitem__,lambda _,x:2*x+3,byte_budget=1,queries=6,work=1000)['status'],'candidate')

if __name__=='__main__':unittest.main()

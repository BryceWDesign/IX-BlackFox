import json
import tempfile
from pathlib import Path
import unittest
from ix_zero.adaptive import Authority, Episode, Meter, sign_measurements, synthesize, digest
from ix_zero.adaptive_workspace import AdaptiveWorkspace
from ix_zero.structural import evaluate

KEYS={'a':b'a'*32,'b':b'b'*32,'alias':b'c'*32}
ROOTS={'a':['root-a'],'b':['root-b'],'alias':['root-a']}

def authority():return Authority({k:(v,ROOTS[k]) for k,v in KEYS.items()})
def receipts(scope,rows,names=('a','b')):return [sign_measurements(k,KEYS[k],scope,rows) for k in names]

class AdaptiveTests(unittest.TestCase):
    def test_composed_predicate(self):
        xs=[(-2,0,1),(0,0,3),(-1,2,0),(-3,0,2,-1)]
        f=lambda x:tuple(v for v in x if v!=0)
        e=Episode('filter',[(x,f(x)) for x in xs]);r=e.search(60000,methods=('filter',))
        self.assertLessEqual(r['evaluations'],r['grant']);self.assertTrue(r['candidates'])
        au=[(-5,0,4),(0,0,-8),(9,0,-2,0)]
        scope=e.freeze();self.assertTrue(e.audit(authority(),receipts(scope,[(x,f(x)) for x in au]))['promoted'])
        self.assertEqual(e.predict((0,-12,5,0,2)),(-12,5,2))
        self.assertEqual(e.predict(()),())

    def test_state_transition_discovered(self):
        xs=[(2,3,1),(-1,4,2),(3,-2,5,1),(1,0,-2)]
        f=lambda x:tuple(sum(x[:i+1]) for i in range(len(x)))
        e=Episode('scan',[(x,f(x)) for x in xs]);r=e.search(60000,methods=('scan',))
        self.assertTrue(r['candidates']);self.assertEqual(r['candidates'][0][0],'scan')
        au=[(4,-5),(2,5,6),(-8,4,0,1)]
        self.assertTrue(e.audit(authority(),receipts(e.freeze(),[(x,f(x)) for x in au]))['promoted'])
        self.assertEqual(e.predict((8,-9,2,5,10)),f((8,-9,2,5,10)))

    def test_history_representation_discovered(self):
        f=lambda x:(0,)+x[:-1]
        xs=[(1,5,4),(2,5,4),(3,6,7),(4,6,7)]
        e=Episode('lag',[(x,f(x)) for x in xs]);r=e.search(120000,methods=('scan',))
        self.assertTrue(r['candidates']);self.assertEqual(r['candidates'][0][0],'history_scan')
        self.assertGreater(r['diagnostics'][0]['detail']['inconsistent_or_unsupported_contexts'],0)
        au=[(-5,4,7),(0,-6),(8,-1,2,4)]
        self.assertTrue(e.audit(authority(),receipts(e.freeze(),[(x,f(x)) for x in au]))['promoted'])
        self.assertEqual(e.predict((10,-2,8,4)),(0,10,-2,8))

    def test_conditional_discovered(self):
        xs=[(-1,5),(0,8),(2,6),(-4,3),(7,2),(0,-3)]
        f=lambda x:x[0] if x[0]>0 else x[1]
        e=Episode('conditional',[(x,f(x)) for x in xs]);r=e.search(40000,methods=('expression',))
        self.assertTrue(r['candidates']);self.assertEqual(r['candidates'][0][0],'if')
        au=[(-5,7),(8,0),(0,-9)]
        self.assertTrue(e.audit(authority(),receipts(e.freeze(),[(x,f(x)) for x in au]))['promoted'])
        self.assertEqual(e.predict((-40,10)),10)

    def test_rejected_audit_requires_fresh_development(self):
        e=Episode('revise',[(1,1),(2,2),(3,3)])
        e.search(10000,methods=('expression',));scope=e.freeze()
        bad=[(-1,1),(-2,2),(-3,3)]
        r=e.audit(authority(),receipts(scope,bad));self.assertFalse(r['promoted']);self.assertEqual(r['reason'],'audit_contradiction')
        self.assertIsNone(e.predict(-10));self.assertEqual(e.freeze()['reason'],'fresh_development_evidence_required')
        self.assertRaises(ValueError,e.add,[(-1,1)])
        e.add([(-4,4),(-5,5)]);r=e.search(20000,methods=('expression',))
        self.assertTrue(r['candidates']);new=e.freeze();self.assertNotEqual(new['candidate'],scope['candidate'])
        self.assertTrue(e.audit(authority(),receipts(new,[(-6,6),(-7,7),(8,8)]))['promoted'])
        self.assertEqual(e.predict(-100),100)
        self.assertTrue(any(v['term']==('arg',) for v in e.archive))

    def test_trusted_root_alias_and_forgery(self):
        e=Episode('source',[(1,1),(2,2),(3,3)]);e.search(1000,methods=('expression',))
        au=[(4,4),(5,5),(6,6)];scope=e.freeze()
        bad=e.audit(authority(),receipts(scope,au,('a','alias')))
        self.assertFalse(bad['promoted']);self.assertIn('shared trusted provenance',bad['reason'])
        scope=e.freeze();bad=receipts(scope,au);bad[1]['payload']['rows'][0][1]=999
        self.assertFalse(e.audit(authority(),bad)['promoted'])
        self.assertIsNone(e.predict(4))

    def test_audit_scope_replay_and_overlap(self):
        e=Episode('source',[(1,1),(2,2),(3,3)]);e.search(1000,methods=('expression',))
        scope=e.freeze();au=[(4,4),(5,5),(6,6)];signed=receipts(scope,au)
        self.assertTrue(e.audit(authority(),signed)['promoted'])
        new=e.freeze();self.assertFalse(e.audit(authority(),signed)['promoted'])
        new=e.freeze();self.assertFalse(e.audit(authority(),receipts(new,au))['promoted'])

    def test_partial_component(self):
        e=Episode('partial',[(1,(2,'a')),(2,(3,'b')),(3,(4,'c')),(4,(5,'d'))])
        r=e.search(18000,methods=('factor',));self.assertTrue(any(i==0 for i,t in r['partial']))
        self.assertEqual(e.freeze()['status'],'abstain')
        scope=e.freeze(component=0)
        self.assertTrue(e.audit(authority(),receipts(scope,[(5,6),(6,7),(7,8)]))['promoted'])
        self.assertIsNone(e.predict(10));self.assertEqual(e.predict(10,component=0),11)

    def test_generated_query_does_not_measure(self):
        e=Episode('query',[(1,1),(2,2),(3,3)]);e.search(10000,methods=('expression',))
        n=len(e.observed);q=e.propose(None,1000)
        self.assertFalse(q['observed']);self.assertNotIn(q['input'],e.observed);self.assertEqual(len(e.observed),n)
        self.assertLessEqual(q['generation_attempts']+q['evaluations'],1000)

    def test_workspace_replay_reuse_withdrawal(self):
        w=AdaptiveWorkspace(authority());e=w.execute
        e({'command':'begin','key':'a','train':[(1,2),(2,3),(3,4)]})
        e({'command':'search','key':'a','grant':10000,'methods':['expression']});s=e({'command':'freeze','key':'a'})
        source=e({'command':'audit','key':'a','receipts':receipts(s,[(4,5),(5,6),(6,7)])})['model_id']
        self.assertEqual(e({'command':'predict','model':source,'input':10})['value'],11)
        e({'command':'begin','key':'b','train':[(10,11),(11,12),(12,13)]})
        r=e({'command':'search','key':'b','grant':10000,'methods':['expression']});self.assertEqual(r['candidates'][0],('call',source,('arg',)))
        s=e({'command':'freeze','key':'b'});child=e({'command':'audit','key':'b','receipts':receipts(s,[(20,21),(21,22),(22,23)])})['model_id']
        self.assertIn(source,w.models[child]['dependencies'])
        with tempfile.TemporaryDirectory() as folder:
            p=Path(folder)/'state.json';w.save(p);loaded=AdaptiveWorkspace.load(p,authority())
            self.assertEqual(digest(w.execute({'command':'inventory'})),digest(loaded.execute({'command':'inventory'})))
            obj=json.loads(p.read_bytes());obj['payload']['events'][0]['key']='tamper';p.write_text(json.dumps(obj))
            self.assertRaises(ValueError,AdaptiveWorkspace.load,p,authority())
        r=e({'command':'challenge','model':source,'input':99,'observed':0})
        self.assertEqual(set(r['withdrawn']),{source,child});self.assertIsNone(e({'command':'predict','model':child,'input':1})['value'])
        self.assertRaises(ValueError,e,{'command':'search','key':'b','grant':1000})

    def test_meter_and_interpreter_limits(self):
        meter=Meter(2);self.assertIsNone(meter.run(('arg',),(1,2,3),{}));self.assertEqual(meter.used,0)
        term=('scan',('arg',),('const',0),('add',('get',('arg',),('const',0)),('get',('arg',),('const',1))))
        self.assertIsNone(evaluate(term,(1,2,3),{},fuel=1));self.assertEqual(evaluate(term,(1,2,3),{}),(1,3,6))

if __name__=='__main__':unittest.main()

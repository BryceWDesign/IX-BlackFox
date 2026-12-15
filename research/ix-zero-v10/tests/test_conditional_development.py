import random
import tempfile
import unittest
from pathlib import Path
from copy import deepcopy
from ix_zero import structural as st
from ix_zero.factorized_inquiry import factor_search, FactorizedMemory, fragments, atoms_for
from ix_zero.factorized_workspace import FactorizedWorkspace
from ix_zero.research_agenda import ResearchAgenda
from ix_zero.contextual_bridge import ContextualBridge
from ix_zero.method_learning import MethodMemory, compare, features, select
from ix_zero.transfer_inquiry import InquiryMemory
from ix_zero.predictive_grounding import ResourceStop
from test_development_workspace import AUTH, ground, trace, signed, A, TRANS, OUT, state


def law(x):return x[1]//x[2] if x[0]<0 else x[0]*x[1]

def points(seed,n=74):
    r=random.Random(seed);xs=[]
    while len(xs)<n:
        x=(r.randint(-30,30),r.randint(-30,30),r.randint(2,9))
        if x not in xs:xs.append(x)
    return xs


def context_actions(tokens,h):
    s=state(h);out=[]
    for t in tokens:
        a='p' if (s%2==0)==(t=='foo') else 'q'
        out.append(a);s=TRANS[s][A.index(a)]
    return tuple(out)


def context_demo(x):return trace(context_actions(x[0],x[1])+tuple(x[2]),state(x[1]))


class FactorizedTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.xs=points(880101);cls.memory=FactorizedMemory();m=cls.memory;m.register('law',cls.xs[:30],reuse='factorized')
        for _ in range(6):
            r=m.tick(lambda _,x:law(x),work=180000,queries=12)
            if r['status']=='candidate':break
        if r['status']!='candidate':raise AssertionError(r)
        cls.scope=m.freeze('law');cls.unpromoted=deepcopy(m)
        result=m.audit('law',AUTH,signed(cls.scope,[(x,law(x)) for x in cls.xs[30:50]]))
        if not result['promoted']:raise AssertionError(result)

    def test_learned_conditional_and_fresh_predictions(self):
        self.assertIsNone(self.unpromoted.predict('law',self.xs[-1]));m=self.memory.models['law'];self.assertEqual(m['term'][0],'if')
        self.assertEqual([self.memory.predict('law',x) for x in self.xs[50:]],[law(x) for x in self.xs[50:]])
        self.assertTrue(fragments(m['term'],atoms_for(tuple(self.memory.episodes['law']['rows']))))

    def test_rejected_audit_never_used_to_train(self):
        m=deepcopy(self.unpromoted);r=m.audit('law',AUTH,signed(self.scope,[(x,law(x)+1) for x in self.xs[30:50]]));self.assertFalse(r['promoted']);self.assertIsNone(m.predict('law',self.xs[-1]));self.assertFalse(set(self.xs[30:50])&set(m.episodes['law']['rows']))

    def test_factor_grant_and_legacy_behavior(self):
        r=factor_search({x:law(x) for x in self.xs[:12]},work=1);self.assertLessEqual(r['work'],1);self.assertFalse(r['terms'])
        a=InquiryMemory();b=FactorizedMemory()
        for m in (a,b):m.register('x',self.xs[:30])
        self.assertEqual(a.tick(lambda _,x:law(x),work=1000,queries=4),b.tick(lambda _,x:law(x),work=1000,queries=4))
        with self.assertRaises(ValueError):b.register('y',self.xs[:10],reuse='factorized')

    def test_agenda_constructs_intervention_and_respects_scope(self):
        m=deepcopy(self.memory);a=ResearchAgenda();axes=[[-5,3],[2,8],[2,4]];a.offer(m,'law',axes);measured=[]
        def measure(k,x):
            self.assertEqual(k,'law');self.assertTrue(all(v in axis for v,axis in zip(x,axes)));self.assertNotIn(x,m.episodes[k]['audit_inputs']);measured.append(x);return law(x)
        r=a.investigate(m,measure,work=1000,queries=4);self.assertEqual(r['status'],'supported_contrast');self.assertTrue(r['context_dependent']);self.assertEqual(len(measured),4);self.assertLessEqual(r['work'],1000)
        i=r['field'];x,z,u,v=measured
        self.assertEqual(x[:i]+x[i+1:],z[:i]+z[i+1:]);self.assertEqual(u[:i]+u[i+1:],v[:i]+v[i+1:]);self.assertEqual((x[i],z[i]),(u[i],v[i]))
        with self.assertRaises(ValueError):a.offer(m,'absent',axes)

    def test_agenda_quarantine_and_recheck(self):
        m=deepcopy(self.memory);a=ResearchAgenda();a.offer(m,'law',[[-5,3],[2,8],[2,4]])
        r=a.investigate(m,lambda _,x:law(x)+1,work=1000,queries=4);self.assertEqual(r['status'],'quarantined_contrast');self.assertIsNone(m.predict('law',self.xs[-1]))
        r=a.investigate(m,lambda _,x:law(x),work=1000,queries=4);self.assertEqual(r['status'],'contrast_rechecked');self.assertEqual(m.predict('law',self.xs[-1]),law(self.xs[-1]))
        r=a.investigate(m,lambda _,x:law(x)+1,work=1000,queries=6);self.assertEqual(r['status'],'persistent_contradiction');self.assertIsNone(m.predict('law',self.xs[-1]));self.assertEqual(m.episodes['law']['state'],'developing')

    def test_denied_measurements_do_not_become_evidence(self):
        a=ResearchAgenda();m=deepcopy(self.memory);a.offer(m,'law',[[-5,3],[2,8],[2,4]])
        r=a.investigate(m,lambda *_:(_ for _ in ()).throw(ResourceStop('denied')),work=1000,queries=4);self.assertEqual(r['status'],'measurement_unavailable');self.assertEqual(r['observations'],[None]*4);self.assertEqual(m.predict('law',self.xs[-1]),law(self.xs[-1]))


class ContextTests(unittest.TestCase):
    def make(self):
        def measure(kind,x):
            if kind=='trajectory':return trace(x)
            if kind=='context_demonstration':return context_demo(x)
            raise ValueError('unknown experiment')
        ws=FactorizedWorkspace(measure,AUTH);ground(ws);ws.execute({'command':'context_begin','tokens':['foo','bar']});return ws

    def test_context_acquisition_composition_audit_and_replay(self):
        ws=self.make();r=ws.execute({'command':'context_tick','work':100000,'queries':32});self.assertEqual(r['status'],'candidate');self.assertEqual(r['resolved'],8)
        x=(('foo','bar','foo'),('p',),('q',));self.assertIsNone(ws.execute({'command':'context_compile','input':x})['actions'])
        scope=ws.execute({'command':'context_freeze'});rows=[]
        for h in [(),('p',),('p','p'),('p','p','p'),('q','p')]:
            raw=(('bar','foo','bar'),h,('q',));rows.append((raw,context_demo(raw)))
        self.assertTrue(ws.execute({'command':'context_audit','receipts':signed(scope,rows)})['promoted']);r=ws.execute({'command':'context_compile','input':x});self.assertEqual(r['actions'],context_actions(x[0],x[1]));self.assertEqual(r['predicted_trace'],context_demo(x));self.assertFalse(r['world_verified'])
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'checkpoint.json';head=ws.save(p);other=FactorizedWorkspace.load(p,lambda *_:self.fail('live measurement in replay'),AUTH,expected_head=head);self.assertEqual(other.execute({'command':'context_compile','input':x}),r)
        self.assertFalse(ws.execute({'command':'context_challenge','input':x,'observed':('wrong',)})['retained']);self.assertIsNone(ws.execute({'command':'context_compile','input':x})['actions'])

    def test_context_rejects_invalid_or_stale_source(self):
        ws=self.make();r=ws.execute({'command':'context_tick','work':1,'queries':1});self.assertLessEqual(r['tick_work'],1);self.assertIsNone(ws.execute({'command':'context_compile','input':[['foo'],[],[]]})['actions'])
        ws.grounding.episode.promoted=None;self.assertEqual(ws.execute({'command':'context_inventory'})['status'],'stale_dependency')

    def test_context_conflicting_trajectory(self):
        ws=self.make();r=ws.context.tick(lambda x:('impossible',),work=1000,queries=1);self.assertEqual(r['status'],'representation_conflict');self.assertIsNone(ws.context.compile([['foo'],[],[]])['actions'])


class MethodTests(unittest.TestCase):
    def test_study_partitions_and_actual_search(self):
        rows=[(x,law(x)) for x in points(881101,24)];r=compare(rows,work=120000);self.assertFalse({x for x,_ in r['fit']}&{x for x,_ in r['validation']});self.assertEqual(r['features'],features(dict(r['fit'])))
        for entry in r['reports'].values():
            self.assertLessEqual(entry['work'],120000+len(r['validation']));self.assertEqual(entry['correct']+entry['wrong']+entry['abstain'],len(r['validation']))
        self.assertEqual(select(('split',0,3,'factor','global'),(2,)),'factor')
    def test_cannot_certify_from_insufficient_studies(self):
        m=MethodMemory()
        with self.assertRaises(ValueError):m.construct()
        with self.assertRaises(ValueError):m.confirm()
        m.study('a',[(x,law(x)) for x in points(881102,12)],work=1000)
        with self.assertRaises(ValueError):m.study('a',[(x,law(x)) for x in points(881103,12)],work=1000)

if __name__=='__main__':unittest.main()

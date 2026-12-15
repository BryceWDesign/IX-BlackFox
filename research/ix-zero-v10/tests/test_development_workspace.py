import copy
import random
import tempfile
import unittest
from pathlib import Path
from ix_zero.adaptive import Authority,sign_measurements
from ix_zero.developmental_inquiry import ProbeSpace,AcquisitionMemory,score
from ix_zero.development_workspace import DevelopmentWorkspace
from ix_zero.predictive_grounding import GroundedModel
from ix_zero.semantic_bridge import contingent_plan,evaluate_policy,SemanticBridge
from ix_zero.numeric_bridge import numeric_search,NumericBridge
from ix_zero.adaptive import Meter
from ix_zero import structural as st

KEYS={'one':b'a'*32,'two':b'b'*32}
AUTH=Authority({n:(k,[n]) for n,k in KEYS.items()})
def signed(scope,rows):return [sign_measurements(n,k,scope,rows) for n,k in KEYS.items()]
A=('p','q');TRANS=((1,0),(2,1),(3,0),(0,2));OUT=('a','a','b','b')
def trace(w,start=0):
    s=start;ys=[OUT[s]]
    for a in w:s=TRANS[s][A.index(a)];ys.append(OUT[s])
    return tuple(ys)
def state(w):
    s=0
    for a in w:s=TRANS[s][A.index(a)]
    return s
def demonstrate(x):
    tokens,h=x;lex={'foo':('p',),'bar':('q',),'alias':('p',),'sil':()}
    return trace(tuple(a for t in tokens[::-1] for a in lex[t]),state(h))
def measure(kind,x):
    if kind=='trajectory':return trace(x)
    if kind=='language_demonstration':return demonstrate(x)
    raise ValueError('unexpected measurement')
def ground(ws):
    def call(c,**kw):return ws.execute({'command':'grounding','request':{'command':c,**kw}})
    call('begin',key='opaque',actions=A,seed=3,probes=32)
    result=call('learn',grant={'queries':2500,'actions':50000,'work':500000,'horizon':32})
    assert result['status']=='candidate',result
    e=ws.grounding.episode;scope=call('freeze');r=random.Random(35);rows=[]
    while len(rows)<3:
        w=tuple(r.choice(A) for _ in range(30))
        if w not in e.cache and w not in [x for x,y in rows]:rows.append((w,trace(w)))
    assert call('audit',receipts=signed(scope,rows))['promoted']
    return e

class InquiryTests(unittest.TestCase):
    def test_constructed_policy_distinguishes(self):
        s=ProbeSpace(range(4),{'a':[0,0,1,1],'b':[0,1,0,1],'c':[0,0,0,1]},costs={'a':1,'b':1,'c':5})
        r=s.exact_policy(work=1000);self.assertEqual(r['status'],'constructed');self.assertEqual(r['worst_cost'],2)
        for i in range(4):
            got=s.investigate(lambda q:s.columns[s.probes.index(q)][i],queries=2,cost=2,tree=r['tree']);self.assertEqual(got['survivors'],[i]);self.assertFalse(got['promoted'])
    def test_conflict_and_indistinguishability(self):
        s=ProbeSpace(range(3),{'a':[0,0,1]});self.assertEqual(s.exact_policy(work=20)['status'],'indistinguishable')
        self.assertEqual(s.investigate(lambda q:2,queries=1,cost=1)['status'],'representation_conflict')
        self.assertEqual(s.investigate(lambda q:0,queries=2,cost=2)['status'],'insufficient_discrimination')
    def test_budget(self):
        s=ProbeSpace(range(4),{'a':[0,0,1,1],'b':[0,1,0,1]});self.assertEqual(s.exact_policy(work=1)['status'],'budget')
        self.assertEqual(s.investigate(lambda q:0,queries=0,cost=0)['queries'],0)
    def test_acquisition_constructed_from_prior_partitions(self):
        s=ProbeSpace(range(4),{'a':[0,0,1,1],'b':[0,1,0,1],'c':[0,1,2,3]},costs={'a':1,'b':1,'c':20})
        a=AcquisitionMemory();r=a.develop([s],policy_work=1000,synthesis_work=100000);self.assertEqual(r['status'],'constructed_provisional');self.assertIsNotNone(a.program)
        self.assertGreater(r['development_decisions'],0);self.assertEqual(len(a.program),4)
    def test_grant_validation(self):
        with self.assertRaises(ValueError):ProbeSpace(range(2),{'a':[0]})
        with self.assertRaises(ValueError):ProbeSpace(range(2),{'a':[0,1]},costs={'a':0})
        with self.assertRaises(ValueError):score((100,0,0,0),(1,2,3,4))

class BridgeTests(unittest.TestCase):
    def test_contingent_policy(self):
        # Observe which hidden branch was reached, then take the appropriate action.
        m=GroundedModel(('p','q'),(),(),('x','x','l','r','g','bad'),((2,5),(3,5),(4,5),(5,4),(4,4),(5,5)),0)
        r=contingent_plan(m,[0,1],[4],horizon=2,work=1000);self.assertEqual(r['status'],'model_policy');self.assertEqual(r['horizon'],2)
        self.assertTrue(all(evaluate_policy(m,r['policy'],s,{4},horizon=2) for s in (0,1)))
        self.assertEqual(contingent_plan(m,[0,1],[4],horizon=1,work=1000)['status'],'no_model_policy_within_horizon')
    def test_semantic_inference_replay_and_withdrawal(self):
        ws=DevelopmentWorkspace(measure,AUTH);e=ground(ws)
        ws.execute({'command':'language_begin'});l=ws.language
        demos=[((('foo',),()),demonstrate((('foo',),()))),((('bar',),('p',)),demonstrate((('bar',),('p',)))),((('alias',),('p',)),demonstrate((('alias',),('p',)))),((('sil',),()),demonstrate((('sil',),())))]
        r=ws.execute({'command':'language_fit','demonstrations':demos,'work':30000});self.assertEqual(r['status'],'candidate')
        self.assertIsNone(ws.execute({'command':'language_compile','input':[('foo','bar'),()]})['actions'])
        ws.execute({'command':'advance','grant':{'queries':8,'work':100000,'probe_work':4096}})
        scope=ws.execute({'command':'language_freeze'});audit=[]
        for x in [(('foo','bar','alias'),('p','p')), (('bar','foo','sil'),('q','p')), (('alias','sil','bar'),('p','q','p'))]:
            self.assertNotIn(x,l.rows);audit.append((x,demonstrate(x)))
        self.assertTrue(ws.execute({'command':'language_audit','receipts':signed(scope,audit)})['promoted'])
        x=(('alias','bar','foo','sil'),('p','p','q'));r=ws.execute({'command':'language_compile','input':x});self.assertEqual(r['actions'],('p','q','p'));self.assertEqual(r['predicted_trace'],demonstrate(x))
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'checkpoint.json';h=ws.save(p)
            other=DevelopmentWorkspace.load(p,lambda *_:self.fail('live measurement during replay'),AUTH,expected_head=h)
            self.assertEqual(other.execute({'command':'language_compile','input':x}),r)
            with self.assertRaises(ValueError):DevelopmentWorkspace.load(p,measure,AUTH,expected_head='bad')
        self.assertFalse(ws.execute({'command':'language_challenge','input':x,'observed':('bad',)})['retained']);self.assertIsNone(ws.execute({'command':'language_compile','input':x})['actions'])
    def test_model_dependency_and_unseen_word(self):
        ws=DevelopmentWorkspace(measure,AUTH);e=ground(ws);l=SemanticBridge(e)
        l.fit([((('foo',),('p',)),demonstrate((('foo',),('p',))))],work=10000)
        self.assertEqual(l.compile((('unseen',),()))['status'],'unknown_vocabulary')
        e.promoted=None;self.assertEqual(l.compile((('foo',),()))['status'],'stale_dependency')
    def test_frozen_audit_overlap(self):
        ws=DevelopmentWorkspace(measure,AUTH);e=ground(ws);l=SemanticBridge(e)
        x=(('foo',),('p',));l.fit([(x,demonstrate(x))],work=10000);scope=l.freeze()
        rows=[(x,demonstrate(x)),((('foo',),()),demonstrate((('foo',),()))),((('foo',),('p','p')),demonstrate((('foo',),('p','p'))))]
        with self.assertRaises(ValueError):l.audit(AUTH,signed(scope,rows))
    def test_native_structural_search(self):
        obs={(a,b):(a+b)%5 for a,b in ((1,2),(4,4),(-3,1),(5,-2),(9,8),(0,0),(-7,-2))};m=Meter(300000)
        terms,detail=numeric_search(obs,m,range(-1,7));self.assertTrue(terms)
        self.assertTrue(any(all(st.evaluate(t,(a,b),{})==(a+b)%5 for a in range(-10,11) for b in range(-10,11)) for t in terms));self.assertLessEqual(m.used,m.limit)
    def test_unsupported_audit_not_implicit_execution(self):
        ws=DevelopmentWorkspace(measure,None)
        with self.assertRaises(ValueError):ws.execute({'command':'grounding','request':{'command':'save_ledger','path':'x'}})
        self.assertEqual(ws.diagnose()['issues'],[])


class NumericIntegrationTests(unittest.TestCase):
    def test_workspace_recovers_partial_model_and_withdraws_after_conflict(self):
        from ix_zero import continuous_semantics as cs,grounded_semantics as gs
        r=random.Random(721);seen=set();verb='opaque'
        def raw(v):return [{'a':{'f':v[0],'g':v[1]},'b':{'f':v[2],'g':v[3]}},['a',verb,'b']]
        def observe(x):
            a,b,c,d=cs.features(gs.input_case(x));y=copy.deepcopy(x[0]);y['a']['g']=(b+d)%7;y['b']['f']=a*c-2*b-3;return y
        def fresh(n):
            xs=[]
            while len(xs)<n:
                v=tuple(r.randint(-20,20) for _ in range(4))
                if v not in seen:seen.add(v);xs.append(raw(v))
            return xs
        def receipts(scope,xs):return signed(scope,[(cs.encode(x),cs.encode_world(observe(x))) for x in xs])
        ws=DevelopmentWorkspace(lambda kind,x:observe(x),AUTH)
        def c(command,**kw):return ws.execute({'command':'continuous','request':{'command':command,**kw}})
        c('begin',name=verb,train=[(x,observe(x)) for x in fresh(12)],options={'radius':20,'seed':1})
        c('advance',name=verb,grant={'queries':10});r0=c('audit',name=verb,receipts=receipts(c('freeze',name=verb),fresh(10)))
        self.assertFalse(r0['complete']);self.assertEqual(ws.diagnose()['issues'][0]['cause'],'unresolved_transition_components')
        r1=ws.execute({'command':'advance','grant':{'work':800000,'queries':1,'probe_work':1024}});self.assertEqual(r1['chosen'],'cross_representation_search');self.assertEqual(r1['report']['candidate_components'],[1])
        scope=ws.execute({'command':'numeric_freeze','name':verb});r2=ws.execute({'command':'numeric_audit','name':verb,'receipts':receipts(scope,fresh(10))});self.assertTrue(r2['complete'])
        for x in fresh(12):self.assertEqual(ws.execute({'command':'numeric_predict','name':verb,'state':x[0],'words':x[1]})['prediction'],observe(x))
        x=fresh(1)[0];changed=observe(x);changed['a']['g']+=1
        self.assertFalse(ws.execute({'command':'numeric_challenge','name':verb,'input':x,'observed':changed})['retained']);self.assertIsNone(ws.execute({'command':'numeric_predict','name':verb,'state':x[0],'words':x[1]})['prediction']);self.assertEqual(len(ws.continuous.memory.active[verb]),3)

if __name__=='__main__':unittest.main()

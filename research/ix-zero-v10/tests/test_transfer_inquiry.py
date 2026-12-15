import random
import tempfile
import unittest
from pathlib import Path
from copy import deepcopy
from ix_zero.adaptive import Authority, sign_measurements
from ix_zero.cognitive_workspace import CognitiveWorkspace
from ix_zero.transfer_inquiry import InquiryMemory, abstract, atoms_for, search
from ix_zero.predictive_grounding import ResourceStop

AUTH=Authority({'a':(b'a'*32,['a']),'b':(b'b'*32,['b'])})
GRANT={'queries':12,'work':180000,'actions':128,'horizon':32,'allow_structural_inquiry':True}

def sign(scope,rows):
    return [sign_measurements(k,k.encode()*32,scope,rows) for k in ('a','b')]

def points(make,n):
    xs=[]
    while len(xs)<n:
        x=make()
        if x not in xs:xs.append(x)
    return xs

def fixture(seed=83):
    r=random.Random(seed)
    xs=points(lambda:(r.randint(-30,30),r.randint(-30,30),r.randint(2,9)),70)
    return xs,lambda x:(x[0]+x[1])//x[2]

def learn(mem,key,xs,law,mode='abstract'):
    mem.register(key,xs[:30],reuse=mode)
    for _ in range(6):
        report=mem.tick(lambda k,x:law(x),work=180000,queries=12)
        if report['status']=='candidate':break
    else:raise AssertionError(report)
    scope=mem.freeze(key)
    return mem.audit(key,AUTH,sign(scope,[(x,law(x)) for x in xs[30:50]]))

class TransferTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.xs,law=fixture();cls.law=staticmethod(law);cls.mem=InquiryMemory()
        result=learn(cls.mem,'source',cls.xs,cls.law,'none')
        if not result['promoted']:raise AssertionError(result)

    def test_acquired_production_not_answer(self):
        m=self.mem.models['source'];self.assertIsNotNone(m['pattern']);self.assertNotEqual(m['term'],m['pattern'])
        self.assertEqual(sum(self.mem.predict('source',x)==self.law(x) for x in self.xs[50:]),20)

    def test_cross_representation_learning_and_cost(self):
        r=random.Random(84);xs=points(lambda:(tuple('k'+str(r.randrange(10)) for _ in range(r.randint(1,10))),r.randint(-15,15),r.randint(2,7)),70);law=lambda x:(len(x[0])+x[1])//x[2]
        a=deepcopy(self.mem);b=deepcopy(self.mem)
        self.assertTrue(learn(a,'target',xs,law)['promoted']);self.assertTrue(learn(b,'target',xs,law,'exact')['promoted'])
        self.assertEqual([a.predict('target',x) for x in xs[50:]],[law(x) for x in xs[50:]])
        self.assertLess(a.episodes['target']['work'],b.episodes['target']['work'])
        # A translated expression must still work after the source model is
        # contradicted, because target promotion was independent of its truth.
        a.challenge('source',self.xs[-1],self.law(self.xs[-1])+1)
        self.assertIsNone(a.predict('source',self.xs[0]));self.assertEqual(a.predict('target',xs[-1]),law(xs[-1]))

    def test_permission_denial_and_budget(self):
        m=InquiryMemory();m.register('x',self.xs[:30]);r=m.tick(lambda *_:(_ for _ in ()).throw(ResourceStop('denied')),queries=3,work=100)
        self.assertEqual(r['queries'],0);self.assertEqual(len(r['requests']),3);self.assertEqual(m.episodes['x']['rows'],{})
        result=m.tick(lambda *_:0,queries=3,work=100);self.assertEqual(result['queries'],3)
        self.assertIsNone(m.predict('x',self.xs[0]))

    def test_audit_no_pool_or_forged_receipts(self):
        m=InquiryMemory();m.register('x',self.xs[:30]);
        for _ in range(5):
            r=m.tick(lambda _,x:self.law(x),queries=12,work=180000)
            if r['status']=='candidate':break
        scope=m.freeze('x');self.assertIsNone(m.predict('x',self.xs[-1]))
        with self.assertRaises(ValueError):m.audit('x',AUTH,sign(scope,[(x,self.law(x)) for x in self.xs[20:30]]))
        receipts=sign(scope,[(x,self.law(x)) for x in self.xs[30:40]]);receipts[0]['signature']='0'*64
        with self.assertRaises(ValueError):m.audit('x',AUTH,receipts)
        bad=sign(scope,[(x,self.law(x)+1) for x in self.xs[30:40]])
        self.assertFalse(m.audit('x',AUTH,bad)['promoted']);self.assertIsNone(m.predict('x',self.xs[-1]))
        self.assertEqual(m.episodes['x']['state'],'recovery');self.assertEqual(m.episodes['x']['audit_inputs'],set(self.xs[30:40]))
        count=len(m.episodes['x']['rows']);m.tick(lambda _,x:self.law(x),queries=1,work=180000)
        self.assertEqual(len(m.episodes['x']['rows']),count+1)

    def test_objective_constructs_new_legal_combination(self):
        m=deepcopy(self.mem);r=m.objective('source',5,[[1,8],[2,6],[2]],{'A':[1,2,2],'B':[8,6,2],'C':[9,0,2]},work=30)
        self.assertEqual(r['status'],'constructed_alternative');self.assertEqual(self.law(r['proposal']),5);self.assertEqual(r['choices']['C'],'outside_authorized_axes')
        self.assertFalse(r['world_verified']);self.assertEqual(m.objective('source',100,[[1],[2],[2]],{},work=30)['status'],'no_model_solution_in_axes')
        self.assertEqual(m.objective('source',100,[[1],[2],[0]],{},work=30)['status'],'unresolved_model_coverage')

    def test_monitor_distinguishes_single_outlier_and_persistent_change(self):
        m=deepcopy(self.mem);calls=[]
        def transient(_,x):calls.append(x);return self.law(x)+(len(calls)==1)
        self.assertEqual(m.monitor(transient,queries=3)['status'],'isolated_disagreement');self.assertIsNotNone(m.predict('source',self.xs[-1]))
        r=m.monitor(lambda _,x:self.law(x)+5,queries=3)
        self.assertEqual(r['status'],'persistent_contradiction');self.assertIsNone(m.predict('source',self.xs[-1]));self.assertEqual(len(m.episodes['source']['rows']),1)
        self.assertEqual(m.episodes['source']['state'],'developing')

    def test_repair_relearns_changed_law_from_fresh_observations(self):
        m=deepcopy(self.mem);law=lambda x:self.law(x)+1
        result=m.monitor(lambda _,x:law(x),queries=3);self.assertEqual(result['status'],'persistent_contradiction')
        self.assertIsNone(m.predict('source',self.xs[-1]))
        for _ in range(3):
            report=m.tick(lambda _,x:law(x),work=180000,queries=12)
            if report['status']=='candidate':break
        self.assertEqual(report['status'],'candidate')
        s=m.freeze('source');self.assertIn('source',[x[0] for x in s['productions']]);self.assertTrue(m.audit('source',AUTH,sign(s,[(x,law(x)) for x in self.xs[50:60]]))['promoted'])
        self.assertEqual([m.predict('source',x) for x in self.xs[60:]],[law(x) for x in self.xs[60:]])

    def test_uncertainty_quarantines_prediction(self):
        m=deepcopy(self.mem);calls=[]
        def noisy(_,x):calls.append(x);return self.law(x)+len(calls)
        r=m.monitor(noisy,queries=3);self.assertEqual(r['status'],'uncertain_observations');self.assertIsNone(m.predict('source',self.xs[-1]));self.assertEqual(m._library({'reuse':'abstract'})[0],())
        r2=m.monitor(lambda _,x:self.law(x),queries=3);self.assertEqual(r2['input'],r['input']);self.assertEqual(r2['status'],'consistent');self.assertIsNotNone(m.predict('source',self.xs[-1]))

    def test_workspace_selects_source_and_replays(self):
        xs,law=self.xs,self.law
        def measure(kind,req):
            self.assertEqual(kind,'structural_measurement');return law(req['input'])
        ws=CognitiveWorkspace(measure,AUTH)
        ws.execute({'command':'inquiry_register','key':'x','pool':xs[:30]})
        for _ in range(6):
            report=ws.execute({'command':'initiative_tick','grant':GRANT})
            if report['result']['status']=='candidate':break
        s=ws.execute({'command':'inquiry_freeze','key':'x'});r=ws.execute({'command':'inquiry_audit','key':'x','receipts':sign(s,[(x,law(x)) for x in xs[30:50]])});self.assertTrue(r['promoted'])
        self.assertEqual(ws.execute({'command':'inquiry_predict','key':'x','input':xs[-1]})['prediction'],law(xs[-1]))
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'state.json';h=ws.save(p);replayed=CognitiveWorkspace.load(p,lambda *_:self.fail('live measurement during replay'),AUTH,expected_head=h)
            self.assertEqual(replayed.journal,ws.journal)
            self.assertEqual(replayed.inquiry.models,ws.inquiry.models)

if __name__=='__main__':unittest.main()

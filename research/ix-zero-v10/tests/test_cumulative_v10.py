import copy
import json
import unittest
from itertools import product
from ix_zero.capability_v10 import digest
from ix_zero.cumulative_v10 import Trace,validate_bank,tool_record,raw_features,features,fit,fit_raw_tree
from ix_zero.cumulative_v10_experiment import anchor,WorldSlots,acquire,fork
from ix_zero.cumulative_sparse_v10_experiment import fork as sparse_fork

class CumulativeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.a,cls.anchor_data=anchor(73001);cls.key=cls.a['identity'];cls.bank={cls.key:cls.a}
        cls.pair=acquire('pair',73001,'testpair',cls.bank);cls.b=cls.pair['tool'];cls.two=dict(cls.bank);cls.two[cls.b['identity']]=cls.b
    def test_anchor_is_acquired_and_executable(self):
        self.assertTrue(self.a['program']['instrument']['admitted'])
        self.assertEqual(self.a['source'],digest(self.anchor_data['source']))
        for x,s,t in product((0,1),repeat=3):
            w=WorldSlots('pair',((x,s,t),),'native');r=Trace('a',1,w.probe,self.bank)
            self.assertEqual(r.call(self.key,(0,)),x);self.assertEqual(len(r.receipts),2)
    def test_restore_json(self):
        self.assertEqual(validate_bank(json.loads(json.dumps(self.two)))[self.key]['identity'],self.key)
    def test_tampered_identity(self):
        b=copy.deepcopy(self.bank);b[self.key]['arity']=2
        with self.assertRaises(ValueError):validate_bank(b)
    def test_missing_dependency(self):
        with self.assertRaisesRegex(ValueError,'missing dependency'):validate_bank({self.b['identity']:self.b})
    def test_bad_dependency_mapping(self):
        p=copy.deepcopy(self.b['program']);p['features']=(('call',self.key,(2,)),)
        p['rows']=(((0,),0),);t=tool_record(2,p,self.b['source'],self.b['validation']);b=dict(self.bank);b[t['identity']]=t
        with self.assertRaises(ValueError):validate_bank(b)
    def test_duplicate_table_inputs(self):
        t=tool_record(1,{'kind':'table','features':(('raw',0,0),),'rows':(((0,),0),((0,),1))},'0'*64,'1'*64)
        with self.assertRaises(ValueError):validate_bank({t['identity']:t})
    def test_unadmitted_anchor(self):
        p=copy.deepcopy(self.a['program']);ins=p['instrument'];ins['admitted']=False;ins['identity']=digest({k:v for k,v in ins.items() if k!='identity'});t=tool_record(1,p,self.a['source'],self.a['validation'])
        with self.assertRaises(ValueError):validate_bank({t['identity']:t})
    def test_bank_copy(self):
        b=copy.deepcopy(self.bank);r=Trace('copy',1,lambda i,j:0,b);b.clear();self.assertEqual(r.call(self.key,(0,)),0)
    def test_scope_no_host_call(self):
        calls=[];r=Trace('scope',1,lambda i,j:calls.append((i,j)),{})
        for i,j in ((1,0),(0,3),(True,0),(-1,0)):
            with self.assertRaises(ValueError):r.probe(i,j)
        with self.assertRaises(ValueError):r.feature(('raw',-1,0))
        self.assertFalse(calls)
    def test_call_mapping(self):
        r=Trace('mapping',2,lambda i,j:0,self.two)
        with self.assertRaises(ValueError):r.call(self.b['identity'],(0,0))
        self.assertIsNone(r.call('missing',(0,)))
        self.assertEqual(r.receipts,[])
    def test_denial_halts(self):
        calls=[];r=Trace('deny',1,lambda i,j:calls.append((i,j)),self.bank)
        self.assertIsNone(r.call(self.key,(0,)));self.assertIsNone(r.probe(0,1));self.assertEqual(len(calls),1);self.assertIsNone(r.receipts[0]['value'])
    def test_budget_no_imputation(self):
        r=Trace('budget',1,lambda i,j:0,self.bank,budget=1)
        self.assertIsNone(r.call(self.key,(0,)));self.assertEqual(len(r.receipts),1)
    def test_episode_local_cache(self):
        calls=[]
        def cb(i,j):calls.append((i,j));return 0
        r=Trace('cache',1,cb,self.bank);self.assertEqual(r.call(self.key,(0,)),0);self.assertEqual(r.call(self.key,(0,)),0)
        self.assertEqual(len(calls),2);self.assertEqual(len(r.calls),1)
    def test_snapshot_detached_and_closed(self):
        r=Trace('snapshot',1,lambda i,j:0,{});r.probe(0,0);s=r.snapshot();s['receipts'][0]['value']=1
        self.assertEqual(r.receipts[0]['value'],0)
        with self.assertRaises(ValueError):r.probe(0,1)
    def test_sham_cost(self):
        w=WorldSlots('pair',((1,0,0),),'native');a=Trace('real',1,w.probe,self.bank);b=Trace('sham',1,w.probe,self.bank,sham=(self.key,))
        self.assertEqual(a.call(self.key,(0,)),1);self.assertEqual(b.call(self.key,(0,)),0)
        self.assertEqual([(r['port'],r['value']) for r in a.receipts],[(r['port'],r['value']) for r in b.receipts]);self.assertTrue(b.calls[0]['sham'])
    def test_conflicting_table(self):
        p,_=fit([(0,),(0,)],[0,1],[('raw',0,0)]);self.assertIsNone(p)
    def test_missing_table_data(self):
        p,_=fit([(0,),(None,)],[0,1],[('raw',0,0)]);self.assertIsNone(p)
    def test_nonbinary_data_rejected(self):
        with self.assertRaises(ValueError):fit([(2,)],[0],[('raw',0,0)])
    def test_fit_composes_features(self):
        fs=raw_features(1)[:2];m=list(product((0,1),repeat=2));p,_=fit(m,[a^b for a,b in m],fs)
        self.assertEqual(p['features'],fs);self.assertEqual(len(p['rows']),4)
    def test_raw_tree_can_use_partial_paths(self):
        fs=raw_features(1);m=[(0,0,None),(0,1,None),(1,None,0),(1,None,1)];p,_=fit_raw_tree(m,[0,1,0,1],fs,allow_missing=True)
        self.assertIsNotNone(p);self.assertEqual(p['tree'][1],fs[0]);self.assertEqual(p['tree'][2][1],fs[1]);self.assertEqual(p['tree'][3][1],fs[2])
        with self.assertRaises(ValueError):fit_raw_tree(m,[0,1,0,1],fs)
    def test_raw_tree_no_missing_imputation(self):
        p,_=fit_raw_tree([(0,None),(0,1)],[0,1],raw_features(1)[:2],allow_missing=True);self.assertIsNone(p)
    def test_pair_remove_restore_and_strong_control(self):
        f=fork('pair',73001,'test-fork1',self.bank,self.key)['arms']
        self.assertTrue(f['intact']['admitted']);self.assertFalse(f['removed']['admitted']);self.assertTrue(f['restored']['admitted']);self.assertFalse(f['sham']['admitted'])
        self.assertIsNotNone(f['evidence_replay']['program']);self.assertFalse(f['evidence_replay']['admitted'])
        self.assertEqual(f['raw_tree']['summary']['target']['native']['raw_attempts'],f['intact']['summary']['target']['native']['raw_attempts'])
    def test_sparse_pair_raw_evidence_rescues(self):
        f=sparse_fork('pair',73001,'test-sparse1',self.bank,self.key)['arms']
        self.assertTrue(f['intact']['admitted']);self.assertFalse(f['raw_fixed_tree']['admitted']);self.assertFalse(f['raw_random_tree']['admitted'])
        self.assertTrue(f['raw_replay_tree']['admitted']);self.assertTrue(f['sham_raw_tree']['admitted']);self.assertEqual({r['summary']['source_raw_attempts'] for r in f.values()},{256})
    def test_triple_dependency_and_blind_shift(self):
        r=acquire('triple',73001,'test-triple',self.two);self.assertTrue(r['admitted']);self.assertTrue(any(f[0]=='call' and f[1]==self.b['identity'] for f in r['program']['features']))
        self.assertGreater(r['summary']['target']['shifted']['wrong'],0);self.assertEqual(r['summary']['target']['denied']['wrong'],0)
        self.assertFalse(acquire('triple',73001,'test-triple-removed',self.bank)['admitted'])
    def test_unidentifiable_source(self):
        self.assertFalse(acquire('blind',73001,'test-blind',self.bank)['admitted'])

if __name__=='__main__':unittest.main()

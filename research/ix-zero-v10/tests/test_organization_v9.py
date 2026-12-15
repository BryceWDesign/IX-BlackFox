import unittest
from dataclasses import replace
from itertools import product
from ix_zero.cognitive_v9 import Source
from ix_zero.embodiment_v9 import EmbodimentInquiry
from ix_zero.organization_v9 import OrganizedInquiry, Probe, import_embodiment
from ix_zero.organization_experiment import cooperation_demo, bridge_demo, campaign, check

class OrganizationTests(unittest.TestCase):
    def setUp(self):
        self.tasks=('a','b','c');self.sources=(Source('A','g',True),Source('B','h',True),Source('copy','g',True),Source('U','u',False))
        self.legal=tuple(Probe(s.name,ts,x) for s in self.sources for ts in [('a',),('b',),('c',),('a','b'),('b','c')] for x in range(4))
    def learner(self,**kw):
        return OrganizedInquiry(self.tasks,(2,2),self.sources,self.legal,**({'budget':20}|kw))
    def test_independent_components(self):
        l=self.learner();s=l.solve();self.assertEqual(s['components'],(('a',),('b',),('c',)));self.assertEqual(s['count'],16**3)
    def test_observation_merges_then_splits(self):
        l=self.learner();l.solve();l.observe(Probe('A',('a','b'),0),1);self.assertEqual(l.solve()['components'],(('a','b'),('c',)))
        l.observe(Probe('A',('a',),0),1);self.assertEqual(l.forecast(('b',),0)['value'],0)
        l.observe(Probe('B',('b',),0),0);self.assertEqual(l.solve()['components'],(('a',),('b',),('c',)));self.assertEqual(l.solve()['redundant'],(('a','b'),));self.assertEqual(len(l.receipts),3)
        self.assertEqual(len(l.transitions),3)
    def test_global_exact_equivalence(self):
        ls=[self.learner(mode=m) for m in ('global','fixed','adaptive')]
        for l in ls:
            for p,v in [(Probe('A',('a','b'),0),1),(Probe('B',('b','c'),1),0),(Probe('A',('a',),0),1)]:l.observe(p,v)
        self.assertEqual(len({l.solve()['count'] for l in ls}),1)
        for ts in [('a',),('b',),('c',),('a','b'),('a','c'),('b','c')]:
            for x in range(4):self.assertEqual(ls[0].forecast(ts,x),ls[1].forecast(ts,x));self.assertEqual(ls[0].forecast(ts,x),ls[2].forecast(ts,x))
    def test_fixed_merges_crossing_constraint(self):
        l=self.learner(mode='fixed');l.observe(Probe('A',('b','c'),0),1);self.assertEqual(l.solve()['components'],(('a','b','c'),))
    def test_duplicate_not_extra_evidence(self):
        l=self.learner();l.observe(Probe('A',('a',),0),0);before=l.solve()['count'];l.observe(Probe('copy',('a',),0),0);self.assertEqual(before,l.solve()['count'])
    def test_uncalibrated_not_truth(self):
        l=self.learner();l.observe(Probe('U',('a',),0),0);self.assertIsNone(l.forecast(('a',),0)['value'])
    def test_conflict_not_majority_vote(self):
        l=self.learner();l.observe(Probe('A',('a',),0),0);l.observe(Probe('copy',('a',),0),0);l.observe(Probe('B',('a',),0),1);self.assertEqual(l.forecast(('a',),0)['status'],'refuted')
    def test_joint_inconsistent_cycle(self):
        probes=tuple(Probe('A',ts,0) for ts in [('a','b'),('b','c'),('a','c')]);l=OrganizedInquiry(self.tasks,(2,2),self.sources,probes,budget=3)
        for p in probes:l.observe(p,1)
        self.assertEqual(l.solve()['status'],'refuted')
    def test_no_permission_inference(self):
        l=self.learner();self.assertFalse(l.forecast(('a',),0)['authorization']);self.assertRaises(ValueError,l.observe,Probe('A',('a','c'),0),1)
    def test_denial_consumes_attempt(self):
        l=self.learner(budget=1);p=l.choose();l.observe(p,denied=True);self.assertIsNone(l.choose());self.assertEqual(l.stop_reason,'measurement_grant_exhausted');self.assertEqual(l.solve()['count'],16**3)
    def test_pending_requires_matching_receipt(self):
        l=self.learner();p=l.choose();other=next(q for q in self.legal if q!=p);self.assertRaises(ValueError,l.observe,other,0);self.assertRaises(ValueError,l.choose)
    def test_work_limit_abstains(self):
        l=self.learner(work_limit=1);self.assertEqual(l.forecast(('a',),0)['status'],'work_exhausted');self.assertIsNone(l.choose())
    def test_calibration_group_consistency(self):
        self.assertRaises(ValueError,OrganizedInquiry,self.tasks,(2,2),(Source('A','g',True),Source('B','g',False)),(Probe('A',('a',),0),),budget=1)
    def test_perspective_reconciliation(self):
        d=cooperation_demo();self.assertTrue(all(r['value'] is None for r in d['local']));self.assertEqual(d['joint']['value'],0);self.assertEqual(d['joint'],d['after_duplicate_and_uncalibrated']);self.assertEqual(d['after_conflict']['status'],'refuted')
    def test_adaptive_actual_gain(self):
        l=self.learner();p=l.choose();l.observe(p,1);self.assertEqual(l.decisions[0]['gain'],'1/2');self.assertTrue(l.decisions[0]['proposals']);self.assertEqual(sum(l.service.values()),len(p.tasks))
    def test_bridge(self):
        d=bridge_demo();self.assertEqual(d['imported'],6);self.assertEqual(d['forecast']['value'],1);self.assertIsNone(d['unseen']['value']);self.assertEqual(sum(r['denied'] for r in d['ledger']['receipts']),2)
    def test_bridge_rejects_tampered_receipt(self):
        s=self.sources[0];a=('x','y');c=('u','v');prev=EmbodimentInquiry(a,c,self.tasks,tuple(product(a,c)),s,budget=1);prev.observe(('x','u'),(1,0,1));prev.receipts[0]=replace(prev.receipts[0],value=(0,0,1));l=self.learner();self.assertRaises(ValueError,import_embodiment,l,prev);self.assertEqual(len(l.receipts),0)
    def test_bridge_atomic_denial_of_grant(self):
        s=self.sources[0];a=('x','y');c=('u','v');prev=EmbodimentInquiry(a,c,self.tasks,tuple(product(a,c)),s,budget=1);prev.observe(('x','u'),(1,0,1));l=self.learner(budget=2);self.assertRaises(ValueError,import_embodiment,l,prev);self.assertEqual(len(l.receipts),0)
    def test_export_cannot_modify_cached_solution(self):
        l=self.learner();s=l.solve();s['count']=0;self.assertEqual(l.solve()['count'],16**3);e=l.export();e['transitions'].clear();self.assertEqual(len(l.transitions),1)
    def test_campaign_smoke(self):
        d=campaign(1);check(d);self.assertEqual(len(d['runs']),20)

if __name__=='__main__':unittest.main()

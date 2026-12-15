import importlib.util
import unittest
from ix_zero.capability_v10 import (OPS,Macro,Work,acquire_macro,apply,candidates,checked,compose_relational,digest,execute,expand,fit,relational_bridge,synthesize)
from ix_zero.capability_v10_experiment import positive_control,geometry_rank,random_rank
from ix_zero.neural_v10 import CustomMLP,design,torch_train
from ix_zero.evidence_v10_experiment import episode,TABLES

G=((0,0,0,0),(0,1,2,0),(0,3,4,0),(0,0,0,0))
H=((0,0,0,0),(0,2,4,0),(0,1,3,0),(0,0,0,0))

class CapabilityTests(unittest.TestCase):
    def test_validated_grid_and_pure_program(self):
        self.assertEqual(execute(('crop0','rot90'),G,{},Work()),((3,1),(4,2)))
        self.assertEqual(G[1],(0,1,2,0))
        with self.assertRaises(ValueError):checked(((1,),(1,2)))
    def test_no_exec_or_unknown_macro(self):
        with self.assertRaises(ValueError):expand(('__import__',),{})
        with self.assertRaises(ValueError):expand(('m:missing',),{})
        bad=Macro('m:bad',('m:bad',),'source','bad',0)
        with self.assertRaises(ValueError):expand(('m:bad',),{'m:bad':bad})
    def test_resource_bounds(self):
        with self.assertRaises(ValueError):candidates(4)
        with self.assertRaises(ValueError):expand(('hflip',)*7,{})
        self.assertIsNone(execute(('scale2',),tuple((1,)*16 for _ in range(16)),{},Work()))
    def test_empty_intermediate_and_failed_work_count(self):
        w=Work();self.assertIsNone(execute(('crop0',),((0,),),{},w));self.assertEqual((w.examples,w.instructions,w.input_cells),(1,1,1))
    def test_mapping_novel_color_abstains(self):
        w=Work();m=fit((),[(((1,2),),((3,4),))],{},w)
        self.assertEqual(m,((1,3),(2,4)))
        self.assertIsNone(apply((),m,((1,7),),{},w))
    def test_identity_mapping_generalizes_color(self):
        m=fit((),[(((1,2),),((1,2),))],{},Work())
        self.assertEqual(m,());self.assertEqual(apply((),m,((5,6),),{},Work()),((5,6),))
    def test_contradiction_does_not_certify(self):
        r=synthesize([(G,G),(G,H)],[G],budget=1000)
        self.assertEqual(r['predictions'],[None]);self.assertEqual(r['states'],['conflicting_observations'])
    def test_observed_fact_survives_search_failure(self):
        r=synthesize([(G,H)],[G],budget=1)
        self.assertEqual(r['predictions'],[H]);self.assertEqual(r['states'],['observed']);self.assertFalse(r['complete']);self.assertFalse(r['authorization'])
    def test_ranker_cannot_delete_rivals(self):
        with self.assertRaises(ValueError):synthesize([(G,G)],[H],ranker=lambda a,b,c:b[:1])
    def test_depth_and_macro_dedup(self):
        p=('crop0','rot90');m=Macro('m:'+digest(p)[:24],p,'source','hash',1)
        b=candidates(2,{m.name:m});sig=[expand(q,{m.name:m}) for q in b]
        self.assertEqual(len(sig),len(set(sig)));self.assertIn(p,sig);self.assertIn(p+('hflip',),sig)
    def test_macro_source_validation_and_removal(self):
        r=positive_control();self.assertIsNotNone(r['source_macro']);self.assertEqual(r['arms']['recalled']['score']['correct'],5)
        self.assertEqual(r['arms']['removed']['score']['correct'],0);self.assertEqual(r['arms']['composed']['score']['correct'],5)
        self.assertEqual(r['source_macro']['evidence_digest'],digest(r['source_train']))
    def test_failed_source_validation_cannot_add_macro(self):
        m,r=acquire_macro('bad',[(G,G),(H,((9,),))],{},budget=10000)
        self.assertIsNone(m);self.assertIsNotNone(r)
    def test_no_promotion_from_incomplete_search(self):
        m,r=acquire_macro('bad',[(G,G),(H,H)],{},budget=1)
        self.assertIsNone(m);self.assertFalse(r['complete'])
    def test_fixed_controls_are_permutations(self):
        bank=candidates(2);tr=((G,G),)
        for rank in (geometry_rank,random_rank):self.assertEqual(set(rank(tr,bank,{})),set(bank))
    def test_actual_relational_bridge(self):
        r=synthesize([(G,G)],[H],budget=1000)
        b=relational_bridge([(G,G)],[H],r,budget=1000)
        self.assertGreater(b['additional_relational_attempts'],0);self.assertFalse(b['authorization'])
    def test_bridge_conflict_abstains(self):
        r=synthesize([(G,G)],[H],budget=1000);r['predictions']=[((9,),)]
        b=relational_bridge([(G,G)],[H],r,budget=1000)
        self.assertIsNotNone(b['v9']['predictions'][0]);self.assertIsNone(b['predictions'][0]);self.assertEqual(b['states'],['cross_grammar_dispute'])
    def test_prefixes_are_executed_inside_relational_solver(self):
        out=compose_relational([(G,((1,2),(3,4)))],[H],prefix_limit=8,budget=10000)
        self.assertEqual(out['selected'][0],());self.assertEqual(len(out['records']),8)
        crop=next(r for r in out['records'] if r['tokens']==('crop0',))
        self.assertIsNotNone(crop['result']['minimum_cost'])
        self.assertGreater(out['work']['relational_candidates'],0);self.assertFalse(out['authorization'])
    def test_prefix_total_budget_and_invalid_transform(self):
        out=compose_relational([(G,G)],[H],prefix_limit=18,budget=20,per_call=5)
        self.assertLessEqual(out['work']['relational_candidates'],20)
        invalid=compose_relational([(((0,),),((0,),))],[((0,),)],prefix_limit=8,budget=10000)
        self.assertTrue(any(r['status']=='invalid_transform' for r in invalid['records']))
    def test_exact_support_vs_generated_grammar(self):
        a=episode(TABLES[0],5);b=episode(TABLES[0],5,True)
        self.assertEqual([r['value'] for r in a['readout']],[None,None]);self.assertEqual([r['value'] for r in b['readout']],list(TABLES[0][5]))

@unittest.skipUnless(importlib.util.find_spec('numpy') and importlib.util.find_spec('torch'),'optional neural dependencies')
class NeuralTests(unittest.TestCase):
    def test_custom_torch_parameter_interchange(self):
        import numpy as np
        import torch
        torch.set_num_threads(1)
        x=np.asarray([[1.,0.],[0.,1.],[1.,1.],[0.,0.]]);y=np.asarray([1.,1.,0.,0.])
        a=CustomMLP(2,seed=3);a.train(x,y,steps=5);b=CustomMLP(2).restore(a.state())
        a.train(x,y,steps=10);torch_train(b,x,y,steps=10)
        np.testing.assert_allclose(a.logits(x),b.logits(x),atol=1e-11,rtol=0)
        self.assertEqual(b.rows,40)
    def test_training_actually_changes_model_and_reduces_loss(self):
        import numpy as np
        x=np.asarray([[0.],[1.],[0.],[1.]]);y=np.asarray([0.,1.,0.,1.]);m=CustomMLP(1,seed=44)
        def loss():z=m.logits(x);return np.mean(np.logaddexp(0,z)-y*z)
        before=loss();m.train(x,y,steps=100);self.assertLess(loss(),before)
    def test_network_state_and_binary_labels(self):
        import numpy as np
        m=CustomMLP(2)
        with self.assertRaises(ValueError):m.restore([[[1]]])
        with self.assertRaises(ValueError):m.train(np.zeros((1,2)),[2])
    def test_ranking_retains_all_programs(self):
        bank=candidates(1);tr=((G,G),);x=design(tr,bank,{})
        m=CustomMLP(x.shape[1]);self.assertEqual(set(m.rank(tr,bank,{})),set(bank))

if __name__=='__main__':unittest.main()

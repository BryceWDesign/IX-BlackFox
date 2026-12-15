import unittest
from ix_zero.reflective_v9 import ReflectiveInquiry
from ix_zero.cognitive_v9 import Source, CognitiveInquiry
from ix_zero import structural as st

CAL=(Source('cal','independent',True),)
POOL=((0,0),(0,1),(0,1,2),(1,1,1),(0,1,0),(0,0,1,2),(2,2,2,2),(2,1,0,2),(1,2,0),(1,0,0,0),(1,2,2,0),(2,0,1,1))

class ReflectiveTests(unittest.TestCase):
    def learner(self,depth=1,**kw):
        return ReflectiveInquiry(range(-3,5),CAL,probes=range(-3,4),depth=depth,**kw)

    def test_reconstruction_three_layers_and_preserves_refutations(self):
        a=ReflectiveInquiry(POOL,CAL,probes=POOL[:-2],depth=3)
        for x in POOL[:-2]: a.observe('cal',x,len(set(x[1:])))
        a.expand();a.expand()
        self.assertFalse(a.viable)
        self.assertEqual(a.diagnose()['next'],'expand')
        old=dict(a.refuted);a.expand()
        self.assertTrue(old.items()<=a.refuted.items())
        self.assertEqual([a.forecast(x)['value'] for x in POOL[-2:]],[2,2])
        self.assertEqual(len(a.viable),1)
        self.assertEqual(a.models[a.viable[0]],('length',('unique',('tail',('arg',)))))

    def test_scope_equivalence_matches_interpreter(self):
        a=self.learner(2);a.expand();a.expand()
        for sig,term in a.models.items():
            self.assertEqual(sig,tuple(st.evaluate(term,x,{}) for x in a.pool))
        self.assertGreater(sum(a.aliases.values()),len(a.models))

    def test_search_never_uses_labels_to_generate(self):
        a=self.learner(2);b=self.learner(2)
        a.observe('cal',0,0);b.observe('cal',0,1)
        for i in range(2): a.expand();b.expand()
        self.assertEqual(a.models,b.models)
        self.assertNotEqual(a.refuted,b.refuted)

    def test_unsearched_never_authorizes(self):
        a=self.learner(2);a.observe('cal',0,0);a.expand()
        self.assertEqual(a.forecast(0)['status'],'unsearched')
        self.assertFalse(a.forecast(0)['authorization'])

    def test_budget_truncation_is_not_refutation(self):
        a=self.learner(3,work=100);a.expand()
        self.assertTrue(a.truncated)
        self.assertEqual(a.forecast(0)['status'],'unsearched')
        self.assertEqual(a.diagnose()['status'],'incomplete_search')

    def test_missing_calibration_and_denial(self):
        a=ReflectiveInquiry(range(4),(Source('p','same'),Source('copy','same')),probes=range(3),depth=1)
        a.expand();a.observe('p',0,0);a.observe('copy',0,0)
        a.observe('p',1,denied=True)
        self.assertEqual(a.forecast(3)['status'],'no_calibrated_evidence')
        self.assertEqual(a.diagnose()['next'],'stop')
        with self.assertRaises(ValueError): a.observe('p',3,3)

    def test_contradiction_quarantines_without_causal_guess(self):
        a=self.learner();a.expand();a.observe('cal',0,0);a.observe('cal',0,1)
        self.assertEqual(a.forecast(1)['status'],'conflicting_calibrated_receipts')
        self.assertEqual(a.diagnose()['next'],'request_host_review')

    def test_known_rival_selection_and_audit(self):
        a=self.learner();a.expand();a.observe('cal',0,0)
        self.assertEqual(a.forecast(4)['status'],'disputed')
        choice=a.diagnose();self.assertGreater(choice['distinguishing_pairs'],0)
        a.observe('cal',choice['input'],2*choice['input'])
        for x in [-3,-2,-1,1,2]: a.observe('cal',x,2*x)
        a.freeze([3]);a.observe('cal',3,6)
        self.assertTrue(a.report()['audit_confirmed'])
        self.assertEqual(a.forecast(4)['value'],8)
        with self.assertRaises(ValueError): a.freeze([3])

    def test_false_source_calibration_remains_a_limitation(self):
        a=self.learner();a.expand()
        for x in [-3,-2,-1,0,1,2]: a.observe('cal',x,x+1)
        a.freeze([3]);a.observe('cal',3,4)
        self.assertTrue(a.report()['audit_confirmed'])
        self.assertEqual(a.forecast(4)['value'],5) # physical law could instead be x
        self.assertFalse(a.forecast(4)['source_authority_inferred'])

    def test_refuted_grammar_stops_not_inventing_truth(self):
        a=self.learner();a.expand();a.observe('cal',0,'unrepresentable')
        self.assertEqual(a.diagnose()['next'],'request_different_representation')
        self.assertIsNone(a.forecast(4)['value'])

    def test_unreachable_distinguishing_input(self):
        a=ReflectiveInquiry(range(4),CAL,probes=[0],depth=1);a.expand();a.observe('cal',0,0)
        self.assertEqual(a.diagnose()['status'],'no_distinguishing_access')
        self.assertEqual(a.forecast(3)['status'],'disputed')

    def test_freeze_does_not_credit_new_fit(self):
        a=self.learner();a.expand();a.observe('cal',0,0)
        with self.assertRaises(ValueError): a.freeze([1])
        self.assertFalse(a.report()['audit_confirmed'])

    def test_audited_representation_is_revalidated_as_reference(self):
        a=self.learner();a.expand()
        for x in [-3,-2,-1,0,1,2]: a.observe('cal',x,2*x)
        with self.assertRaises(ValueError): a.propose_reference('premature')
        a.freeze([3]);a.observe('cal',3,6)
        ref=a.propose_reference('acquired')
        b=CognitiveInquiry(range(-3,5),CAL,wide=False,references=(ref,))
        self.assertIsNone(b.forecast(4)['value'])
        b.observe('cal',2,5)
        self.assertTrue(any(b._models[k][0]==ref.term for k in b._refutations))

import unittest
from itertools import product
from ix_zero.cognitive_v9 import Source, identity
from ix_zero.embodiment_v9 import EmbodimentInquiry, factor_catalog, proposed_transfer_policy
from ix_zero.embodiment_experiment import world, run, bridge_case, twins_case


def make(*,budget=12,calibrated=True,legal=None,policy='adaptive'):
    a=('a','b','c','d');c=('u','v','w','x')
    return EmbodimentInquiry(a,c,('p','q'),tuple(product(a,c)) if legal is None else legal,
                             Source('cal','host',calibrated),budget=budget,policy=policy)


class EmbodimentTests(unittest.TestCase):
    def test_factor_catalog_complete_finite_language(self):
        # Every binary 2x2 response table can be represented, but not all 4x4.
        self.assertEqual(len(factor_catalog(2,2)),16)
        self.assertEqual(len(factor_catalog(4,4)),520)
        diagonal=tuple(int(i==j) for i,j in product(range(4),repeat=2))
        self.assertNotIn(diagonal,factor_catalog(4,4))

    def test_discover_roles_from_full_factorial(self):
        a=make(budget=16)
        for p in a.domain:a.observe(p,(int(p[0] in 'ac'),int(p[1] in 'uw')))
        m=a.self_model();self.assertEqual(m['p']['role'],'action_sensitive');self.assertEqual(m['q']['role'],'context_sensitive')
        self.assertTrue(m['p']['witnessed_action_effect']);self.assertFalse(m['p']['witnessed_context_effect']);self.assertFalse(m['p']['ownership_inferred'])

    def test_unmeasured_effect_not_absence(self):
        a=make();a.observe(('a','u'),(0,0));a.observe(('b','u'),(0,0))
        m=a.self_model()['p'];self.assertFalse(m['witnessed_action_effect']);self.assertIsNone(m['role']);self.assertIn('coupled',m['viable_roles'])
        self.assertEqual(a.forecast('p',('c','x'))['status'],'disputed')

    def test_gated_effect_discovered_after_context(self):
        a=make()
        for p in [('a','u'),('b','u'),('a','v'),('b','v')]:a.observe(p,(int(p==('b','v')),0))
        self.assertTrue(a.self_model()['p']['witnessed_action_effect']);self.assertTrue(a.self_model()['p']['witnessed_context_effect'])
        self.assertEqual(a.self_model()['p']['role'],'coupled')

    def test_all_generated_models_can_be_refuted(self):
        a=make(budget=16)
        for p in a.domain:a.observe(p,(int(a.actions.index(p[0])==a.contexts.index(p[1])),0))
        self.assertEqual(a.forecast('p',a.domain[0])['status'],'factor_language_refuted')
        self.assertEqual(a.self_model()['p']['status'],'factor_language_refuted')
        self.assertTrue(a.self_model()['p']['witnessed_action_effect'])

    def test_ownership_twins(self):
        t=twins_case();m=t['evidence']['self_model']['opaque'];self.assertEqual(m['role'],'action_sensitive');self.assertFalse(m['ownership_inferred']);self.assertEqual(len(t['compatible_ownerships']),2)

    def test_uncalibrated_reports_not_evidence(self):
        a=make(calibrated=False);a.observe(('a','u'),(1,0));a.observe(('b','u'),(0,1))
        self.assertEqual(a.forecast('p',('a','u'))['status'],'no_calibrated_evidence');self.assertFalse(a.self_model()['p']['witnessed_action_effect']);self.assertFalse(a.rows)

    def test_denied_attempt_consumes_budget_not_refutation(self):
        a=make(budget=2);p=a.choose();before=tuple(map(len,a.live));a.observe(p,denied=True)
        self.assertEqual(before,tuple(map(len,a.live)));self.assertNotIn(p,a.rows);q=a.choose();self.assertNotEqual(p,q)
        a.observe(q,denied=True);self.assertIsNone(a.choose());self.assertEqual(a.evidence()['remaining_budget'],0)
        with self.assertRaises(ValueError):a.observe(q,(0,0))

    def test_denial_cannot_carry_label_and_pending_not_mismatched(self):
        a=make();p=a.choose()
        with self.assertRaises(ValueError):a.observe(p,(0,0),denied=True)
        with self.assertRaises(ValueError):a.observe(next(q for q in a.domain if q!=p),(0,0))
        with self.assertRaises(ValueError):a.choose()
        self.assertFalse(a.receipts);a.observe(p,(0,0));self.assertEqual(len(a.receipts),1)

    def test_permission_and_value_validation(self):
        a=make(legal=[('a','u')])
        for p,v in [(('a','v'),(0,0)),(('a','u'),(False,0)),(('a','u'),(1,)),(('a','u'),(2,0))]:
            with self.assertRaises(ValueError):a.observe(p,v)
        self.assertEqual(a.forecast('missing',('a','u'))['status'],'outside_scope')
        with self.assertRaises(ValueError):make(budget=65)

    def test_contradiction_blocks_inference_not_guessed_change(self):
        a=make();a.observe(('a','u'),(0,0));a.observe(('a','u'),(1,0))
        self.assertEqual(a.forecast('q',('a','u'))['status'],'contradictory_observations');self.assertIsNone(a.choose())
        self.assertEqual(a.self_model()['p']['status'],'contradictory_observations')

    def test_rebind_requires_new_evidence_and_preserves_source(self):
        a=make();a.observe(('a','u'),(0,0));a.observe(('b','u'),(1,0));p=proposed_transfer_policy(a)
        self.assertEqual(p['policy'],'action_first');self.assertFalse(p['authority_transferred']);before=identity(a.evidence())
        b=a.rebind(('new','other'),('left','right'),('z',),[('new','left')],Source('new','host',True),budget=2,policy=p['policy'])
        self.assertEqual(b.epoch,1);self.assertFalse(b.receipts);self.assertEqual(b.forecast('z',('new','left'))['status'],'no_calibrated_evidence');self.assertEqual(identity(a.evidence()),before)

    def test_receipts_hash_chain_and_detached_reports(self):
        a=make();p=a.choose();a.observe(p,(0,0));q=a.choose();a.observe(q,(1,1));e=a.evidence()
        self.assertEqual(e['receipts'][1]['previous'],e['receipts'][0]['digest'])
        for r in e['receipts']:
            d=r.pop('digest');self.assertEqual(identity(r),d)
        e['decisions'][0]['reason']='tamper';self.assertNotEqual(a.evidence()['decisions'][0]['reason'],'tamper')

    def test_curiosity_transition_and_revisit(self):
        r,_=run(world(0,'gated'),'adaptive',8)
        reasons=[x['reason'] for x in r['ledger']['transitions']]
        self.assertIn('low_marginal_gain',reasons);self.assertIn('new_context_opens_action_disagreement',reasons)
        self.assertEqual(len(r['ledger']['receipts']),8)
        self.assertEqual(len(set(tuple(x['pair']) for x in r['ledger']['receipts'])),8)

    def test_stage1_bridge_uses_real_receipts(self):
        b=bridge_case();self.assertEqual(b['forecast']['value'],1);self.assertFalse(b['forecast']['authorization']);self.assertFalse(b['forecast']['audit_confirmed'])
        observations=[e['receipt'] for e in b['reflective']['history'] if e['operation']=='observe']
        self.assertEqual(len(observations),3)
        self.assertEqual([e['value'] for e in observations],[e['value'][0] for e in b['embodiment']['receipts']])

    def test_access_is_local_not_universal_permission(self):
        a=make();a.observe(('a','u'),denied=True);a.observe(('a','v'),(0,0))
        m={x['pair']:x for x in a.access_model()}
        self.assertEqual(m[('a','u')]['denials'],1);self.assertEqual(m[('a','v')]['successes'],1)
        self.assertTrue(all(not x['authorization'] for x in m.values()))
        self.assertFalse(m[('a','w')]['observed_outcome'])

    def test_contrast_correlated_hypotheses_not_independent_endpoints(self):
        a=make(budget=16)
        for p in a.domain:a.observe(p,(int(p[0] in 'ac'),0))
        self.assertEqual(a.contrast('p',('a','u'),('b','u'))['value'],-1)
        self.assertEqual(a.contrast('p',('a','u'),('a','v'))['value'],0)
        self.assertEqual(a.contrast('p',('a','u'),('b','v'))['status'],'invalid_contrast')
        self.assertFalse(a.contrast('p',('a','u'),('b','u'))['authorization'])

    def test_low_gain_can_switch_before_anchor_access_exhausted(self):
        a=EmbodimentInquiry(('a','b','c','d'),('u','v','w','x'),('p',),tuple(product('abcd','uvwx')),
                             Source('cal','host',True),budget=8,low_gain_limit=1)
        a.observe(('a','u'),(0,))
        for _ in range(2):a.observe(a.choose(),(0,))
        p=a.choose();self.assertEqual(p[0],'a');self.assertNotEqual(p[1],'u')
        self.assertEqual(a.transitions[-1]['reason'],'low_marginal_gain')
        self.assertEqual(a.transitions[-1]['after_receipts'],3)

    def test_misdeclared_source_failure_visible(self):
        r,_=run(world(0,'balanced','misdeclared'),'joint',8)
        self.assertTrue(any(p['status']=='wrong' for p in r['predictions']))
        self.assertFalse(r['ledger']['source_authority_inferred'])


if __name__=='__main__':unittest.main()

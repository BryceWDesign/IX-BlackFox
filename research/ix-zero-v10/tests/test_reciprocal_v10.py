import copy,json,unittest
from ix_zero.reciprocal_v10 import (INPUTS,MAPS,truth,local_maps,relation_table,measure,constraints,repair,program,rebind,validate_candidate)
from ix_zero.reciprocal_v10_experiment import prepare,Host,dataset,run_arm
from ix_zero.cumulative_v10 import Trace,tool_record,validate_bank
from ix_zero.capability_v10 import digest


class ReciprocalTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bank,cls.ids,_=prepare(74001);cls.old=truth(cls.ids['A'],cls.bank);cls.rule=relation_table(cls.ids['B'],cls.bank,cls.ids['A'])
    def data(self,p):return dataset(Host(self.old,p,74001),74001,'test:'+p)
    def test_learned_relation_actual_dependency(self):
        self.assertEqual(self.rule,(0,1,1,0));self.assertEqual(self.bank[self.ids['B']]['program']['kind'],'table')
    def test_local_language_is_strict_subset(self):
        self.assertEqual(len(MAPS),256);self.assertEqual(len(local_maps(self.old)),12);self.assertIn(self.old,local_maps(self.old))
    def test_shift_repair_from_descendant(self):
        d=self.data('swapped');r=repair(self.old,d['sparse'],self.rule);self.assertTrue(r['contradiction']);self.assertEqual(validate_candidate(r['candidate'],d['validation']),{'correct':8,'wrong':0,'missing':0})
    def test_remove_descendant_loses_identifiability(self):
        d=self.data('swapped');r=repair(self.old,d['sparse']);self.assertIsNone(r['candidate']);self.assertEqual(len(r['viable']),6)
    def test_no_anchor_complement_ambiguity(self):
        r=repair(self.old,self.data('no_anchor')['sparse'],self.rule,language='full');self.assertEqual(len(r['viable']),2);self.assertEqual(tuple(1-x for x in r['viable'][0]),r['viable'][1]);self.assertIsNone(r['candidate'])
    def test_nonlocal_search_failure_then_full(self):
        d=self.data('nonlocal');self.assertIsNone(repair(self.old,d['sparse'],self.rule)['candidate']);r=repair(self.old,d['sparse'],self.rule,language='full');self.assertEqual(r['candidate'],tuple(sum(x)%2 for x in INPUTS))
    def test_blind_conflict(self):self.assertFalse(repair(self.old,self.data('blind')['sparse'],self.rule,language='full')['viable'])
    def test_incomplete_search_not_unique(self):
        d=self.data('swapped');p=repair(self.old,d['sparse'],self.rule)['candidate'];order=(p,)+tuple(x for x in local_maps(self.old) if x!=p);r=repair(self.old,d['sparse'],self.rule,order=order,limit=1);self.assertEqual(r['first_consistent'],p);self.assertIsNone(r['candidate']);self.assertFalse(r['complete'])
    def test_invalid_order(self):
        with self.assertRaises(ValueError):repair(self.old,self.data('native')['sparse'],self.rule,order=(self.old,)*12)
    def test_denied_probes_not_imputed(self):
        d=self.data('denied');self.assertEqual(constraints(d['sparse']),());self.assertEqual(len(d['sparse'][0]['trace']['receipts']),1)
    def test_dynamic_scope_no_actions(self):
        def reject(*a):self.fail('unexpected host action')
        r=measure('dynamic',1,reject,reject,static=False);self.assertIsNone(r['trace']);self.assertEqual(constraints([r]),())
    def test_missing_reference_grant_no_actions(self):
        def reject(*a):self.fail('unexpected host action')
        with self.assertRaises(ValueError):measure('no-grant',1,reject,None)
    def test_budget_exhausted_no_inference(self):
        r=measure('budget',1,lambda i,j:1,lambda:1,budget=1);self.assertEqual(r['status'],'incomplete');self.assertEqual(constraints([r]),());self.assertEqual(len(r['trace']['receipts']),1)
    def test_tampered_raw_receipt(self):
        r=copy.deepcopy(self.data('native')['sparse'][0]);r['trace']['receipts'][0]['value']^=1
        with self.assertRaises(ValueError):constraints([r])
    def test_tampered_reference(self):
        r=copy.deepcopy(self.data('native')['sparse'][0]);r['reference']['value']^=1
        with self.assertRaises(ValueError):constraints([r])
    def test_duplicate_episode(self):
        r=self.data('native')['sparse'][0]
        with self.assertRaises(ValueError):constraints([r,r])
    def test_claimed_readings_cannot_replace_receipts(self):
        r=copy.deepcopy(self.data('native')['sparse'][0]);r['readings']=((1-r['readings'][0][0],*r['readings'][0][1:]),)
        with self.assertRaises(ValueError):constraints([r])
    def test_reference_false_but_consistent(self):
        d=self.data('biased_all');h=Host(self.old,'biased_all',74001);r=repair(self.old,d['sparse'],self.rule,language='full');self.assertEqual(validate_candidate(r['candidate'],d['validation'])['wrong'],0);self.assertTrue(all(v!=h.label(x) for x,v in zip(INPUTS,r['candidate'])))
    def test_biased_relation_caught_by_direct_validation(self):
        d=self.data('biased_relation');r=repair(self.old,d['sparse'],self.rule,language='full');self.assertGreater(validate_candidate(r['candidate'],d['validation'])['wrong'],0)
    def test_new_program_executable(self):
        p,w=program(tuple(sum(x)%2 for x in INPUTS));t=tool_record(1,p,'a'*64,'b'*64);bank={t['identity']:t};self.assertEqual(truth(t['identity'],bank),tuple(sum(x)%2 for x in INPUTS));self.assertGreater(w['row_checks'],0)
    def test_rebind_preserves_unrelated_and_old_bank(self):
        d=self.data('swapped');m=repair(self.old,d['sparse'],self.rule)['candidate'];p,_=program(m);a=tool_record(1,p,digest(d['sparse']),digest(d['validation']));old_hash=digest(self.bank);b,links=rebind(self.bank,self.ids['A'],a,'c'*64);validate_bank(b);self.assertEqual(links[self.ids['unrelated']],self.ids['unrelated']);self.assertNotIn(self.ids['B'],b);self.assertNotIn(self.ids['C'],b);self.assertEqual(digest(self.bank),old_hash);self.assertEqual(truth(links[self.ids['A']],b),m)
    def test_rebind_rejects_alias(self):
        with self.assertRaises(ValueError):rebind(self.bank,self.ids['A'],self.bank[self.ids['unrelated']],'a'*64)
    def test_restored_json_same_effect(self):
        h=Host(self.old,'swapped',74001);d=self.data('swapped');r=run_arm(self.bank,self.ids,self.old,self.rule,h,d,'test:restored','restored',target=False);self.assertTrue(r['admitted']);self.assertEqual(r['descendant_validation']['summary']['B']['wrong'],0)
    def test_quarantine_keeps_unrelated(self):
        h=Host(self.old,'no_anchor',74001);d=self.data('no_anchor');r=run_arm(self.bank,self.ids,self.old,self.rule,h,d,'test:quarantine','relation_full');self.assertFalse(r['admitted']);self.assertEqual(r['target']['summary']['A']['withheld'],8);self.assertEqual(r['target']['summary']['unrelated']['correct'],8)
    def test_no_retroactive_mutation(self):
        b=copy.deepcopy(self.bank);p,_=program(self.old);t=tool_record(1,p,'a'*64,'b'*64);new,_=rebind(b,self.ids['A'],t,'c'*64);new[self.ids['unrelated']]['program']['rows']=();self.assertEqual(b,self.bank)

if __name__=='__main__':unittest.main()

"""Functional tests of bounded v9 mechanisms and their failure cases."""
import json
import random
import unittest
from dataclasses import asdict

from ix_zero.cognitive_v9 import (CognitiveInquiry, CognitiveMemory, MemoryProposalIndex, Reference,
    Source, canonical, checked_term, fold_snapshot, replay_snapshot, unfold_snapshot,
    WorkLimit)
from ix_zero.development_v9 import DevelopmentSession, MethodExperience, acquire_method

CAL=(Source('cal','independent',True),)
DUP=(Source('primary','shared'),Source('copy','shared'))

class CognitiveV9Tests(unittest.TestCase):
    def scalar(self,**kw):return CognitiveInquiry(tuple(range(-3,7)),CAL,wide=False,**kw)

    def test_distinguishing_observation_filters_without_pruning(self):
        a=self.scalar()
        a.observe('cal',0,0)
        self.assertEqual(a.forecast(1)['status'],'disputed')
        before=set(a.viable)
        r=a.observe('cal',2,4)
        self.assertTrue(set(a.viable)<before)
        self.assertTrue(all(a._refutations[k]==r.digest for k in before-set(a.viable)))
        a.observe('cal',-2,-4);a.observe('cal',3,6)
        self.assertEqual(a.forecast(1)['value'],2)
        self.assertFalse(a.forecast(1)['authorization'])

    def test_reference_proposal_not_observation(self):
        ref=Reference('wrong',('const',5),'local note')
        a=self.scalar(references=(ref,))
        self.assertIsNone(a.forecast(1)['value'])
        a.observe('cal',0,0)
        self.assertNotIn(a._models.get('missing'),a.viable)
        self.assertTrue(any(a._models[k][0]==ref.term for k in a._refutations))

    def test_duplicate_untrusted_measurements_never_authorize(self):
        a=CognitiveInquiry(range(4),DUP,wide=False)
        a.observe('primary',0,2);a.observe('copy',0,2)
        self.assertEqual(a.report()['calibrated_groups'],[])
        self.assertEqual(a.forecast(2)['status'],'no_calibrated_evidence')
        self.assertIsNone(a.forecast(2)['value'])
        with self.assertRaises(ValueError):CognitiveInquiry(range(4),(Source('a','same'),Source('b','same',True)))

    def test_no_silent_scope_expansion(self):
        a=self.scalar(probe_pool=(0,1,2))
        with self.assertRaises(ValueError):a.observe('cal',3,6)
        self.assertEqual(a.forecast(100)['status'],'outside_scope')
        r=a.observe('cal',1,denied=True)
        self.assertIsNone(r.value)
        self.assertEqual(a.report()['refuted'],0)
        self.assertNotEqual(a.choose(policy='fixed'),('cal',1))

    def test_calibrated_contradiction_quarantine_then_explicit_epoch(self):
        a=self.scalar();a.observe('cal',0,0);a.observe('cal',0,1)
        self.assertEqual(a.forecast(1)['status'],'suspect_observation')
        a.reopen()
        self.assertEqual(a.epoch,1);self.assertEqual(len(a.receipts),2)
        self.assertIsNone(a.forecast(1)['value'])
        a.observe('cal',0,1)
        self.assertEqual(a.receipts[-1].previous,a.receipts[-2].digest)

    def test_reconstruction_revalidates_prior_evidence(self):
        pool=((0,0),(0,1),(0,1,2),(1,1,1),(0,1,0),(0,0,1,2),(2,2,2,2),(2,1,0,2))
        a=CognitiveInquiry(pool,CAL,wide=False)
        for x in pool[:-1]:a.observe('cal',x,len(set(x)))
        self.assertEqual(a.status,'bank_refuted')
        self.assertIsNone(a.forecast(pool[-1])['value'])
        old=set(a._refutations);a.reconstruct()
        self.assertTrue(old<=set(a._refutations))
        self.assertEqual(a.forecast(pool[-1])['value'],3)
        self.assertTrue(a.wide)
        self.assertTrue(any(a._models[k][0]==('length',('unique',('arg',))) for k in a.viable))

    def test_unsearched_not_refuted(self):
        a=self.scalar(max_candidates=1)
        self.assertFalse(a.complete)
        a.observe('cal',0,99)
        self.assertEqual(a.status,'unsearched')
        self.assertIsNone(a.forecast(2)['value'])

    def test_audit_fresh_and_not_posthoc_success(self):
        a=self.scalar();a.observe('cal',0,0)
        with self.assertRaises(ValueError):a.freeze([0])
        a.freeze([1,2]);a.observe('cal',1,1,phase='audit');a.observe('cal',2,2,phase='audit')
        self.assertFalse(a.report()['audit_confirmed'])
        with self.assertRaises(ValueError):a.observe('cal',2,2,phase='audit')
        with self.assertRaises(ValueError):a.propose_reference('not confirmed')

    def test_confirmed_audit_and_reference_revalidation(self):
        a=self.scalar()
        for x in (-3,-2,-1,0,1,2,3):a.observe('cal',x,x*2)
        a.freeze([4,5]);a.observe('cal',4,8,phase='audit')
        self.assertFalse(a.report()['audit_confirmed'])
        a.observe('cal',5,10,phase='audit');self.assertTrue(a.report()['audit_confirmed'])
        ref=a.propose_reference('double')
        b=self.scalar(references=(ref,))
        self.assertIsNone(b.forecast(6)['value'])
        b.observe('cal',1,3);self.assertTrue(any(b._models[k][0]==ref.term for k in b._refutations))

    def test_snapshot_roundtrip_and_receipt_tamper(self):
        a=self.scalar();a.observe('cal',0,0);a.reopen();a.observe('cal',0,1)
        a.choose();a.reconstruct();a.forecast(2)
        raw=a.snapshot();packed=fold_snapshot(raw)
        self.assertEqual(unfold_snapshot(packed),raw)
        self.assertEqual(replay_snapshot(raw,sources=CAL).snapshot(),raw)
        d=json.loads(raw);d['receipts'][0]['value']=999
        with self.assertRaises(ValueError):replay_snapshot(canonical(d),sources=CAL)
        with self.assertRaises(ValueError):replay_snapshot(raw,sources=DUP)
        corrupted=packed[:-1]+bytes([packed[-1]^1])
        with self.assertRaises(ValueError):unfold_snapshot(corrupted)

    def test_snapshot_denial_and_audit(self):
        a=self.scalar();a.observe('cal',0,0);a.freeze([1,2]);a.observe('cal',1,denied=True,phase='audit');a.observe('cal',2,2,phase='audit')
        self.assertEqual(replay_snapshot(a.snapshot(),sources=CAL).snapshot(),a.snapshot())

    def test_memory_local_invalidation_preserves_bytes(self):
        m=CognitiveMemory();a=m.store(b'a'*1000);b=m.store(b'b'*1000,(a,));c=m.store(b'c'*1000,(b,));d=m.store(b'other')
        self.assertEqual(set(m.invalidate(a)),{a,b,c})
        self.assertFalse(m.recall(d)['stale']);self.assertTrue(m.recall(c)['stale'])
        self.assertEqual(m.recall(a)['raw'],b'a'*1000);self.assertFalse(m.recall(a)['authorization'])
        with self.assertRaises(ValueError):m.store(b'new',(a,))

    def test_retrieval_revalidates_and_rejects_stale_proposals(self):
        a=self.scalar()
        for x in (-3,-2,-1,0,1,2,3):a.observe('cal',x,x*2)
        a.freeze([4,5]);a.observe('cal',4,8,phase='audit');a.observe('cal',5,10,phase='audit')
        index=MemoryProposalIndex();key=index.retain(a,'source double')
        fit=index.select([(1,2)],work=1)
        self.assertEqual(fit['selected'],(key,));self.assertFalse(fit['authorization'])
        self.assertEqual(index.select([(1,3)],work=1)['rejected'],((key,'target_contradiction'),))
        index.memory.invalidate(key)
        self.assertEqual(index.select([(1,2)],work=1)['rejected'],((key,'stale'),))

    def test_term_and_archive_bounds(self):
        for t in [('exec','anything'),('call','unknown',('arg',)),('get',('arg',)),('fold',('arg',),'bad',0)]:
            with self.assertRaises(ValueError):checked_term(t)
        with self.assertRaises(ValueError):unfold_snapshot(b'Z'+(999999999).to_bytes(4,'big')+b'x'*40)
        a=self.scalar(work=10)
        self.assertLessEqual(a.work,a.grant)
        self.assertFalse(a.complete)

    def test_scheduler_has_only_explicit_grants(self):
        a=self.scalar(probe_pool=(0,1));b=self.scalar(probe_pool=(2,3))
        session=DevelopmentSession({'a':a,'b':b},allocation='adaptive')
        calls=[]
        def measure(key,source,x):
            calls.append((key,source,x));return None if key=='a' else x
        events=session.run(measure,observations=4)
        self.assertEqual(len(events),4);self.assertEqual(len(calls),4)
        self.assertEqual({k for k,_,_ in calls},{'a','b'})
        self.assertTrue(any(row[2]=='denied' for row in session.self_report()['observed_access']))
        self.assertFalse(session.self_report()['authorization_discovered'])
        self.assertIsNone(session.tick(measure))

    def test_method_selection_accounts_training_and_is_not_invention(self):
        m=acquire_method((MethodExperience('random',4,2,10),MethodExperience('disagreement',4,6,99)))
        self.assertEqual(m['policy'],'disagreement');self.assertEqual(m['training_work'],109)
        self.assertEqual(m['training_observations'],8);self.assertFalse(m['method_invention'])

if __name__=='__main__':unittest.main()

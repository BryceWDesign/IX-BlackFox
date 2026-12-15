import json
import zlib
from dataclasses import replace
import unittest

from ix_zero.cognitive_v9 import CognitiveInquiry, Source, canonical
from ix_zero.continual_v9 import (EpisodicStore, probe_features, freeze_experience,
                                  complete_experience, learn_method, evaluate_method,
                                  select_method)

CAL=(Source('cal','host',True),)
POOL=tuple(range(-3,5))

def audited(law=lambda x:2*x,references=()):
    a=CognitiveInquiry(POOL,CAL,wide=False,references=references)
    for x in POOL[:5]:a.observe('cal',x,law(x))
    a.freeze(POOL[5:7])
    for x in POOL[5:7]:a.observe('cal',x,law(x),phase='audit')
    return a

class EpisodicTests(unittest.TestCase):
    def setUp(self):
        self.store=EpisodicStore();self.a=audited();self.key=self.store.retain('first',self.a,'learned')

    def test_recall_replays_original_scope_and_rivals(self):
        r=self.store.recall(self.key,sources=CAL)
        self.assertEqual(r['inquiry'].snapshot(),self.a.snapshot());self.assertFalse(r['authorization'])
        self.assertFalse(r['stale']);self.assertGreater(self.store.replay_work,0)

    def test_audit_required(self):
        a=CognitiveInquiry(POOL,CAL,wide=False);a.observe('cal',0,0)
        with self.assertRaises(ValueError):self.store.retain('premature',a,'x')
        self.assertEqual(self.store.report()['episodes'],1)

    def test_fresh_evidence_required_for_retrieval(self):
        a=CognitiveInquiry(POOL,CAL,wide=False)
        self.assertEqual(self.store.select(a,work=100)['references'],())
        a.observe('cal',1,2);s=self.store.select(a,work=100)
        self.assertEqual(s['selected'],(self.key,));self.assertFalse(s['authorization'])
        b=CognitiveInquiry(POOL,CAL,wide=False,references=s['references'])
        self.assertIsNone(b.forecast(4)['value'])

    def test_rejected_target_does_not_erase_source(self):
        b=CognitiveInquiry(POOL,CAL,wide=False);b.observe('cal',2,3)
        self.assertEqual(self.store.select(b,work=100)['rejected'],((self.key,'target_contradiction'),))
        self.assertFalse(self.store.recall(self.key,sources=CAL)['stale'])

    def test_lineage_from_actual_reference_and_local_invalidation(self):
        ref=self.store.recall(self.key,sources=CAL)['reference']
        b=audited(references=(ref,));child=self.store.retain('child',b,'derived')
        c=audited(lambda x:x+1);other=self.store.retain('other',c,'unrelated')
        self.assertEqual(self.store.recall(child,sources=CAL)['parents'],(self.key,))
        monitor=CognitiveInquiry(POOL,CAL,wide=False);monitor.observe('cal',1,3)
        event=self.store.review('first',monitor)
        self.assertEqual(set(event['invalidated']),{self.key,child});self.assertFalse(self.store.recall(other,sources=CAL)['stale'])
        self.assertEqual(self.store.recall(self.key,sources=CAL)['inquiry'].snapshot(),self.a.snapshot())
        with self.assertRaises(ValueError):self.store.retain('later',b,'stale-input')
        restored=EpisodicStore.restore(self.store.export(),source_policies={k:CAL for k in ('first','child','other')})
        self.assertEqual(restored.export(),self.store.export())

    def test_scope_of_review(self):
        b=CognitiveInquiry(range(8,12),CAL,wide=False);b.observe('cal',8,1)
        self.assertEqual(self.store.review('first',b)['invalidated'],())

    def test_review_with_denial_is_not_refutation(self):
        b=CognitiveInquiry(POOL,CAL,wide=False);b.observe('cal',1,denied=True)
        self.assertEqual(self.store.review('first',b)['invalidated'],())

    def test_context_source_policy_cannot_silently_change(self):
        b=CognitiveInquiry(POOL,(Source('other','other',True),),wide=False);b.observe('other',1,3)
        with self.assertRaises(ValueError):self.store.review('first',b)

    def test_restore_rejects_changed_parent_and_blob(self):
        d=json.loads(self.store.export());d['events'][0]['parents']=['forged']
        with self.assertRaises(ValueError):EpisodicStore.restore(canonical(d),source_policies={'first':CAL})
        d=json.loads(self.store.export());k=next(iter(d['blobs']));v=d['blobs'][k];d['blobs'][k]=v[:-2]+('00' if v[-2:]!='00' else 'ff')
        with self.assertRaises(ValueError):EpisodicStore.restore(canonical(d),source_policies={'first':CAL})

    def test_restore_accepts_alternative_valid_compression(self):
        from ix_zero.cognitive_v9 import unfold_snapshot
        d=json.loads(self.store.export());k=next(iter(d['blobs']));b=bytes.fromhex(d['blobs'][k]);payload=unfold_snapshot(b)
        d['blobs'][k]=(b'Z'+b[1:37]+zlib.compress(payload,1)).hex()
        raw=canonical(d);restored=EpisodicStore.restore(raw,source_policies={'first':CAL})
        self.assertEqual(restored.export(),raw)
        self.assertEqual(restored.recall(self.key,sources=CAL)['inquiry'].snapshot(),self.a.snapshot())

    def test_restore_requires_matching_source_policy(self):
        with self.assertRaises(ValueError):EpisodicStore.restore(self.store.export(),source_policies={'first':(Source('cal','host',False),)})

    def test_duplicate_and_work_bound(self):
        with self.assertRaises(ValueError):self.store.retain('first',self.a,'learned')
        a=CognitiveInquiry(POOL,CAL,wide=False);a.observe('cal',0,0);a.observe('cal',1,2)
        r=self.store.select(a,work=1);self.assertEqual(r['unsearched'],(self.key,));self.assertEqual(r['work'],0)

    def test_duplicate_blob_not_copied(self):
        before=self.store.report()['folded_episode_bytes'];self.store.retain('second',self.a,'alias')
        self.assertEqual(self.store.report()['folded_episode_bytes'],before)

class MethodTests(unittest.TestCase):
    def warm(self):
        a=CognitiveInquiry(POOL,CAL,wide=False);a.observe('cal',0,0);return a

    def test_real_experience_frozen_then_measured(self):
        a=self.warm();frozen=freeze_experience(a,'cal');opts,_=probe_features(a,'cal')
        for x,_ in opts:a.observe('cal',x,2*x)
        result=complete_experience(frozen,a)
        self.assertEqual(len(result['rows']),len(opts));self.assertGreater(result['replay_work'],0)
        self.assertTrue(all(0<=r['gain']<=1000 for r in result['rows']))
        self.assertTrue(all(r['receipt']['status']=='observed' for r in result['rows']))
        learned=learn_method([[(r['features'],r['gain']) for r in result['rows']]])
        x,work=select_method(opts,learned['term']);self.assertIn(x,[x for x,_ in opts]);self.assertGreater(work,0)

    def test_denial_not_training_label(self):
        a=self.warm();f=freeze_experience(a,'cal');opts,_=probe_features(a,'cal')
        for i,(x,_) in enumerate(opts):a.observe('cal',x,None if i==0 else 2*x,denied=i==0)
        with self.assertRaises(ValueError):complete_experience(f,a)

    def test_incomplete_trial_and_changed_epoch_rejected(self):
        a=self.warm();f=freeze_experience(a,'cal')
        with self.assertRaises(ValueError):complete_experience(f,a)
        a.reopen()
        with self.assertRaises(ValueError):complete_experience(f,a)

    def test_untrusted_source_and_scope(self):
        a=CognitiveInquiry(POOL,(Source('p','p'),),wide=False,probe_pool=(0,1));a.observe('p',0,0)
        self.assertEqual(probe_features(a,'p'),((),0))
        with self.assertRaises(ValueError):freeze_experience(a,'p')
        b=CognitiveInquiry(POOL,CAL,wide=False,probe_pool=(0,1,2));b.observe('cal',0,0)
        self.assertEqual({x for x,_ in probe_features(b,'cal')[0]},{1,2})

    def test_composition_is_constructed_when_simple_features_fail(self):
        groups=[(((700,0,0,0),0),((500,500,0,0),1000)),(((0,700,0,0),0),((500,500,0,0),1000))]
        m=learn_method(groups);self.assertNotEqual(m['term'][0],'feature');self.assertEqual(m['training_regret'],0)
        self.assertEqual(m,learn_method(groups));self.assertFalse(m['authority'])

    def test_work_grants_and_data_only_operators(self):
        with self.assertRaises(ValueError):probe_features(self.warm(),'cal',grant=1)
        with self.assertRaises(ValueError):learn_method([(((0,0,0,0),0),((1,1,1,1),1))],work_grant=1)
        with self.assertRaises(ValueError):evaluate_method(('exec',('feature',0),('feature',1)),(1,2,3,4))
        with self.assertRaises(ValueError):evaluate_method(('feature',-1),(1,2,3,4))

    def test_forged_frozen_features_rejected(self):
        a=self.warm();f=freeze_experience(a,'cal')
        for x,_ in f.options:a.observe('cal',x,2*x)
        with self.assertRaises(ValueError):complete_experience(replace(f,feature_work=f.feature_work+1),a)

    def test_learning_excludes_unmeasured_targets(self):
        a=self.warm();opts,_=probe_features(a,'cal');self.assertNotIn(0,[x for x,_ in opts]);self.assertEqual(len(a.receipts),1)
        # Selection alone makes no measurements.
        select_method(opts,('feature',0));self.assertEqual(len(a.receipts),1)

if __name__=='__main__':unittest.main()

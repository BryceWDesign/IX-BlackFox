"""Stage 5 integration, evidence-boundary and negative-control tests."""
import json
import unittest
from itertools import product
from ix_zero.cognitive_v9 import Source, replay_snapshot
from ix_zero.continual_v9 import EpisodicStore
from ix_zero.integrated_v9 import IntegratedInquiry
from ix_zero.integrated_v9_experiment import episode, spec, truth
from ix_zero.organization_v9 import Probe

S=Source('cal','one_host_sensor_group',True)
A=('a','b');C=('x','y','z');D=tuple(product(A,C));CH=('u','v')


def fresh(source=S, **kw):
    return IntegratedInquiry(A,C,CH,D[:-1],(0,5),source,**kw)


def drive(obj,law=lambda i,j:(i,j%2), *, denied=False):
    for _ in range(3):
        p=obj.choose_warm();obj.observe_vector(p,law(*obj.encode(p)))
    obj.build()
    for k in range(2):
        p=obj.choose_direct();obj.observe_vector(p,None if denied and k==0 else law(*obj.encode(p)),denied=denied and k==0)
    obj.organize()
    return obj


class IntegratedTests(unittest.TestCase):
    def test_bounds_and_source(self):
        for kw in ({'method':('eval','bad')},{'depth':4},{'relation_policy':'unknown'},{'recall':1}):
            with self.assertRaises(ValueError):fresh(**kw)
        with self.assertRaises(ValueError):IntegratedInquiry(A,C,CH,D[:-1],(6,),S)
        with self.assertRaises(ValueError):IntegratedInquiry(A,C,CH,D[:-1],(1,),object())
        with self.assertRaises(ValueError):IntegratedInquiry(A,C,('u',),D[:-1],(1,),S)

    def test_pending_and_denial(self):
        a=fresh();p=a.choose_warm()
        with self.assertRaises(ValueError):a.choose_warm()
        with self.assertRaises(ValueError):a.observe_vector(D[-1],(0,0))
        with self.assertRaises(ValueError):a.observe_vector(p,(1,1),denied=True)
        r=a.observe_vector(p,denied=True);self.assertIsNone(r.value)
        self.assertEqual(a.embodiment.rows,{})
        with self.assertRaises(ValueError):a.observe_vector(p,(0,0))

    def test_stage_order(self):
        a=fresh()
        for call in (a.build,a.organize,a.choose_direct,a.choose_relation,a.consolidate):
            with self.assertRaises(ValueError):call()
        with self.assertRaises(ValueError):a.forecast('u',(0,0))

    def test_raw_vector_lineage_and_no_synthetic_labels(self):
        a=drive(fresh());p=a.choose_relation()
        self.assertIsNotNone(p);i,j=a.domain[p.point];a.observe_relation(p,i^(j%2))
        e=a.embodiment.receipts;rr=a.organization.receipts
        self.assertEqual(len(rr),2*len(e)+1)
        for k,r in enumerate(e):
            for c,q in enumerate(rr[2*k:2*k+2]):
                self.assertEqual(q.origin,r.digest);self.assertEqual(q.value,r.value[c]);self.assertEqual(q.probe.point,a.embodiment.index[r.pair])
        self.assertIsNone(rr[-1].origin)
        for c,bank in a.cognitive.items():
            self.assertEqual(len(bank.receipts),len(e));self.assertNotIn((1,2),{r.x for r in bank.receipts})
        a.consolidate();self.assertFalse(a.forecast('u',(1,2))['authorization'])

    def test_union_retains_classes_from_different_grammars(self):
        a=drive(fresh(),lambda i,j:(int(i==j),int(i==j)))
        b=a.joint_bank();origin={sig:set(v) for sig,v in b['origins']['u']}
        eq=tuple(int(i==j) for i,j in a.domain)
        self.assertIn(eq,origin);self.assertIn('reflective',origin[eq]);self.assertNotIn('factor',origin[eq])
        self.assertIn(eq,b['domains']['u'])
        self.assertTrue(any(eq in pair for pair in b['assignments']))

    def test_relation_is_real_and_filters_union(self):
        a=drive(fresh());before=set(a.joint_bank()['assignments']);p=a.choose_relation()
        self.assertIsNotNone(p);self.assertIn(p.point,(0,5));x=a.domain[p.point];y=x[0]^(x[1]%2)
        a.observe_relation(p,y);after=set(a.joint_bank()['assignments'])
        self.assertEqual(after,{(s,t) for s,t in before if s[p.point]^t[p.point]==y})
        self.assertLessEqual(len(after),len(before))

    def test_relation_denial_keeps_hypotheses(self):
        a=drive(fresh());before=a.joint_bank()['assignments'];p=a.choose_relation();a.observe_relation(p,denied=True)
        self.assertEqual(a.joint_bank()['assignments'],before)
        self.assertIsNone(a.organization.receipts[-1].value)

    def test_contradictory_relation_refutes_and_withholds(self):
        a=IntegratedInquiry(A,C,CH,D[:-1],(0,),S);drive(a)
        p=a.choose_relation();self.assertEqual(p.point,0);a.observe_relation(p,1)
        self.assertEqual(a.joint_bank()['status'],'refuted');a.consolidate()
        self.assertEqual(a.retained,{})
        self.assertIsNone(a.forecast('u',(0,0))['value'])

    def test_uncalibrated_no_authority(self):
        a=drive(fresh(Source('cal','one_host_sensor_group',False)))
        self.assertEqual(a.joint_bank()['status'],'no_calibrated_evidence');self.assertIsNone(a.choose_relation())
        a.consolidate();self.assertEqual(a.retained,{})
        self.assertIsNone(a.forecast('u',(1,2))['value'])

    def test_incomplete_representation_blocks_claims(self):
        a=fresh()
        for _ in range(3):p=a.choose_warm();a.observe_vector(p,(0,0))
        a.build();a.reflective['u'].truncated=True;a.organize()
        self.assertEqual(a.joint_bank()['status'],'incomplete');self.assertIsNone(a.forecast('u',(0,0))['value'])

    def test_declared_scope_and_permission(self):
        a=drive(fresh());p=a.choose_relation()
        with self.assertRaises(ValueError):a.observe_relation(Probe('cal',('u','v'),4),0)
        a.observe_relation(p,denied=True);a.consolidate()
        with self.assertRaises(ValueError):a.forecast('u',(2,0))
        with self.assertRaises(ValueError):a.forecast('unknown',(0,0))
        with self.assertRaises(ValueError):a.choose_direct()

    def test_reflective_proposal_does_not_skip_audit(self):
        a=fresh();drive(a,lambda i,j:(int(i==j),int(i==j)))
        self.assertTrue(a.bridge)
        for c,ref in a.references.items():
            self.assertIn(ref,a.cognitive[c].references)
            receipts=a.cognitive[c].receipts
            self.assertTrue(any(r.phase=='audit' for r in receipts))
            self.assertEqual(len(receipts),len(a.embodiment.receipts))
            self.assertEqual(replay_snapshot(a.cognitive[c].snapshot(),sources=(S,)).snapshot(),a.cognitive[c].snapshot())

    def test_source_recall_and_archive(self):
        mem=EpisodicStore();r=episode(0,'recurring','recall_fixed',('feature',0),mem,'source',training=True)
        self.assertTrue(r['evidence']['retained']);src=mem.export();channels=r['evidence']['embodiment']['channels']
        policies={f'source:{c}':(S,) for c in channels}
        restored=EpisodicStore.restore(src,source_policies=policies)
        self.assertEqual(restored.export(),src)
        result=episode(0,'recurring','recall_fixed',('feature',0),restored,'target')
        self.assertGreater(sum(len(v['selected']) for v in result['evidence']['retrieval'].values()),0)
        for c,snapshot in result['evidence']['cognitive'].items():
            d=json.loads(snapshot);self.assertEqual(len(d['receipts']),5)
            self.assertNotIn([0,0],[r['x'] for r in d['receipts']])
            self.assertFalse(d['report']['actual_source_independence_verified'])

    def test_changed_context_quarantines_source(self):
        mem=EpisodicStore();r=episode(0,'recurring','recall_fixed',('feature',0),mem,'source',training=True)
        keys=set(r['evidence']['retained'].values());self.assertTrue(keys)
        changed=episode(0,'changed','recall_fixed',('feature',0),mem,'source')
        self.assertEqual(set(changed['evidence']['memory_report']['stale']),keys)

    def test_exact_countermodel_envelope(self):
        # A deliberately chosen finite task produces wrong conditional union
        # agreement; a contrary unrestricted binary model remains compatible.
        a,c,ch,direct,rel,source,hold=spec(0,'three_rows')
        obj=IntegratedInquiry(a,c,ch,direct,rel,source,depth=2)
        drive(obj,lambda i,j:truth('three_rows',(i,j)))
        p=obj.choose_relation();v=truth('three_rows',obj.domain[p.point]);obj.observe_relation(p,v[0]^v[1])
        obj.consolidate();x=obj.domain[hold]
        for k,c in enumerate(ch):
            report=obj.inspect_support(c,x)
            self.assertEqual(report['status'],'countermodel_survives')
            self.assertIsNone(report['evidence_only_value']);self.assertFalse(report['authorization'])
            witness=report['countermodel'];self.assertNotEqual(witness[k][hold],report['value'])
            for r in obj.organization.receipts:
                if r.denied:continue
                v=[witness[ch.index(t)][r.probe.point] for t in r.probe.tasks]
                self.assertEqual(sum(v)%2,r.value)

    def test_measured_point_support_is_entailed(self):
        a=drive(fresh());a.consolidate();report=a.inspect_support('u',(0,0))
        self.assertEqual(report['status'],'entailed_within_binary_contract')
        self.assertEqual(report['evidence_only_value'],0);self.assertIsNone(report['countermodel'])

    def test_outside_language_not_a_proof_of_truth(self):
        r=episode(0,'three_rows','cold_fixed',('feature',0),EpisodicStore(),'test')
        # Regardless of which grammar happens to contain a fitting model, the
        # scorer truth is never used as a measurement at the held-out point.
        p=r['predictions'][0]['point'];self.assertNotIn(p,[x['point'] for x in r['direct_attempts']])
        self.assertEqual(r['evidence']['stage'],'complete')

if __name__=='__main__':unittest.main()

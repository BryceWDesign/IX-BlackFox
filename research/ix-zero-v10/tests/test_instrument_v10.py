import json
from dataclasses import replace
from itertools import product
import unittest

from ix_zero.instrument_v10 import (Corpus, Recorder, check_receipts, execute, learn,
                                  replay, restore_tool, seal, use, validate_program)
from ix_zero.instrument_v10_experiment import World, STATES, campaign, encode

A=('a','b','c'); D=2


def collect(f='gated', states=STATES):
    cohorts=[]
    for i,state in enumerate(states):
        group=[]
        for j,path in enumerate(product(A,repeat=D)):
            w=World(f,'native',A,state);r=Recorder(f's{i}:{j}',A,D,w.probe,reference=w.reference)
            for a in path:r.probe(a)
            r.reference();group.append(r.receipts)
        cohorts.append(group)
    return cohorts


def validation(p,f='gated',profile='native'):
    out=[]
    for i,state in enumerate(STATES):
        w=World(f,profile,A,state);r=Recorder(f'v{i}',A,D,w.probe,reference=w.reference)
        execute(p,r);r.reference();out.append(r.receipts)
    return out


class InstrumentTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows=collect();cls.corpus=Corpus(A,D,cls.rows);cls.learned=learn(cls.corpus)
        cls.tool=seal(cls.learned,validation(cls.learned['program']),cls.corpus)

    def test_adaptive_branches_from_raw_observations(self):
        p=self.learned['program'];self.assertEqual(p[1],'a');self.assertEqual(p[2][1],'b');self.assertEqual(p[3][1],'c')
        self.assertEqual(self.learned['training_correct'],8)

    def test_strong_fixed_control(self):
        f=learn(self.corpus,mode='fixed');self.assertEqual(f['training_correct'],4);self.assertEqual(f['training_wrong'],0)

    def test_single_probe_and_memory_controls(self):
        for m in ('one_probe','passive'):
            self.assertEqual(learn(self.corpus,mode=m)['training_correct'],0)

    def test_simple_direct_world_prefers_smaller_tool(self):
        p=learn(Corpus(A,D,collect('direct')))
        self.assertEqual(p['program'],('probe','a',('emit',0),('emit',1)))
        self.assertEqual(p['training_policy_probes'],8)

    def test_order_sensitive_nonresetting_world(self):
        c=Corpus(A,D,collect('unlock'));p=learn(c)
        self.assertEqual(p['training_correct'],8)
        w=World('unlock','native',A,(1,0,0));r=Recorder('x',A,D,w.probe)
        result=execute(p['program'],r);self.assertEqual(result['value'],1)
        self.assertEqual([x.action for x in r.receipts],['a','b'])

    def test_parity_learned_from_two_readings(self):
        p=learn(Corpus(A,D,collect('parity')));self.assertEqual(p['training_correct'],8)
        self.assertEqual(p['training_policy_probes'],16)

    def test_unobservable_blind_world_not_admitted(self):
        c=Corpus(A,D,collect('blind'));p=learn(c);self.assertEqual(p['program'],('emit',None))
        t=seal(p,validation(p['program'],'blind'),c);self.assertFalse(t['admitted'])

    def test_sealed_reuse_and_replay_no_authority(self):
        w=World('gated','native',A,(1,1,0));r=Recorder('t',A,D,w.probe)
        actual=use(self.tool,r);self.assertEqual(actual['value'],1);self.assertFalse(actual['authorization'])
        self.assertEqual(actual,replay(self.tool['program'],r.receipts,A,D))
        self.assertEqual([x.action for x in r.receipts],['a','c'])

    def test_denial_stops_not_imputes(self):
        calls=[]
        def cb(a):calls.append(a);return None
        r=Recorder('t',A,D,cb);out=use(self.tool,r)
        self.assertEqual(calls,['a']);self.assertEqual(out['status'],'denied');self.assertIsNone(out['value'])
        self.assertEqual(replay(self.tool['program'],r.receipts,A,D),out)
        with self.assertRaises(ValueError):r.probe('b')

    def test_reference_not_available_at_target(self):
        r=Recorder('x',A,D,lambda a:0)
        with self.assertRaises(ValueError):r.reference()
        with self.assertRaises(ValueError):validate_program(('probe','reference',('emit',0),('emit',1)),A,D)

    def test_program_bound_and_illegal_instruction(self):
        for p in [('exec','x'),('emit',True),('probe','x',('emit',0),('emit',1)),('probe','a',self.learned['program'],('emit',0))]:
            with self.assertRaises(ValueError):validate_program(p,A,D)

    def test_missing_replay_does_not_fabricate(self):
        self.assertEqual(replay(self.tool['program'],(),A,D)['status'],'missing_required_evidence')

    def test_receipt_tamper_rejected(self):
        rows=self.rows[0][0];bad=(replace(rows[0],value=1-rows[0].value),*rows[1:])
        with self.assertRaises(ValueError):check_receipts(bad,A,D,reference=True)

    def test_incomplete_and_duplicate_calibration_paths(self):
        with self.assertRaises(ValueError):Corpus(A,D,[self.rows[0][:-1]])
        with self.assertRaises(ValueError):Corpus(A,D,[[self.rows[0][0]]*9])

    def test_conflicting_prefix_rejected(self):
        rows=[list(x) for x in self.rows[0]];r=Recorder('bad',A,D,lambda a:1,reference=lambda:0)
        r.probe('a');r.probe('a');r.reference();rows[0]=r.receipts
        with self.assertRaises(ValueError):Corpus(A,D,[rows])

    def test_reference_disagreement_rejected(self):
        rows=list(self.rows[0]);r=Recorder('bad',A,D,lambda a:0,reference=lambda:1)
        r.probe('a');r.probe('a');r.reference();rows[0]=r.receipts
        with self.assertRaises(ValueError):Corpus(A,D,[rows])

    def test_validation_reused_source_episode_rejected(self):
        p=learn(self.corpus,mode='fixed')
        with self.assertRaises(ValueError):seal(p,[self.rows[0][0]],self.corpus)

    def test_validation_shift_rejects_inaccurate_tool(self):
        t=seal(self.learned,validation(self.learned['program'],profile='shifted'),self.corpus)
        self.assertFalse(t['admitted']);self.assertGreater(t['validation']['wrong'],0)
        r=Recorder('x',A,D,lambda a: self.fail('unadmitted tool invoked'))
        self.assertEqual(use(t,r)['status'],'not_admitted')

    def test_source_lineage_mismatch_rejected(self):
        with self.assertRaises(ValueError):seal(dict(self.learned,corpus_digest='0'*64),validation(self.learned['program']),self.corpus)

    def test_portable_json_restore(self):
        t=restore_tool(json.loads(json.dumps(self.tool)));self.assertEqual(t,self.tool)
        altered=json.loads(json.dumps(self.tool));altered['program']=['emit',0]
        with self.assertRaises(ValueError):restore_tool(altered)

    def test_scope_change_rejected(self):
        r=Recorder('x',('a','b','d'),D,lambda a:0)
        with self.assertRaises(ValueError):use(self.tool,r)

    def test_biased_reference_not_independent_truth(self):
        c=Corpus(A,D,collect('gated_bias'));p=learn(c);t=seal(p,validation(p['program'],'gated_bias'),c)
        self.assertTrue(t['admitted']);w=World('gated_bias','native',A,(1,1,0));r=Recorder('x',A,D,w.probe)
        self.assertEqual(use(t,r)['value'],0) # correct relative to wrong reference, false hidden state

    def test_sparse_calibration_has_disjoint_validation(self):
        data=campaign(1);r=next(r for r in data['runs'] if r['calibration']=='sparse' and r['family']=='gated')
        self.assertEqual(len(r['source']),6);self.assertEqual(len(r['arms']['adaptive']['validation']),2)
        self.assertEqual(data['summary']['sparse']['gated']['native']['adaptive']['withheld'],8)

    def test_depth_three_history_composition(self):
        # The required answer is parity of three independently observed bits.
        # No specialized parity operation is given to the interpreter.
        def make(depth):
            groups=[]
            for i,state in enumerate(STATES):
                group=[]
                for j,path in enumerate(product(A,repeat=depth)):
                    r=Recorder(f'd{depth}:{i}:{j}',A,depth,lambda a:state[A.index(a)],reference=lambda:state[0]^state[1]^state[2])
                    for a in path:r.probe(a)
                    r.reference();group.append(r.receipts)
                groups.append(group)
            return Corpus(A,depth,groups)
        self.assertEqual(learn(make(2))['training_correct'],0)
        p=learn(make(3));self.assertEqual(p['training_correct'],8)
        self.assertEqual(p['training_policy_probes'],24)
        for i,state in enumerate(STATES):
            r=Recorder(f't{i}',A,3,lambda a:state[A.index(a)])
            self.assertEqual(execute(p['program'],r)['value'],state[0]^state[1]^state[2])

    def test_incomplete_validation_trace_rejected(self):
        r=Recorder('vbad',A,D,lambda a:0,reference=lambda:0);r.reference()
        with self.assertRaises(ValueError):seal(self.learned,[r.receipts],self.corpus)

    def test_malformed_tool_encoding(self):
        for actions in (None,'abc',list('abcde')):
            with self.assertRaises(ValueError):restore_tool(dict(self.tool,actions=actions))

    def test_frozen_smoke_deterministic(self):
        self.assertEqual(encode(campaign(1)),encode(campaign(1)))

if __name__=='__main__':unittest.main()

"""Grounded-world contracts using independent, small authored fixtures."""
from itertools import product
import json
from pathlib import Path
import random
import subprocess
import sys
import tempfile
import unittest

from ix_zero.adaptive import Authority, sign_measurements
from ix_zero.grounding_cli import Session
from ix_zero.grounding_refinement import RefinedGroundingEpisode
from ix_zero.predictive_grounding import ConceptLexicon, Grant, GroundedModel, GroundingEpisode
from ix_zero.structural import evaluate

A = ('vex', 'nup')
OBS = ('tal', 'tal', 'zim', 'zim')
TRANS = ((1, 0), (2, 1), (3, 0), (0, 2))
KEYS = {'left': b'L'*32, 'right': b'R'*32, 'alias': b'X'*32}
ROOTS = {'left': ['root-L'], 'right': ['root-R'], 'alias': ['root-L']}


def authority():
    return Authority({k: (v, ROOTS[k]) for k, v in KEYS.items()})


def sign(scope, rows, names=('left','right')):
    return [sign_measurements(k, KEYS[k], scope, rows) for k in names]


def trace(w, transitions=TRANS, observations=OBS, actions=A):
    s=0; out=[observations[s]]
    for a in w:
        s=transitions[s][actions.index(a)]; out.append(observations[s])
    return tuple(out)


def grant():
    return Grant(2500, 50000, 500000, 28)


def fresh(ep, count=3, length=30):
    r=random.Random(751); out=[]
    while len(out)<count:
        w=tuple(r.choice(ep.actions) for _ in range(length))
        if w not in out and w not in ep.cache and w not in ep.audit_inputs:
            out.append(w)
    return out


def candidate(cls=GroundingEpisode, seed=7, callback=trace, actions=A):
    e=cls('test-opaque',actions,seed=seed,probes=48)
    r=e.learn(callback,grant())
    if r['status']!='candidate':raise AssertionError(r)
    return e


def promote(ep, callback=trace):
    scope=ep.freeze(); rows=[(w,callback(w)) for w in fresh(ep)]
    if not ep.audit(authority(),sign(scope,rows))['promoted']:raise AssertionError('unexpected fixture audit failure')
    return ep


def word_target(w):return trace(w+('vex',))[-1]=='zim'


def lexical(ep):
    l=ConceptLexicon(ep); l.fit('sorn',[((),word_target(())),(('vex',),word_target(('vex',)))])
    l.expand('sorn',max_depth=4,work=100)
    for _ in range(10):
        q=l.propose('sorn',max_steps=16,work=1000)
        if q is None:break
        w=q['experiment']; l.fit('sorn',[(w,word_target(w))])
    scope=l.freeze('sorn')
    rows=[(w,int(word_target(w))) for w in fresh(ep,3,31)]
    if not l.audit('sorn',authority(),sign(scope,rows))['promoted']:raise AssertionError('unexpected word audit failure')
    return l


class GroundingTests(unittest.TestCase):
    def test_both_strategies_discover_hidden_state_and_roll_out(self):
        for cls in (GroundingEpisode,RefinedGroundingEpisode):
            with self.subTest(strategy=cls.__name__):
                e=candidate(cls); self.assertEqual(len(e.candidate.outputs),4)
                self.assertEqual(len(set(e.candidate.outputs)),2)
                self.assertIsNone(e.predict(('vex',)))
                promote(e)
                for n in range(7):
                    for w in product(A,repeat=n):self.assertEqual(e.predict(w),trace(w))
                self.assertEqual(e.predict(('vex',)*100),trace(('vex',)*100))

    def test_behaviorally_indistinguishable_states_are_not_claimed(self):
        trans=tuple(((s+1)%6,(s+3)%6) for s in range(6)); obs=('a','b','c')*2
        cb=lambda w:trace(w,trans,obs)
        e=promote(candidate(RefinedGroundingEpisode,callback=cb),cb)
        self.assertEqual(len(e.promoted.outputs),3)
        self.assertEqual(e.predict(('vex',)*50),cb(('vex',)*50))

    def test_behavior_digest_ignores_state_renumbering(self):
        m=candidate().candidate; p=(2,0,3,1); inv={old:new for new,old in enumerate(p)}
        other=GroundedModel(m.actions,tuple(m.signatures[s] for s in p),m.suffixes,
                            tuple(m.outputs[s] for s in p),tuple(tuple(inv[t] for t in m.transitions[s]) for s in p),inv[m.initial])
        self.assertEqual(m.behavior_digest(),other.behavior_digest()); self.assertNotEqual(m.record(),other.record())

    def test_compound_sensor_snapshots(self):
        cb=lambda w:trace(w,observations=(('tal',1),('tal',1),('zim',0),('zim',0)))
        e=promote(candidate(callback=cb),cb)
        self.assertEqual(e.predict(('vex',)*50),cb(('vex',)*50))

    def test_budget_stop_retains_evidence_and_resumes(self):
        e=RefinedGroundingEpisode('budget',A,probes=40);r=e.learn(trace,Grant(2,3,100,28))
        self.assertEqual(r['status'],'resource_exhausted');self.assertLessEqual(r['queries'],2);self.assertLessEqual(r['actions'],3)
        self.assertIsNone(e.predict(())); retained=dict(e.cache)
        self.assertEqual(e.learn(trace,grant())['status'],'candidate')
        self.assertTrue(all(e.cache[w]==y for w,y in retained.items()))
        promote(e);self.assertEqual(e.predict(('vex',)*25),trace(('vex',)*25))

    def test_host_grants_and_action_validation(self):
        with self.assertRaises(ValueError):Grant(0,1,1,1)
        with self.assertRaises(ValueError):GroundingEpisode('bad',['a','a'])
        e=promote(candidate());self.assertRaises(ValueError,e.predict,('unavailable',))
        self.assertRaises(ValueError,e.monitor,('unavailable',),trace,grant())

    def test_bad_measurement_not_promoted(self):
        e=GroundingEpisode('bad',A)
        with self.assertRaises(ValueError):e.learn(lambda w:(),grant())
        self.assertIsNone(e.predict(()))

    def test_inconsistent_reset_blocks(self):
        e=RefinedGroundingEpisode('noise',A);n=0
        def noise(w):
            nonlocal n
            n+=1;result=list(trace(w));result[0]='different' if n%2==0 else result[0]
            return result
        self.assertEqual(e.learn(noise,grant())['status'],'measurement_conflict')
        self.assertTrue(e.invalid);self.assertIsNone(e.predict(()));self.assertRaises(ValueError,e.freeze)

    def test_signed_audit_requires_disjoint_roots_and_valid_signature(self):
        e=candidate();scope=e.freeze();rows=[(w,trace(w)) for w in fresh(e)]
        self.assertRaises(ValueError,e.audit,authority(),sign(scope,rows,('left','alias')))
        forged=sign(scope,rows);forged[0]['payload']['rows'][0][1][0]='fabricated'
        self.assertRaises(ValueError,e.audit,authority(),forged)
        self.assertIsNone(e.predict(()));self.assertTrue(e.audit(authority(),sign(scope,rows))['promoted'])

    def test_audit_data_never_used_as_development(self):
        e=candidate();scope=e.freeze();rows=[(w,trace(w)) for w in list(e.cache)[:3]]
        self.assertRaises(ValueError,e.audit,authority(),sign(scope,rows))
        self.assertIsNone(e.predict(()));self.assertEqual(e.scope,scope)

    def test_audit_contradiction_blocks_same_behavior_even_after_search(self):
        e=candidate();scope=e.freeze();rows=[(w,('wrong',)+trace(w)[1:]) for w in fresh(e)]
        self.assertFalse(e.audit(authority(),sign(scope,rows))['promoted'])
        self.assertIn(scope['behavior'],e.rejected_candidates);self.assertIsNone(e.predict(()))
        r=e.learn(trace,grant());self.assertIn(r['status'],('rejected_hypothesis','resource_exhausted'))
        self.assertRaises(ValueError,e.freeze)

    def test_world_model_plan_uses_discovered_behavior(self):
        e=candidate();self.assertEqual(e.plan((),'none',max_steps=5,work=100)['status'],'unverified_world_model')
        promote(e)
        key=next(k for k,v in e.concepts().items() if any(d['experiment']==() and d['outcome']=='zim' for d in v['definitions']))
        result=e.plan((),key,max_steps=5,work=100)
        self.assertEqual(len(result['actions']),2);self.assertEqual(trace(result['actions'])[-1],'zim')
        self.assertIsNone(e.plan((),key,max_steps=1,work=100)['actions'])
        self.assertEqual(e.plan((),key,max_steps=5,work=1)['status'],'resource_exhausted')

    def test_grounded_word_can_be_learned_and_planned_from_experiments(self):
        e=promote(candidate(RefinedGroundingEpisode));l=lexical(e)
        for n in range(6):
            for w in product(A,repeat=n):self.assertEqual(l.predict('sorn',w),word_target(w))
        p=l.plan('sorn',(),max_steps=12,work=1000)
        self.assertTrue(word_target(p['actions']));self.assertEqual(len(p['actions']),1)
        self.assertTrue(any(v['event']=='word_representation_expansion' for v in l.events))

    def test_ambiguous_unverified_word_abstains(self):
        e=promote(candidate());l=ConceptLexicon(e);l.fit('opaque',[((),True)])
        self.assertGreater(len(l.bindings['opaque']),1)
        self.assertIsNone(l.predict('opaque',()));self.assertIsNone(l.plan('opaque',(),max_steps=10,work=100)['actions'])
        q=l.propose('opaque',max_steps=10,work=100);self.assertIsNotNone(q);self.assertGreater(q['disagreement'],0)

    def test_word_audit_rejects_contradicted_meanings_and_replay(self):
        e=promote(candidate());l=ConceptLexicon(e);l.fit('bad',[((),True)])
        scope=l.freeze('bad');self.assertRaises(ValueError,l.audit,'bad',authority(),sign(scope,[((),1),(('vex',),1),(('nup',),1)]))
        words=fresh(e,3,31);rows=[(w,1-int(bool(l.draft_predict('bad',w)))) for w in words]
        self.assertFalse(l.audit('bad',authority(),sign(scope,rows))['promoted']);self.assertIsNone(l.predict('bad',()))
        self.assertRaises(ValueError,l.freeze,'bad');self.assertRaises(ValueError,l.fit,'bad',[(words[0],True)])

    def test_change_withdraws_world_and_word_and_restarts_without_old_truth(self):
        e=promote(candidate(RefinedGroundingEpisode));l=lexical(e)
        changed=lambda w:trace(w,transitions=((0,1),TRANS[1],TRANS[2],TRANS[3]))
        self.assertFalse(e.monitor(('vex','vex'),changed,grant()))
        self.assertEqual(e.status,'withdrawn');self.assertIsNone(e.predict(()));self.assertIsNone(l.predict('sorn',()))
        self.assertIsNone(l.plan('sorn',(),max_steps=8,work=100)['actions'])
        new=e.restart(seed=8);self.assertIsInstance(new,RefinedGroundingEpisode);self.assertEqual(new.suffixes,e.suffixes)
        self.assertIsNone(new.promoted);self.assertEqual(new.learn(changed,grant())['status'],'candidate')
        promote(new,changed);self.assertEqual(new.predict(('vex',)*12),changed(('vex',)*12))

    def test_adaptive_synthesis_receives_derived_grounded_state_examples(self):
        e=promote(candidate());r=e.synthesize_transition('vex',30000)
        self.assertFalse(r['promoted']);self.assertTrue(r['candidates']);self.assertLessEqual(r['evaluations'],30000)
        for t in r['candidates']:
            for x,y in r['examples']:self.assertEqual(evaluate(t,x,{}),y)

    def test_refinement_localizes_disagreement_without_hidden_oracle(self):
        # Fixture contains aliased outputs and nontrivial transitions.
        trans=((1,0),(2,4),(3,6),(4,1),(5,0),(6,2),(0,3));obs=('x','x','z','x','z','x','z')
        cb=lambda w:trace(w,trans,obs)
        e=promote(candidate(RefinedGroundingEpisode,seed=23,callback=cb),cb)
        self.assertTrue(any(v['event']=='localized_distinction' for v in e.events))
        self.assertEqual(e.predict(A*25),cb(A*25))

    def test_cli_stream_real_process_and_host_denial(self):
        commands=[{'command':'begin','key':'cli','actions':A,'seed':4,'probes':12},
                  {'command':'learn','grant':{'queries':1000,'actions':20000,'work':200000,'horizon':28}}]
        expected=[]
        def cb(w):expected.append(w);return trace(w)
        s=Session(cb);s.execute(commands[0]);r=s.execute(commands[1]);self.assertEqual(r['status'],'candidate')
        inputs=commands+[{'observations':trace(w)} for w in expected]+[{'command':'freeze'},{'command':'audit','receipts':[]},{'command':'predict','history':[]}]
        p=subprocess.run([sys.executable,'-m','ix_zero.grounding_cli'],input=''.join(json.dumps(v)+'\n' for v in inputs),text=True,encoding='utf-8',capture_output=True,timeout=30)
        self.assertEqual(p.returncode,0,p.stderr);rows=[json.loads(line) for line in p.stdout.splitlines()]
        self.assertEqual([tuple(v['actions']) for v in rows if v['event']=='experiment_request'],expected)
        self.assertTrue(any(v['event']=='error' and 'authority' in v['error'] for v in rows));self.assertIsNone(rows[-1]['result']['prediction'])
        p=subprocess.run([sys.executable,'-m','ix_zero.grounding_cli'],input=''.join(json.dumps(v)+'\n' for v in commands+[{'deny':True}]),text=True,encoding='utf-8',capture_output=True,timeout=30)
        self.assertEqual(p.returncode,0,p.stderr);self.assertEqual(json.loads(p.stdout.splitlines()[-1])['result']['status'],'resource_exhausted')

    def test_session_preserves_history_and_will_not_overwrite_ledger(self):
        s=Session(trace,authority());s.execute({'command':'begin','key':'first','actions':A})
        s.execute({'command':'begin','key':'second','actions':A,'strategy':'prefix'})
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'ledger.json';self.assertTrue(s.execute({'command':'save_ledger','path':str(path)})['saved'])
            content=json.loads(path.read_text(encoding='utf-8'));self.assertEqual(content['previous'][0]['episode'],'first');self.assertEqual(content['current']['episode'],'second')
            self.assertRaises(FileExistsError,s.execute,{'command':'save_ledger','path':str(path)})

if __name__=='__main__':unittest.main()

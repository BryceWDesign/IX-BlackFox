import tempfile
import unittest
from pathlib import Path
from ix_zero.initiative import objective, monitor_probe
from ix_zero.initiative_workspace import InitiativeWorkspace
from ix_zero.predictive_grounding import GroundedModel, ResourceStop
from test_development_workspace import AUTH, ground, trace, demonstrate, signed, TRANS, OUT, A


def model(outputs,rows,actions=('a','b','c')):
    return GroundedModel(actions,(),(),tuple(outputs),tuple(tuple(r) for r in rows),0)


def request(**kw):
    return {'observation':'s','goal_observation':'g','choices':{},'grant':{'horizon':5,'work':10000},**kw}


def tick(**kw):
    return {'command':'initiative_tick','grant':{'queries':4,'actions':128,'work':100000,'horizon':32,'probe_work':4096,**kw}}


class ObjectiveTests(unittest.TestCase):
    def test_all_choices_wrong_construct_composition(self):
        m=model(('s','m','g','bad'),((3,1,0),(3,1,2),(2,2,2),(3,3,3)))
        r=objective(m,request(choices={'A':['a'],'B':['b'],'C':['c']},forbidden_observations=['bad']))
        self.assertEqual(r['status'],'constructed_alternative');self.assertTrue(r['all_offered_rejected']);self.assertEqual(r['horizon'],2)
        self.assertEqual(r['policy'],('act','b',(('m',('act','c',(('g',('done',)),))),)))
        self.assertFalse(r['executed']);self.assertFalse(r['world_verified'])
    def test_hard_constraint_not_relaxed(self):
        m=model(('s','m','g','bad'),((3,1,0),(3,1,2),(2,2,2),(3,3,3)))
        r=objective(m,request(choices={'A':['a'],'B':['b'],'C':['c']},forbidden_actions=['c'],forbidden_observations=['bad']))
        self.assertEqual(r['status'],'no_model_plan_within_horizon');self.assertTrue(r['all_offered_rejected']);self.assertIsNone(r['policy'])
    def test_no_unsafe_intermediate_even_if_goal_reachable(self):
        m=model(('s','bad','g'),((1,0,0),(2,1,1),(2,2,2)))
        r=objective(m,request(choices={'A':['a','a']},forbidden_observations=['bad']))
        self.assertEqual(r['options']['A'],'hard_observation_conflict');self.assertEqual(r['status'],'no_model_plan_within_horizon')
    def test_improve_valid_offered_solution(self):
        m=model(('s','m','g'),((1,2,0),(2,1,1),(2,2,2)))
        r=objective(m,request(choices={'A':['a','a']}));self.assertEqual(r['status'],'constructed_alternative');self.assertEqual(r['horizon'],1);self.assertFalse(r['all_offered_rejected'])
    def test_keep_valid_optimal_choice(self):
        m=model(('s','m','g'),((1,2,0),(2,1,1),(2,2,2)))
        r=objective(m,request(choices={'A':['b']}));self.assertEqual(r['status'],'offered_plan');self.assertEqual(r['actions'],('b',))
    def test_belief_policy_must_cover_every_state(self):
        m=model(('s','s','left','right','g','bad'),((2,5,0),(3,5,1),(5,4,5),(5,5,4),(4,4,4),(5,5,5)))
        r=objective(m,request(choices={'A':['a','b'],'B':['a','c']},forbidden_observations=['bad']));self.assertEqual(r['status'],'constructed_alternative');self.assertEqual(r['horizon'],2);self.assertTrue(r['all_offered_rejected'])
        self.assertEqual(len(r['policy'][2]),2)
    def test_unknown_goal_and_budget_are_not_impossibility(self):
        m=model(('s','g'),((0,1,0),(1,1,1)))
        self.assertEqual(objective(m,request(goal_observation='unknown'))['status'],'unmodeled_goal')
        self.assertEqual(objective(m,request(grant={'horizon':2,'work':1},choices={'A':['a','a']}))['status'],'search_budget')
    def test_already_satisfied_empty_policy(self):
        m=model(('s','g'),((0,1,0),(1,1,1)))
        r=objective(m,request(goal_observation='s',grant={'horizon':0,'work':100}));self.assertEqual(r['policy'],('done',))
    def test_monitor_never_reuses_sealed_prefix(self):
        m=model(('s','m','g'),((1,0,0),(2,1,1),(2,2,2)))
        w,used=monitor_probe(m,{('a',)},{(0,'b'):1,(0,'c'):2},horizon=4,work=100)
        self.assertEqual(w,('b',));self.assertLessEqual(used,100)


class WorkspaceTests(unittest.TestCase):
    def test_objective_clarifies_instead_of_assuming_method_and_replays(self):
        def measure(kind,x):
            if kind=='trajectory':return trace(x)
            if kind=='objective_clarification':return {'goal_observation':'b'}
            raise ValueError('unexpected request')
        ws=InitiativeWorkspace(measure,AUTH);ground(ws)
        req={'command':'objective','observation':'a','requested_method':'q','choices':{'A':['q']},'grant':{'horizon':4,'work':10000}}
        self.assertEqual(ws.execute(req)['status'],'objective_clarification_required')
        req['clarify']=True;r=ws.execute(req);self.assertEqual(r['status'],'constructed_alternative');self.assertEqual(ws.journal[-1]['measurements'][0]['kind'],'objective_clarification')
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'checkpoint.json';h=ws.save(p)
            other=InitiativeWorkspace.load(p,lambda *_:self.fail('unexpected live measurement'),AUTH,expected_head=h)
            self.assertEqual(other.journal,ws.journal)
    def test_idle_monitor_detects_change_and_reopens(self):
        changed=False
        def measure(kind,x):
            if kind!='trajectory':raise ValueError('unexpected kind')
            y=trace(x)
            return ('changed',)+y[1:] if changed else y
        ws=InitiativeWorkspace(measure,AUTH);e=ground(ws)
        self.assertEqual(ws.execute(tick())['status'],'monitor_authorization_required')
        first=ws.execute(tick(allow_monitor=True));self.assertEqual(first['initiative'],'monitor');self.assertTrue(first['retained'])
        changed=True;second=ws.execute(tick(allow_monitor=True));self.assertFalse(second['retained']);self.assertIsNone(e.promoted)
        self.assertEqual(ws.execute(tick())['status'],'revision_authorization_required')
        self.assertEqual(ws.execute(tick(allow_revision=True))['initiative'],'reopen_grounding')
        self.assertEqual(ws.execute(tick(allow_revision=True))['initiative'],'grounding_inquiry')
        self.assertIsNone(ws.grounding.episode.promoted)
    def test_monitor_explores_rare_transition_and_invalidates_model(self):
        changed=False
        def measure(kind,x):
            if kind!='trajectory':raise ValueError('unexpected kind')
            s=0;y=[OUT[s]]
            for a in x:
                s=3 if changed and s==2 and a=='q' else TRANS[s][A.index(a)]
                y.append(OUT[s])
            return tuple(y)
        ws=InitiativeWorkspace(measure,AUTH);ground(ws);changed=True
        checks=[]
        for _ in range(12):
            r=ws.execute(tick(allow_monitor=True));checks.append(r)
            if not r.get('retained',True):break
        self.assertTrue(any(r.get('retained') is False for r in checks));self.assertIsNone(ws.grounding.episode.promoted)

    def test_unknown_concept_triggers_measurement_and_requires_fresh_audit(self):
        def measure(kind,x):
            if kind=='trajectory':return trace(x)
            if kind=='language_demonstration':return demonstrate(x)
            raise ValueError('unexpected request')
        ws=InitiativeWorkspace(measure,AUTH);ground(ws)
        req={'command':'interpret','input':[['foo'],[]]}
        self.assertEqual(ws.execute(req)['unknown_tokens'],['foo'])
        r=ws.execute(tick(allow_meaning=True));self.assertEqual(r['initiative'],'meaning_inquiry');self.assertEqual(ws.journal[-1]['measurements'][0]['kind'],'language_demonstration')
        self.assertIsNone(ws.execute(req)['actions'])
        for _ in range(4):ws.execute(tick(allow_meaning=True))
        scope=ws.execute({'command':'meaning_freeze','token':'foo'});bridge=ws.meanings[ws._meaning_key('foo')]['bridge'];fresh=[]
        for h in [('p','p','q'),('p','q','p'),('q','p','p'),('p','p','p','p')]:
            x=(('foo',),h)
            if x not in bridge.rows:fresh.append((x,demonstrate(x)))
        self.assertEqual(scope['meaning_token'],'foo');self.assertEqual(scope['workspace_generation'],1)
        self.assertTrue(ws.execute({'command':'meaning_audit','token':'foo','receipts':signed(scope,fresh)})['promoted'])
        self.assertEqual(ws.execute(req)['actions'],('p',))
        self.assertIsNone(ws.execute({'command':'interpret','input':[['foo','bar'],[]]})['actions'])
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'checkpoint.json';h=ws.save(p);other=InitiativeWorkspace.load(p,lambda *_:self.fail('live replay'),AUTH,expected_head=h)
            self.assertEqual(other.execute(req)['actions'],('p',))
        ground(ws)
        self.assertIsNone(ws.execute(req)['actions'])
        self.assertEqual(ws.grounding_generation,2)
    def test_measurement_denial_does_not_fabricate_evidence(self):
        def measure(kind,x):
            if kind=='trajectory':return trace(x)
            raise ResourceStop('denied')
        ws=InitiativeWorkspace(measure,AUTH);ground(ws)
        req={'command':'interpret','input':[['foo'],[]]};ws.execute(req)
        r=ws.execute(tick(allow_meaning=True));self.assertEqual(r['status'],'measurement_denied');self.assertIsNone(ws.execute(req)['actions'])
        self.assertFalse(ws.meanings[ws._meaning_key('foo')]['bridge'].rows)


if __name__=='__main__':unittest.main()

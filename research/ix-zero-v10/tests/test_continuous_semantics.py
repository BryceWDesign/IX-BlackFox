import copy,json,tempfile,unittest
from pathlib import Path
from fractions import Fraction
from ix_zero.continuous_semantics import ContinuousMemory,encode,encode_world,exact_solve,features,evaluate,normal_form
from ix_zero.adaptive import Authority,sign_measurements,digest
from ix_zero.continuous_cli import Session
from ix_zero.grounded_semantics import SemanticMemory,input_case
from tools.continuous_campaign import World,AUTH,KEYS,audit


def learned(seed=764930):
    w=World(seed);m=ContinuousMemory();train=w.labels([w.case() for _ in range(8)],'unchanged');ep=m.begin(w.verb,train,radius=30,seed=seed)
    ep.advance(w.observe,queries=16);r=audit(ep,w,[w.case(size=4) for _ in range(12)],'unchanged')
    if not r or not r['complete']:raise AssertionError('initial world fixture not fully acquired')
    return w,m,ep


def revise(w,m,law,queries=24):
    r=m.monitor(w.verb,lambda x:w.observe(x,law),queries=6,seed=19)
    if r['status']!='revision_started':raise AssertionError(r)
    ep=m.episodes[w.verb];ep.advance(lambda x:w.observe(x,law),queries=queries)
    return ep,audit(ep,w,[w.case(size=4) for _ in range(12)],law)


class ContinuousTests(unittest.TestCase):
    def test_exact_unique_and_rank_deficiency(self):
        self.assertEqual(exact_solve([[1,1],[1,3]],[1,2]),(Fraction(1,2),Fraction(1,2)))
        self.assertIsNone(exact_solve([[1,1],[2,2]],[1,2]));self.assertIsNone(exact_solve([[1],[1]],[1,2]))
    def test_native_prior_full_model_and_same_name_revision(self):
        w,m,ep=learned();old=copy.deepcopy(m.active[w.verb]);test=[w.case(spread=45,size=5) for _ in range(48)]
        self.assertTrue(all(m.predict(*x)==w.observe(x) for x in test))
        mon=m.monitor(w.verb,lambda x:w.observe(x,'difference'),queries=6);self.assertEqual(mon['status'],'revision_started')
        self.assertEqual(len(m.active[w.verb]),3);self.assertIsNone(m.predict(*test[0]));self.assertEqual(len(m.predict_parts(*test[0])),3)
        ep=m.episodes[w.verb];ep.advance(lambda x:w.observe(x,'difference'),queries=24);r=audit(ep,w,[w.case(size=4) for _ in range(12)],'difference')
        self.assertTrue(r['complete']);self.assertEqual(len(r['retained']),3);self.assertEqual(len(r['promoted_components']),1);self.assertEqual(r['revision'],2)
        self.assertTrue(all(m.active[w.verb][i]['id']==old[i]['id'] for i in r['retained']));self.assertTrue(all(m.predict(*x)==w.observe(x,'difference') for x in test))
    def test_exact_polynomial_world(self):
        w,m,_=learned(764933);ep,r=revise(w,m,'quadratic');self.assertTrue(r['complete'])
        self.assertTrue(any(rec['expr'][0]=='polynomial' for rec in m.active[w.verb].values()))
        for _ in range(40):
            x=w.case(spread=45,size=5);self.assertEqual(m.predict(*x),w.observe(x,'quadratic'))
    def test_rare_gate_is_found_and_repaired(self):
        w,m,_=learned(20010);ep,r=revise(w,m,'rare_change');self.assertTrue(r['complete']);self.assertTrue(any(rec['expr'][0]=='guarded' for rec in m.active[w.verb].values()))
        for u in (19,20,21,22,30,40):
            for v in (19,20,21,22,30,40):
                x=w.case();s,words=x;a,b=[n for n in words if n!=w.verb];s[a][w.f]=u;s[b][w.f]=v;self.assertEqual(m.predict(*x),w.observe(x,'rare_change'))
    def test_monitor_revisits_after_prior_unchanged_window(self):
        w,m,_=learned();self.assertEqual(m.monitor(w.verb,w.observe,queries=6)['status'],'consistent_on_monitored_inputs')
        self.assertEqual(m.monitor(w.verb,lambda x:w.observe(x,'rare_change'),queries=6)['status'],'revision_started')
    def test_nonlocal_change_withdraws_all(self):
        w,m,_=learned();r=m.monitor(w.verb,lambda x:w.observe(x,'nonlocal'),queries=6)
        self.assertEqual(r['status'],'representation_gap');self.assertFalse(m.active[w.verb]);self.assertIsNone(m.predict(*w.case()))
    def test_schema_change_fails_closed(self):
        w,m,_=learned();x=w.case();y=w.observe(x);y['new']={w.f:0,w.g:0};self.assertEqual(len(m.challenge(x,y)),4);self.assertIsNone(m.predict(*x))
    def test_work_stop_can_resume(self):
        w=World(950120);m=ContinuousMemory();e=m.begin(w.verb,w.labels([w.case() for _ in range(8)],'unchanged'),seed=1)
        self.assertEqual(e.advance(w.observe,queries=1,work=1)['status'],'resource_exhausted');self.assertEqual(e.queries,0)
        self.assertEqual(e.advance(w.observe,queries=16)['status'],'candidate');self.assertEqual(e.queries,16)
    def test_draft_not_executable_before_audit(self):
        w=World(764930);m=ContinuousMemory();e=m.begin(w.verb,w.labels([w.case() for _ in range(8)],'unchanged'),seed=764930);e.advance(w.observe,queries=16);e.freeze();self.assertIsNone(m.predict(*w.case()))
        with self.assertRaises(ValueError):e.audit(AUTH,[])
    def test_signed_scope_tampering_and_shared_roots(self):
        w=World(764930);m=ContinuousMemory();e=m.begin(w.verb,w.labels([w.case() for _ in range(8)],'unchanged'),seed=764930);e.advance(w.observe,queries=16);scope=e.freeze()
        rows=[[encode(x),encode_world(w.observe(x))] for x in [w.case() for _ in range(4)]];receipts=[sign_measurements(n,k,scope,rows) for n,k in KEYS.items()]
        bad=copy.deepcopy(receipts);bad[0]['signature']='0'*64
        with self.assertRaises(ValueError):e.audit(AUTH,bad)
        with self.assertRaises(ValueError):e.audit(Authority({n:(k,['same']) for n,k in KEYS.items()}),receipts)
        i=next(iter(e.draft));e.draft[i]['expr']=('const',999)
        with self.assertRaises(ValueError):e.audit(AUTH,receipts)
    def test_audit_renamed_development_collision(self):
        w=World(764930);m=ContinuousMemory();e=m.begin(w.verb,w.labels([w.case() for _ in range(8)],'unchanged'),seed=764930);e.advance(w.observe,queries=16);scope=e.freeze();c=next(iter(e.rows.values()))[0];s,words=c[0],c[1];mapping={n:'rename'+str(i) for i,n in enumerate(s)};x=[{mapping[n]:fs for n,fs in s.items()},[mapping.get(t,t) for t in words]];xs=[x,w.case(),w.case()];rows=[[encode(x),encode_world(w.observe(x))] for x in xs]
        with self.assertRaises(ValueError):e.audit(AUTH,[sign_measurements(n,k,scope,rows) for n,k in KEYS.items()])
    def test_audit_disagreement_partial_retention(self):
        w=World(764930);m=ContinuousMemory();e=m.begin(w.verb,w.labels([w.case() for _ in range(8)],'unchanged'),seed=764930);e.advance(w.observe,queries=16);scope=e.freeze();xs=[w.case() for _ in range(4)];rows=[[encode(x),encode_world(w.observe(x))] for x in xs];corrupt=copy.deepcopy(rows);c=input_case(xs[0]);n=c[4][1];y=w.observe(xs[0]);y[n][w.f]+=1;corrupt[0][1]=encode_world(y)
        receipts=[sign_measurements('local-a',KEYS['local-a'],scope,rows),sign_measurements('local-b',KEYS['local-b'],scope,corrupt)];r=e.audit(AUTH,receipts);self.assertFalse(r['complete']);self.assertEqual(len(r['rejected']),1);self.assertEqual(len(m.active[w.verb]),3)
    def test_reinvestigation_after_partial_audit_uses_new_development(self):
        w=World(764930);m=ContinuousMemory();e=m.begin(w.verb,w.labels([w.case() for _ in range(8)],'unchanged'),seed=764930);e.advance(w.observe,queries=16);scope=e.freeze();xs=[w.case() for _ in range(4)];rows=[[encode(x),encode_world(w.observe(x))] for x in xs];corrupt=copy.deepcopy(rows);c=input_case(xs[0]);y=w.observe(xs[0]);y[c[4][1]][w.f]+=1;corrupt[0][1]=encode_world(y)
        r=e.audit(AUTH,[sign_measurements('local-a',KEYS['local-a'],scope,rows),sign_measurements('local-b',KEYS['local-b'],scope,corrupt)]);self.assertFalse(r['complete']);self.assertEqual(len(m.active[w.verb]),3)
        r=m.reinvestigate(w.verb,w.observe,queries=6,seed=9);self.assertEqual(r['status'],'revision_started');self.assertEqual(r['retained_development_rows'],24);e=m.episodes[w.verb];e.advance(w.observe,queries=8);r=audit(e,w,[w.case(size=4) for _ in range(12)],'unchanged');self.assertTrue(r['complete']);self.assertEqual(len(r['retained']),3)
    def test_new_evidence_cancels_frozen_scope(self):
        w,m,_=learned();m.monitor(w.verb,lambda x:w.observe(x,'difference'),queries=6);e=m.episodes[w.verb];e.advance(lambda x:w.observe(x,'difference'),queries=24);e.freeze();x=w.case();m.challenge(x,w.observe(x,'difference'));self.assertIsNone(e.scope);self.assertIsNone(e.draft)
    def test_model_identity_and_planning(self):
        w,m,_=learned();r=m.invariants(w.verb);self.assertEqual(r['status'],'algebraic_model_identities');self.assertTrue(any(len(x['components'])==1 for x in r['identities']))
        x=w.case();s=x[0];a,b=[z for z in x[1] if z!=w.verb];g={b:{w.f:s[a][w.f]}};p=m.plan(s,g,depth=2);self.assertEqual(p['status'],'predicted_goal');y=s
        for words in p['actions']:y=w.observe([y,words])
        self.assertEqual(y[b][w.f],g[b][w.f])
    def test_original_memory_still_rejects_same_name(self):
        from ix_zero.semantic_experiment import Environment,packet,LiveMeasurements
        w=Environment(351200);m=SemanticMemory();tr,p,a,h=packet(w,0);m.learn(tr,LiveMeasurements(w,p),LiveMeasurements(w,a))
        with self.assertRaises(ValueError):m.learn(tr,LiveMeasurements(w,p),LiveMeasurements(w,a))
    def test_checkpoint_replays_signed_evidence_and_detects_tampering(self):
        w=World(764930);s=Session(w.observe,AUTH);name=w.verb
        s.execute({'command':'begin','name':name,'train':w.labels([w.case() for _ in range(8)],'unchanged'),'options':{'seed':764930}})
        s.execute({'command':'advance','name':name,'grant':{'queries':16}});scope=s.execute({'command':'freeze','name':name});rows=[[encode(x),encode_world(w.observe(x))] for x in [w.case(size=4) for _ in range(12)]]
        r=s.execute({'command':'audit','name':name,'receipts':[sign_measurements(n,k,scope,rows) for n,k in KEYS.items()]});self.assertTrue(r['complete']);x=w.case()
        with tempfile.TemporaryDirectory() as d:
            f=Path(d,'c.json');head=s.save(f);t=Session.load(f,lambda x:(_ for _ in ()).throw(AssertionError('live I/O on replay')),AUTH,expected_head=head);self.assertEqual(digest(t.memory.ledger()),digest(s.memory.ledger()));self.assertEqual(t.memory.predict(*x),w.observe(x))
            record=json.loads(f.read_text());record['payload']['state']='bad';f.write_text(json.dumps(record))
            with self.assertRaises(ValueError):Session.load(f,w.observe,AUTH)
    def test_cross_concept_dependency_propagates(self):
        # Acquire a rare guarded law through experience, then reuse it under
        # a new opaque verb. The second learner has no prior base for synthesis.
        w,m,_=learned(20010);ep,r=revise(w,m,'rare_change');self.assertTrue(r['complete']);oldname=w.verb;source=next(i for i,r in m.active[oldname].items() if r['expr'][0]=='guarded');source_id=m.active[oldname][source]['id']
        w.verb='other';train=[]
        for i in range(12):
            x=w.case();a,b=[n for n in x[1] if n!=w.verb];x[0][a][w.f]=25+i%4;x[0][b][w.f]=24+i%5 if i%2 else 10-i;train.append([x,w.observe(x,'rare_change')])
        e=m.begin(w.verb,train,radius=30,seed=3);e.advance(lambda x:w.observe(x,'rare_change'),queries=24);r=audit(e,w,[w.case(size=4) for _ in range(12)],'rare_change');self.assertTrue(r['complete']);self.assertEqual(m.active['other'][source]['origin'],source_id)
        w.verb=oldname;x=w.case();a,b=[n for n in x[1] if n!=w.verb];x[0][a][w.f]=29;x[0][b][w.f]=29;m.challenge(x,w.observe(x,'unchanged'));self.assertNotIn(source,m.active[oldname]);self.assertNotIn(source,m.active['other'])

if __name__=='__main__':unittest.main()

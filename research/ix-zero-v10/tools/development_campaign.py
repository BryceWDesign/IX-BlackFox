"""Frozen authored developmental diagnostics. No external benchmark claim.

The environment, private fixture laws, signatures and heldout scorer belong to
this harness, not the runtime. All signed roots are simulated. No heldout
outcome is passed to candidate selection. All arms and failures are retained.
"""
import argparse
import copy
import json
from itertools import product
from pathlib import Path
import random
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from ix_zero.adaptive import Authority,canonical,digest,sign_measurements
from ix_zero.developmental_inquiry import ProbeSpace,AcquisitionMemory
from ix_zero.development_workspace import DevelopmentWorkspace
from ix_zero.predictive_grounding import Grant
from ix_zero.grounding_refinement import RefinedGroundingEpisode
from ix_zero.semantic_bridge import SemanticBridge,contingent_plan,evaluate_policy
from ix_zero.numeric_bridge import NumericBridge
from ix_zero import continuous_semantics as cs,grounded_semantics as gs
from tools.grounding_campaign import World

KEYS={'fixture-1':b'1'*32,'fixture-2':b'2'*32}
AUTH=Authority({n:(k,[n]) for n,k in KEYS.items()})
def signed(scope,rows):return [sign_measurements(n,k,scope,rows) for n,k in KEYS.items()]
def scores(rows):return {k:sum(r['outcome']==k for r in rows) for k in ('correct','wrong','abstain')}

def world(seed,family):
    r=random.Random(seed);a=tuple('a'+str(r.randrange(10**6)) for _ in range(3));obs=tuple('o'+str(r.randrange(10**6)) for _ in range(3));n=6
    if family=='cycle':
        trans=tuple(((i+1)%n,(i+2)%n,r.randrange(n)) for i in range(n));ys=tuple(obs[i%3] for i in range(n))
    else:
        trans=tuple(((i+1)%n,i^1,r.randrange(n)) for i in range(n));ys=tuple(obs[i//2] for i in range(n))
    return World(a,ys,trans)

def language_trial(seed,family):
    r=random.Random(seed+1);w=world(seed,family);vocab=tuple('w'+str(r.randrange(10**6)) for _ in range(5));lex=dict(zip(vocab,[(w.actions[i],) for i in range(3)]+[(w.actions[0],),()]));direction=r.choice((1,-1))
    def action(x):return tuple(a for t in (x[0] if direction==1 else x[0][::-1]) for a in lex[t])
    def demonstrate(x):return w.trace(action(x),w.state(x[1]))
    def fresh(length,count):
        result=[]
        while len(result)<count:
            x=(tuple(r.choice(vocab) for _ in range(length)),tuple(r.choice(w.actions) for _ in range(r.randint(4,8))))
            if x not in result:result.append(x)
        return result
    auditx=fresh(4,8);held=fresh(5,48)
    def measure(kind,x):
        if kind=='trajectory':return w.trace(x)
        if kind=='language_demonstration':
            if x in auditx or x in held:raise ValueError('reserved outcome')
            return demonstrate(x)
        raise ValueError('unsupported measurement')
    ws=DevelopmentWorkspace(measure,AUTH)
    def g(cmd,**kw):return ws.execute({'command':'grounding','request':{'command':cmd,**kw}})
    g('begin',key=f'{family}-{seed}',actions=w.actions,seed=seed,probes=48)
    g('learn',grant={'queries':2500,'actions':60000,'work':500000,'horizon':35});e=ws.grounding.episode
    if e.status=='candidate':
        scope=g('freeze');xs=[]
        while len(xs)<5:
            x=tuple(r.choice(w.actions) for _ in range(34))
            if x not in e.cache and x not in xs:xs.append(x)
        g('audit',receipts=signed(scope,[(x,w.trace(x)) for x in xs]))
    initial=[(( (t,), ()),demonstrate(((t,),()))) for t in vocab];arms={}
    if e.promoted is not None:
        # The passive control gets the same initial demonstrations and same
        # audit/heldout sets, but no additional developmental observations.
        for active in (False,True):
            b=SemanticBridge(e);b.fit(initial,work=100000)
            qs=[]
            if active:
                for _ in range(8):
                    x=b.propose(limit=256)
                    if x is None:break
                    qs.append((x,demonstrate(x)));b.fit([qs[-1]],work=100000)
                    if b.status!='candidate':break
            audit=None
            if b.status=='candidate':audit=b.audit(AUTH,signed(b.freeze(),[(x,demonstrate(x)) for x in auditx]))
            rows=[]
            for x in held:
                p=b.compile(x);a=p.get('actions');correct=a==action(x) and p.get('predicted_trace')==demonstrate(x)
                rows.append({'input':x,'prediction':a,'expected_actions':action(x),'predicted_trace':p.get('predicted_trace'),'actual_trace':demonstrate(x),'outcome':'correct' if correct else 'abstain' if a is None else 'wrong'})
            arms['active' if active else 'passive']={'queries':qs,'audit':audit,'report':b.report(),'rows':rows,**scores(rows)}
    return {'family':family,'seed':seed,'world':{'actions':w.actions,'outputs':w.outputs,'transitions':w.transitions},'equivalent':w.equivalent(e.promoted),'grounding':e.report(),'lexicon':lex,'direction':direction,'initial':initial,'audit_inputs':auditx,'arms':arms,'held':held}

def numeric_trial(seed,family):
    r=random.Random(seed);seen=set();verb='z'+str(seed);mod=r.choice((3,5,7,9));shift=r.choice((-3,-2,2,3));bias=r.choice((-2,-1,1,2))
    def raw(v):return [{'aa':{'f':v[0],'g':v[1]},'bb':{'f':v[2],'g':v[3]},'cc':{'f':2,'g':-2}},['aa',verb,'bb']]
    def features(x):return cs.features(gs.input_case(x))
    def observe(x):
        a,b,c,d=features(x);y=copy.deepcopy(x[0]);y['bb']['f']=a*c+shift*b+bias
        y['aa']['g']=(b+d)%mod if family=='remainder' else (b^d)
        return y
    def fresh(n,rad):
        xs=[]
        while len(xs)<n:
            v=tuple(r.randint(-rad,rad) for _ in range(4))
            if v not in seen:seen.add(v);xs.append(raw(v))
        return xs
    held=fresh(48,35);audit2=fresh(10,30);audit1=fresh(10,30);train=fresh(12,20);reserved={features(x) for x in held+audit1+audit2};measurements=[]
    def measure(x):
        if features(x) in reserved:raise ValueError('reserved observation')
        y=observe(x);measurements.append((x,y));return y
    def audit(scope,xs):return signed(scope,[(cs.encode(x),cs.encode_world(observe(x))) for x in xs])
    m=cs.ContinuousMemory();e=m.begin(verb,[(x,observe(x)) for x in train],radius=20,seed=seed);e.advance(measure,queries=10)
    ca=e.audit(AUTH,audit(e.freeze(),audit1)) if e.status=='candidate' else None
    b=None;br=None
    if ca is not None and not ca['complete']:
        b=NumericBridge(m,verb);b.search(work=800000)
        if b.terms:br=b.audit(AUTH,audit(b.freeze(),audit2))
    arms={}
    for label in ('continuous','bridge'):
        rows=[]
        for x in held:
            actual=observe(x);p=m.predict(*x) if label=='continuous' or b is None else b.predict(*x)
            rows.append({'input':x,'expected':actual,'prediction':p,'outcome':'correct' if p==actual else 'abstain' if p is None else 'wrong'})
        arms[label]={'rows':rows,**scores(rows)}
    return {'seed':seed,'family':family,'oracle':{'mod':mod,'shift':shift,'bias':bias},'train':[(x,observe(x)) for x in train],'measurements':measurements,'audit1':[(x,observe(x)) for x in audit1],'audit2':[(x,observe(x)) for x in audit2],'continuous_audit':ca,'bridge_audit':br,'bridge_report':None if b is None else b.report(),'bridge_events':[] if b is None else b.events,'arms':arms}

def space(seed,family):
    r=random.Random(seed);n=8;columns={};costs={}
    for i in range(8):
        p=f'p{i}';columns[p]=tuple(r.randrange(2 if family=='binary' else 3) for _ in range(n));costs[p]=r.randint(1,8)
    # Identity probes ensure each hypothesis is distinguishable; expensive
    # observations can be avoided by a good acquisition program.
    columns['direct']=tuple(range(n));costs['direct']=r.randint(12,20)
    return ProbeSpace(range(n),columns,costs=costs)

def acquisition_campaign():
    training=[space(s,'binary') for s in range(841000,841016)];a=AcquisitionMemory();development=a.develop(training,policy_work=250000,synthesis_work=20_000_000)
    runs=[]
    for family,seeds in (('binary',range(842000,842012)),('ternary',range(843000,843012))):
        for seed in seeds:
            s=space(seed,family);opt=s.exact_policy(work=250000);arms={}
            for name,program,tree in [('greedy',None,None),('entropy',(0,1,0,0),None),('cost_only',(0,0,0,1),None),('cost_balanced',(1,0,0,1),None),('learned',a.program,None),('exact',None,opt['tree'])]:
                rows=[]
                for target in s.hypotheses:
                    result=s.investigate(lambda p:s.columns[s.probes.index(p)][target],queries=8,cost=100,strategy=program,tree=tree)
                    rows.append({'target':target,'result':result,'correct':result['survivors']==[target]})
                arms[name]={'rows':rows,'correct':sum(x['correct'] for x in rows),'cost':sum(x['result']['cost'] for x in rows),'queries':sum(x['result']['queries'] for x in rows)}
            runs.append({'family':family,'seed':seed,'columns':s.columns,'costs':s.costs,'exact_work':opt['work'],'arms':arms})
    return {'training_seeds':list(range(841000,841016)),'development':development,'runs':runs}

def planning_campaign():
    # Reachable observation-conditioned branch; action names and branch labels
    # differ by seed. The candidate receives an audited model, never fixture state.
    rows=[]
    for seed in range(844000,844008):
        r=random.Random(seed);a=tuple('a'+str(r.randrange(10**7)) for _ in range(3));o=tuple('o'+str(r.randrange(10**7)) for _ in range(5))
        # Reset state 0, first two indistinguishable; third action reaches state 1.
        w=World(a,(o[0],o[0],o[1],o[2],o[3],o[4]),((2,5,1),(3,5,1),(4,5,5),(5,4,5),(4,4,4),(5,5,5)))
        e=RefinedGroundingEpisode(str(seed),a,seed=seed,probes=48);e.learn(w.trace,Grant(3000,60000,500000,35))
        # Grounding learns behavior of resettable world, but an absorbing branch
        # may be unreachable from another actual start; belief policy is separate.
        if e.status=='candidate':
            xs=[]
            while len(xs)<5:
                x=tuple(r.choice(a) for _ in range(34))
                if x not in e.cache and x not in xs:xs.append(x)
            e.audit(AUTH,signed(e.freeze(),[(x,w.trace(x)) for x in xs]))
        p=None;verified=[];fixed=[]
        if e.promoted:
            m=e.promoted;starts=[i for i,y in enumerate(m.outputs) if y==o[0]];goals=[i for i,y in enumerate(m.outputs) if y==o[3]];p=contingent_plan(m,starts,goals,horizon=2,work=5000)
            if p['policy']:
                for s in (0,1):
                    state=s;policy=p['policy']
                    for _ in range(2):
                        if policy[0]=='done':break
                        state=w.state((policy[1],),state);policy=dict(policy[2]).get(w.outputs[state]);
                        if policy is None:break
                    verified.append(state==4 and policy is not None and policy[0]=='done')
            for k in range(3):
                for path in product(a,repeat=k):
                    if all(w.state(path,start)==4 for start in (0,1)):fixed.append(path)
        rows.append({'seed':seed,'equivalent':w.equivalent(e.promoted),'report':e.report(),'policy':p,'actual_goal_outcomes':verified,'open_loop_solutions':fixed})
    return rows

def campaign():
    return {'protocol':'development-v8-initial-1','language':[language_trial(845000+i,f) for i,f in enumerate(('cycle','branch','cycle','branch','cycle','branch'))],
            'numeric':[numeric_trial(846000+i,f) for i,f in enumerate(('remainder','xor','remainder','xor'))],
            'acquisition':acquisition_campaign(),'planning':planning_campaign()}

def summary(d):
    out={}
    for k in ('language','numeric'):
        out[k]={}
        for row in d[k]:
            for a,r in row['arms'].items():
                t=out[k].setdefault(a,dict(correct=0,wrong=0,abstain=0,worlds=0));t['worlds']+=1
                for m in ('correct','wrong','abstain'):t[m]+=r[m]
    out['acquisition']={}
    for row in d['acquisition']['runs']:
        for a,r in row['arms'].items():
            t=out['acquisition'].setdefault(row['family'],{}).setdefault(a,dict(correct=0,cost=0,queries=0))
            for m in t:t[m]+=r[m]
    out['planning']={'worlds':len(d['planning']),'equivalent':sum(x['equivalent'] is True for x in d['planning']),'verified_goals':sum(sum(x['actual_goal_outcomes']) for x in d['planning']),'fixed_solutions':sum(bool(x['open_loop_solutions']) for x in d['planning'])}
    return out

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',required=True);a=p.parse_args();d=campaign();d['summary']=summary(d);Path(a.out).write_bytes(canonical(d)+b'\n');print(json.dumps(d['summary'],indent=2))

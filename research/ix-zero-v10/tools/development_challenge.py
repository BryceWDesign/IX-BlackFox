"""Out-of-family and conflicting-evidence diagnostics for developmental bridges.

The learner never receives the hidden law selector, alternative outcomes, or
heldout labels before its candidate and audit scope have been frozen.
"""
import argparse
import copy
import json
from pathlib import Path
import random
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from ix_zero import continuous_semantics as cs,grounded_semantics as gs
from ix_zero.adaptive import canonical
from ix_zero.numeric_bridge import NumericBridge
from ix_zero.semantic_bridge import SemanticBridge,contingent_plan
from ix_zero.predictive_grounding import GroundedModel,Grant
from ix_zero.grounding_refinement import RefinedGroundingEpisode
from tools.development_campaign import AUTH,KEYS,signed,scores,world
from ix_zero.adaptive import sign_measurements


def numeric(seed,family):
    r=random.Random(seed);seen=set();verb='z'+str(seed);conflicts=[]
    def raw(v):return [{'aa':{'f':v[0],'g':v[1]},'bb':{'f':v[2],'g':v[3]},'cc':{'f':2,'g':-2}},['aa',verb,'bb']]
    def features(x):return cs.features(gs.input_case(x))
    def observe(x):
        a,b,c,d=features(x);y=copy.deepcopy(x[0]);y['bb']['f']=a*c-2*b+1
        if family=='division':y['aa']['g']=b//(abs(d)+1)
        elif family=='nested':y['aa']['g']=((b+d)%5)^((a+c)%7)
        elif family=='corruption':y['aa']['g']=(b+d)%5
        elif family=='nonlocal':y['cc']['f']=a+c
        return y
    def fresh(n,rad):
        xs=[]
        while len(xs)<n:
            v=tuple(r.randint(-rad,rad) for _ in range(4))
            if v not in seen:seen.add(v);xs.append(raw(v))
        return xs
    held=fresh(32,35);audit1=fresh(8,30);audit2=fresh(8,30);train=fresh(12,20);reserved={features(x) for x in held+audit1+audit2};measured=[]
    def measure(x):
        if features(x) in reserved:raise ValueError('reserved observation')
        y=observe(x);measured.append((x,y));return y
    def audit(scope,xs,corrupt=False):
        rows=[(cs.encode(x),cs.encode_world(observe(x))) for x in xs]
        receipts=[]
        for j,(name,key) in enumerate(KEYS.items()):
            rr=copy.deepcopy(rows)
            if corrupt and j==1:
                y=observe(xs[0]);y['aa']['g']+=1;rr[0]=(rr[0][0],cs.encode_world(y));conflicts.append(rr[0])
            receipts.append(sign_measurements(name,key,scope,rr))
        return receipts
    m=cs.ContinuousMemory();b=None;status=None;ca=None;br=None
    try:
        e=m.begin(verb,[(x,observe(x)) for x in train],radius=20,seed=seed)
        e.advance(measure,queries=10)
        if e.status=='candidate':
            ca=e.audit(AUTH,audit(e.freeze(),audit1))
            if not ca['complete']:
                b=NumericBridge(m,verb);b.search(work=350000)
                if b.terms:br=b.audit(AUTH,audit(b.freeze(),audit2,corrupt=family=='corruption'))
        status=e.status if b is None else b.status
    except ValueError as exc:status='rejected: '+str(exc)
    rows=[]
    for x in held:
        actual=observe(x);p=b.predict(*x) if b is not None else m.predict(*x) if verb in m.schemas else None
        rows.append({'input':x,'expected':actual,'prediction':p,'outcome':'correct' if p==actual else 'abstain' if p is None else 'wrong'})
    return {'family':family,'seed':seed,'status':status,'continuous_audit':ca,'bridge_audit':br,'bridge_report':None if b is None else b.report(),'train':[(x,observe(x)) for x in train],'measurements':measured,'audit1':[(x,observe(x)) for x in audit1],'audit2':[(x,observe(x)) for x in audit2],'corrupted_votes':conflicts,'rows':rows,**scores(rows)}


def language(seed):
    r=random.Random(seed);w=world(seed,'branch');e=RefinedGroundingEpisode(str(seed),w.actions,seed=seed,probes=48);e.learn(w.trace,Grant(2500,60000,500000,35))
    if e.status!='candidate':return {'status':e.status,'promoted':False}
    xs=[]
    while len(xs)<5:
        x=tuple(r.choice(w.actions) for _ in range(34))
        if x not in e.cache and x not in xs:xs.append(x)
    e.audit(AUTH,signed(e.freeze(),[(x,w.trace(x)) for x in xs]))
    if e.promoted is None:return {'status':e.status,'promoted':False}
    # Meaning depends on the context, outside the fixed lexical expansion family.
    def teacher(x):
        tokens,h=x;state=w.state(h);a=w.actions[0] if not h else w.actions[1]
        return w.trace((a,)*len(tokens),state)
    b=SemanticBridge(e);dev=[((('opaque',),()),teacher((('opaque',),())))];b.fit(dev,work=10000)
    scope=b.freeze();auditx=[(('opaque',)*k,(w.actions[0],)*i) for k,i in ((2,1),(3,2),(4,3),(5,4))];audit=b.audit(AUTH,signed(scope,[(x,teacher(x)) for x in auditx]));rows=[]
    for x in [(('opaque',)*2,()),(('opaque',),w.actions), (('unseen',),())]:rows.append({'input':x,'result':b.compile(x)})
    return {'status':b.status,'promoted':audit['promoted'],'development':dev,'audit':[(x,teacher(x)) for x in auditx],'rows':rows}

def campaign():
    return {'protocol':'development-v8-negative-1','numeric':[numeric(847100+i,f) for i,f in enumerate(('division','nested','corruption','nonlocal'))],'language':language(848000),
            'impossible_policy':contingent_plan(GroundedModel(('p',),(),(),('x','x','goal'),((2,),(1,),(2,)),0),[0,1],[2],horizon=4,work=100)}
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',required=True);a=p.parse_args();d=campaign();Path(a.out).write_bytes(canonical(d)+b'\n');print(json.dumps({'numeric':[{k:r[k] for k in ('family','status','correct','wrong','abstain')} for r in d['numeric']],'language_status':d['language']['status'],'language_promoted':d['language']['promoted'],'impossible_policy':d['impossible_policy']},indent=2))

"""Frozen authored reference-acquisition comparison; no holdout labels in learning."""
import argparse, hashlib, json, random, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from ix_zero.adaptive import Authority,canonical,sign_measurements
from ix_zero.reference_learning import ReferenceEpisode,ReferenceExperience
from ix_zero.transfer_inquiry import search
from ix_zero import structural as st
R=ROOT/'results/v8_reference'
FAMILIES=('numeric','sequence','state','conditional')
TRAIN=tuple((FAMILIES[i%4],98101+i) for i in range(8))
TEST=tuple((f,98200+i*4+j) for i,f in enumerate(FAMILIES) for j in range(4))
ARMS=('discovery','supplied','condensed','selective_cost','fixed_manual','fixed_brief','acquired')
BYTES=1550;QUERIES=8;WORK=100000;AUDIT=8;HELD=24;POOL=16
A=('arg',);C=lambda x:('const',x);G=lambda i:('get',A,C(i))
KEYS={'fixture_a':b'a'*32,'fixture_b':b'b'*32};AUTH=Authority({k:(v,[k]) for k,v in KEYS.items()})

def fixture(f,seed):
    r=random.Random(seed);n=r.randint(3,8);m=r.randint(2,5)
    target,helper,dummy=[f'term_{r.randrange(10**7):07}' for _ in range(3)]
    h=lambda t:('call',helper,t)
    if f=='numeric':
        root=('add',h(A),C(m));base=('mul',G(0),('sub',G(1),C(n)))
        wrongroot=('sub',h(A),C(m));wrongbase=('mul',G(0),('add',G(1),C(n)))
        def law(x):return x[0]*(x[1]-n)+m
        def sample():return (r.randint(-40,40),r.randint(-40,40))
    elif f=='sequence':
        root=('concat',h(A),('pair',('last',G(0)),('first',G(1))));base=('reverse',('concat',G(0),G(1)))
        wrongroot=('concat',h(A),('pair',('first',G(0)),('last',G(1))));wrongbase=('concat',G(0),G(1))
        def law(x):return tuple(reversed(x[0]+x[1]))+(x[0][-1],x[1][0])
        def sample():return tuple(tuple(f'w{r.randrange(12)}' for _ in range(r.randint(2,5))) for _ in range(2))
    elif f=='state':
        root=('tuple',h(A),('mod',('add',G(1),G(2)),C(n)));base=('max',('sub',G(0),G(2)),C(0))
        wrongroot=('tuple',h(A),('mod',('sub',G(1),G(2)),C(n)));wrongbase=('max',('add',G(0),G(2)),C(0))
        def law(x):return (max(x[0]-x[2],0),(x[1]+x[2])%n)
        def sample():return tuple(r.randint(0,40) for _ in range(3))
    else:
        root=('if',('lt',G(0),C(0)),h(A),('add',G(0),G(1)));base=('floordiv',('mul',G(1),C(n)),G(2))
        wrongroot=('if',('lt',G(0),C(0)),h(A),('sub',G(0),G(1)));wrongbase=('floordiv',('mul',G(1),C(m)),G(2))
        def law(x):return x[1]*n//x[2] if x[0]<0 else x[0]+x[1]
        def sample():return (r.randint(-35,35),r.randint(-35,35),r.randint(2,9))
    xs=[]
    while len(xs)<POOL+AUDIT+HELD:
        x=sample()
        if x not in xs:xs.append(x)
    cards={};catalog=[];curated=[]
    def add(concept,kind,t,explanation):
        k=f'card_{r.randrange(10**8):08}'
        if k in cards:raise AssertionError('duplicate card')
        v={'concept':concept,'expression':t,'explanation':explanation};cards[k]=v
        catalog.append({'id':k,'concept':concept,'kind':kind,'bytes':len(canonical(v))});return k
    shifted=seed>=98200 and (seed-98200)%4>=2
    for j,(name,correct,wrong) in enumerate(((target,root,wrongroot),(helper,base,wrongbase))):
        brief_ok=((seed+j)%3==0) if not shifted else ((seed+j)%3!=0)
        manual_ok=((seed+j)%7!=0) if not shifted else ((seed+j)%3==0)
        b=add(name,'brief',correct if brief_ok else wrong,'Short definition.')
        d=add(name,'manual',correct if manual_ok else wrong,'Technical reference. '+('The definition is subject to its stated input representation. '*4))
        e=add(name,'example',correct,'Worked explanation. '+('The operator composes the stated intermediate representation. '*8))
        curated.append(b if brief_ok else d if manual_ok else e)
    for j in range(6):add(f'{dummy}_{j}','brief',('add',A,C(j)),'Unrelated definition. '+('Separate topic. '*6))
    r.shuffle(catalog)
    return target,cards,catalog,curated,xs,law,shifted

def run_reference(f,seed,arm,policy=None):
    target,cards,catalog,curated,xs,law,shifted=fixture(f,seed)
    e=ReferenceEpisode(str(seed),target,catalog,xs[:POOL],policy=policy);read=cards.__getitem__
    if arm in ('supplied','condensed'):
        ids=[v['id'] for v in catalog] if arm=='supplied' else curated
        e.supply(ids,read,byte_budget=BYTES)
    r=e.tick(read,lambda _,x:law(x),byte_budget=BYTES if arm not in ('supplied','condensed') else 1,queries=QUERIES,work=WORK)
    audit=None
    if r['status']=='candidate':
        scope=e.freeze();rows=[(x,law(x)) for x in xs[POOL:POOL+AUDIT]]
        audit=e.audit(AUTH,[sign_measurements(k,v,scope,rows) for k,v in KEYS.items()])
    predictions=[(x,law(x),e.predict(x)) for x in xs[POOL+AUDIT:]]
    return e,{'arm':arm,'family':f,'seed':seed,'shifted':shifted,'result':e.report(),'audit':audit,'events':e.events,'predictions':predictions,'correct':sum(y==p for _,y,p in predictions),'wrong':sum(p is not None and p!=y for _,y,p in predictions),'abstain':sum(p is None for _,_,p in predictions),'reads':len(e.attempted),'bytes':e.bytes,'queries':e.queries,'work':e.work,'promoted':e.promoted is not None}

def discovery(f,seed):
    _,_,_,_,xs,law,shifted=fixture(f,seed)
    observed={x:law(x) for x in xs[:QUERIES]};r=search(observed,work=WORK)
    t=r['terms'][0] if r['terms'] else None
    audit=[(x,law(x),st.evaluate(t,x,{}) if t else None) for x in xs[POOL:POOL+AUDIT]]
    good=t is not None and all(y==p for _,y,p in audit)
    predictions=[(x,law(x),st.evaluate(t,x,{}) if good else None) for x in xs[POOL+AUDIT:]]
    return {'arm':'discovery','family':f,'seed':seed,'shifted':shifted,'term':t,'development':list(observed.items()),'audit':audit,'predictions':predictions,'correct':sum(y==p for _,y,p in predictions),'wrong':sum(p is not None and p!=y for _,y,p in predictions),'abstain':sum(p is None for _,_,p in predictions),'reads':0,'bytes':0,'queries':QUERIES,'work':r['work'],'promoted':good}

def summarize(rows):
    return {a:{k:sum(r[k] for r in rows if r['arm']==a) for k in ('correct','wrong','abstain','reads','bytes','queries','work','promoted')} for a in ARMS}

def campaign():
    experience=ReferenceExperience();training=[]
    for f,seed in TRAIN:
        e,r=run_reference(f,seed,'selective_cost');training.append(r);experience.record(e)
    frozen=experience.freeze();rows=[]
    for f,seed in TEST:
        rows.append(discovery(f,seed))
        for a in ARMS[1:]:
            p=frozen['policy'] if a=='acquired' else {'manual':1000} if a=='fixed_manual' else {'brief':1000} if a=='fixed_brief' else None
            _,r=run_reference(f,seed,a,p);rows.append(r)
    summary=summarize(rows);a=summary['acquired'];controls=[summary[k] for k in ('selective_cost','fixed_manual','fixed_brief')]
    supported=all(a['correct']>=c['correct'] and a['wrong']<=c['wrong'] and a['bytes']<=c['bytes'] and a['queries']<=c['queries'] and (a['correct']>c['correct'] or a['bytes']<c['bytes'] or a['queries']<c['queries']) for c in controls)
    return {'protocol':'reference-acquisition-v1','training':training,'frozen_policy':frozen,'prospective':rows,'summary':summary,'by_regime':{k:summarize([r for r in rows if r['shifted']==v]) for k,v in [('ordinary',False),('shifted',True)]},'acquired_policy_supported':supported,'training_cost':{k:sum(r[k] for r in training) for k in ('bytes','queries','work')}}

def protocol():
    files=('ix_zero/reference_learning.py','ix_zero/reference_workspace.py','ix_zero/structural.py','ix_zero/transfer_inquiry.py','ix_zero/adaptive.py','tools/reference_campaign.py')
    return {'protocol':'reference-acquisition-v1','training':TRAIN,'prospective':TEST,'arms':ARMS,'grants':{'bytes':BYTES,'development_queries':QUERIES,'candidate_input_evaluations':WORK},'partitions':[POOL,AUDIT,HELD],'sha256':{p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in files},'scope':'Authored executable reference language; target and catalog supplied; law, source correctness, audit and holdouts isolated from acquisition. Condensed arm privileged curated source selection. Same maximum development grants, not identical information or wall-clock cost. Structural control uses existing search on eight fixed observations. Source-format reliability deliberately shifts. No real-world source independence claim.'}

def main():
    p=argparse.ArgumentParser(description=__doc__);g=p.add_mutually_exclusive_group(required=True);g.add_argument('--freeze',action='store_true');g.add_argument('--run',action='store_true');g.add_argument('--check',action='store_true');a=p.parse_args()
    if a.freeze:
        R.mkdir(parents=True,exist_ok=False);(R/'protocol.json').write_bytes(canonical(protocol())+b'\n');return
    if (R/'protocol.json').read_bytes()!=canonical(protocol())+b'\n':raise ValueError('frozen reference protocol mismatch')
    result=campaign();b=canonical(result)+b'\n'
    if a.check:
        if b!=(R/'campaign.json').read_bytes():raise ValueError('reference campaign replay mismatch')
        print('Exact reference campaign replay passed.')
    else:
        with (R/'campaign.json').open('xb') as f:f.write(b)
    print(json.dumps({k:result[k] for k in ('summary','frozen_policy','acquired_policy_supported','training_cost','by_regime')},sort_keys=True))
if __name__=='__main__':main()

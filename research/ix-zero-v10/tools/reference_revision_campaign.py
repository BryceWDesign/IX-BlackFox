"""Prospective comparison of acquired reference-edit operators and generic repair."""
import argparse,hashlib,json,random,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from ix_zero.adaptive import canonical,Authority,sign_measurements
from ix_zero.reference_learning import ReferenceEpisode
from ix_zero.reference_revision import ReferenceRevision,RevisionExperience
R=ROOT/'results/v8_reference_revision'
TRAIN=tuple(('training',99010+i) for i in range(8));TEST=tuple((f,99100+i*4+j) for i,f in enumerate(('sequence_length','numeric_composite','state_vector','unseen_edit')) for j in range(4))
ARMS=('unrepaired','generic','acquired');WORK=1200;QUERIES=8;POOL=16;AUDIT=8;HELD=24
A=('arg',);C=lambda v:('const',v);G=lambda i:('get',A,C(i))
KEYS={'a':b'a'*32,'b':b'b'*32};AUTH=Authority({k:(v,[k]) for k,v in KEYS.items()})

def fixture(f,seed):
    r=random.Random(seed);n=r.randint(4,9);m=r.randint(2,5);kind=seed%4
    if f=='training':
        if kind==0:
            note=('mul',G(0),('add',G(1),C(n)))
            def law(x):return x[0]*(x[1]-n)
        elif kind==1:
            note=('add',('mul',G(0),C(n)),G(1))
            def law(x):return x[0]*n-x[1]
        elif kind==2:
            note=('add',('mul',G(0),C(n)),C(m))
            def law(x):return x[0]*n+(m+1)
        else:
            note=('add',G(0),('abs',G(1)))
            def law(x):return x[0]-abs(x[1])
        def sample():return (r.randint(-40,40),r.randint(-40,40))
    elif f=='sequence_length':
        note=('add',('length',G(0)),('length',G(1)))
        def law(x):return len(x[0])-len(x[1])
        def sample():return tuple(tuple(f'w{r.randrange(20)}' for _ in range(r.randint(1,10))) for _ in range(2))
    elif f=='numeric_composite':
        note=('add',('mod',G(0),C(n)),('max',G(1),C(m)))
        def law(x):return x[0]%n-max(x[1],m)
        def sample():return (r.randint(-40,40),r.randint(-40,40))
    elif f=='state_vector':
        note=('tuple',('add',G(0),G(2)),('mod',G(1),C(n)))
        def law(x):return (x[0]-x[2],x[1]%n)
        def sample():return tuple(r.randint(-40,40) for _ in range(3))
    else:
        # Different error operators deliberately test negative transfer.
        if kind<2:
            note=('max',G(0),G(1))
            def law(x):return min(x[0],x[1])
        else:
            note=('mul',('add',G(0),G(1)),C(n))
            def law(x):return (x[0]+x[1])*(n-2)
        def sample():return (r.randint(-40,40),r.randint(-40,40))
    xs=[]
    while len(xs)<POOL+AUDIT+HELD:
        x=sample()
        if x not in xs:xs.append(x)
    return note,xs,law

def run(f,seed,arm,edits=()):
    note,xs,law=fixture(f,seed);doc={'concept':'unknown','expression':note,'explanation':'Reference definition; not yet verified.'};size=len(canonical(doc))
    source=ReferenceEpisode(str(seed),'unknown',[{'id':'note','concept':'unknown','kind':'brief','bytes':size}],xs[:POOL])
    measure=lambda _,x:law(x)
    source.tick(lambda _:doc,measure,byte_budget=size,queries=QUERIES,work=WORK)
    initial=source.report();revision=None;audit=None
    if arm!='unrepaired':
        if source.status=='candidate':
            scope=source.freeze();rows=[(x,law(x)) for x in xs[POOL:POOL+AUDIT]];source.audit(AUTH,[sign_measurements(k,v,scope,rows) for k,v in KEYS.items()])
        if source.promoted is None:
            revision=ReferenceRevision(source,edits=edits);revision.search(measure,work=WORK,queries=QUERIES)
            if revision.status=='candidate':
                scope=revision.freeze();start=POOL+AUDIT if source.audit_inputs else POOL;rows=[(x,law(x)) for x in xs[start:start+AUDIT]];audit=revision.audit(AUTH,[sign_measurements(k,v,scope,rows) for k,v in KEYS.items()])
    else:
        if source.status=='candidate':
            scope=source.freeze();rows=[(x,law(x)) for x in xs[POOL:POOL+AUDIT]];source.audit(AUTH,[sign_measurements(k,v,scope,rows) for k,v in KEYS.items()])
    # A disjoint final partition is used even if the original note unexpectedly
    # fit and consumed its first audit. Exclude all audit inputs.
    held=[x for x in xs[POOL+AUDIT:] if x not in source.audit_inputs and (revision is None or x not in revision.audit_inputs)]
    preds=[(x,law(x),revision.predict(x) if revision else source.predict(x)) for x in held]
    return revision,{'family':f,'seed':seed,'arm':arm,'initial':initial,'source_events':source.events,'source_doc':doc,'revision':revision.report() if revision else None,'audit':audit,'predictions':preds,'correct':sum(y==p for _,y,p in preds),'wrong':sum(p is not None and p!=y for _,y,p in preds),'abstain':sum(p is None for _,_,p in preds),'work':source.work+(revision.work if revision else 0),'queries':source.queries+(revision.queries if revision else 0),'bytes':size,'promoted':revision.status=='audited' if revision else source.promoted is not None}

def campaign():
    memory=RevisionExperience();training=[]
    for f,s in TRAIN:
        e,r=run(f,s,'generic');training.append(r)
        if e is not None:memory.record(e)
    frozen=memory.freeze();rows=[]
    for f,s in TEST:
        for a in ARMS:
            _,r=run(f,s,a,memory.edits if a=='acquired' else ());rows.append(r)
    summary={a:{k:sum(r[k] for r in rows if r['arm']==a) for k in ('correct','wrong','abstain','work','queries','bytes','promoted')} for a in ARMS}
    by={f:{a:{k:sum(r[k] for r in rows if r['arm']==a and r['family']==f) for k in ('correct','wrong','abstain','work','queries')} for a in ARMS} for f,_ in TEST}
    x,y=summary['acquired'],summary['generic'];supported=x['correct']>=y['correct'] and x['wrong']<=y['wrong'] and x['work']<y['work'] and x['queries']<=y['queries']
    return {'protocol':'reference-revision-v1','training':training,'frozen':frozen,'prospective':rows,'summary':summary,'by_family':by,'bounded_transfer_supported':supported,'training_cost':{k:sum(r[k] for r in training) for k in ('bytes','queries','work')}}

def protocol():
    files=('ix_zero/reference_learning.py','ix_zero/reference_revision.py','ix_zero/reference_revision_workspace.py','ix_zero/structural.py','ix_zero/adaptive.py','tools/reference_revision_campaign.py')
    return {'protocol':'reference-revision-v1','training':TRAIN,'prospective':TEST,'arms':ARMS,'partitions':[POOL,AUDIT,HELD],'grants':{'reference_and_revision_work_each':WORK,'reference_and_revision_queries_each':QUERIES},'sha256':{p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in files},'scope':'Authored single-edit corruptions. Generic and acquired share exact original note and development pool. Training is separate; learned edit types frozen. New representations and held-back edit types; not independent benchmarks or unrestricted method invention. Work counts full candidate-input blocks conservatively, not wall time.'}
def main():
    p=argparse.ArgumentParser(description=__doc__);g=p.add_mutually_exclusive_group(required=True);g.add_argument('--freeze',action='store_true');g.add_argument('--run',action='store_true');g.add_argument('--check',action='store_true');a=p.parse_args()
    if a.freeze:
        R.mkdir(parents=True,exist_ok=False);(R/'protocol.json').write_bytes(canonical(protocol())+b'\n');return
    if (R/'protocol.json').read_bytes()!=canonical(protocol())+b'\n':raise ValueError('frozen revision protocol mismatch')
    r=campaign();b=canonical(r)+b'\n'
    if a.check:
        if b!=(R/'campaign.json').read_bytes():raise ValueError('reference revision replay mismatch')
        print('Exact reference revision campaign replay passed.')
    else:
        with (R/'campaign.json').open('xb') as f:f.write(b)
    print(json.dumps({k:r[k] for k in ('summary','by_family','frozen','bounded_transfer_supported','training_cost')},sort_keys=True))
if __name__=='__main__':main()

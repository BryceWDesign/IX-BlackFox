"""Fresh authored confirmation of bounded transfer allocation and repair.

The observation callbacks supply labels only for chosen development probes.
The held-out scorer is separate from acquisition. The fixtures and protocols
are project-authored, not independent general-intelligence evaluations.
"""
import argparse
from copy import deepcopy
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import hashlib
import importlib.util
import json
import random
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from ix_zero.adaptive import Authority, Episode, canonical, sign_measurements
from ix_zero.transfer_inquiry import InquiryMemory

R=ROOT/'results/v8_transfer_confirmation';FAMILIES=('reordered_numeric','text_sequence','nested_record','composed','unrelated','conditional','text_composition','context_reordered')
SEEDS=tuple((f,tuple(range(863100+100*i,863102+100*i))) for i,f in enumerate(FAMILIES))
SOURCE_SEEDS=(863010,863011);ARMS=('none','exact','legacy_abstract','abstract');TICKS=3;WORK=180000;QUERIES=12;POOL=30;AUDIT=20;HELDOUT=24
KEYS={'fixture-a':b'a'*32,'fixture-b':b'b'*32};AUTH=Authority({k:(v,[k]) for k,v in KEYS.items()})


def samples(family,seed):
    r=random.Random(seed)
    def integer():return r.randint(-30,30)
    def positive():return r.randint(2,9)
    def make():
        if family=='source':return integer(),integer(),positive()
        if family=='reordered_numeric':return positive(),integer(),integer()
        if family=='text_sequence':return tuple('w'+str(r.randrange(97)) for _ in range(r.randint(1,12))),integer(),positive()
        if family=='nested_record':return (integer(),integer()),positive(),integer()
        if family=='composed':return integer(),integer(),positive(),positive()
        if family=='text_composition':return tuple('u'+str(r.randrange(97)) for _ in range(r.randint(1,12))),integer(),positive(),positive()
        if family=='context_reordered':return positive(),integer(),integer()
        return integer(),integer(),positive()
    xs=[]
    while len(xs)<POOL+AUDIT+HELDOUT:
        x=make()
        if x not in xs:xs.append(x)
    return xs


def law(f,x):
    if f=='source':return (x[0]+x[1])//x[2]
    if f=='reordered_numeric':return (x[1]+x[2])//x[0]
    if f=='text_sequence':return (len(x[0])+x[1])//x[2]
    if f=='nested_record':return (x[0][0]+x[0][1])//x[1]
    if f=='composed':return ((x[0]+x[1])//x[2])%x[3]
    if f=='unrelated':return x[0]*x[1]-x[2]
    if f=='conditional':return x[1]//x[2] if x[0]<0 else x[0]*x[1]
    if f=='text_composition':return ((len(x[0])+x[1])//x[2])%x[3]
    if f=='context_reordered':return x[1]*x[2] if x[0]>5 else x[1]//x[0]
    raise ValueError('unknown fixture')


def acquire(m,key,family,xs,mode):
    m.register(key,xs[:POOL],reuse=mode);reports=[];audit=None;receipts=[]
    for _ in range(TICKS):
        report=m.tick(lambda k,x:law(family,x),work=WORK,queries=QUERIES);reports.append(report)
        if report['status'] in ('candidate','blocked'):break
    if m.episodes[key]['state']=='candidate':
        scope=m.freeze(key);receipts=[sign_measurements(k,v,scope,[(x,law(family,x)) for x in xs[POOL:POOL+AUDIT]]) for k,v in KEYS.items()]
        audit=m.audit(key,AUTH,receipts)
    e=m.episodes[key];rows=[]
    for x in xs[POOL+AUDIT:]:
        y=law(family,x);p=m.predict(key,x);rows.append({'input':x,'expected':y,'prediction':p,'outcome':'correct' if p==y else 'abstain' if p is None else 'wrong'})
    # A separately scored goal-directed application of an audited law.
    # Allowed axes come from new input structures, not supplied answers.
    application=None
    if family!='source':
        goal=law(family,xs[-1]);inputs=[x for x in xs[POOL+AUDIT:-1] if law(family,x)!=goal][:3];inputs.append(xs[-1])
        axes=[list(dict.fromkeys(x[i] for x in inputs)) for i in range(len(xs[-1]))]
        choices={str(i):x for i,x in enumerate(inputs[:-1])}
        proposal=m.objective(key,goal,axes,choices,work=4096)
        y=proposal.get('proposal');correct=y is not None and law(family,y)==goal and all(v in a for v,a in zip(y,axes))
        application={'goal':goal,'axes':axes,'choices':choices,'result':proposal,'outcome':'correct' if correct else 'wrong' if y is not None else 'abstain'}
    return {'application':application,'status':e['state'],'work':e['work'],'queries':e['queries'],'promoted':bool(audit and audit['promoted']),'model':m.models.get(key),'reports':reports,'audit':audit,'receipts':receipts,'observed':list(e['rows'].items()),'heldout':rows,**{s:sum(r['outcome']==s for r in rows) for s in ('correct','abstain','wrong')}}


def native_control(source,case,observed,xs):
    # Fixed-development-data comparison, not a full prior agent comparison.
    m=source.models.get('source');library={} if m is None else {'prior':{'term':m['term'],'generation':1,'scope':m['scope'],'dependencies':[]}}
    ep=Episode('fixed-native',observed,library);report=ep.search(TICKS*WORK);scope=ep.freeze();audit=None
    if 'candidate' in scope:
        audit=ep.audit(AUTH,[sign_measurements(k,v,scope,[(x,law(case,x)) for x in xs[POOL:POOL+AUDIT]]) for k,v in KEYS.items()])
    rows=[]
    for x in xs[POOL+AUDIT:]:
        p=ep.predict(x);y=law(case,x);rows.append({'input':x,'expected':y,'prediction':p,'outcome':'correct' if p==y else 'abstain' if p is None else 'wrong'})
    return {'work':report['evaluations'],'queries':len(observed),'promoted':bool(audit and audit['promoted']),'audit':audit,'search':report,'heldout':rows,**{s:sum(r['outcome']==s for r in rows) for s in ('correct','abstain','wrong')}}


def trial(item):
    family,seed,index,source=item;xs=samples(family,seed);arms={}
    for mode in ARMS:
        if mode=='legacy_abstract':
            # The pre-revision implementation is preserved verbatim. Every
            # arm starts from the same independently audited source law.
            path=ROOT/'results/v8_transfer/originals/ix_zero/transfer_inquiry.py'
            spec=importlib.util.spec_from_file_location('ix_zero._transfer_initial',path);legacy=importlib.util.module_from_spec(spec);spec.loader.exec_module(legacy)
            m=legacy.InquiryMemory();m.episodes=deepcopy(source.episodes);m.models=deepcopy(source.models);m.events=deepcopy(source.events)
            arms[mode]=acquire(m,'target',family,xs,'abstract')
        else:
            m=deepcopy(source);arms[mode]=acquire(m,'target',family,xs,mode)
    # Pre-specified first replicate of each family, with the no-reuse arm's
    # measured rows. No audit or holdout information is passed into search.
    native=native_control(source,family,arms['none']['observed'],xs) if index==0 and len(arms['none']['observed'])>=3 else None
    return {'family':family,'seed':seed,'source_seed':SOURCE_SEEDS[index%len(SOURCE_SEEDS)],'pool':xs[:POOL],'arms':arms,'fixed_native':native}


def summarize(rows):
    out={}
    for f,rs in [('all',rows)]+[(f,[r for r in rows if r['family']==f]) for f in FAMILIES]:
        out[f]={}
        for mode in ARMS:
            subset=[r['arms'][mode] for r in rs]
            out[f][mode]={k:sum(r[k] for r in subset) for k in ('work','queries','promoted','correct','abstain','wrong')};out[f][mode].update({'application_'+k:sum(r['application']['outcome']==k for r in subset) for k in ('correct','wrong','abstain')})
        fixed=[r['fixed_native'] for r in rs if r['fixed_native'] is not None]
        out[f]['fixed_native']={'cases':len(fixed),**{k:sum(r[k] for r in fixed) for k in ('work','queries','promoted','correct','abstain','wrong')}}
    return out


def monitor_campaign(source):
    if 'source' not in source.models:return {'status':'no_audited_source'}
    m=deepcopy(source);calls=[]
    def transient(_,x):
        calls.append(x);return law('source',x)+(len(calls)==1)
    isolated=m.monitor(transient,queries=3)
    change=m.monitor(lambda _,x:law('source',x)+1,queries=3)
    assert m.predict('source',m.episodes['source']['pool'][0]) is None
    reports=[]
    for _ in range(TICKS):
        report=m.tick(lambda _,x:law('source',x)+1,work=WORK,queries=QUERIES);reports.append(report)
        if report['status'] in ('candidate','blocked'):break
    # Same original episode identity, a disjoint fresh audit and test split
    # generated from the prespecified second monitoring fixture seed.
    xs=samples('source',863012);blocked=set(m.episodes['source']['pool'])|m.episodes['source']['audit_inputs']|set(m.episodes['source']['rows']);xs=[x for x in xs if x not in blocked];assert len(xs)>=AUDIT+HELDOUT
    audit=None
    if m.episodes['source']['state']=='candidate':
        scope=m.freeze('source');audit=m.audit('source',AUTH,[sign_measurements(k,v,scope,[(x,law('source',x)+1) for x in xs[:AUDIT]]) for k,v in KEYS.items()])
    rows=[{'input':x,'expected':law('source',x)+1,'prediction':m.predict('source',x)} for x in xs[AUDIT:AUDIT+HELDOUT]]
    return {'isolated':isolated,'change':change,'reports':reports,'audit':audit,'heldout':rows,'correct':sum(r['expected']==r['prediction'] for r in rows),'abstain':sum(r['prediction'] is None for r in rows),'wrong':sum(r['prediction'] is not None and r['prediction']!=r['expected'] for r in rows)}


def campaign(workers=1):
    sources=[];source_reports=[]
    for seed in SOURCE_SEEDS:
        m=InquiryMemory();source_reports.append({'seed':seed,**acquire(m,'source','source',samples('source',seed),'none')});sources.append(m)
    items=[(f,s,i,sources[i%len(sources)]) for f,seeds in SEEDS for i,s in enumerate(seeds)]
    if workers==1:rows=list(map(trial,items))
    else:
        with ProcessPoolExecutor(max_workers=workers) as ex:rows=list(ex.map(trial,items))
    return {'protocol':'transfer-confirmation-16-v1','source':source_reports,'rows':rows,'monitor':monitor_campaign(sources[0]),'summary':summarize(rows)}


def protocol():
    paths=('ix_zero/transfer_inquiry.py','ix_zero/cognitive_workspace.py','ix_zero/structural.py','ix_zero/adaptive.py','ix_zero/developmental_inquiry.py','tools/transfer_confirmation.py','results/v8_transfer/originals/ix_zero/transfer_inquiry.py')
    return {'protocol':'transfer-confirmation-16-v1','source_seeds':SOURCE_SEEDS,'target_seeds':SEEDS,'monitor_seed':863012,'arms':ARMS,'ticks':TICKS,'work_per_tick':WORK,'queries_per_tick':QUERIES,'partition_sizes':[POOL,AUDIT,HELDOUT],'source_sha256':{p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in paths},'metrics':'All correct/wrong/abstain, promotion, successful development queries, candidate-input evaluations, separate goal-directed application; compare revised bounded portfolio, preserved unbalanced abstract, exact reuse and no reuse. Source development charged separately. Eight fresh families/variants, including two new composition/context variants. First replicate of each family uses a fixed-development-data prior native control.','scope':'Authored simulated structural laws with separately sealed audit/test partitions; simulated signatures do not establish independent real-world provenance.'}


def main():
    p=argparse.ArgumentParser(description=__doc__);g=p.add_mutually_exclusive_group(required=True);g.add_argument('--freeze',action='store_true');g.add_argument('--run',action='store_true');g.add_argument('--check',action='store_true');p.add_argument('--workers',type=int,default=1);a=p.parse_args()
    if a.freeze:
        R.mkdir(parents=True,exist_ok=False);(R/'protocol.json').write_bytes(canonical(protocol())+b'\n');print('Frozen transfer confirmation protocol.');return
    if (R/'protocol.json').read_bytes()!=canonical(protocol())+b'\n':raise ValueError('frozen transfer protocol mismatch')
    result=campaign(a.workers);b=canonical(result)+b'\n'
    if a.check:
        if b!=(R/'campaign.json').read_bytes():raise ValueError('transfer campaign exact replay mismatch')
        print('Exact transfer campaign replay passed.')
    else:
        with (R/'campaign.json').open('xb') as f:f.write(b)
    print(json.dumps(result['summary'],sort_keys=True));print('Monitoring:',{k:result['monitor'].get(k) for k in ('correct','wrong','abstain')})

if __name__=='__main__':main()

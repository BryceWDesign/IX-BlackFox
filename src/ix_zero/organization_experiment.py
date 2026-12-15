"""Matched Stage 3 simulation, evidence outside the learner, deterministic replay."""
import argparse
from collections import Counter
from dataclasses import asdict
from itertools import combinations, product
from pathlib import Path
import random

from .cognitive_v9 import Source, canonical
from .organization_v9 import OrganizedInquiry, Probe, POLICIES, MODES, import_embodiment
from .embodiment_v9 import EmbodimentInquiry

FAMILIES=('separate','paired','chain','outside')

def fixture(seed,family,profile='calibrated'):
    rng=random.Random(137000+seed)
    tasks=tuple(f't{n:04x}' for n in rng.sample(range(65536),4))
    a=[0,1];rng.shuffle(a);c=[0,0,1];rng.shuffle(c)
    perm=list(range(4));rng.shuffle(perm)
    truth=[]
    for i,j in product(range(2),range(3)):
        u,v=a[i],c[j]
        vals=(u,v,u^v,u&v)
        if family=='paired':vals=(u^v,1-(u^v),u&v,1-(u&v))
        elif family=='chain':vals=(u,u^v,v,1-v)
        elif family=='outside':vals=(int(i==j),v,u^v,u&v)
        truth.append(tuple(vals[k] for k in perm))
    sources=(Source('A','A',True),Source('B','B',True),Source('copy','A',True),Source('uncertain','U',False))
    def probe(ts,x,s=None):return Probe(s or ('A' if (tasks.index(ts[0])+x)%2==0 else 'B'),tuple(sorted(ts)),x)
    unary=[probe((t,),x) for t in tasks for x in range(4)]
    pairs=[] if family=='separate' else [probe(ts,x) for ts in combinations(tasks,2) for x in range(6)]
    # No held-out unary point is directly measured. Pair measurements at
    # those points reveal only a relation and may still leave both disputed.
    warm=[probe((t,),x) for t in tasks for x in (0,1)]
    if family in ('paired','outside','chain'):
        warm.extend(probe(ts,2) for ts in [(tasks[0],tasks[1]),(tasks[2],tasks[3])])
    if family=='chain':warm.append(probe((tasks[1],tasks[2]),3))
    # Matching grant length within each fixture. Stress profiles change only
    # measurement behavior, not truth or available query pool.
    deny=tuple(q for q in unary if q.point==2) if profile=='denial' else ()
    return dict(seed=seed,family=family,profile=profile,tasks=tasks,shape=(2,3),sources=sources,legal=tuple(sorted(set(unary+pairs))),warm=tuple(warm),deny=deny,truth=tuple(truth),spec=dict(action_bits=a,context_bits=c,permutation=perm))

def physical(w,p):return sum(w['truth'][p.point][w['tasks'].index(t)] for t in p.tasks)%2

def measure(w,p):
    if p in w['deny']:return None
    y=physical(w,p)
    # Misdeclared calibration: a consistent inversion of the first channel,
    # including relation observations. No learner can disambiguate this twin.
    return y ^ int(w['profile']=='misdeclared' and w['tasks'][0] in p.tasks)

def init(w,policy,mode='adaptive',budget=None):
    return OrganizedInquiry(w['tasks'],w['shape'],w['sources'],w['legal'],budget=budget or len(w['warm'])+6,policy=policy,mode=mode,seed=w['seed'])

def forecasts(w,learner):
    out=[]
    for x in (4,5):
        for ts in [(t,) for t in w['tasks']]+[tuple(sorted(ts)) for ts in combinations(w['tasks'],2)]:
            pred=learner.forecast(ts,x); expected=physical(w,Probe('A',ts,x));out.append(dict(tasks=ts,point=x,expected=expected,forecast=pred))
    return out

def count(rows):
    c=Counter()
    for r in rows:
        v=r['forecast']['value'];c['withheld' if v is None else 'correct' if v==r['expected'] else 'wrong']+=1
    return {k:c[k] for k in ('correct','wrong','withheld')}

def run(w,policy,*,compare=False):
    l=init(w,policy)
    for p in w['warm']:
        y=measure(w,p);l.observe(p,y,denied=y is None)
    while (p:=l.choose()) is not None:
        y=measure(w,p);l.observe(p,y,denied=y is None)
    scored=forecasts(w,l); record=l.export()
    comparisons=[]
    if compare:
        # Exact same acquired evidence, no extra host queries. Recompute
        # every prefix at which the original solver was invoked (warm end,
        # then each acquired receipt) with different organization structures.
        for mode in MODES:
            q=init(w,policy,mode)
            for i,r in enumerate(l.receipts):
                q.observe(r.probe,r.value,denied=r.denied)
                if i+1>=len(w['warm']):q.solve()
            alternative=forecasts(w,q);e=q.export()
            comparisons.append(dict(mode=mode,forecasts=alternative,work=e['work'],count=e['count'],status=e['status'],transitions=e['transitions']))
    return dict(seed=w['seed'],family=w['family'],profile=w['profile'],policy=policy,tasks=w['tasks'],shape=w['shape'],sources=[asdict(s) for s in w['sources']],legal=[asdict(p) for p in w['legal']],warm=[asdict(p) for p in w['warm']],deny=[asdict(p) for p in w['deny']],spec=w['spec'],ledger=record,forecasts=scored,counts=count(scored),comparisons=comparisons)

def cooperation_demo():
    # Neither perspective alone settles b at point 0. The evidence union
    # does: A measured a=1; B measured a XOR b=1. A duplicate doesn't vote.
    tasks=('a','b');sources=(Source('A','A',True),Source('B','B',True),Source('copy','A',True),Source('U','U',False))
    p,q,d,bad,c=(Probe('A',('a',),0),Probe('B',('a','b'),0),Probe('copy',('a',),0),Probe('U',('b',),0),Probe('B',('b',),0))
    l=OrganizedInquiry(tasks,(2,2),sources,(p,q,d,bad,c),budget=5)
    l.observe(p,1);l.observe(q,1)
    local=[l.perspective((s,),('b',),0) for s in ('A','B')];joint=l.forecast(('b',),0)
    l.observe(d,1);l.observe(bad,1);duplicate=l.forecast(('b',),0)
    l.observe(c,1);conflict=l.forecast(('b',),0)
    return dict(local=local,joint=joint,after_duplicate_and_uncalibrated=duplicate,after_conflict=conflict,ledger=l.export())

def bridge_demo():
    s=Source('measurement','host',True);a=('x','y');c=('u','v');t=('a','b');legal=tuple(product(a,c))
    previous=EmbodimentInquiry(a,c,t,legal,s,budget=3)
    previous.observe(('x','u'),(0,1));previous.observe(('x','v'),(1,0));previous.observe(('y','u'),denied=True)
    probes=tuple(Probe(s.name,(k,),i) for k in t for i in range(4))
    l=OrganizedInquiry(t,(2,2),(s,),probes,budget=8);n=import_embodiment(l,previous)
    return dict(imported=n,original=[asdict(r) for r in previous.receipts],ledger=l.export(),forecast=l.forecast(('b',),0),unseen=l.forecast(('b',),2))

def campaign(trials):
    if type(trials) is not int or not 1<=trials<=16:raise ValueError('trials 1..16')
    runs=[run(fixture(seed,family),policy,compare=policy=='central') for seed in range(trials) for family in FAMILIES for policy in POLICIES]
    runs.extend(run(fixture(seed,'paired',profile),policy) for seed in range(min(4,trials)) for profile in ('denial','misdeclared') for policy in ('central','adaptive'))
    summary={}
    for r in runs:
        key=r['profile']+'/'+r['policy'];row=summary.setdefault(key,Counter());row.update(r['counts']);row['runs']+=1;row['receipts']+=len(r['ledger']['receipts']);row['work']+=sum(r['ledger']['work'].values());row['reorganizations']+=max(0,len(r['ledger']['transitions'])-1)
    matched={m:Counter() for m in MODES}
    for r in runs:
        for c in r['comparisons']:
            row=matched[c['mode']];row.update(count(c['forecasts']));row['work']+=sum(c['work'].values());row['runs']+=1;row['assignments']+=c['work'].get('materialized_assignments',0)
    return dict(protocol='organization-v9-1',trials=trials,runs=runs,summary=summary,matched=matched,cooperation=cooperation_demo(),bridge=bridge_demo())

def check(data):
    for r in data['runs']:
        for c in r['comparisons']:
            if c['forecasts']!=r['forecasts'] or c['count']!=r['ledger']['count'] or c['status']!=r['ledger']['status']:raise ValueError('organization changed exact result')
        if r['profile']=='calibrated' and r['family']!='outside' and r['counts']['wrong']:raise ValueError('in-language regression')
    c=data['cooperation'];assert all(p['value'] is None for p in c['local']) and c['joint']['value']==0 and c['after_duplicate_and_uncalibrated']==c['joint'] and c['after_conflict']['status']=='refuted'
    assert data['bridge']['forecast']['value']==1 and data['bridge']['unseen']['value'] is None

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--trials',type=int,default=4);p.add_argument('--check',action='store_true');p.add_argument('--out',type=Path);a=p.parse_args();data=campaign(a.trials)
    if a.check:check(data)
    if a.out:a.out.write_bytes(canonical(data)+b'\n')
    print(canonical(dict(summary=data['summary'],matched=data['matched'])).decode())
if __name__=='__main__':main()

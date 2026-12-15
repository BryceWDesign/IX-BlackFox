"""Label-separated authored diagnostics for structural invention and transfer.

The harness provides examples, not source expressions. Test outputs stay in
this harness until prediction. Duplicate simulated observer labels are not
proof of independent measurement. No independent AGI benchmark claim.
"""
import argparse
import json
import random
from copy import deepcopy
from itertools import product
from .structural import StructuralMemory, data
from .representation_growth import RepresentationMemory


def distinct(rng, make, count, excluded=()):
    seen=set(excluded);out=[]
    for _ in range(10000):
        x=data(make(rng))
        if x not in seen:
            seen.add(x);out.append(x)
            if len(out)==count:return out
    raise ValueError('could not generate distinct inputs')


def packet(rng,make,test_make,oracle,*,ntrain=6,npool=8,naudit=6,ntest=32):
    xs=distinct(rng,make,ntrain+npool+naudit)
    tr=[(x,data(oracle(x))) for x in xs[:ntrain]]
    po=[(x,data(oracle(x))) for x in xs[ntrain:ntrain+npool]]
    au=[(x,data(oracle(x))) for x in xs[ntrain+npool:]]
    tx=distinct(rng,test_make,ntest,xs)
    return {'train':tr,'pool':po,'audit_sources':{'a':au,'b':deepcopy(au)},'provenance':{'a':['simulated-a'],'b':['simulated-b']}},[(x,data(oracle(x))) for x in tx]


def score(m,key,test):
    rows=[]
    for x,y in test:
        p=m.predict(key,x);rows.append({'input':x,'expected':y,'prediction':p,'status':'abstained' if p is None else 'correct' if p==y else 'wrong'})
    return {s:sum(r['status']==s for r in rows) for s in ('correct','wrong','abstained')}|{'predictions':rows}


def vector(rng,lo=-5,hi=8,nlo=1,nhi=5):return tuple(rng.randint(lo,hi) for _ in range(rng.randint(nlo,nhi)))
def nested(rng,lo=-5,hi=8,nlo=1,nhi=4,ilo=1,ihi=5):return tuple(vector(rng,lo,hi,ilo,ihi) for _ in range(rng.randint(nlo,nhi)))
def squares(x):return tuple(v*v for v in x)
def nested_squares(x):return tuple(squares(v) for v in x)


def nested_trial(seed):
    rng=random.Random(seed)
    source,source_test=packet(rng,vector,lambda r:vector(r,10,25,0,7),squares)
    target,test=packet(rng,nested,lambda r:nested(r,10,25,0,5,0,7),nested_squares)
    m=StructuralMemory();source_report=m.learn('source',**source,stages=1,query_budget=0,decomposition_depth=0)
    source_score=score(m,'source',source_test);arms={}
    for name,reuse,depth in [('flat_search',False,0),('decomposition',False,2),('reuse',True,0),('combined',True,2)]:
        # Only the learned source is available to each arm. Do not leak other
        # target arms' learned programs through the shared vocabulary.
        target_memory=StructuralMemory();target_memory.models=deepcopy(m.models)
        report=target_memory.learn('target',**target,stages=1,query_budget=0,reuse=reuse,decomposition_depth=depth)
        arms[name]={'report':report,**score(target_memory,'target',test)}
    return {'seed':seed,'source_packet':source,'source_report':source_report,'source_score':source_score,'target_packet':target,'arms':arms}


def bridge_trial(seed):
    rng=random.Random(seed);points=list(product(range(-4,6),repeat=2));rng.shuffle(points)
    rows=[(x,(sum(x),x[0]*x[1])) for x in points]
    flat=RepresentationMemory();source=flat.learn('arithmetic',rows[:24],rows[24:40],{'a':rows[40:52],'b':rows[40:52]},provenance={'a':['sim-a'],'b':['sim-b']},query_budget=0)
    def make(r,lo=-5,hi=8,nlo=1,nhi=5):return tuple((r.randint(lo,hi),r.randint(lo,hi)) for _ in range(r.randint(nlo,nhi)))
    def oracle(x):return tuple((sum(v),v[0]*v[1]) for v in x)
    target,test=packet(rng,make,lambda r:make(r,10,20,0,7),oracle)
    arms={}
    for name,reuse in [('no_bridge',False),('bridge',True)]:
        m=StructuralMemory(flat);report=m.learn('target',**target,stages=1,query_budget=0,reuse=reuse,decomposition_depth=0)
        arms[name]={'report':report,**score(m,'target',test)}
    return {'seed':seed,'source_report':source,'source_score':{'correct':sum(flat.predict('arithmetic',x)==y for x,y in rows[52:]),'total':len(rows[52:])},'target_packet':target,'arms':arms}


def group_key(x):
    d={}
    for item in x:d.setdefault(item[0],[]).append(item)
    return tuple(tuple(g) for g in d.values())


def others(seed):
    rng=random.Random(seed);out={}
    def records(r,labels=('blit','krel','nux'),lo=0,hi=10):return tuple((r.choice(labels),r.randint(lo,hi)) for _ in range(r.randint(1,5)))
    def scan(x):return tuple(sum(x[:i+1]) for i in range(len(x)))
    families=[
        ('reversed_mapping',vector,lambda r:vector(r,10,25,0,7),lambda x:squares(x)[::-1]),
        ('symbolic_grouping',records,lambda r:records(r,('fresh','new','third','fourth'),11,30),group_key),
        ('symbolic_filtering',records,lambda r:records(r,('blit','unseen','new'),11,30),lambda x:tuple(v for v in x if v[0]=='blit')),
        ('aggregation',vector,lambda r:vector(r,10,25,0,7),sum),
        ('prefix_scan',vector,lambda r:vector(r,10,25,0,7),scan),
    ]
    for name,make,test_make,oracle in families:
        p,t=packet(rng,make,test_make,oracle);m=StructuralMemory();r=m.learn(name,**p,stages=1,query_budget=1)
        out[name]={'packet':p,'report':r,**score(m,name,t)}
    return out


def ambiguity(seed):
    # The target intentionally admits identity on all initial observations.
    # Same single query cap and candidate generator, only query policy differs.
    rng=random.Random(seed);tr=distinct(rng,lambda r:vector(r,0,6),5)
    positive=distinct(rng,lambda r:vector(r,0,6),7,tr)
    negative=distinct(rng,lambda r:(-r.randint(1,5),r.randint(0,6)),1,tr+positive)
    po=positive+negative;rng.shuffle(po)
    au=distinct(rng,lambda r:vector(r,-9,-1),5,tr+po)
    tx=distinct(rng,lambda r:vector(r,-20,-10,0,6),24,tr+po+au)
    oracle=lambda x:tuple(map(abs,x))
    rows=lambda xs:[(x,oracle(x)) for x in xs]
    p={'train':rows(tr),'pool':rows(po),'audit_sources':{'a':rows(au),'b':rows(au)},'provenance':{'a':['a'],'b':['b']}}
    arms={}
    for name,active in [('active',True),('random',False)]:
        m=StructuralMemory();r=m.learn('target',**p,stages=1,query_budget=1,decomposition_depth=0,active=active,random_seed=seed)
        arms[name]={'report':r,**score(m,'target',rows(tx))}
    return {'seed':seed,'packet':p,'arms':arms}


def campaign(seed,trials,mode):
    result={'seed':seed,'trials':trials,'mode':mode,'claim':'authored diagnostics; test labels withheld; simulated observers are not independent','nested':[],'bridge':[],'ambiguity':[],'other':[]}
    for i in range(trials):
        if mode in ('all','smoke'):result['nested'].append(nested_trial(seed+i))
        if mode in ('all','smoke'):result['bridge'].append(bridge_trial(seed+10000+i))
        if mode=='all':result['ambiguity'].append(ambiguity(seed+20000+i));result['other'].append(others(seed+30000+i))
    def total(episodes,arm):return {k:sum(e['arms'][arm][k] for e in episodes) for k in ('correct','wrong','abstained')}
    result['summary']={'nested':{a:total(result['nested'],a) for a in ('flat_search','decomposition','reuse','combined')},'bridge':{a:total(result['bridge'],a) for a in ('no_bridge','bridge')},'ambiguity':{a:total(result['ambiguity'],a) for a in ('active','random')}}
    result['summary']['other']={a:{k:sum(e[a][k] for e in result['other']) for k in ('correct','wrong','abstained')} for a in ('reversed_mapping','symbolic_grouping','symbolic_filtering','aggregation','prefix_scan')}
    return result


def main():
    p=argparse.ArgumentParser();p.add_argument('--seed',type=int,default=681000);p.add_argument('--trials',type=int,default=4);p.add_argument('--mode',choices=['all','smoke'],default='all');p.add_argument('--output');p.add_argument('--check',action='store_true');a=p.parse_args()
    if not 1<=a.trials<=12:p.error('trials must be 1..12')
    r=campaign(a.seed,a.trials,a.mode)
    if a.output:
        with open(a.output,'w',encoding='utf-8',newline='\n') as f:json.dump(r,f,indent=2);f.write('\n')
    print(json.dumps(r['summary'],sort_keys=True))
    if a.check:
        # A known bounded regression target, not an intelligence threshold.
        s=r['summary'];n=a.trials*32
        if s['nested']['combined']['correct']!=n or s['bridge']['bridge']['correct']!=n:raise SystemExit(1)

if __name__=='__main__':main()

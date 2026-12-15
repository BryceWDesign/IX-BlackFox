"""Authored, label-separated diagnostic for representation growth.

Old coupled partitions are known development cases, not an independent test.
Extra-observation comparisons explicitly cost extra labels. Fresh authored
families are diagnostics only; no claim of independent AGI evaluation.
"""
import argparse
from copy import deepcopy
from itertools import product
import json
from pathlib import Path
import random
from .representation_growth import RepresentationMemory
from .superiority_experiment import coupled_truth

ROOTS={'a':['simulated-source-a'],'b':['simulated-source-b']}


def learn(m,key,rows,nt,np,na,**kwargs):
    a=rows[nt+np:nt+np+na]
    return m.learn(key,rows[:nt],rows[nt:nt+np],{'a':a,'b':deepcopy(a)},provenance=ROOTS,**kwargs)


def score(m,key,rows):
    held=[];c=dict(correct=0,wrong=0,abstained=0)
    for x,y in rows:
        p=m.predict(key,x);c['abstained' if p is None else 'correct' if p==y else 'wrong']+=1
        held.append({'input':x,'expected':y,'prediction':p})
    return {**c,'held':held}


def coupled(seed,kind='gate',modulus=5,query_budget=1,active=True):
    pts=list(product(('raw','ready'),range(modulus),range(modulus)));random.Random(seed).shuffle(pts)
    rows=[]
    for tag,x,y in pts:
        s,v=coupled_truth({(tag,'entity')},(x,y),('prep','entity'),modulus,kind)
        rows.append(((tag,x,y),(next(iter(s))[0],*v)))
    nt,np,na=(8,20,6) if modulus==5 else (12,28,10)
    m=RepresentationMemory();r=learn(m,'skill',rows,nt,np,na,query_budget=query_budget,active=active,random_seed=seed+1)
    return {'seed':seed,'kind':kind,'modulus':modulus,'query_budget':query_budget,'active':active,'report':r,**score(m,'skill',rows[nt+np+na:])}


def transfer(seed):
    # Joint conditional program becomes a callable production with inferred
    # argument permutation; target is an authored compositional transfer task.
    rng=random.Random(seed);pts=list(product(range(-4,6),repeat=2));rng.shuffle(pts)
    f=lambda x,y:x*y if x<y else x+y
    rows=[(x,(f(*x),)) for x in pts];m=RepresentationMemory()
    source=learn(m,'source',rows,24,24,12,query_budget=3)
    source_final=score(m,'source',[((x,y),(f(x,y),)) for x,y in product(range(-12,-6),range(8,14))]+[((x,y),(f(x,y),)) for x,y in product(range(8,14),range(-12,-6))])
    pts=list(product(range(-5,6),repeat=3));random.Random(seed+1).shuffle(pts)
    rows=[(x,(f(x[2],x[0])+x[1],)) for x in pts]
    held=[(x,(f(x[2],x[0])+x[1],)) for x in product(range(-9,-5),range(7,11),range(8,12))]
    out=[]
    for reuse in (True,False):
        n=deepcopy(m);r=learn(n,'target',rows,24,16,16,query_budget=2,budget=2000,reuse=reuse)
        result={'seed':seed,'reuse':reuse,'source':source,'source_held':source_final,'report':r,**score(n,'target',held)}
        if r['promoted'] and 'source' in r['candidate']['dependencies']:
            result['contradiction_control']=n.challenge('source',[2,3],[999]);result['after_withdrawal']=n.predict('target',held[0][0])
        out.append(result)
    return out


def other(seed):
    # Different authored mixed-output relation: resource allocation with a
    # symbolic mode, ordering relation, and arithmetic effects. No rule text
    # is passed to the learner. Final numeric range is shifted.
    rng=random.Random(seed);pts=list(product(('m','n'),range(-5,6),range(-5,6)));rng.shuffle(pts)
    def f(x):
        s,a,b=x
        if s=='m':return ('p' if a<b else 'q',min(a,b),max(a,b))
        return ('n',a+b,a-b)
    rows=[(x,f(x)) for x in pts[:100]]
    held=[(x,f(x)) for x in product(('m','n'),range(10,16),range(12,18))]
    m=RepresentationMemory();r=learn(m,'world',rows,40,40,20,query_budget=4)
    return {'seed':seed,'report':r,**score(m,'world',held)}


def campaign(mode,seed,trials):
    if mode=='replay':rows=[coupled(s,query_budget=q,active=a) for s in range(seed,seed+trials) for q,a in ((1,True),(1,False),(8,True),(8,False))]
    elif mode=='expanded':rows=[coupled(s,query_budget=20,active=True) for s in range(seed,seed+trials)]
    elif mode=='fresh':rows=[coupled(s,kind=k,modulus=7,query_budget=8) for s in range(seed,seed+trials) for k in ('threshold','reset')]
    elif mode=='transfer':rows=[r for s in range(seed,seed+trials) for r in transfer(s)]
    else:rows=[other(s) for s in range(seed,seed+trials)]
    summary={}
    for r in rows:
        k=str((r['query_budget'],r['active'])) if mode in ('replay','expanded') else r.get('kind',str(r.get('reuse','joint')))
        d=summary.setdefault(k,dict(correct=0,wrong=0,abstained=0,queries=0,promoted=0,trials=0,expression_attempts=0,predicate_attempts=0))
        for f in ('correct','wrong','abstained'):d[f]+=r[f]
        d['queries']+=len(r['report']['queries']);d['promoted']+=int(r['report']['promoted']);d['trials']+=1
        d['expression_attempts']+=r['report']['search']['total_expression_attempts'];d['predicate_attempts']+=r['report']['search']['total_predicate_attempts']
    return {'mode':mode,'seed':seed,'trials':trials,'summary':summary,'rows':rows,'claim':'authored diagnostics; reused coupled test distribution is development evidence; simulated audit source independence; final labels not supplied to learner; same label budget does not imply equal compute'}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--mode',choices=('replay','expanded','fresh','transfer','other'),default='transfer');p.add_argument('--seed',type=int,default=87);p.add_argument('--trials',type=int,default=2);p.add_argument('--output');p.add_argument('--check',action='store_true');a=p.parse_args()
    if not 1<=a.trials<=24:p.error('trial limit')
    result=campaign(a.mode,a.seed,a.trials);print(json.dumps(result['summary'],indent=2))
    if a.output:Path(a.output).write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    if a.check:
        assert all(r['report']['actual_independence_verified'] is False for r in result['rows'])
        assert all(len(r['report']['queries'])<=r.get('query_budget',4) for r in result['rows'])
        assert all(r['correct']+r['wrong']+r['abstained']==len(r['held']) for r in result['rows'])
        if a.mode=='transfer':assert result['summary']['True']['correct']>0

if __name__=='__main__':main()

"""Authored diagnostic campaigns for shared synthesis, transfer, inquiry and audit.

Final inputs and outputs are scored outside the learner. No task names or
reference expressions are provided to the learner. Simulated roots are not
independent real-world observers. Results are not AGI benchmark scores.
"""
import argparse
from copy import deepcopy
from itertools import product
import json
from math import gcd
from pathlib import Path
import random
from .inventive import InventiveMemory
from .unified import UnifiedMind
from .superiority_experiment import row, coupled_truth


def packet(rows,ntrain=8,npool=17):
    a=rows[ntrain+npool:]
    return {'train':rows[:ntrain],'pool':rows[ntrain:ntrain+npool],'audit_sources':{'a':a,'b':deepcopy(a)},'provenance':{'a':['simulated-root-a'],'b':['simulated-root-b']}}


def score(m,key,held):
    rows=[]
    for x,y in held:
        pred=m.predict(key,x);rows.append({'input':x,'expected':y,'prediction':pred})
    return {'correct':sum(r['prediction']==r['expected'] for r in rows),'wrong':sum(r['prediction'] is not None and r['prediction']!=r['expected'] for r in rows),'abstained':sum(r['prediction'] is None for r in rows),'held':rows}


def transfer(seed):
    funcs=(('multiply_add',lambda x,y:x*y+x),('difference_product',lambda x,y:(x-y)*y),('abs_difference',lambda x,y:abs(x-y)),('xor_plus',lambda x,y:(x^y)+y))
    name,fn=funcs[seed%len(funcs)];rng=random.Random(seed)
    base=list(product(range(-4,6),repeat=2));rng.shuffle(base)
    source=[[list(x),fn(*x)] for x in base[:35]]
    # New names, values, lexeme position and role-relative target. Same
    # latent numerical relation by construction: this is representational
    # transfer, not unrelated-domain generalization.
    pts=list(product(range(-6,7),repeat=2));rng.shuffle(pts)
    def grounded(x,y,i):
        left,right=f'a{i}',f'b{i}';s={left:{'v':x},right:{'v':y}};t={left:{'v':fn(x,y)},right:{'v':y}}
        return [[s,[left,right,'opa'+str(seed)]],t]
    target=[grounded(*x,i) for i,x in enumerate(pts[:35])]
    held=[grounded(x,y,i+200) for i,(x,y) in enumerate(list(product(range(10,14),range(-12,-6))))]
    m=InventiveMemory();r=m.learn('source',**packet(source),budget=12000)
    rows=[]
    for reuse in (True,False):
        # Exactly the same target inputs and budget. Source training is a
        # sunk prior cost in the reuse arm and is not free in end-to-end cost.
        target_memory=deepcopy(m);z=target_memory.learn('target',**packet(target),domain='grounded',budget=120,max_size=3,reuse=reuse)
        rows.append({'seed':seed,'family':name,'reuse':reuse,'source':r,'target':z,'candidate_cap':120,**score(target_memory,'target',held)})
    return rows


def iterative(seed):
    pts=list(product(range(2,18),repeat=2));random.Random(seed).shuffle(pts);rows=[[list(x),gcd(*x)] for x in pts[:70]]
    held=[[list(x),gcd(*x)] for x in product(range(20,26),range(30,38))]
    signed=[[list(x),gcd(*x)] for x in product((-9,-5,-1,0,7),(-6,-2,0,4))]
    out=[]
    for adaptive in (True,False):
        m=InventiveMemory();r=m.learn('skill',**packet(rows,12,28),budget=12000,allow_loops=adaptive)
        record={'seed':seed,'adaptive':adaptive,'report':r,**score(m,'skill',held),'signed_zero_shift':score(m,'skill',signed)}
        if adaptive and r['promoted']:
            # Fresh boundary measurements are provided by the environment after
            # the scope-gap request. Include all sign strata; the learner
            # receives no reference formula. Positive values are outside the
            # initial 2..17 range. No prior inputs are reused for audit.
            old={tuple(x) for x in r['exposed_inputs']};fresh=[x for x in product(range(-20,21),repeat=2) if x not in old and (x[0]<=0 or x[1]<=0)];random.Random(seed+37).shuffle(fresh)
            strata=[(0,0),(-19,0),(0,19),(-19,-19),(-19,19),(19,-19),(19,0),(0,-19),(21,22)]
            fresh=strata+[x for x in fresh if x not in strata]+[(21,23),(22,23)]
            # Force additional positive audit examples distinct from training.
            selected=fresh[:65]+[(21,23),(22,23),(23,25),(24,25),(25,27)]
            observed=[[list(x),gcd(*x)] for x in selected]
            revision=m.revise('revised','skill',**packet(observed,12,28),budget=1200)
            # Final points outside both training and audit ranges, except
            # (0,0) is deliberately not counted again after observation.
            final=[[list(x),gcd(*x)] for x in product((-41,-35,0,37,43),(-39,-29,0,31,45)) if x!=(0,0)]
            record['revision']={'report':revision,**score(m,'revised',final)}
        out.append(record)
    return out


def evidence(seed):
    out=[]
    for hidden in (False,True):
        f=lambda x:x+1+(7 if hidden and x<0 else 0)
        train=[[[x],f(x)] for x in (1,2,3)];pool=[[[x],f(x)] for x in range(4,10)]
        clean=[[[x],f(x)] for x in [-1]+list(range(10,109))];altered=deepcopy(clean);altered[0][1]=0 if hidden else 7
        modes={'single':({'a':altered},{'a':['A']}),'one_corrupt':({'a':altered,'b':clean},{'a':['A'],'b':['B']}),'shared_root':({'a':altered,'b':altered},{'a':['A'],'b':['A']}),'all_corrupt_disjoint_claims':({'a':altered,'b':altered},{'a':['A'],'b':['B']}),'clean':({'a':clean,'b':clean},{'a':['A'],'b':['B']})}
        held=[[[x],f(x)] for x in range(-25,-1)]
        for mode,(sources,roots) in modes.items():
            m=InventiveMemory();r=m.learn('skill',train=train,pool=pool,audit_sources=sources,provenance=roots,budget=120,max_size=3)
            s=score(m,'skill',held);out.append({'seed':seed,'hidden':hidden,'mode':mode,'report':r,'false_promotion':r['promoted'] and s['wrong']>0,**s})
    return out


def coupled(seed):
    pts=list(product(('raw','ready'),product(range(5),repeat=2)));random.Random(seed).shuffle(pts)
    initial=UnifiedMind();initial.apply('coupled_start',('prep','x'),2,5)
    for i,(tag,v) in enumerate(pts[:8]):initial.apply('coupled_observe',*row(seed,'gate',5,'fit',i,tag,v))
    candidates=[row(seed,'gate',5,'pool',i,t,v) for i,(t,v) in enumerate(pts[8:28])]
    q=initial.coupled_query([r[:3] for r in candidates]);out=[]
    for active in (True,False):
        m=deepcopy(initial);chosen=None
        if q is not None:
            chosen=next(r for r in candidates if r[2]==q['action']) if active else random.Random(seed+1).choice(candidates)
            m.apply('coupled_observe',*chosen)
        for i,(tag,v) in enumerate(pts[28:34]):
            if m.coupled[('prep',1)].blocked:break
            m.apply('coupled_audit',*row(seed,'gate',5,'audit',i,tag,v))
        counts={'correct':0,'wrong':0,'abstained':0};held=[]
        for i,(tag,v) in enumerate(pts[34:]):
            s,v,a,t,y=row(seed,'gate',5,'held',i,tag,v);pred=m.predict((s,v),a)
            counts['abstained' if pred is None else 'correct' if pred==(t,y) else 'wrong']+=1
            held.append({'input':[sorted(s),v,a],'expected':[sorted(t),y],'prediction':None if pred is None else [sorted(pred[0]),pred[1]]})
        out.append({'seed':seed,'active':active,'queries':int(chosen is not None),'proposal':q,'selected':None if chosen is None else [sorted(chosen[0]),chosen[1],chosen[2]],'status':m.coupled[('prep',1)].status(),'held':held,**counts})
    return out


def campaign(seed,trials):
    t=[];i=[];c=[]
    for s in range(seed,seed+trials):t+=transfer(s);i+=iterative(s);c+=coupled(s)
    # The corruption scenario is deterministic; do not present identical
    # repeats as independent evidence. Run once, retaining all raw votes.
    e=evidence(seed)
    def aggregate(rs):return {k:sum(r[k] for r in rs) for k in ('correct','wrong','abstained')}
    summary={'transfer':{str(b):aggregate([r for r in t if r['reuse']==b]) for b in (True,False)},'iterative':{str(b):aggregate([r for r in i if r['adaptive']==b]) for b in (True,False)},'iterative_signed_shift':{str(b):aggregate([r['signed_zero_shift'] for r in i if r['adaptive']==b]) for b in (True,False)},'revision':aggregate([r['revision'] for r in i if 'revision' in r]),'coupled':{str(b):{**aggregate([r for r in c if r['active']==b]),'queries':sum(r['queries'] for r in c if r['active']==b)} for b in (True,False)},'evidence':[{'hidden':r['hidden'],'mode':r['mode'],'promoted':r['report']['promoted'],'false_promotion':r['false_promotion'],'reason':r['report']['reason'],'wrong':r['wrong']} for r in e]}
    return {'seed':seed,'trials':trials,'summary':summary,'transfer':t,'iterative':i,'coupled':c,'evidence':e,'claim':'authored diagnostic, not generality; root independence simulated, not externally established; equal caps not identical compute'}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--seed',type=int,default=620040);p.add_argument('--trials',type=int,default=4);p.add_argument('--output');p.add_argument('--check',action='store_true');a=p.parse_args()
    if not 1<=a.trials<=24:p.error('trial bound')
    r=campaign(a.seed,a.trials);s=r['summary'];print(json.dumps(s,indent=2))
    if a.output:Path(a.output).write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8')
    if a.check:
        # Check protocol invariants, not cherry-picked generalization scores.
        assert all(not row['report']['promoted'] for row in r['evidence'] if row['mode'] in ('single','shared_root','one_corrupt'))
        assert all(row['report']['search']['total_attempts']<=12000 for row in r['iterative'])
        assert s['transfer']['True']['correct']>0 and s['iterative']['True']['correct']>0
        assert s['coupled']['True']['queries']==s['coupled']['False']['queries']

if __name__=='__main__':main()

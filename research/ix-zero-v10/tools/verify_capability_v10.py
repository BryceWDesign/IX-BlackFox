"""Independent finite-grid interpreter and evidence audit for v10 milestone 1.

Re-enumerates every attempted composition, including rejected candidates,
checks complete source validation and macro lineage, recomputes scoring and
work counters from the pinned upstream ARC archive, verifies neural state
against a custom-only continuation. Ranking functions are replayed, not
independently re-derived; inherited relational solver is replayed unchanged.
"""
import argparse
from collections import Counter, deque
from itertools import product
import gzip
import hashlib
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from ix_zero.capability_v10 import OPS, Macro, digest
from ix_zero.capability_v10_experiment import (ARCHIVE,POLICY,data,order,order_programs,
    task_parts,expected,random_rank,geometry_rank,sham_library)
from ix_zero.neural_v10 import CustomMLP,design
from ix_zero.grid_relational import infer


def req(ok,msg):
    if not ok:raise ValueError(msg)


def same(a,b):return json.dumps(a,sort_keys=True,separators=(',',':'))==json.dumps(b,sort_keys=True,separators=(',',':'))

def frozen(g):return tuple(tuple(r) for r in g)

def canon(g):return g if g and g[0] and len(g)<=30 and len(g[0])<=30 else None

def decode(tokens,lib):
    return tuple(x for t in tokens for x in (lib[t].expanded if t in lib else (t,)))

def restore(record):
    out={}
    for name,m in record.items():
        expanded=tuple(m['expanded']);req(m['name']==name and name=='m:'+digest(expanded)[:24] and 2<=len(expanded)<=6 and set(expanded)<=set(OPS),'macro identity')
        out[name]=Macro(name,expanded,m['source'],m['evidence_digest'],m['validation_index'])
    return out


def programs(depth,lib):
    seen=set();out=[]
    for n in range(depth+1):
        for p in product(tuple(OPS)+tuple(sorted(lib)),repeat=n):
            s=decode(p,lib)
            if len(s)<=6 and s not in seen:seen.add(s);out.append(p)
    return tuple(out)


def op(g,t):
    h,w=len(g),len(g[0])
    if t=='hflip':return tuple(tuple(g[i][w-j-1] for j in range(w)) for i in range(h))
    if t=='vflip':return tuple(g[i] for i in range(h-1,-1,-1))
    if t=='transpose':return tuple(tuple(g[i][j] for i in range(h)) for j in range(w))
    if t=='rot90':return tuple(tuple(g[h-i-1][j] for i in range(h)) for j in range(w))
    if t=='rot270':return tuple(tuple(g[i][w-j-1] for i in range(h)) for j in range(w))
    if t=='left':return tuple(tuple(r[j] for j in range(w//2)) for r in g)
    if t=='right':return tuple(tuple(r[j] for j in range(w-w//2,w)) for r in g)
    if t=='top':return tuple(g[i] for i in range(h//2))
    if t=='bottom':return tuple(g[i] for i in range(h-h//2,h))
    if t=='tileh':return tuple(tuple(g[i][j%w] for j in range(2*w)) for i in range(h))
    if t=='tilev':return tuple(g[i%h] for i in range(2*h))
    if t=='scale2':return tuple(tuple(g[i//2][j//2] for j in range(2*w)) for i in range(2*h))
    freq={}
    for r in g:
        for v in r:freq[v]=freq.get(v,0)+1
    bg=0 if t=='crop0' else max(freq,key=freq.get)
    cells={(i,j) for i in range(h) for j in range(w) if g[i][j]!=bg}
    if not cells:return None
    if t in ('largest','smallest'):
        remaining=set(cells);groups=[]
        while remaining:
            seed=min(remaining);color=g[seed[0]][seed[1]];queue=deque([seed]);remaining.remove(seed);group=[seed]
            while queue:
                i,j=queue.popleft()
                for q in ((i-1,j),(i+1,j),(i,j-1),(i,j+1)):
                    if q in remaining and g[q[0]][q[1]]==color:remaining.remove(q);queue.append(q);group.append(q)
            groups.append(group)
        cells=set((max if t=='largest' else min)(groups,key=len))
    if t=='outline':
        return tuple(tuple(bg if (i,j) in cells and all(q in cells for q in ((i-1,j),(i+1,j),(i,j-1),(i,j+1))) else g[i][j] for j in range(w)) for i in range(h))
    req(t in ('crop0','crop_mode','largest','smallest'),'unsupported op')
    i0=min(i for i,j in cells);i1=max(i for i,j in cells);j0=min(j for i,j in cells);j1=max(j for i,j in cells)
    return tuple(tuple(g[i][j] for j in range(j0,j1+1)) for i in range(i0,i1+1))


def exec_program(seq,g,w):
    w['examples']+=1
    for t in seq:
        w['instructions']+=1;w['input_cells']+=len(g)*len(g[0]);g=canon(op(g,t))
        if g is None:break
    return g


def independent_fit(seq,train,w):
    w['candidates']+=1;mapping={}
    for x,y in train:
        z=exec_program(seq,x,w)
        if z is None or (len(z),len(z[0]))!=(len(y),len(y[0])):return None
        for i in range(len(y)):
            for j in range(len(y[i])):
                a,b=z[i][j],y[i][j];w['mapping_cells']+=1
                if a in mapping and mapping[a]!=b:return None
                mapping[a]=b
    return () if all(a==b for a,b in mapping.items()) else tuple(sorted(mapping.items()))


def independent_apply(seq,m,x,w):
    z=exec_program(seq,x,w)
    if z is None or not m:return z
    w['mapping_cells']+=len(z)*len(z[0]);m=dict(m)
    return None if any(v not in m for r in z for v in r) else tuple(tuple(m[v] for v in r) for r in z)


def synth(train,inputs,lib,depth,budget,rank):
    bank=programs(depth,lib);work=dict.fromkeys(('candidates','examples','instructions','input_cells','mapping_cells','ranking_rows','relational_candidates'),0)
    if rank is not None:
        bank=rank(train,bank,lib);work['ranking_rows']=len(bank)
    fits=[]
    for p in bank[:budget]:
        seq=decode(p,lib);m=independent_fit(seq,train,work)
        if m is not None:
            pred=tuple(independent_apply(seq,m,g,work) for g in inputs)
            fits.append({'tokens':p,'expanded':seq,'mapping':m,'cost':len(seq)+(len(m)+1 if m else 0),'outputs':pred})
    best=min((f['cost'] for f in fits),default=None);low=[f for f in fits if f['cost']==best]
    predictions=[];states=[];rivals=[]
    for i,x in enumerate(inputs):
        obs={y for a,y in train if a==x};v={f['outputs'][i] for f in low};rivals.append(len({f['outputs'][i] for f in fits}))
        if len(obs)>1:y,s=None,'conflicting_observations'
        elif len(obs)==1:y,s=next(iter(obs)),'observed'
        elif len(v)==1 and None not in v:y,s=next(iter(v)),'conditional_minimum_cost'
        else:y,s=None,'disputed' if low else 'no_fitting_program'
        predictions.append(y);states.append(s)
    return {'predictions':predictions,'states':states,'rival_counts':rivals,'minimum_cost':best,'bank_size':len(bank),'complete':len(bank)<=budget,'work':work,'fits':fits}


def score(p,y):
    p=[frozen(a) if a is not None else None for a in p];c=sum(a==b for a,b in zip(p,y));w=sum(a is not None and a!=b for a,b in zip(p,y));return dict(correct=c,wrong=w,withheld=len(y)-c-w,exact_task=int(c==len(y)))


def check_row(r,got,truth,context):
    for k,v in got.items():req(same(r[k],v),context+': '+k)
    req(r['score']==score(got['predictions'],truth),context+': score')


def audit(report):
    import numpy as np
    req(report['protocol']==POLICY and report['archive_sha256']==hashlib.sha256(ARCHIVE.read_bytes()).hexdigest(),'archive identity')
    src=data('training');dst=data('evaluation');sids=report['source_ids'];tids=report['target_ids'];budget=report['candidate_budget']
    req(sids==order(src,'source')[:len(sids)] and tids==order(dst,'target')[:len(tids)],'selection order')
    lib={};x=[];y=[];total=Counter();source_count=0
    riter=iter(report['source'])
    for key in sids:
        train,_=task_parts(src[key])
        if len(train)<2:continue
        row=next(riter);req(row['id']==key and row['prior_library']==list(lib),'source order')
        got=synth(train[:-1],[train[-1][0]],lib,2,100000,None);total.update(got['work']);source_count+=1
        valid={tuple(f['tokens']) for f in got['fits'] if f['outputs']==(train[-1][1],)}
        neg=order_programs([p for p in programs(2,lib) if p not in valid],key)[:max(16,4*len(valid))]
        req(same(row['validated_programs'],sorted(valid)) and same(row['sampled_negative_programs'],neg),'source training labels')
        req(row['source_evidence_digest']==digest(train) and same(row['work'],got['work']) and row['bank_size']==got['bank_size'],'source provenance/work')
        req(same(row['validation_prediction'],got['predictions'][0]) and same(row['validation_expected'],train[-1][1]) and row['minimum_cost']==got['minimum_cost'],'source validation')
        selected=tuple(sorted(valid))+tuple(neg);x.append(design(train[:-1],selected,lib));y.extend([1]*len(valid)+[0]*len(neg))
        usable=sorted({f['expanded'] for f in got['fits'] if f['cost']==got['minimum_cost'] and len(f['expanded'])>=2 and f['outputs']==(train[-1][1],)})
        m=None
        if usable and got['predictions']==[train[-1][1]] and got['states']==['conditional_minimum_cost'] and got['complete'] and len(lib)<12:
            seq=usable[0];name='m:'+digest(seq)[:24]
            if name not in lib:m=Macro(name,seq,key,digest(train),len(train)-1)
        req(same(row['macro'],None if m is None else m.__dict__),'macro admission')
        if m:lib[m.name]=m
    req(next(riter,None) is None and same({k:v.__dict__ for k,v in lib.items()},report['library']) and dict(total)==report['source_work'],'final source inventory')
    x=np.concatenate(x);y=np.asarray(y,dtype=np.float64);n=report['neural']
    req(n['feature_sha256']==hashlib.sha256(x.astype('<f8').tobytes()).hexdigest() and n['label_sha256']==hashlib.sha256(y.astype('<f8').tobytes()).hexdigest(),'neural corpus')
    req(n['source_feature_rows']==len(x) and n['positives']==int(y.sum()) and n['width']==x.shape[1] and n['custom_training_rows']==n['torch_training_rows']==n['parity_control_rows']==40*len(x) and not n['pretrained'] and not n['external_inference'],'neural accounting')
    model=CustomMLP(x.shape[1],seed=n['initial_seed']).restore(n['state']);control=CustomMLP(x.shape[1],seed=n['initial_seed']).train(x,y,steps=80)
    delta=max(float(np.max(np.abs(a-b))) for a,b in zip(model.params,control.params));req(delta<1e-10,'neural independent continuation')
    cold=CustomMLP(x.shape[1],seed=n['initial_seed']);sham=sham_library(lib);req(same({k:v.__dict__ for k,v in sham.items()},report['sham_library']),'sham provenance')
    config=(('primitive',1,{},None),('fixed_composition',2,{},None),('macro_composition',2,lib,None),('sham_composition',2,sham,None),('random_composition',2,{},random_rank),('geometry_composition',2,{},geometry_rank),('untrained_neural',2,{},cold.rank),('neural_composition',2,{},model.rank),('neural_macro_composition',2,lib,model.rank))
    req(set(report['targets'])=={v[0] for v in config},'arm set')
    audited=0;forecasts=0;candidate_checks=0
    for arm,depth,bank,rank in config:
        rows=report['targets'][arm];req([r['id'] for r in rows]==tids,'target order');scores=Counter();works=Counter()
        for r in rows:
            tr,ins=task_parts(dst[r['id']]);truth=expected(dst[r['id']]);got=synth(tr,ins,bank,depth,budget,rank)
            check_row(r,got,truth,arm+'/'+r['id']);audited+=1;forecasts+=len(ins);candidate_checks+=got['work']['candidates'];scores.update(r['score']);works.update(r['work'])
        req(report['summary'][arm]=={'tasks':len(rows),'score':dict(scores),'work':dict(works)},'summary '+arm)
        print('verified',arm,len(rows),'tasks',flush=True)
    bridged=0;old_scores=Counter();new_scores=Counter();extra=0
    for i,b in enumerate(report['bridge']):
        req(b['id']==tids[i],'bridge selection');tr,ins=task_parts(dst[b['id']]);truth=expected(dst[b['id']]);old=infer(tr,ins,budget=10000)
        req(same(old,b['v9']) and b['additional_relational_attempts']==old['attempted'],'inherited bridge replay')
        comp=report['targets']['neural_macro_composition'][i];p=[];states=[]
        for x,a,z in zip(ins,comp['predictions'],old['predictions']):
            a=None if a is None else frozen(a);meas={y for g,y in tr if g==x}
            if len(meas)>1:v,s=None,'conflicting_observations'
            elif len(meas)==1:v,s=next(iter(meas)),'observed'
            elif a is not None and z is not None and a!=z:v,s=None,'cross_grammar_dispute'
            elif a is not None or z is not None:v,s=a if a is not None else z,'conditional_proposal'
            else:v,s=None,'withheld'
            p.append(v);states.append(s)
        req(same(p,b['predictions']) and states==b['states'] and b['score']==score(p,truth) and b['v9_score']==score(old['predictions'],truth) and b['composition_work']==comp['work'] and not b['authorization'],'bridge result')
        bridged+=1;old_scores.update(b['v9_score']);new_scores.update(b['score']);extra+=old['attempted']
    req(report['bridge_summary']==dict(tasks=bridged,v9=dict(old_scores),combined=dict(new_scores),extra_relational_attempts=extra),'bridge summary')
    smoke=report['authored_control'];source=tuple((frozen(a),frozen(b)) for a,b in smoke['source_train']);m=smoke['source_macro'];req(m['evidence_digest']==digest(source),'authored source identity')
    sr=synth(source[:-1],[source[-1][0]],{},2,100000,None);req(sr['predictions']==[source[-1][1]] and sr['work']==smoke['source_work'],'authored source validation')
    ml=restore({m['name']:m});req(any(f['expanded']==tuple(m['expanded']) and f['outputs']==(source[-1][1],) and f['cost']==sr['minimum_cost'] for f in sr['fits']),'authored source macro')
    tr=tuple((frozen(a),frozen(b)) for a,b in smoke['train']);ins=tuple(frozen(g) for g in smoke['inputs']);truth=tuple(frozen(g) for g in smoke['expected'])
    for name,depth,bank in [('primitive',1,{}),('composed',2,{}),('recalled',1,ml),('removed',1,{})]:check_row(smoke['arms'][name],synth(tr,ins,bank,depth,100000,None),truth,'authored '+name)
    print(json.dumps({'source_episodes':source_count,'source_candidates':total['candidates'],'target_trajectories':audited,'target_forecasts':forecasts,'target_candidate_checks':candidate_checks,'bridge_replays':bridged,'macros':len(lib),'neural_parameter_max_difference':delta,'authored_arms_verified':4},indent=2))


def audit_evidence(path):
    d=json.loads(path.read_bytes());tot={k:Counter() for k in ('ambiguous_native','ambiguous_evidence_only','revealed_native','revealed_evidence_only')}
    def check(r,t,h,prefix):
        direct={int(k):tuple(v) for k,v in r['direct'].items()};parity={int(k):v for k,v in r['parity'].items()}
        req(all(t[k]==v for k,v in direct.items()) and all((t[k][0]^t[k][1])==v for k,v in parity.items()),'raw evidence')
        options=[p for p in product((0,1),repeat=2) if (h not in direct or p==direct[h]) and (h not in parity or p[0]^p[1]==parity[h])]
        ent=[next(iter(s)) if len(s)==1 else None for s in ({p[k] for p in options} for k in range(2))]
        req(same(options,r['options']) and ent==r['entailed'],'exact envelope')
        for k,q in enumerate(r['readout']):
            req(q['value']==ent[k] and not q['authorization'],'evidence readout')
            witness=q['support']['countermodel']
            if witness is not None:req(all(tuple(witness[c][j] for c in range(2))==v for j,v in direct.items()) and all((witness[0][j]^witness[1][j])==v for j,v in parity.items()) and witness[k][h]!=q['conditional_proposal'],'countermodel')
            for field,arm in [('value','evidence_only'),('conditional_proposal','native')]:
                v=q[field];tot[prefix+'_'+arm]['withheld' if v is None else 'correct' if v==t[h][k] else 'wrong']+=1
    for p in d['pairs']:
        a=tuple(tuple(v) for v in p['table']);b=tuple(tuple(v) for v in p['other']);h=p['held'];req(all(a[k]==b[k] for k in range(6) if k!=h) and b[h]==tuple(1-v for v in a[h]),'twin structure')
        check(p['shared'],a,h,'ambiguous');check(p['shared'],b,h,'ambiguous')
    for p in d['revealed']:check(p['record'],tuple(tuple(v) for v in p['table']),p['held'],'revealed')
    req(all(dict(v)==d[k] for k,v in tot.items()),'evidence summary');print('Verified raw receipts and exact evidence envelope:',len(d['pairs']),'twin pairs;',len(d['revealed']),'revealed episodes.')

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('campaign',type=Path);p.add_argument('--evidence',type=Path);a=p.parse_args()
    raw=a.campaign.read_bytes();audit(json.loads(gzip.decompress(raw) if a.campaign.suffix=='.gz' else raw))
    if a.evidence:audit_evidence(a.evidence)

"""Independently audit receipt-derived features, repair choices, source labels,
network training and target evaluation. Optional same-environment fresh replay.
"""
import argparse,gzip,json,sys
from pathlib import Path
from collections import Counter
import numpy as np
from verify_reciprocal_v10 import (RAW,PROFILES,require,canonical,sha,prior_audit,data_audit,check_search,vcount,label,as_tuple)


def feature_vector(old,rule,cs):
    single=[(i,y) for i,y in cs if len(i)==1];pair=[(i,y) for i,y in cs if len(i)==2]
    mismatch=[i for i,y in pair if rule[old[i[0]]*2+old[i[1]]]!=y]
    return [len(single)/2,len(pair)/7,sum(old[i[0]]!=y for i,y in single)/2,len(mismatch)/7]+[sum(RAW[i[0]][j]!=RAW[i[1]][j] for i in mismatch)/7 for j in range(3)]


def attempt_check(r,old,rule,cs,data,lang,counts):
    m=check_search(r['search'],old,rule,cs['sparse'],lang,counts)
    v=None if m is None else vcount(m,cs['validation'],len(data['validation'])-len(cs['validation']))
    ok=v is not None and v['correct']>0 and v['wrong']==v['missing']==0
    require(r['validation']==v and r['admitted']==ok,'neural method validation');return m,ok


def logits(params,x):
    a,b,c,d=params;return (np.tanh(x@a+b)@c+d).ravel()


def train(params,x,y,steps,lr):
    # Independent full-batch binary cross-entropy gradient expressed as
    # outer products. PyTorch and custom tensors must match this within
    # floating-point tolerance; no call to the learner's training functions.
    a,b,c,d=[np.asarray(p,dtype=np.float64).copy() for p in params]
    for _ in range(steps):
        h=np.tanh(x@a+b);p=1/(1+np.exp(-(h@c+d).ravel()));e=(p-y)/len(y)
        delta=e[:,None]*c.T*(1-h*h)
        ga=np.einsum('ni,nj->ij',x,delta);gb=delta.sum(0);gc=np.einsum('ni,n->i',h,e)[:,None];gd=np.asarray([e.sum()])
        a,b,c,d=[v-lr*g for v,g in zip((a,b,c,d),(ga,gb,gc,gd))]
    return [a,b,c,d]


def audit(r):
    require(r['protocol']=='m4-neural-v1' and 1<=r['trials']<=8,'protocol');counts=Counter();bank,ids,old,rule=prior_audit(r,73901,counts);source=r['source'];x=[];y=[]
    profiles=[p for p in PROFILES if p!='nonlocal_majority'];require(len(source)==8*len(profiles),'source inventory')
    for i,z in enumerate(source):
        p=profiles[i%len(profiles)];seed=73910+i//len(profiles);require(z['profile']==p,'source profile');d=z['data'];cs=data_audit(d,old,p,seed,counts);f=feature_vector(old,rule,cs['sparse']);require(z['features']==f,'source features');_,local=attempt_check(z['local'],old,rule,cs,d,'local',counts);_,full=attempt_check(z['full'],old,rule,cs,d,'full',counts);want=int(full and not local);require(z['label']==want,'source method label');x.append(f);y.append(want)
    x=np.asarray(x);y=np.asarray(y);rng=np.random.default_rng(73901);initial=[rng.normal(0,.15,(7,8)),np.zeros(8),rng.normal(0,.15,(8,1)),np.zeros(1)]
    require(all(np.array_equal(a,b) for a,b in zip(initial,r['initial'])),'initial random parameters')
    custom=train(initial,x,y,80,.2);final=train(custom,x,y,80,.2)
    errors={}
    for key,ps in [('custom',custom),('final',final)]:
        error=max(float(np.max(np.abs(a-np.asarray(b)))) for a,b in zip(ps,r[key]));require(error<1e-10,'training mismatch');errors[key]=error
    require(r['training']=={'rows':len(x),'steps':160,'row_updates':160*len(x),'feature_count':7,'custom_steps':80,'torch_steps':80,'lr':.2},'training work')
    summary={};require(len(r['target'])==len(PROFILES)*r['trials'],'target inventory')
    for i,z in enumerate(r['target']):
        p=PROFILES[i%len(PROFILES)];seed=74101+i//len(PROFILES);require(z['profile']==p,'target profile');d=z['data'];cs=data_audit(d,old,p,seed,counts);f=feature_vector(old,rule,cs['sparse']);require(z['features']==f,'target features')
        scores={k:round(float(logits([np.asarray(v) for v in r[key]],np.asarray([f]))[0]),10) for k,key in [('untrained','initial'),('custom','custom'),('hybrid','final')]};require(all(abs(scores[k]-z['scores'][k])<1e-9 for k in scores),'target logits')
        arms={'fixed_local':'local','fixed_full':'full',**{k:'full' if v>=0 else 'local' for k,v in scores.items()}};require(set(z['results'])==set(arms),'method inventory')
        for k,lang in arms.items():
            a=z['results'][k];m,ok=attempt_check(a,old,rule,cs,d,lang,counts);correct=sum(v==label(old,p,raw) for raw,v in zip(RAW,m)) if ok else 0;expected={'correct':correct,'wrong':8-correct if ok else 0,'withheld':0 if ok else 8};require(all(a[q]==v for q,v in expected.items()),'target outcome');counts['target_forecasts']+=8
            t=summary.setdefault(k,Counter());t.update(expected);t.update({q:a['search']['work'][q] for q in ('candidates','constraint_checks')})
    require(summary==r['summary'],'neural aggregate');return {'counts':dict(counts),'parameter_max_absolute_error':errors,'positive_source_method_labels':int(sum(y))}


def main():
    p=argparse.ArgumentParser();p.add_argument('artifact',type=Path);p.add_argument('--replay',action='store_true');a=p.parse_args();raw=gzip.decompress(a.artifact.read_bytes());r=json.loads(raw);require(canonical(r)==raw,'canonical record');print(json.dumps(audit(r),sort_keys=True),flush=True);print('Independent neural M4 audit passed',sha(r),flush=True)
    if a.replay:
        from ix_zero.reciprocal_neural_v10 import campaign
        require(canonical(campaign(r['trials']))==raw,'neural replay mismatch');print('Fresh neural M4 replay byte-identical.',flush=True)
if __name__=='__main__':main()

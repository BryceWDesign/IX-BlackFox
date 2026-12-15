"""Frozen public ARC experiment and bounded acquisition positive controls.

Only demonstration pairs enter a learner. Expected target outputs remain in
this evaluator, after predictions are frozen. Public data are not blind.
"""
import argparse
from collections import Counter
from itertools import product
import random
import gzip
import hashlib
import json
from pathlib import Path
import tarfile
from .capability_v10 import (OPS, Macro, Work, acquire_macro, candidates, checked,
                             digest, execute, synthesize, relational_bridge, expand)
from .neural_v10 import CustomMLP, design, torch_train

ARCHIVE=Path(__file__).resolve().parents[1]/'results/v7_external/reviewer/ARC-AGI-master-399030444e0a.tar.gz'
POLICY='v10-m1-public-arc-frozen-20261214'


def data(split):
    out={}
    with tarfile.open(ARCHIVE,'r:gz') as t:
        for m in t:
            parts=m.name.split('/')
            if m.isfile() and len(parts)==4 and parts[1:3]==['data',split] and parts[-1].endswith('.json'):
                if m.size>2000000:raise ValueError('oversized task')
                key=parts[-1][:-5]
                if key in out:raise ValueError('duplicate task')
                with t.extractfile(m) as f:out[key]=json.load(f)
    if len(out)!=400:raise ValueError('unexpected ARC corpus size')
    return out


def order(ids,tag):return sorted(ids,key=lambda s:digest((POLICY,tag,s)))

def task_parts(task):
    return tuple((checked(p['input']),checked(p['output'])) for p in task['train']),tuple(checked(p['input']) for p in task['test'])

def expected(task):return tuple(checked(p['output']) for p in task['test'])

def score(p,y):
    if len(p)!=len(y):raise ValueError('forecast count')
    c=sum(a==b for a,b in zip(p,y));w=sum(a is not None and a!=b for a,b in zip(p,y))
    return {'correct':c,'wrong':w,'withheld':len(y)-c-w,'exact_task':int(c==len(y))}

def aggregate(rows):
    counts=Counter();work=Counter()
    for r in rows:
        counts.update(r['score']);work.update(r.get('work',{}))
    return {'tasks':len(rows),'score':dict(counts),'work':dict(work)}


def learn(source,ids):
    import numpy as np
    library={};rows=[];xs=[];ys=[]
    for k in ids:
        train,_=task_parts(source[k])
        if len(train)<2:continue
        # Frozen library at each source step, no target or source test outputs.
        before=dict(library);macro,r=acquire_macro(k,train,before,depth=2,budget=100000)
        bank=candidates(2,before);valid={tuple(f['tokens']) for f in r['fits'] if f['outputs']==(train[-1][1],)}
        # All positives, deterministic bounded subsample of negatives. All
        # rejected candidates were actually evaluated and charged by synthesis.
        neg=[p for p in bank if p not in valid];neg=order_programs(neg,k)[:max(16,4*len(valid))]
        selected=tuple(sorted(valid))+tuple(neg)
        if selected:
            xs.append(design(train[:-1],selected,before));ys.extend([1]*len(valid)+[0]*len(neg))
        if macro and len(library)<12:library[macro.name]=macro
        else:macro=None
        rows.append({'id':k,'prior_library':list(before),'validated_programs':[list(p) for p in sorted(valid)],
                     'sampled_negative_programs':[list(p) for p in neg],'macro':None if macro is None else macro.__dict__,
                     'source_evidence_digest':digest(train),'work':r['work'],'bank_size':r['bank_size'],
                     'minimum_cost':r['minimum_cost'],'validation_prediction':r['predictions'][0],
                     'validation_expected':train[-1][1]})
    return library,rows,np.concatenate(xs),np.asarray(ys,dtype=np.float64)


def order_programs(ps,k):return sorted(ps,key=lambda p:digest((POLICY,k,p)))


def train_backends(x,y):
    import numpy as np
    import torch
    torch.set_num_threads(1)
    m=CustomMLP(x.shape[1],seed=20261214);m.train(x,y,steps=40)
    custom_state=m.state();custom=CustomMLP(x.shape[1]).restore(custom_state)
    # Independent matched continuation verifies actual interchange, not merely imports.
    custom.train(x,y,steps=40)
    torch_train(m,x,y,steps=40)
    delta=max(float(np.max(np.abs(a-b))) for a,b in zip(m.params,custom.params))
    logits_delta=float(np.max(np.abs(m.logits(x)-custom.logits(x))))
    if delta>1e-10 or logits_delta>1e-9:raise AssertionError('backend disagreement')
    return m,{'initial_seed':20261214,'width':x.shape[1],'hidden':16,'source_feature_rows':len(x),
              'positives':int(y.sum()),'feature_sha256':hashlib.sha256(x.astype('<f8').tobytes()).hexdigest(),
              'label_sha256':hashlib.sha256(y.astype('<f8').tobytes()).hexdigest(),
              'custom_training_rows':40*len(x),'torch_training_rows':40*len(x),
              'parity_control_rows':40*len(x),'matrix_parameter_count':sum(p.size for p in m.params),
              'max_parameter_delta':delta,'max_logit_delta':logits_delta,'state':m.state(),
              'numpy_version':np.__version__,'torch_version':torch.__version__,
              'pretrained':False,'external_inference':False}


def sham_library(library):
    # Equally long different compositions, generated without target knowledge.
    seen={m.expanded for m in library.values()};out={};rng=random.Random(99171)
    for m in library.values():
        for _ in range(10000):
            v=tuple(rng.choice(OPS) for _ in m.expanded)
            if v not in seen:break
        else:raise RuntimeError('sham vocabulary exhausted')
        seen.add(v);name='m:'+digest(v)[:24]
        out[name]=Macro(name,v,'sham',digest(v),-1)
    return out


def compact(result,truth):
    return {'predictions':result['predictions'],'states':result['states'],'rival_counts':result['rival_counts'],
            'minimum_cost':result['minimum_cost'],'bank_size':result['bank_size'],'complete':result['complete'],
            'work':result['work'],'fits':result['fits'],'score':score(result['predictions'],truth)}


def positive_control():
    # Authored smoke test, not independent evidence of developmental transfer.
    # Generate non-symmetric foreground rectangles with padding, then apply
    # two existing operations. The learner sees only demonstration pairs.
    import random
    rng=random.Random(7271);grids=[]
    for _ in range(12):
        g=[[0]*7 for _ in range(6)]
        for i in range(1,4):
            for j in range(2,6):g[i][j]=rng.randrange(1,6)
        grids.append(checked(g))
    def target(g):return execute(('crop0','rot90'),g,{},Work())
    src=tuple((g,target(g)) for g in grids[:4]);macro,r=acquire_macro('authored-smoke',src,{},budget=100000)
    lib={} if macro is None else {macro.name:macro}
    # Fresh source variations of the same relationship, not a new domain.
    train=tuple((g,target(g)) for g in grids[4:7]);inputs=tuple(grids[7:]);truth=tuple(target(g) for g in inputs)
    arms={}
    for label,d,b in [('primitive',1,{}),('composed',2,{}),('recalled',1,lib),('removed',1,{})]:
        arms[label]=compact(synthesize(train,inputs,depth=d,library=b,budget=100000),truth)
    return {'source_macro':None if macro is None else macro.__dict__,'source_train':src,'source_work':r['work'],
            'train':train,'inputs':inputs,'expected':truth,'arms':arms,
            'scope':'authored recurring relation; no general transfer claim'}


def random_rank(train,programs,library):
    # Task identity is not a feature; deterministic permutation uses visible demos.
    return tuple(sorted(programs,key=lambda p:digest((POLICY,digest(train),p))))


def geometry_rank(train,programs,library):
    # Fixed cheap abstract interpreter for dimensions only. Unknown cropping
    # geometry is not treated as a proof of incompatibility.
    def shape(g,ops):
        h,w=len(g),len(g[0])
        for op in ops:
            if op in ('transpose','rot90','rot270'):h,w=w,h
            elif op in ('left','right'):w//=2
            elif op in ('top','bottom'):h//=2
            elif op=='tileh':w*=2
            elif op=='tilev':h*=2
            elif op=='scale2':h*=2;w*=2
            elif op in ('crop0','crop_mode','largest','smallest'):return None
            if min(h,w)<1 or max(h,w)>30:return (-1,-1)
        return h,w
    def key(p):
        ops=expand(p,library);shapes=[shape(x,ops) for x,y in train]
        incompatible=sum(s is not None and s!=(len(y),len(y[0])) for s,(_,y) in zip(shapes,train))
        unknown=sum(s is None for s in shapes)
        return incompatible,unknown,len(ops),p
    return tuple(sorted(programs,key=key))


def run(source_limit=120,eval_limit=400,bridge_limit=20,budget=128):
    src=data('training');dst=data('evaluation');source_ids=order(src,'source')[:source_limit];target_ids=order(dst,'target')[:eval_limit]
    lib,source_rows,x,y=learn(src,source_ids);model,neural=train_backends(x,y);sham=sham_library(lib)
    arms={'primitive':[],'fixed_composition':[],'macro_composition':[],'sham_composition':[],
          'random_composition':[],'geometry_composition':[],'untrained_neural':[],
          'neural_composition':[],'neural_macro_composition':[]};bridge=[]
    cold=CustomMLP(x.shape[1],seed=20261214)
    for i,k in enumerate(target_ids):
        train,inputs=task_parts(dst[k]);truth=expected(dst[k])
        config=(('primitive',1,{},None),('fixed_composition',2,{},None),('macro_composition',2,lib,None),
                ('sham_composition',2,sham,None),('random_composition',2,{},random_rank),
                ('geometry_composition',2,{},geometry_rank),('untrained_neural',2,{},cold.rank),
                ('neural_composition',2,{},model.rank),('neural_macro_composition',2,lib,model.rank))
        current={}
        for name,depth,bank,ranker in config:
            result=synthesize(train,inputs,depth=depth,library=bank,budget=budget,ranker=ranker)
            row=compact(result,truth);row['id']=k;arms[name].append(row);current[name]=result
        if i<bridge_limit:
            b=relational_bridge(train,inputs,current['neural_macro_composition'],budget=10000)
            b['id']=k;b['score']=score(b['predictions'],truth);b['v9_score']=score(b['v9']['predictions'],truth);bridge.append(b)
    return {'protocol':POLICY,'archive_sha256':hashlib.sha256(ARCHIVE.read_bytes()).hexdigest(),
            'source_ids':source_ids,'target_ids':target_ids,'candidate_budget':budget,'source':source_rows,
            'library':{k:v.__dict__ for k,v in lib.items()},'sham_library':{k:v.__dict__ for k,v in sham.items()},
            'neural':neural,'targets':arms,'bridge':bridge,'authored_control':positive_control(),
            'summary':{k:aggregate(v) for k,v in arms.items()},
            'source_work':dict(sum_counters(r['work'] for r in source_rows)),
            'bridge_summary':{'tasks':len(bridge),'v9':dict(sum_counters(r['v9_score'] for r in bridge)),
                              'combined':dict(sum_counters(r['score'] for r in bridge)),
                              'extra_relational_attempts':sum(r['additional_relational_attempts'] for r in bridge)}}


def sum_counters(rows):
    c=Counter()
    for r in rows:c.update(r)
    return c


def main():
    p=argparse.ArgumentParser();p.add_argument('--source',type=int,default=120);p.add_argument('--evaluation',type=int,default=400)
    p.add_argument('--bridge',type=int,default=20);p.add_argument('--budget',type=int,default=128);p.add_argument('--out',required=True,type=Path);a=p.parse_args()
    if not 1<=a.source<=400 or not 1<=a.evaluation<=400 or not 0<=a.bridge<=a.evaluation:p.error('invalid campaign size')
    r=run(a.source,a.evaluation,a.bridge,a.budget);raw=json.dumps(r,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
    a.out.write_bytes(gzip.compress(raw,mtime=0) if a.out.suffix=='.gz' else raw)
    print(json.dumps({'summary':r['summary'],'source_work':r['source_work'],'library_size':len(r['library']),
                      'bridge':r['bridge_summary'],'authored_control':{k:v['score'] for k,v in r['authored_control']['arms'].items()},
                      'neural':{k:v for k,v in r['neural'].items() if k!='state'}},indent=2))

if __name__=='__main__':main()

"""Exploratory follow-up after the frozen direct-composition study.

Applies executable prefixes to the inherited relational solver rather than
merging predictions. The selection hash is independent of task outcomes;
this is a public, already exposed dataset, not blind evaluation.
"""
import argparse
from collections import Counter
import gzip
import hashlib
import json
from pathlib import Path
from .capability_v10 import Macro,compose_relational,digest
from .capability_v10_experiment import data,order,task_parts,expected,score,aggregate,geometry_rank,random_rank,sham_library
from .neural_v10 import CustomMLP
from .grid_relational import infer

TAG='v10-m1-relational-followup'


def run(campaign,limit=32):
    prior=json.loads(gzip.decompress(campaign.read_bytes()));lib={k:Macro(m['name'],tuple(m['expanded']),m['source'],m['evidence_digest'],m['validation_index']) for k,m in prior['library'].items()}
    n=prior['neural'];model=CustomMLP(n['width'],seed=n['initial_seed']).restore(n['state']);cold=CustomMLP(n['width'],seed=n['initial_seed']);sham=sham_library(lib)
    tasks=data('evaluation');ids=order(tasks,TAG)[:limit];arms={k:[] for k in ('native','fixed_prefix','geometry_prefix','random_prefix','cold_neural_prefix','trained_prefix','trained_macro_prefix','trained_sham_prefix')}
    for k in ids:
        train,inputs=task_parts(tasks[k]);truth=expected(tasks[k]);native=infer(train,inputs,budget=10000)
        arms['native'].append({'id':k,'native':native,'score':score(native['predictions'],truth),'work':{'relational_candidates':native['attempted'],'calls':1}})
        for name,bank,rank in [('fixed_prefix',{},None),('geometry_prefix',{},geometry_rank),('random_prefix',{},random_rank),('cold_neural_prefix',{},cold.rank),('trained_prefix',{},model.rank),('trained_macro_prefix',lib,model.rank),('trained_sham_prefix',sham,model.rank)]:
            r=compose_relational(train,inputs,library=bank,ranker=rank,prefix_limit=8,budget=10000,per_call=2000)
            r['id']=k;r['score']=score(r['predictions'],truth);r['work']['calls']=sum(q['status']=='executed' for q in r['records']);arms[name].append(r)
    return {'protocol':TAG,'parent_campaign_sha256':hashlib.sha256(campaign.read_bytes()).hexdigest(),'ids':ids,'budget':10000,'per_call':2000,'prefix_limit':8,'arms':arms,'summary':{k:aggregate(v) for k,v in arms.items()}}

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('campaign',type=Path);p.add_argument('--limit',type=int,default=32);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
    if not 1<=a.limit<=400:p.error('limit')
    r=run(a.campaign,a.limit);a.out.write_bytes(gzip.compress(json.dumps(r,sort_keys=True,separators=(',',':')).encode(),mtime=0));print(json.dumps(r['summary'],indent=2))

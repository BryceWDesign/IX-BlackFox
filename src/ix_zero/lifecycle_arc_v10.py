"""Public ARC challenge through the lifecycle grid path; no blind evaluation.

Reuses M1's frozen source-trained parameters and library, with their acquisition
costs charged explicitly. No target answers enter Lifecycle.grid. Native uses
its original candidate cap; prefix arms share a cumulative candidate cap.
"""
import argparse,gzip,json,hashlib
from pathlib import Path
from .capability_v10 import Macro,digest
from .capability_v10_experiment import data,order,task_parts,expected,score,aggregate,geometry_rank
from .lifecycle_v10 import Lifecycle
from .neural_v10 import CustomMLP
from .grid_relational import infer


def campaign(parent,limit=64):
    if not 1<=limit<=400:raise ValueError('limit')
    parent=Path(parent);raw=parent.read_bytes();p=json.loads(gzip.decompress(raw));n=p['neural'];lib={k:Macro(m['name'],tuple(m['expanded']),m['source'],m['evidence_digest'],m['validation_index']) for k,m in p['library'].items()}
    model=CustomMLP(n['width'],seed=n['initial_seed']).restore(n['state']);tasks=data('evaluation');ids=order(tasks,'m5-frozen-public')[:limit];arms={k:[] for k in ('native','fixed','geometry','learned','learned_without_library')}
    for k in ids:
        train,inputs=task_parts(tasks[k]);y=expected(tasks[k]);r=infer(train,inputs,budget=10000)
        arms['native'].append({'id':k,'result':r,'score':score(r['predictions'],y),'work':{'relational_candidates':r['attempted'],'calls':1}})
        for arm,bank,ranker in [('fixed',{},None),('geometry',{},geometry_rank),('learned',lib,model.rank),('learned_without_library',{},model.rank)]:
            # One isolated task session prevents target output from feeding
            # subsequent tasks. Source learning stays frozen across the split.
            r=Lifecycle().grid(train,inputs,library=bank,ranker=ranker,prefix_limit=8,budget=10000,per_call=2000)
            arms[arm].append({'id':k,'result':r,'score':score(r['predictions'],y),'work':dict(r['work'],calls=sum(q['status']=='executed' for q in r['records']))})
    return {'protocol':'m5-public-arc-v1','parent_sha256':hashlib.sha256(raw).hexdigest(),'ids':ids,'source_cost':{k:v for k,v in n.items() if k!='state'},'arms':arms,'summary':{k:aggregate(v) for k,v in arms.items()}}

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('parent',type=Path);p.add_argument('--limit',type=int,default=64);p.add_argument('--out',type=Path,required=True);a=p.parse_args();r=campaign(a.parent,a.limit);a.out.write_bytes(gzip.compress(json.dumps(r,sort_keys=True,separators=(',',':')).encode(),mtime=0));print(json.dumps(r['summary'],indent=2));print('digest',digest(r))

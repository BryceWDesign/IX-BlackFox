"""External ARC comparison on a fresh, pinned sample, frozen before labels.

Supply the upstream evaluation split and previous selection records. No task
labels enter worker requests. Source and task hashes are checked at scoring.
The adaptive portfolio has a shared 30,000-candidate grant; individual solvers
have 10,000 each, not matched wall-clock or instruction budgets.
"""
import argparse
import hashlib
import json
from pathlib import Path
import random
import subprocess
import sys
import time
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from ix_zero.external_eval import run_worker
from ix_zero.exploration import grid, freeze
from tools.frozen_arc import EXCLUDED

ARMS={'original':10000,'objects':10000,'relational':10000,'adaptive_portfolio':30000}

def fingerprints():
    paths=sorted((ROOT/'ix_zero').rglob('*.py'))+[Path(__file__).resolve(),ROOT/'tools/frozen_arc.py']
    return {p.relative_to(ROOT).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}

def select(folder,prior,count,seed):
    excluded=set(EXCLUDED)
    for p in prior:excluded.update(json.loads(Path(p).read_bytes())['ids'])
    eligible=sorted(p.stem for p in Path(folder).glob('*.json') if p.stem not in excluded)
    if not 1<=count<=len(eligible):raise ValueError('insufficient unexposed files')
    return {'seed':seed,'ids':random.Random(seed).sample(eligible,count),'count':count,'eligible_ids':eligible,'excluded':sorted(excluded),'source_hashes':fingerprints(),'candidate_grants':ARMS}

def evaluate(folder,record):
    if record['source_hashes']!=fingerprints() or record['candidate_grants']!=ARMS:raise ValueError('source or grant changed')
    rows=[]
    for ident in record['ids']:
        blob=(Path(folder)/(ident+'.json')).read_bytes();t=json.loads(blob);train=[(r['input'],r['output']) for r in t['train']];inputs=[r['input'] for r in t['test']]
        candidates={}
        for mode,budget in ARMS.items():
            start=time.monotonic();error=None
            try:
                r=run_worker(mode,train,inputs,budget,timeout=60);p=[None if v is None else grid(freeze(v)) for v in r['predictions']]
                if len(p)!=len(inputs):raise ValueError('prediction count')
                if not 0<=r['attempted']<=budget:raise ValueError('grant exceeded')
            except (ValueError,KeyError,TypeError,subprocess.TimeoutExpired,subprocess.CalledProcessError) as exc:
                error=type(exc).__name__+': '+str(exc)[:200];r={};p=[None]*len(inputs)
            candidates[mode]=(p,r,error,time.monotonic()-start)
        expected=[grid(freeze(v['output'])) for v in t['test']]
        for mode,(p,r,error,elapsed) in candidates.items():
            correct=sum(x==y for x,y in zip(p,expected));abstain=sum(x is None for x in p)
            rows.append({'id':ident,'task_sha256':hashlib.sha256(blob).hexdigest(),'solver':mode,'correct':correct,'wrong':len(expected)-correct-abstain,'abstentions':abstain,'exact_task':correct==len(expected),'attempted':r.get('attempted',0),'error':error,'seconds':elapsed,'predictions':p,'expected':expected,'selection_trace':r.get('trace',[]),'fold_scores':r.get('fold_scores',{}),'selected':r.get('selected',[])})
    if record['source_hashes']!=fingerprints():raise ValueError('source changed during run')
    return {'selection':record,'rows':rows,'summary':{name:{'exact_tasks':sum(r['exact_task'] for r in rows if r['solver']==name),**{k:sum(r[k] for r in rows if r['solver']==name) for k in ('correct','wrong','abstentions','attempted','seconds')},'errors':sum(r['error'] is not None for r in rows if r['solver']==name)} for name in ARMS},'claim':'fresh public ARC-AGI-1 sample, known exposure excluded, not official evaluation; aggregate candidate cap matched to three individual caps, not compute'}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('folder');p.add_argument('--prior',action='append',default=[]);p.add_argument('--count',type=int,default=30);p.add_argument('--seed',type=int,default=730071);p.add_argument('--selection',required=True);p.add_argument('--output',required=True);a=p.parse_args()
    sel=select(a.folder,a.prior,a.count,a.seed);path=Path(a.selection)
    if path.exists():
        if json.loads(path.read_bytes())!=sel:raise ValueError('selection mismatch')
    else:path.write_bytes((json.dumps(sel,indent=2)+'\n').encode())
    report=evaluate(a.folder,sel);Path(a.output).write_bytes((json.dumps(report,indent=2)+'\n').encode());print(json.dumps(report['summary'],sort_keys=True))

if __name__=='__main__':main()

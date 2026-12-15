"""Frozen seeded external ARC training-directory comparison.

Requires an unmodified upstream data/training directory supplied by the host.
Selects task IDs before reading task contents and writes a selection record.
This is not an official score. Public training data cannot prove blind exposure
history; the excluded IDs are only the previously documented six-task sample.
"""
import argparse
import hashlib
import json
from pathlib import Path
import random
import sys
import time
import subprocess

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from ix_zero.external_eval import run_worker
from ix_zero.exploration import grid, freeze

EXCLUDED={'00576224','007bbfb7','0520fde7','08ed6ac7','9172f3a0','d037b0a7'}


def hashes():
    paths=sorted((ROOT/'ix_zero').rglob('*.py'))+[Path(__file__).resolve()]
    return {p.relative_to(ROOT).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}


def selection(folder,count,seed,budget):
    if not 1<=count<=400 or not 1<=budget<=20000:raise ValueError('sample or budget')
    names=sorted(p.stem for p in Path(folder).glob('*.json') if p.stem not in EXCLUDED)
    if len(names)<count:raise ValueError('insufficient non-excluded task files; no result')
    return {'seed':seed,'count':count,'ids':random.Random(seed).sample(names,count),'eligible_ids':names,'excluded':sorted(EXCLUDED),'candidate_cap_per_solver':budget,'source_hashes':hashes()}


def evaluate(folder,selection_record):
    if hashes()!=selection_record['source_hashes']:raise ValueError('solver source changed after selection')
    if selection(folder,selection_record['count'],selection_record['seed'],selection_record['candidate_cap_per_solver'])!=selection_record:raise ValueError('selection record mismatch')
    arms={'enumerator':'original','objects':'objects','relational':'relational'};rows=[]
    for ident in selection_record['ids']:
        blob=(Path(folder)/(ident+'.json')).read_bytes();task=json.loads(blob)
        train=[(r['input'],r['output']) for r in task['train']];inputs=[r['input'] for r in task['test']]
        # Final labels never go to a solver. Each sees identical train/input data.
        results={}
        for name,mode in arms.items():
            start=time.monotonic();error=None
            try:
                r=run_worker(mode,train,inputs,selection_record['candidate_cap_per_solver'],timeout=60)
                pred=[None if p is None else grid(freeze(p)) for p in r['predictions']]
                if len(pred)!=len(inputs):raise ValueError('prediction count mismatch')
            except (ValueError,KeyError,TypeError,subprocess.TimeoutExpired,subprocess.CalledProcessError) as exc:
                r={};pred=[None]*len(inputs);error=type(exc).__name__+': '+str(exc)[:200]
            results[name]=(r,pred,round(time.monotonic()-start,6),error)
        expected=[grid(freeze(x['output'])) for x in task['test']]
        for name,(r,p,elapsed,error) in results.items():
            correct=sum(x==y for x,y in zip(p,expected));abstain=sum(x is None for x in p)
            rows.append({'id':ident,'task_sha256':hashlib.sha256(blob).hexdigest(),'solver':name,'exact_task':correct==len(expected),'correct':correct,'wrong':len(expected)-correct-abstain,'abstentions':abstain,'attempted':r.get('attempted',0),'error':error,'seconds':elapsed,'predictions':p,'expected':expected})
    if hashes()!=selection_record['source_hashes']:raise ValueError('solver source changed during evaluation')
    return {'selection':selection_record,'rows':rows,'summary':{name:{'exact_tasks':sum(r['exact_task'] for r in rows if r['solver']==name),'correct_pairs':sum(r['correct'] for r in rows if r['solver']==name),'wrong_pairs':sum(r['wrong'] for r in rows if r['solver']==name),'abstentions':sum(r['abstentions'] for r in rows if r['solver']==name),'attempted':sum(r['attempted'] for r in rows if r['solver']==name),'seconds':sum(r['seconds'] for r in rows if r['solver']==name),'errors':sum(r['error'] is not None for r in rows if r['solver']==name)} for name in arms},'claim':'seeded public training tasks, documented exposure exclusions only; equal candidate cap does not equal compute; plain enumerator, not PushGP or DreamCoder'}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('folder');p.add_argument('--seed',type=int,default=619281);p.add_argument('--count',type=int,default=50);p.add_argument('--budget',type=int,default=10000);p.add_argument('--selection',required=True);p.add_argument('--output',required=True);a=p.parse_args()
    path=Path(a.selection)
    if path.exists():record=json.loads(path.read_text(encoding='utf-8'))
    else:
        record=selection(a.folder,a.count,a.seed,a.budget);path.write_text(json.dumps(record,indent=2)+'\n',encoding='utf-8')
    report=evaluate(a.folder,record);Path(a.output).write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')

if __name__=='__main__':main()

"""Restricted-source follow-up to M3: evidence generation vs code reuse.

Same raw probe caps for source, validation and target: 2 per slot. The
learner's generic source policy calls acquired tools first and then fills
remaining budget with raw ports. All raw-only policies have the same cap.
Raw-only tree fitting may use a feature at a node only when it was actually
observed on *every* source row reaching that node. Evidence replay provides
exact prior observations, not the executable tool or the missing values.
"""
import argparse,gzip,json
from pathlib import Path
from random import Random
from .capability_v10 import digest
from .cumulative_v10 import Trace, features, fit, fit_raw_tree, tool_record, validate_bank
from .cumulative_v10_experiment import anchor, states, WorldSlots, TASKS, PROFILES, tally, canonical

ARMS=('intact','removed','restored','sham','derived_replay','raw_replay_tree','sham_raw_tree','raw_fixed_tree','raw_random_tree')


def collect(task,seed,tag,bank,*,sham=(),random_order=False):
    n=TASKS[task];fs=features(n,bank);rows=[]
    for i,state in enumerate(states(task,seed)):
        w=WorldSlots(task,state,'native');tr=Trace(f'{seed}:{tag}:source:{i}',n,w.probe,bank,sham=sham,budget=2*n)
        order=[f for f in fs if f[0]=='call'];raw=[f for f in fs if f[0]=='raw']
        if random_order:Random(seed+104729*i).shuffle(raw)
        order+=raw;observed={f:tr.feature(f) for f in order}
        rows.append({'trace':tr.snapshot(),'features':tuple(observed[f] for f in fs),'reference':w.reference()})
    return {'features':fs,'rows':rows}


def evaluate(task,seed,tag,p,bank,*,sham=(),profile='native',validation=False):
    n=TASKS[task];order=states(task,seed+(177 if validation else 359));rows=[]
    if profile!='native':order=order[:32]
    for i,state in enumerate(order):
        w=WorldSlots(task,state,profile);tr=Trace(f'{seed}:{tag}:{profile}:{i}',n,w.probe,bank,sham=sham,budget=2*n)
        v=None if p is None else tr.evaluate(p)
        rows.append({'trace':tr.snapshot(),'value':v,'reference':w.reference()})
    return rows


def acquire(task,seed,tag,bank,*,sham=(),replay=None,tree=False,random_order=False):
    data=collect(task,seed,tag,bank,sham=sham,random_order=random_order) if replay is None else replay
    matrix=[r['features'] for r in data['rows']];ys=[r['reference'] for r in data['rows']]
    p,work=fit_raw_tree(matrix,ys,data['features'],allow_missing=True) if tree else fit(matrix,ys,data['features'])
    v=evaluate(task,seed,tag+':validation',p,bank,sham=sham,validation=True);score=tally(v)
    admitted=p is not None and score['correct']==len(v)
    tool=tool_record(TASKS[task],p,digest(data),digest(v)) if admitted and not sham else None
    targets={profile:evaluate(task,seed,tag+':target',p if admitted else None,bank,sham=sham,profile=profile) for profile in PROFILES}
    return {'source':data if replay is None else None,'source_replay':digest(data) if replay is not None else None,
            'program':p,'work':work,'validation':v,'admitted':admitted,'tool':tool,'target':targets,
            'summary':{'validation':score,'target':{k:tally(v) for k,v in targets.items()},
            'source_raw_attempts':sum(len(r['trace']['receipts']) for r in data['rows']), 'source_reference_reads':len(data['rows']),
            'validation_reference_reads':len(v), 'source_feature_requests':sum(r['trace']['feature_requests'] for r in data['rows']),
            'source_tool_calls':sum(len(r['trace']['calls']) for r in data['rows']), 'missing_source_cells':sum(x is None for r in matrix for x in r)}}


def fork(task,seed,tag,bank,key):
    removed={k:t for k,t in bank.items() if k!=key};validate_bank(removed)
    intact=acquire(task,seed,tag+':intact',bank)
    sham=acquire(task,seed,tag+':sham',bank,sham=(key,))
    return {'tool_removed':key,'prior_bank':bank,'arms':{
        'intact':intact,'removed':acquire(task,seed,tag+':removed',removed),
        'restored':acquire(task,seed,tag+':restored',json.loads(json.dumps(bank))),
        'sham':sham,'derived_replay':acquire(task,seed,tag+':derived_replay',removed,replay=intact['source']),
        'raw_replay_tree':acquire(task,seed,tag+':raw_replay_tree',{},replay=intact['source'],tree=True),
        'sham_raw_tree':acquire(task,seed,tag+':sham_raw_tree',{},replay=sham['source'],tree=True),
        'raw_fixed_tree':acquire(task,seed,tag+':raw_fixed_tree',{},tree=True),
        'raw_random_tree':acquire(task,seed,tag+':raw_random_tree',{},tree=True,random_order=True)}}


def summarize(runs):
    result={}
    for run in runs:
        for task,f in run['forks'].items():
            if f is None:continue
            for arm,r in f['arms'].items():
                d=result.setdefault(task,{}).setdefault(arm,{'admitted':0,'source_raw_attempts':0,'source_reference_reads':0,'validation_reference_reads':0,'source_feature_requests':0,'source_tool_calls':0,'missing_source_cells':0,'work':{},'validation':{},'target':{}})
                d['admitted']+=int(r['admitted']);s=r['summary']
                for k in ('source_raw_attempts','source_reference_reads','validation_reference_reads','source_feature_requests','source_tool_calls','missing_source_cells'):d[k]+=s[k]
                for dest,values in ((d['work'],r['work']),(d['validation'],s['validation'])):
                    for k,v in values.items():dest[k]=dest.get(k,0)+v
                for profile,values in s['target'].items():
                    dest=d['target'].setdefault(profile,{})
                    for k,v in values.items():dest[k]=dest.get(k,0)+v
    return result


def campaign(trials=2):
    if type(trials) is not int or not 1<=trials<=8:raise ValueError('trial cap')
    runs=[]
    for seed in range(73001,73001+trials):
        a,ad=anchor(seed);af={a['identity']:a};f1=fork('pair',seed,'sparse:fork1',af,a['identity']);b=f1['arms']['intact']['tool'];f2=None
        if b is not None:
            bf=dict(af);bf[b['identity']]=b;f2=fork('triple',seed,'sparse:fork2',bf,b['identity'])
        runs.append({'seed':seed,'anchor':ad,'forks':{'pair':f1,'triple':f2}})
    return {'protocol':'m3-sparse-v1','trials':trials,'runs':runs,'summary':summarize(runs)}


def main():
    p=argparse.ArgumentParser();p.add_argument('--trials',type=int,default=2);p.add_argument('--out',type=Path,required=True);a=p.parse_args();r=campaign(a.trials);a.out.write_bytes(gzip.compress(canonical(r),mtime=0));print(json.dumps(r['summary'],indent=2));print('canonical digest',digest(r))

if __name__=='__main__':main()

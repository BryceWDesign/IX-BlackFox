"""Authored M3 causal-composition experiment; not independent AGI validation.

All downstream tasks open at the first round. M2 supplies one actually acquired
instrument, not a hand-coded gate. The search can use raw ports or any mapping
of retained tools to available contexts. Full raw calibration is a deliberately
strong evidence-matched control: if it succeeds, new information is not needed.
"""
import argparse
from dataclasses import asdict
import gzip
from itertools import product
import json
from pathlib import Path
from random import Random
from .capability_v10 import digest
from .instrument_v10 import Corpus, Recorder, learn, execute, seal, restore_tool
from .instrument_v10_experiment import World, ports, STATES
from .cumulative_v10 import Trace, features, raw_features, fit, fit_raw_tree, tool_record, validate_bank, frozen

# Names are evaluator metadata. Only arity, raw receipts and calibration labels
# reach the bounded synthesizer. Same-family authored tasks, not blind worlds.
TASKS={'pair':2,'triple':3,'direct':1,'blind':1,'majority':3}
PROFILES=('native','shifted','blind','denied')
ARMS=('intact','removed','restored','sham','evidence_replay','raw_flat','raw_tree','raw_evidence_replay')


def anchor(seed):
    actions=ports(seed);groups=[];validation=[]
    for i,state in enumerate(STATES):
        group=[]
        for j,path in enumerate(product(actions,repeat=2)):
            world=World('gated','native',actions,state)
            rec=Recorder(f'{seed}:anchor:source:{i}:{j}',actions,2,world.probe,reference=world.reference)
            for a in path:rec.probe(a)
            rec.reference();group.append(rec.receipts)
        groups.append(group)
    corpus=Corpus(actions,2,groups);learned=learn(corpus)
    for i,state in enumerate(reversed(STATES)):
        world=World('gated','native',actions,state)
        rec=Recorder(f'{seed}:anchor:validation:{i}',actions,2,world.probe,reference=world.reference)
        execute(learned['program'],rec);rec.reference();validation.append(rec.receipts)
    tool=restore_tool(json.loads(json.dumps(seal(learned,validation,corpus))))
    if not tool['admitted']:raise RuntimeError('anchor failed')
    wrapper=tool_record(1,{'kind':'tree','instrument':tool},tool['source'],tool['validation_digest'])
    return wrapper,{'source':[[[asdict(r) for r in rows] for rows in g] for g in groups],
                    'validation':[[asdict(r) for r in rows] for rows in validation], 'learned':learned,'tool':wrapper}


class WorldSlots:
    """Static per-episode host, no semantic label exposed to interpreter."""
    def __init__(self,task,state,profile):
        self.task=task;self.state=state;self.profile=profile
    def probe(self,i,j):
        x,s,t=self.state[i]
        if self.profile=='denied' and i==0 and j==0:return None
        if self.task=='blind' or self.profile=='blind':return (s,t,s^t)[j]
        if self.task=='direct':return (x^(self.profile=='shifted'),s,t)[j]
        if j==0:return s
        good=j==1+s
        if self.profile=='shifted':good=not good
        return x if good else t
    def reference(self):
        xs=[x for x,s,t in self.state]
        if self.task=='majority':return int(sum(xs)>=2)
        return sum(xs)%2


def states(task,seed):
    # Exhaustive finite calibration, not independent generalization.
    rows=list(product(STATES,repeat=TASKS[task]));Random(seed).shuffle(rows);return rows


def source(task,seed,tag,bank,*,sham=()):
    n=TASKS[task];fs=features(n,bank);rows=[]
    for i,state in enumerate(states(task,seed)):
        w=WorldSlots(task,state,'native');tr=Trace(f'{seed}:{tag}:source:{task}:{i}',n,w.probe,bank,sham=sham)
        # Acquired procedures make actual interventions first. Remaining raw
        # ports are then read for the evidence-matched control. Static reads
        # are cached: an already acquired reading is not a fresh observation.
        observed={f:tr.feature(f) for f in fs if f[0]=='call'}
        observed.update((f,tr.feature(f)) for f in fs if f[0]=='raw')
        rows.append({'trace':tr.snapshot(),'features':tuple(observed[f] for f in fs),'reference':w.reference()})
    return {'features':fs,'rows':rows}


def evaluate(task,seed,tag,program,bank,*,sham=(),profile='native',validation=False):
    rows=[];order=states(task,seed+177 if validation else seed+359)
    # fresh cloned episodes across all states for validation. Target negative
    # profiles sample a deterministic 32-case subset (all if smaller).
    if profile!='native':order=order[:32]
    for i,state in enumerate(order):
        w=WorldSlots(task,state,profile);tr=Trace(f'{seed}:{tag}:{profile}:{i}',TASKS[task],w.probe,bank,sham=sham)
        value=None if program is None else tr.evaluate(program)
        rows.append({'trace':tr.snapshot(),'value':value,'reference':w.reference()})
    return rows


def tally(rows):
    out={'correct':0,'wrong':0,'withheld':0,'raw_attempts':0,'feature_requests':0,'calls':0}
    for r in rows:
        v=r['value'];out['withheld' if v is None else 'correct' if v==r['reference'] else 'wrong']+=1
        out['raw_attempts']+=len(r['trace']['receipts']);out['feature_requests']+=r['trace']['feature_requests'];out['calls']+=len(r['trace']['calls'])
    return out


def acquire(task,seed,tag,bank,*,sham=(),recorded=None,full_raw=False,raw_tree=False):
    data=source(task,seed,tag,bank,sham=sham) if recorded is None else recorded
    matrix=[r['features'] for r in data['rows']];labels=[r['reference'] for r in data['rows']]
    p,work=fit_raw_tree(matrix,labels,data['features']) if raw_tree else fit(matrix,labels,data['features'],full_raw=full_raw)
    validation=evaluate(task,seed,tag+':validation',p,bank,sham=sham,validation=True)
    counts=tally(validation);admitted=p is not None and counts['correct']==len(validation)
    # Sham-derived programs are never inserted into a real bank, even if they
    # happen to pass. Replay may propose a tool but cannot deploy missing code.
    tool=tool_record(TASKS[task],p,digest(data),digest(validation)) if admitted and not sham else None
    target={profile:evaluate(task,seed,tag+':target',p if admitted else None,bank,sham=sham,profile=profile) for profile in PROFILES}
    return {'source':data if recorded is None else None,'source_replay':digest(data) if recorded is not None else None,
            'program':p,'work':work,'validation':validation,'admitted':admitted,'tool':tool,'target':target,
            'summary':{'validation':counts,'target':{k:tally(v) for k,v in target.items()},'source_raw_attempts':sum(len(r['trace']['receipts']) for r in data['rows']),
                       'source_reference_reads':len(data['rows']),'validation_reference_reads':len(validation),
                       'source_feature_requests':sum(r['trace']['feature_requests'] for r in data['rows']),
                       'source_tool_calls':sum(len(r['trace']['calls']) for r in data['rows'])}}


def fork(task,seed,tag,bank,key):
    # Identical prior bank, source anchor/earlier acquisition held fixed.
    # Remove tool and its dependents; these forks are before next acquisition.
    removed={k:t for k,t in bank.items() if k!=key};validate_bank(removed)
    intact=acquire(task,seed,tag+':intact',bank)
    restored=json.loads(json.dumps(bank));validate_bank(restored)
    return {'tool_removed':key,'prior_bank':bank,'arms':{
        'intact':intact,
        'removed':acquire(task,seed,tag+':removed',removed),
        'restored':acquire(task,seed,tag+':restored',restored),
        'sham':acquire(task,seed,tag+':sham',bank,sham=(key,)),
        'evidence_replay':acquire(task,seed,tag+':evidence_replay',removed,recorded=intact['source']),
        'raw_flat':acquire(task,seed,tag+':raw_flat',{},full_raw=True),
        'raw_tree':acquire(task,seed,tag+':raw_tree',{},raw_tree=True),
        'raw_evidence_replay':acquire(task,seed,tag+':raw_evidence_replay',{},recorded=intact['source'],raw_tree=True)}}


def campaign(trials=2):
    if type(trials) is not int or not 1<=trials<=8:raise ValueError('trial cap')
    runs=[]
    for seed in range(73001,73001+trials):
        a,anchor_data=anchor(seed);bank={a['identity']:a};rounds=[];remaining=list(TASKS);acquired={}
        # All downstream tasks compete at each round. No supplied sequence
        # or tool-to-task binding. Admit simultaneously after fresh validation.
        for epoch in range(3):
            order=remaining.copy();Random(seed+epoch).shuffle(order);attempts={};new={}
            for task in order:
                result=acquire(task,seed,f'open:{epoch}:{task}',bank)
                attempts[task]=result
                if result['tool'] is not None:new[task]=result['tool']
            rounds.append({'bank_before':bank.copy(),'order':order,'attempts':attempts})
            if not new:break
            for task,t in new.items():
                bank[t['identity']]=t;remaining.remove(task);acquired[task]=t['identity']
            validate_bank(bank)
            if not remaining:break
        # Explicit causal interventions at a pre-acquisition fork. Hold A
        # fixed in the second fork; no unrelated tool changes between arms.
        af={a['identity']:a};f1=fork('pair',seed,'fork1',af,a['identity'])
        b=f1['arms']['intact']['tool'];f2=None
        if b is not None:
            bf=dict(af);bf[b['identity']]=b;f2=fork('triple',seed,'fork2',bf,b['identity'])
        runs.append({'seed':seed,'anchor':anchor_data,'rounds':rounds,'acquired':acquired,'forks':{'pair':f1,'triple':f2}})
    return {'protocol':'m3-v2','trials':trials,'runs':runs,'summary':summarize(runs)}


def summarize(runs):
    out={'forks':{},'open_admissions':{},'anchor_cost':{'source_raw':0,'source_reference':0,'validation_raw':0,'validation_reference':0,'search_nodes':0,'prefix_reads':0,'label_reads':0},'open_cost':{'attempts':0,'source_raw':0,'source_reference':0,'validation_raw':0,'validation_reference':0,'target_raw':0,'candidates':0,'row_checks':0,'source_feature_requests':0,'source_tool_calls':0}}
    for run in runs:
        a=run['anchor'];c=out['anchor_cost'];c['source_raw']+=sum(len(r)-1 for g in a['source'] for r in g);c['source_reference']+=sum(len(g) for g in a['source']);c['validation_raw']+=sum(len(r)-1 for r in a['validation']);c['validation_reference']+=len(a['validation'])
        for k,src in (('search_nodes','nodes'),('prefix_reads','prefix_reads'),('label_reads','label_reads')):c[k]+=a['learned']['work'][src]
        for task in run['acquired']:out['open_admissions'][task]=out['open_admissions'].get(task,0)+1
        for round_ in run['rounds']:
            for r in round_['attempts'].values():
                c=out['open_cost'];s=r['summary'];c['attempts']+=1;c['source_raw']+=s['source_raw_attempts'];c['source_reference']+=s['source_reference_reads'];c['validation_raw']+=s['validation']['raw_attempts'];c['validation_reference']+=s['validation_reference_reads'];c['target_raw']+=sum(t['raw_attempts'] for t in s['target'].values());c['candidates']+=r['work']['candidates'];c['row_checks']+=r['work']['row_checks'];c['source_feature_requests']+=s['source_feature_requests'];c['source_tool_calls']+=s['source_tool_calls']
        for task,f in run['forks'].items():
            if f is None:continue
            for arm,r in f['arms'].items():
                s=r['summary'];d=out['forks'].setdefault(task,{}).setdefault(arm,{'admitted':0,'candidates':0,'row_checks':0,'source_raw_attempts':0,'source_reference_reads':0,'validation_reference_reads':0,'source_feature_requests':0,'source_tool_calls':0,'validation':{},'target':{}})
                d['admitted']+=r['admitted']
                for k,v in r['work'].items():d[k]=d.get(k,0)+v
                for k in ('source_raw_attempts','source_reference_reads','validation_reference_reads','source_feature_requests','source_tool_calls'):d[k]+=s[k]
                for k,v in s['validation'].items():d['validation'][k]=d['validation'].get(k,0)+v
                for profile,counts in s['target'].items():
                    z=d['target'].setdefault(profile,{})
                    for k,v in counts.items():z[k]=z.get(k,0)+v
    return out


def canonical(obj):return json.dumps(obj,sort_keys=True,separators=(',',':'),allow_nan=False).encode()

def main():
    p=argparse.ArgumentParser();p.add_argument('--trials',type=int,default=2);p.add_argument('--out',type=Path,required=True);a=p.parse_args();result=campaign(a.trials);raw=canonical(result);a.out.write_bytes(gzip.compress(raw,mtime=0));print(json.dumps(result['summary'],indent=2));print('canonical digest',digest(result))

if __name__=='__main__':main()

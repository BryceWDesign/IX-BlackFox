"""Bounded development campaign and local task orchestration for cognitive_v9.

The host owns the task law and observation permissions. Only explicit finite
observation calls are supported. No agent frameworks or background activity.
"""
import argparse
from collections import Counter
from dataclasses import dataclass
import json
from pathlib import Path
import random

from . import structural as st
from .cognitive_v9 import (CognitiveInquiry, CognitiveMemory, Reference, Source,
                           WorkLimit, canonical, fold_snapshot, native_comparator,
                           replay_snapshot, unfold_snapshot)

POLICIES=('fixed','random','novelty','disagreement')


@dataclass(frozen=True)
class MethodExperience:
    policy: str
    observations: int
    eliminated: int
    work: int


def acquire_method(episodes):
    """Learn a bounded preference from observed refutations, not scorer labels.

    Select among authored policies; no new algorithm is synthesized. Training
    cost must be reported separately, and held-family performance may regress.
    """
    records=tuple(episodes)
    if not records or len(records)>128:
        raise ValueError('bounded experience required')
    totals={}
    for r in records:
        if type(r) is not MethodExperience or r.policy not in POLICIES or r.observations<=0 or min(r.eliminated,r.work)<0:
            raise ValueError('invalid experience')
        e,n,w=totals.get(r.policy,(0,0,0))
        totals[r.policy]=(e+r.eliminated,n+r.observations,w+r.work)
    from fractions import Fraction
    selected=max(totals,key=lambda k:(Fraction(totals[k][0],totals[k][1]),-totals[k][2],-POLICIES.index(k)))
    return {'policy':selected,'training_observations':sum(r.observations for r in records),
            'training_work':sum(r.work for r in records),'training_episodes':len(records),
            'method_invention':False}


class DevelopmentSession:
    """A local bounded scheduler with observed channel-access bookkeeping.

    Access bookkeeping is a functional precursor to self-modeling, not a
    discovered self/world ontology. Task selection is a designed heuristic.
    All calls are synchronous and within caller-supplied grants.
    """
    def __init__(self,tasks,*,policy='disagreement',allocation='adaptive',seed=0):
        if not 1<=len(tasks)<=8 or any(type(k) is not str or type(v) is not CognitiveInquiry for k,v in tasks.items()):
            raise ValueError('bounded task inventory')
        if policy not in POLICIES or allocation not in ('adaptive','round_robin'):
            raise ValueError('invalid policy')
        self.tasks=dict(tasks)
        self.policy=policy
        self.allocation=allocation
        self.rng=random.Random(seed)
        self.history=[]
        self.access=Counter()
        self.exhausted=set()
        self.stalls=Counter()

    def tick(self,measure):
        if len(self.history)>=128:
            return None
        candidates=[k for k in self.tasks if k not in self.exhausted]
        while candidates:
            counts=Counter(r['task'] for r in self.history)
            if self.allocation=='round_robin':
                key=min(candidates,key=lambda k:(counts[k],k))
            else:
                # Try each task, then favor unresolved tasks without spending
                # indefinitely on one stagnant trajectory.
                key=min(candidates,key=lambda k:(counts[k]>0,self.stalls[k],counts[k],k))
            task=self.tasks[key]
            try:
                proposal=task.choose(policy=self.policy,rng=self.rng)
            except WorkLimit:
                proposal=None
            if proposal is None:
                self.exhausted.add(key); candidates.remove(key);continue
            source,x=proposal
            before=len(task.viable)
            try:
                y=measure(key,source,x)
                receipt=task.observe(source,x,y,denied=y is None)
            except WorkLimit:
                self.exhausted.add(key);return None
            except PermissionError:
                receipt=task.observe(source,x,denied=True)
            after=len(task.viable)
            eliminated=before-after
            self.access[(key,source,receipt.status)]+=1
            self.stalls[key]=self.stalls[key]+1 if eliminated==0 else 0
            event={'task':key,'source':source,'input':x,'status':receipt.status,
                   'eliminated':eliminated,'bank_status':task.status,'receipt':receipt.digest}
            self.history.append(event)
            return event
        return None

    def run(self,measure,*,observations):
        if type(observations) is not int or not 1<=observations<=128:
            raise ValueError('explicit observation grant required')
        for _ in range(observations):
            if self.tick(measure) is None:break
        return tuple(self.history)

    def self_report(self):
        return {'observed_access':[[*k,v] for k,v in sorted(self.access.items())],
                'exhausted_tasks':sorted(self.exhausted),'stagnation':dict(self.stalls),
                'authorization_discovered':False,'allocation_is_authored':True}


def worlds(seed):
    """Independent authored test laws. Never provided to candidate generation."""
    rng=random.Random(seed)
    pairs=[(a,b) for a in range(-2,3) for b in range(0,4)]
    sequences=[(a,b,c) for a in range(3) for b in range(3) for c in range(3)]
    sequences += [(0,1),(1,1),(0,1,0,2),(2,2,2,2),(0,0,1,1)]
    rng.shuffle(pairs);rng.shuffle(sequences)
    # A different observation interface for the ordered relation task.
    remapped=[(b,a) for a,b in pairs]
    return [('arithmetic',tuple(pairs),lambda x:x[0]+x[1]),
            ('distinct',tuple(sequences),lambda x:len(set(x))),
            ('remapped_order',tuple(remapped),lambda x:int(x[1]<x[0])),
            ('outside_language',tuple(pairs),lambda x:'outside')]


def score(learner,queries,law):
    counts=Counter(); rows=[]
    for x in queries:
        expected=law(x)
        try:r=learner.forecast(x)
        except WorkLimit:r={'value':None,'status':'work_exhausted','authorization':False}
        y=r['value'];status='withheld' if y is None else 'correct' if y==expected else 'wrong'
        counts[status]+=1;rows.append({'input':x,'expected':expected,'forecast':y,'status':status,'scope':r['status']})
    return {**{k:counts[k] for k in ('correct','wrong','withheld')},'predictions':rows}


def run_episode(name,pool,law,*,seed,mode,policy='disagreement',profile='calibrated',initial_order='fixed',references=()):
    # The test inputs are known without labels, and cannot be queried.
    probes=pool[:len(pool)-6];queries=pool[-6:]
    if profile=='calibrated':sources=(Source('primary','primary',False),Source('calibration','independent',True))
    elif profile=='duplicate':sources=(Source('primary','primary',False),Source('copy','primary',False))
    elif profile=='misdeclared':sources=(Source('primary','primary',True),Source('copy','primary',True))
    else:raise ValueError('profile')
    learner=CognitiveInquiry(pool,sources,wide=mode=='wide',references=references,probe_pool=probes)
    rng=random.Random(seed)
    def read(source,x):
        v=law(x)
        if name=='outside_language':return v
        if profile!='calibrated' or source=='primary':return v+1
        return v
    # Initial guidance differs only in ordering of the same three inputs.
    initial=list(probes[:3]);
    if initial_order=='reverse':initial.reverse()
    if initial_order not in ('fixed','reverse'):raise ValueError('order')
    channel=sources[-1].name
    for x in initial:learner.observe(channel,x,read(channel,x))
    initial_bank=len(learner.viable)
    start_work=learner.work
    if mode=='reconstruct' and learner.status=='bank_refuted':learner.reconstruct()
    seen_before=set(learner.viable);recovered=False
    for _ in range(4):
        if mode=='reconstruct' and learner.status=='bank_refuted' and not learner.wide:
            learner.reconstruct();recovered=True
        try:proposal=learner.choose(policy=policy,rng=rng)
        except WorkLimit:break
        if proposal is None:break
        source,x=proposal
        try:learner.observe(source,x,read(source,x))
        except WorkLimit:break
    if mode=='reconstruct' and learner.status=='bank_refuted' and not learner.wide:
        learner.reconstruct();recovered=True
    result=score(learner,queries,law)
    # Actual native search on exactly the calibrated developmental observations.
    rows={r.x:r.value for r in learner.receipts if r.calibrated and r.status=='observed'}
    native={'correct':0,'wrong':0,'withheld':len(queries),'work':0,'predictions':[]}
    if rows:
        report=native_comparator(rows,min(24000,max(len(rows),learner.work)))
        term=report['terms'][0] if report['terms'] else None
        values=[st.evaluate(term,x,{}) if term else None for x in queries]
        native={'correct':sum(y is not None and y==law(x) for x,y in zip(queries,values)),
                'wrong':sum(y is not None and y!=law(x) for x,y in zip(queries,values)),
                'withheld':values.count(None),'work':report['work'],
                'predictions':[{'input':x,'forecast':y,'expected':law(x)} for x,y in zip(queries,values)]}
    # No calibrated physical labels in the duplicate control; no false authority.
    raw=learner.snapshot();folded=fold_snapshot(raw)
    replay=replay_snapshot(unfold_snapshot(folded),sources=sources)
    if replay.snapshot()!=raw:raise AssertionError('replay mismatch')
    return {'family':name,'seed':seed,'mode':mode,'policy':policy,'profile':profile,'order':initial_order,
            'result':result,'native_observation_stage':native,'ledger':learner.report(),
            'initial_viable':initial_bank,'newly_refuted':len(seen_before-set(learner.viable)),
            'reconstructed':mode=='reconstruct' and learner.wide,'online_work':learner.work-start_work,
            'replay_work':replay.replay_work,'raw_bytes':len(raw),'folded_bytes':len(folded),
            'receipts':[{'source':r.source,'input':r.x,'value':r.value,'digest':r.digest} for r in learner.receipts]}


def campaign(trials=1):
    if type(trials) is not int or not 1<=trials<=4:raise ValueError('trial grant')
    runs=[];training=[]
    for seed in range(trials):
        tasks=worlds(9100+seed)
        for name,pool,law in tasks:
            for mode,policy in [('shallow','disagreement'),('wide','random'),('wide','disagreement'),('reconstruct','disagreement')]:
                r=run_episode(name,pool,law,seed=seed,mode=mode,policy=policy)
                runs.append(r)
                if name=='arithmetic' and mode=='wide':
                    training.append(MethodExperience(policy,4,r['newly_refuted'],r['online_work']))
        for profile in ('duplicate','misdeclared'):
            name,pool,law=tasks[0]
            runs.append(run_episode(name,pool,law,seed=seed,mode='wide',profile=profile))
        name,pool,law=tasks[1]
        runs.append(run_episode(name,pool,law,seed=seed,mode='wide',initial_order='reverse'))
    # Frozen preference from arithmetic only; held-family evaluation on a
    # different sequence law. No scorer labels in the preference training.
    learned=acquire_method(training)
    for seed in range(trials):
        name,pool,law=worlds(9300+seed)[1]
        for policy in ('random','disagreement',learned['policy']):
            r=run_episode(name,pool,law,seed=seed,mode='wide',policy=policy)
            r['held_family_method_test']=True
            runs.append(r)
    return {'schema':1,'trials':trials,'learned_preference':learned,'runs':runs,
            'limits':['authored finite grammar and host-calibrated channel',
                      'known unlabeled forecast domain; no unrestricted extrapolation',
                      'native comparator is observation-stage search with at most 24000 counted work, not the full native promotion pipeline; not compute matched',
                      'counted work is not equal wall time or end-to-end efficiency',
                      'held-family preference selection is not mechanism invention']}


def verify(report):
    for r in report['runs']:
        for key in ('result','native_observation_stage'):
            a=r[key];rows=a['predictions'];counts=Counter('withheld' if p['forecast'] is None else 'correct' if p['forecast']==p['expected'] else 'wrong' for p in rows)
            if rows and any(a[k]!=counts[k] for k in ('correct','wrong','withheld')):raise AssertionError('count mismatch')
        if r['profile']=='duplicate' and r['result']['correct']+r['result']['wrong']!=0:raise AssertionError('uncalibrated authorization')
        if r['ledger']['work']>r['ledger']['grant']:raise AssertionError('work bound')
    return True


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--trials',type=int,default=1)
    parser.add_argument('--out',type=Path)
    parser.add_argument('--check',action='store_true')
    args=parser.parse_args()
    report=campaign(args.trials)
    if args.check:verify(report)
    if args.out:args.out.write_bytes(canonical(report)+b'\n')
    summary=Counter()
    for r in report['runs']:
        for k in ('correct','wrong','withheld'):summary[k]+=r['result'][k]
    print(json.dumps({'runs':len(report['runs']),'forecasts':dict(summary),'learned_preference':report['learned_preference']},sort_keys=True))


if __name__=='__main__':main()

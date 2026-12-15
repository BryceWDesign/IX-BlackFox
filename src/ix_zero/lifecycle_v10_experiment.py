"""End-to-end public and authored challenge, no blind/independent AGI claim.

Only host callbacks, raw calibration receipts and separate reference values
enter Lifecycle. Evaluator truth is applied after target calls are complete.
"""
import argparse,gzip,json
from collections import Counter
from dataclasses import asdict
from itertools import product
from pathlib import Path
from random import Random
from .capability_v10 import digest, Macro
from .instrument_v10 import Corpus, Recorder
from .instrument_v10_experiment import World, ports, STATES
from .cumulative_v10_experiment import WorldSlots,states,TASKS,canonical
from .reciprocal_v10 import INPUTS,truth
from .reciprocal_v10_experiment import Host
from .lifecycle_v10 import Lifecycle,Grant


def anchor(session,seed):
    acts=ports(seed);groups=[];valid=[]
    for i,s in enumerate(STATES):
        g=[]
        for j,path in enumerate(product(acts,repeat=2)):
            w=World('gated','native',acts,s);r=Recorder(f'{seed}:anchor:{i}:{j}',acts,2,w.probe,reference=w.reference)
            for a in path:r.probe(a)
            r.reference();g.append(r.receipts)
        groups.append(g)
        w=World('gated','native',acts,s)
        valid.append(Grant(f'{seed}:anchor:valid:{i}',1,lambda i,j,w=w:w.probe(acts[j]),w.reference,budget=2))
    r=session.acquire_instrument('anchor',Corpus(acts,2,groups),valid)
    return {'groups':[[[asdict(r) for r in t] for t in g] for g in groups],'actions':acts,'result':r}


def slot_grants(task,seed,tag,*,cap=2,profile='native',limit=None,reference=True):
    n=TASKS[task];out=[]
    for i,state in enumerate(states(task,seed)[:limit]):
        w=WorldSlots(task,state,profile)
        out.append((Grant(f'{tag}:{task}:{i}',n,w.probe,w.reference if reference else None,budget=cap*n),w.reference()))
    return out


def target(session,task,items):
    out=[]
    for g,y in items:
        r=session.predict(task,g);out.append({'record':r,'expected':y})
    return out


def counts(rows):
    c=Counter(correct=0,wrong=0,withheld=0,raw=0,calls=0)
    for item in rows:
        r=item['record'];v=r['value'];y=item['expected'];c['withheld' if v is None else 'correct' if v==y else 'wrong']+=1
        if r['trace'] is not None:c['raw']+=len(r['trace']['receipts']);c['calls']+=len(r['trace']['calls'])
    return dict(c)


def host_grants(h,n,tag,*,reference=False,limit=None,cap=3):
    cases=list(product(INPUTS,repeat=n));Random(h.seed+n).shuffle(cases);out=[]
    for i,rs in enumerate(cases[:limit]):
        y=sum(h.label(r,j) for j,r in enumerate(rs))%2
        reported=y^(n%2) if h.profile=='biased_all' else y
        def read(i,j,rs=rs,h=h):return None if h.profile=='denied' and (i,j)==(0,0) else rs[i][j]
        out.append((Grant(f'{tag}:{i}',n,read,(lambda y=reported:y) if reference else None,static=h.profile!='dynamic',budget=cap*n),y))
    return out


def lifecycle_case(seed,profile,arm):
    s=Lifecycle(raw_only=arm!='cumulative');initial=anchor(s,seed) if arm=='cumulative' else None
    remaining=['pair','triple','direct','blind','majority'];rounds=[];cap=3 if arm=='raw_full' else 2
    # Same tasks are available to every arm from round one. Raw controls get
    # the anchor as an ordinary raw classification job, not learned code.
    if arm!='cumulative':
        # Anchor is the native gated one-slot mapping, not the direct task.
        def unary(tag):
            a=ports(seed);out=[]
            for i,state in enumerate(STATES):
                w=WorldSlots('pair',(state,),'native')
                out.append(Grant(f'{tag}:{i}',1,w.probe,w.reference,budget=cap))
            return out
        rounds.append(s.acquire_round({'anchor':(1,unary(f'{seed}:raw-anchor'),unary(f'{seed}:raw-anchor-valid'))}))
    for r in range(3):
        Random(seed+r).shuffle(remaining)
        jobs={t:(TASKS[t],[g for g,y in slot_grants(t,seed,f'{seed}:r{r}:s',cap=cap)],[g for g,y in slot_grants(t,seed+177,f'{seed}:r{r}:v',cap=cap)]) for t in remaining}
        if not jobs:break
        records=s.acquire_round(jobs);rounds.append(records);remaining=[t for t in remaining if records[t]['tool'] is None]
        if not any(x['tool'] for x in records.values()):break
    before=s.state();native={};after={};guarded={};repaired=None;monitors=[];fresh=None
    for t in ('pair','triple','direct','blind','majority'):
        native[t]=target(s,t,slot_grants(t,seed+359,f'{seed}:native',cap=cap,limit=64,reference=False))
    # A separate authored changed-context diagnostic; truth and profile stay
    # host-side. No target labels supplied to monitoring or repair callbacks.
    old=(truth(before['aliases']['anchor'],before['bank']) if 'anchor' in before['aliases'] else tuple(r[1+r[0]] for r in INPUTS))
    h=Host(old,profile,seed)
    for t,n in [('anchor',1),('pair',2),('triple',3)]:after[t]=target(s,t,host_grants(h,n,f'{seed}:shift:{t}',limit=64,cap=3))
    # Monitor on separate fresh references, then conditionally repair. A
    # blocked chain is never deployed while the repair is being evaluated.
    if arm=='cumulative' and all(t in before['aliases'] for t in ('anchor','pair','triple')):
        for g,y in host_grants(h,1,f'{seed}:monitor',reference=True):monitors.append(s.monitor('anchor',g))
        for t,n in [('anchor',1),('pair',2),('triple',3)]:guarded[t]=target(s,t,host_grants(h,n,f'{seed}:guard:{t}',limit=64))
        order=list(INPUTS);Random(seed).shuffle(order);a=order[0]
        data={'sparse':[h.readings(f'{seed}:repair:anchor',(a,),source=True)]+[h.readings(f'{seed}:repair:edge:{i}',(a,r),source=True) for i,r in enumerate(order[1:])],
              'validation':[h.readings(f'{seed}:repair:validation:{i}',(r,)) for i,r in enumerate(reversed(order))]}
        # Both relations and direct validation are references, not predictions.
        # Dynamic/denied cases intentionally cannot validate.
        affected=s._dependents(before['aliases']['anchor']);deps={n:k for n,k in before['aliases'].items() if k in affected and n!='anchor'}
        grants={t:[g for g,y in host_grants(h,before['bank'][k]['arity'],f'{seed}:desc:{t}',reference=True,limit=64)] for t,k in deps.items()}
        repaired=s.repair_instrument('anchor','pair',data['sparse'],data['validation'],grants)
    elif arm!='cumulative':
        # Conventional fresh raw-tree control, same target raw cap; direct
        # reference access is stronger than the sparse repair reference grant.
        fresh=Lifecycle(raw_only=True)
        jobs={t:(n,[g for g,y in host_grants(h,n,f'{seed}:fresh:s:{t}',reference=True,limit=512)],[g for g,y in host_grants(h,n,f'{seed}:fresh:v:{t}',reference=True,limit=512)]) for t,n in [('anchor',1),('pair',2),('triple',3)]}
        fresh.acquire_round(jobs)
    end=s if fresh is None else fresh
    final={t:target(end,t,host_grants(h,n,f'{seed}:final:{t}',limit=64)) for t,n in [('anchor',1),('pair',2),('triple',3)]}
    retained={}
    if repaired and repaired['admitted']:
        native_host=Host(old,'native',seed)
        for t,n in [('anchor',1),('pair',2),('triple',3)]:
            retained[t]=[{'record':s.predict_retained(0,t,g,prior_context=True),'expected':y} for g,y in host_grants(native_host,n,f'{seed}:retained:{t}',limit=64)]
    # Keep raw logs once. Target references are evaluator-only, keyed by ID.
    partitions=[('native',native),('shift',after),('guarded',guarded),('final',final),('retained',retained)]
    return {'seed':seed,'profile':profile,'arm':arm,'anchor_source':None if initial is None else {k:v for k,v in initial.items() if k!='result'},
            'before':{k:v for k,v in before.items() if k in ('bank','aliases','blocked')},
            'targets':{k:{t:[{'episode':x['record']['episode'],'expected':x['expected']} for x in v] for t,v in d.items()} for k,d in partitions},
            'state':s.state(),'fresh_state':None if fresh is None else fresh.state(),
            'summary':{k:{t:counts(r) for t,r in v.items()} for k,v in partitions}}


def balloon_rule(task,rs):
    # Exact Boolean functions documented on the UCI Balloons dataset page.
    # Reconstructed truth tables, not original data rows or official split.
    a,b=rs[0][:2]
    if task=='and':return a&b
    if task=='or':return a|b
    c,d=rs[1][:2];return (a&b)|(c&d)


def balloon_cases(task,tag,rows,*,reference):
    out=[]
    for i,rs in enumerate(rows):
        y=balloon_rule(task,rs);out.append((Grant(f'{tag}:{i}',len(rs),lambda i,j,rs=rs:rs[i][j],(lambda y=y:y) if reference else None,budget=3*len(rs)),y))
    return out


def balloons(seed,arm):
    s=Lifecycle(raw_only=arm!='cumulative');rows=tuple((a,b,0) for a,b in product((0,1),repeat=2));one=[(r,) for r in rows];two=list(product(rows,repeat=2));Random(seed).shuffle(two)
    # Hold out four distinct input combinations from target task acquisition.
    # Independent validation also uses those four; final public table includes
    # them, so it is not blind after validation. Report separately.
    if arm!='cold_raw':s.acquire_round({t:(1,[g for g,y in balloon_cases(t,f'{seed}:{t}:src',one,reference=True)],[g for g,y in balloon_cases(t,f'{seed}:{t}:val',one,reference=True)]) for t in ('and','or')})
    s.acquire_round({'mixed':(2,[g for g,y in balloon_cases('mixed',f'{seed}:mixed:src',two[:12],reference=True)],[g for g,y in balloon_cases('mixed',f'{seed}:mixed:val',two[12:],reference=True)])})
    r=target(s,'mixed',balloon_cases('mixed',f'{seed}:mixed:test',two,reference=False));return {'seed':seed,'arm':arm,'state':s.state(),'targets':r,'summary':counts(r),'validation_subset':counts(r[12:])}


def expression_control(seed):
    rows=tuple((a,b,0) for a,b in product((0,1),repeat=2));two=list(product(rows,repeat=2));Random(seed).shuffle(two)
    columns=[tuple(r[i//2][i%2] for r in two) for i in range(4)]
    primitive={x:(0,('var',i)) for i,x in enumerate(columns)}
    bank=dict(primitive);checks=0
    for depth in (1,2):
        prior=list(bank.items());nextbank=dict(bank)
        for x,(xc,xp) in prior:
            for y,(yc,yp) in prior:
                for op,fn in [('and',lambda a,b:a&b),('or',lambda a,b:a|b),('xor',lambda a,b:a^b)]:
                    checks+=1;v=tuple(fn(a,b) for a,b in zip(x,y));candidate=(xc+yc+1,(op,xp,yp))
                    if v not in nextbank or candidate<nextbank[v]:nextbank[v]=candidate
        bank=nextbank
    labels=tuple(balloon_rule('mixed',r) for r in two);fitting={v:p for v,p in bank.items() if v[:12]==labels[:12]}
    cost=min((p[0] for p in fitting.values()),default=None);best=[v for v,p in fitting.items() if p[0]==cost];predictions=[]
    for i in range(16):
        values={v[i] for v in best};predictions.append(next(iter(values)) if len(values)==1 else None)
    admitted=all(p==y for p,y in zip(predictions[12:],labels[12:]))
    if not admitted:predictions=[None]*16
    return {'seed':seed,'arm':'expression_control','rows':two,'expected':labels,'predictions':predictions,'admitted':admitted,'work':{'compositions':checks,'unique_truth_tables':len(bank),'fitting_tables':len(fitting)},'summary':{'correct':sum(p==y for p,y in zip(predictions,labels)),'wrong':sum(p is not None and p!=y for p,y in zip(predictions,labels)),'withheld':predictions.count(None)}}

def campaign(trials=1):
    if type(trials) is not int or not 1<=trials<=4:raise ValueError('trial cap')
    # Freeze protocol before execution. Developer-authored, not blind.
    cases=[lifecycle_case(seed,p,arm) for seed in range(75001,75001+trials) for p in ('swapped','nonlocal','biased_all','dynamic') for arm in ('cumulative','raw_sparse','raw_full')]
    b=[balloons(seed,arm) for seed in range(76001,76001+trials) for arm in ('cumulative','warm_raw','cold_raw')]
    return {'protocol':'m5-lifecycle-v2','trials':trials,'cases':cases,'balloons':b,'expression_controls':[expression_control(seed) for seed in range(76001,76001+trials)]}


def main():
    p=argparse.ArgumentParser();p.add_argument('--trials',type=int,default=1);p.add_argument('--out',type=Path,required=True);a=p.parse_args();r=campaign(a.trials);a.out.write_bytes(gzip.compress(canonical(r),mtime=0));print('digest',digest(r))
    for c in r['cases']:print(c['seed'],c['profile'],c['arm'],c['summary']['final'])
    for b in r['balloons']:print('balloons',b['seed'],b['arm'],b['summary'])

if __name__=='__main__':main()

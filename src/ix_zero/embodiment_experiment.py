"""Stage 2 finite embodiment experiments and matched developmental sequences.

World laws, permissions and evaluator-only labels are kept outside the learner.
All experiments run synchronously with finite reset/measurement grants. The
benchmark is authored, not an independently sourced generalization test.
"""
import argparse
from collections import Counter
import json
from pathlib import Path
import random
from itertools import product

from .cognitive_v9 import Source, canonical
from .embodiment_v9 import EmbodimentInquiry, POLICIES, proposed_transfer_policy

FAMILIES=('balanced','action_heavy','context_heavy','gated','outside')


def world(seed,family,profile='calibrated'):
    """Construct opaque handles and scorer-only truth tables; not learner inputs."""
    rng=random.Random(92000+seed)
    def names(prefix,n):
        ids=[f'{prefix}{i:04x}' for i in rng.sample(range(65536),n)];return tuple(ids)
    actions,contexts,channels=names('p',4),names('q',4),names('s',4)
    am=[0,0,1,1];cm=[0,0,1,1];rng.shuffle(am);rng.shuffle(cm)
    # Gated worlds have no action effect at the anchor but effects elsewhere.
    if family=='gated' and cm[0]:cm=[1-v for v in cm]
    matrices=[]
    for i,j in product(range(4),repeat=2):
        a,c=am[i],cm[j]
        if family=='balanced':values=(a,c,a^c,0)
        elif family=='action_heavy':values=(a,1-a,int(i in (0,2)),a&c)
        elif family=='context_heavy':values=(c,1-c,int(j in (0,2)),a&c)
        elif family=='gated':values=(a&c,c,(1-a)&c,0)
        elif family=='outside':values=(int(i==j),a,c,a^c)
        else:raise ValueError(family)
        matrices.append(values)
    # Permute channel order without telling the learner which function is where.
    perm=list(range(4));rng.shuffle(perm)
    truth=tuple(tuple(r[k] for k in perm) for r in matrices)
    grid=tuple(product(actions,contexts));held_indices=(5,6,9,15)
    held=tuple(grid[i] for i in held_indices)
    legal=tuple(p for p in grid if p not in held)
    denied=tuple(grid[i] for i in (1,4,10)) if profile=='denials' else ()
    calibrated=profile not in ('uncalibrated',)
    source=Source('measurement','host_declared',calibrated)
    return dict(seed=seed,family=family,profile=profile,actions=actions,contexts=contexts,channels=channels,
                legal=legal,held=held,grid=grid,truth=truth,denied=denied,source=source,
                specification={'action_bits':am,'context_bits':cm,'channel_permutation':perm})


def measure(w,pair):
    if pair in w['denied']:return None
    vals=w['truth'][w['grid'].index(pair)]
    if w['profile'] in ('uncalibrated','misdeclared'):
        return (1-vals[0],*vals[1:])
    return vals


def role_truth(w,k):
    vals=w['truth'];n=m=4
    a=any(vals[i*m+j][k]!=vals[l*m+j][k] for i in range(n) for l in range(i) for j in range(m))
    c=any(vals[i*m+j][k]!=vals[i*m+l][k] for j in range(m) for l in range(j) for i in range(n))
    return ('invariant','action_sensitive','context_sensitive','coupled')[int(a)+2*int(c)]


def run(w,policy,budget,*,previous=None):
    if previous is None:
        a=EmbodimentInquiry(w['actions'],w['contexts'],w['channels'],w['legal'],w['source'],
                            budget=budget,policy=policy,seed=93000+w['seed'])
    else:
        a=previous.rebind(w['actions'],w['contexts'],w['channels'],w['legal'],w['source'],
                          budget=budget,policy=policy,seed=93000+w['seed'])
    # Give every arm the same single common initial observation; it costs 1.
    anchor=w['grid'][0];a.observe(anchor,measure(w,anchor))
    checkpoints=[]
    while len(a.receipts)<budget:
        p=a.choose()
        if p is None:break
        result=measure(w,p);a.observe(p,result,denied=result is None)
        if len(a.receipts) in (3,5,budget):
            models=a.self_model()
            checkpoints.append({'after':len(a.receipts),'action_witnesses':sum(x['witnessed_action_effect'] for x in models.values()),
                                'context_witnesses':sum(x['witnessed_context_effect'] for x in models.values()),
                                'conditional_roles':sum(x['role'] is not None for x in models.values())})
    predictions=[];roles=[];contrasts=[];model=a.self_model()
    for k,ch in enumerate(w['channels']):
        actual=role_truth(w,k);guess=model[ch]['role']
        roles.append({'channel':ch,'truth':actual,'value':guess,'status':'withheld' if guess is None else 'correct' if guess==actual else 'wrong'})
        for p in w['held']:
            y=w['truth'][w['grid'].index(p)][k];f=a.forecast(ch,p);v=f['value']
            predictions.append({'channel':ch,'pair':p,'truth':y,'forecast':v,'scope':f['status'],
                                'status':'withheld' if v is None else 'correct' if v==y else 'wrong'})
            for port,ref in (('action',(w['actions'][0],p[1])),('context',(p[0],w['contexts'][0]))):
                effect=y-w['truth'][w['grid'].index(ref)][k];prediction=a.contrast(ch,ref,p);v=prediction['value']
                contrasts.append({'channel':ch,'port':port,'reference':ref,'alternative':p,'truth':effect,'forecast':v,
                                  'scope':prediction['status'],'status':'withheld' if v is None else 'correct' if v==effect else 'wrong'})
    r={'seed':w['seed'],'family':w['family'],'profile':w['profile'],'policy':policy,'specification':w['specification'],
       'held':w['held'],'checkpoints':checkpoints,'roles':roles,'predictions':predictions,'contrasts':contrasts,'ledger':a.evidence()}
    return r,a


def bridge_case():
    # An independent Stage 1 grammar sees only actual vector receipts from a
    # binary action/context environment. No Stage 2 inferred role is a label.
    actions=('u','v');contexts=('x','y');channels=('sensor',);legal=tuple(product(actions,contexts))
    a=EmbodimentInquiry(actions,contexts,channels,legal,Source('cal','host',True),budget=3)
    for p in legal[:3]:a.observe(p,(int(p[0]=='v'),))
    r=a.reflective_channel('sensor',depth=1)
    f=r.forecast((1,1))
    return {'embodiment':a.evidence(),'reflective':r.evidence(),'forecast':f,'truth':1,
            'query':(1,1),'transferred_role_label':False}


def twins_case():
    # Identical action/context outcomes are consistent with either an internal
    # register or a coupled external actuator. Ownership is scorer-only and
    # cannot be inferred even after complete factorial observation.
    a=EmbodimentInquiry(('a','b'),('c','d'),('opaque',),tuple(product(('a','b'),('c','d'))),
                       Source('cal','host',True),budget=4)
    for p in a.domain:a.observe(p,(int(p[0]=='b'),))
    return {'evidence':a.evidence(),'compatible_ownerships':['internal register','external actuator'],
            'identical_observations':True}


def summary(rows):
    totals={}
    for r in rows:
        key=r['profile']+'/'+r['policy'];t=totals.setdefault(key,{'runs':0,'predictions':Counter(),'roles':Counter(),'contrasts':Counter(),'work':Counter(),'attempts':0,'observed':0,'adaptive_transitions':Counter(),'early_action_witnesses':0,'early_context_witnesses':0})
        e=r['ledger'];t['runs']+=1;t['predictions'].update(x['status'] for x in r['predictions']);t['roles'].update(x['status'] for x in r['roles']);t['contrasts'].update(x['status'] for x in r['contrasts'])
        t['work'].update(e['work']);t['attempts']+=len(e['receipts']);t['observed']+=sum(not x['denied'] for x in e['receipts'])
        t['adaptive_transitions'].update(x['reason'] for x in e['transitions'])
        early=next((x for x in r['checkpoints'] if x['after']==5),None)
        if early:t['early_action_witnesses']+=early['action_witnesses'];t['early_context_witnesses']+=early['context_witnesses']
    return totals


def campaign(trials=4):
    if type(trials) is not int or not 1<=trials<=8:raise ValueError('trials must be 1..8')
    # Main campaign: matched measurement attempts; all profiles preserve
    # withheld inputs. Negative controls are not used to choose the policies.
    rows=[]
    for seed,family,policy in product(range(trials),FAMILIES,POLICIES):
        rows.append(run(world(seed,family),policy,8)[0])
    for seed,profile,policy in product(range(trials),('denials','uncalibrated','misdeclared'),('adaptive','joint','random')):
        rows.append(run(world(seed,'balanced',profile),policy,8)[0])
    # Source-to-target proposal: source experience is explicitly charged.
    # Relabel both ports and channels in target; test stable and shifted families.
    transfers=[]
    for seed in range(trials):
        source_row,source=run(world(100+seed,'action_heavy'),'joint',8)
        proposal=proposed_transfer_policy(source)
        for family in ('action_heavy','context_heavy','gated'):
            w=world(200+seed,family)
            reused,_=run(w,proposal['policy'],8,previous=source)
            fresh,_=run(w,'joint',8,previous=source)
            opposite,_=run(w,'context_first' if proposal['policy']=='action_first' else 'action_first',8,previous=source)
            transfers.append({'source':source_row,'proposal':proposal,'family':family,'reused':reused,'fresh':fresh,'opposite':opposite})
    return {'schema':1,'trials':trials,'summary':summary(rows),'runs':rows,'transfer':transfers,
            'bridge':bridge_case(),'twins':twins_case()}


def check(data):
    rows=data['runs']
    if not rows or any(len(r['ledger']['receipts'])!=8 for r in rows):raise ValueError('matched attempt budget failed')
    if any(p['status']!='withheld' for r in rows if r['profile']=='uncalibrated' for p in r['predictions']):raise ValueError('uncalibrated control failed')
    if any(p['status']=='wrong' for r in rows if r['profile']=='calibrated' and r['family']!='outside' for p in r['predictions']+r['contrasts']):raise ValueError('in-language regression')
    if not any(p['status']=='wrong' for r in rows if r['profile']=='misdeclared' for p in r['predictions']):raise ValueError('misdeclared source counterexample absent')
    if data['twins']['evidence']['self_model']['opaque']['ownership_inferred']:raise ValueError('unjustified ownership')
    if any(r['ledger']['source_authority_inferred'] or r['ledger']['permission_inferred'] for r in rows):raise ValueError('authority escalation')
    if not any(r['ledger']['transitions'] for r in rows if r['policy']=='adaptive'):raise ValueError('adaptive transition control failed')


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--trials',type=int,default=1);p.add_argument('--out',type=Path,required=True);p.add_argument('--check',action='store_true');a=p.parse_args()
    data=campaign(a.trials)
    if a.check:check(data)
    a.out.write_bytes(canonical(data)+b'\n');print(json.dumps(data['summary'],sort_keys=True))

if __name__=='__main__':main()

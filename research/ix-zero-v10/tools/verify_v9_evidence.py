"""Independent case/receipt/count audit of the finite-domain v9 campaign.

Reconstructs inputs and expected labels without importing the learner or its
world function. Does not prove forecast computation; use a clean rerun and
compare the JSON bytes for that. No truth labels are fed back to the learner.
"""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import random


def sha(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(',', ':'),ensure_ascii=True).encode('ascii')).hexdigest()


def domain(family,seed):
    rng=random.Random(seed)
    pairs=[[a,b] for a in range(-2,3) for b in range(4)]
    sequences=[[a,b,c] for a in range(3) for b in range(3) for c in range(3)]
    sequences.extend([[0,1],[1,1],[0,1,0,2],[2,2,2,2],[0,0,1,1]])
    rng.shuffle(pairs);rng.shuffle(sequences)
    if family=='distinct':return sequences
    if family=='remapped_order':return [list(reversed(x)) for x in pairs]
    if family in ('arithmetic','outside_language'):return pairs
    raise ValueError('unknown family')


def truth(family,x):
    if family=='arithmetic':return sum(x)
    if family=='distinct':return sum(1 for i,value in enumerate(x) if value not in x[:i])
    if family=='remapped_order':return 1 if x[0]>x[1] else 0
    if family=='outside_language':return 'outside'
    raise ValueError('unknown law')


def check(path):
    d=json.loads(Path(path).read_bytes())
    n=d['trials']
    if d['schema']!=1 or type(n) is not int or not 1<=n<=4 or len(d['runs'])!=22*n:raise ValueError('run inventory')
    total=Counter();native_total=Counter();cases=Counter()
    for r in d['runs']:
        f=r['family'];seed=r['seed'];profile=r['profile'];mode=r['mode'];policy=r['policy']
        if not 0<=seed<n:raise ValueError('seed')
        is_held=r.get('held_family_method_test',False)
        pool=domain(f,(9300 if is_held else 9100)+seed)
        probes,queries=pool[:-6],pool[-6:]
        cases[(seed,f,profile,mode,policy,r['order'],is_held)]+=1
        last='0'*64;receipts=r['receipts'];initial=probes[:3]
        if r['order']=='reverse':initial=list(reversed(initial))
        if len(receipts)!=7 or [p['input'] for p in receipts[:3]]!=initial:raise ValueError('observation budget/order')
        seen=set()
        for i,p in enumerate(receipts):
            x=p['input'];source=p['source']
            if x not in probes:raise ValueError('holdout leakage')
            if (source,tuple(x)) in seen:raise ValueError('repeated source/input')
            seen.add((source,tuple(x)))
            if profile=='calibrated':
                if source not in ('primary','calibration'):raise ValueError('source')
                calibrated=source=='calibration';group='independent' if calibrated else 'primary'
            elif profile in ('duplicate','misdeclared'):
                if source not in ('primary','copy'):raise ValueError('source')
                calibrated=profile=='misdeclared';group='primary'
            else:raise ValueError('profile')
            y=truth(f,x)
            if f!='outside_language' and (profile!='calibrated' or source=='primary'):y+=1
            if p['value']!=y:raise ValueError('world receipt mismatch')
            data=dict(sequence=i,epoch=0,source=source,group=group,calibrated=calibrated,x=x,value=y,phase='development',status='observed',previous=last)
            last=sha(data)
            if p['digest']!=last:raise ValueError('receipt digest mismatch')
        for key,acc in [('result',total),('native_observation_stage',native_total)]:
            a=r[key];rows=a['predictions'];count=Counter()
            if not rows and key=='native_observation_stage' and profile=='duplicate':
                count['withheld']=6
            else:
                if [p['input'] for p in rows]!=queries:raise ValueError('forecast scope mismatch')
                for p in rows:
                    expected=truth(f,p['input'])
                    if p['expected']!=expected:raise ValueError('incorrect scorer label')
                    got=p['forecast'];state='withheld' if got is None else 'correct' if got==expected else 'wrong'
                    count[state]+=1
                    if key=='result':
                        if p['status']!=state or (got is not None and p['scope']!='conditional_agreement'):raise ValueError('forecast status')
            if any(a[k]!=count[k] for k in ('correct','wrong','withheld')):raise ValueError('count mismatch')
            acc.update(count)
        l=r['ledger']
        if l['total_terms']!=l['viable']+l['refuted'] or l['generated']!=l['total_terms']+l['partial_outside_contract']:raise ValueError('candidate accounting')
        if not 0<=r['replay_work']<=l['work']<=l['grant'] or l['receipts']!=7:raise ValueError('work/receipt bound')
        if profile=='duplicate' and (r['result']['withheld']!=6 or l['calibrated_groups']):raise ValueError('untrusted source use')
    # Complete policy/control inventory, including possible duplicate frozen policy.
    required=Counter()
    learned=d['learned_preference']['policy']
    for seed in range(n):
        for family in ('arithmetic','distinct','remapped_order','outside_language'):
            for mode,policy in [('shallow','disagreement'),('wide','random'),('wide','disagreement'),('reconstruct','disagreement')]:
                required[(seed,family,'calibrated',mode,policy,'fixed',False)]+=1
        for profile in ('duplicate','misdeclared'):required[(seed,'arithmetic',profile,'wide','disagreement','fixed',False)]+=1
        required[(seed,'distinct','calibrated','wide','disagreement','reverse',False)]+=1
        for policy in ('random','disagreement',learned):required[(seed,'distinct','calibrated','wide',policy,'fixed',True)]+=1
    if required!=cases:raise ValueError('missing/extra experimental arms')
    print(json.dumps({'runs':len(d['runs']),'receipts':len(d['runs'])*7,'v9_forecasts':dict(total),'native_observation_stage_forecasts':dict(native_total)},sort_keys=True))
    return True

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('path');check(p.parse_args().path)

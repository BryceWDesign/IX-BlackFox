"""Stage 1 matched-observation experiment and falsification controls.

Scoring labels are computed by the host, never passed to the search except via
permitted receipts. Runs are deterministic; evidence contains full class ledgers.
"""
import argparse
from collections import Counter
import json
from pathlib import Path
import random
from .cognitive_v9 import CognitiveInquiry, Source, canonical
from .reflective_v9 import ReflectiveInquiry

# Varied length and nonconstant held-out outcomes; include correlated and
# outside-language controls. This is an authored finite benchmark, not ARC.
SEQUENCES=((0,0),(0,1),(0,1,2),(1,1,1),(0,1,0),(0,0,1,2),(2,2,2,2),(2,1,0,2),(1,2,0),(1,0,0,0),(1,2,2,0),(2,0,1,1),(2,2,2),(3,1,0,2))

def truth(family,x):
    if family=='tail_distinct': return len(set(x[1:]))
    if family=='absolute_gap': return abs(x[0]-x[-1])
    if family=='length': return len(x)
    if family=='outside': return 'unknown-symbol'
    if family=='twice': return 2*x
    if family=='shift': return x+1
    if family=='misdeclared': return x
    raise ValueError(family)

def measured(family,profile,x):
    return x+1 if family=='misdeclared' else truth(family,x)

def cases(trials):
    for seed in range(trials):
        for family in ('tail_distinct','absolute_gap','length','outside'):
            pool=list(SEQUENCES)
            # Seeded symbol relabeling (not independent law families).
            rng=random.Random(71000+seed)
            mapping=list(range(4));rng.shuffle(mapping)
            pool=[tuple(mapping[v] for v in x) for x in pool]
            # Absolute gap must retain the original numeric law, not labels.
            yield seed,family,tuple(pool),tuple(pool[:10]),tuple(pool[10:12]),tuple(pool[12:])

def score(a,queries,family):
    out=[]
    for x in queries:
        f=a.forecast(x);expected=truth(family,x)
        y=f['value'];out.append({'x':x,'truth':expected,'forecast':y,'status':'withheld' if y is None else 'correct' if y==expected else 'wrong','scope':f['status']})
    return out

def run_case(seed,family,pool,train,audit,queries,mode):
    sources=(Source('cal','host_calibration',True),)
    if mode=='prior_v9':
        a=CognitiveInquiry(pool,sources,wide=True,probe_pool=train+audit)
    else:
        a=ReflectiveInquiry(pool,sources,probes=train+audit,depth=1 if mode=='shallow' else 3)
    for x in train:a.observe('cal',x,truth(family,x))
    diagnostics=[]
    if mode!='prior_v9':
        while a.level<a.depth and not a.truncated:
            diagnostics.append(a.diagnose());a.expand()
    # Require genuine precommitment for audit; regardless of success all arms
    # acquire identical later observations. An unresolved audit is not a pass.
    frozen=False
    if all(a.forecast(x)['status']=='conditional_agreement' for x in audit):
        a.freeze(audit);frozen=True
    for x in audit:
        if mode=='prior_v9': a.observe('cal',x,truth(family,x),phase='audit' if frozen else 'development')
        else:a.observe('cal',x,truth(family,x))
    predictions=score(a,queries,family)
    return {'seed':seed,'family':family,'mode':mode,'profile':'calibrated','pool':pool,'train':train,'audit':audit,'queries':queries,'frozen':frozen,'diagnostics':diagnostics,'predictions':predictions,'report':a.report(),'ledger':json.loads(a.snapshot()) if mode=='prior_v9' else a.evidence()}

def active_case(seed,family,policy):
    pool=tuple(range(-4,7));probes=pool[:-3];queries=pool[-3:]
    a=ReflectiveInquiry(pool,(Source('cal','host_calibration',True),),probes=probes,depth=1)
    a.observe('cal',0,truth(family,0));a.expand()
    rng=random.Random(81000+seed)
    choices=[]
    for _ in range(3):
        seen={r.x for r in a.receipts}
        if policy=='random': x=rng.choice([x for x in probes if x not in seen]);choices.append({'input':x,'next':'observe','source':'cal'})
        else:
            d=a.diagnose();choices.append(d)
            if d['next']!='observe':break
            x=d['input']
        a.observe('cal',x,truth(family,x))
    return {'seed':seed,'family':family,'mode':policy,'profile':'calibrated','pool':pool,'queries':queries,'choices':choices,'predictions':score(a,queries,family),'report':a.report(),'ledger':a.evidence()}

def negative_case(profile):
    family='misdeclared';pool=tuple(range(-3,5));probes=pool[:-1];queries=pool[-1:]
    sources=(Source('primary','shared',profile=='misdeclared'),Source('copy','shared',profile=='misdeclared'))
    a=ReflectiveInquiry(pool,sources,probes=probes,depth=1);a.expand()
    for x in probes[:-1]:a.observe('primary',x,x+1)
    if profile=='misdeclared':a.freeze(probes[-1:])
    a.observe('copy',probes[-1],probes[-1]+1)
    return {'seed':0,'family':family,'mode':'reflective','profile':profile,'pool':pool,'queries':queries,'predictions':score(a,queries,family),'report':a.report(),'ledger':a.evidence()}

def campaign(trials):
    if type(trials) is not int or not 1<=trials<=4:raise ValueError('trials must be 1..4')
    runs=[run_case(*c,mode) for c in cases(trials) for mode in ('prior_v9','shallow','deep')]
    runs.extend(active_case(seed,family,policy) for seed in range(trials) for family in ('twice','shift') for policy in ('random','disagreement'))
    runs.extend(negative_case(p) for p in ('duplicate','misdeclared'))
    totals={}
    for r in runs:
        key=r['mode']+'/'+r['profile'];t=totals.setdefault(key,Counter())
        t.update(p['status'] for p in r['predictions']);t['runs']+=1
    return {'schema':1,'trials':trials,'totals':dict(totals),'runs':runs}

def check(data):
    # Negative controls and fixed reproducibility gates. Accuracy is never used
    # to choose the search policy or alter model generation.
    rows=data['runs'];neg={r['profile']:r for r in rows if r['family']=='misdeclared'}
    if neg['duplicate']['predictions'][0]['status']!='withheld' or neg['misdeclared']['predictions'][0]['status']!='wrong':raise ValueError('negative control failed')
    if not any(r['family']=='tail_distinct' and r['mode']=='deep' and any(p['status']=='correct' for p in r['predictions']) for r in rows):raise ValueError('reconstruction control failed')
    if any(p['status']!='withheld' for r in rows if r['family']=='outside' for p in r['predictions']):raise ValueError('outside grammar control failed')

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--trials',type=int,default=1);p.add_argument('--out',type=Path,required=True);p.add_argument('--check',action='store_true');a=p.parse_args()
    data=campaign(a.trials)
    if a.check:check(data)
    a.out.write_bytes(canonical(data)+b'\n');print(json.dumps(data['totals'],sort_keys=True))
if __name__=='__main__':main()

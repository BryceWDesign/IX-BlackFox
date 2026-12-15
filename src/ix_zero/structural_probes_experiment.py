"""Test generated experiments against random generated inputs and no new label.

Only the measurement harness has the oracle. The proposer gets fitting rows.
These are deliberately ambiguity-rich authored tasks, not a general benchmark.
"""
import argparse
import json
import random
from .structural import StructuralMemory
from .structural_probes import propose
from .structural_experiment import distinct, vector, score


def trial(seed,family):
    rng=random.Random(seed)
    if family=='absolute_value':
        oracle=lambda x:tuple(map(abs,x))
        make=lambda r:vector(r,0,8,1,5)
        test_make=lambda r:vector(r,-25,-10,0,7)
        audit_make=lambda r:vector(r,-9,-1,1,5)
    elif family=='filter_zero':
        oracle=lambda x:tuple(v for v in x if v!=0)
        make=lambda r:vector(r,1,8,1,5)
        test_make=lambda r:tuple(0 if r.random()<.4 else r.randint(10,25) for _ in range(r.randint(1,7)))
        audit_make=lambda r:tuple(0 if r.random()<.5 else r.randint(9,15) for _ in range(r.randint(1,5)))
    else:raise ValueError('unknown family')
    xs=distinct(rng,make,5);tr=[(x,oracle(x)) for x in xs]
    proposal=propose(tr,{},limit=32,requests=1,stages=1,decomposition_depth=0)
    if not proposal['requests']:raise ValueError('no generated probes')
    guided=proposal['requests'][0]['input'];random_probe=rng.choice(proposal['generated_inputs'])
    # Independent scoring partition cannot contain a proposed or measured input.
    excluded=xs+proposal['generated_inputs'];ax=distinct(rng,audit_make,5,excluded);tx=distinct(rng,test_make,24,excluded+ax)
    au=[(x,oracle(x)) for x in ax];test=[(x,oracle(x)) for x in tx]
    arms={}
    for name,x in [('guided',guided),('random',random_probe),('no_new_label',None)]:
        measured=[] if x is None else [(x,oracle(x))]
        m=StructuralMemory();r=m.learn('target',tr+measured,[],{'a':au,'b':au},provenance={'a':['sim-a'],'b':['sim-b']},stages=1,query_budget=0,decomposition_depth=0)
        arms[name]={'measured':measured,'report':r,**score(m,'target',test)}
    return {'seed':seed,'family':family,'training':tr,'proposal':proposal,'arms':arms}


def main():
    p=argparse.ArgumentParser();p.add_argument('--seed',type=int,default=683100);p.add_argument('--trials',type=int,default=6);p.add_argument('--output');p.add_argument('--check',action='store_true');a=p.parse_args()
    if not 1<=a.trials<=12:p.error('trials must be 1..12')
    episodes=[trial(a.seed+i+(10000 if f=='filter_zero' else 0),f) for f in ('absolute_value','filter_zero') for i in range(a.trials)]
    summary={f:{arm:{k:sum(e['arms'][arm][k] for e in episodes if e['family']==f) for k in ('correct','wrong','abstained')} for arm in ('guided','random','no_new_label')} for f in ('absolute_value','filter_zero')}
    r={'seed':a.seed,'trials_per_family':a.trials,'claim':'authored ambiguity diagnostics; host measurements, not autonomous physical experimentation; guided search has extra computation compared with random baseline which uses the same generated pool','summary':summary,'episodes':episodes}
    if a.output:
        with open(a.output,'w',encoding='utf-8',newline='\n') as f:json.dump(r,f,indent=2);f.write('\n')
    print(json.dumps(summary,sort_keys=True))
    if a.check and summary['absolute_value']['guided']['correct']!=a.trials*24:raise SystemExit(1)

if __name__=='__main__':main()

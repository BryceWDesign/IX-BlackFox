"""Follow-up to the failed one-query zero-filter diagnostic.

Known development failure, not prospective external evaluation. Three
successive proposed observations per arm; no audit outcomes influence probes.
"""
import argparse
import json
from pathlib import Path
import random
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from ix_zero.structural import StructuralMemory
from ix_zero.structural_probes import propose
from ix_zero.structural_experiment import distinct,vector,score


def trial(seed):
    rng=random.Random(seed);xs=distinct(rng,lambda r:vector(r,1,8,1,5),5)
    oracle=lambda x:tuple(v for v in x if v!=0)
    train=[(x,oracle(x)) for x in xs];arms={};excluded=set(xs)
    for name in ('guided','random'):
        history=list(train);steps=[];r=random.Random(seed+19)
        for _ in range(3):
            p=propose(history,{},limit=32,requests=1,stages=1,decomposition_depth=0)
            if not p['requests']:break
            x=p['requests'][0]['input'] if name=='guided' else r.choice(p['generated_inputs'])
            y=oracle(x);history.append((x,y));excluded.update(p['generated_inputs']);steps.append({'proposal':p,'measured':(x,y)})
        arms[name]={'steps':steps,'observations':history}
    # Both arms have identical independent scoring scope. No audit is used
    # while forming the inquiry sequence or selecting subsequent probes.
    make=lambda r:tuple(0 if r.random()<.5 else r.randint(40,80) for _ in range(r.randint(1,6)))
    au=distinct(rng,make,6,excluded);tx=distinct(rng,make,32,excluded|set(au));audit=[(x,oracle(x)) for x in au];test=[(x,oracle(x)) for x in tx]
    for name,arm in arms.items():
        evaluations=[]
        for n in (1,2,3):
            m=StructuralMemory();r=m.learn('target',arm['observations'][:len(train)+n],[],{'a':audit,'b':audit},provenance={'a':['sim-a'],'b':['sim-b']},stages=1,query_budget=0,decomposition_depth=0)
            evaluations.append({'query_count':min(n,len(arm['steps'])),'report':r,**score(m,'target',test)})
        arm['evaluations']=evaluations
    return {'seed':seed,'train':train,'arms':arms}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--seed',type=int,default=685100);p.add_argument('--trials',type=int,default=6);p.add_argument('--output',required=True);a=p.parse_args()
    if not 1<=a.trials<=12:p.error('trials must be 1..12')
    rows=[trial(a.seed+i) for i in range(a.trials)]
    summary={arm:{str(n):{k:sum(r['arms'][arm]['evaluations'][n-1][k] for r in rows) for k in ('correct','wrong','abstained')} for n in (1,2,3)} for arm in ('guided','random')}
    result={'seed':a.seed,'trials':a.trials,'claim':'follow-up to known one-query failure; equal measured label cap, adaptive pools may differ; no audit feedback during inquiry','summary':summary,'episodes':rows}
    Path(a.output).write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8');print(json.dumps(summary,sort_keys=True))

if __name__=='__main__':main()

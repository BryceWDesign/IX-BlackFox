"""An authored developmental curriculum: carry a learned mixed-channel program
into a new task, with reordered input fields and unseen modulus values.
Do not treat same-law reuse as independent general intelligence. The source
rule is confined to the evaluator, final labels never enter learner calls.
"""
import argparse
from copy import deepcopy
from itertools import product
import json
from pathlib import Path
import random
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from ix_zero.representation_growth import RepresentationMemory
from ix_zero.representation_growth_experiment import learn,score


def truth(s,a,b,k):
    if s=='x':return ('y' if a==b else 'x',(a+(2 if a==b else 1))%k,b)
    return (s,a,b)


def run(seed):
    xs=[(s,a,b,k) for k in (4,5,6) for s,a,b in product(('x','y'),range(k),range(k))];random.Random(seed).shuffle(xs)
    rows=[(x,truth(*x)) for x in xs];m=RepresentationMemory()
    report=learn(m,'source',rows,64,64,26,query_budget=12,budget=18000,beam=12)
    held=[(x,truth(*x)) for k in (7,8) for s,a,b in product(('x','y'),range(k),range(k)) for x in [(s,a,b,k)]]
    source=score(m,'source',held)
    def target(x):
        bonus,b,s,k,a=x;t,u,v=truth(s,a,b,k);return t,u+bonus,v
    xs=[(bonus,b,s,k,a) for k in (7,8) for bonus,b,s,a in product((-3,2),range(k),('x','y'),range(k))];random.Random(seed+1).shuffle(xs)
    rows=[(x,target(x)) for x in xs[:90]]
    held=[(x,target(x)) for k in (9,10) for bonus,b,s,a in product((-7,11),range(k),('x','y'),range(k)) for x in [(bonus,b,s,k,a)]]
    arms=[]
    for reuse in (True,False):
        n=deepcopy(m);r=learn(n,'target',rows,32,32,26,query_budget=4,budget=3500,reuse=reuse)
        arms.append({'reuse':reuse,'report':r,**score(n,'target',held)})
    return {'seed':seed,'source_report':report,'source':source,'arms':arms}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--seed',type=int,default=661000);p.add_argument('--trials',type=int,default=3);p.add_argument('--output');a=p.parse_args()
    if not 1<=a.trials<=6:p.error('trial count')
    rows=[run(s) for s in range(a.seed,a.seed+a.trials)];summary={'source':{k:sum(r['source'][k] for r in rows) for k in ('correct','wrong','abstained')}}
    for reuse in (True,False):summary[str(reuse)]={k:sum(a[k] for r in rows for a in r['arms'] if a['reuse']==reuse) for k in ('correct','wrong','abstained')}
    result={'seed':a.seed,'trials':a.trials,'summary':summary,'rows':rows,'claim':'authored parameterized curriculum, source learning adds cost, simulated audits; final moduli withheld; no independent AGI claim'}
    print(json.dumps(summary,indent=2))
    if a.output:Path(a.output).write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
if __name__=='__main__':main()

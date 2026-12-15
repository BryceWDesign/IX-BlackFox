"""Authored structural diagnostics. No external benchmark or AGI claim.

Generate disjoint development/audit/test examples using predetermined seeds.
Run the v6 StructuralMemory pathway or the v7 adaptive episode. The two arms
have the same observation count and nominal candidate-input evaluation grant;
actual compute differs. Oracle labels never enter candidate selection beyond
initial development examples. Observer keys are synthetic fixtures only.
"""
import argparse
import json
import math
from pathlib import Path
import random
import sys
import time
import hashlib

ROOT=Path(__file__).resolve().parents[1]
FAMILIES={
    'nonzero':lambda x:tuple(v for v in x if v!=0),
    'not_two':lambda x:tuple(v for v in x if v!=2),
    'exclude_two_values':lambda x:tuple(v for v in x if v not in (0,2)),
    'prefix_sum':lambda x:tuple(sum(x[:i+1]) for i in range(len(x))),
    'prefix_product':lambda x:tuple(math.prod(x[:i+1]) for i in range(len(x))),
    'prefix_max':lambda x:tuple(max(x[:i+1]) for i in range(len(x))),
    'count_positive':lambda x:tuple(sum(v>0 for v in x[:i+1]) for i in range(len(x))),
    'alternating_sum':lambda x:tuple(sum(v if j%2==0 else -v for j,v in enumerate(x[:i+1])) for i in range(len(x))),
    'lag_one':lambda x:(0,)+x[:-1],
    'lag_two':lambda x:((0,0)+x)[:len(x)],
    'conditional_selector':lambda x:x[0] if x[0]>0 else x[1],
    'factor_sum_product':lambda x:(x[0]+x[1],x[0]*x[1]),
    # This discontinuous label generator is a negative control, not a proof
    # of irreducibility. No intended expression is supplied to the learner.
    'opaque_digest':lambda x:int(hashlib.sha256(repr(x).encode()).hexdigest()[:8],16)%997,
}

def packet(name,seed):
    r=random.Random(seed);seen=set();parts=[];f=FAMILIES[name]
    for phase,count in enumerate((8,8,24)):
        xs=[]
        while len(xs)<count:
            n=2 if name in ('conditional_selector','factor_sum_product') else r.randint(2,5 if phase<2 else 7)
            # Include zeros, twos and negative values in all partitions; test
            # on more varied magnitudes and lengths, not duplicate sequences.
            values=(-4,-3,-2,-1,0,0,1,2,2,3,4) if phase<2 else (-9,-7,-5,-2,-1,0,0,1,2,2,5,7,9)
            x=tuple(r.choice(values) for _ in range(n))
            if x in seen:continue
            seen.add(x);xs.append(x)
        parts.append([(x,f(x)) for x in xs])
    return parts

def run(seed,trials,arm,grant,root):
    sys.path.insert(0,str(root));from ix_zero import __version__
    from ix_zero.structural import StructuralMemory
    if arm=='adaptive':from ix_zero.adaptive import Authority, Episode, sign_measurements
    cases=[]
    for family in FAMILIES:
        for i in range(trials):
            train,audit,test=packet(family,seed+i);start=time.monotonic()
            if arm=='v6':
                m=StructuralMemory();report=m.learn('target',train,[],{'a':audit,'b':audit},provenance={'a':['sim-a'],'b':['sim-b']},budget=min(30000,grant//len(train)),stages=2,query_budget=0,decomposition_depth=2)
                predict=lambda x:m.predict('target',x)
                used=sum(r['candidate_input_evaluations'] for r in report['search_rounds'])
            else:
                m=Episode('target',train);search=m.search(grant);scope=m.freeze()
                if 'candidate' in scope:
                    keys={'a':b'a'*32,'b':b'b'*32};authority=Authority({n:(k,['sim-'+n]) for n,k in keys.items()})
                    final=m.audit(authority,[sign_measurements(n,k,scope,audit) for n,k in keys.items()])
                else:final=scope
                report={'search':search,'final':final};used=search['evaluations'];predict=m.predict
            measured=[]
            for x,y in test:
                p=predict(x);measured.append({'input':x,'expected':y,'prediction':p,'outcome':'abstain' if p is None else 'correct' if p==y else 'wrong'})
            case={'family':family,'seed':seed+i,'train':train,'audit':audit,'report':report,'candidate_input_evaluations':used,'seconds':time.monotonic()-start,'held':measured}
            case.update({k:sum(v['outcome']==k for v in measured) for k in ('correct','wrong','abstain')});cases.append(case)
    return {'arm':arm,'source_version':__version__,'seed':seed,'trials':trials,'grant':grant,'cases':cases,'summary':{n:{k:sum(c[k] for c in cases if c['family']==n) for k in ('correct','wrong','abstain','candidate_input_evaluations','seconds')} for n in FAMILIES},'claim':'authored finite diagnostic; test labels withheld from learner; same observations, nominal grant, unequal actual work; synthetic observers not independent'}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--arm',choices=('v6','adaptive'),required=True);p.add_argument('--source',default=str(ROOT));p.add_argument('--seed',type=int,required=True);p.add_argument('--trials',type=int,default=4);p.add_argument('--grant',type=int,default=160000);p.add_argument('--output',required=True);a=p.parse_args()
    r=run(a.seed,a.trials,a.arm,a.grant,Path(a.source));Path(a.output).write_bytes((json.dumps(r,indent=2,allow_nan=False)+'\n').encode());print(json.dumps(r['summary'],sort_keys=True))

if __name__=='__main__':main()

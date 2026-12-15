"""Reproduce two diagnostic controls: equal calibrated source and false trust."""
import argparse
from collections import Counter
from pathlib import Path
import random
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from ix_zero.cognitive_v9 import CognitiveInquiry, Source, canonical
from ix_zero.development_v9 import worlds, score


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out',type=Path,required=True)
    args=parser.parse_args()
    runs=[]
    for seed in range(2):
        for family,pool,law in worlds(9500+seed)[:3]:
            probes,queries=pool[:-6],pool[-6:]
            for policy in ('random','disagreement'):
                learner=CognitiveInquiry(pool,(Source('cal','calibrated',True),),wide=True,probe_pool=probes)
                for x in probes[:3]:learner.observe('cal',x,law(x))
                initial=learner.work
                rng=random.Random(seed)
                for _ in range(4):
                    source,x=learner.choose(policy=policy,rng=rng)
                    learner.observe(source,x,law(x))
                results=score(learner,queries,law)
                runs.append({'seed':seed,'family':family,'policy':policy,'result':results,
                             'ledger':learner.report(),'online_work':learner.work-initial,
                             'receipts':[{'input':r.x,'value':r.value} for r in learner.receipts]})
    a=CognitiveInquiry(range(-3,7),(Source('misdeclared','shared',True),),wide=False)
    for x in (-3,-2,-1,0,1,2,3):a.observe('misdeclared',x,x+1)
    a.freeze([4,5]);a.observe('misdeclared',4,5,phase='audit');a.observe('misdeclared',5,6,phase='audit')
    r=a.forecast(6)
    failure={'fixture':'true physical law y=x, falsely calibrated reported law y=x+1','forecast':r,'physical_expected':6,
             'wrong_physical':r['value'] is not None and r['value']!=6,'ledger':a.report()}
    if not failure['wrong_physical'] or not r['audit_confirmed']:raise AssertionError('expected false-calibration witness not reproduced')
    summary={}
    for policy in ('random','disagreement'):
        s=Counter()
        for item in runs:
            if item['policy']==policy:
                for k in ('correct','wrong','withheld'):s[k]+=item['result'][k]
                s['work']+=item['ledger']['work'];s['online_work']+=item['online_work']
        summary[policy]=dict(s)
    args.out.write_bytes(canonical({'runs':runs,'summary':summary,'misdeclared_counterexample':failure})+b'\n')
    print(summary)

if __name__=='__main__':main()

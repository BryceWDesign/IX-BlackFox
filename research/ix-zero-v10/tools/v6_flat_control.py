"""Supplementary native v6 fixed-arity control on the two compatible families.

Reads only development/audit labels before fitting; final outputs used for
scoring. The scalar selector's output is wrapped as a singleton tuple for the
v6 representation learner. Candidate-expression counts are not equivalent to
the adaptive learner's candidate-input evaluation counts.
"""
import argparse
import json
from pathlib import Path
import sys
import time


def run(baseline,packets):
    sys.path.insert(0,str(Path(baseline).resolve()))
    from ix_zero import __version__
    from ix_zero.representation_growth import RepresentationMemory
    from ix_zero.exploration import freeze
    cases=[]
    for path in packets:
        raw=json.loads(Path(path).read_bytes())
        for row in raw['cases']:
            name=row['family']
            if name not in ('conditional_selector','factor_sum_product'):continue
            scalar=name=='conditional_selector'
            def wrap(y):return (y,) if scalar else freeze(y)
            train=[(freeze(x),wrap(y)) for x,y in row['train']];audit=[(freeze(x),wrap(y)) for x,y in row['audit']]
            m=RepresentationMemory();start=time.monotonic();r=m.learn('target',train,[],{'a':audit,'b':audit},provenance={'a':['sim-a'],'b':['sim-b']},budget=6000,query_budget=0)
            held=[]
            for v in row['held']:
                x,y=freeze(v['input']),freeze(v['expected']);p=m.predict('target',x)
                if scalar and p is not None:p=p[0]
                held.append({'input':x,'expected':y,'prediction':p,'outcome':'abstain' if p is None else 'correct' if p==y else 'wrong'})
            cases.append({'family':name,'seed':row['seed'],'report':r,'held':held,'seconds':time.monotonic()-start,**{k:sum(v['outcome']==k for v in held) for k in ('correct','wrong','abstain')}})
    return {'source_version':__version__,'cases':cases,'summary':{n:{k:sum(c[k] for c in cases if c['family']==n) for k in ('correct','wrong','abstain')} for n in ('conditional_selector','factor_sum_product')},'claim':'fixed-arity legacy representation path; same labels, different search accounting and access to unlabeled audit inputs; authored diagnostics'}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--baseline',required=True);p.add_argument('--packet',action='append',required=True);p.add_argument('--output',required=True);a=p.parse_args();r=run(a.baseline,a.packet);Path(a.output).write_bytes((json.dumps(r,indent=2)+'\n').encode());print(json.dumps(r['summary']))
if __name__=='__main__':main()

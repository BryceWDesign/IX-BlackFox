"""Fresh host-side twin and revealed-observation controls for v10 readout.

Uses the same experimental design as the independent v9 audit, with newly
chosen authored tables. This is a contract test, not an estimate of real-world
error rates. Evaluator truth never enters an unmeasured learner input.
"""
from collections import Counter
from itertools import product
from .cognitive_v9 import Source
from .integrated_v9 import IntegratedInquiry
from .evidence_v10 import readout

A=('a','b','c');C=('x','y');D=tuple(product(A,C));CHANNELS=('u','v')
TABLES=(
    ((0,1),(1,0),(0,0),(0,1),(1,1),(0,0)),
    ((1,1),(0,1),(1,0),(0,0),(0,1),(1,0)),
    ((1,0),(0,0),(1,1),(1,0),(0,1),(0,0)),
    ((0,0),(1,1),(0,1),(1,0),(0,0),(1,1)),
)


def episode(table,held,revealed=False):
    grant=tuple(p for k,p in enumerate(D) if k!=held or revealed)
    s=IntegratedInquiry(A,C,CHANNELS,grant,(held,),Source('host','declared_calibrated',True),recall=False)
    direct={};parity={}
    for _ in range(3):
        p=s.choose_warm();u=D.index(p);direct[u]=table[u];s.observe_vector(p,table[u])
    s.build()
    while True:
        p=s.choose_direct()
        if p is None:break
        u=D.index(p);direct[u]=table[u];s.observe_vector(p,table[u])
    s.organize();p=s.choose_relation()
    if p is not None:
        y=table[p.point][0]^table[p.point][1];parity[p.point]=y;s.observe_relation(p,y)
    x=s.domain[held];r=[readout(s,c,x) for c in CHANNELS]
    # Independent exact per-point constraints. No generated grammar is used.
    options=[v for v in product((0,1),repeat=2) if (held not in direct or direct[held]==v) and (held not in parity or v[0]^v[1]==parity[held])]
    entailed=[next(iter(v)) if len(v)==1 else None for v in ({p[k] for p in options} for k in range(2))]
    if [q['value'] for q in r]!=entailed or any(q['authorization'] for q in r):raise AssertionError('unsupported knowledge claim')
    return {'direct':direct,'parity':parity,'options':options,'readout':r,'entailed':entailed}


def counts(rows,field):
    c=Counter()
    for r,truth in rows:
        for p,t in zip((q[field] for q in r['readout']),truth):c['withheld' if p is None else 'correct' if p==t else 'wrong']+=1
    return dict(c)


def run():
    pairs=[];revealed=[];amb=[];known=[]
    for i,t in enumerate(TABLES):
        for h in range(6):
            other=list(t);other[h]=tuple(1-v for v in t[h]);a=episode(t,h);b=episode(other,h)
            if a!=b or a['entailed']!=[None,None]:raise AssertionError('twin leakage')
            pairs.append({'table':t,'other':other,'held':h,'shared':a});amb.extend([(a,t[h]),(b,other[h])])
        for h in (0,5):
            r=episode(t,h,True);revealed.append({'table':t,'held':h,'record':r});known.append((r,t[h]))
    return {'pairs':pairs,'revealed':revealed,'ambiguous_native':counts(amb,'conditional_proposal'),
            'ambiguous_evidence_only':counts(amb,'value'),'revealed_native':counts(known,'conditional_proposal'),
            'revealed_evidence_only':counts(known,'value')}

if __name__=='__main__':
    import json,sys
    from pathlib import Path
    r=run();Path(sys.argv[1]).write_text(json.dumps(r,sort_keys=True,separators=(',',':'))+'\n',encoding='utf-8')
    print(json.dumps({k:v for k,v in r.items() if k not in ('pairs','revealed')},indent=2))

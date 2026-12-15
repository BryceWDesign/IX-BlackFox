"""v10 milestone 1: bounded executable composition and evidence-aware readout.

Programs are immutable data interpreted by a closed grid language. Source
macros are proposals, never observations. Neural ranking cannot alter the
candidate set or certify a prediction. No host code execution or new grants.
"""
from collections import Counter
from dataclasses import dataclass, asdict
from hashlib import sha256
from itertools import product
import json
from .exploration import grid, freeze
from .object_induction import components
from .grid_relational import infer as relational_infer

OPS = ('hflip','vflip','transpose','rot90','rot270','crop0','crop_mode',
       'largest','smallest','left','right','top','bottom','tileh','tilev',
       'scale2','outline')
MAX_EXPANDED = 6


def digest(obj):
    return sha256(json.dumps(obj, sort_keys=True, separators=(',',':'),
                             allow_nan=False).encode()).hexdigest()


def checked(g):
    return grid(freeze(g))


def atom(op,g):
    h,w=len(g),len(g[0])
    if op=='hflip': return tuple(r[::-1] for r in g)
    if op=='vflip': return g[::-1]
    if op=='transpose': return tuple(zip(*g))
    if op=='rot90': return tuple(zip(*g[::-1]))
    if op=='rot270': return tuple(zip(*g))[::-1]
    if op=='tileh': return tuple(r+r for r in g)
    if op=='tilev': return g+g
    if op=='scale2': return tuple(tuple(v for v in r for _ in range(2)) for r in g for _ in range(2))
    if op=='left': return tuple(r[:w//2] for r in g)
    if op=='right': return tuple(r[w-w//2:] for r in g)
    if op=='top': return g[:h//2]
    if op=='bottom': return g[h-h//2:]
    if op not in OPS: raise ValueError('unknown instruction')
    bg=0 if op=='crop0' else Counter(v for r in g for v in r).most_common(1)[0][0]
    cells=[(i,j) for i,r in enumerate(g) for j,v in enumerate(r) if v!=bg]
    if op in ('largest','smallest'):
        objs=components(g,bg,4,True)
        if not objs: raise ValueError('no objects')
        cells=(max if op=='largest' else min)(objs,key=len)
    if not cells: raise ValueError('no foreground')
    if op=='outline':
        points=set(cells)
        return tuple(tuple(v if (i,j) not in points or any((i+di,j+dj) not in points for di,dj in ((1,0),(-1,0),(0,1),(0,-1))) else bg for j,v in enumerate(r)) for i,r in enumerate(g))
    rows,cols=zip(*cells)
    return tuple(r[min(cols):max(cols)+1] for r in g[min(rows):max(rows)+1])


@dataclass
class Work:
    candidates:int=0
    examples:int=0
    instructions:int=0
    input_cells:int=0
    mapping_cells:int=0
    ranking_rows:int=0
    relational_candidates:int=0
    def record(self): return asdict(self)


@dataclass(frozen=True)
class Macro:
    name:str
    expanded:tuple
    source:str
    evidence_digest:str
    validation_index:int


def expand(tokens,library):
    if not isinstance(tokens,tuple) or len(tokens)>MAX_EXPANDED: raise ValueError('program size')
    out=[]
    for t in tokens:
        if t in OPS: out.append(t)
        elif t in library:
            m=library[t]
            if type(m) is not Macro or m.name!=t or not all(a in OPS for a in m.expanded): raise ValueError('invalid macro')
            out.extend(m.expanded)
        else: raise ValueError('unknown token')
        if len(out)>MAX_EXPANDED: raise ValueError('expanded program size')
    return tuple(out)


def execute(tokens,g,library,work):
    ops=expand(tokens,library);g=checked(g);work.examples+=1
    try:
        for op in ops:
            work.instructions+=1;work.input_cells+=len(g)*len(g[0]);g=checked(atom(op,g))
    except ValueError: return None
    return g


def candidates(depth=2,library=None):
    if type(depth) is not int or not 1<=depth<=3: raise ValueError('depth')
    library={} if library is None else library
    if len(library)>32: raise ValueError('library cap')
    vocab=(*OPS,*sorted(library))
    # Canonical deduplication by expanded syntax. Macro aliases do not vote.
    seen=set();out=[]
    for n in range(depth+1):
        for tokens in product(vocab,repeat=n):
            try: key=expand(tokens,library)
            except ValueError: continue
            if key not in seen: seen.add(key);out.append(tokens)
    return tuple(out)


def fit(tokens,train,library,work):
    """Fit a discrete color mapping after a composed executable transform.

    No test labels. Novel colors in a nonidentity learned mapping abstain.
    A failed transform or inconsistent mapping rejects the whole program.
    """
    work.candidates+=1;mapping={};ident=True
    for x,y in train:
        z=execute(tokens,x,library,work)
        if z is None or (len(z),len(z[0]))!=(len(y),len(y[0])): return None
        for zr,yr in zip(z,y):
            for a,b in zip(zr,yr):
                work.mapping_cells+=1
                if a in mapping and mapping[a]!=b:return None
                mapping[a]=b;ident=ident and a==b
    return () if ident else tuple(sorted(mapping.items()))


def apply(tokens,mapping,x,library,work):
    z=execute(tokens,x,library,work)
    if z is None or not mapping:return z
    m=dict(mapping);work.mapping_cells+=len(z)*len(z[0])
    if any(v not in m for r in z for v in r):return None
    return tuple(tuple(m[v] for v in r) for r in z)


def validate_task(train,inputs):
    if not 1<=len(train)<=30 or not 1<=len(inputs)<=30:raise ValueError('task size')
    return tuple((checked(x),checked(y)) for x,y in train),tuple(checked(x) for x in inputs)


def synthesize(train,inputs,*,library=None,depth=2,budget=128,ranker=None,trace=False):
    train,inputs=validate_task(train,inputs);library={} if library is None else library
    if type(budget) is not int or not 1<=budget<=100000:raise ValueError('budget')
    bank=candidates(depth,library);w=Work()
    if ranker is not None:
        order=ranker(train,bank,library);w.ranking_rows=len(bank)
        if len(order)!=len(bank) or set(order)!=set(bank):raise ValueError('ranker changed candidate set')
        bank=tuple(order)
    fits=[];attempts=[]
    for tokens in bank[:budget]:
        m=fit(tokens,train,library,w)
        if trace:attempts.append((tokens,m is not None))
        if m is not None:
            outputs=tuple(apply(tokens,m,x,library,w) for x in inputs)
            # Complexity measures expanded instructions, not macro call count.
            # No artificial simplicity discount merely for storing a macro.
            cost=len(expand(tokens,library))+(1+len(m) if m else 0)
            fits.append({'tokens':tokens,'expanded':expand(tokens,library),'mapping':m,'cost':cost,'outputs':outputs})
    best=min((r['cost'] for r in fits),default=None)
    low=[r for r in fits if r['cost']==best]
    predictions=[];states=[];rival_counts=[]
    for i,x in enumerate(inputs):
        measured={y for a,y in train if a==x}
        values={r['outputs'][i] for r in low}
        all_values={r['outputs'][i] for r in fits}
        rival_counts.append(len(all_values))
        if len(measured)>1: y,state=None,'conflicting_observations'
        elif len(measured)==1:y,state=next(iter(measured)),'observed'
        elif len(values)==1 and None not in values:y,state=next(iter(values)),'conditional_minimum_cost'
        else:y,state=None,'disputed' if low else 'no_fitting_program'
        predictions.append(y);states.append(state)
    return {'predictions':predictions,'states':states,'rival_counts':rival_counts,
            'fits':fits,'minimum_cost':best,'bank_size':len(bank),'complete':len(bank)<=budget,
            'work':w.record(),'attempts':attempts,'authorization':False,
            'claim':'conditional induction over examined finite grammar; not evidence entailment on unseen input'}


def acquire_macro(source,train,library,*,depth=2,budget=1000):
    """Precommit candidate fits without last source demonstration, then validate.

    A macro is executable source-derived syntax. Validation failure never
    supplies a target label or changes the current library.
    """
    if len(train)<2:return None,None
    train,_=validate_task(train,[train[-1][0]])
    r=synthesize(train[:-1],[train[-1][0]],library=library,depth=depth,budget=budget)
    expected=train[-1][1];best=r['minimum_cost'];low=[f for f in r['fits'] if f['cost']==best]
    # A measured held-out result validates only this source, not future tasks.
    if r['predictions']!=[expected] or r['states']!=['conditional_minimum_cost'] or not r['complete'] or not low:return None,r
    usable=sorted({f['expanded'] for f in low if len(f['expanded'])>=2 and f['outputs']==(expected,)})
    if not usable:return None,r
    ops=usable[0];name='m:'+digest(ops)[:24]
    if name in library or len(library)>=32:return None,r
    return Macro(name,ops,source,digest(train),len(train)-1),r


def relational_bridge(train,inputs,result,*,budget=10000):
    """Actually invoke v9 relational inference; disagreement is not a vote.

    Solver outputs are proposals only. No labels are fed back from predictions.
    This adds work and is reported separately from matched composition arms.
    """
    train,inputs=validate_task(train,inputs)
    old=relational_infer(train,inputs,budget=budget);out=[];states=[]
    for i,(x,a,b) in enumerate(zip(inputs,result['predictions'],old['predictions'])):
        measured={y for p,y in train if p==x}
        if len(measured)>1:out.append(None);states.append('conflicting_observations')
        elif len(measured)==1:out.append(next(iter(measured)));states.append('observed')
        elif a is not None and b is not None and a!=b:out.append(None);states.append('cross_grammar_dispute')
        elif a is not None or b is not None:out.append(a if a is not None else b);states.append('conditional_proposal')
        else:out.append(None);states.append('withheld')
    return {'predictions':out,'states':states,'v9':old,'authorization':False,
            'composition_work':result['work'],'additional_relational_attempts':old['attempted']}


def compose_relational(train,inputs,*,library=None,ranker=None,prefix_limit=8,budget=10000,per_call=2000):
    """Execute candidate prefixes *inside* the native relational search path.

    All train/test inputs are transformed by the same executable program;
    original training outputs remain the only labels. Search cost includes
    expanded prefix length. A total relational-candidate cap is enforced
    across calls; actual grid/prefix work is recorded separately. No claim
    that equal nominal candidate caps equalize CPU or memory.
    """
    train,inputs=validate_task(train,inputs);library={} if library is None else library
    if type(prefix_limit) is not int or not 1<=prefix_limit<=50:raise ValueError('prefix limit')
    if type(budget) is not int or not 1<=budget<=100000 or type(per_call) is not int or not 1<=per_call<=100000:raise ValueError('relational budget')
    bank=candidates(1,library);w=Work()
    if ranker is not None:
        p=ranker(train,bank,library);w.ranking_rows=len(bank)
        if len(p)!=len(bank) or set(p)!=set(bank):raise ValueError('invalid ranker')
        bank=tuple(p)
    # Identity is always retained as a baseline proposal. It is not voted up.
    selected=((),)+tuple(p for p in bank if p)[:prefix_limit-1]
    records=[];fits=[]
    for p in selected:
        if w.relational_candidates>=budget:break
        w.candidates+=1
        tr=tuple((execute(p,x,library,w),y) for x,y in train)
        ins=tuple(execute(p,x,library,w) for x in inputs)
        if any(x is None for x,_ in tr) or any(x is None for x in ins):
            records.append({'tokens':p,'expanded':expand(p,library),'status':'invalid_transform','result':None});continue
        cap=min(per_call,budget-w.relational_candidates)
        r=relational_infer(tr,ins,budget=cap);w.relational_candidates+=r['attempted']
        cost=None if r['minimum_cost'] is None else r['minimum_cost']+len(expand(p,library))
        records.append({'tokens':p,'expanded':expand(p,library),'status':'executed','cap':cap,'cost':cost,'result':r})
        if cost is not None and not r['budget_exhausted']:fits.append(records[-1])
    best=min((f['cost'] for f in fits),default=None);low=[f for f in fits if f['cost']==best]
    preds=[];states=[];rivals=[]
    for i,x in enumerate(inputs):
        obs={y for a,y in train if a==x};v={f['result']['predictions'][i] for f in low}
        rivals.append(len({f['result']['predictions'][i] for f in fits}))
        if len(obs)>1:y,s=None,'conflicting_observations'
        elif len(obs)==1:y,s=next(iter(obs)),'observed'
        elif len(v)==1 and None not in v:y,s=next(iter(v)),'conditional_minimum_cost'
        else:y,s=None,'disputed' if low else 'no_fitting_program'
        preds.append(y);states.append(s)
    return {'predictions':preds,'states':states,'rival_counts':rivals,'minimum_cost':best,'records':records,
            'work':w.record(),'selected':selected,'prefix_bank_size':len(bank),'complete_prefix_scan':len(records)==len(bank),
            'authorization':False,'claim':'conditional finite relational proposals after executable prefixes; unsearched alternatives remain possible'}

"""Generate new structural experiments without possessing their outcomes.

The host must decide which proposed inputs are valid and supply independently
measured labels. Proposed examples and hypotheses are never observations.
"""
from collections import Counter
from itertools import zip_longest
from .structural import data, discover, cost_value, tree_depth, checked
from .exploration import digest


def mutations(x,symbols,depth=0):
    if type(x) is int:
        for v in (-x,x+1,x-1,0,2*x):
            if v!=x:yield v
    elif type(x) is str:
        for v in symbols:
            if v!=x:yield v
    elif depth<8:
        # Change elements as well as cardinality and order. Recursively
        # perturb earlier observations rather than consulting any oracle.
        for i,v in enumerate(x):
            for a in mutations(v,symbols,depth+1):yield x[:i]+(a,)+x[i+1:]
        if x:
            yield x[:-1];yield x[1:];yield x[::-1];yield x+(x[0],);yield ()
            if len(x)>1:yield (x[-1],)+x[1:-1]+(x[0],)


def generate(inputs,*,limit=32,exclude=()):
    if type(limit) is not int or not 1<=limit<=64:raise ValueError('probe limit')
    xs=[data(x) for x in inputs]
    if not 3<=len(xs)<=32 or len(set(xs))!=len(xs):raise ValueError('distinct probe observations required')
    if len(exclude)>128:raise ValueError('probe exclusion limit')
    blocked=set(xs)|{data(x) for x in exclude}
    def atoms(x):
        if type(x) is tuple:
            for v in x:yield from atoms(v)
        else:yield x
    symbols=sorted({v for x in xs for v in atoms(x) if type(v) is str})[:8]
    streams=[iter(mutations(x,symbols)) for x in xs]
    # Recombine observed sequences as an additional structural intervention.
    def joins():
        for i,x in enumerate(xs):
            y=xs[(i+1)%len(xs)]
            if type(x) is tuple and type(y) is tuple:
                yield x+y;yield y+x
    streams.append(iter(joins()));out=[];attempts=0
    while streams and len(out)<limit and attempts<2048:
        more=[]
        for stream in streams:
            if len(out)>=limit or attempts>=2048:break
            try:v=next(stream);more.append(stream);attempts+=1
            except StopIteration:continue
            v=checked(v)
            if v is not None and v not in blocked:blocked.add(v);out.append(v)
        streams=more
    return out,attempts


def propose(train,library,*,exclude=(),limit=32,requests=2,budget=6000,stages=1,width=16,decomposition_depth=1,reuse=True):
    if not 3<=len(train)<=32:raise ValueError('probe observation count')
    for v,lo,hi in ((requests,1,8),(budget,64,30000),(stages,1,4),(width,4,48),(decomposition_depth,0,3)):
        if type(v) is not int or not lo<=v<=hi:raise ValueError('probe search limits')
    if type(reuse) is not bool:raise ValueError('probe reuse policy')
    rows={data(x):data(y) for x,y in train}
    if len(rows)!=len(train):raise ValueError('duplicate probe training input')
    hypothetical,attempts=generate(list(rows),limit=limit,exclude=exclude)
    xs=list(rows)+hypothetical;known=dict(enumerate(rows.values()))
    candidates,stats=discover(xs,known,library,budget=budget,stages=stages,reuse=reuse,width=width,decomposition_depth=decomposition_depth)
    # Partition exact fitting hypotheses by the predictions of each requested
    # experiment. Greedy discrimination is a finite heuristic, not calibrated
    # utility or a guarantee that a proposed input is valid for the real world.
    available=list(range(len(rows),len(xs)));selected=[];partition=[() for _ in candidates]
    def gain(i):
        groups=Counter(partition);joint=Counter((g,s[i]) for g,(_,s) in zip(partition,candidates))
        return sum(v*v for v in groups.values())-sum(v*v for v in joint.values())
    def novelty(i):
        return min(abs(cost_value(xs[i])-cost_value(x))+abs(tree_depth(xs[i])-tree_depth(x)) for x in rows)
    for _ in range(min(requests,len(available))):
        i=max(available,key=lambda j:(gain(j),novelty(j)))
        votes=Counter(s[i] for _,s in candidates)
        selected.append({'input':xs[i],'disagreement_gain':gain(i),'novelty':novelty(i),'hypothetical_predictions':[{'value':v,'hypotheses':n} for v,n in sorted(votes.items(),key=lambda r:(-r[1],repr(r[0])))[:16]],'distinct_predictions':len(votes),'observed':False})
        partition=[g+(s[i],) for g,(_,s) in zip(partition,candidates)];available.remove(i)
    return {'kind':'request_measurements' if candidates else 'request_measurements_or_expand_search','requests':selected,'generated_inputs':hypothetical,'generation_attempts':attempts,'exact_fitting_hypotheses':len(candidates),'candidate_digest':digest([t for t,_ in candidates]),'search':stats,'promoted':False,'claim':'hypothetical inputs and candidate predictions only; no actual observations or independent evidence acquired'}

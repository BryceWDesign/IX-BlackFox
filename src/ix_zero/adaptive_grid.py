"""Budget-sharing strategy selection for grid induction using demonstrations only.

This controller learns an episode-local preference from leave-one-out trials.
It never sees final labels. Candidate counts are not equivalent FLOPs across
solver grammars; timing and realized counts must be reported separately.
"""
from .grid_portfolio import SOLVERS
from .exploration import grid, freeze


def solve(train, inputs, *, budget=30000):
    if type(budget) is not int or budget<1 or not 2<=len(train)<=10 or not 1<=len(inputs)<=30:
        raise ValueError('invalid portfolio grant or examples')
    train=[(grid(freeze(x)),grid(freeze(y))) for x,y in train];inputs=[grid(freeze(x)) for x in inputs]
    remaining=budget;trace=[];scores={name:{'correct':0,'wrong':0,'abstain':0} for name in SOLVERS}
    # Reserve half of the total grant for full-fit candidates. Equal caps in
    # validation make the comparison interpretable, but not equal wall time.
    calls=len(train)*len(SOLVERS);validation_cap=min(20000,budget//(2*calls))
    if validation_cap<1:return {'predictions':[None]*len(inputs),'attempted':0,'reason':'insufficient_grant_for_strategy_validation','selected':[],'trace':[],'budget':budget}
    for i,(x,y) in enumerate(train):
        for name,solver in SOLVERS.items():
            r=solver(train[:i]+train[i+1:],[x],budget=validation_cap);used=r['attempted'];p=r['predictions'][0]
            if not 0<=used<=validation_cap:raise RuntimeError('solver exceeded grant')
            remaining-=used;kind='abstain' if p is None else 'correct' if p==y else 'wrong';scores[name][kind]+=1
            trace.append({'phase':'validation','held_example':i,'method':name,'cap':validation_cap,'attempted':used,'outcome':kind})
    # An incorrect validation prediction disqualifies the strategy from this
    # conservative episode; an all-abstain strategy has no positive evidence.
    eligible=[k for k,s in scores.items() if s['wrong']==0 and s['correct']>0]
    selected=[k for k in eligible if scores[k]['correct']==max(scores[n]['correct'] for n in eligible)]
    fits={}
    for i,k in enumerate(selected):
        cap=min(20000,remaining//(len(selected)-i))
        if cap<1:break
        r=SOLVERS[k](train,inputs,budget=cap);used=r['attempted']
        if not 0<=used<=cap:raise RuntimeError('solver exceeded grant')
        remaining-=used;fits[k]=r['predictions'];trace.append({'phase':'full_fit','method':k,'cap':cap,'attempted':used})
    predictions=[]
    for i in range(len(inputs)):
        values={fits[k][i] for k in fits}
        predictions.append(next(iter(values)) if len(values)==1 and len(fits)==len(selected) else None)
    return {'predictions':predictions,'attempted':budget-remaining,'budget':budget,'selected':selected,'fold_scores':scores,'trace':trace,'reason':'validated_method_agreement_required' if selected else 'no_method_with_positive_error_free_validation','claim':'training-only strategy selection; no assurance of correctness on unfamiliar inputs'}

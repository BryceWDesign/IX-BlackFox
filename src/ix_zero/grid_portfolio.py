"""Select grid representation using training-only leave-one-out evidence.

No final output labels, task IDs, or task-shaped new primitives. Candidate
counts have different meanings across the three solvers; a common cap is not
matched wall-clock compute. Ties must agree on prediction.
"""
from .arc_eval import solve as pixel
from .object_induction import solve as objects
from .grid_relational import infer as relational
from .exploration import grid, freeze

SOLVERS={'pixel':pixel,'objects':objects,'relational':relational}


def solve(train,inputs,*,budget=5000):
    if type(budget) is not int or not 1<=budget<=20000 or not 2<=len(train)<=10 or not 1<=len(inputs)<=30:raise ValueError('portfolio bounds')
    train=[(grid(freeze(x)),grid(freeze(y))) for x,y in train];inputs=[grid(freeze(x)) for x in inputs]
    scores={};folds={};attempted=0
    for name,solver in SOLVERS.items():
        folds[name]=[]
        for i,(x,y) in enumerate(train):
            r=solver(train[:i]+train[i+1:],[x],budget=budget);p=r['predictions'][0];attempted+=r['attempted']
            folds[name].append({'correct':p==y,'abstained':p is None,'attempted':r['attempted']})
        scores[name]=sum(f['correct'] for f in folds[name])
    chosen=[k for k in SOLVERS if scores[k]==max(scores.values())]
    # Retain competing strategies; disagreement is visible, not hidden by
    # choosing an arbitrary model that happened to fit the training examples.
    fits={name:SOLVERS[name](train,inputs,budget=budget) for name in chosen}
    attempted+=sum(r['attempted'] for r in fits.values())
    predictions=[]
    for i in range(len(inputs)):
        vals={r['predictions'][i] for r in fits.values()};predictions.append(next(iter(vals)) if len(vals)==1 and max(scores.values())>0 else None)
    return {'predictions':predictions,'selected':chosen,'fold_scores':scores,'folds':folds,'fits':fits,'attempted':attempted,'per_call_cap':budget,'claim':'training-fold strategy selection in existing authored representations; not independent generality'}

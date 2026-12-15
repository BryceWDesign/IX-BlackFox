"""Objective-first investigation over an acquired finite world model.

Offered alternatives are proposals, not the action alphabet. Hard constraints
remain binding. Neither an objective nor a model prediction authorizes effects.
"""
from collections import deque
from .adaptive import digest
from .predictive_grounding import GroundedModel
from .semantic_bridge import contingent_plan
from .structural import data


def integer(value, low, high, name):
    if type(value) is not int or not low <= value <= high:
        raise ValueError('invalid '+name+' grant')
    return value


def objective(model, request):
    """Evaluate all supplied options, then construct a policy beyond that menu.

    No goal inference from an English task description; the goal must be grounded
    or clarified. Plans are checked on all model states consistent with the
    supplied start observation. Model validity is checked by the caller.
    """
    grant=request['grant']; horizon=integer(grant['horizon'],0,32,'horizon')
    budget=integer(grant['work'],1,10_000_000,'work'); used=0
    start=data(request['observation']); goal=data(request['goal_observation'])
    options=request.get('choices',{})
    if not isinstance(options,dict) or len(options)>32:raise ValueError('choice inventory')
    for label, actions in options.items():
        if type(label) is not str or not label or len(label)>80 or not isinstance(actions,(list,tuple)) or len(actions)>32 or any(type(a) is not str or len(a)>80 for a in actions):
            raise ValueError('invalid offered option')
    hard=request.get('forbidden_actions',[]); banned=request.get('forbidden_observations',[])
    if not isinstance(hard,(list,tuple)) or len(hard)>256 or any(type(a) is not str for a in hard) or not set(hard)<=set(model.actions):raise ValueError('invalid hard action exclusions')
    if not isinstance(banned,(list,tuple)) or len(banned)>256:raise ValueError('invalid hard observation exclusions')
    banned=set(map(data,banned)); hard=set(hard)
    starts=tuple(i for i,y in enumerate(model.outputs) if y==start)
    goals=tuple(i for i,y in enumerate(model.outputs) if y==goal and y not in banned)
    result={'status':'unresolved','model':digest(model.record()),'options':{},'selected':None,
            'policy':None,'actions':None,'world_verified':False,'executed':False,'work':0}
    def finish(status,**fields):
        result.update(status=status,work=used,**fields);return result
    if not starts:return finish('unmodeled_start',next='acquire_start_evidence')
    if start in banned:return finish('hard_constraint_conflict',next='clarify_or_review_constraints')
    if goal in banned:return finish('hard_constraint_conflict',next='clarify_or_review_constraints')
    if not goals:return finish('unmodeled_goal',next='acquire_goal_evidence')
    indices={a:i for i,a in enumerate(model.actions)}; valid=[]
    for label, actions in sorted(options.items()):
        if any(a not in indices for a in actions):
            result['options'][label]='unknown_action';continue
        if any(a in hard for a in actions):
            result['options'][label]='hard_action_conflict';continue
        if len(actions)>horizon:
            result['options'][label]='outside_horizon';continue
        # Charge all simulated transitions; do not assert failure if a grant
        # cannot cover evaluation of the offered option.
        required=len(starts)*len(actions)
        if used+required>budget:
            result['options'][label]='unevaluated_budget';continue
        used+=required; traces=[model.trace(actions,start=s) for s in starts]
        if any(y in banned for trace in traces for y in trace):
            result['options'][label]='hard_observation_conflict';continue
        if not all(trace[-1]==goal for trace in traces):
            result['options'][label]='goal_not_guaranteed';continue
        result['options'][label]='model_valid';valid.append((len(actions),label,tuple(actions)))
    best=min(valid) if valid else None
    # A prohibited intermediate observation is an absorbing failure state.
    # This uses the existing contingent planner; it cannot plan out of a
    # prohibited state to make a prohibited path appear successful.
    allowed=tuple(a for a in model.actions if a not in hard)
    restricted=model
    overhead=len(model.outputs)*len(allowed) if hard or banned else 0
    plan=None
    if overhead<=budget-used:
        used+=overhead
        if hard or banned:
            sink=len(model.outputs); sink_output=next(('initiative-forbidden',i) for i in range(sink+1) if ('initiative-forbidden',i) not in model.outputs)
            transitions=tuple(tuple(sink if model.outputs[s] in banned or model.outputs[model.transitions[s][indices[a]]] in banned else model.transitions[s][indices[a]] for a in allowed) for s in range(sink))+(tuple(sink for _ in allowed),)
            restricted=GroundedModel(allowed,(),(),model.outputs+(sink_output,),transitions,model.initial)
        available=budget-used
        if available>0:
            plan=contingent_plan(restricted,starts,goals,horizon=horizon if best is None else min(horizon,best[0]),work=available)
            used+=plan['work']
    # "Rejected" means that every offered sequence was ruled out within the
    # declared horizon and known constraints, not that unknown actions have
    # been proven impossible in the real world.
    unusable=bool(options) and not valid and 'unevaluated_budget' not in result['options'].values()
    rejected=unusable and 'unknown_action' not in result['options'].values()
    # A previously verified offered sequence is usable even if searching for
    # a superior plan runs out of work. Report the unresolved optimization.
    if best is not None and (plan is None or plan['policy'] is None or best[0]<=plan['horizon']):
        return finish('offered_plan',selected=best[1],actions=best[2],search_status='budget' if plan is None else plan['status'],all_offered_rejected=False)
    if plan is not None and plan['policy'] is not None:
        return finish('constructed_alternative',selected='outside_offered_menu',policy=plan['policy'],horizon=plan['horizon'],all_offered_rejected=rejected,all_offered_unusable=unusable,search_status=plan['status'])
    return finish('search_budget' if plan is None or plan['status']=='budget' or 'unevaluated_budget' in result['options'].values() else 'no_model_plan_within_horizon',all_offered_rejected=rejected,all_offered_unusable=unusable,next='investigate_alternatives_or_request_more_resources')


def monitor_probe(model, audit_inputs, counts, *, horizon, work):
    """Select a reachable transition with low previous monitoring coverage.

    Use shortest accessible representatives, not hidden state IDs from an
    environment. No sealed audit input or prefix may be reused. The search
    budget is counted in model transition examinations.
    """
    q=deque([(model.initial,())]); reached={model.initial}; candidates=[];used=0
    while q:
        s,p=q.popleft()
        if len(p)>=horizon:continue
        for j,a in enumerate(model.actions):
            if used>=work:return (min(candidates)[-1] if candidates else None),used
            used+=1;w=p+(a,)
            if w in audit_inputs:continue
            t=model.transitions[s][j]
            candidates.append((counts.get((s,a),0),len(w),w))
            if t not in reached:
                reached.add(t);q.append((t,w))
    return (min(candidates)[-1] if candidates else None),used

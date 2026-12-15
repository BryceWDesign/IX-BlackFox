"""Counterfactual route search over explicit assumptions and hard constraints.

Enumerate alternative finite paths and identify the minimum set of soft
assumptions that would have to be relaxed. No hard exclusion is relaxed.
The graph is supplied by the authorized environment, not discovered here.
"""
from collections import deque
from .exploration import freeze


def analyze(start,goal,edges,assumed=(),forbidden=(),*,state_budget=20000):
    if len(edges)>10000 or type(state_budget) is not int or not 1<=state_budget<=20000:raise ValueError('route budget')
    start,goal=freeze(start),freeze(goal);soft=set(map(freeze,assumed));hard=set(map(freeze,forbidden))
    if len(soft)>12:raise ValueError('assumption budget')
    graph={}
    for a,action,b in edges:
        a,action,b=map(freeze,(a,action,b))
        if action not in hard:graph.setdefault(a,[]).append((action,b))
    initial=(start,frozenset());q=deque([initial]);parent={initial:None};depth={initial:0};goals=[];exhausted=False
    while q:
        node,relaxed=q.popleft();current=(node,relaxed)
        if node==goal:goals.append(current);continue
        for action,nxt in graph.get(node,[]):
            changes=relaxed|({action} if action in soft else set());candidate=(nxt,frozenset(changes))
            if candidate in parent:continue
            if len(parent)>=state_budget:exhausted=True;break
            parent[candidate]=(current,action);depth[candidate]=depth[current]+1;q.append(candidate)
        if exhausted:break
    def path(g):
        steps=[];c=g
        while parent[c] is not None:
            prev,a=parent[c];steps.append((prev[0],a,c[0]));c=prev
        return list(reversed(steps))
    # Retain subset-minimal alternatives and meaningful shorter routes.
    front=[]
    for g in goals:
        if any(h[1]<=g[1] and depth[h]<=depth[g] and (h[1]!=g[1] or depth[h]<depth[g]) for h in goals):continue
        front.append({'relax_assumptions':sorted(g[1],key=repr),'steps':depth[g],'path':path(g)})
    front.sort(key=lambda x:(len(x['relax_assumptions']),x['steps'],repr(x['path'])))
    return {'status':'budget' if exhausted else 'proposal' if front else 'unreachable_under_hard_constraints','alternatives':front[:32],'minimum_relaxations':None if exhausted or not front else len(front[0]['relax_assumptions']),'states':len(parent),'complete_search':not exhausted,'hard_constraints_preserved':True,'requires_assumption_review':bool(front and front[0]['relax_assumptions']),'claim':'finite graph counterfactual, not real-world authorization or execution'}

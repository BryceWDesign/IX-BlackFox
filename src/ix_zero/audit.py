"""Multi-observer evidence protocol. Majority is an assumption, not a truth
oracle. The host must establish actual source independence. Each observation
is retained, including disagreements. No candidate-selected ground truth.
"""
from collections import Counter
from .exploration import freeze, Measurements


def declared_disjoint(sources, provenance, minimum=2):
    """Check declared root identities, not whether declarations are truthful.

    Distinct names, digests, or agreeing labels cannot establish independence.
    Shared declared upstream roots make this audit ineligible for promotion.
    """
    if not isinstance(provenance,dict) or set(provenance)!=set(sources) or len(sources)<minimum:return False
    sets=[]
    for source in sorted(sources):
        roots=provenance[source]
        if not isinstance(roots,(list,tuple)) or not 1<=len(roots)<=32 or any(not isinstance(v,str) or not v or v!=v.strip() or len(v)>160 for v in roots):return False
        sets.append(set(roots))
    return all(not x&y for i,x in enumerate(sets) for y in sets[i+1:])


class AuditConsensus:
    def __init__(self,sources,*,minimum=3,policy="majority",provenance=None):
        if not isinstance(sources,dict) or not 3<=len(sources)<=7 or type(minimum) is not int or not 3<=minimum<=len(sources):raise ValueError('three or more named sources required')
        if any(not isinstance(k,str) or not k.strip() or len(k)>80 for k in sources):raise ValueError('invalid source identity')
        if policy not in ("majority","unanimous","independent_unanimous"):raise ValueError("unknown audit policy")
        self.policy=policy
        self.provenance=provenance
        self.declared_independent=declared_disjoint(sources,provenance,minimum)
        self.sources={k:Measurements(v) for k,v in sorted(sources.items())}
        sets=[set(v.inputs) for v in self.sources.values()]
        if any(s!=sets[0] for s in sets):raise ValueError('source input scopes differ')
        self.inputs=next(iter(self.sources.values())).inputs;self.minimum=minimum;self.log=[];self.asked=[]

    def observe(self,x):
        if self.policy=="independent_unanimous" and not self.declared_independent:
            self.log.append({'input':x,'votes':{},'agreement':0,'accepted':False,'declared_disjoint':False,'actual_independence_verified':False})
            raise AuditConflict('independent evidence provenance insufficient')
        votes={k:v.observe(x) for k,v in self.sources.items()};self.asked.append(x);counts=Counter(votes.values());y,n=counts.most_common(1)[0]
        ok=(n==len(votes) if self.policy in ("unanimous","independent_unanimous") else n>len(votes)/2) and len(votes)>=self.minimum
        self.log.append({'input':x,'votes':votes,'agreement':n,'accepted':ok})
        if self.policy=="independent_unanimous":self.log[-1].update(declared_disjoint=True,actual_independence_verified=False)
        if not ok:raise AuditConflict('no majority evidence')
        return y


class AuditConflict(ValueError):pass

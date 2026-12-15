"""Finite evidence-driven organization and perspective reconciliation.

The host grants opaque tasks, finite probes and source declarations. Workers are
logical components of a constraint problem, not autonomous processes. No external
inference, network access, background execution, or authority changes.
"""
from collections import Counter
from copy import deepcopy
from dataclasses import dataclass, asdict
from fractions import Fraction
from itertools import product
import random

from .cognitive_v9 import Source, identity
from .embodiment_v9 import factor_catalog, EmbodimentInquiry

POLICIES = ('random', 'fixed', 'central', 'adaptive')
MODES = ('global', 'fixed', 'adaptive')

@dataclass(frozen=True, order=True)
class Probe:
    # One task: direct bit. Two tasks: observed XOR, not assumed shared law.
    source: str
    tasks: tuple
    point: int

@dataclass(frozen=True)
class Receipt:
    sequence: int
    probe: Probe
    group: str
    calibrated: bool
    value: int | None
    denied: bool
    origin: str | None
    previous: str
    digest: str

class Limit(Exception):
    pass

class OrganizedInquiry:
    def __init__(self, tasks, shape, sources, legal, *, budget, policy='adaptive', mode='adaptive', seed=0, work_limit=2_000_000):
        self.tasks=tuple(tasks); self.shape=tuple(shape); self.sources=tuple(sources)
        if not 1<=len(self.tasks)<=5 or len(set(self.tasks))!=len(self.tasks) or any(type(t) is not str or not 1<=len(t)<=64 for t in self.tasks):
            raise ValueError('invalid task inventory')
        if self.shape not in ((2,2),(2,3),(3,2)):
            raise ValueError('supported shapes: 2x2, 2x3, 3x2')
        if not 1<=len(self.sources)<=8 or any(type(s) is not Source for s in self.sources) or len({s.name for s in self.sources})!=len(self.sources):
            raise ValueError('invalid sources')
        if any(a.group==b.group and a.calibrated!=b.calibrated for a,b in product(self.sources,repeat=2)):
            raise ValueError('inconsistent group calibration')
        if type(budget) is not int or not 1<=budget<=128 or type(work_limit) is not int or not 1<=work_limit<=20_000_000 or policy not in POLICIES or mode not in MODES:
            raise ValueError('invalid grant')
        self.source={s.name:s for s in self.sources}; self.size=self.shape[0]*self.shape[1]
        self.legal=tuple(sorted(set(legal)))
        if not self.legal or len(self.legal)>512 or any(not self._valid(p) for p in self.legal):raise ValueError('invalid probe grant')
        self.catalog=factor_catalog(*self.shape); self.budget=budget; self.policy=policy; self.mode=mode; self.rng=random.Random(seed)
        self.work_limit=work_limit; self.work=Counter(); self.receipts=[]; self.decisions=[]; self.transitions=[]; self._solution=None; self._pending=None
        self.credit={t:[] for t in self.tasks}; self.service=Counter(); self._last_components=None; self.stop_reason=None

    def _valid(self,p):
        return (type(p) is Probe and p.source in self.source and type(p.point) is int and 0<=p.point<self.size and type(p.tasks) is tuple and 1<=len(p.tasks)<=2 and all(t in self.tasks for t in p.tasks) and tuple(sorted(set(p.tasks)))==p.tasks)

    def _charge(self, key, n=1):
        if sum(self.work.values())+n>self.work_limit:raise Limit('work grant exhausted')
        self.work[key]+=n

    def observe(self,p,value=None,*,denied=False,origin=None):
        if p not in self.legal or len(self.receipts)>=self.budget or type(denied) is not bool or (self._pending is not None and p!=self._pending[0]):raise ValueError('outside measurement grant or outstanding probe')
        if denied and value is not None or not denied and (type(value) is not int or value not in (0,1)):raise ValueError('invalid observation')
        if origin is not None and (type(origin) is not str or len(origin)!=64 or any(c not in '0123456789abcdef' for c in origin)):raise ValueError('invalid origin reference')
        s=self.source[p.source]
        data=dict(sequence=len(self.receipts),probe=p,group=s.group,calibrated=s.calibrated,value=value,denied=denied,origin=origin,previous=self.receipts[-1].digest if self.receipts else '0'*64)
        r=Receipt(**data,digest=identity({**data,'probe':asdict(p)}));self.receipts.append(r); self._solution=None
        if self._pending is not None:
            _,before=self._pending;self._pending=None
            sol=self.solve(); after=sol['count'] if sol['status']=='complete' else None
            # Exact global model count, not a probability of truth. Only measured
            # elimination can influence later allocation; denial earns no gain.
            gain=Fraction(before-after,before) if before and after is not None and not denied and s.calibrated else Fraction(0)
            for t in p.tasks:self.credit[t].append(gain); self.service[t]+=1
            self.decisions[-1].update(after=after,gain=str(gain),receipt=r.digest)
        return r

    def _solve(self, receipts, mode):
        # Evidence constraints are idempotent. Duplicated reports do not gain
        # weight. Keep all raw receipts, even if constraints are redundant.
        constraints=sorted({(r.probe.tasks,r.probe.point,r.value) for r in receipts if r.calibrated and not r.denied})
        unary={t:[] for t in self.tasks}; pairs={}
        for ts,x,y in constraints:
            if len(ts)==1:unary[ts[0]].append((x,y))
            else:pairs.setdefault(ts,[]).append((x,y))
        domains={}
        for t in self.tasks:
            self._charge('unary_checks',len(self.catalog)*len(unary[t]))
            domains[t]=tuple(i for i,v in enumerate(self.catalog) if all(v[x]==y for x,y in unary[t]))
        if any(not v for v in domains.values()):return dict(status='refuted',count=0,components=(),assignments=(),edges=(),redundant=())
        graph={t:set() for t in self.tasks}; compatible={}; redundant=[]
        for (a,b),rows in sorted(pairs.items()):
            # Relation is removable from the *solver graph* only if entailed
            # by all unary-compatible combinations. Never remove evidence.
            self._charge('relation_checks',len(domains[a])*len(domains[b])*len(rows))
            allowed=frozenset((i,j) for i,j in product(domains[a],domains[b]) if all(self.catalog[i][x]^self.catalog[j][x]==y for x,y in rows))
            if not allowed:return dict(status='refuted',count=0,components=(),assignments=(),edges=(),redundant=())
            if len(allowed)==len(domains[a])*len(domains[b]):redundant.append((a,b));continue
            compatible[a,b]=allowed;graph[a].add(b);graph[b].add(a)
        edges=tuple(sorted(compatible))
        if mode=='global':components=(tuple(sorted(self.tasks)),)
        else:
            if mode=='fixed':
                # Preset groups are merged when live constraints cross them.
                # They cannot discard cross-worker constraints.
                for a,b in zip(self.tasks[::2],self.tasks[1::2]):graph[a].add(b);graph[b].add(a)
            unseen=set(self.tasks);groups=[]
            while unseen:
                stack=[min(unseen)];found=set()
                while stack:
                    a=stack.pop()
                    if a in found:continue
                    found.add(a);stack.extend(sorted(graph[a]-found))
                unseen-=found;groups.append(tuple(sorted(found)))
            components=tuple(sorted(groups))
        assignments=[];total=1
        for group in components:
            order=sorted(group,key=lambda t:(len(domains[t]),t));selected={};rows=[]
            def search(k):
                if k==len(order):
                    self._charge('materialized_assignments');rows.append(tuple(selected[t] for t in group));return
                t=order[k]
                for i in domains[t]:
                    self._charge('branch_checks');ok=True
                    for u,j in selected.items():
                        key=tuple(sorted((t,u)))
                        if key in compatible:
                            self._charge('constraint_checks');ok=(i,j) in compatible[key] if t<u else (j,i) in compatible[key]
                            if not ok:break
                    if ok:
                        selected[t]=i;search(k+1);del selected[t]
            search(0)
            if not rows:return dict(status='refuted',count=0,components=(),assignments=(),edges=edges,redundant=tuple(redundant))
            assignments.append(tuple(rows));total*=len(rows)
        return dict(status='complete',count=total,components=components,assignments=tuple(assignments),edges=edges,redundant=tuple(redundant))

    def solve(self):
        if self._solution is None:
            try:self._solution=self._solve(self.receipts,self.mode)
            except Limit:self._solution=dict(status='work_exhausted',count=None,components=(),assignments=(),edges=(),redundant=())
            sol=self._solution
            if sol['status']=='complete' and sol['components']!=self._last_components:
                self.transitions.append(dict(after_receipts=len(self.receipts),previous=self._last_components,components=sol['components'],edges=sol['edges'],redundant=sol['redundant']))
                self._last_components=sol['components']
        return self._solution.copy()

    def _counts(self,sol,tasks,point,kind):
        # Independent exact components combine by parity convolution. No
        # independence of sensors or statistical truth assumption is implied.
        if sol['status']!='complete':return None
        zeros,ones=1,0
        for group,rows in zip(sol['components'],sol['assignments']):
            idx=[group.index(t) for t in tasks if t in group]
            if not idx:z,o=len(rows),0
            else:
                self._charge(kind,len(rows)*len(idx));o=sum(sum(self.catalog[r[i]][point] for i in idx)%2 for r in rows);z=len(rows)-o
            zeros,ones=zeros*z+ones*o,zeros*o+ones*z
        return zeros,ones

    def forecast(self,tasks,point):
        tasks=tuple(tasks)
        if len(tasks) not in (1,2) or tuple(sorted(set(tasks)))!=tasks or not set(tasks)<=set(self.tasks) or type(point) is not int or not 0<=point<self.size:raise ValueError('outside forecast scope')
        return self._forecast(self.solve(),tasks,point)

    def _forecast(self,sol,tasks,point):
        out=dict(value=None,authorization=False,counts=None,status=sol['status'])
        if sol['status']!='complete':return out
        try:counts=self._counts(sol,tasks,point,'forecast_checks')
        except Limit:return dict(out,status='work_exhausted')
        return dict(out,counts=counts,value=(int(counts[0]==0) if 0 in counts else None),status='conditional_agreement' if 0 in counts else 'disputed')

    def perspective(self,source_names,tasks,point):
        """Source-local knowledge, then union with provenance (never a vote)."""
        names=set(source_names);tasks=tuple(tasks)
        if not names or not names<=set(self.source) or len(tasks) not in (1,2) or tuple(sorted(set(tasks)))!=tasks or not set(tasks)<=set(self.tasks) or type(point) is not int or not 0<=point<self.size:raise ValueError('invalid perspective')
        rows=[r for r in self.receipts if r.probe.source in names]
        try:sol=self._solve(rows,'adaptive')
        except Limit:return dict(value=None,authorization=False,counts=None,status='work_exhausted',evidence=tuple(r.digest for r in rows))
        return dict(self._forecast(sol,tasks,point),evidence=tuple(r.digest for r in rows))

    def choose(self):
        if self._pending is not None:raise ValueError('outstanding measurement')
        if len(self.receipts)>=self.budget:self.stop_reason='measurement_grant_exhausted';return None
        sol=self.solve()
        if sol['status']!='complete':self.stop_reason=sol['status'];return None
        seen={r.probe for r in self.receipts}; known={(r.probe.tasks,r.probe.point) for r in self.receipts if r.calibrated and not r.denied}
        options=[p for p in self.legal if p not in seen and self.source[p.source].calibrated and (p.tasks,p.point) not in known]
        if not options:self.stop_reason='no_eligible_measurements';return None
        proposals=[]
        if self.policy=='random':p=self.rng.choice(options)
        else:
            try:
                def rank(q):
                    z,o=self._counts(sol,q.tasks,q.point,'planning_checks')
                    self._charge('probe_rankings')
                    return Fraction(2*z*o,sol['count']**2)
                # Workers independently score their own probe subsets. A
                # cross-component probe can be considered by multiple workers;
                # duplicated projection effort and coordination are charged.
                if self.policy=='central':
                    scores={q:rank(q) for q in options};p=min(options,key=lambda q:(-scores[q],q))
                else:
                    groups=sol['components'] if self.policy=='adaptive' else tuple(tuple(self.tasks[i:i+2]) for i in range(0,len(self.tasks),2))
                    for group in groups:
                        local=[q for q in options if set(q.tasks)&set(group)]
                        self._charge('assignment_checks',len(options))
                        if not local:continue
                        scores={q:rank(q) for q in local}
                        q=min(local,key=lambda q:(-scores[q],q)); attempts=sum(self.service[t] for t in group)
                        history=[g for t in group for g in self.credit[t]];avg=sum(history,Fraction(0))/max(1,len(history))
                        priority=scores[q]*(1+avg)/(1+Fraction(attempts,len(group))) if self.policy=='adaptive' else -Fraction(attempts,len(group))
                        proposals.append(dict(group=group,probe=asdict(q),score=str(scores[q]),past_gain=str(avg),priority=str(priority),candidates=len(local)))
                    self._charge('coordination_checks',len(proposals))
                    winner=min(proposals,key=lambda r:(-Fraction(r['priority']),-Fraction(r['score']),r['group']))
                    p=Probe(**winner['probe'])
            except Limit:self.stop_reason='planning_work_exhausted';return None
        self._pending=(p,sol['count']);self.decisions.append(dict(probe=asdict(p),before=sol['count'],proposals=proposals,policy=self.policy))
        return p

    def export(self):
        sol=self.solve()
        return dict(receipts=[asdict(r) for r in self.receipts],decisions=deepcopy(self.decisions),transitions=deepcopy(self.transitions),work=dict(self.work),status=sol['status'],count=sol['count'],components=sol['components'],edges=sol['edges'],redundant=sol['redundant'],stop_reason=self.stop_reason)


def import_embodiment(learner, previous):
    """Import actual Stage 2 observations, not inferred roles or forecasts.

    Caller grants each unary measurement and the matching source. The original
    receipt chain is checked. Denials remain denials. This is a synchronous
    adapter, not permission delegation or new independent measurements.
    """
    if type(previous) is not EmbodimentInquiry or learner.tasks!=previous.channels or learner.shape!=(len(previous.actions),len(previous.contexts)) or learner.source.get(previous.source.name)!=previous.source:
        raise ValueError('incompatible embodiment grant')
    last='0'*64; pending=[]
    for i,r in enumerate(previous.receipts):
        d=asdict(r); digest=d.pop('digest')
        if identity(d)!=digest or r.previous!=last or r.sequence!=i:raise ValueError('invalid embodiment receipt chain')
        last=digest
        for k,t in enumerate(learner.tasks):
            p=Probe(r.source,(t,),previous.index[r.pair]); pending.append((p,None if r.denied else r.value[k],r.denied,digest))
    if learner._pending is not None or len(learner.receipts)+len(pending)>learner.budget or any(p not in learner.legal for p,_,_,_ in pending):raise ValueError('adapter outside measurement grant')
    for p,v,d,o in pending:learner.observe(p,v,denied=d,origin=o)
    return len(pending)

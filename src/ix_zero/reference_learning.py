"""Budgeted acquisition of executable explanations from authorized references.

The reference format is a bounded declarative language, not arbitrary prose or
host code. Retrieved definitions are hypotheses until checked on development
observations and a fresh registered-source audit. A reference packet contains
no authority to execute external actions.
"""
from copy import deepcopy
from itertools import product
from . import structural as st
from .adaptive import canonical, digest
from .predictive_grounding import ResourceStop

KINDS = ('brief', 'manual', 'example')
UNARY = frozenset(st.UNARY)
BINARY = frozenset(st.BINARY + ('le', 'floordiv', 'xor', 'min', 'max'))


def identity(x):
    if type(x) is not str or not 1 <= len(x) <= 80:
        raise ValueError('bounded identifier required')
    return x


def grant(x, maximum):
    if type(x) is not int or not 1 <= x <= maximum:
        raise ValueError('invalid resource grant')
    return x


def term(raw):
    """Validate an untrusted explanation and collect its actual dependencies."""
    deps = set()
    count = 0
    def visit(t, depth):
        nonlocal count
        count += 1
        if count > 128 or depth > 16 or type(t) not in (tuple, list) or not t or type(t[0]) is not str:
            raise ValueError('invalid reference expression')
        op = t[0]
        if op == 'arg' and len(t) == 1:
            return (op,)
        if op == 'const' and len(t) == 2:
            return (op, st.data(t[1]))
        if op == 'call' and len(t) == 3:
            name = identity(t[1]); deps.add(name)
            return (op, name, visit(t[2], depth + 1))
        if (op in UNARY and len(t) == 2 or op in BINARY and len(t) == 3
                or op == 'if' and len(t) == 4 or op == 'tuple' and 2 <= len(t) <= 9):
            return (op, *(visit(v, depth + 1) for v in t[1:]))
        raise ValueError('unsupported reference operator or arity')
    return visit(raw, 0), tuple(sorted(deps))


class ReferenceEpisode:
    """Discover a dependency closure, build a compact notebook, and audit it.

    Catalog entries are host-authorized IDs, topic labels, source types, and
    declared maximum byte costs. Content must match its catalog entry. Actual
    reads, including invalid or denied reads, consume the declared byte grant.
    The goal and pool are supplied by the host; the dependency investigation is
    selected by the learner. No audit labels enter selection or revision.
    """
    def __init__(self, key, target, catalog, pool, *, policy=None):
        self.key = identity(key); self.target = identity(target)
        if type(catalog) not in (tuple, list) or not 1 <= len(catalog) <= 128:
            raise ValueError('bounded authorized catalog required')
        self.catalog = {}
        for entry in catalog:
            if type(entry) is not dict or set(entry) != {'id','concept','kind','bytes'}:
                raise ValueError('invalid catalog entry')
            k = identity(entry['id']); identity(entry['concept'])
            if k in self.catalog or entry['kind'] not in KINDS:
                raise ValueError('invalid or duplicate reference')
            grant(entry['bytes'], 32000); self.catalog[k] = deepcopy(entry)
        if type(pool) not in (tuple,list) or not 6 <= len(pool) <= 128:
            raise ValueError('bounded development pool required')
        self.pool = tuple(st.data(x) for x in pool)
        if len(set(self.pool)) != len(self.pool):
            raise ValueError('duplicate development input')
        self.policy = dict(policy or {})
        if set(self.policy) - set(KINDS) or any(type(v) is not int or not 0 <= v <= 1000 for v in self.policy.values()):
            raise ValueError('invalid acquisition policy')
        self.cards = {}; self.attempted = set(); self.rows = {}; self.denied = set()
        self.audit_inputs = set(); self.rejected = set(); self.events = []
        self.bytes = 0; self.queries = 0; self.work = 0; self.scope = None
        self.candidate = None; self.promoted = None; self.status = 'investigating'; self.revision = 0

    def _rank(self, entry):
        # Integer arithmetic avoids cross-runtime floating point drift. The
        # policy is derived from prior checked source experience, not labels of
        # the current task. Default: inexpensive source first.
        return (-self.policy.get(entry['kind'], 0), entry['bytes'], entry['id'])

    def _bundles(self, concept, path=(), remaining=None):
        """Enumerate a capped coherent closure, never execute cyclic references."""
        if remaining is None:remaining=[4096]
        remaining[0]-=1
        if remaining[0]<0 or concept in path or len(path) >= 12:
            return []
        out = []
        for k, card in sorted(self.cards.items()):
            if card['concept'] != concept:
                continue
            parts = [self._bundles(d, path + (concept,),remaining) for d in card['dependencies']]
            for children in product(*parts):
                remaining[0]-=1
                if remaining[0]<0:return out
                bundle = {concept:k}; valid = True
                for child in children:
                    if any(n in bundle and bundle[n] != i for n,i in child.items()):
                        valid = False; break
                    bundle.update(child)
                if valid and len(bundle) <= 24 and bundle not in out:
                    out.append(bundle)
                if len(out) >= 64:
                    return out
        return out

    def _needed(self):
        # Start at the requested concept and walk dependencies of acquired
        # definitions only. Unread distractors never become prerequisites.
        depth = {self.target:0}; queue = [self.target]
        for concept in queue:
            for card in self.cards.values():
                if card['concept'] == concept:
                    for d in card['dependencies']:
                        if d not in depth:
                            depth[d] = depth[concept] + 1; queue.append(d)
        return depth

    def _program(self, bundle):
        return {n:{'term':self.cards[k]['term']} for n,k in sorted(bundle.items())}

    def _predict(self, bundle, x):
        library = self._program(bundle)
        return st.evaluate(library[self.target]['term'], x, library, fuel=4096)

    def _signature(self, bundle):
        return digest({'target':self.target,'program':self._program(bundle)})

    def _note(self, bundle):
        return {'target':self.target,'definitions':self._program(bundle),
                'references':{n:{'id':k,'sha256':self.cards[k]['sha256']} for n,k in sorted(bundle.items())}}

    def report(self):
        return {'key':self.key,'status':self.status,'bytes':self.bytes,'queries':self.queries,'work':self.work,
                'retrieved':sorted(self.attempted),'observations':len(self.rows),'audit_inputs':len(self.audit_inputs),
                'missing':sorted(set(self._needed())-{v['concept'] for v in self.cards.values()}),
                'notebook':self._note(self.candidate) if self.candidate else None}

    def tick(self, read, measure, *, byte_budget, queries, work):
        grant(byte_budget, 2_000_000); grant(queries, 128); grant(work, 100_000)
        if self.scope is not None or self.promoted is not None:
            raise ValueError('audit or challenge before investigation')
        b0,q0,w0 = self.bytes,self.queries,self.work
        while True:
            bundles = [b for b in self._bundles(self.target) if self._signature(b) not in self.rejected]
            fits = []
            for b in bundles:
                if self.work-w0+len(self.rows)>work:
                    self.status='work_exhausted'; return self.report()
                predictions = [self._predict(b,x) for x in self.rows]; self.work += len(predictions)
                if all(p==y for p,y in zip(predictions,self.rows.values())):
                    fits.append(b)
            # Three independent developmental inputs are a minimum; differing
            # candidate predictions select subsequent discriminating probes.
            if fits and len(self.rows)>=3:
                distinct = {self._signature(b) for b in fits}
                if len(distinct)==1:
                    self.candidate = min(fits,key=lambda b:(len(canonical(self._note(b))),digest(b)))
                    self.status='candidate'; return self.report()
            if fits and self.queries-q0 < queries:
                available=[x for x in self.pool if x not in self.rows and x not in self.denied]
                if available:
                    best=None; bestscore=-1
                    for x in available:
                        if self.work-w0+len(fits)>work:break
                        ps=[self._predict(b,x) for b in fits];self.work+=len(ps)
                        score=len(set(ps))
                        if score>bestscore:best,bestscore=x,score
                    if best is not None:
                        self.queries+=1
                        try:
                            y=st.data(measure(self.key,best));self.rows[best]=y
                            self.events.append({'event':'observation','input':best,'observed':y})
                        except (ResourceStop,ValueError,TypeError,OSError):
                            self.denied.add(best);self.events.append({'event':'measurement_denied','input':best})
                        continue
            depths=self._needed()
            eligible=[v for k,v in self.catalog.items() if k not in self.attempted and v['concept'] in depths and self.bytes-b0+v['bytes']<=byte_budget]
            if eligible:
                # Missing prerequisites before alternative definitions. On a
                # contradiction, revisit any reachable concept, not only root.
                present={c['concept'] for c in self.cards.values()}
                e=min(eligible,key=lambda v:(v['concept'] in present,depths[v['concept']],self._rank(v)))
                self._fetch(e,read)
                continue
            self.candidate=None
            self.status='ambiguous_or_incomplete' if fits else 'no_supported_explanation'
            return self.report()

    def _fetch(self,e,read):
        k=e['id'];self.attempted.add(k);self.bytes+=e['bytes']
        try:
            raw=read(k)
            if len(canonical(raw))>e['bytes'] or type(raw) is not dict or set(raw)!={'concept','expression','explanation'} or raw['concept']!=e['concept'] or type(raw['explanation']) is not str or len(raw['explanation'])>16000:
                raise ValueError('reference content mismatch')
            t,deps=term(raw['expression'])
            self.cards[k]={'concept':e['concept'],'term':t,'dependencies':deps,'sha256':digest(raw)}
            self.events.append({'event':'read','id':k,'sha256':digest(raw)})
        except (ResourceStop,ValueError,TypeError,OSError,KeyError):
            self.events.append({'event':'reference_denied_or_invalid','id':k})

    def supply(self, ids, read, *, byte_budget):
        """Explicitly supplied packet; same validation and read accounting."""
        grant(byte_budget,2_000_000)
        if self.scope is not None or self.promoted is not None or self.status!='investigating':raise ValueError('initial reference packet only')
        if type(ids) not in (list,tuple) or len(ids)>128 or len(set(ids))!=len(ids):raise ValueError('bounded packet required')
        if any(k not in self.catalog for k in ids):raise ValueError('unauthorized reference')
        start=self.bytes
        for k in ids:
            e=self.catalog[k]
            if k not in self.attempted and self.bytes-start+e['bytes']<=byte_budget:self._fetch(e,read)
        return self.report()

    def freeze(self):
        if self.status!='candidate' or self.candidate is None or self.scope is not None:
            raise ValueError('eligible explanation required')
        self.revision+=1
        self.scope={'kind':'reference_learning','key':self.key,'revision':self.revision,
                    'notebook':digest(self._note(self.candidate)),'development':digest(list(self.rows.items())),
                    'catalog':digest(self.catalog),'prior_audit':digest(sorted(self.audit_inputs,key=repr))}
        self.status='awaiting_audit';return deepcopy(self.scope)

    def audit(self, authority, receipts):
        if self.scope is None or self.candidate is None or self.scope['notebook']!=digest(self._note(self.candidate)) or self.scope['development']!=digest(list(self.rows.items())):
            raise ValueError('frozen explanation required')
        accepted=authority.verify(receipts,self.scope);inputs=set(next(iter(accepted.values())))
        if not 5<=len(inputs)<=64 or inputs&set(self.pool) or inputs&self.audit_inputs or any(set(r)!=inputs for r in accepted.values()):
            raise ValueError('fresh disjoint audit inputs required')
        checks=[(x,self._predict(self.candidate,x),[v[x] for v in accepted.values()]) for x in sorted(inputs,key=repr)]
        good=all(p is not None and all(p==y for y in votes) for _,p,votes in checks)
        self.audit_inputs.update(inputs)
        self.events.append({'event':'audit','promoted':good,'scope':deepcopy(self.scope),'checks':checks})
        if good:
            self.promoted=deepcopy(self.candidate);self.status='audited'
        else:
            self.rejected.add(self._signature(self.candidate));self.candidate=None;self.status='audit_rejected'
        self.scope=None
        return {'promoted':good,'checks':checks,'status':self.status,'actual_source_independence_verified':False}

    def predict(self,x):
        return None if self.promoted is None else self._predict(self.promoted,st.data(x))

    def challenge(self,x,y):
        x,y=st.data(x),st.data(y)
        if x in self.audit_inputs or self.promoted is None:raise ValueError('fresh challenge of current notebook required')
        p=self.predict(x)
        if p==y:return {'retained':True,'prediction':p}
        self.events.append({'event':'contradiction','input':x,'observed':y,'prediction':p,'old_notebook':self._note(self.promoted)})
        self.rejected.add(self._signature(self.promoted));self.promoted=None;self.candidate=None;self.status='reopened'
        # Old observations might be obsolete. New host-authorized references
        # require a new episode; retain audit exclusions in this episode.
        self.rows={x:y};return {'retained':False,'prediction':p,'status':self.status}


class ReferenceExperience:
    """Estimate source-format usefulness from audited *whole notebooks*.

    These are correlations, not proofs of individual source truth. A frozen
    policy is prospective; no feedback from its evaluation enters its ranking.
    """
    def __init__(self):self.studies={};self.policy=None
    def record(self, episode):
        if self.policy is not None or episode.key in self.studies or len(self.studies)>=128 or episode.status not in ('audited','audit_rejected','no_supported_explanation','ambiguous_or_incomplete'):
            raise ValueError('eligible prior completed reference episode required')
        used={episode.catalog[k]['kind'] for k in episode.attempted}
        verified={episode.catalog[k]['kind'] for k in (episode.promoted or {}).values()}
        self.studies[episode.key]={'used':sorted(used),'verified':sorted(verified)}
        return deepcopy(self.studies[episode.key])
    def freeze(self):
        if self.policy is not None or len(self.studies)<6:raise ValueError('at least six fresh completed studies required')
        # Laplace-smoothed whole-notebook association; no task or concept IDs.
        self.policy={k:1000*(1+sum(k in r['verified'] for r in self.studies.values()))//(2+sum(k in r['used'] for r in self.studies.values())) for k in KINDS}
        return {'policy':dict(self.policy),'studies':len(self.studies),'identity':digest({'studies':self.studies,'policy':self.policy})}

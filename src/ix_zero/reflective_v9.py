"""Stage 1: bounded reflective reconstruction and evidence-led judgment.

A finite-scope semantic closure of total, pointwise structural expressions.
No learned source authority, external inference, or unrestricted execution.
Equivalence is local to the declared input scope; syntax aliases are counted,
not asserted universally interchangeable. Every search layer is independent of
labels. The host controls measurement and resource grants.
"""
from collections import Counter
from dataclasses import asdict
from itertools import product
from . import structural as st
from .cognitive_v9 import Source, Receipt, Reference, identity, UNARY, BINARY

MAX_CLASSES = 12_000


class ReflectiveInquiry:
    def __init__(self, pool, sources, *, probes, depth=3, work=2_000_000):
        self.pool = tuple(dict.fromkeys(st.data(x) for x in pool))
        self.probes = tuple(dict.fromkeys(st.data(x) for x in probes))
        self.sources = tuple(sources)
        if not 2 <= len(self.pool) <= 64 or not self.probes or not set(self.probes) <= set(self.pool):
            raise ValueError('invalid finite scope')
        if type(depth) is not int or not 1 <= depth <= 4 or type(work) is not int or not 1 <= work <= 4_000_000:
            raise ValueError('invalid resource grant')
        if not 1 <= len(self.sources) <= 8 or any(type(s) is not Source for s in self.sources):
            raise ValueError('invalid sources')
        if len({s.name for s in self.sources}) != len(self.sources) or any(a.group == b.group and a.calibrated != b.calibrated for a in self.sources for b in self.sources):
            raise ValueError('ambiguous source declarations')
        self._source = {s.name:s for s in self.sources}
        self._index = {x:i for i,x in enumerate(self.pool)}
        self.depth, self.grant = depth, work
        self.work = Counter()
        self.models = {}  # full-scope signature -> canonical representative
        self.aliases = Counter()
        self.refuted = {}  # signature -> first contradicting receipt
        self.receipts = []
        self.rows = {}  # calibrated observations only
        self.conflicts = set()
        self.denied = set()
        self.level = -1
        self.truncated = False
        self.audit = None
        self.history = []
        self.frontier = []
        self.atoms = []
        self._initialize()

    def _charge(self, kind, count):
        if sum(self.work.values()) + count > self.grant:
            return False
        self.work[kind] += count
        return True

    def _add(self, signature, term):
        if None in signature:
            self.partial += 1
            return
        if signature in self.models:
            self.aliases[signature] += 1
            return
        if len(self.models) >= MAX_CLASSES:
            self.truncated = True
            return
        # Charge consistency checks, including new candidates after reconstruction.
        if not self._charge('evidence_checks', len(self.rows)):
            self.truncated = True
            return
        self.models[signature] = term
        self.aliases[signature] = 1
        self.frontier.append(signature)
        for x, r in self.rows.items():
            if signature[self._index[x]] != r.value:
                self.refuted[signature] = r.digest
                break

    def _initialize(self):
        self.partial = 0
        for term in [('arg',), *(('const',i) for i in range(-2,4)), ('const',())]:
            if not self._charge('point_evaluations', len(self.pool)):
                self.truncated = True
                return
            self._add(tuple(st.evaluate(term,x,{}) for x in self.pool),term)
            if self.truncated:
                return
        self.atoms = list(self.frontier)
        self.level = 0

    def expand(self):
        """One breadth layer, retaining every distinct total behavioral class.

        The authored grammar applies unary operators to the frontier and binary
        operators with either operand in the seed set. At level 2 it additionally
        combines level-1 views. This is program construction, not invention of
        new primitive semantics. No label-driven pruning or shortlist.
        """
        if self.truncated or self.level >= self.depth:
            return False
        previous = tuple(self.frontier)
        self.frontier = []
        self.audit = None
        def terms():
            for op,a in product(UNARY,previous):
                yield op,a,None
            for op,a,b in product(BINARY,previous,self.atoms):
                yield op,a,b
                if a != b and op not in st.COMM:
                    yield op,b,a
            if self.level == 1:
                for op,a,b in product(BINARY,previous,previous):
                    if op not in st.COMM or repr(a) <= repr(b):
                        yield op,a,b
        for op,a,b in terms():
            if not self._charge('point_evaluations',len(self.pool)):
                self.truncated = True
                break
            if b is None:
                sig = tuple(st.checked(st.operation(op,v)) for v in a)
                term = (op,self.models[a])
            else:
                sig = tuple(st.checked(st.operation(op,v,w)) for v,w in zip(a,b))
                term = (op,self.models[a],self.models[b])
            self._add(sig,term)
            if self.truncated:
                break
        if not self.truncated:
            self.level += 1
        self.history.append({'operation':'expand','level':self.level,'truncated':self.truncated,'classes':len(self.models)})
        return not self.truncated

    @property
    def viable(self):
        return tuple(s for s in self.models if s not in self.refuted)

    def observe(self, source, x, value=None, *, denied=False):
        x = st.data(x)
        if source not in self._source or x not in self.probes or len(self.receipts)>=256 or type(denied) is not bool:
            raise ValueError('outside observation grant')
        if denied and value is not None:
            raise ValueError('denial cannot carry a label')
        y = None if denied else st.data(value)
        s = self._source[source]
        # Filter before committing; budget exhaustion never becomes refutation.
        if not denied and s.calibrated and not self._charge('evidence_checks',len(self.models)):
            raise RuntimeError('observation work grant exhausted')
        prev = self.receipts[-1].digest if self.receipts else '0'*64
        payload = dict(sequence=len(self.receipts),epoch=0,source=s.name,group=s.group,calibrated=s.calibrated,x=x,value=y,phase='audit' if self.audit and x in self.audit['pending'] else 'development',status='denied' if denied else 'observed',previous=prev)
        r = Receipt(**payload,digest=identity(payload))
        self.receipts.append(r)
        self.history.append({'operation':'observe','receipt':asdict(r)})
        if denied:
            self.denied.add((source,x))
            return r
        if self.audit is not None:
            # Any observation outside the frozen audit invalidates its claim.
            a = self.audit
            if x in a['pending'] and s.calibrated:
                a['passed'] = a['passed'] and a['expected'][x] == y
                a['pending'].remove(x)
            else:
                self.audit = None
        if s.calibrated:
            if x in self.rows and self.rows[x].value != y:
                self.conflicts.add(x)
            self.rows.setdefault(x,r)
            for sig in self.models:
                if sig[self._index[x]] != y:
                    self.refuted.setdefault(sig,r.digest)
        return r

    def forecast(self,x):
        x=st.data(x)
        out={'value':None,'authorization':False,'scope':'declared finite input domain','searched_depth':self.level,'target_depth':self.depth,'source_authority_inferred':False,'audit_confirmed':bool(self.audit and self.audit['passed'] and not self.audit['pending'] and not self.conflicts)}
        if x not in self._index: return dict(out,status='outside_scope')
        if self.conflicts: return dict(out,status='conflicting_calibrated_receipts')
        if self.truncated or self.level < self.depth: return dict(out,status='unsearched')
        if not self.rows: return dict(out,status='no_calibrated_evidence')
        if not self._charge('forecast_checks',len(self.models)):
            return dict(out,status='work_exhausted')
        vals={s[self._index[x]] for s in self.viable}
        if not vals: return dict(out,status='representation_inadequate_within_grammar')
        if len(vals)>1: return dict(out,status='disputed')
        return dict(out,status='conditional_agreement',value=next(iter(vals)))

    def diagnose(self):
        """Recommend an evidence-sensitive next operation, not a causal diagnosis."""
        if self.conflicts: return {'status':'measurement_or_change_unresolved','next':'request_host_review'}
        if self.truncated: return {'status':'incomplete_search','next':'stop'}
        if self.rows and not self.viable:
            return {'status':'all_generated_classes_refuted','next':'expand' if self.level<self.depth else 'request_different_representation'}
        if self.rows and self.level<self.depth:
            return {'status':'representation_not_yet_challenged','next':'expand'}
        status='viable_classes' if self.rows else 'no_calibrated_evidence'
        seen={(r.source,r.x) for r in self.receipts}
        options=[(s.name,x) for s in self.sources if s.calibrated for x in self.probes if (s.name,x) not in seen and (s.name,x) not in self.denied]
        if not options: return {'status':'no_distinguishing_access','next':'stop','prior_status':status}
        if not self._charge('planning_checks',len(options)*len(self.models)):
            return {'status':'planning_budget_exhausted','next':'stop'}
        viable=self.viable
        best=None
        for name,x in options:
            groups=Counter(sig[self._index[x]] for sig in viable)
            split=len(viable)**2-sum(v*v for v in groups.values())
            rank=(split,int(x not in self.rows))
            if best is None or rank>best[0]: best=(rank,name,x)
        return {'status':status if best[0][0] else 'no_known_distinguishing_probe','next':'observe','source':best[1],'input':best[2],'distinguishing_pairs':best[0][0]//2}

    def freeze(self, inputs):
        inputs=tuple(dict.fromkeys(st.data(x) for x in inputs))
        if not inputs or not set(inputs)<=set(self.probes) or any(r.x in inputs for r in self.receipts):
            raise ValueError('audit inputs must be fresh and permitted')
        expected={}
        for x in inputs:
            f=self.forecast(x)
            if f['status']!='conditional_agreement': raise ValueError('cannot freeze unresolved prediction')
            expected[x]=f['value']
        self.audit={'expected':expected,'pending':set(inputs),'passed':True}
        self.history.append({'operation':'freeze','inputs':inputs})

    def report(self):
        return {'level':self.level,'depth':self.depth,'truncated':self.truncated,'classes':len(self.models),'aliases':sum(self.aliases.values()),'partial_candidates':self.partial,'viable':len(self.viable),'refuted':len(self.refuted),'work':dict(self.work),'grant':self.grant,'receipts':len(self.receipts),'audit_confirmed':bool(self.audit and self.audit['passed'] and not self.audit['pending'] and not self.conflicts),'conflicts':sorted(self.conflicts,key=repr)}

    def propose_reference(self, name):
        """Bridge to the existing v9 proposal API; never transfer authority."""
        if self.truncated or self.level != self.depth or self.conflicts or not self.audit or not self.audit['passed'] or self.audit['pending'] or len(self.viable)!=1:
            raise ValueError('confirmed fresh audit and unique finite behavior required')
        signature=self.viable[0]
        return Reference(name,self.models[signature],identity({'scope':self.pool,'receipts':[r.digest for r in self.receipts],'signature':signature}))

    def evidence(self):
        """Full finite behavioral ledger, including refuted classes and aliases."""
        return {'scope':self.pool,'probes':self.probes,'sources':[asdict(s) for s in self.sources],'report':self.report(),'history':self.history,'classes':[{'signature':s,'term':t,'aliases':self.aliases[s],'refuted_by':self.refuted.get(s)} for s,t in self.models.items()]}

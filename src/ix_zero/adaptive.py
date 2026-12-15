"""Resumable structural synthesis over observed data and authorized measurements.

The search controller constructs executable terms, not Python source. Final
measurement receipts are consumed only after the candidate has been frozen.
A trusted host registry authenticates sources and their known provenance;
this cannot prove that a registered observer is honest or independent.
"""
from collections import Counter
from copy import deepcopy
import hashlib
import hmac
import json
from itertools import product
from . import structural as st


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False).encode('utf-8')


def digest(value):
    return hashlib.sha256(canonical(value)).hexdigest()


def rows(raw):
    out = {}
    for x, y in raw:
        x, y = st.data(x), st.data(y)
        if x in out:
            raise ValueError('duplicate measurement input')
        out[x] = y
    return out


class Meter:
    """Counts candidate-input evaluations, including unsuccessful attempts."""
    def __init__(self, limit):
        if type(limit) is not int or limit < 1:
            raise ValueError('positive evaluation grant required')
        self.limit, self.used = limit, 0

    @property
    def remaining(self):
        return self.limit - self.used

    def run(self, term, xs, library):
        if len(xs) > self.remaining:
            return None
        self.used += len(xs)
        return tuple(st.evaluate(term, x, library) for x in xs)


def leaves(x):
    if type(x) is tuple:
        for v in x:
            yield from leaves(v)
    else:
        yield x


def synthesize(observed, library, meter, *, width=36, depth=4, extra=()):
    """Bottom-up expression invention using measured semantic signatures.

    The operator inventory is authored, not invented. The terms, compositions,
    and reusable abstractions are discovered from examples. Signature pruning
    is heuristic, not equivalence on unobserved inputs.
    """
    xs, ys = tuple(observed), tuple(observed.values())
    if not xs:
        return [], {'attempts': 0, 'exact': 0}
    start = meter.used
    seen, signatures, bank, hits = set(), set(), [], []
    constants = (0, 1, 2, -1, ()) + tuple(sorted({v for x in xs for v in leaves(x) if type(v) is str}))
    def emit(term):
        if term in seen or meter.remaining < len(xs):
            return
        seen.add(term)
        sig = meter.run(term, xs, library)
        if sig is None or None in sig:
            return
        if sig == ys:
            hits.append(term)
        if sig not in signatures:
            signatures.add(sig)
            bank.append((term, sig))
    arg = ('arg',)
    emit(arg)
    for c in constants:
        emit(('const', c))
    # Infer projections of common tuple structure from the inputs.
    if all(type(x) is tuple for x in xs):
        for i in range(min(map(len, xs))):
            emit(('get', arg, ('const', i)))
    for key, model in sorted(library.items()):
        if model is not None:
            emit(('call', key, arg))
    for t in extra:
        emit(t)
    atoms=list(bank)
    def effort(t):
        if t[0]=='get' and t[1]==arg and t[2][0]=='const':return 1
        return st.cost(t)
    def rank(row):
        t, sig = row
        return (-sum(a == b for a, b in zip(sig, ys)), st.cost(t), repr(t))
    for _ in range(depth):
        if meter.remaining < len(xs):
            break
        # Retain different value kinds and constants/projections even when
        # they are poor direct predictions. They may be useful operands.
        groups = {}
        for r in sorted(bank, key=rank):
            kind = ('predicate',) if all(type(v) is int and v in (0,1) for v in r[1]) else tuple(type(v).__name__ for v in r[1])
            group = groups.setdefault(kind, [])
            if len(group) < width:
                group.append(r)
        base = list(dict.fromkeys(atoms + [r for g in groups.values() for r in g]))
        ts = sorted((t for t, _ in base),key=lambda t:(effort(t),repr(t)))
        # Interleave operators so one family cannot consume the whole grant.
        unary = ((op, t) for t in ts for op in st.UNARY)
        pairs=sorted(product(ts,repeat=2),key=lambda ab:(effort(ab[0])+effort(ab[1]),max(effort(ab[0]),effort(ab[1])),repr(ab)))
        sigs=dict(base)
        def applicable(op,a,b):
            if a[0]==b[0]=='const':return False
            if op in ('add','sub','mul','mod','lt','le','floordiv','xor','min','max'):
                return all(type(v) is int for v in sigs[a]+sigs[b])
            if op in ('concat','append','zip','get'):
                return all(type(v) is tuple for v in sigs[a])
            return True
        binary = ((op, a, b) for a, b in pairs for op in st.BINARY + ('le','floordiv','xor','min','max')
                  if applicable(op,a,b) and (op not in st.COMM or repr(a) <= repr(b)))
        calls = (('call', k, t) for t in ts for k, v in sorted(library.items()) if v is not None)
        def conditionals():
            for p,ps in bank:
                if not all(type(v) is int and v in (0,1) for v in ps) or len(set(ps))<2:continue
                yes=[t for t,vs in base if all(v==y for v,y,b in zip(vs,ys,ps) if b)]
                no=[t for t,vs in base if all(v==y for v,y,b in zip(vs,ys,ps) if not b)]
                for a,b in product(yes,no):
                    if a!=b:yield ('if',p,a,b)
        conditional = conditionals()
        streams = list(map(iter, (unary, binary, calls, conditional)))
        before = meter.used
        # A stage receives a fair share of the remaining allocation; later
        # stages can compose terms discovered in earlier ones.
        cap = before + max(len(xs), meter.remaining // (depth - _))
        while streams and meter.used + len(xs) <= min(cap, meter.limit):
            live = []
            for stream in streams:
                if meter.used + len(xs) > min(cap, meter.limit):
                    break
                try:
                    emit(next(stream)); live.append(stream)
                except StopIteration:
                    pass
            streams = live
        if meter.used == before or hits:
            break
    return sorted(set(hits), key=lambda t: (st.cost(t), repr(t)))[:width], {'attempts': meter.used-start, 'exact': len(set(hits)), 'retained_signatures': len(signatures)}


def consistent_add(out, x, y):
    if x in out and out[x] != y:
        return False
    out[x] = y
    return True


def filter_examples(observed):
    """Test the hypothesis that output is a stable value-based subsequence."""
    labels = {}
    for x,y in observed.items():
        if type(x) is not tuple or type(y) is not tuple:
            return None
        if tuple(v for v in x if v in y) != y:
            return None
        for v in x:
            if not consistent_add(labels, v, int(v in y)):
                return None
    return labels if len(set(labels.values())) == 2 else None


def transitions(observed, initial, lag=0):
    """Test an observable state hypothesis, with index as additional context."""
    labels = {}
    for x,y in observed.items():
        if type(x) is not tuple or type(y) is not tuple or len(x) != len(y):
            return None
        state = initial
        for i, (item, output) in enumerate(zip(x,y)):
            context=st.checked((state,item,i,*(x[i-j] if i>=j else initial for j in range(1,lag+1))))
            if context is None or not consistent_add(labels, context, output):
                return None
            state = output
    return labels if len(labels) >= 3 else None


def factor_examples(observed):
    values = list(observed.values())
    if not values or not all(type(y) is tuple and len(y) == len(values[0]) for y in values):
        return []
    return [{x: y[i] for x,y in observed.items()} for i in range(len(values[0]))]


METHODS = ('native', 'expression', 'filter', 'scan', 'factor')


def infer(method, observed, library, meter, *, reuse=True):
    """Propose a representation and validate lifted terms against full examples."""
    xs, ys = tuple(observed), tuple(observed.values())
    terms, detail, partial = [], {}, []
    if method == 'native':
        budget = meter.remaining // max(1,len(xs))
        if budget:
            candidates, detail = st.discover(xs, dict(enumerate(ys)), library, budget=budget, stages=2, reuse=reuse, width=16, decomposition_depth=0)
            meter.used += detail['candidate_input_evaluations']
            terms = [t for t,_ in candidates]
        # These terms have already been validated on all examples.
        return terms, detail, partial
    if method == 'expression':
        terms, detail = synthesize(observed, library, meter)
        return terms, detail, partial
    if method == 'filter':
        labels = filter_examples(observed)
        if labels:
            if meter.remaining <= len(xs):return [],{'reason':'lift budget'},[]
            sub=Meter(meter.remaining-min(meter.remaining-1,len(xs)*36))
            predicates, detail = synthesize(labels, library, sub)
            meter.used+=sub.used
            terms = [('filter', ('arg',), ('apply', ('item',), p)) for p in predicates]
        else:
            detail = {'reason':'no consistent value-based subsequence'}
    elif method == 'scan':
        # Try alternative initial-state representations without a target-specific
        # recurrence. The same transition synthesizer is used for every task.
        # Infer whether the observed output is sufficient state; if two
        # identical contexts require different outputs, increase the input
        # history window. Each candidate representation is itself a hypothesis.
        max_lag=max((len(x)-1 for x in xs if type(x) is tuple),default=0)
        options=[];inconsistent=0
        for lag in range(max_lag+1):
            for c in (0,1,(),-1):
                r=transitions(observed,c,lag)
                if r:options.append((c,lag,r))
                else:inconsistent+=1
        detail = {'state_hypotheses':len(options),'inconsistent_or_unsupported_contexts':inconsistent,'searches':[]}
        for i,(c,lag,r) in enumerate(options):
            if meter.remaining < len(r)+len(xs): break
            available=meter.remaining-len(xs)*36
            # Try a few cheap state hypotheses, then explore alternatives.
            # Preserve at least one full-sequence validation grant.
            if available<len(r):break
            sub = Meter(max(1, available if i==len(options)-1 else available//2))
            found, stats = synthesize(r,library,sub)
            meter.used += sub.used
            detail['searches'].append({'initial':c,'input_history':lag,**stats})
            terms.extend(('scan',('arg',),('const',c),t) if lag==0 else ('history_scan',('arg',),('const',c),('const',lag),t) for t in found)
            if terms:break
    elif method == 'factor':
        parts = factor_examples(observed)
        detail = {'columns':len(parts), 'searches':[]}
        for i,r in enumerate(parts):
            if meter.remaining < len(r): break
            sub = Meter(max(1,(meter.remaining-len(xs))//(len(parts)-i)))
            found, stats = synthesize(r,library,sub)
            meter.used += sub.used
            detail['searches'].append(stats)
            if found:partial.append((i,found[0]))
        if parts and len(partial)==len(parts):
            terms=[('tuple',*(t for _,t in partial))]
    else:
        raise ValueError('unknown inference method')
    hits = []
    for t in sorted(set(terms),key=lambda t:(st.cost(t),repr(t))):
        sig=meter.run(t,xs,library)
        if sig == ys: hits.append(t)
        if meter.remaining<len(xs): break
    return hits, detail, partial


class Authority:
    """Host-configured registry. Keys and ancestry are never supplied by a learner.

    A trusted registry can reject aliases sharing a root and forged receipts;
    it cannot detect a dishonest registrar or colluding registered observers.
    """
    def __init__(self, sources):
        self._sources = {}
        for name,(key,roots) in sources.items():
            if not isinstance(name,str) or not name or not isinstance(key,bytes) or len(key)<32 or not isinstance(roots,(tuple,list,set,frozenset)) or not roots or any(not isinstance(r,str) or not r for r in roots):
                raise ValueError('invalid trusted source')
            self._sources[name]=(key,frozenset(roots))
        if len({v[0] for v in self._sources.values()}) != len(self._sources):
            raise ValueError('source credentials must be distinct')

    def verify(self, receipts, scope):
        accepted, roots = {}, set()
        for receipt in receipts:
            payload=receipt['payload']; name=payload['source']
            if name not in self._sources or name in accepted:
                raise ValueError('unregistered or repeated source')
            key, ancestry=self._sources[name]
            if set(payload) != {'source','scope','rows'} or payload['scope']!=scope:
                raise ValueError('receipt scope mismatch')
            tag=hmac.new(key,canonical(payload),hashlib.sha256).hexdigest()
            if not hmac.compare_digest(tag,receipt['signature']):raise ValueError('invalid measurement signature')
            if roots & ancestry:raise ValueError('shared trusted provenance root')
            roots.update(ancestry); accepted[name]=rows(payload['rows'])
        if len(accepted)<2:raise ValueError('two distinct registered roots required')
        return accepted


def sign_measurements(source, key, scope, measurements):
    """Observer-side helper, not a learner action. Keep observer keys separate."""
    payload=json.loads(canonical({'source':source,'scope':scope,'rows':measurements}))
    return {'payload':payload,'signature':hmac.new(key,canonical(payload),hashlib.sha256).hexdigest()}


class Episode:
    """Persistent hypothesis archive and counterexample-guided investigation.

    Development observations are queryable. Final audit inputs must be disjoint
    from all prior development and audit inputs and cannot influence search.
    """
    def __init__(self, key, train, library=None):
        if not isinstance(key,str) or not key:raise ValueError('episode identity required')
        self.key=key; self.observed=rows(train)
        if len(self.observed)<3:raise ValueError('three initial examples required')
        self.library=deepcopy(library or {}); self.library_digest=digest(self.library)
        self.archive=[]; self.history=[]; self.audit_inputs=set(); self.frozen=None
        self.revision=0; self.promoted=None; self.components={}; self.used=0
        self.partial=[]; self.rejected_development=set()

    def add(self, measurements):
        if self.frozen is not None:raise ValueError('audit or reopen before adding development evidence')
        new=rows(measurements)
        if set(new)&self.audit_inputs:raise ValueError('audit evidence cannot enter development')
        if set(new)&set(self.observed):raise ValueError('development input already measured')
        # Contradictory fresh development measurements withdraw local trust.
        if self.promoted is not None and any(st.evaluate(self.promoted['term'],x,self.library)!=y for x,y in new.items()):self.promoted=None
        for i,model in list(self.components.items()):
            if any(type(y) is not tuple or i>=len(y) or st.evaluate(model['term'],x,self.library)!=y[i] for x,y in new.items()):del self.components[i]
        self.observed.update(new)
        self.history.append({'event':'development','rows':list(new.items())})

    def search(self, grant, *, methods=METHODS):
        if self.frozen is not None:raise ValueError('candidate already frozen')
        if not methods or len(set(methods))!=len(methods) or set(methods)-set(METHODS):raise ValueError('invalid methods')
        total=Meter(grant); candidates=[]; diagnostics=[]; partial=[]
        # Re-evaluate earlier hypotheses only on development evidence; no final
        # audit feedback is used to choose a substitute candidate.
        for previous in self.archive:
            if total.used+len(self.observed)>grant//4:break
            term=previous['term']; sig=total.run(term,tuple(self.observed),self.library)
            if sig==tuple(self.observed.values()):candidates.append((previous['method'],term))
            if total.remaining<len(self.observed):break
        # Rank methods by their predictions on newly acquired development
        # observations when available, not by final audit results.
        previous_round = next((h for h in reversed(self.history) if h['event']=='search'),None)
        scores={m:0 for m in methods}
        if previous_round:
            old=set(st.data(x) for x in previous_round['inputs'])
            fresh=[x for x in self.observed if x not in old]
            for m,t in candidates:
                if m in scores:scores[m]=max(scores[m],len(fresh))
        order=sorted(methods,key=lambda m:(-scores[m],methods.index(m)))
        for i,method in enumerate(order):
            if total.remaining < len(self.observed):break
            # A proven development-consistent mechanism receives twice the
            # allocation weight of an untested one; all still receive a share.
            weights=[2 if scores[m] else 1 for m in order[i:]]
            sub=Meter(max(1,total.remaining*weights[0]//sum(weights)))
            terms,detail,parts=infer(method,self.observed,self.library,sub)
            total.used+=sub.used
            diagnostics.append({'method':method,'evaluations':sub.used,'exact':len(terms),'detail':detail})
            candidates.extend((method,t) for t in terms)
            partial.extend(parts)
        self.used+=total.used
        unique={t:m for m,t in reversed(candidates)}
        ranked=sorted(unique,key=lambda t:(st.cost(t),repr(t)))
        self.archive=[{'method':unique[t],'term':t} for t in ranked]+[v for v in self.archive if v['term'] not in unique]
        self.partial=sorted(set(partial),key=lambda r:(r[0],st.cost(r[1]),repr(r[1])))
        report={'event':'search','inputs':list(self.observed),'evaluations':total.used,'grant':grant,'order':order,'diagnostics':diagnostics,'candidates':ranked,'partial':self.partial}
        self.history.append(deepcopy(report))
        return deepcopy(report)

    def propose(self, pool, grant):
        """Select an unlabelled experiment via disagreement and input novelty."""
        if self.frozen is not None:raise ValueError('candidate frozen')
        last=next((h for h in reversed(self.history) if h['event']=='search'),None)
        if not last or set(last['inputs'])!=set(self.observed):raise ValueError('fresh search required')
        generated=0
        if pool is None:
            from .structural_probes import mutations
            symbols=sorted({v for x in self.observed for v in leaves(x) if type(v) is str})
            streams=[iter(mutations(x,symbols)) for x in self.observed]
            pool=[];blocked=set(self.observed)|self.audit_inputs
            # Generation attempts also consume the host grant. Allocate up to
            # half for constructing input hypotheses, the rest for evaluation.
            while streams and generated<grant//2:
                live=[]
                for stream in streams:
                    if generated>=grant//2:break
                    try:v=next(stream);live.append(stream);generated+=1
                    except StopIteration:continue
                    v=st.checked(v)
                    if v is not None and v not in blocked:pool.append(v);blocked.add(v)
                streams=live
        xs=list(dict.fromkeys(st.data(x) for x in pool))
        xs=[x for x in xs if x not in self.observed and x not in self.audit_inputs]
        if not xs:return None
        m=Meter(grant-generated); predictions={x:[] for x in xs}
        active=next((h['candidates'] for h in reversed(self.history) if h['event']=='search'),[])
        for term in active:
            vals=m.run(term,xs,self.library)
            if vals is None:break
            for x,v in zip(xs,vals):predictions[x].append(v)
        def score(x):
            c=Counter(predictions[x]); disagreement=len(predictions[x])**2-sum(n*n for n in c.values())
            novelty=min(abs(st.cost_value(x)-st.cost_value(y)) for y in self.observed)
            return disagreement,novelty
        chosen=max(xs,key=score); self.used+=m.used
        report={'event':'query','input':chosen,'score':score(chosen),'evaluations':m.used,'generation_attempts':generated,'alternatives':len(xs),'observed':False}
        self.history.append(deepcopy(report)); return report

    def freeze(self, *, component=None):
        if self.frozen is not None:raise ValueError('already frozen')
        last=next((h for h in reversed(self.history) if h['event']=='search'),None)
        if not last or set(last['inputs'])!=set(self.observed):raise ValueError('fresh search required')
        if component is None:
            options=last['candidates']
        else:
            if type(component) is not int or component<0:raise ValueError('invalid component')
            options=[t for i,t in self.partial if i==component]
        if not options:
            return {'status':'abstain','reason':'representation_or_search_gap','request':'alternative representation, discriminating observations or additional evaluation grant'}
        dev=digest(list(self.observed.items()))
        if (component,dev) in self.rejected_development:
            return {'status':'abstain','reason':'fresh_development_evidence_required','request':'new observations disjoint from the previous final audit'}
        term=options[0]; self.revision+=1
        self.frozen={'episode':self.key,'revision':self.revision,'candidate':digest(term),'development':dev,'library':self.library_digest,'component':component}
        self._term=term
        return deepcopy(self.frozen)

    def audit(self, authority, receipts):
        if self.frozen is None:raise ValueError('freeze candidate first')
        scope=deepcopy(self.frozen); term=self._term; component=scope['component']
        accepted=False; reason='provenance_insufficient'; evidence=[]
        try:
            sources=authority.verify(receipts,scope); first=next(iter(sources.values())); inputs=set(first)
            if len(inputs)<3 or inputs&set(self.observed) or inputs&self.audit_inputs or any(set(s)!=inputs for s in sources.values()):
                raise ValueError('audit scope overlap, mismatch or insufficient coverage')
            self.audit_inputs.update(inputs)
            for x in first:
                y=st.evaluate(term,x,self.library)
                votes={k:r[x] for k,r in sources.items()}
                evidence.append({'input':x,'prediction':y,'votes':votes,'accepted':y is not None and all(y==v for v in votes.values())})
            accepted=all(r['accepted'] for r in evidence);reason='validated_in_registered_scope' if accepted else 'audit_contradiction'
        except (ValueError,KeyError,TypeError) as exc:
            reason='provenance_or_scope_insufficient: '+str(exc)
        if not accepted and reason=='audit_contradiction':self.rejected_development.add((component,scope['development']))
        old=self.promoted if component is None else self.components.get(component)
        if old is not None and any(len(set(r['votes'].values()))==1 and st.evaluate(old['term'],r['input'],self.library)!=next(iter(r['votes'].values())) for r in evidence):
            if component is None:self.promoted=None
            else:self.components.pop(component,None)
        if accepted:
            model={'term':term,'dependencies':sorted(st.dependencies(term)),'generation':1+max((self.library[k]['generation'] for k in st.dependencies(term)),default=0),'scope':scope}
            if component is None:self.promoted=model
            else:self.components[component]=model
        report={'event':'audit','scope':scope,'term':term,'promoted':accepted,'reason':reason,'evidence':evidence,'actual_independence_verified':False,'request':None if accepted else ('fresh development counterexamples and new audit' if reason=='audit_contradiction' else 'authenticated measurements from disjoint registered roots and disjoint audit scope')}
        self.history.append(deepcopy(report));self.frozen=None
        return deepcopy(report)

    def diagnose(self):
        """Expose measured deficiencies, not a claim of semantic self-knowledge."""
        last=next((h for h in reversed(self.history) if h['event']=='search'),None)
        audit=next((h for h in reversed(self.history) if h['event']=='audit'),None)
        if self.frozen is not None:
            kind='candidate_frozen';request='independent, registered measurements for the frozen scope'
        elif audit and not audit['promoted'] and (audit['scope']['component'],audit['scope']['development']) in self.rejected_development and audit['scope']['development']==digest(list(self.observed.items())):
            kind='audit_contradiction';request='new development counterexamples; audit labels remain excluded'
        elif audit and not audit['promoted'] and audit['reason'].startswith('provenance'):
            kind='provenance_or_scope_gap';request='authenticated, disjoint sources; more search cannot establish independence'
        elif not last or set(last['inputs'])!=set(self.observed):
            kind='search_required';request='allocate a search grant against the current development evidence'
        elif last['candidates']:
            kind='hypotheses_fit';request='discriminating experiment or freeze for independent audit'
        elif last['partial']:
            kind='partial_representation_fit';request='separate component audit; investigate missing components'
        else:
            kind='representation_or_search_gap';request='test alternative context, operators, measurements or larger grant; cause unresolved'
        return {'kind':kind,'request':request,'development_count':len(self.observed),'archive_size':len(self.archive),'candidate_count':0 if not last else len(last['candidates']),'partial_count':len(self.partial),'evaluations':self.used,'last_search_diagnostics':[] if not last else deepcopy(last['diagnostics']),'last_audit_reason':None if not audit else audit['reason'],'cause_proven':False}

    def predict(self,x,*,component=None):
        model=self.promoted if component is None else self.components.get(component)
        return None if model is None else st.evaluate(model['term'],x,self.library)

    def reopen(self):
        """Discard a frozen selection without using any final labels."""
        if self.frozen is None:raise ValueError('nothing frozen')
        self.history.append({'event':'reopen','scope':deepcopy(self.frozen)})
        self.frozen=None

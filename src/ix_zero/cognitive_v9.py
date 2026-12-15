"""Opt-in finite-scope developmental inquiry (standard library, data only).

Host grants, calibration and total-function contracts are external assumptions.
A conditional forecast is not a permission, a proof, or an assertion of truth.
No network, executable reference material, self-modification or host actions.
"""
from collections import Counter
from dataclasses import dataclass
from hashlib import sha256
from itertools import product
import json
import random
import zlib

from . import structural as st
from .transfer_inquiry import atoms_for, search as native_search

MAX_CANDIDATES = 30000
MAX_POOL = 128
MAX_WORK = 4_000_000
MAX_EVENTS = 256
MAX_ARCHIVE = 2_000_000
UNARY = ('length', 'first', 'last', 'tail', 'reverse', 'unique', 'neg', 'abs')
BINARY = ('add', 'sub', 'mul', 'mod', 'eq', 'lt', 'min', 'max', 'xor')


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=True).encode('ascii')


def identity(value):
    return sha256(canonical(value)).hexdigest()


def checked_term(term, depth=0):
    """Validate the finite, pure structural subset; references cannot execute code."""
    if depth > 6 or type(term) not in (tuple, list) or not term or type(term[0]) is not str:
        raise ValueError('invalid term')
    op = term[0]
    if op == 'arg' and len(term) == 1:
        return ('arg',)
    if op == 'const' and len(term) == 2:
        return ('const', st.data(term[1]))
    if op in UNARY and len(term) == 2:
        return (op, checked_term(term[1], depth+1))
    if op in BINARY + ('get',) and len(term) == 3:
        return (op, checked_term(term[1], depth+1), checked_term(term[2], depth+1))
    if op == 'if' and len(term) == 4:
        return (op, *(checked_term(t, depth+1) for t in term[1:]))
    if op == 'fold' and len(term) == 4 and term[2] in ('add','mul','min','max') and type(term[3]) is int:
        return (op, checked_term(term[1], depth+1), term[2], st.data(term[3]))
    raise ValueError('unsupported term')


@dataclass(frozen=True)
class Source:
    name: str
    group: str
    calibrated: bool = False

    def __post_init__(self):
        if any(type(v) is not str or not 1 <= len(v) <= 80 for v in (self.name, self.group)) or type(self.calibrated) is not bool:
            raise ValueError('invalid source')


@dataclass(frozen=True)
class Receipt:
    sequence: int
    epoch: int
    source: str
    group: str
    calibrated: bool
    x: tuple | int | str
    value: tuple | int | str | None
    phase: str
    status: str
    previous: str
    digest: str


@dataclass(frozen=True)
class Reference:
    name: str
    term: tuple
    provenance: str

    def __post_init__(self):
        if any(type(v) is not str or not 1 <= len(v) <= 256 for v in (self.name,self.provenance)):
            raise ValueError('invalid reference')
        object.__setattr__(self, 'term', checked_term(self.term))


def candidate_stream(pool, wide):
    """Finite authored grammar; generation uses input shapes, not output labels.

    Full shallow grammar plus a generic second unary layer, arithmetic over
    projected views and folds. No candidate is removed merely for being complex.
    """
    atoms = tuple(dict.fromkeys(atoms_for(pool)))
    views = tuple(t for t in atoms if t[0] != 'const')
    yield from atoms
    for op, a in product(UNARY, views):
        yield (op, a)
    for op, a, b in product(BINARY, atoms, atoms):
        if a[0] == b[0] == 'const':
            continue
        yield (op, a, b)
    if not wide:
        return
    unary = tuple((op, a) for op, a in product(UNARY, views))
    for op, a in product(UNARY, unary):
        yield (op, a)
    for op, a, b in product(BINARY, unary, atoms):
        yield (op, a, b)
        if op not in st.COMM:
            yield (op, b, a)
    for a, op in product(views, ('add','mul','min','max')):
        yield ('fold', a, op, 1 if op == 'mul' else 0)


class WorkLimit(Exception):
    pass


class CognitiveInquiry:
    """Bounded inquiry over a declared finite domain and source policy.

    All input values are known but their labels are not. Catalog terms must be
    total on this declared domain. Unsupported/partial terms are recorded, not
    confused with contradicted ones. The hypothesis bank is never narrowed by
    a complexity heuristic. No unrestricted generalization from finite agreement.
    """
    def __init__(self, pool, sources, *, wide=True, work=MAX_WORK, references=(), max_candidates=MAX_CANDIDATES, probe_pool=None):
        self.pool = tuple(dict.fromkeys(st.data(x) for x in pool))
        if not 2 <= len(self.pool) <= MAX_POOL or type(work) is not int or not 1 <= work <= MAX_WORK:
            raise ValueError('invalid finite domain or work grant')
        if type(max_candidates) is not int or not 1 <= max_candidates <= MAX_CANDIDATES:
            raise ValueError('invalid candidate cap')
        if type(wide) is not bool:
            raise ValueError('wide must be boolean')
        self.probe_pool = self.pool if probe_pool is None else tuple(dict.fromkeys(st.data(x) for x in probe_pool))
        if not self.probe_pool or not set(self.probe_pool) <= set(self.pool):
            raise ValueError('invalid probe domain')
        self.sources = tuple(sources)
        if not 1 <= len(self.sources) <= 8 or any(type(s) is not Source for s in self.sources) or len({s.name for s in self.sources}) != len(self.sources):
            raise ValueError('invalid source inventory')
        self._source = {s.name:s for s in self.sources}
        # A duplicated channel in a correlated group may not be presented as
        # calibrated if the original source is not calibrated.
        for s in self.sources:
            if any(t.group == s.group and t.calibrated != s.calibrated for t in self.sources):
                raise ValueError('inconsistent group calibration declaration')
        self.wide, self.grant, self.cap = wide, work, max_candidates
        self.initial_wide = wide
        self.references = tuple(references)
        if len(self.references) > 16 or any(type(r) is not Reference for r in self.references):
            raise ValueError('invalid reference inventory')
        self.work = 0
        self.generation = 0
        self.epoch = 0
        self._receipts = []
        self._events = []
        self._seen = set()
        self._models = {}
        self._partial = []
        self._refutations = {}
        self._viable = set()
        self.complete = True
        self.status = 'unexplored'
        self._frozen = None
        self._audit_success = False
        self._denied = set()
        self._suspect = set()
        self._index = {x:i for i,x in enumerate(self.pool)}
        self._build()

    @property
    def receipts(self):
        return tuple(self._receipts)

    @property
    def viable(self):
        return tuple(sorted(self._viable))

    def _charge(self, n):
        if self.work + n > self.grant:
            raise WorkLimit('work grant exhausted')
        self.work += n

    def _build(self):
        seen = self._seen
        rows = self._world_rows()
        self.complete = True
        # Reference candidates are additional proposals, never observations.
        from itertools import chain
        stream = chain((r.term for r in self.references), candidate_stream(self.pool,self.wide))
        for raw in stream:
            t = checked_term(raw)
            if t in seen:
                continue
            if len(seen) >= self.cap or self.work + len(self.pool) + len(rows) > self.grant:
                self.complete = False
                break
            seen.add(t)
            self.generation += 1
            self._charge(len(self.pool))
            sig = tuple(st.evaluate(t,x,{}) for x in self.pool)
            key = identity(t)
            if None in sig:
                self._partial.append(key)
            else:
                self._models[key] = (t,sig)
                self._charge(len(rows))
                conflicting = next((r for r in rows if sig[self._index[r.x]] != r.value),None)
                if conflicting is None:
                    self._viable.add(key)
                else:
                    self._refutations[key] = conflicting.digest
        self._refresh()

    def _refresh(self):
        if self._suspect:
            self.status = 'suspect_observation'
        elif not self._viable:
            self.status = 'bank_refuted' if self.complete else 'unsearched'
        elif not self.complete:
            self.status = 'unsearched'
        elif not self._world_rows():
            self.status = 'no_calibrated_evidence'
        else:
            self.status = 'viable'

    def _world_rows(self):
        return tuple(r for r in self._receipts if r.epoch == self.epoch and r.calibrated and r.status == 'observed')

    def _append(self, source, x, value, phase, status):
        if len(self._receipts) >= MAX_EVENTS:
            raise ValueError('receipt grant exhausted')
        s = self._source[source]
        prev = self._receipts[-1].digest if self._receipts else '0'*64
        payload = dict(sequence=len(self._receipts),epoch=self.epoch,source=s.name,group=s.group,
                       calibrated=s.calibrated,x=x,value=value,phase=phase,status=status,previous=prev)
        r = Receipt(**payload,digest=identity(payload))
        self._receipts.append(r)
        self._events.append(("receipt",r.sequence))
        return r

    def observe(self, source, x, value=None, *, phase='development', denied=False):
        """Record a host receipt. Repeated readings in one group are not independent.

        A disagreement between calibrated readings quarantines this epoch. The
        learner cannot know whether noise or change caused it; a host may start
        a new epoch, but old receipts are retained. Denial is never a label.
        """
        x = st.data(x)
        if source not in self._source or x not in self.probe_pool or phase not in ('development','audit','monitor'):
            raise ValueError('outside authorized observation scope')
        if len(self._receipts) >= MAX_EVENTS:
            raise ValueError("receipt grant exhausted")
        if phase == 'audit' and (self._frozen is None or x in self._frozen[1] or x not in self._frozen[2]):
            raise ValueError('audit must be fresh and frozen')
        if denied:
            if value is not None:
                raise ValueError('denial has no value')
            r = self._append(source,x,None,phase,'denied')
            self._denied.add((source,x))
            return r
        y = st.data(value)
        s = self._source[source]
        if phase != 'audit' and self._frozen is not None:
            self._frozen = None
        # Meter candidate filtering before recording so a failed grant cannot
        # leave the bank in an unaccounted partially updated state.
        if s.calibrated:
            self._charge(len(self._viable))
        r = self._append(source,x,y,phase,'observed')
        self._audit_success = False
        if s.calibrated:
            if any(q.x == x and q.value != y for q in self._world_rows()):
                self._suspect.add(x)
            for k in tuple(self._viable):
                if self._models[k][1][self._index[x]] != y:
                    self._viable.remove(k)
                    self._refutations[k] = r.digest
        self._refresh()
        if phase == 'audit' and s.calibrated and not self._suspect:
            bank,used,planned,prior_ok = self._frozen
            # An audit confirms a previously unanimous prediction, not a fit
            # that was chosen or narrowed after seeing the label.
            predicted = {self._models[k][1][self._index[x]] for k in bank}
            ok = prior_ok and bool(bank) and predicted == {y} and bool(self._viable)
            done = used | {x}
            self._audit_success = ok and planned <= done
            self._frozen = (bank,done,planned,ok)
        return r

    def freeze(self, audit_inputs):
        proposed = frozenset(st.data(x) for x in audit_inputs)
        seen = frozenset(r.x for r in self._receipts if r.epoch == self.epoch)
        if self.status != "viable" or not proposed or proposed & seen or not proposed <= set(self.probe_pool) or len(self._events) >= MAX_EVENTS*3:
            raise ValueError('audit requires fresh authorized inputs')
        self._frozen = (self.viable,seen,proposed,True)
        self._events.append(("freeze",sorted(proposed,key=repr)))
        self._audit_success = False

    def forecast(self, x):
        """No host-side authorization. Return scoped, conditional propositions."""
        x = st.data(x)
        base = {'value':None,'status':self.status,'viable':len(self._viable),
                'complete_catalog':self.complete,'audit_confirmed':self._audit_success,
                'epoch':self.epoch,'authorization':False}
        if x not in self._index:
            return dict(base,status='outside_scope')
        if self.status != 'viable':
            return base
        self._charge(len(self._viable))
        predictions = {self._models[k][1][self._index[x]] for k in self._viable}
        if len(predictions) == 1:
            return dict(base,value=next(iter(predictions)),status='conditional_agreement')
        return dict(base,status='disputed')

    def choose(self, *, policy='disagreement', rng=None, exclude=()):
        """Choose one authorized *proposal*, never execute an action itself."""
        excluded = set(st.data(x) for x in exclude)
        seen = {(r.source,r.x) for r in self._receipts if r.epoch == self.epoch}
        candidates = [(s,x) for s in self.sources for x in self.probe_pool
                      if x not in excluded and (s.name,x) not in seen and (s.name,x) not in self._denied]
        if not candidates:
            return None
        if policy == 'random':
            if not isinstance(rng,random.Random):
                raise ValueError('explicit seeded random generator required')
            s,x = rng.choice(candidates)
            return s.name,x
        if policy not in ('disagreement','novelty','fixed'):
            raise ValueError('unknown policy')
        if policy == 'fixed':
            s,x = candidates[0]; return s.name,x
        seen_x = {r.x for r in self._world_rows()}
        best = None
        # Group identical predictions on this finite scope, not syntax votes.
        self._charge(len(self._viable))
        signatures = tuple(dict.fromkeys(self._models[k][1] for k in self.viable))
        for s,x in candidates:
            self._charge(len(signatures))
            groups = Counter(v[self._index[x]] for v in signatures)
            split = len(signatures)**2 - sum(n*n for n in groups.values())
            rank = (int(s.calibrated),split if policy == 'disagreement' else 0,int(x not in seen_x))
            if best is None or rank > best[0]:
                best = (rank,s.name,x)
        return best[1:]

    def reopen(self):
        """Explicit host-approved epoch boundary, never infer true change from noise."""
        if len(self._events) >= MAX_EVENTS*3:
            raise ValueError("event grant exhausted")
        self._events.append(("reopen",self.epoch+1))
        self.epoch += 1
        self._viable = set(self._models)
        self._refutations = {}
        self._suspect.clear()
        self._denied.clear()
        self._frozen = None
        self._audit_success = False
        self._refresh()

    def reconstruct(self):
        """Expand the finite language and test new candidates on all live receipts.

        Prior rivals remain represented. A larger language may revoke agreement.
        This is authored language expansion, not learner-invented primitives.
        """
        if self.wide:
            return self.report()
        self._events.append(("expand",(self.epoch,self.work)))
        self.wide = True
        self._frozen = None
        self._audit_success = False
        self._build()
        return self.report()

    def propose_reference(self,name):
        """Export a previously audited finite-scope term as a proposal only."""
        if not self._audit_success or self.status != 'viable' or not self._viable:
            raise ValueError('fresh confirming audit required')
        if len({self._models[k][1] for k in self._viable}) != 1:
            raise ValueError('unresolved finite-domain alternatives')
        t = min((self._models[k][0] for k in self._viable),key=lambda t:(st.cost(t),repr(t)))
        return Reference(name,t,identity([r.digest for r in self._receipts]))

    def hypothesis(self,key):
        """Inspect a single generated hypothesis; unknown does not mean refuted."""
        if key in self._partial:
            return {'status':'outside_total_function_contract','id':key,'evidence':None}
        if key in self._refutations:
            return {'status':'refuted_by_receipt','id':key,'evidence':self._refutations[key]}
        if key in self._viable:
            return {'status':'viable','id':key,'evidence':None}
        return {'status':'not_generated','id':key,'evidence':None}

    def report(self):
        return {'epoch':self.epoch,'status':self.status,'generated':self.generation,
                'total_terms':len(self._models),'partial_outside_contract':len(self._partial),
                'viable':len(self._viable),'refuted':len(self._refutations),'complete_catalog':self.complete,
                'work':self.work,'grant':self.grant,'calibrated_groups':sorted({r.group for r in self._world_rows()}),
                'receipts':len(self._receipts),'audit_confirmed':self._audit_success,
                'actual_source_independence_verified':False}

    def snapshot(self):
        """Canonical data-only snapshot. Refutations and live rivals included."""
        from dataclasses import asdict
        return canonical({'schema':1,'pool':self.pool,'probe_pool':self.probe_pool,'sources':[asdict(s) for s in self.sources],
                          'wide':self.wide,'initial_wide':self.initial_wide,'cap':self.cap,'grant':self.grant,'events':self._events,'references':[asdict(r) for r in self.references],
                          'epoch':self.epoch,'receipts':[asdict(r) for r in self.receipts],
                          'models':[(k,t) for k,(t,_) in sorted(self._models.items())],
                          'viable':self.viable,'partial':sorted(self._partial),'refutations':self._refutations,
                          'report':self.report()})


def replay_snapshot(raw, *, sources):
    """Reconstruct evidence and candidate state, not executable serialized state.

    The caller supplies the trusted source inventory again; a stored calibration
    claim cannot change host policy. Replay is charged as fresh computation.
    Archive digest provides integrity, not cryptographic source authentication.
    """
    if type(raw) is not bytes or len(raw)>MAX_ARCHIVE:
        raise ValueError('invalid snapshot size')
    try:
        d=json.loads(raw)
        from dataclasses import asdict
        sources=tuple(sources)
        if d['schema']!=1 or d['sources'] != [asdict(s) for s in sources]:
            raise ValueError('source policy mismatch')
        if len(d['receipts'])>MAX_EVENTS or len(d['events'])>MAX_EVENTS*3:
            raise ValueError('event bound')
        obj=CognitiveInquiry(d['pool'],sources,wide=d['initial_wide'],work=d['grant'],
                             references=[Reference(**r) for r in d['references']],
                             max_candidates=d['cap'],probe_pool=d['probe_pool'])
        replay_cost = obj.work
        for kind,arg in d['events']:
            if kind=='expand':
                epoch,prior_work=arg
                if epoch!=obj.epoch or type(prior_work) is not int or not obj.work<=prior_work<=obj.grant:
                    raise ValueError('invalid expansion grant')
                obj.work=prior_work
            before=obj.work
            if kind=='freeze': obj.freeze(arg)
            elif kind=='reopen':
                if arg!=obj.epoch+1: raise ValueError('invalid epoch')
                obj.reopen()
            elif kind=='expand':
                if obj.wide: raise ValueError('invalid expansion')
                obj.reconstruct()
            elif kind=='receipt':
                if arg!=len(obj.receipts): raise ValueError('receipt order')
                r=d['receipts'][arg]
                actual=obj.observe(r['source'],r['x'],r['value'],phase=r['phase'],denied=r['status']=='denied')
                if canonical(asdict(actual))!=canonical(r): raise ValueError('receipt integrity mismatch')
            else: raise ValueError('unknown event')
            replay_cost += obj.work-before
        if len(obj.receipts)!=len(d['receipts']) or obj.epoch!=d['epoch'] or obj.wide!=d['wide']:
            raise ValueError('incomplete replay')
        if canonical(obj.viable)!=canonical(d['viable']) or obj._refutations!=d['refutations'] or sorted(obj._partial)!=d['partial']:
            raise ValueError('candidate state mismatch')
        if canonical([(k,t) for k,(t,_) in sorted(obj._models.items())])!=canonical(d['models']):
            raise ValueError('model inventory mismatch')
        # Prediction/probe-ranking work is not replayed. Preserve original
        # spent work conservatively; replay itself remains an explicit cost.
        if not obj.work <= d['report']['work'] <= obj.grant:
            raise ValueError('work accounting mismatch')
        obj.replay_work=replay_cost
        obj.work=d['report']['work']
        if obj.report()!=d['report']:
            raise ValueError('report mismatch')
        return obj
    except (KeyError,TypeError,IndexError,OverflowError,WorkLimit,RecursionError) as exc:
        raise ValueError('malformed snapshot') from exc


def fold_snapshot(raw):
    """Lossless compression or raw storage, including integrity metadata."""
    if type(raw) is not bytes or len(raw) > MAX_ARCHIVE:
        raise ValueError('snapshot too large')
    packed = zlib.compress(raw,9)
    mode,payload = (b'Z',packed) if len(packed)<len(raw) else (b'R',raw)
    return mode + len(raw).to_bytes(4,'big') + sha256(raw).digest() + payload


def unfold_snapshot(blob):
    if type(blob) is not bytes or not 37 <= len(blob) <= MAX_ARCHIVE+37:
        raise ValueError('invalid folded archive')
    length = int.from_bytes(blob[1:5],'big')
    if length > MAX_ARCHIVE:
        raise ValueError('declared size exceeds bound')
    if blob[:1] == b'Z':
        try:
            decoder = zlib.decompressobj()
            raw = decoder.decompress(blob[37:],length+1)
            if not decoder.eof or decoder.unused_data or decoder.unconsumed_tail:
                raise ValueError('invalid compressed payload')
        except zlib.error as exc:
            raise ValueError('invalid compression') from exc
    elif blob[:1] == b'R':
        raw = blob[37:]
    else:
        raise ValueError('unknown archive format')
    if len(raw)!=length or sha256(raw).digest()!=blob[5:37]:
        raise ValueError('snapshot integrity mismatch')
    return raw


class CognitiveMemory:
    """Bounded local data dependency worklist. Recall never grants authority.

    The dependency graph is supplied by the caller; this is not learned graph
    discovery, executable propagation or replication. Cycles cannot be added.
    """
    def __init__(self):
        self._items = {}
        self._invalid = set()

    def store(self, raw, dependencies=()):
        deps = tuple(dict.fromkeys(dependencies))
        if len(self._items)>=64 or any(d not in self._items or d in self._invalid for d in deps):
            raise ValueError('invalid dependency or memory grant')
        key = identity((sha256(raw).hexdigest(),deps))
        if key in self._invalid:
            raise ValueError('invalidated item requires new evidence version')
        self._items[key] = (fold_snapshot(raw),deps)
        return key

    def recall(self,key):
        blob,deps = self._items[key]
        return {'raw':unfold_snapshot(blob),'dependencies':deps,'stale':key in self._invalid,'authorization':False}

    def invalidate(self,key):
        if key not in self._items:
            raise KeyError(key)
        pending = [key]; visited = set()
        while pending:
            item = pending.pop()
            if item in visited:
                continue
            visited.add(item)
            pending.extend(k for k,(_,deps) in self._items.items() if item in deps)
        self._invalid.update(visited)
        return tuple(sorted(visited))

    def size(self):
        return sum(len(blob)+len(canonical((key,deps))) for key,(blob,deps) in self._items.items())


def native_comparator(rows,work):
    """Actual native transfer-inquiry search; does not alter v8 behavior."""
    return native_search(dict(rows),work=work)


class MemoryProposalIndex:
    """Local selection of previously audited proposals, never winning answers.

    A remembered program is rechecked against available target observations.
    The index uses authored compatibility ranking; it does not learn a new
    retrieval algorithm. Invalidating a source also invalidates its dependents.
    """
    def __init__(self):
        self.memory=CognitiveMemory()
        self._proposals={}

    def retain(self,inquiry,name,dependencies=()):
        if type(inquiry) is not CognitiveInquiry:
            raise ValueError('inquiry required')
        reference=inquiry.propose_reference(name)
        key=self.memory.store(inquiry.snapshot(),dependencies)
        self._proposals[key]=reference
        return key

    def select(self,observations,*,work,limit=4):
        if type(work) is not int or not 1<=work<=MAX_WORK or type(limit) is not int or not 1<=limit<=16:
            raise ValueError('bounded retrieval grant')
        rows=tuple((st.data(x),st.data(y)) for x,y in observations)
        if not 1<=len(rows)<=MAX_POOL:
            raise ValueError('target observations required')
        used=0;eligible=[];rejected=[];unsearched=[];read_bytes=0
        for key,ref in sorted(self._proposals.items()):
            if key in self.memory._invalid:
                rejected.append((key,'stale'));continue
            if used+len(rows)>work:
                unsearched.append(key);continue
            entry=self.memory.recall(key);read_bytes+=len(entry['raw'])
            used+=len(rows)
            if all(st.evaluate(ref.term,x,{})==y for x,y in rows):
                eligible.append((key,ref))
            else:rejected.append((key,'target_contradiction'))
        eligible.sort(key=lambda item:(st.cost(item[1].term),item[0]))
        return {'proposals':tuple(r for _,r in eligible[:limit]),'selected':tuple(k for k,_ in eligible[:limit]),
                'rejected':tuple(rejected),'unsearched':tuple(unsearched),'work':used,'raw_read_bytes':read_bytes,
                'authorization':False}

"""Stage 4: finite episodic consolidation and learned inquiry scoring.

Data-only, synchronous, opt-in. No executable code generation, self-modification,
network, or external inference. All source trust and context identity are host
assumptions. Remembered hypotheses are proposals, never observations.
"""
from collections import Counter
from dataclasses import asdict, dataclass
from hashlib import sha256
from itertools import product
import json

from . import structural as st
from .cognitive_v9 import (CognitiveInquiry, Reference, Source, canonical, identity,
                           fold_snapshot, unfold_snapshot, replay_snapshot)

MAX_RECORDS = 32
MAX_STORAGE = 16_000_000
MAX_EXPORT = 2 * MAX_STORAGE + 1_000_000


class EpisodicStore:
    """Lossless local archive; dependency edges follow actual recalled inputs.

    A host names a context/epoch, not a learned semantic boundary. Conflicting
    new calibrated evidence quarantines matching old finite-scope episodes and
    their descendants. An unrelated target rejection does not erase a source.
    """
    def __init__(self):
        self._blobs = {}
        self._events = []
        self._episodes = {}
        self._policies = {}
        self._stale = set()
        self.replay_work = 0

    @staticmethod
    def _context(context):
        if type(context) is not str or not 1 <= len(context) <= 80:
            raise ValueError('invalid host context')
        return context

    def _prepare(self, inquiry, context):
        if type(inquiry) is not CognitiveInquiry:
            raise ValueError('CognitiveInquiry required')
        if context in self._policies and inquiry.sources != self._policies[context]:
            raise ValueError('source policy changed; use a distinct host context')
        if len(self._events) >= MAX_RECORDS:
            raise ValueError('episode grant exhausted')
        raw = inquiry.snapshot()
        key = sha256(raw).hexdigest()
        folded = fold_snapshot(raw)
        if sum(map(len,self._blobs.values())) + (0 if key in self._blobs else len(folded)) > MAX_STORAGE:
            raise ValueError('storage grant exhausted')
        verified = replay_snapshot(raw, sources=inquiry.sources)
        if verified.snapshot() != raw:
            raise ValueError('noncanonical episode replay')
        return key, folded, verified

    def _commit(self, key, folded, verified, event):
        self._blobs.setdefault(key,folded)
        self._events.append(event)
        self._policies.setdefault(event['context'],verified.sources)
        self.replay_work += verified.replay_work

    def retain(self, context, inquiry, name):
        context = self._context(context)
        blob, folded, verified = self._prepare(inquiry,context)
        ref = verified.propose_reference(name)
        # Actual recalled reference inputs, not an arbitrary caller-supplied graph.
        # Include all matched input references conservatively, even if the
        # winning term differs. Unknown external references remain external.
        parents = tuple(sorted(k for k,e in self._episodes.items()
                               if e['reference'] in verified.references))
        if any(k in self._stale for k in parents):
            raise ValueError('stale recalled reference in derivation')
        event = {'kind':'retain','context':context,'blob':blob,'name':name,
                 'reference':asdict(ref),'parents':parents}
        key = identity(event)
        if key in self._episodes:
            raise ValueError('episode already retained')
        self._commit(blob,folded,verified,event)
        self._episodes[key] = {'context':context,'blob':blob,'reference':ref,
                               'parents':parents,'scope':frozenset(verified.pool)}
        return key

    def select(self, inquiry, *, work, limit=16):
        """Recheck prior terms against actual target receipts. Never prune rivals."""
        if type(inquiry) is not CognitiveInquiry or type(work) is not int or not 1 <= work <= 100000 or type(limit) is not int or not 1 <= limit <= 16:
            raise ValueError('bounded target and retrieval grant required')
        rows = inquiry._world_rows()
        if not rows or inquiry.status == 'suspect_observation':
            return {'references':(), 'selected':(), 'rejected':(), 'unsearched':tuple(sorted(self._episodes)), 'work':0,'authorization':False}
        eligible=[]; rejected=[]; unsearched=[]; used=0
        for k,e in sorted(self._episodes.items()):
            if k in self._stale:
                rejected.append((k,'stale'));continue
            if used+len(rows)>work:
                unsearched.append(k);continue
            used+=len(rows)
            ref=e['reference']
            if all(st.evaluate(ref.term,r.x,{})==r.value for r in rows):
                eligible.append((k,ref))
            else:
                rejected.append((k,'target_contradiction'))
        eligible.sort(key=lambda p:(st.cost(p[1].term),p[0]))
        unsearched.extend(k for k,_ in eligible[limit:])
        return {'references':tuple(r for _,r in eligible[:limit]),'selected':tuple(k for k,_ in eligible[:limit]),
                'rejected':tuple(rejected),'unsearched':tuple(unsearched),'work':used,'authorization':False}

    def review(self, context, inquiry):
        """Archive fresh host observations and quarantine contradicted memories.

        Contradiction is not proof of drift versus sensor corruption. Old data
        and all derivation paths survive; no automatic reauthorization.
        """
        context=self._context(context)
        blob,folded,verified=self._prepare(inquiry,context)
        if any(e['kind']=='review' and e['context']==context and e['blob']==blob for e in self._events):
            raise ValueError('duplicate review')
        roots={}
        for k,e in sorted(self._episodes.items()):
            if e['context']!=context or k in self._stale:
                continue
            for r in verified._world_rows():
                if r.x in e['scope'] and st.evaluate(e['reference'].term,r.x,{})!=r.value:
                    roots.setdefault(k,[]).append(r.digest)
        invalid=set(roots)
        while True:
            extra={k for k,e in self._episodes.items() if set(e['parents']) & invalid}
            if extra<=invalid:break
            invalid.update(extra)
        new=tuple(sorted(invalid-self._stale))
        event={'kind':'review','context':context,'blob':blob,'roots':roots,'invalidated':new}
        self._commit(blob,folded,verified,event)
        self._stale.update(new)
        return event

    def recall(self,key,*,sources):
        e=self._episodes[key]
        raw=unfold_snapshot(self._blobs[e['blob']])
        if sha256(raw).hexdigest()!=e['blob']:raise ValueError('episode identity mismatch')
        replayed=replay_snapshot(raw,sources=sources)
        self.replay_work+=replayed.replay_work
        return {'inquiry':replayed,'reference':e['reference'],'parents':e['parents'],
                'stale':key in self._stale,'authorization':False}

    def export(self):
        """Portable, data-only archive. Replay checks content, not observer identity."""
        return canonical({'schema':1,'events':self._events,'blobs':{k:v.hex() for k,v in sorted(self._blobs.items())}})

    @classmethod
    def restore(cls, raw, *, source_policies):
        if type(raw) is not bytes or len(raw)>MAX_EXPORT:raise ValueError('archive size')
        try:
            d=json.loads(raw)
            if d['schema']!=1 or len(d['events'])>MAX_RECORDS or len(d['blobs'])>MAX_RECORDS:raise ValueError('archive bounds')
            obj=cls();blobs={k:bytes.fromhex(v) for k,v in d['blobs'].items()}
            if sum(map(len,blobs.values()))>MAX_STORAGE:raise ValueError('storage bound')
            for e in d['events']:
                payload=unfold_snapshot(blobs[e['blob']])
                if sha256(payload).hexdigest()!=e['blob']:raise ValueError('episode identity mismatch')
                a=replay_snapshot(payload,sources=source_policies[e['context']])
                obj.replay_work+=a.replay_work
                if e['kind']=='retain':obj.retain(e['context'],a,e['name'])
                elif e['kind']=='review':obj.review(e['context'],a)
                else:raise ValueError('unknown event')
            if set(obj._blobs)!=set(blobs):raise ValueError('archive blob inventory mismatch')
            # Compression byte streams can differ between zlib builds. Preserve
            # the supplied verified representation rather than requiring the
            # locally recompressed payload to be byte-identical.
            obj._blobs=blobs
            if obj.export()!=raw:raise ValueError('archive replay mismatch')
            return obj
        except (KeyError,TypeError,IndexError,OverflowError,RecursionError) as exc:
            raise ValueError('invalid archive') from exc

    def report(self):
        return {'episodes':len(self._episodes),'events':len(self._events),'stale':sorted(self._stale),
                'raw_episode_bytes':sum(len(unfold_snapshot(b)) for b in self._blobs.values()),
                'folded_episode_bytes':sum(map(len,self._blobs.values())),
                'portable_archive_bytes':len(self.export()),'replay_work':self.replay_work,'authorization':False}


# A finite typed scoring language, evaluated as data. Features are authored;
# expression structure is selected from actual source measurement experience.
FEATURES=('separation','worst_reduction','outcome_diversity','novelty')
OPS=('add','sub','min','max','mul')

def _distance(a,b):
    if type(a) is int and type(b) is int:return min(1000,abs(a-b)*100)
    if type(a) is tuple and type(b) is tuple:
        return min(1000,100*(abs(len(a)-len(b))+sum(x!=y for x,y in zip(a,b))))
    return 1000*int(a!=b)


def probe_features(inquiry, source, *, grant=4_000_000):
    if type(grant) is not int or not 1<=grant<=4_000_000:raise ValueError('invalid planning grant')
    if type(inquiry) is not CognitiveInquiry or inquiry.status!='viable' or source not in inquiry._source or not inquiry._source[source].calibrated:
        return (),0
    seen={r.x for r in inquiry.receipts if r.epoch==inquiry.epoch and r.source==source}
    rows=inquiry._world_rows();bank=tuple(dict.fromkeys(inquiry._models[k][1] for k in inquiry.viable))
    n=len(bank);result=[];work=len(inquiry.viable)
    if work+sum(x not in seen for x in inquiry.probe_pool)*(n+len(rows))>grant:raise ValueError('planning grant exhausted')
    for x in inquiry.probe_pool:
        if x in seen:continue
        counts=Counter(s[inquiry._index[x]] for s in bank);work+=n+len(rows)
        f=((n*n-sum(v*v for v in counts.values()))*1000//(n*n),
           (n-max(counts.values()))*1000//n,len(counts)*1000//n,
           min((_distance(x,r.x) for r in rows),default=1000))
        result.append((x,f))
    return tuple(result),work


def evaluate_method(term, features, depth=0):
    if depth>2 or type(term) not in (tuple,list) or not term:raise ValueError('invalid scoring expression')
    if len(features)!=4 or any(type(v) is not int or not 0<=v<=1000 for v in features):raise ValueError('invalid features')
    if len(term)==2 and term[0]=='feature' and type(term[1]) is int and 0<=term[1]<4:return features[term[1]]
    if len(term)!=3 or term[0] not in OPS:raise ValueError('unsupported scoring operator')
    a=evaluate_method(term[1],features,depth+1);b=evaluate_method(term[2],features,depth+1)
    op=term[0]
    if op=='add':return a+b
    if op=='sub':return a-b
    if op=='min':return min(a,b)
    if op=='max':return max(a,b)
    return a*b//1000


def method_terms():
    leaves=tuple(('feature',i) for i in range(4))
    layer=tuple((op,a,b) for op,a,b in product(OPS,leaves,leaves) if a!=b)
    yield from leaves;yield from layer
    for op,a,b in product(OPS,layer,leaves):
        yield (op,a,b)
        if op=='sub':yield (op,b,a)


def term_nodes(t):return 1 if t[0]=='feature' else 1+term_nodes(t[1])+term_nodes(t[2])


def learn_method(groups, *, work_grant=16_000_000):
    """Fit an executable scoring expression to measured source probe gains.

    Each group is ordered (four observable features, measured reduction in the
    frozen source behavior bank). No held-out target labels or scorer truth.
    Minimize measured regret; tie by expression size and generation order.
    """
    groups=tuple(tuple((tuple(f),g) for f,g in rows) for rows in groups)
    if not 1<=len(groups)<=128 or any(not 2<=len(rows)<=128 for rows in groups):raise ValueError('source group bounds')
    for rows in groups:
        for f,g in rows:
            evaluate_method(('feature',0),f)
            if type(g) is not int or not 0<=g<=1000:raise ValueError('gain bounds')
    if type(work_grant) is not int or not 1<=work_grant<=16_000_000:raise ValueError('invalid learning grant')
    terms=tuple(method_terms())
    if sum(map(term_nodes,terms))*sum(map(len,groups))>work_grant:raise ValueError('method learning grant exhausted')
    best=None;work=0;count=0
    for t in terms:
        nodes=term_nodes(t);regret=0;count+=1
        for rows in groups:
            scores=[evaluate_method(t,f) for f,_ in rows];work+=nodes*len(rows)
            selected=max(range(len(rows)),key=lambda i:scores[i])
            regret+=max(g for _,g in rows)-rows[selected][1]
        rank=(regret,nodes)
        if best is None or rank<best[0]:best=(rank,t)
    return {'term':best[1],'training_regret':best[0][0],'expressions':count,'training_node_evaluations':work,
            'source_groups':len(groups),'source_measurements':sum(map(len,groups)),'authority':False}


def select_method(options, term):
    if not options:return None,0
    if len(options)>128:raise ValueError('option bound')
    values=[evaluate_method(term,f) for _,f in options]
    return options[max(range(len(options)),key=lambda i:values[i])][0],len(options)*term_nodes(term)


@dataclass(frozen=True)
class FrozenExperience:
    """Pre-measurement data snapshot; no proposed result is a real observation."""
    source: str
    snapshot: bytes
    options: tuple
    feature_work: int


def freeze_experience(inquiry, source):
    options,work=probe_features(inquiry,source)
    if len(options)<2:raise ValueError('at least two legal calibrated probes required')
    return FrozenExperience(source,inquiry.snapshot(),options,work)


def complete_experience(frozen, inquiry):
    """Recover gains from real receipts on a frozen pre-measurement bank.

    All prospective probes must have been read exactly once on a static task.
    Source authority and absence of environmental change are host assumptions.
    A denied observation cannot be converted to training feedback.
    """
    if type(frozen) is not FrozenExperience or type(inquiry) is not CognitiveInquiry:raise ValueError('frozen experience required')
    a=replay_snapshot(frozen.snapshot,sources=inquiry.sources)
    b=replay_snapshot(inquiry.snapshot(),sources=inquiry.sources)
    before=json.loads(frozen.snapshot);after=json.loads(inquiry.snapshot())
    for k in ('pool','probe_pool','sources','wide','initial_wide','cap','grant','references','epoch'):
        if before[k]!=after[k]:raise ValueError('changed source experiment')
    if after['receipts'][:len(a.receipts)]!=before['receipts'] or after['events'][:len(before['events'])]!=before['events'] or any(kind!='receipt' for kind,_ in after['events'][len(before['events']):]):raise ValueError('source evidence is not an extension')
    options,work=probe_features(a,frozen.source)
    if options!=frozen.options or work!=frozen.feature_work:raise ValueError('frozen feature mismatch')
    bank=tuple(dict.fromkeys(a._models[k][1] for k in a.viable))
    new=b.receipts[len(a.receipts):]
    if len(new)!=len(options) or any(r.x!=x or r.source!=frozen.source or not r.calibrated or r.status!='observed' or r.phase!='development' for r,(x,_) in zip(new,options)):
        raise ValueError('source probe observations are incomplete or invalid')
    rows=[]
    for r,(x,f) in zip(new,options):
        left=sum(s[a._index[x]]==r.value for s in bank)
        rows.append({'x':x,'features':f,'gain':1000*(len(bank)-left)//len(bank),'receipt':asdict(r)})
    return {'rows':rows,'initial_bank':len(bank),'feature_work':work+frozen.feature_work,'gain_checks':len(bank)*len(rows),
            'replay_work':a.replay_work+b.replay_work,'frozen_sha256':sha256(frozen.snapshot).hexdigest()}

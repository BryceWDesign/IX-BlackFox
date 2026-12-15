"""Bounded acquisition of executable evidence-producing procedures.

A procedure is immutable data in a closed, binary observation language:
probe(action, zero_branch, one_branch), or emit(bit | None). The tree's
path is bounded memory of the actual action/observation history. No hidden
state, source reference, evaluator label or host execution API is available
at target execution. Host callbacks supply observations and enforce grants.
The learned output is a conditional measurement proposal, not a fact.
"""
from dataclasses import dataclass, asdict
from itertools import product
from .capability_v10 import digest

MAX_DEPTH = 3
MAX_ACTIONS = 4
MAX_COHORTS = 128


def bit(x):
    return type(x) is int and x in (0, 1)


def scope(actions, depth):
    if (type(actions) is not tuple or not 1 <= len(actions) <= MAX_ACTIONS
            or any(type(a) is not str or not a or len(a) > 64 for a in actions)
            or len(set(actions)) != len(actions) or type(depth) is not int
            or not 1 <= depth <= MAX_DEPTH):
        raise ValueError('invalid action scope')
    return actions


def validate_program(program, actions, depth):
    scope(actions, depth)
    def visit(p, remaining):
        if type(p) is not tuple or not p:
            raise ValueError('invalid procedure')
        if len(p) == 2 and p[0] == 'emit' and (p[1] is None or bit(p[1])):
            return
        if len(p) != 4 or p[0] != 'probe' or remaining == 0 or p[1] not in actions:
            raise ValueError('instruction outside grant or depth')
        visit(p[2], remaining-1); visit(p[3], remaining-1)
    visit(program, depth)
    return program


@dataclass(frozen=True)
class Receipt:
    episode: str
    seq: int
    source: str
    action: str
    value: int | None
    denied: bool
    previous: str
    digest: str


class Recorder:
    """Synchronous, episode-local evidence log. A denied attempt counts.

    The reference is a separate host-granted source observation, not an
    instruction in the learned program. It may occur once at the end.
    """
    def __init__(self, episode, actions, depth, callback, *, reference=None):
        scope(actions, depth)
        if type(episode) is not str or not episode or len(episode)>160 or not callable(callback):
            raise ValueError('invalid episode')
        if reference is not None and not callable(reference): raise ValueError('invalid reference')
        self.episode=episode; self.actions=actions; self.depth=depth
        self._callback=callback; self._reference=reference; self._rows=[]; self._closed=False

    @property
    def receipts(self): return tuple(self._rows)

    def _append(self, source, action, value):
        if value is not None and not bit(value): raise ValueError('invalid binary observation')
        row=dict(episode=self.episode, seq=len(self._rows), source=source,
                 action=action, value=value, denied=value is None,
                 previous=self._rows[-1].digest if self._rows else '0'*64)
        self._rows.append(Receipt(**row, digest=digest(row)))
        return value

    def probe(self, action):
        if self._closed or action not in self.actions or len(self._rows)>=self.depth:
            raise ValueError('probe outside episode grant')
        value=self._append('action', action, self._callback(action))
        if value is None: self._closed=True
        return value

    def reference(self):
        if self._reference is None or any(r.source=='reference' for r in self._rows):
            raise ValueError('reference not granted')
        self._closed=True
        return self._append('reference','reference',self._reference())


def check_receipts(rows, actions, depth, *, reference=False):
    """Check lineage and contract, not truth of a source's readings."""
    scope(actions, depth)
    if len(rows)>depth+int(reference):raise ValueError('receipt limit')
    previous='0'*64; episode=None; denied=False; n=0; seen_ref=False
    for i,r in enumerate(rows):
        if type(r) is not Receipt: raise ValueError('receipt type')
        obj=asdict(r); h=obj.pop('digest')
        if (r.seq!=i or type(r.seq) is not int or r.previous!=previous or digest(obj)!=h
                or type(r.episode) is not str or not r.episode
                or (episode is not None and episode!=r.episode)
                or type(r.denied) is not bool or r.denied!=(r.value is None)
                or (r.value is not None and not bit(r.value))):
            raise ValueError('receipt chain')
        if r.source=='action':
            if seen_ref or denied or n>=depth or r.action not in actions: raise ValueError('action contract')
            n+=1; denied=r.denied
        elif r.source=='reference':
            if not reference or seen_ref or r.action!='reference' or i!=len(rows)-1: raise ValueError('reference contract')
            seen_ref=True
        else: raise ValueError('source contract')
        previous=h; episode=r.episode
    if reference and not seen_ref: raise ValueError('missing reference')
    return rows


def execute(program, recorder):
    """Execute only legal actions; on denial stop without imputing a reading."""
    validate_program(program,recorder.actions,recorder.depth)
    if recorder.receipts: raise ValueError('execution requires fresh episode')
    p=program
    while p[0]=='probe':
        v=recorder.probe(p[1])
        if v is None: return {'value':None,'status':'denied','authorization':False}
        p=p[2+v]
    return {'value':p[1], 'status':'conditional_proposal' if p[1] is not None else 'withheld', 'authorization':False}


def replay(program, rows, actions, depth):
    """Evidence-only readout from the same trace; no new interventions."""
    validate_program(program,actions,depth);check_receipts(rows,actions,depth)
    p=program; i=0
    while p[0]=='probe':
        if i==len(rows) or rows[i].action!=p[1]:
            return {'value':None,'status':'missing_required_evidence','authorization':False}
        v=rows[i].value;i+=1
        if v is None:
            if i!=len(rows):raise ValueError('trailing denied evidence')
            return {'value':None,'status':'denied','authorization':False}
        p=p[2+v]
    if i!=len(rows):raise ValueError('trailing evidence')
    return {'value':p[1], 'status':'conditional_proposal' if p[1] is not None else 'withheld', 'authorization':False}


class Corpus:
    """Complete logged open-loop paths on separately initialized cohorts.

    Cohort IDs only certify host-declared matched starts; they are not
    executable features. Reject incomplete paths, inconsistent prefixes or
    reference disagreement rather than invent counterfactual observations.
    This contract cannot be used for arbitrary stochastic/nonrepeatable data.
    """
    def __init__(self, actions, depth, cohorts):
        scope(actions,depth)
        if not 1<=len(cohorts)<=MAX_COHORTS: raise ValueError('cohort cap')
        self.actions=actions;self.depth=depth;self.prefixes=[];self.labels=[]
        seen=set(); paths=tuple(product(actions,repeat=depth)); self.receipt_count=0
        for cohort in cohorts:
            if len(cohort)!=len(paths):raise ValueError('incomplete cohort')
            traces={};labels=set();prefixes={}
            for rows in cohort:
                check_receipts(rows,actions,depth,reference=True)
                if len(rows)!=depth+1 or any(r.denied for r in rows):raise ValueError('incomplete calibration')
                if rows[0].episode in seen:raise ValueError('duplicate episode')
                seen.add(rows[0].episode);self.receipt_count+=len(rows)
                path=tuple(r.action for r in rows[:-1]); vals=tuple(r.value for r in rows[:-1]);labels.add(rows[-1].value)
                if path in traces:raise ValueError('duplicate path')
                traces[path]=vals
                for i,v in enumerate(vals,1):
                    key=path[:i]
                    if key in prefixes and prefixes[key]!=v:raise ValueError('inconsistent cloned prefix')
                    prefixes[key]=v
            if set(traces)!=set(paths) or len(labels)!=1:raise ValueError('inconsistent cohort reference')
            self.prefixes.append(prefixes);self.labels.append(next(iter(labels)))
        self.episodes=frozenset(seen)
        self.identity=digest([[ [asdict(r) for r in rows] for rows in cohort] for cohort in cohorts])


@dataclass
class Work:
    nodes:int=0
    label_reads:int=0
    prefix_reads:int=0
    alternatives:int=0


def learn(corpus, *, mode='adaptive', schedule=None):
    """Exact bounded tree synthesis from logged interventions.

    Maximize source correct coverage without source errors, then minimize
    interventions and syntax size. Empty or conflicting leaves abstain.
    Fixed planner is equally optimized over all open-loop schedules, with
    the same learned conditional decoder and early stopping opportunity.
    """
    if not isinstance(corpus,Corpus) or mode not in ('adaptive','fixed','schedule','passive','one_probe'):
        raise ValueError('learner mode')
    if mode=='schedule' and (type(schedule) is not tuple or len(schedule)!=corpus.depth or any(a not in corpus.actions for a in schedule)):
        raise ValueError('invalid schedule')
    work=Work(); actions=corpus.actions;depth=corpus.depth
    def key(row):
        p,c,n,k=row
        return (-c,n,k,repr(p))
    def search(indices,prefix,remaining,fixed):
        work.nodes+=1;work.label_reads+=len(indices)
        labels={corpus.labels[i] for i in indices}
        value=next(iter(labels)) if len(labels)==1 else None
        stop=(('emit',value),len(indices) if value is not None else 0,0,1)
        if not indices or value is not None or remaining==0:return stop
        best=stop
        options=actions if fixed is None else (fixed[len(prefix)],)
        for a in options:
            work.alternatives+=1;new=prefix+(a,);groups=[[],[]]
            for i in indices:
                work.prefix_reads+=1;groups[corpus.prefixes[i][new]].append(i)
            l=search(groups[0],new,remaining-1,fixed);r=search(groups[1],new,remaining-1,fixed)
            candidate=(('probe',a,l[0],r[0]),l[1]+r[1],len(indices)+l[2]+r[2],1+l[3]+r[3])
            if key(candidate)<key(best):best=candidate
        return best
    all_indices=list(range(len(corpus.labels)))
    if mode=='passive':best=search(all_indices,(),0,None)
    elif mode=='one_probe':best=search(all_indices,(),1,None)
    elif mode=='fixed':best=min((search(all_indices,(),depth,s) for s in product(actions,repeat=depth)),key=key)
    else:best=search(all_indices,(),depth,schedule if mode=='schedule' else None)
    program,correct,probes,nodes=best
    validate_program(program,actions,depth)
    return {'program':program,'training_correct':correct,'training_wrong':0,
            'training_withheld':len(all_indices)-correct,'training_policy_probes':probes,
            'syntax_nodes':nodes,'work':asdict(work),'corpus_digest':corpus.identity,
            'mode':mode,'schedule':schedule}


def seal(learned, validation, corpus):
    """A portable candidate lineage, gated by actual fresh source receipts.

    No claim of general validity; a false but self-consistent reference
    remains a failure mode. All validation outcomes are retained.
    """
    if not isinstance(corpus,Corpus) or learned['corpus_digest']!=corpus.identity:
        raise ValueError('source lineage mismatch')
    actions,depth=corpus.actions,corpus.depth
    p=learned['program'];validate_program(p,actions,depth)
    if not validation or len(validation)>MAX_COHORTS: raise ValueError('validation size')
    seen=set(); counts={'correct':0,'wrong':0,'withheld':0}; evidence=[]
    for rows in validation:
        check_receipts(rows,actions,depth,reference=True)
        if rows[-1].episode in seen or rows[-1].episode in corpus.episodes:raise ValueError('duplicate or reused validation episode')
        seen.add(rows[-1].episode)
        replayed=replay(p,rows[:-1],actions,depth)
        if replayed['status']=='missing_required_evidence':raise ValueError('incomplete validation trace')
        out=replayed['value'];expected=rows[-1].value
        key='withheld' if out is None or expected is None else 'correct' if out==expected else 'wrong'
        counts[key]+=1;evidence.append([asdict(r) for r in rows])
    obj={'program':p,'actions':actions,'depth':depth,'source':learned['corpus_digest'],
         'validation_digest':digest(evidence),'validation':counts,
         'admitted':counts['wrong']==0 and counts['correct']>0 and all(rows[-1].value is not None for rows in validation)}
    return dict(obj,identity=digest(obj))


def restore_tool(tool):
    """Restore canonical JSON data without executing code or loading weights."""
    if type(tool) is not dict:raise ValueError('tool format')
    # Limit decoding by the declared bounded depth, not recursive generic parsing.
    raw_actions=tool.get('actions')
    if type(raw_actions) not in (tuple,list) or len(raw_actions)>MAX_ACTIONS:raise ValueError('action encoding')
    actions=tuple(raw_actions)
    depth=tool.get('depth');scope(actions,depth)
    def convert(p,d):
        if type(p) not in (tuple,list):raise ValueError('procedure encoding')
        if len(p)==2 and p[0]=='emit':return tuple(p)
        if len(p)!=4 or p[0]!='probe' or d==0:raise ValueError('procedure encoding')
        return (p[0],p[1],convert(p[2],d-1),convert(p[3],d-1))
    out=dict(tool,actions=actions,program=convert(tool.get('program'),depth))
    validate_tool(out)
    return out


def validate_tool(tool):
    """Check format and integrity, not authenticity or target truth."""
    if type(tool) is not dict or set(tool)!={'program','actions','depth','source','validation_digest','validation','admitted','identity'}:
        raise ValueError('tool format')
    obj={k:v for k,v in tool.items() if k!='identity'}
    if digest(obj)!=tool['identity'] or type(tool['admitted']) is not bool:
        raise ValueError('tool integrity')
    validate_program(tool['program'],tool['actions'],tool['depth'])
    v=tool['validation']
    if type(v) is not dict or set(v)!={'correct','wrong','withheld'} or any(type(n) is not int or n<0 for n in v.values()) or not 1<=sum(v.values())<=MAX_COHORTS:
        raise ValueError('invalid validation counts')
    if tool['admitted'] and (v['wrong'] or not v['correct']):raise ValueError('invalid admission')
    for k in ('source','validation_digest'):
        h=tool[k]
        if type(h) is not str or len(h)!=64 or any(c not in '0123456789abcdef' for c in h):raise ValueError('invalid lineage digest')
    return tool


def use(tool, recorder):
    """Invoke a sealed procedure within a matching host grant."""
    validate_tool(tool)
    if recorder.receipts:raise ValueError('execution requires fresh episode')
    if tool['actions']!=recorder.actions or tool['depth']!=recorder.depth:
        raise ValueError('tool scope mismatch')
    validate_program(tool['program'],recorder.actions,recorder.depth)
    if not tool['admitted']:
        return {'value':None,'status':'not_admitted','authorization':False}
    return execute(tool['program'],recorder)

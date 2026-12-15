"""Bounded functional embodiment via paired interventions, not a self-identity oracle.

Only finite, resettable simulation trials are supported. The host declares the
command and context ports, reset equivalence, permissions and calibration. No
real-world actuation, background activity, learned executable code or permission
changes. Conditional forecasts refer only to an authored factor language.
"""
from collections import Counter
from copy import deepcopy
from dataclasses import asdict, dataclass
from functools import lru_cache
from itertools import product
import random

from .cognitive_v9 import Source, identity
from .reflective_v9 import ReflectiveInquiry

POLICIES = ('random', 'action_first', 'context_first', 'interleaved', 'adaptive', 'joint')
ROLES = ('invariant', 'action_sensitive', 'context_sensitive', 'coupled')


@lru_cache(maxsize=9)
def factor_catalog(n, m):
    """All binary 2-input truth tables composed with two arbitrary bit partitions.

    Each representative is a full behavior vector, not a syntax-weighted vote.
    Masks define learned partitions of opaque discrete IDs; primitive semantics
    and cardinality are fixed. Construction work includes duplicate proposals.
    """
    if type(n) is not int or type(m) is not int or not 2 <= n <= 4 or not 2 <= m <= 4:
        raise ValueError('ports must have 2..4 symbols each')
    sigs = set()
    for a, c, op in product(range(1 << n), range(1 << m), range(16)):
        sigs.add(tuple((op >> (2*((a >> i)&1)+((c >> j)&1)))&1
                       for i in range(n) for j in range(m)))
    return tuple(sorted(sigs))


def role(signature, n, m):
    a = any(signature[i*m+j] != signature[k*m+j]
            for i in range(n) for k in range(i) for j in range(m))
    c = any(signature[i*m+j] != signature[i*m+l]
            for j in range(m) for l in range(j) for i in range(n))
    return ROLES[int(a) + 2*int(c)]


@dataclass(frozen=True)
class TrialReceipt:
    epoch: int
    sequence: int
    pair: tuple
    source: str
    group: str
    calibrated: bool
    value: tuple | None
    denied: bool
    previous: str
    digest: str


class EmbodimentInquiry:
    """Finite observational self-model and curriculum controller.

    'action_sensitive' means a measured channel depends on the command under
    fixed context in this sandbox. It does not mean the channel belongs to the
    learner; an external actuator can have the same causal signature. All
    classifications remain conditional on the factor language unless explicitly
    recorded as witnessed contrasts. There is no inferred source authority.
    """
    def __init__(self, actions, contexts, channels, legal, source, *, budget,
                 epoch=0, policy='adaptive', seed=0, low_gain_limit=2):
        self.actions, self.contexts, self.channels = tuple(actions), tuple(contexts), tuple(channels)
        for values, lo, hi in ((self.actions,2,4),(self.contexts,2,4),(self.channels,1,8)):
            if not lo <= len(values) <= hi or any(type(x) is not str or not 1<=len(x)<=64 for x in values) or len(set(values))!=len(values):
                raise ValueError('invalid opaque symbol inventory')
        self.domain = tuple(product(self.actions, self.contexts))
        self.index = {x:i for i,x in enumerate(self.domain)}
        self.legal = tuple(dict.fromkeys(tuple(x) for x in legal))
        if not self.legal or not set(self.legal)<=set(self.domain):
            raise ValueError('invalid permitted trial set')
        if (type(source) is not Source or type(budget) is not int or not 1<=budget<=64
                or type(epoch) is not int or not 0<=epoch<=10000 or policy not in POLICIES
                or type(low_gain_limit) is not int or not 1<=low_gain_limit<=4):
            raise ValueError('invalid host grant')
        self.source,self.budget,self.epoch,self.policy = source,budget,epoch,policy
        self.rng=random.Random(seed)
        self.low_gain_limit=low_gain_limit
        self.catalog=factor_catalog(len(self.actions),len(self.contexts))
        self.roles=tuple(role(s,len(self.actions),len(self.contexts)) for s in self.catalog)
        self.live=[set(range(len(self.catalog))) for _ in self.channels]
        self.refuted=[{} for _ in self.channels]
        self.rows={}
        self.receipts=[]
        self.conflicts=set()
        self.denials=set()
        self.decisions=[]
        self.work=Counter(catalog_proposals=(1<<len(self.actions))*(1<<len(self.contexts))*16,
                          catalog_point_values=(1<<len(self.actions))*(1<<len(self.contexts))*16*len(self.domain),
                          role_classifications=len(self.catalog))
        self.phase='action'
        self.low_gain=0
        self.transitions=[]
        self.last_gain=None
        self.last_context=None
        self._pending=None

    def _witnesses(self, k):
        """Pairs of actual observations, not inferred hidden labels."""
        action=[];context=[]
        items=list(self.rows.items())
        for i,(p,r) in enumerate(items):
            for q,s in items[:i]:
                if r.value[k]==s.value[k]:continue
                if p[1]==q[1] and p[0]!=q[0]:action.append((s.digest,r.digest))
                if p[0]==q[0] and p[1]!=q[1]:context.append((s.digest,r.digest))
        return {'action':action,'context':context}

    def _action_witness_count(self):
        return sum(bool(self._witnesses(k)['action']) for k in range(len(self.channels)))

    def _context_witness_count(self):
        return sum(bool(self._witnesses(k)['context']) for k in range(len(self.channels)))

    def observe(self,pair,value=None,*,denied=False):
        pair=tuple(pair)
        if pair not in self.legal or len(self.receipts)>=self.budget or type(denied) is not bool:
            raise ValueError('trial outside host grant')
        if self._pending is not None and pair!=self._pending[0]:
            raise ValueError('receipt must correspond to requested trial')
        if denied:
            if value is not None:raise ValueError('denial is not an observation')
        else:
            value=tuple(value) if isinstance(value,(tuple,list)) else value
            if type(value) is not tuple or len(value)!=len(self.channels) or any(type(x) is not int or x not in (0,1) for x in value):
                raise ValueError('binary channel vector required')
        before=sum(map(len,self.live));old_witness=self._action_witness_count();old_context=self._context_witness_count()
        payload=dict(epoch=self.epoch,sequence=len(self.receipts),pair=pair,
                     source=self.source.name,group=self.source.group,calibrated=self.source.calibrated,
                     value=value,denied=denied,previous=self.receipts[-1].digest if self.receipts else '0'*64)
        r=TrialReceipt(**payload,digest=identity(payload));self.receipts.append(r)
        if denied:self.denials.add(pair)
        elif self.source.calibrated:
            if pair in self.rows and self.rows[pair].value!=value:self.conflicts.add(pair)
            self.rows.setdefault(pair,r)
            pos=self.index[pair]
            for k,y in enumerate(value):
                self.work['fit_checks']+=len(self.live[k])
                rejected={i for i in self.live[k] if self.catalog[i][pos]!=y}
                self.live[k].difference_update(rejected)
                self.refuted[k].update((i,r.digest) for i in rejected)
        gain=before-sum(map(len,self.live));new_witness=self._action_witness_count()-old_witness
        self.last_gain={'eliminated':gain,'before':before,'new_action_witnesses':new_witness,
                        'new_context_witnesses':self._context_witness_count()-old_context,
                        'usable':not denied and self.source.calibrated and pair not in self.conflicts}
        if self._pending is not None:
            _,phase=self._pending
            self.decisions[-1]['gain']=self.last_gain.copy()
            if self.policy=='adaptive' and phase=='action' and self.last_gain['usable']:
                # Low marginal gain is only a transition heuristic, never proof
                # of exhaustion or self-understanding. Denial is not saturation.
                low=(new_witness==0 and gain*3<=max(1,before))
                self.low_gain=self.low_gain+1 if low else 0
            if self.policy=='adaptive' and phase=='context' and self.last_gain['usable']:
                self.last_context=pair[1]
            self._pending=None
        return r

    def _transition(self,phase,reason):
        if self.phase!=phase:
            self.transitions.append({'after_receipts':len(self.receipts),'from':self.phase,'to':phase,'reason':reason})
            self.phase=phase
            self.low_gain=0

    def _rank(self,pair):
        pos=self.index[pair];score=0
        for bank in self.live:
            ones=sum(self.catalog[i][pos] for i in bank);self.work['planning_checks']+=len(bank)
            # Unweighted distinct behavior pairs. No probability calibration.
            score+=ones*(len(bank)-ones)
        return score

    def choose(self):
        """Return one finite local experiment; caller/host decides whether to run it."""
        if self._pending is not None:raise ValueError('await outstanding trial receipt')
        if len(self.receipts)>=self.budget or self.conflicts:return None
        seen={r.pair for r in self.receipts}
        options=[p for p in self.legal if p not in seen]
        if not options:return None
        anchor=self.domain[0]
        step=len(self.receipts)
        phase='joint';reason='joint_disagreement'
        if self.policy=='random':
            selected=self.rng.choice(options);score=None;reason='uniform_legal'
        else:
            # The initial anchor is common for all structured policies; random
            # is also anchored by the campaign, not by any answer labels.
            if step==0 and anchor in options:
                selected=anchor;score=None;phase='anchor';reason='common_anchor'
            else:
                action=[p for p in options if p[1]==anchor[1]]
                context=[p for p in options if p[0]==anchor[0]]
                if self.policy=='action_first':phase='action' if action else 'context' if context else 'joint'
                elif self.policy=='context_first':phase='context' if context else 'action' if action else 'joint'
                elif self.policy=='interleaved':
                    phase=('action' if step%2 else 'context')
                    if phase=='action' and not action:phase='context' if context else 'joint'
                    if phase=='context' and not context:phase='action' if action else 'joint'
                elif self.policy=='adaptive':
                    # A contrast is meaningful only relative to an actual
                    # calibrated observation. Context exploration may create a
                    # new anchor, allowing a return to command investigation.
                    action=[p for p in options if any(p[1]==q[1] for q in self.rows)]
                    context=[p for p in options if any(p[0]==q[0] for q in self.rows)]
                    if not self.rows:
                        self._transition('joint','no_calibrated_anchor')
                    if self.phase=='action' and (self.low_gain>=self.low_gain_limit or not action):
                        reason='low_marginal_gain' if self.low_gain>=self.low_gain_limit else 'observed_action_access_exhausted'
                        self._transition('context',reason)
                    if self.phase=='context':
                        revisit=[p for p in action if p[1]==self.last_context]
                        if self.last_context is not None and revisit and any(self._rank(p)>0 for p in revisit):
                            self._transition('action','new_context_opens_action_disagreement')
                            action=revisit
                        elif not context:
                            self._transition('joint','observed_context_access_exhausted')
                    self.last_context=None
                    phase=self.phase
                candidates=(action if phase=='action' else context if phase=='context' else options) or options
                scores=[self._rank(p) for p in candidates]
                best=max(range(len(candidates)),key=lambda i:scores[i]);selected=candidates[best];score=scores[best]
                reason='behavior_disagreement' if score else 'unmeasured_legal_trial_no_known_disagreement'
        self.decisions.append({'pair':selected,'phase':phase,'reason':reason,'score':score})
        self._pending=(selected,phase)
        return selected

    def self_model(self):
        out={}
        for k,name in enumerate(self.channels):
            witnesses=self._witnesses(k)
            possible=sorted({self.roles[i] for i in self.live[k]})
            if self.conflicts:status='contradictory_observations';conditional=None
            elif not self.rows:status='no_calibrated_evidence';conditional=None
            elif not possible:status='factor_language_refuted';conditional=None
            elif len(possible)>1:status='unresolved';conditional=None
            else:status='conditional_role';conditional=possible[0]
            out[name]={'status':status,'role':conditional,'viable_roles':possible,
                       'witnessed_action_effect':bool(witnesses['action']),
                       'witnessed_context_effect':bool(witnesses['context']),
                       'witnesses':witnesses,'ownership_inferred':False}
        return out

    def forecast(self,channel,pair):
        pair=tuple(pair)
        out={'value':None,'authorization':False,'scope':'declared finite factor language',
             'source_authority_inferred':False,'ownership_inferred':False}
        if channel not in self.channels or pair not in self.index:return dict(out,status='outside_scope')
        if self.conflicts:return dict(out,status='contradictory_observations')
        if not self.rows:return dict(out,status='no_calibrated_evidence')
        k=self.channels.index(channel);bank=self.live[k];pos=self.index[pair]
        self.work['forecast_checks']+=len(bank)
        values={self.catalog[i][pos] for i in bank}
        if not values:return dict(out,status='factor_language_refuted')
        if len(values)>1:return dict(out,status='disputed')
        return dict(out,status='conditional_agreement',value=next(iter(values)))

    def access_model(self):
        """Observed attempt outcomes, never a new or inferred permission grant."""
        report=[]
        for p in self.legal:
            receipts=[r for r in self.receipts if r.pair==p]
            report.append({'pair':p,'successes':sum(not r.denied for r in receipts),
                           'denials':sum(r.denied for r in receipts),
                           'observed_outcome':bool(receipts),'authorization':False})
        return report

    def contrast(self,channel,reference,alternative):
        """Conditional signed effect of changing exactly one port.

        Difference is inferred across the *same* viable model, not by treating
        independently withheld endpoint predictions as zero or unrelated draws.
        No unseen ownership or actual intervention permission is inferred.
        """
        p,q=tuple(reference),tuple(alternative)
        base={'value':None,'authorization':False,'scope':'declared finite factor language',
              'source_authority_inferred':False,'ownership_inferred':False}
        if channel not in self.channels or p not in self.index or q not in self.index or sum(a!=b for a,b in zip(p,q))!=1:
            return dict(base,status='invalid_contrast')
        if self.conflicts:return dict(base,status='contradictory_observations')
        if not self.rows:return dict(base,status='no_calibrated_evidence')
        k=self.channels.index(channel);bank=self.live[k];i,j=self.index[p],self.index[q]
        self.work['contrast_checks']+=len(bank)
        effects={self.catalog[h][j]-self.catalog[h][i] for h in bank}
        if not effects:return dict(base,status='factor_language_refuted')
        if len(effects)>1:return dict(base,status='disputed')
        return dict(base,status='conditional_agreement',value=next(iter(effects)))

    def reflective_channel(self,channel,*,depth=1,work=2_000_000):
        """Feed Stage 1 the same real receipts, not Stage 2's inferred labels.

        The Stage 1 candidate grammar is independent of the factor grammar.
        Any agreement is conditional; no automatic promotion or authority.
        """
        if channel not in self.channels or self.conflicts or not self.rows:
            raise ValueError('no consistent calibrated channel evidence')
        # Symbol IDs are encoded as positions, not numeric causal claims.
        encode=lambda p:(self.actions.index(p[0]),self.contexts.index(p[1]))
        learner=ReflectiveInquiry(tuple(map(encode,self.domain)),(self.source,),
                                   probes=tuple(map(encode,self.legal)),depth=depth,work=work)
        k=self.channels.index(channel)
        for r in self.receipts:
            learner.observe(self.source.name,encode(r.pair),None if r.denied else r.value[k],denied=r.denied)
        while learner.level<learner.depth and not learner.truncated:learner.expand()
        return learner

    def rebind(self,actions,contexts,channels,legal,source,*,budget,policy=None,seed=0):
        """Explicit host epoch change. No old predictions survive as authority.

        Transfer is measured in the campaign by using learned source role counts
        to propose an order, then acquiring fresh target observations. No source
        observations are inherited or silently counted as target evidence.
        """
        return EmbodimentInquiry(actions,contexts,channels,legal,source,budget=budget,
                                 epoch=self.epoch+1,policy=self.policy if policy is None else policy,seed=seed,
                                 low_gain_limit=self.low_gain_limit)

    def evidence(self):
        return {'schema':1,'epoch':self.epoch,'actions':self.actions,'contexts':self.contexts,'channels':self.channels,
                'legal':self.legal,'source':asdict(self.source),'budget':self.budget,'policy':self.policy,
                'catalog_size':len(self.catalog),'catalog_digest':identity(self.catalog),
                'receipts':[asdict(r) for r in self.receipts], 'decisions':deepcopy(self.decisions),
                'transitions':deepcopy(self.transitions),'work':dict(self.work),'self_model':self.self_model(),
                'viable':[sorted(b) for b in self.live],
                'refuted':[[[i,d] for i,d in sorted(b.items())] for b in self.refuted],
                'conflicts':sorted(self.conflicts),'denials':sorted(self.denials),
                'remaining_budget':self.budget-len(self.receipts),'access_model':self.access_model(),
                'permission_inferred':False,'source_authority_inferred':False}


def proposed_transfer_policy(source):
    """Bounded, data-derived port-order proposal, not a learned new method.

    The rule counts directly witnessed effects. It makes no assertion that
    target ports have the same semantics. Equal evidence falls back to joint.
    """
    model=source.self_model()
    a=sum(x['witnessed_action_effect'] for x in model.values())
    c=sum(x['witnessed_context_effect'] for x in model.values())
    policy='joint' if source.conflicts or not source.rows or a==c else 'action_first' if a>c else 'context_first'
    return {'policy':policy,'action_witness_channels':a,'context_witness_channels':c,
            'source_epoch':source.epoch,'source_receipts':len(source.receipts),
            'source_evidence_digest':identity(source.evidence()),'authority_transferred':False}

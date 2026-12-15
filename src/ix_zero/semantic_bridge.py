"""Experience-grounded interpretation, translation and contingent planning.

The language hypothesis space is finite: a word expands to a bounded action
sequence, with either forward or reverse phrase order. Demonstrations expose
observed trajectories, not action translations or hidden state identifiers.
"""
from copy import deepcopy
from itertools import product
from .adaptive import digest
from .structural import data


def contingent_plan(model, starts, goals, *, horizon, work):
    """Construct a finite observation-conditioned policy for all possible starts.

    An observation is read after each action. The policy is verified only on
    the supplied learned deterministic model, not on the external environment.
    """
    n=len(model.outputs)
    starts=tuple(sorted(set(starts))); goals=frozenset(goals)
    if not starts or not goals or any(type(i) is not int or not 0<=i<n for i in (*starts,*goals)):
        raise ValueError('valid belief and goal states required')
    if type(horizon) is not int or not 0<=horizon<=32 or type(work) is not int or work<1:
        raise ValueError('invalid planning grant')
    memo={}; used=0; exhausted=False
    def search(belief, depth):
        nonlocal used,exhausted
        if set(belief)<=goals:return ('done',)
        if depth==0:return None
        key=(belief,depth)
        if key in memo:return memo[key]
        for j,a in enumerate(model.actions):
            if used>=work:exhausted=True;return None
            used+=1; groups={}
            for s in belief:
                t=model.transitions[s][j]; groups.setdefault(model.outputs[t],set()).add(t)
            branches=[]
            for y,states in groups.items():
                sub=search(tuple(sorted(states)),depth-1)
                if sub is None:break
                branches.append((y,sub))
            else:
                ans=('act',a,tuple(branches));memo[key]=ans;return ans
            if exhausted:return None
        memo[key]=None;return None
    for depth in range(horizon+1):
        tree=search(starts,depth)
        if tree is not None:return {'status':'model_policy','policy':tree,'work':used,'horizon':depth,'world_verified':False}
        if exhausted:break
    return {'status':'budget' if exhausted else 'no_model_policy_within_horizon','policy':None,'work':used,'world_verified':False}


def evaluate_policy(model, policy, start, goals, *, horizon):
    """Separate checker of a proposed policy on a concrete model state."""
    s=start
    for _ in range(horizon+1):
        if policy[0]=='done':return s in goals
        if _==horizon or policy[0]!='act' or policy[1] not in model.actions:return False
        s=model.transitions[s][model.actions.index(policy[1])]
        policy=dict(policy[2]).get(model.outputs[s])
        if policy is None:return False
    return False


class SemanticBridge:
    def __init__(self, episode, *, expansion=1):
        if episode.promoted is None:raise ValueError('audited world model required')
        if type(expansion) is not int or not 1<=expansion<=2:raise ValueError('bounded word expansion 1..2')
        self.episode=episode;self.model=episode.promoted;self.model_id=digest(self.model.record());self.expansion=expansion
        self.rows={};self.candidates=();self.work=0;self.status='unexplored';self.scope=None;self.audits=set();self.receipts=[];self.events=[];self.invalid=False

    def valid(self):
        return not self.invalid and self.episode.promoted is not None and digest(self.episode.promoted.record())==self.model_id

    def input(self, raw):
        tokens,history=data(raw)
        if type(tokens) is not tuple or not 1<=len(tokens)<=8 or any(type(t) is not str or not t for t in tokens):raise ValueError('1..8 opaque word tokens required')
        if type(history) is not tuple or any(a not in self.model.actions for a in history):raise ValueError('unknown history action')
        return tokens,history

    @staticmethod
    def translate(candidate,tokens):
        direction,bindings=candidate;lex=dict(bindings)
        if any(t not in lex for t in tokens):return None
        return tuple(a for t in (tokens if direction==1 else tokens[::-1]) for a in lex[t])

    def expected(self,candidate,x):
        tokens,history=x;a=self.translate(candidate,tokens)
        return None if a is None else self.model.trace(a,start=self.model.state(history))

    def fit(self,demonstrations,*,work):
        if not self.valid() or self.scope is not None or self.status=='audited':raise ValueError('fresh or developmental bridge required')
        if type(work) is not int or not 1<=work<=10_000_000:raise ValueError('bounded positive induction grant required')
        new=dict(self.rows)
        for raw,y in demonstrations:
            x=self.input(raw);y=data(y)
            if x in self.audits or x in new and new[x]!=y:raise ValueError('conflicting or sealed demonstration')
            if type(y) is not tuple or not y or y[0]!=self.model.trace(x[1])[-1]:raise ValueError('demonstration start contradicts grounded model')
            new[x]=y
        vocab=sorted({t for x in new for t in x[0]})
        if not vocab or len(vocab)>8 or len(new)>128:raise ValueError('language development scope')
        self.rows=new
        expansions=[()]+[a for k in range(1,self.expansion+1) for a in product(self.model.actions,repeat=k)]
        candidates=[];used=0
        for bindings in product(expansions,repeat=len(vocab)):
            for direction in (1,-1):
                if used>=work:
                    self.candidates=();self.work+=used;self.status='budget';return self.report()
                c=(direction,tuple(zip(vocab,bindings)))
                ok=True
                for x,y in new.items():
                    if used>=work:
                        self.candidates=();self.work+=used;self.status='budget';return self.report()
                    used+=1
                    if self.expected(c,x)!=y:ok=False;break
                if ok:
                    candidates.append(c)
                    if len(candidates)>4096:
                        self.candidates=();self.work+=used;self.status='hypothesis_capacity';return self.report()
        self.candidates=tuple(candidates);self.work+=used
        self.status='candidate' if candidates else 'representation_conflict'
        self.events.append({'event':'fit','rows':len(new),'candidates':len(candidates),'work':used})
        return self.report()

    def propose(self, *, limit=256, strategy=None):
        """Generate an actual discriminating linguistic experiment from ambiguity."""
        if not self.valid() or self.status!='candidate' or len(self.candidates)<2 or self.scope is not None:return None
        if type(limit) is not int or not 1<=limit<=4096:raise ValueError('probe grant')
        limit=min(limit,max(1,100000//len(self.candidates)))
        vocab=tuple(t for t,_ in self.candidates[0][1]); histories=[()]
        # Reachability witnesses from actual developmental observation histories.
        histories.extend(x[1] for x in self.rows)
        histories.extend((a,) for a in self.model.actions)
        histories=list(dict.fromkeys(histories));probes={};count=0
        for k in range(1,4):
            for tokens in product(vocab,repeat=k):
                for h in histories:
                    x=(tokens,h)
                    if x in self.rows or x in self.audits:continue
                    count+=1
                    if count>limit:break
                    col=tuple(self.expected(c,x) for c in self.candidates)
                    if len(set(col))>1:probes[x]=col
                if count>limit:break
            if count>limit:break
        if not probes:return None
        from .developmental_inquiry import score
        # No hidden labels enter this computation; use the full remaining set.
        def features(col):
            from collections import Counter
            sizes=tuple(Counter(col).values());n=len(col)
            return (1000*max(sizes)//n,1000*sum(s*s for s in sizes)//(n*n),1000*(n-len(sizes))//n,1000)
        x=min(probes,key=lambda p:(score(strategy,features(probes[p])),p))
        self.events.append({'event':'propose','input':x,'alternatives':len(set(probes[x]))})
        return x

    def freeze(self):
        if not self.valid() or self.status!='candidate' or self.scope is not None:raise ValueError('no eligible candidate set')
        self.scope={'kind':'semantic_bridge','model':self.model_id,'development':digest(sorted(self.rows.items())),'candidates':digest(self.candidates),'prior_audits':digest(sorted(self.audits))}
        return deepcopy(self.scope)

    def audit(self,authority,receipts,*,minimum=3):
        if self.scope is None or not self.valid():raise ValueError('freeze a current bridge first')
        if type(minimum) is not int or minimum<3:raise ValueError('at least three audit measurements')
        if self.scope['candidates']!=digest(self.candidates) or self.scope['development']!=digest(sorted(self.rows.items())):raise ValueError('frozen interpretation changed')
        accepted=authority.verify(receipts,self.scope);keys=set(next(iter(accepted.values())))
        if len(keys)<minimum or any(set(v)!=keys for v in accepted.values()) or keys & (self.rows.keys()|self.audits):raise ValueError('audit scope overlap or insufficient observations')
        ok=True
        for raw in keys:
            x=self.input(raw);predictions={self.expected(c,x) for c in self.candidates}
            if len(predictions)!=1 or any(v[raw] not in predictions for v in accepted.values()):ok=False
        self.audits.update(keys);self.receipts.append(deepcopy(receipts));self.scope=None
        self.status='audited' if ok else 'audit_rejected'
        if not ok:self.invalid=True
        self.events.append({'event':'audit','accepted':ok,'cases':len(keys)})
        return {'promoted':ok,'actual_source_independence_verified':False}

    def compile(self,raw,*,partial=False):
        if not self.valid():return {'status':'stale_dependency','actions':None}
        if self.status not in ('candidate','audited'):return {'status':self.status,'actions':None}
        x=self.input(raw);alts={self.translate(c,x[0]) for c in self.candidates}
        if None in alts:return {'status':'unknown_vocabulary','actions':None}
        if len(alts)!=1:return {'status':'ambiguous','actions':None,'alternatives':len(alts)}
        a=next(iter(alts));trace=self.model.trace(a,start=self.model.state(x[1]))
        if partial or self.status!='audited':return {'status':'provisional_interpretation','actions':None,'hypothesis':a,'predicted_trace':trace}
        return {'status':'compiled_model_plan','actions':a,'predicted_trace':trace,'model':self.model_id,'world_verified':False}

    def challenge(self,raw,observed):
        if not self.valid():raise ValueError('stale bridge')
        x=self.input(raw);y=data(observed)
        predictions={self.expected(c,x) for c in self.candidates}
        if predictions!={y}:
            self.invalid=True;self.status='withdrawn';self.events.append({'event':'contradiction','input':x,'observed':y})
            return False
        return True

    def report(self):
        return {'status':self.status,'hypotheses':len(self.candidates),'observations':len(self.rows),'work':self.work,'world_current':self.valid(),'model':self.model_id}

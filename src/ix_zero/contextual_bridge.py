"""Context-dependent lexical acquisition from learned behavioral states.

The host supplies opaque word tokens, not meanings. Experiments demonstrate an
utterance and then a learner-chosen suffix. The suffix distinguishes meanings
that have the same immediate observation. Composition re-evaluates a word in
its new behavioral state after each acquired action sequence.
"""
from collections import deque, Counter
from copy import deepcopy
from itertools import product
from .adaptive import digest
from .predictive_grounding import ResourceStop
from .structural import data


class ContextualBridge:
    def __init__(self,episode,tokens,*,expansion=1):
        if episode is None or episode.promoted is None:raise ValueError('audited grounding episode required')
        if not isinstance(tokens,(tuple,list)) or not 1<=len(tokens)<=8 or any(type(t) is not str or not t or len(t)>80 for t in tokens) or len(set(tokens))!=len(tokens):raise ValueError('bounded distinct vocabulary')
        if type(expansion) is not int or not 1<=expansion<=2:raise ValueError('bounded action expansion')
        self.episode=episode;self.model=episode.promoted;self.model_id=digest(self.model.record());self.tokens=tuple(sorted(tokens));self.expansion=expansion
        if len(self.model.outputs)>32 or len(self.model.actions)>8:raise ValueError('context acquisition capacity')
        paths={self.model.initial:()};q=deque([self.model.initial])
        while q:
            s=q.popleft()
            for a,t in zip(self.model.actions,self.model.transitions[s]):
                if t not in paths:paths[t]=paths[s]+(a,);q.append(t)
        self.histories=paths
        self.expansions=((),)+tuple(w for i in range(1,expansion+1) for w in product(self.model.actions,repeat=i))
        self.candidates={(t,s):self.expansions for t in self.tokens for s in sorted(paths)}
        self.rows={};self.denied=set();self.audits=set();self.scope=None;self.status='developing';self.work=0;self.invalid=False;self.events=[]

    def valid(self):return not self.invalid and self.episode.promoted is not None and digest(self.episode.promoted.record())==self.model_id

    def input(self,raw):
        words,h,probe=data(raw)
        if type(words) is not tuple or not 1<=len(words)<=8 or any(type(t) is not str for t in words):raise ValueError('opaque word sequence required')
        if type(h) is not tuple or type(probe) is not tuple or len(h)>64 or len(probe)>32 or any(a not in self.model.actions for a in h+probe):raise ValueError('unavailable contextual history or suffix')
        return words,h,probe

    def _translate(self,x):
        words,h,probe=x;s=self.model.state(h);actions=[]
        for t in words:
            options=self.candidates.get((t,s),())
            if len(options)!=1:return None
            actions.extend(options[0]);s=self.model.state(options[0],start=s)
        return tuple(actions)

    def _prediction(self,x):
        a=self._translate(x)
        return None if a is None else self.model.trace(a+x[2],start=self.model.state(x[1]))

    def _probe(self,work):
        # Actual path witnesses and suffixes come from the learned model.
        # No host-defined context labels or hidden state identities enter.
        suffixes=tuple(dict.fromkeys(((),)+tuple((a,) for a in self.model.actions)+tuple(self.model.suffixes)))
        suffixes=tuple(w for w in suffixes if len(w)<=32)
        best=None;used=0
        for (token,s),options in sorted(self.candidates.items()):
            if len(options)<2:continue
            for probe in suffixes:
                x=((token,),self.histories[s],probe)
                if x in self.rows or x in self.denied or x in self.audits:continue
                if used+len(options)>work:return (None if best is None else best[1]),used
                sig=Counter(self.model.trace(a+probe,start=s) for a in options);used+=len(options)
                if len(sig)<2:continue
                rank=(len(options)**2-sum(v*v for v in sig.values()),-len(x[1])-len(probe))
                if best is None or rank>best[0]:best=(rank,x)
        return (None if best is None else best[1]),used

    def tick(self,measure,*,work,queries):
        if not self.valid() or self.scope is not None or self.status in ('audited','representation_conflict'):raise ValueError('current developmental lexicon required')
        if type(work) is not int or not 1<=work<=2_000_000 or type(queries) is not int or not 1<=queries<=32:raise ValueError('bounded language grant')
        spent=0;requests=[]
        for _ in range(queries):
            if all(len(v)==1 for v in self.candidates.values()):self.status='candidate';break
            x,used=self._probe(work-spent);spent+=used
            if x is None:self.status='budget' if work-spent<max(map(len,self.candidates.values())) else 'unresolved';break
            key=(x[0][0],self.model.state(x[1]));options=self.candidates[key]
            if spent+len(options)>work:self.status='budget';break
            try:y=data(measure(x))
            except (ResourceStop,OSError,ValueError,TypeError):self.denied.add(x);requests.append({'input':x,'status':'denied'});continue
            survivors=tuple(a for a in options if self.model.trace(a+x[2],start=key[1])==y);spent+=len(options)
            self.rows[x]=y;self.candidates[key]=survivors;requests.append({'input':x,'observed':y,'survivors':len(survivors)})
            if not survivors:self.status='representation_conflict';break
            self.status='developing'
        if all(len(v)==1 for v in self.candidates.values()):self.status='candidate'
        self.work+=spent;r={**self.report(),'requests':requests,'tick_work':spent};self.events.append(deepcopy(r));return r

    def report(self):return {'status':self.status if self.valid() else 'stale_dependency','contexts':len(self.candidates),'resolved':sum(len(v)==1 for v in self.candidates.values()),'observations':len(self.rows),'work':self.work,'model':self.model_id}

    def freeze(self):
        if not self.valid() or self.scope is not None or self.status!='candidate':raise ValueError('resolved contextual lexicon required')
        self.scope={'kind':'contextual_bridge','model':self.model_id,'development':digest(sorted(self.rows.items(),key=repr)),'mappings':digest(sorted(self.candidates.items())), 'prior_audits':digest(sorted(self.audits,key=repr))}
        return deepcopy(self.scope)

    def audit(self,authority,receipts):
        if not self.valid() or self.scope is None:raise ValueError('freeze current contextual lexicon')
        if self.scope['development']!=digest(sorted(self.rows.items(),key=repr)) or self.scope['mappings']!=digest(sorted(self.candidates.items())):raise ValueError('frozen contextual mapping changed')
        accepted=authority.verify(receipts,self.scope);keys=set(next(iter(accepted.values())))
        if not 5<=len(keys)<=64 or keys & (self.rows.keys()|self.audits) or any(set(v)!=keys for v in accepted.values()):raise ValueError('fresh disjoint contextual audit required')
        if set(t for x in keys for t in self.input(x)[0])!=set(self.tokens):raise ValueError('audit must cover registered vocabulary')
        checks=[]
        for x in sorted(keys,key=repr):
            p=self._prediction(self.input(x));ys=[v[x] for v in accepted.values()];checks.append({'input':x,'predicted':p,'observed':ys})
        ok=all(c['predicted'] is not None and all(y==c['predicted'] for y in c['observed']) for c in checks)
        scope=self.scope;self.scope=None;self.audits.update(keys);self.status='audited' if ok else 'audit_rejected';self.invalid=not ok
        r={'promoted':ok,'scope':scope,'checks':checks,'actual_source_independence_verified':False};self.events.append(deepcopy(r));return r

    def compile(self,raw):
        if not self.valid():return {'status':'stale_dependency','actions':None}
        if self.status!='audited':return {'status':self.status,'actions':None}
        x=self.input(raw);a=self._translate(x)
        if a is None:return {'status':'unresolved_context_or_word','actions':None}
        return {'status':'compiled_model_plan','actions':a,'predicted_trace':self._prediction(x),'world_verified':False}

    def challenge(self,raw,observed):
        if not self.valid() or self.status!='audited':raise ValueError('current audited contextual lexicon required')
        x=self.input(raw)
        if x in self.audits:raise ValueError('sealed audit input')
        if self._prediction(x)!=data(observed):self.invalid=True;self.status='withdrawn';return {'retained':False}
        return {'retained':True}

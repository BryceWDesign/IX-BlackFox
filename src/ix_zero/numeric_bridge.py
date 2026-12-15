"""Recover unresolved local transition components through structural synthesis.

The continuous learner supplies observed component identities and development
rows. Structural synthesis operates on a role-relative projection of those rows.
Its predictions are independently audited against the original world schema.
"""
from copy import deepcopy
from itertools import permutations, product
from collections import deque
from . import continuous_semantics as cs, grounded_semantics as gs, structural as st
from .adaptive import Meter, digest, synthesize


def numeric_search(observed, meter, literals):
    """Interleave shallow compositions of native structural primitives.

    Exact measured signatures prune development work, not semantic alternatives
    on arbitrary inputs. Both search stages use the same candidate-input grant.
    """
    xs=tuple(observed);target=tuple(observed.values());arg=('arg',)
    atoms=[('get',arg,('const',i)) for i in range(len(xs[0]))]
    atoms += [('const',v) for v in sorted(set(literals)|{-1,0,1,2})]
    ops=('add','sub','mul','min','max','mod','floordiv','xor')
    bank={};hits=[];seen=set()
    def emit(t):
        if t in seen:return True
        if meter.remaining<len(xs):return False
        seen.add(t);sig=meter.run(t,xs,{})
        if sig is None or None in sig or any(type(v) is not int for v in sig):return True
        if sig==target:hits.append(t)
        if sig not in bank:bank[sig]=t
        return True
    def compose(left,right):
        for a,b in product(left,right):
            if a[0]==b[0]=='const':continue
            for op in ops:
                if op in st.COMM and repr(a)>repr(b) and a in right and b in left:continue
                yield (op,a,b)
    for t in atoms:
        if not emit(t):break
    for depth in range(2):
        if hits or meter.remaining<len(xs):break
        left=list(bank.values()) if depth else atoms
        # For the second stage preserve all first-order signatures rather than
        # restricting to candidates with high direct target accuracy.
        streams=[iter(compose(left,atoms)),iter(compose(atoms,left))]
        while streams and meter.remaining>=len(xs):
            live=[]
            for stream in streams:
                try:t=next(stream)
                except StopIteration:continue
                if not emit(t):break
                live.append(stream)
            streams=live
    return tuple(sorted(set(hits),key=lambda t:(st.cost(t),repr(t))))[:36],{'retained_signatures':len(bank),'attempts':meter.used,'exact':len(set(hits))}


class NumericBridge:
    def __init__(self,memory,name):
        self.memory=memory;self.name=name;self.epoch=memory.episodes[name]
        if self.epoch.status!='audited' or name in memory.pending:raise ValueError('audited epoch required')
        self.schema=self.epoch.schema;self.width=self.schema[2]*len(self.schema[3]);self.parents=deepcopy(memory.active.get(name,{}));self.generation=memory.generations[name]
        self.missing=tuple(i for i in range(self.width) if i not in self.parents)
        if not self.missing:raise ValueError('no unresolved components')
        self.parent_id=self.identity();self.observed={k:cs.values(c,y) for k,(c,y) in self.epoch.rows.items()}
        self.terms={};self.scope=None;self.audit_inputs=set();self.events=[];self.promoted={};self.work=0;self.status='unexplored'

    def identity(self):
        return digest({'generation':self.memory.generations.get(self.name),'schema':self.memory.schemas.get(self.name),'parts':self.memory.active.get(self.name,{}),'pending':self.name in self.memory.pending})

    def current(self):
        return self.parent_id==self.identity() and self.status!='withdrawn'

    def raw(self,vector):
        c=next(iter(self.epoch.rows.values()))[0];s,w=deepcopy(c[0]),list(c[1]);refs=[(n,f) for n in c[4] for f in s[n]]
        for (n,f),v in zip(refs,vector):s[n][f]=v
        return [s,w]

    def add(self,raw,y):
        if not self.current() or self.scope is not None or self.status=='audited':raise ValueError('fresh development scope required')
        c=gs.input_case(raw);v=cs.features(c);y=gs.world(y)
        if cs.shape(c)!=self.schema or not cs.valid(c,y):raise ValueError('incompatible observed transition')
        if v in self.memory.audit_inputs.get(self.name,set()) or v in self.audit_inputs:raise ValueError('sealed audit input')
        target=cs.values(c,y)
        prior=self.memory.predict_parts(*raw)
        if any(target[i]!=p for i,p in prior.items()):
            self.memory.challenge(raw,y);self.status='withdrawn';return False
        if v in self.observed and self.observed[v]!=target:self.status='withdrawn';return False
        self.observed[v]=target;self.events.append({'event':'development','input':cs.encode(raw),'observed':cs.encode_world(y)});return True

    def search(self,*,work):
        if not self.current() or self.scope is not None or self.status=='audited':raise ValueError('fresh development scope required')
        if type(work) is not int or not 1<=work<=10_000_000:raise ValueError('bounded positive synthesis grant')
        self.terms={};used=0
        for j,i in enumerate(self.missing):
            grant=(work-used)//(len(self.missing)-j)
            if grant<1:break
            m=Meter(grant);obs={x:y[i] for x,y in self.observed.items()}
            # Derive a small vocabulary of numeric literals from experience;
            # no action-specific operation or target equation is supplied.
            v={n+d for n in obs.values() if abs(n)<=32 for d in (-1,0,1)}
            literals=tuple(n for n in sorted(v) if abs(n)<=32)
            shallow=Meter(max(1,grant//2));terms,detail=numeric_search(obs,shallow,literals);m.used=shallow.used
            if not terms and m.remaining>=len(obs):
                terms,other=synthesize(obs,{},m,depth=5,width=36,extra=tuple(('const',n) for n in literals));detail={'shallow':detail,'general':other}
            used+=m.used
            if terms:self.terms[i]=tuple(terms)
            self.events.append({'event':'search','component':i,'work':m.used,'candidates':terms,'details':detail})
        self.work+=used;self.status='candidate' if self.terms else 'representation_or_search_gap'
        return self.report()

    def propose(self,*,work,limit=64,strategy=None):
        if not self.current() or self.scope is not None or self.status=='audited':raise ValueError('fresh development scope required')
        if type(work) is not int or work<1 or type(limit) is not int or not 1<=limit<=256:raise ValueError('probe grant')
        from .developmental_inquiry import score
        from collections import Counter
        rng_state=self.epoch.rng.getstate()
        try:pool=self.epoch.probes(limit,exclude=set(self.observed)|self.audit_inputs)
        finally:self.epoch.rng.setstate(rng_state)
        best=None;used=0
        for c in pool:
            x=cs.features(c);value=0
            if x in self.observed or x in self.memory.audit_inputs.get(self.name,set()) or x in self.audit_inputs:continue
            for terms in self.terms.values():
                if used+len(terms)>work:break
                used+=len(terms);sizes=tuple(Counter(st.evaluate(t,x,{}) for t in terms).values());n=len(terms)
                value+=score(strategy,(1000*max(sizes)//n,1000*sum(s*s for s in sizes)//(n*n),1000*(n-len(sizes))//n,1000))
            else:
                novelty=min(sum(a!=b for a,b in zip(x,y)) for y in self.observed)
                rank=(value,-novelty,x)
                if best is None or rank<best[0]:best=(rank,x)
                continue
            break
        self.work+=used
        if best is None:return None
        self.events.append({'event':'query','features':best[1],'work':used})
        return self.raw(best[1])

    def freeze(self):
        if not self.current() or not self.terms or self.scope is not None or self.status=='audited':raise ValueError('eligible draft required')
        # Only the simplest development-consistent term is submitted. A failed
        # audit never selects another candidate using the held-out labels.
        self.draft={i:terms[0] for i,terms in self.terms.items()};self.scope={'kind':'numeric_bridge','parent':self.parent_id,'development':digest(sorted(self.observed.items())),'candidate':digest(self.draft),'previous_audits':digest(sorted(self.audit_inputs))}
        return deepcopy(self.scope)

    def audit(self,authority,receipts,*,minimum=3):
        if self.scope is None or not self.current():raise ValueError('frozen current bridge required')
        if type(minimum) is not int or minimum<3:raise ValueError('minimum fresh audit')
        if self.scope['candidate']!=digest(self.draft) or self.scope['development']!=digest(sorted(self.observed.items())):raise ValueError('frozen translation changed')
        sources=authority.verify(receipts,self.scope);keys=set(next(iter(sources.values())))
        if len(keys)<minimum or any(set(s)!=keys for s in sources.values()):raise ValueError('audit coverage')
        checks=dict.fromkeys(self.draft,True);seen=set();evidence=[];contradiction=None
        for raw in sorted(keys):
            c=gs.input_case(cs.decode(raw));x=cs.features(c)
            if cs.shape(c)!=self.schema or x in seen or x in self.observed or x in self.audit_inputs or x in self.memory.audit_inputs.get(self.name,set()):raise ValueError('audit overlap or schema')
            seen.add(x);votes=[gs.world({n:dict(fs) for n,fs in s[raw]}) for s in sources.values()]
            prior=self.memory.predict_parts(c[0],c[1]);valid=all(cs.valid(c,y) and all(cs.values(c,y)[i]==p for i,p in prior.items()) for y in votes)
            if not valid and all(y==votes[0] for y in votes):contradiction=([c[0],c[1]],votes[0])
            for i,t in self.draft.items():checks[i]&=valid and all(st.evaluate(t,x,{})==cs.values(c,y)[i] for y in votes)
            evidence.append({'input':raw,'votes':votes})
        self.audit_inputs.update(seen);self.memory.audit_inputs.setdefault(self.name,set()).update(seen)
        self.promoted={i:t for i,t in self.draft.items() if checks[i]};self.status='audited';self.scope=None
        if contradiction is not None:
            self.memory.challenge(*contradiction);self.promoted={};self.status='withdrawn'
        self.events.append({'event':'audit','checks':checks,'receipts':deepcopy(receipts),'evidence':evidence})
        return self.report()

    def predict(self,state,words):
        if not self.current() or self.status!='audited':return None
        c=gs.input_case([state,words]);x=cs.features(c)
        if cs.shape(c)!=self.schema:return None
        parts=self.memory.predict_parts(state,words);parts.update({i:st.evaluate(t,x,{}) for i,t in self.promoted.items()})
        if set(parts)!=set(range(self.width)) or any(type(v) is not int or abs(v)>gs.MAX_VALUE for v in parts.values()):return None
        if not all(self.memory.usable_origin(r['origin']) for r in self.parents.values()):return None
        out=deepcopy(c[0]);refs=[(n,f) for n in c[4] for f in out[n]]
        for i,(n,f) in enumerate(refs):out[n][f]=parts[i]
        return out

    def challenge(self,raw,y):
        pred=self.predict(*raw);y=gs.world(y)
        if pred is None or pred!=y:
            self.memory.challenge(raw,y);self.status='withdrawn';self.promoted={};self.events.append({'event':'contradiction','input':cs.encode(raw),'observed':cs.encode_world(y)});return False
        return True

    def plan(self,start,goal,*,depth=3,work=10000):
        if type(depth) is not int or not 0<=depth<=8 or type(work) is not int or not 1<=work<=100000:raise ValueError('planning grant')
        start=gs.world(start)
        if not isinstance(goal,dict) or not goal or any(n not in start or not fs or any(f not in start[n] or type(v) is not int for f,v in fs.items()) for n,fs in goal.items()):raise ValueError('goal schema')
        q=deque([(start,[])]);seen={gs.state_key(start)};used=0
        while q:
            x,path=q.popleft()
            if all(x[n][f]==v for n,fs in goal.items() for f,v in fs.items()):return {'status':'model_plan','actions':path,'work':used,'world_verified':False}
            if len(path)>=depth:continue
            for roles in permutations(x,self.schema[2]):
                if used>=work:return {'status':'budget','actions':None,'work':used}
                words=list(roles);words.insert(self.schema[1],self.name);used+=1;y=self.predict(x,words)
                if y is None or gs.state_key(y) in seen:continue
                seen.add(gs.state_key(y));q.append((y,path+[words]))
        return {'status':'no_model_route','actions':None,'work':used}

    def report(self):
        return {'status':self.status,'current':self.current(),'parent':self.parent_id,'retained_components':sorted(self.parents),'unresolved_components':[i for i in self.missing if i not in self.promoted],'candidate_components':sorted(self.terms),'audited_components':sorted(self.promoted),'work':self.work,'observations':len(self.observed),'complete':self.current() and len(self.promoted)==len(self.missing)}

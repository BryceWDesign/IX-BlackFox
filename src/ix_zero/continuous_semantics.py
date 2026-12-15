"""Persistent, component-level investigation of observed object transitions.

Learner-generated interventions are requests, never authority to execute them.
The finite symbolic and exact polynomial families are authored; model choice,
coefficients and counterexamples are acquired from development observations.
Audit receipts are scoped and signed by the existing host Authority. Neither
finite agreement nor registered roots establish universal truth or independence.
"""
from collections import Counter, deque
from copy import deepcopy
from fractions import Fraction
from itertools import combinations_with_replacement, product, permutations
import random
from math import fsum
from . import grounded_semantics as gs
from .adaptive import Authority, digest


def encode(case):
    s,w,*_=gs.input_case(case)
    return [[list((n, list(fs.items()))) for n,fs in s.items()], list(w)]


def decode(x):
    return [{n:dict(fs) for n,fs in x[0]},list(x[1])]


def encode_world(s):
    return [[n,list(fs.items())] for n,fs in gs.world(s).items()]


def shape(c):
    s,w,verb,slot,roles=c
    return verb,slot,len(roles),tuple(next(iter(s.values())))


def features(c):
    s,_,_,_,roles=c
    return tuple(s[n][f] for n in roles for f in s[n])


def values(c,y):
    return tuple(y[n][f] for n in c[4] for f in c[0][n])


def valid(c,y):
    return set(c[0])==set(y) and all(set(c[0][n])==set(y[n]) for n in y) and all(c[0][n]==y[n] for n in y if n not in c[4])


def exact_solve(matrix, target):
    """Unique exact rational solution, or None for ambiguity/inconsistency."""
    if not matrix or len(matrix)!=len(target):return None
    n=len(matrix[0]);a=[list(map(Fraction,row))+[Fraction(y)] for row,y in zip(matrix,target)]
    piv=[];r=0
    for j in range(n):
        k=next((k for k in range(r,len(a)) if a[k][j]),None)
        if k is None:continue
        a[k],a[r]=a[r],a[k];v=a[r][j];a[r]=[x/v for x in a[r]]
        for k in range(len(a)):
            if k!=r and a[k][j]:
                v=a[k][j];a[k]=[x-v*y for x,y in zip(a[k],a[r])]
        piv.append(j);r+=1
    if len(piv)!=n or any(not any(row[:-1]) and row[-1] for row in a):return None
    return tuple(a[i][-1] for i in range(n))


def basis(x,degree):
    return (1,*x,*(x[i]*x[j] for i,j in combinations_with_replacement(range(len(x)),2))) if degree==2 else (1,*x)


def evaluate(expr,c):
    if expr[0]=='guarded':
        tests,yes,no=expr[1:];x=features(c)
        return evaluate(yes if all(x[i]>=t if op=='ge' else x[i]<=t for op,i,t in tests) else no,c)
    if expr[0]=='polynomial':
        degree,terms=expr[1:];b=basis(features(c),degree)
        y=sum((Fraction(num,den)*b[i] for i,num,den in terms),Fraction())
        return int(y) if y.denominator==1 and abs(y)<=gs.MAX_VALUE else None
    y=gs.eval_expr(expr,c[0],c[4]);return y if type(y) is int and abs(y)<=gs.MAX_VALUE else None


def normal_form(expr,refs):
    """Exact finite polynomial identity normalization, not a world-law proof."""
    n=len(refs);zero=(0,)*n
    op,*args=expr
    if op=='field':
        try:i=refs.index(tuple(expr))
        except ValueError:return None
        key=tuple(int(j==i) for j in range(n));return {key:Fraction(1)}
    if op=='const':return {zero:Fraction(args[0])} if args[0] else {}
    if op=='polynomial':
        degree,terms=args;keys=[zero]+[tuple(int(j==i) for j in range(n)) for i in range(n)]
        if degree==2:keys += [tuple(int(k==i)+int(k==j) for k in range(n)) for i,j in combinations_with_replacement(range(n),2)]
        return {keys[i]:Fraction(a,b) for i,a,b in terms if a}
    if op not in ('add','sub'):return None
    a,b=[normal_form(x,refs) for x in args]
    if a is None or b is None:return None
    return combine(a,b,1 if op=='add' else -1)


def combine(a,b,sign=1):
    out=dict(a)
    for k,v in b.items():out[k]=out.get(k,Fraction())+sign*v
    return {k:v for k,v in out.items() if v}


def size(expr):
    if expr[0]=='polynomial':return 2+3*len(expr[2])
    if expr[0]=='guarded':return 1+3*len(expr[1])+size(expr[2])+size(expr[3])
    return 1+sum(size(x) for x in expr[1:] if isinstance(x,(tuple,list)))


class BudgetStop(Exception):pass


class Investigation:
    def __init__(self, memory, name, train, *, radius=30, seed=0):
        if type(radius) is not int or not 2<=radius<=1000:raise ValueError('authorized intervention radius 2..1000')
        if not 2<=len(train)<=128:raise ValueError('2..128 initial observations')
        self.memory=memory; self.name=name;self.radius=radius;self.rng=random.Random(seed)
        self.rows={};self.events=[];self.spent=0;self.limit=0;self.queries=0;self.scope=None;self.draft=None;self.status='investigating'
        self.schema=shape(gs.labelled(train[0])[0]);self.prior=deepcopy(memory.active.get(name,{}));self.old=deepcopy(memory.latest.get(name,{}));self.generation=memory.generations.get(name,0)+1
        if self.schema[0]!=name or len(self.schema[3])*self.schema[2]>6:raise ValueError('matching lexeme and at most six role-relative fields required')
        if name in memory.schemas and self.schema!=memory.schemas[name]:raise ValueError('schema change requires a separate identity')
        for row in train:self.add(row,initial=True)
        self.events.append({'event':'begin','generation':self.generation,'prior':self.old,'train':train})

    def add(self,row,initial=False):
        c=gs.input_case(row[0]);y=gs.world(row[1]);k=features(c)
        if shape(c)!=self.schema:raise ValueError('unsupported transition schema')
        if not valid(c,y):
            self.memory._contradictions(self.name,c,y)
            raise ValueError('nonlocal effect invalidates prior local model')
        if k in self.memory.audit_inputs.get(self.name,set()):raise ValueError('audit feature vector cannot enter development')
        if k in self.rows:
            if values(c,y)!=values(*self.rows[k]):raise ValueError('conflicting development observation')
            if initial:raise ValueError('duplicate role-relative development vector')
            return
        self.rows[k]=(c,y)
        self.memory._contradictions(self.name,c,y)
        if not initial:self.events.append({'event':'observation','input':encode([c[0],c[1]]),'observed':encode_world(y)})

    def tick(self,n=1):
        if self.spent+n>self.limit:raise BudgetStop('candidate evaluation grant exhausted')
        self.spent+=n

    def candidates(self,polynomial=True,reuse=True,piecewise=True):
        entries=list(self.rows.values());d=len(self.schema[3]);targets=tuple(product(range(self.schema[2]),self.schema[3]));refs=tuple(('field',i,f) for i,f in targets)
        constants={-1,0,1,2}
        for i in range(len(targets)):
            vs={values(c,y)[i] for c,y in entries}
            if len(vs)==1:constants.update(vs)
        result={}
        for i,t in enumerate(targets):
            expected=[values(c,y)[i] for c,y in entries];opts={}
            def check(expr,origin=None,prior=False):
                key=digest(expr)
                if key in opts:
                    if origin is None and not opts[key]['prior']:opts[key]['origin']=None
                    return
                self.tick(len(entries))
                if all(evaluate(expr,c)==y for (c,_),y in zip(entries,expected)):
                    opts[key]={'expr':expr,'origin':origin,'prior':prior}
            old=self.old.get(i)
            if reuse and old and (old['origin'] is None or self.memory.has(old['origin'])):check(old['expr'],old['origin'],True)
            # Actual cross-lexeme reuse of compatible, previously audited programs.
            if reuse:
                for other,parts in sorted(self.memory.active.items()):
                    if other==self.name or other in self.memory.pending or self.memory.schemas[other][1:]!=self.schema[1:]:continue
                    for rec in parts.values():check(rec['expr'],rec['id'])
            for expr in gs.expressions(refs,tuple(sorted(constants)),refs[i]):check(expr)
            if polynomial:
                for degree in (1,2):
                    b=[basis(features(c),degree) for c,_ in entries]
                    if len(b)<len(b[0]):continue
                    # Account for matrix operations with an explicit conservative work proxy.
                    self.tick(len(b)*len(b[0])**2)
                    coef=exact_solve(b,expected)
                    if coef is not None:
                        expr=('polynomial',degree,tuple((j,v.numerator,v.denominator) for j,v in enumerate(coef) if v))
                        check(expr)
            if piecewise and not opts and old:
                # Repair a known expression by learning a guard and a replacement
                # branch. No threshold, variable, or branch expression is supplied.
                base=old['expr'];bad=[j for j,(c,_) in enumerate(entries) if evaluate(base,c)!=expected[j]]
                if len(bad)>=2 and len(bad)<len(entries):
                    x=[features(c) for c,_ in entries];good=[j for j in range(len(x)) if j not in bad]
                    alts={}
                    for alt in gs.expressions(refs,tuple(sorted(constants)),refs[i]):
                        if alt[0]=='if':continue
                        self.tick(len(entries));sig=tuple(evaluate(alt,c) for c,_ in entries)
                        if all(sig[j]==expected[j] for j in bad):
                            # Keep alternative functions, not just identical dev
                            # predictions, because they may extrapolate differently.
                            alts[digest(alt)]=(alt,sig)
                    for alt,sig in alts.values():
                        forbid=[j for j in good if sig[j]!=expected[j]]
                        if not forbid:continue
                        guards=[]
                        for col in range(len(refs)):
                            # All changed observations must satisfy a candidate guard.
                            for op in ('ge','le'):
                                lower=max(-self.radius,min(v[col] for v in x))
                                upper=min(self.radius,max(v[col] for v in x))
                                for tval in range(lower,upper+1):
                                    self.tick(len(entries))
                                    test=lambda row:row[col]>=tval if op=='ge' else row[col]<=tval
                                    if not all(test(x[j]) for j in bad):continue
                                    mask=sum(1<<k for k,j in enumerate(forbid) if test(x[j]))
                                    if mask==(1<<len(forbid))-1:continue
                                    pred=(op,col,tval)
                                    if mask==0:check(('guarded',(pred,),alt,base))
                                    else:guards.append((pred,mask))
                        for j,(a,am) in enumerate(guards):
                            for b,bm in guards[j+1:]:
                                self.tick()
                                if a[1]!=b[1] and not am&bm:check(('guarded',(a,b),alt,base))
            result[i]=list(opts.values())
        return result

    def probes(self,count=96,exclude=(),candidates=None):
        """Construct single and joint interventions; no evaluator labels or law."""
        c=next(iter(self.rows.values()))[0];s,w,_,_,roles=c;refs=[(n,f) for n in roles for f in s[n]];n=len(refs);r=self.radius
        base=tuple(max(-r,min(r,v)) for v in features(c));vectors=[];seen=set(self.rows)|self.memory.audit_inputs.get(self.name,set())|set(exclude)
        def add(v):
            v=tuple(v)
            if v not in seen and len(vectors)<count:seen.add(v);vectors.append(v)
        # Test learned candidate thresholds near their decision boundaries.
        # These are learner-generated hypotheses, not evaluator-provided hints.
        if candidates:
            hints=set()
            for opts in candidates.values():
                for opt in opts:
                    expr=opt['expr']
                    if expr[0]=='guarded':hints.add(tuple(expr[1]))
            for tests in sorted(hints):
                for op,i,t in tests:
                    for k in (t-1,t,t+1):
                        if not -r<=k<=r:continue
                        v=list(base)
                        for direction,col,threshold in tests:v[col]=r if direction=='ge' else -r
                        v[i]=k;add(v)
                        if len(vectors)>=count//2:break
                    if len(vectors)>=count//2:break
                if len(vectors)>=count//2:break
        # Global extreme, equality and opposite-sign interventions deliberately
        # challenge assumptions that random or one-coordinate perturbations miss.
        for k in (r,-r,0,1,-1):add([k]*n)
        for i in range(n):
            for k in (r,-r,0,1,-1):
                v=list(base);v[i]=k;add(v)
        for i,j in combinations_with_replacement(range(n),2):
            if i==j:continue
            for a,b in ((r,r),(-r,-r),(r,-r),(-r,r),(0,0)):
                v=list(base);v[i]=a;v[j]=b;add(v)
        for _ in range(count*20):
            if len(vectors)>=count:break
            v=tuple(self.rng.randint(-r,r) for _ in range(n));add(v)
            if len(vectors)>=count:break
        out=[]
        for v in vectors:
            x=deepcopy(s)
            for (obj,f),val in zip(refs,v):x[obj][f]=val
            out.append(gs.input_case([x,list(w)]))
        return out

    def advance(self,measure,*,queries=12,work=10000000,polynomial=True,reuse=True,piecewise=True,probe_count=96):
        if self.scope is not None or self.status in ('audited','abandoned'):raise ValueError('start a new revision after audit or abandonment')
        if type(queries) is not int or not 0<=queries<=128 or type(work) is not int or not 1<=work<=100000000 or type(probe_count) is not int or not 1<=probe_count<=256:raise ValueError('explicit bounded grants required')
        self.limit=self.spent+work;self.draft=None;self.status='investigating'
        try:
            for step in range(queries+1):
                candidates=self.candidates(polynomial=polynomial,reuse=reuse,piecewise=piecewise)
                probes=self.probes(probe_count,candidates=candidates)
                # Compare signatures, not the number of syntactic variants.
                scored={};best={};ambiguous=[]
                for i,opts in candidates.items():
                    signatures={}
                    for opt in opts:
                        self.tick(len(probes));sig=tuple(evaluate(opt['expr'],p) for p in probes)
                        old=signatures.get(sig)
                        rank=lambda o:(not o['prior'],size(o['expr']),o['origin'] is None,digest(o['expr']))
                        if old is None or rank(opt)<rank(old):signatures[sig]=opt
                    scored[i]=signatures
                    if len(signatures)==1 and None not in next(iter(signatures)):best[i]=next(iter(signatures.values()))
                    else:ambiguous.append(i)
                if step==queries or not probes:
                    self.draft=best;self.status='candidate' if best else 'unresolved';break
                def gain(j):
                    # Disagreement drives inquiry, but a separate novelty term
                    # keeps testing even when all surviving candidates agree.
                    score=0.0
                    for sigs in scored.values():
                        if not sigs:continue
                        ct=Counter(s[j] for s in sigs);n=len(sigs);score+=1-fsum((v/n)**2 for v in ct.values())
                    v=features(probes[j]);novel=min(sum(a!=b for a,b in zip(v,x)) for x in self.rows)
                    # Prioritize joint boundary probes on a predictable schedule.
                    return (novel,score) if step==0 or step%5==0 else (score,novel)
                j=max(range(len(probes)),key=gain);p=probes[j];raw=[p[0],list(p[1])]
                self.events.append({'event':'proposal','input':encode(raw),'ambiguous':ambiguous,'score':gain(j)})
                self.queries+=1
                try:self.add([raw,measure(deepcopy(raw))])
                except (ValueError,KeyError,TypeError) as exc:
                    self.status='measurement_rejected';self.events.append({'event':'stop','reason':str(exc)});return self.report()
        except BudgetStop as exc:
            self.status='resource_exhausted';self.events.append({'event':'stop','reason':str(exc)})
        return self.report()

    def report(self):
        return {'status':self.status,'queries':self.queries,'work_proxy':self.spent,'development_rows':len(self.rows),'draft_components':sorted(self.draft or {}),'unresolved_components':sorted(set(range(self.schema[2]*len(self.schema[3])))-set(self.draft or {})),'total_components':self.schema[2]*len(self.schema[3]),'revision':self.generation,'active_components':sorted(self.memory.active.get(self.name,{}))}

    def freeze(self):
        if self.status!='candidate' or not self.draft or self.scope is not None:raise ValueError('no eligible candidate')
        development=digest(sorted((k,values(c,y)) for k,(c,y) in self.rows.items()))
        self.draft={i:o for i,o in self.draft.items() if (self.name,i,digest(o['expr']),development) not in self.memory.rejections}
        if not self.draft:raise ValueError('unchanged development for rejected hypotheses; investigate further')
        self.scope={'kind':'continuous_semantics','name':self.name,'revision':self.generation,'candidate':digest(self.draft),'development':development}
        self.events.append({'event':'freeze','scope':self.scope,'draft':self.draft});return deepcopy(self.scope)

    def audit(self,authority,receipts,*,minimum=3):
        if self.scope is None or not isinstance(authority,Authority):raise ValueError('frozen candidate and host authority required')
        if digest(self.draft)!=self.scope['candidate'] or digest(sorted((k,values(c,y)) for k,(c,y) in self.rows.items()))!=self.scope['development']:raise ValueError('frozen candidate or development changed')
        if type(minimum) is not int or minimum<3:raise ValueError('at least 3 fresh audit inputs')
        accepted=authority.verify(receipts,self.scope);keys=set(next(iter(accepted.values())))
        if len(keys)<minimum or any(set(v)!=keys for v in accepted.values()):raise ValueError('same fresh audit inputs required')
        seen=set();checks={i:True for i in self.draft};evidence=[]
        historical=set().union(*(set(e.rows) for e in self.memory.history if e.name==self.name))|self.memory.monitoring.get(self.name,set())
        for x in sorted(keys):
            c=gs.input_case(decode(x));k=features(c)
            if shape(c)!=self.schema or k in seen or k in self.rows or k in historical or k in self.memory.audit_inputs.get(self.name,set()):raise ValueError('audit vectors must be fresh, distinct and compatible')
            seen.add(k);votes=[gs.world({n:dict(fs) for n,fs in v[x]}) for v in accepted.values()]
            if any(not valid(c,y) for y in votes):checks=dict.fromkeys(checks,False)
            else:
                for i,opt in self.draft.items():checks[i]&=all(evaluate(opt['expr'],c)==values(c,y)[i] for y in votes)
            evidence.append({'input':x,'votes':votes})
        self.memory.audit_inputs.setdefault(self.name,set()).update(seen)
        for i,ok in checks.items():
            if not ok:self.memory.rejections.add((self.name,i,digest(self.draft[i]['expr']),self.scope['development']))
        # Only independently validated components remain active in the new epoch.
        for i in list(self.memory.active.get(self.name,{})):
            if not checks.get(i) or digest(self.memory.active[self.name][i]['expr'])!=digest(self.draft[i]['expr']):self.memory.withdraw(self.name,i)
        retained=[];promoted=[]
        for i,ok in checks.items():
            if not ok:continue
            opt=self.draft[i];origin=opt['origin'];old=self.memory.active.get(self.name,{}).get(i)
            if not self.memory.usable_origin(origin):
                checks[i]=False
                self.memory.withdraw(self.name,i)
                continue
            if old and digest(old['expr'])==digest(opt['expr']):rec=deepcopy(old);retained.append(i)
            else:rec={'id':digest([self.name,self.generation,i,opt['expr']]),'expr':opt['expr'],'origin':origin};promoted.append(i)
            self.memory.active.setdefault(self.name,{})[i]=rec;self.memory.latest.setdefault(self.name,{})[i]=deepcopy(rec)
        self.memory.generations[self.name]=self.generation;self.memory.pending.discard(self.name);self.status='audited';self.scope=None
        self.events.append({'event':'audit','receipts':deepcopy(receipts),'evidence':evidence,'retained':retained,'promoted':promoted,'rejected':[i for i,ok in checks.items() if not ok]})
        return {**self.report(),'retained':retained,'promoted_components':promoted,'rejected':[i for i,ok in checks.items() if not ok],'complete':len(self.memory.active.get(self.name,{}))==self.schema[2]*len(self.schema[3])}


class ContinuousMemory:
    """Independent component records, dependency withdrawal, persistent episodes."""
    def __init__(self):
        self.active={};self.latest={};self.schemas={};self.generations={};self.audit_inputs={};self.pending=set();self.episodes={};self.history=[];self.withdrawals=[];self.rejections=set();self.challenges=[];self.monitoring={}
    def has(self,id):return any(r['id']==id for parts in self.active.values() for r in parts.values())
    def usable_origin(self,id,seen=()):
        if id is None:return True
        if id in seen:return False
        for name,parts in self.active.items():
            for rec in parts.values():
                if rec['id']==id:return name not in self.pending and self.usable_origin(rec['origin'],(*seen,id))
        return False
    def withdraw(self,name,i):
        rec=self.active.get(name,{}).pop(i,None)
        if rec is None:return
        self.withdrawals.append({'name':name,'component':i,'id':rec['id']})
        for other,parts in list(self.active.items()):
            for j,r in list(parts.items()):
                if r['origin']==rec['id']:self.withdraw(other,j)
    def _contradictions(self,name,c,y):
        for i,r in list(self.active.get(name,{}).items()):
            if not valid(c,y) or evaluate(r['expr'],c)!=values(c,y)[i]:self.withdraw(name,i)
    def begin(self,name,train,**opts):
        if not isinstance(name,str) or not isinstance(train,(list,tuple)) or not 2<=len(train)<=128:raise ValueError('name and 2..128 observations required')
        old=self.episodes.get(name)
        if old and old.scope is not None:raise ValueError('audit frozen episode before restart')
        if old and old.status not in ('audited','abandoned'):raise ValueError('resume existing investigation')
        # Validate the full initial batch before mutating active knowledge.
        shape0=shape(gs.labelled(train[0])[0]);keys=set()
        for raw in train:
            c,y=gs.labelled(raw);k=features(c)
            if shape(c)!=shape0 or not valid(c,y) or k in keys or k in self.audit_inputs.get(name,set()):raise ValueError('invalid or overlapping initial measurements')
            keys.add(k)
        ep=Investigation(self,name,train,**opts)
        if old:self.history.append(old)
        self.schemas[name]=ep.schema;self.episodes[name]=ep;self.pending.add(name);return ep
    def abandon(self,name):
        ep=self.episodes[name]
        if ep.scope is not None or ep.status=='audited':raise ValueError('cannot abandon frozen or audited investigation')
        ep.status='abandoned';self.generations[name]=ep.generation;ep.events.append({'event':'abandon'})
    def challenge(self,raw,observed):
        c=gs.input_case(raw);y=gs.world(observed);name=c[2]
        if shape(c)!=self.schemas.get(name):raise ValueError('incompatible challenge')
        if features(c) in self.audit_inputs.get(name,set()):raise ValueError('challenge must be fresh relative to audits')
        n=len(self.withdrawals);self._contradictions(name,c,y)
        if len(self.withdrawals)>n:self.pending.add(name)
        ep=self.episodes.get(name)
        if ep and ep.status not in ('audited','abandoned'):
            if ep.scope is not None:
                ep.events.append({'event':'freeze_cancelled_by_new_evidence','scope':ep.scope});ep.scope=None
            ep.draft=None;ep.status='investigating'
            try:ep.add([raw,observed])
            except ValueError as exc:
                ep.events.append({'event':'development_conflict','reason':str(exc)});self.abandon(name)
        self.challenges.append({'input':encode(raw),'observed':encode_world(y),'withdrawals':deepcopy(self.withdrawals[n:])})
        return self.withdrawals[n:]
    def monitor(self,name,measure,*,queries=4,seed=0,revision_radius=None):
        """Initiate skeptical interventions against an audited model; on a
        contradiction begin a same-name revision with fresh measured rows.
        The host still decides when monitoring runs and authorizes every probe.
        """
        if type(queries) is not int or not 2<=queries<=128:raise ValueError('monitoring grant 2..128')
        old=self.episodes[name]
        if old.status!='audited' or name in self.pending:raise ValueError('complete audited epoch required; use active investigation')
        if len(self.active.get(name,{}))!=old.schema[2]*len(old.schema[3]):raise ValueError('partial model requires revision, not monitoring')
        exclude=self.monitoring.setdefault(name,set());rows=[];changed=False;nonlocal_effect=False
        # Preserve the historical episode's random stream.
        state=old.rng.getstate()
        try:probes=old.probes(min(256,queries*4),exclude)
        finally:old.rng.setstate(state)
        # Revisit previously observed boundary conditions: old development
        # inputs are valid for monitoring drift, but previous audits never are.
        c=next(iter(old.rows.values()))[0];s,w,_,_,roles=c;refs=[(n,f) for n in roles for f in s[n]];r=old.radius
        sentinels=[];seen=set(self.audit_inputs.get(name,set()))
        for v in ((r,)*len(refs),(-r,)*len(refs),(0,)*len(refs),tuple(r if (i//len(old.schema[3]))%2 else -r for i in range(len(refs))),tuple(-r if (i//len(old.schema[3]))%2 else r for i in range(len(refs))),tuple(r if i%2 else -r for i in range(len(refs))),tuple(-r if i%2 else r for i in range(len(refs)))):
            if v in seen:continue
            x=deepcopy(s)
            for (obj,f),value in zip(refs,v):x[obj][f]=value
            sentinels.append(gs.input_case([x,list(w)]));seen.add(v)
        for p in probes:
            if features(p) not in seen:sentinels.append(p);seen.add(features(p))
        for c in sentinels[:queries]:
            raw=[c[0],list(c[1])];prior=self.predict_parts(*raw);y=gs.world(measure(deepcopy(raw)));exclude.add(features(c))
            self.challenge(raw,y);rows.append([raw,y])
            nonlocal_effect |= not valid(c,y)
            changed = changed or not valid(c,y) or any(prior.get(i)!=v for i,v in enumerate(values(c,y)))
        if changed and len(rows)>=2 and not nonlocal_effect:
            ep=self.begin(name,rows,radius=old.radius if revision_radius is None else revision_radius,seed=seed)
            return {'status':'revision_started','observations':len(rows),'report':ep.report()}
        return {'status':'representation_gap' if nonlocal_effect else 'more_evidence_required' if changed else 'consistent_on_monitored_inputs','observations':len(rows)}
    def reinvestigate(self,name,measure,*,queries=6,seed=0):
        """Continue a partly audited investigation without consuming audit labels.
        Preserve earlier development observations, generate fresh interventions,
        and reopen the same identity; no claim that the regime stayed stationary.
        """
        if type(queries) is not int or not 2<=queries<=32:raise ValueError('reinvestigation grant 2..32')
        old=self.episodes[name]
        if old.status!='audited' or len(self.active.get(name,{}))==old.schema[2]*len(old.schema[3]):raise ValueError('partial audited investigation required')
        state=old.rng.getstate()
        try:probes=old.probes(max(queries,96),self.monitoring.get(name,set()),{i:[o] for i,o in (old.draft or {}).items()})
        finally:old.rng.setstate(state)
        fresh=[]
        for c in probes[:queries]:
            raw=[c[0],list(c[1])];y=gs.world(measure(deepcopy(raw)))
            self.challenge(raw,y)
            if not valid(c,y):return {'status':'representation_gap','observations':len(fresh)+1}
            fresh.append([raw,y])
        if len(fresh)<2:return {'status':'more_evidence_required','observations':len(fresh)}
        # Earlier labels are development-only; hold them as provisional evidence
        # for a continuing regime. Keep fresh measurements within the row grant.
        retained=list(old.rows.values())[-(128-len(fresh)):]
        train=[[[c[0],list(c[1])],y] for c,y in retained]+fresh
        e=self.begin(name,train,radius=old.radius,seed=seed)
        return {'status':'revision_started','observations':len(fresh),'retained_development_rows':len(retained),'report':e.report()}
    def predict_parts(self,s,words):
        c=gs.input_case([s,words]);name=c[2]
        if shape(c)!=self.schemas.get(name):return {}
        return {i:evaluate(r['expr'],c) for i,r in self.active.get(name,{}).items()}
    def predict(self,s,words):
        c=gs.input_case([s,words]);name=c[2];parts=self.predict_parts(s,words);refs=[(n,f) for n in c[4] for f in c[0][n]]
        if name in self.pending or len(parts)!=len(refs) or any(v is None for v in parts.values()) or any(not self.usable_origin(r['origin']) for r in self.active.get(name,{}).values()):return None
        out=deepcopy(c[0])
        for i,(n,f) in enumerate(refs):out[n][f]=parts[i]
        return out
    def invariants(self,name):
        """Invent candidate conservation identities from audited programs.
        Equality is exact on the algebraic model; the world remains empirical.
        """
        if name in self.pending:return {'status':'pending_revision','identities':[]}
        _,_,arity,fields=self.schemas[name];refs=tuple(('field',i,f) for i,f in product(range(arity),fields));parts=self.active.get(name,{});out=[]
        for width in (1,2):
            from itertools import combinations
            for indices in combinations(sorted(i for i,r in parts.items() if self.usable_origin(r['origin'])),width):
                lhs={};rhs={};ok=True
                for i in indices:
                    a=normal_form(parts[i]['expr'],refs)
                    if a is None:ok=False;break
                    lhs=combine(lhs,a);rhs=combine(rhs,normal_form(refs[i],refs))
                if ok and lhs==rhs:
                    out.append({'components':indices,'coefficient_certificate':[(k,v.numerator,v.denominator) for k,v in sorted(lhs.items())],'source_ids':[parts[i]['id'] for i in indices]})
        return {'status':'algebraic_model_identities','identities':out,'claim':'exact rational coefficient equality of the acquired expressions, not universal truth about the environment'}
    def plan(self,start,goal,*,depth=3,work=10000):
        if type(depth) is not int or not 0<=depth<=8 or type(work) is not int or not 1<=work<=100000:raise ValueError('planning grant')
        s=gs.world(start)
        if not isinstance(goal,dict) or not goal or any(n not in s or not isinstance(fs,dict) or not fs or any(f not in s[n] or type(v) is not int or abs(v)>gs.MAX_VALUE for f,v in fs.items()) for n,fs in goal.items()):raise ValueError('invalid partial goal')
        q=deque([(s,[])]);seen={gs.state_key(s)};used=0
        while q:
            x,path=q.popleft()
            if all(x[n][f]==v for n,fs in goal.items() for f,v in fs.items()):return {'status':'predicted_goal','actions':path,'work':used}
            if len(path)>=depth:continue
            for name,(_,slot,arity,fields) in sorted(self.schemas.items()):
                if name in self.pending or name in x or tuple(next(iter(x.values())))!=fields or len(self.active.get(name,{}))!=arity*len(fields):continue
                for roles in permutations(x,arity):
                    if used>=work:return {'status':'budget','actions':None,'work':used}
                    w=list(roles);w.insert(slot,name);used+=1;y=self.predict(x,w)
                    if y is None or gs.state_key(y) in seen:continue
                    seen.add(gs.state_key(y));q.append((y,path+[w]))
        return {'status':'no_model_route','actions':None,'work':used}
    def ledger(self):
        return deepcopy({'active':self.active,'latest':self.latest,'schemas':self.schemas,'generations':self.generations,'pending':sorted(self.pending),'withdrawals':self.withdrawals,'challenges':self.challenges,'monitoring_vectors':{n:sorted(xs) for n,xs in self.monitoring.items()},'rejections':sorted(self.rejections),'episodes':[{'name':e.name,'report':e.report(),'events':e.events} for e in self.history+list(self.episodes.values())],'registered_roots_do_not_prove_independence':True})

"""Bounded constructive search over shared integer and grounded role representations.

Search generates executable expression trees, not host code. Observational
signature pruning is relative to disclosed inputs, never proof of equivalence.
A frozen candidate is audited against explicitly declared independent roots;
root declarations are host attestations, not proof of actual independence.
"""
from collections import Counter, deque
from copy import deepcopy
from itertools import product, chain, permutations
from .program_induction import OPS, run, integer, dependencies, macro_depth, candidates as native_programs, propose_revisions
from .grounded_semantics import input_case, input_key, labelled, world, state_key
from .exploration import freeze, digest
from .audit import declared_disjoint

COMMUTATIVE = frozenset(('add','mul','min','max','xor','and','or','eq'))
MAX_ATTEMPTS = 30000


def generate_bank(inputs, *, budget=6000, max_size=5, macros=()):
    """Generate by structural size; preserve cheapest representative per signature.

    All input vectors are unlabeled. No training or audit outputs enter this
    generator. The attempt budget counts generated executable candidates.
    """
    if type(budget) is not int or not 1<=budget<=MAX_ATTEMPTS or type(max_size) is not int or not 1<=max_size<=7:
        raise ValueError('search budget')
    n=len(inputs[0]);levels={};seen=set();bank=[];attempts=0;exhausted=False
    def emit(e,size):
        nonlocal attempts
        if attempts>=budget:return False
        attempts+=1
        sig=tuple(run(('expr',e),x) for x in inputs)
        if sig in seen or all(v is None for v in sig):return True
        seen.add(sig);levels[size].append((e,sig))
        bank.append((size,e,sig))
        return True
    for size in range(1,max_size+1):
        levels[size]=[]
        if size==1:stream=chain((('arg',i) for i in range(n)),(('const',i) for i in (-1,0,1,2)),macros)
        else:
            def generate():
                for op in ('abs','neg'):
                    for e,_ in levels[size-1]:yield (op,e)
                for l in range(1,size-1):
                    r=size-1-l
                    for (a,_),(b,_),op in product(levels[l],levels[r],OPS):
                        if op in COMMUTATIVE and (l,repr(a))>(r,repr(b)):continue
                        yield (op,a,b)
            stream=generate()
        for e in stream:
            if not emit(e,size):exhausted=True;break
        if exhausted:break
    return bank,{'attempts':attempts,'distinct_signatures':len(seen),'budget_exhausted':exhausted,'max_size':max_size}


def _numeric(x):
    x=freeze(x)
    if not isinstance(x,tuple) or not 1<=len(x)<=12:raise ValueError('numeric vector')
    return tuple(map(integer,x))


def _prepare(raw,domain):
    if domain=='integer':return _numeric(raw)
    return input_case(raw)


def _key(case,domain):return case if domain=='integer' else input_key(case)


def _vector(case,domain):
    if domain=='integer':return case
    s,_,_,_,roles=case
    return tuple(s[r][f] for r in roles for f in sorted(s[r]))


def _label(case,raw,domain):
    if domain=='integer':return (integer(raw),)
    _,out=labelled(([case[0],case[1]],raw));s,_,_,_,roles=case
    if any(s[n]!=out[n] for n in s if n not in roles):raise ValueError('nonlocal effect')
    return tuple(out[r][f] for r in roles for f in sorted(s[r]))


def _schema(case,domain):
    if domain=='integer':return (len(case),)
    s,_,verb,slot,roles=case;return (verb,slot,len(roles),tuple(next(iter(s.values()))))


def _nodes(e):
    return 1+sum(_nodes(v) for v in e if isinstance(v,(tuple,list))) if isinstance(e,(tuple,list)) else 0


def _signs(x):return tuple((v>0)-(v<0) for v in x)


def _predict(model,raw):
    domain=model['domain'];c=_prepare(raw,domain)
    if _schema(c,domain)!=freeze(model['schema']):return None
    x=_vector(c,domain)
    if 'observed_sign_patterns' in model and _signs(x) not in {tuple(v) for v in model['observed_sign_patterns']}:return None
    out=tuple(run(('expr',e),x) for e in model['expressions'])
    if any(y is None for y in out):return None
    if domain=='integer':return out[0]
    s,_,_,_,roles=c;result={n:dict(fs) for n,fs in s.items()}
    for (r,f),y in zip(((r,f) for r in roles for f in sorted(s[r])),out):result[r][f]=y
    try:return world(result)
    except ValueError:return None


def inquire(train,pool,audit_sources,*,domain='integer',budget=6000,max_size=5,query_budget=8,provenance=None,active=True,allow_loops=True,_macros=()):
    """One shared synthesis substrate for scalar and grounded transition tasks.

    Single-source/overlapping provenance stays provisional. A disagreement
    blocks promotion; audit labels are never used to select another candidate.
    Only declared-disjoint root evidence is eligible, not verified independence.
    """
    if type(budget) is not int or not 1<=budget<=MAX_ATTEMPTS or type(max_size) is not int or not 1<=max_size<=7:raise ValueError('search budget')
    if domain not in ('integer','grounded') or type(active) is not bool or type(allow_loops) is not bool or type(query_budget) is not int or not 0<=query_budget<=32:raise ValueError('inquiry options')
    if not 2<=len(train)<=128 or len(pool)>256 or not isinstance(audit_sources,dict) or not 1<=len(audit_sources)<=7:raise ValueError('evidence bounds')
    if any(not isinstance(k,str) or not k or len(k)>80 for k in audit_sources):raise ValueError('source identity')
    # Partition inputs only; values of audit sources are not decoded until freeze.
    t=[_prepare(x,domain) for x,_ in train];p=[_prepare(x,domain) for x,_ in pool]
    sources=sorted(audit_sources);first=audit_sources[sources[0]]
    if not 3<=len(first)<=128:raise ValueError('audit bounds')
    a=[_prepare(x,domain) for x,_ in first];cases=t+p+a;keys=[_key(c,domain) for c in cases]
    if len(keys)!=len(set(keys)) or any(_schema(c,domain)!=_schema(t[0],domain) for c in cases):raise ValueError('overlap or schema mismatch')
    for name in sources:
        rows=audit_sources[name]
        if len(rows)!=len(a) or [_key(_prepare(x,domain),domain) for x,_ in rows]!=keys[len(t)+len(p):]:raise ValueError('audit scopes differ')
    roots=provenance or {};independent=declared_disjoint(sources,roots)
    ytrain=[_label(c,y,domain) for c,(_,y) in zip(t,train)];vectors=[_vector(c,domain) for c in cases]
    # program_induction is natively limited to four arguments; reject wider
    # schemas rather than pretending to support them.
    if len(vectors[0])>4:raise ValueError('shared integer interpreter supports at most four fields')
    nout=len(ytrain[0]);viable=[]
    # Reserve a bounded alternative representation budget for two-register
    # transition programs. Only invoke it when the expression search cannot
    # represent at least one measured output. No audit labels have been read.
    loop_budget=budget//2 if allow_loops and len(vectors[0])==2 and budget>=3000 and max_size>=5 else 0
    bank,stats=generate_bank(vectors,budget=budget-loop_budget,max_size=max_size,macros=_macros)
    for j in range(nout):
        viable.append([(size,e,sig) for size,e,sig in bank if all(sig[i]==y[j] for i,y in enumerate(ytrain))])
    stats['loop_attempts']=0;stats['representation_switch']=False
    if loop_budget and any(not v for v in viable):
        stats['representation_switch']=True;seen={sig for _,_,sig in bank}
        for pcode in native_programs(2,allow_loops=True):
            if pcode[0]!='loop':continue
            if stats['loop_attempts']>=budget-stats['attempts']:break
            stats['loop_attempts']+=1
            sig=tuple(run(pcode,x) for x in vectors)
            if sig in seen or all(y is None for y in sig):continue
            seen.add(sig)
            # An inline program is a generated executable representation,
            # not a native host-code call or a prewritten named algorithm.
            for j in range(nout):
                if all(sig[i]==y[j] for i,y in enumerate(ytrain)):viable[j].append((max_size+1,('inline',pcode),sig))
    stats['total_attempts']=stats['attempts']+stats['loop_attempts']
    report={'domain':domain,'search':stats,'queries':[],'audits':[],'initial_alternatives':[len(v) for v in viable],'promoted':False,'model':None,'provenance':{'declared_disjoint':independent,'actual_independence_verified':False,'roots':roots},'candidate':None,'available_macros':[m[1] for m in _macros if m[0]=='call'],'exposed_inputs':[x for x,_ in train]+[x for x,_ in pool]+[x for x,_ in first],'shared_candidate_budget':budget}
    def stop(reason,request):report.update(reason=reason,request=request);return report
    if any(not v for v in viable):return stop('representation_or_budget_gap',{'kind':'alternative_representation_or_search_budget'})
    remaining=list(range(len(t),len(t)+len(p)));observed_indices=set(range(len(t)))
    def gain(i):
        score=0.0
        for v in viable:
            c=Counter(s[i] for _,_,s in v);n=len(v);score+=1-sum((k/n)**2 for k in c.values())
        return score
    for _ in range(min(query_budget,len(p))):
        i=max(remaining,key=gain) if active else remaining[0];g=gain(i)
        if active and not g:break
        label=_label(cases[i],pool[i-len(t)][1],domain);remaining.remove(i);observed_indices.add(i)
        viable=[[(size,e,s) for size,e,s in v if s[i]==label[j]] for j,v in enumerate(viable)]
        report['queries'].append({'input':pool[i-len(t)][0],'observed':label,'gain':g,'remaining':[len(v) for v in viable]})
        if any(not v for v in viable):return stop('contradictory_observation',{'kind':'fresh_scope_or_representation'})
    if any(len(v)>1 for v in viable):
        # Synthesize new interventions by perturbing observed coordinates;
        # propose only unlabeled, fresh input. Do not repurpose frozen audits.
        probes=[];seen=set(keys)
        for c in t[:8]:
            x=_vector(c,domain)
            for j in range(len(x)):
                for value in (0,1,-1,x[j]-1,x[j]+1,-x[j],2*x[j]):
                    if abs(value)>10**6:continue
                    z=x[:j]+(value,)+x[j+1:]
                    if domain=='integer':raw=list(z)
                    else:
                        s,words,_,_,roles=c;out=deepcopy(s)
                        for (r,f),v in zip(((r,f) for r in roles for f in sorted(s[r])),z):out[r][f]=v
                        raw=[out,list(words)]
                    k=_key(_prepare(raw,domain),domain)
                    if k in seen:continue
                    seen.add(k);probes.append((raw,z))
        def probe_gain(z):
            return sum(1-sum((n/len(v))**2 for n in Counter(run(('expr',e),z) for _,e,_ in v).values()) for v in viable)
        best=max(probes,key=lambda r:probe_gain(r[1])) if probes else None
        g=probe_gain(best[1]) if best else 0
        return stop('unresolved_ambiguity',{'kind':'discriminating_observations','proposed_input':best[0] if g else None,'disagreement':g,'audit_inputs_excluded':True})
    # Signatures were deduplicated over every disclosed input. After filtering,
    # a single survivor per output is necessary, not evidence of global uniqueness.
    model={'domain':domain,'schema':_schema(t[0],domain),'expressions':[v[0][1] for v in viable],'sizes':[v[0][0] for v in viable]};model['expanded_tuple_nodes']=[_nodes(e) for e in model['expressions']]
    model['dependencies']=sorted(set().union(*(dependencies(e) for e in model['expressions'])))
    report['candidate']=model
    for i,c in enumerate(a):
        pred=_predict(model,first[i][0]);votes={name:audit_sources[name][i][1] for name in sources}
        measured={name:_label(c,y,domain) for name,y in votes.items()};predicted=None if pred is None else _label(c,pred,domain)
        report['audits'].append({'input':first[i][0],'prediction':pred,'votes':votes,'agreement':len(set(measured.values()))==1,'matches':predicted is not None and all(v==predicted for v in measured.values())})
    if not all(r['matches'] for r in report['audits']):return stop('audit_contradiction',{'kind':'independent_fresh_audit_and_diagnosis'})
    if not independent:return stop('provenance_insufficient',{'kind':'declared_disjoint_independent_observers'})
    observed_indices.update(range(len(t)+len(p),len(cases)))
    model['observed_sign_patterns']=sorted({_signs(vectors[i]) for i in observed_indices})
    model['evidence_digest']=digest({'training':train,'queries':report['queries'],'audits':report['audits'],'roots':roots,'candidate':model})
    report.update(promoted=True,model=model,reason='audited_under_declared_provenance',request=None);return report


class InventiveMemory:
    def __init__(self):self.skills={};self.history=[]
    def learn(self,key,**kwargs):
        if not isinstance(key,str) or not key or len(key)>80 or key in self.skills or len(self.skills)>=128:raise ValueError('skill identity')
        if '_macros' in kwargs:raise ValueError('macros must come from audited memory')
        reuse=kwargs.pop('reuse',True)
        if type(reuse) is not bool:raise ValueError('reuse flag')
        first=kwargs['train'][0][0];arity=len(_vector(_prepare(first,kwargs.get('domain','integer')),kwargs.get('domain','integer')))
        macros=[]
        for source,model in sorted(self.skills.items()):
            if model is None or model['domain']!='integer' or model['schema'][0]!=arity:continue
            e=model['expressions'][0]
            if macro_depth(e)<2 and len(repr(e))<4096:macros.append(('call',source,('expr',e)))
        report=inquire(**kwargs,_macros=tuple(macros[:8]) if reuse else ());self.skills[key]=deepcopy(report['model']);self.history.append({'key':key,'report':deepcopy(report)});return report
    def predict(self,key,raw):
        model=self.skills[key]
        return _predict(model,raw) if model is not None else None
    def revise(self,key,base_key,**kwargs):
        """Generate fresh candidate wrappers from an old executable body.

        This is native bounded revision, not rewriting Python or the evaluator.
        An earlier audited body is a hypothesis; a new audit must validate it.
        """
        if not isinstance(key,str) or not key or len(key)>80 or key in self.skills or len(self.skills)>=128:raise ValueError('skill identity')
        prior=next((r['report'] for r in self.history if r['key']==base_key and 'report' in r),None)
        if not prior or not prior['model'] or prior['model']['domain']!='integer' or prior['model']['schema']!=(2,):raise ValueError('two-register audited base required')
        if set(kwargs)-{'train','pool','audit_sources','provenance','query_budget','budget'}:raise ValueError('revision options')
        used={freeze(x) for x in prior['exposed_inputs']}
        fresh=[x for x,_ in kwargs['train']+kwargs['pool']]+[x for rows in kwargs['audit_sources'].values() for x,_ in rows]
        if any(freeze(x) in used for x in fresh):raise ValueError('revision requires fresh evidence scope')
        e=prior['model']['expressions'][0]
        if macro_depth(e)>=3:raise ValueError('revision composition depth')
        wrappers=tuple(('inline',p) for p in propose_revisions(('expr',e)))
        report=inquire(**kwargs,domain='integer',max_size=1,allow_loops=False,_macros=wrappers)
        report['derived_from']=base_key;report['revision_candidates']=len(wrappers)
        self.skills[key]=deepcopy(report['model']);self.history.append({'key':key,'report':deepcopy(report)});return report

    def detail(self,key,raw):
        model=self.skills[key]
        if model is None:return {'value':None,'reason':'unavailable_or_revoked','request':{'kind':'fresh_scope_or_representation'}}
        c=_prepare(raw,model['domain'])
        if _schema(c,model['domain'])!=freeze(model['schema']):return {'value':None,'reason':'schema_gap','request':{'kind':'alternative_representation'}}
        if _signs(_vector(c,model['domain'])) not in {tuple(v) for v in model['observed_sign_patterns']}:return {'value':None,'reason':'unobserved_sign_regime','request':{'kind':'fresh_boundary_measurements','proposed_input':raw}}
        p=self.predict(key,raw)
        return {'value':p,'reason':'bounded_prediction' if p is not None else 'execution_gap','request':None if p is not None else {'kind':'fresh_scope_or_representation'}}

    def challenge(self,key,raw,observed):
        model=self.skills[key]
        if model is not None:
            c=_prepare(raw,model['domain'])
            if _schema(c,model['domain'])!=freeze(model['schema']):raise ValueError('challenge outside skill schema')
            _label(c,observed,model['domain'])
            if _signs(_vector(c,model['domain'])) not in {tuple(v) for v in model['observed_sign_patterns']}:
                result={'consistent':None,'prediction':None,'observed':observed,'withdrawn':[],'reason':'outside_evidence_scope','request':{'kind':'fresh_boundary_measurements'}};self.history.append({'key':key,'challenge':deepcopy(result)});return result
        pred=self.predict(key,raw);ok=pred is not None and pred==observed
        withdrawn=[]
        if not ok:
            pending=[key]
            while pending:
                name=pending.pop()
                if name in withdrawn:continue
                self.skills[name]=None;withdrawn.append(name)
                pending.extend(k for k,v in self.skills.items() if v is not None and name in v['dependencies'])
        result={'consistent':ok,'prediction':pred,'observed':observed,'withdrawn':sorted(withdrawn)};self.history.append({'key':key,'challenge':result});return result

    def plan(self,start,goal,*,max_depth=4,state_budget=10000):
        """Plan in a bounded world with retained, audited grounded inventions.

        Paths are predicted, not externally executed. Enumerate alternative
        role bindings, minimize action count, and preserve all constraints.
        """
        s=world(start)
        if type(max_depth) is not int or not 0<=max_depth<=8 or type(state_budget) is not int or not 1<=state_budget<=20000:raise ValueError('planning budget')
        if not isinstance(goal,dict) or not goal or any(n not in s or not isinstance(fs,dict) or not fs or any(f not in s[n] or type(v) is not int for f,v in fs.items()) for n,fs in goal.items()):raise ValueError('partial goal')
        actions=[]
        for key,m in sorted(self.skills.items()):
            if not m or m['domain']!='grounded':continue
            verb,slot,arity,fields=m['schema']
            if verb in s or tuple(next(iter(s.values())))!=tuple(fields):continue
            for roles in permutations(s,arity):
                words=list(roles);words.insert(slot,verb);actions.append((key,words))
                if len(actions)>4096:raise ValueError('action catalogue budget')
        q=deque([(s,[])]);seen={state_key(s)};expanded=0;attempts=0
        while q and expanded<state_budget:
            x,path=q.popleft();expanded+=1
            if all(x[n][f]==v for n,fs in goal.items() for f,v in fs.items()):return {'status':'predicted_goal','path':path,'predicted':x,'expanded':expanded,'attempts':attempts}
            if len(path)>=max_depth:continue
            for key,words in actions:
                if attempts>=200000:return {'status':'budget','path':None,'expanded':expanded,'attempts':attempts}
                attempts+=1;y=self.predict(key,[x,words])
                if y is None:continue
                k=state_key(y)
                if k not in seen:
                    if len(seen)>=state_budget:return {'status':'budget','path':None,'expanded':expanded,'attempts':attempts}
                    seen.add(k);q.append((y,path+[{'skill':key,'words':words}]))
        return {'status':'budget' if q else 'no_supported_path','path':None,'expanded':expanded,'attempts':attempts}

"""Native variable-length representation synthesis and reusable structural macros.

Data-only interpreter. All candidate construction uses a finite, generic grammar;
learned programs extend it. No host execution, audit feedback, or arbitrary code.
"""
from collections import Counter
from copy import deepcopy
from itertools import product
from .audit import declared_disjoint
from .exploration import digest

LIMIT = 10**9
UNARY = ('length','first','last','tail','reverse','flatten','unique','neg','abs','not')
BINARY = ('add','sub','mul','mod','eq','lt','concat','append','pair','zip','get')
REDUCERS = ('add','mul','min','max','concat','append')
COMM = {'add','mul','eq','min','max'}


def data(x):
    """Validate and normalize a bounded tree, including heterogeneous lists."""
    count=0
    def visit(v,d):
        nonlocal count
        count+=1
        if count>256 or d>8:raise ValueError('structured value size/depth')
        if type(v) is int and abs(v)<=LIMIT:return v
        if type(v) is str and len(v)<=80:return v
        if type(v) in (list,tuple) and len(v)<=64:return tuple(visit(a,d+1) for a in v)
        raise ValueError('unsupported structured value')
    return visit(x,0)


def checked(v):
    try:return data(v)
    except ValueError:return None


def operation(op,a,b=None):
    if a is None:return None
    seq=type(a) is tuple
    if op=='length':return len(a) if seq else None
    if op=='first':return a[0] if seq and a else None
    if op=='last':return a[-1] if seq and a else None
    if op=='tail':return a[1:] if seq else None
    if op=='reverse':return a[::-1] if seq else None
    if op=='flatten':return tuple(v for t in a for v in t) if seq and all(type(t) is tuple for t in a) else None
    if op=='unique':return tuple(dict.fromkeys(a)) if seq else None
    if op=='neg':return -a if type(a) is int else None
    if op=='abs':return abs(a) if type(a) is int else None
    if op=='not':return 1-a if type(a) is int and a in (0,1) else None
    if b is None:return None
    if op=='eq':return int(type(a) is type(b) and a==b)
    if op=='pair':return (a,b)
    if op=='concat':return a+b if seq and type(b) is tuple else None
    if op=='append':return a+(b,) if seq else None
    if op=='zip':return tuple(zip(a,b)) if seq and type(b) is tuple and len(a)==len(b) else None
    if op=='get':return a[b] if seq and type(b) is int and 0<=b<len(a) else None
    if type(a) is not int or type(b) is not int:return None
    if op=='add':return a+b
    if op=='sub':return a-b
    if op=='mul':return a*b
    if op=='mod':return a%b if b>0 else None
    if op=='lt':return int(a<b)
    if op=='le':return int(a<=b)
    if op=='floordiv':return a//b if b else None
    if op=='xor':return a^b
    if op=='min':return min(a,b)
    if op=='max':return max(a,b)
    raise ValueError('unknown structural operator')


def evaluate(term,x,library,*,fuel=8192):
    """A bounded pure interpreter. Invalid operations abstain, never mutate."""
    left=fuel
    def go(t,root,item,depth):
        nonlocal left
        left-=1
        if left<0 or depth>32:return None
        op=t[0]
        if op=='arg':return root
        if op=='item':return item
        if op=='const':return t[1]
        if op=='tuple':
            vs=tuple(go(v,root,item,depth+1) for v in t[1:])
            return None if None in vs else checked(vs)
        if op=='if':
            pred=go(t[1],root,item,depth+1)
            return go(t[2] if pred else t[3],root,item,depth+1) if type(pred) is int and pred in (0,1) else None
        if op=='schema':
            def schema(v):
                return tuple('int' if type(a) is int else 'str' if type(a) is str else '?' for a in v) if type(v) is tuple else None
            if schema(root)!=tuple(t[1]):return None
            v=go(t[3],root,item,depth+1)
            return v if schema(v)==tuple(t[2]) else None
        if op=='apply':
            arg=go(t[1],root,item,depth+1)
            return None if arg is None else go(t[2],arg,None,depth+1)
        if op=='call':
            m=library.get(t[1]);arg=go(t[2],root,item,depth+1)
            return None if m is None or arg is None else go(m['term'],arg,None,depth+1)
        a=go(t[1],root,item,depth+1)
        if a is None:return None
        if op in ('scan','history_scan'):
            if type(a) is not tuple:return None
            state=go(t[2],root,item,depth+1);out=[]
            if state is None:return None
            initial=state
            lag=0 if op=='scan' else go(t[3],root,item,depth+1)
            if type(lag) is not int or not 0<=lag<=64:return None
            step=t[3] if op=='scan' else t[4]
            for i,v in enumerate(a):
                context=checked((state,v,i,*(a[i-j] if i>=j else initial for j in range(1,lag+1))))
                if context is None:return None
                state=go(step,context,None,depth+1)
                if state is None:return None
                out.append(state)
            return checked(tuple(out))
        if op in ('map','filter','group','fold'):
            if type(a) is not tuple:return None
            out=[];groups={}
            if op=='fold':
                acc=t[3]
                for v in a:
                    left-=1
                    if left<0:return None
                    acc=checked(operation(t[2],acc,v))
                    if acc is None:return None
                return acc
            for v in a:
                r=go(t[2],root,v,depth+1)
                if r is None:return None
                if op=='map':out.append(r)
                elif op=='filter':
                    if type(r) is not int or r not in (0,1):return None
                    if r:out.append(v)
                else:groups.setdefault(r,[]).append(v)
            return checked(tuple(tuple(g) for g in groups.values()) if op=='group' else tuple(out))
        b=None if len(t)==2 else go(t[2],root,item,depth+1)
        return checked(operation(op,a,b))
    try:return go(term,data(x),None,0)
    except (ValueError,TypeError,IndexError,RecursionError):return None


def cost(t):
    op=t[0]
    if op in ('arg','item','const'):return 1
    if op=='call':return 1+cost(t[2])
    if op=='fold':return 2+cost(t[1])
    return 1+sum(cost(v) for v in t[1:])


def dependencies(t):
    op=t[0]
    if op in ('arg','item','const'):return set()
    if op=='call':return {t[1]}|dependencies(t[2])
    if op=='fold':return dependencies(t[1])
    return set().union(*(dependencies(v) for v in t[1:]))


def local_terms(library,reuse,constants):
    """Generic element expressions, not task-specific transformation rules."""
    i=('item',);atoms=[i]+[('const',c) for c in constants]
    first=[i]+[(op,i) for op in UNARY]
    if reuse:first += [('call',k,i) for k,m in sorted(library.items()) if m is not None and m['generation']<5]
    first += [(op,a,b) for a,b in product(atoms,repeat=2) for op in BINARY if i in (a,b) and (op not in COMM or repr(a)<=repr(b))]
    # Construct predicates over newly formed views, e.g. parity or group keys.
    more=[(op,t,('const',c)) for t in first if t[0] not in ('eq','lt') for c in constants if type(c) in (int,str) for op in ('eq','lt')]
    return sorted(set(first+more),key=lambda t:(cost(t),repr(t)))


def search(xs,known,library,*,budget,stages,reuse,width):
    """Progressive bounded search; one candidate execution count per input.

    Semantic signatures are computed only on training and unlabelled pool inputs.
    Keep multiple syntax aliases per signature; signatures are not universal proofs.
    Search never reads an audit input or label.
    """
    # Learn opaque symbolic constants from observed inputs and fitting outputs,
    # never from audit or unqueried output labels.
    def atoms(v):
        if type(v) is tuple:
            for a in v:yield from atoms(a)
        else:yield v
    symbols=sorted({a for v in list(xs)+list(known.values()) for a in atoms(v) if type(a) is str})[:8]
    constants=(0,1,2,-1,(),*symbols)
    lambdas=local_terms(library,reuse,constants);seen=set();signatures=Counter();rows=[];attempts=0;invalid=0;levels=[]
    def emit(t):
        nonlocal attempts,invalid
        if attempts>=budget or t in seen:return
        seen.add(t);attempts+=1
        sig=tuple(evaluate(t,x,library) for x in xs)
        if any(y is None for y in sig):invalid+=1;return
        if signatures[sig]>=2:return
        signatures[sig]+=1;rows.append((t,sig))
    def exact():return [(t,s) for t,s in rows if all(s[i]==v for i,v in known.items())]
    def quality(r):
        t,s=r
        return (-sum(s[i]==v for i,v in known.items()),cost(t),repr(t))
    emit(('arg',))
    for c in constants:emit(('const',c))
    for stage in range(1,stages+1):
        start=attempts
        # Preserve diverse structural types, including intermediate representations
        # that are not directly similar to target labels.
        ranked=sorted(rows,key=quality)
        by_kind={}
        for r in ranked:
            sig=r[1];kind=tuple(type(v).__name__ for v in sig)
            group=by_kind.setdefault(kind,[])
            if len(group)<width:group.append(r)
        base=sorted([r for group in by_kind.values() for r in group],key=quality)
        base=base[:width*4]
        # Always retain the original input and all seed constants as operands.
        base=list(dict.fromkeys(rows[:1+len(constants)]+base))
        before=len(rows)
        # Round-robin across structure, binary, higher-order and learned families.
        def unary():
            for t,_ in base:
                for op in UNARY:yield (op,t)
                if reuse:
                    for k,m in sorted(library.items()):
                        if m is not None and m['generation']<5:yield ('call',k,t)
        def binary():
            for (a,_),(b,_) in product(base,repeat=2):
                for op in BINARY:
                    if op not in COMM or repr(a)<=repr(b):yield (op,a,b)
        def higher():
            seqs=[t for t,s in base if all(type(v) is tuple for v in s)]
            for body in lambdas:
                for t in seqs:
                    for op in ('map','filter','group'):yield (op,t,body)
        def fold():
            for t,s in base:
                if all(type(v) is tuple for v in s):
                    for op in REDUCERS:
                        for c in (0,1,()):yield ('fold',t,op,c)
        streams=[iter(f()) for f in (unary,binary,higher,fold)]
        cap=min(budget, start+max(1,(budget-start)//(stages-stage+1)))
        while streams and attempts<cap:
            remaining=[]
            for stream in streams:
                if attempts>=cap:break
                try:emit(next(stream));remaining.append(stream)
                except StopIteration:pass
            streams=remaining
        levels.append({'stage':stage,'attempts':attempts-start,'retained':len(rows)-before,'exact':len(exact())})
        # If candidates fit, keep exploring the requested stages. This avoids
        # treating the first representable answer as a sufficient explanation.
        if attempts>=budget:break
    return sorted(exact(),key=quality),{'attempts':attempts,'invalid':invalid,'retained':len(rows),'stages':levels,'candidate_input_evaluations':attempts*len(xs),'fuel_per_evaluation':8192}


def discover(xs,known,library,*,budget,stages,reuse,width,decomposition_depth):
    """Investigate an inferred positional decomposition before final selection.

    Equal-length input/output is evidence for a possible elementwise mapping,
    not a declaration of its semantics. Form a lower-depth subproblem from
    known labels, synthesize it recursively, then evaluate the lifted proposal
    against the original examples. Different-length tasks retain base search.
    Every child candidate and lifted validation consumes the episode budget.
    """
    lifted=[];spent=0;lift_evaluations=0;child_evaluations=0;alignments=[]
    def align(reverse):
        child_rows={}
        for i,y in sorted(known.items()):
            x=xs[i]
            if type(x) is not tuple or type(y) is not tuple or len(x)!=len(y):return {},'shape_mismatch'
            for u,v in zip(x,y[::-1] if reverse else y):
                if u in child_rows and child_rows[u]!=v:return {},'inconsistent_element_relation'
                child_rows[u]=v
        return child_rows,'eligible' if 3<=len(child_rows)<=64 else 'insufficient_or_excessive_distinct_elements'
    if decomposition_depth and budget>=256:
        # First test the positional hypothesis. If it does not yield an exact
        # lifted explanation, investigate a different alignment. The latter is
        # a generic sequence symmetry, not a task-specific reference answer.
        for reverse in (False,True):
            if lifted:break
            child_rows,status=align(reverse)
            record={'hypothesis':'reversed_alignment' if reverse else 'positional_map','status':status,'subproblem_observations':len(child_rows)};alignments.append(record)
            if status!='eligible':continue
            allocation=min(budget//2,budget*3//4-spent)
            if allocation<64:record['status']='resource_limit';continue
            sub,child_stats=discover(list(child_rows),dict(enumerate(child_rows.values())),library,budget=allocation,stages=stages,reuse=reuse,width=width,decomposition_depth=decomposition_depth-1)
            spent+=child_stats['attempts'];child_evaluations+=child_stats['candidate_input_evaluations'];count=0;good=0
            for term,_ in sub[:min(32,(budget-spent)//4)]:
                t=('map',('arg',),('apply',('item',),term))
                if reverse:t=('reverse',t)
                spent+=1;lift_evaluations+=len(xs);count+=1
                sig=tuple(evaluate(t,x,library) for x in xs)
                if all(v is not None for v in sig) and all(sig[i]==y for i,y in known.items()):lifted.append((t,sig));good+=1
            record.update(child=child_stats,lift_attempts=count,lift_exact=good,status='lifted' if good else 'no_exact_lift')
    base,stats=search(xs,known,library,budget=budget-spent,stages=stages,reuse=reuse,width=width)
    if alignments:
        stats['decomposition']=alignments
        stats['attempts']+=spent
        stats['candidate_input_evaluations']+=child_evaluations+lift_evaluations

    candidates=dict(base+lifted)
    return sorted(candidates.items(),key=lambda r:(cost(r[0]),repr(r[0]))),stats


FLAT_PREFIX = 'flat:'


def translate_flat(model):
    """Lossless expression/tree translation on supported bounded tuple inputs.

    Import only promoted flat models, preserving their named dependencies. The
    structural interpreter meters translated instructions with the same fuel as
    native structural terms; deeper programs may abstain under its limits.
    """
    def arg(i):return ('get',('arg',),('const',i))
    def expr(e):
        if e[0]=='arg':return arg(e[1])
        if e[0]=='const':return ('const',e[1])
        if e[0]=='call':return ('get',('call',FLAT_PREFIX+e[1],('tuple',*(arg(i) for i in e[3]))),('const',e[2]))
        return (e[0],expr(e[1]),expr(e[2]))
    def tree(t):
        if t[0]=='leaf':return ('tuple',*(expr(e) for e in t[1]))
        return ('if',expr(t[1]),tree(t[2]),tree(t[3]))
    return {'term':('schema',tuple(model['input_types']),tuple(model['output_types']),tree(model['tree'])),
            'generation':model['generation'],'dependencies':[FLAT_PREFIX+k for k in model['dependencies']]}


class StructuralMemory:
    def __init__(self,flat_memory=None):self.models={};self.history=[];self.flat_memory=flat_memory

    def library(self):
        out=dict(self.models)
        if self.flat_memory is not None:
            out.update({FLAT_PREFIX+k:translate_flat(m) for k,m in self.flat_memory.models.items() if m is not None})
        return out

    def invalidate_external(self,keys):
        """Withdraw descendants of invalidated flat productions, transitively."""
        roots={FLAT_PREFIX+k for k in keys};withdrawn=[]
        while True:
            affected=sorted(k for k,m in self.models.items() if m is not None and roots.intersection(m['dependencies']))
            if not affected:break
            for k in affected:self.models[k]=None
            withdrawn.extend(affected);roots.update(affected)
        if withdrawn:self.history.append({'external_withdrawal':sorted(keys),'withdrawn':withdrawn})
        return withdrawn

    def learn(self,key,train,pool,audit_sources,*,provenance,budget=6000,stages=2,width=16,query_budget=2,reuse=True,decomposition_depth=2,active=True,random_seed=0):
        if not isinstance(key,str) or not 1<=len(key)<=80 or key.startswith(FLAT_PREFIX) or key in self.models or len(self.models)>=32:raise ValueError('structural key/capacity')
        for v,lo,hi in ((budget,64,30000),(stages,1,4),(width,4,48),(query_budget,0,16),(decomposition_depth,0,3)):
            if type(v) is not int or not lo<=v<=hi:raise ValueError('structural search limits')
        if type(active) is not bool or type(reuse) is not bool or type(random_seed) is not int:raise ValueError('structural search policy')
        import random
        rng=random.Random(random_seed)
        def rows(raw,lo,hi):
            if not lo<=len(raw)<=hi:raise ValueError('structural observation count')
            result={data(x):data(y) for x,y in raw}
            if len(result)!=len(raw):raise ValueError('duplicate structural input')
            return result
        tr=rows(train,3,32);po=rows(pool,0,64)
        if not isinstance(audit_sources,dict) or not 2<=len(audit_sources)<=7 or any(not isinstance(k,str) or not k or len(k)>80 for k in audit_sources):raise ValueError('structural audit sources')
        au={k:rows(v,3,32) for k,v in sorted(audit_sources.items())};first=next(iter(au.values()))
        if any(set(v)!=set(first) for v in au.values()) or set(tr)&set(po) or set(tr)&set(first) or set(po)&set(first):raise ValueError('overlapping or mismatched structural evidence')
        xs=list(tr)+list(po);known={i:y for i,y in enumerate(tr.values())};available=list(range(len(tr),len(xs)))
        library=self.library()
        candidates,stats=discover(xs,known,library,budget=budget,stages=stages,reuse=reuse,width=width,decomposition_depth=decomposition_depth)
        trace=[];rounds=[stats]
        for _ in range(min(query_budget,len(available))):
            def score(i):
                c=Counter(s[i] for _,s in candidates)
                return len(candidates)**2-sum(v*v for v in c.values()),min(abs(cost_value(xs[i])-cost_value(xs[j])) for j in known)
            i=max(available,key=score) if active else rng.choice(available);trace.append({'input':xs[i],'score':score(i),'candidate_count':len(candidates),'candidate_digest':digest([t for t,_ in candidates]),'label':po[xs[i]]})
            known[i]=po[xs[i]];available.remove(i)
            candidates=[(t,s) for t,s in candidates if s[i]==known[i]]
            # If the surviving space is empty, reconsider pruning using the new
            # fitting evidence, never audit feedback. Account for all attempts.
            if not candidates:
                candidates,stats=discover(xs,known,library,budget=budget,stages=stages,reuse=reuse,width=width,decomposition_depth=decomposition_depth);rounds.append(stats)
        term=candidates[0][0] if candidates else None
        deps=sorted(dependencies(term)) if term else []
        candidate=None if term is None else {'term':term,'cost':cost(term),'dependencies':deps,'generation':1+max((library[k]['generation'] for k in deps),default=0)}
        audits=[];reason='structural_search_gap';promoted=False
        if candidate:
            reason='provenance_insufficient'
            if declared_disjoint(au,provenance):
                for x in first:
                    p=evaluate(term,x,library);votes={k:v[x] for k,v in au.items()}
                    audits.append({'input':x,'prediction':p,'votes':votes,'accepted':p is not None and all(p==v for v in votes.values())})
                promoted=all(r['accepted'] for r in audits);reason='validated' if promoted else 'audit_contradiction'
        self.models[key]=deepcopy(candidate) if promoted else None
        request=None if promoted else {'kind':{'structural_search_gap':'expand_representation_search_or_supply_new_observations','provenance_insufficient':'independent_measurements_required','audit_contradiction':'fresh_evidence_and_new_learning_episode_required'}[reason],'observed_input_depth':max(map(tree_depth,xs)),'observed_output_depth':max(map(tree_depth,known.values()))}
        report={'key':key,'candidate':candidate,'promoted':promoted,'reason':reason,'request':request,'queries':trace,'audits':audits,'actual_independence_verified':False,'search_rounds':rounds,'total_attempts':sum(r['attempts'] for r in rounds),'search_policy':{'active':active,'random_seed':random_seed,'decomposition_depth':decomposition_depth,'budget_per_round':budget,'stages':stages,'width':width,'reuse':reuse},'alternatives':len(candidates),'representation_id':digest(candidate) if promoted else None}
        self.history.append(deepcopy(report));return deepcopy(report)

    def predict(self,key,x):
        m=self.models[key]
        return None if m is None else evaluate(m['term'],x,self.library())

    def challenge(self,key,x,observed):
        expected=data(observed);pred=self.predict(key,x);consistent=pred is not None and pred==expected;withdrawn=[]
        if not consistent:
            pending={key}
            while pending:
                k=min(pending);pending.remove(k)
                if self.models[k] is None:continue
                self.models[k]=None;withdrawn.append(k)
                pending.update(n for n,m in self.models.items() if m is not None and k in m['dependencies'])
        report={'key':key,'prediction':pred,'observed':expected,'consistent':consistent,'withdrawn':withdrawn}
        self.history.append(deepcopy(report));return report


def cost_value(x):return 1+sum(map(cost_value,x)) if type(x) is tuple else 1

def tree_depth(x):return 1+max(map(tree_depth,x),default=0) if type(x) is tuple else 0

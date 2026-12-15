"""Evidence-gated, self-extending representation language for mixed tuples.

The learner synthesizes joint conditional programs from observations, abstracts
validated programs into new callable productions and searches new argument
bindings. No Python execution, oracle access or evaluator changes. Finite typed
substrate and explicit search limits; not unrestricted semantic invention.
"""
from collections import Counter
from copy import deepcopy
from functools import lru_cache
from itertools import product, permutations
import random
from .exploration import digest, freeze
from .audit import declared_disjoint

MAX_VALUE = 10**9
OPS = ('mod', 'add', 'sub', 'mul', 'min', 'max', 'floordiv', 'xor')
COMM = frozenset(('add', 'mul', 'min', 'max', 'xor'))


def vector(x):
    x = freeze(x)
    if not isinstance(x, tuple) or not 1 <= len(x) <= 8 or any(type(v) not in (int, str) for v in x):
        raise ValueError('mixed scalar tuple required')
    return x


def types(x):
    return tuple('int' if type(v) is int else 'str' for v in x)


def binary(op, a, b):
    if a is None or b is None:
        return None
    if op == 'eq':
        return int(type(a) is type(b) and a == b)
    if type(a) is not int or type(b) is not int:
        return None
    if op == 'lt': return int(a < b)
    if op == 'le': return int(a <= b)
    if op == 'add': v = a+b
    elif op == 'sub': v = a-b
    elif op == 'mul': v = a*b
    elif op == 'min': v = min(a,b)
    elif op == 'max': v = max(a,b)
    elif op == 'mod': v = a%b if b>0 else None
    elif op == 'floordiv': v = a//b if b else None
    elif op == 'xor': v = a^b
    else: raise ValueError('unknown operation')
    return v if v is not None and abs(v)<=MAX_VALUE else None


def expression(e, x, library):
    op=e[0]
    if op=='arg': return x[e[1]]
    if op=='const': return e[1]
    if op=='call':
        model=library.get(e[1])
        if model is None: return None
        args=tuple(x[i] for i in e[3])
        out=execute(model,args,library)
        return None if out is None else out[e[2]]
    return binary(op,expression(e[1],x,library),expression(e[2],x,library))


def execute(model, x, library):
    x=vector(x)
    if types(x)!=tuple(model['input_types']): return None
    node=model['tree']
    while node[0]=='if':
        v=expression(node[1],x,library)
        if v not in (0,1):return None
        node=node[2] if v else node[3]
    out=tuple(expression(e,x,library) for e in node[1])
    return out if None not in out and types(out)==tuple(model['output_types']) else None


def calls(tree):
    if not isinstance(tree,(tuple,list)):return set()
    if tree and tree[0]=='call':return {tree[1]}
    return set().union(*(calls(v) for v in tree if isinstance(v,(tuple,list))))


def complexity(e):
    if e[0] in ('arg','const','call'):return 1
    return 1+complexity(e[1])+complexity(e[2])


def bank(xs, ys, library, budget, reuse, max_nodes):
    """Unlabeled input signatures prune equivalent candidates. Output labels
    contribute only observed categorical constants; no audit outcomes used."""
    levels={i:[] for i in range(1,max_nodes+1,2)};seen=set();attempts=0;count_calls=0;binding_attempts=0
    def emit(e,cost,sig):
        nonlocal attempts,count_calls
        if attempts>=budget:return False
        attempts+=1
        if None in sig or sig in seen:return True
        seen.add(sig);levels[cost].append((e,sig))
        if e[0]=='call':count_calls+=1
        return True
    for i in range(len(xs[0])):emit(('arg',i),1,tuple(x[i] for x in xs))
    # Numeric constants derive from observed input ranges and small seeds.
    numeric=[v for x in xs for v in x if type(v) is int]
    constants=[0,1,2,-1]
    if numeric:constants += [max(numeric)+1,min(numeric),max(numeric)]
    for i,t in enumerate(types(xs[0])):
        if t=='int':constants.append(max(x[i] for x in xs)+1)
    constants+=sorted({v for x in xs+ys for v in x if type(v) is str})
    for v in dict.fromkeys(constants):
        if type(v) is int and abs(v)>MAX_VALUE:continue
        emit(('const',v),1,(v,)*len(xs))
    if reuse:
        for key,m in sorted(library.items()):
            if m is None or m['generation']>=4:continue
            for binding in permutations(range(len(xs[0])),len(m['input_types'])):
                if binding_attempts>=budget or attempts>=budget:break
                binding_attempts+=1
                if tuple(types(xs[0])[i] for i in binding)!=tuple(m['input_types']):continue
                outs=[execute(m,tuple(x[i] for i in binding),library) for x in xs]
                for j in range(len(m['output_types'])):
                    emit(('call',key,j,binding),1,tuple(None if v is None else v[j] for v in outs))
    for cost in range(3,max_nodes+1,2):
        # Interleave operations at each pair; budget does not favor one entire
        # operation family. Smaller expressions are searched first.
        level_cap=budget if cost==max_nodes else attempts+max(1,(budget-attempts)//((max_nodes-cost)//2+1))
        for lc in range(cost-2,0,-2):
            rc=cost-1-lc
            for (a,av),(b,bv) in product([r for r in levels[lc] if type(r[1][0]) is int],[r for r in levels[rc] if type(r[1][0]) is int]):
                for op in OPS:
                    if op in COMM and (lc,repr(a))>(rc,repr(b)):continue
                    if attempts>=level_cap or not emit((op,a,b),cost,tuple(binary(op,u,v) for u,v in zip(av,bv))):break
                if attempts>=level_cap:break
            if attempts>=level_cap:break
        if attempts>=budget:break
    values=[(e,s,c) for c,rows in levels.items() for e,s in rows]
    # Construct relations from atoms and newly constructed small numeric views.
    # Predicates are not target-task names; dedup uses all unlabelled inputs.
    predicates=[];seen_pred=set();pred_attempts=0
    terms=[(e,s,c) for e,s,c in values if c<=3]
    for i,(a,av,ac) in enumerate(terms):
        for b,bv,bc in (terms[:i] if ac==1 else [r for r in terms[:min(i,len(levels[1]))]]):
            if ac+bc>4 or type(av[0]) is not type(bv[0]):continue
            for op in ('eq','lt','le') if type(av[0]) is int else ('eq',):
                if pred_attempts>=budget:break
                pred_attempts+=1
                sig=tuple(binary(op,u,v) for u,v in zip(av,bv))
                if len(set(sig))!=2 or sig in seen_pred:continue
                seen_pred.add(sig);predicates.append(((op,a,b),sig,1+ac+bc))
            if pred_attempts>=budget:break
        if pred_attempts>=budget:break
    return values,predicates,{'expression_attempts':attempts,'predicate_attempts':pred_attempts,'distinct_expressions':len(values),'distinct_predicates':len(predicates),'call_productions':count_calls,'binding_attempts':binding_attempts,'max_nodes':max_nodes}


def fit(xs, labels, values, predicates, depth, beam):
    """Induce a shared conditional representation; retain ranked alternatives.
    Each leaf jointly explains all output fields using executable expressions.
    Only fitting/query labels are used. Bounded beam, not exhaustive proof."""
    ids=sorted(labels);n=len(ids);full=(1<<n)-1;outtypes=types(labels[ids[0]])
    masks=[]
    for j,t in enumerate(outtypes):
        rows=[];seen=set()
        for e,s,c in values:
            if types((s[0],))[0]!=t:continue
            mask=sum(1<<k for k,i in enumerate(ids) if s[i]==labels[i][j])
            if mask and (mask,s) not in seen:rows.append((mask,c,e));seen.add((mask,s))
        # Always permit an imperfect leaf for diagnostics; zero matches are
        # represented by the cheapest expression of the appropriate type.
        if not rows:return [],0
        masks.append(rows)
    pm=[];seen=set()
    for e,s,c in predicates:
        mask=sum(1<<k for k,i in enumerate(ids) if s[i])
        if mask in (0,full):continue
        # Keep distinct unlabeled semantics even if training partitions match.
        key=(mask,s)
        if key not in seen:pm.append((mask,c,e));seen.add(key)
    compact=[]
    for rows in masks:
        bymask={}
        for m,c,e in rows:
            if m not in bymask or (c,repr(e))<(bymask[m][0],repr(bymask[m][1])):bymask[m]=(c,e)
        compact.append([(m,c,e) for m,(c,e) in bymask.items()])
    @lru_cache(None)
    def leaf(mask):
        chosen=[];err=0;cost=0
        for rows in compact:
            m,c,e=min(rows,key=lambda r:(-(r[0]&mask).bit_count(),r[1],repr(r[2])))
            err+=mask.bit_count()-(m&mask).bit_count();cost+=c;chosen.append(e)
        return err,cost,('leaf',tuple(chosen))
    visited=0
    @lru_cache(None)
    def solve(mask,d):
        nonlocal visited
        visited+=1
        base=leaf(mask);out=[base]
        if d and mask.bit_count()>=2:
            # Rank by immediate leaf residual plus structural description cost.
            ranks=[]
            for pmask,c,e in pm:
                yes=mask&pmask;no=mask&~pmask
                if not yes or not no:continue
                a,b=leaf(yes),leaf(no)
                ranks.append((a[0]+b[0],a[1]+b[1]+c+2,c,repr(e),yes,no,e))
            ranks.sort()
            for _,_,c,_,yes,no,e in ranks[:beam]:
                a=solve(yes,d-1)[0];b=solve(no,d-1)[0]
                if a[2]==b[2]:continue
                out.append((a[0]+b[0],a[1]+b[1]+c+2,('if',e,a[2],b[2])))
        out.sort(key=lambda r:(r[0],r[1],repr(r[2])))
        return out[:beam]
    candidates=solve(full,depth)
    predicate_masks={e:m for m,_,e in pm}
    # Explore alternate exact leaf expressions that agree on known outcomes
    # but differ on unmeasured inputs. Do not mistake fit-equivalence for truth.
    def variants(node,mask):
        if node[0]=='leaf':
            opts=[(sum(complexity(e) for e in node[1]),node)]
            for j,rows in enumerate(masks):
                for m,c,e in sorted(rows,key=lambda r:(r[1],repr(r[2]))):
                    if m&mask!=mask or e==node[1][j] or c>complexity(node[1][j])+2:continue
                    es=list(node[1]);es[j]=e;opts.append((sum(map(complexity,es)),('leaf',tuple(es))))
                    if len(opts)>=beam:break
                if len(opts)>=beam:break
            return opts
        _,e,a,b=node;yes=mask&predicate_masks[e];no=mask&~predicate_masks[e]
        av,bv=variants(a,yes),variants(b,no);c=complexity(e)+2
        options=[(ac+bc+c,('if',e,an,bn)) for ac,an in av for bc,bn in bv]
        options.sort(key=lambda r:(r[0],repr(r[1])))
        return options[:beam]
    expanded={}
    for err,cost,tree in candidates:
        if err:continue
        expanded[tree]=cost
        for c,t in variants(tree,full):expanded[t]=c
    ranked=sorted(expanded.items(),key=lambda r:(r[1],repr(r[0])))
    return [(0,c,t) for t,c in ranked[:beam*3]],visited


class RepresentationMemory:
    def __init__(self):self.models={};self.history=[]

    def learn(self,key,train,pool,audit_sources,*,provenance,budget=6000,depth=2,beam=12,query_budget=1,active=True,reuse=True,max_nodes=5,random_seed=None):
        if not isinstance(key,str) or not 1<=len(key)<=80 or key in self.models or len(self.models)>=32:raise ValueError('representation key/capacity')
        if type(budget) is not int or not 32<=budget<=50000 or type(depth) is not int or not 0<=depth<=2 or type(beam) is not int or not 1<=beam<=16 or type(query_budget) is not int or not 0<=query_budget<=32 or type(max_nodes) is not int or max_nodes not in (1,3,5,7,9):raise ValueError('search limits')
        def rows(raw,minimum,maximum):
            if not minimum<=len(raw)<=maximum:raise ValueError('observation count')
            out={vector(x):vector(y) for x,y in raw}
            if len(out)!=len(raw):raise ValueError('duplicate inputs')
            return out
        if random_seed is not None and type(random_seed) is not int:raise ValueError('random seed')
        rng=random.Random(random_seed) if random_seed is not None else None
        tr=rows(train,3,64);po=rows(pool,0,128)
        if not isinstance(audit_sources,dict) or not 1<=len(audit_sources)<=7:raise ValueError('audit source count')
        au={k:rows(v,3,64) for k,v in sorted(audit_sources.items())};first=next(iter(au.values()))
        if any(set(v)!=set(first) for v in au.values()) or set(tr)&set(po) or set(tr)&set(first) or set(po)&set(first):raise ValueError('overlapping or mismatched evidence partitions')
        xs=list(tr)+list(po)+list(first);schema=types(xs[0]);out_schema=types(next(iter(tr.values())))
        if any(types(x)!=schema for x in xs) or any(types(y)!=out_schema for y in list(tr.values())+list(po.values())+[y for s in au.values() for y in s.values()]):raise ValueError('mixed schema within task')
        ix={x:i for i,x in enumerate(xs)};labels={ix[x]:y for x,y in tr.items()};available=list(po)
        values,preds,stats=bank(xs,list(tr.values()),self.models,budget,reuse,max_nodes)
        trace=[];total_visits=0;bank_rounds=[stats];known_strings={v for x in xs+list(tr.values()) for v in x if type(v) is str}
        def fit_now():
            nonlocal total_visits
            fits,visits=fit(xs,labels,values,preds,depth,beam);total_visits+=visits
            return [{'input_types':schema,'output_types':out_schema,'tree':tree,'cost':cost,'dependencies':sorted(calls(tree)),'generation':1+max((self.models[k]['generation'] for k in calls(tree)),default=0)} for _,cost,tree in fits]
        models=fit_now()
        for _ in range(min(query_budget,len(available))):
            def score(x):
                c=Counter(execute(m,x,self.models) for m in models)
                # Novelty is a secondary criterion; no audit labels enter.
                return len(models)**2-sum(v*v for v in c.values()),min(sum(a!=b for a,b in zip(x,xs[i])) for i in labels)
            chosen=max(available,key=score) if active else rng.choice(available) if rng is not None else available[0]
            trace.append({'input':chosen,'score':score(chosen),'hypotheses':len(models),'candidate_set_digest':digest(models),'label':po[chosen]})
            labels[ix[chosen]]=po[chosen];available.remove(chosen)
            new_strings={v for v in po[chosen] if type(v) is str}-known_strings
            if new_strings:
                known_strings.update(new_strings)
                values,preds,stats=bank(xs,list(labels.values()),self.models,budget,reuse,max_nodes);bank_rounds.append(stats)
            models=fit_now()
        candidate=models[0] if models else None
        audits=[];promoted=False;reason='representation_search_gap'
        if candidate:
            reason='provenance_insufficient'
            if declared_disjoint(au,provenance):
                for x in first:
                    p=execute(candidate,x,self.models);votes={k:v[x] for k,v in au.items()}
                    audits.append({'input':x,'prediction':p,'votes':votes,'accepted':p is not None and all(p==v for v in votes.values())})
                promoted=all(r['accepted'] for r in audits);reason='validated' if promoted else 'audit_contradiction'
        self.models[key]=deepcopy(candidate) if promoted else None
        report={'key':key,'promoted':promoted,'reason':reason,'candidate':candidate,'alternatives':len(models),'search':{**stats,'bank_rounds':bank_rounds,'total_expression_attempts':sum(r['expression_attempts'] for r in bank_rounds),'total_predicate_attempts':sum(r['predicate_attempts'] for r in bank_rounds),'tree_subproblems':total_visits,'depth':depth,'beam':beam},'queries':trace,'audits':audits,'actual_independence_verified':False,'request':None if promoted else {'kind':'fresh_evidence_or_larger_representation_search'},'representation_id':digest(candidate) if promoted else None}
        self.history.append(deepcopy(report));return deepcopy(report)

    def predict(self,key,x):
        model=self.models[key]
        if model is None:return None
        try:return execute(model,x,self.models)
        except (ValueError,TypeError,IndexError):return None

    def challenge(self,key,x,observed):
        expected=vector(observed);prediction=self.predict(key,x)
        consistent=prediction is not None and prediction==expected;withdrawn=[]
        if not consistent:
            pending={key}
            while pending:
                k=min(pending);pending.remove(k)
                if self.models[k] is None:continue
                self.models[k]=None;withdrawn.append(k)
                pending.update(name for name,m in self.models.items() if m is not None and k in m['dependencies'])
        result={'key':key,'prediction':prediction,'observed':expected,'consistent':consistent,'withdrawn':withdrawn}
        self.history.append(deepcopy(result));return result

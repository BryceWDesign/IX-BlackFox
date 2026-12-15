"""Scoped conditional program acquisition with evidence-derived decomposition.

Candidate generation uses development observations only. Acquired fragments
are search proposals, not target predictions. Promotion uses InquiryMemory's
separate frozen audit. All structural expression executions are metered.
"""
from collections import defaultdict
from copy import deepcopy
from itertools import product
from . import structural as st
from .adaptive import Meter, digest
from .predictive_grounding import ResourceStop
from .transfer_inquiry import InquiryMemory, atoms_for, instantiate, search

BINARY = ('add','sub','mul','floordiv','mod','xor','min','max','eq','lt','le','concat','append','pair')
UNARY = ('neg','abs','length','first','last','tail','reverse','unique','flatten','not')


def views(xs):
    """Explore supported nested projections and observed symbolic constants."""
    terms = list(atoms_for(xs))
    for t in tuple(terms):
        if t[0] == 'const':
            continue
        vals = [st.evaluate(t, x, {}) for x in xs]
        if all(type(v) is tuple for v in vals):
            terms.extend((op,t) for op in ('length','first','last'))
            terms.extend(('get',t,('const',i)) for i in range(min(4,min(map(len,vals)))))
        elif all(type(v) is str for v in vals):
            terms.extend(('const',v) for v in sorted(set(vals))[:8])
    return tuple(dict.fromkeys(terms))[:96]


def abstract(term, source_views):
    """Abstract an acquired expression, including newly composed guards."""
    slots={}
    def visit(t):
        if t in source_views:
            if t not in slots:slots[t]=len(slots)
            return ('slot',slots[t],'literal' if t[0]=='const' else 'role')
        if t[0] not in BINARY+UNARY+('if',):return None
        children=[visit(v) for v in t[1:]]
        return None if None in children else (t[0],*children)
    p=visit(term)
    return p if p is not None and p[0]!='slot' and 1<=len(slots)<=5 else None


def fragments(term, source_views):
    """A successful compound program can contribute multiple reusable rules."""
    out=[]
    def walk(t):
        if t[0] in ('arg','const'):return
        p=abstract(t,source_views)
        if p is not None and p not in out:out.append(p)
        for child in t[1:]:
            if type(child) is tuple and child and type(child[0]) is str:walk(child)
    walk(term)
    return tuple(out)


def factor_search(observed, *, work, productions=(), cached=(), depth=3, width=80):
    """Construct conditionals by coverage intersection of partial hypotheses.

    Unlike selecting full expressions by global accuracy, preserve one best
    expression per distinct observed coverage pattern, including complementary
    partial discoveries. Guards are induced over the same computed input views.
    Bounded one-level partitioning is a search bias, not a complete grammar.
    """
    xs=tuple(observed); ys=tuple(observed.values()); n=len(xs)
    if not 1<=n<=64 or type(work) is not int or work<1:raise ValueError('bounded nonempty development set required')
    meter=Meter(work);full=(1<<n)-1; seen=set();bank={};coverage={};guards={};hits=[]; stages=defaultdict(int); combinations=0
    # Charge view discovery evaluations conservatively, even where no nested
    # view is accepted. No audit or unqueried outputs enter this process.
    initial=atoms_for(xs); view_cost=n*sum(t[0]!='const' for t in initial)
    if meter.remaining<view_cost:
        return {'terms':(), 'work':0,'status':'budget','stages':{},'signatures':0,'coverage_patterns':0,'guards':0,'branch_checks':0}
    atoms=views(xs);meter.used+=view_cost;stages['view_discovery']+=view_cost
    def rank(t):return (st.cost(t),repr(t))
    def emit(t,stage):
        if t in seen:return True
        if meter.remaining<n:return False
        seen.add(t);sig=meter.run(t,xs,{}) ;stages[stage]+=n
        if sig is None or all(v is None for v in sig):return True
        mask=sum(1<<i for i,(a,b) in enumerate(zip(sig,ys)) if a is not None and a==b)
        if sig not in bank or rank(t)<rank(bank[sig]):bank[sig]=t
        if mask and (mask not in coverage or rank(t)<rank(coverage[mask])):coverage[mask]=t
        if all(type(v) is int and v in (0,1) for v in sig):
            g=sum(1<<i for i,v in enumerate(sig) if v)
            if 3<=g.bit_count()<=n-3:
                guards[g]=sorted(set(guards.get(g,())+(t,)),key=rank)[:6]
                guards[g]=tuple(guards[g])
        if mask==full:hits.append(t)
        return True
    def batch(stream,stage,cap=None):
        stop=meter.used+cap if cap is not None else meter.limit
        first=None
        for t in stream:
            if meter.used+n>stop or not emit(t,stage):break
            if hits and first is None:first=meter.used
            if hits and (len(hits)>=16 or meter.used-first>=32*n):break
    def finish():
        return {'terms':tuple(sorted(set(hits),key=rank)[:16]),'work':meter.used,'status':'candidate' if hits else 'budget' if meter.remaining<n else 'representation_gap','stages':dict(stages),'signatures':len(bank),'coverage_patterns':len(coverage),'guards':len(guards),'branch_checks':combinations}
    def partition():
        nonlocal combinations
        # Search masks, not a Cartesian product of all expression trees. Charge
        # actual candidate evaluations in emit; mask comparisons separately.
        if n<6 or not guards:return
        ranked=sorted(coverage.items(),key=lambda p:rank(p[1]))[:512]
        proposals=[]
        for g,aliases in sorted(guards.items(),key=lambda p:rank(p[1][0]))[:256]:
            left=right=None
            for mask,t in ranked:
                combinations+=1
                if left is None and mask&g==g:left=t
                if right is None and mask&(full^g)==(full^g):right=t
                if left is not None and right is not None:break
            if left is not None and right is not None and left!=right:proposals.extend(('if',guard,left,right) for guard in aliases)
        batch(sorted(set(proposals),key=rank),'partition')
    batch(atoms,'views');
    if hits:return finish()
    batch(cached,'exact_reuse')
    if hits:return finish()
    # Learned rules get a bounded allocation, not authority over later search.
    for p in productions:
        batch(instantiate(p,atoms),'acquired',cap=min(work//max(8,len(productions)*4),meter.remaining))
        if hits:return finish()
    # Enumerate primitive guards/branches early, without target-specific rules.
    base=tuple(dict.fromkeys(atoms))
    def binaries(a,b):
        for x,y in product(a,b):
            if x[0]==y[0]=='const':continue
            for op in BINARY:
                if op in st.COMM and repr(x)>repr(y) and x in b and y in a:continue
                yield (op,x,y)
    batch(((op,t) for t in base for op in UNARY),'unary',cap=work//12)
    if hits:return finish()
    batch(binaries(base,base),'binary',cap=work//3)
    if hits:return finish()
    partition()
    if hits:return finish()
    for level in range(depth):
        if meter.remaining<n:break
        # Reserve space for partial matches and different value types, and
        # retain inexpensive terms that may become useful intermediates.
        ranked=sorted(bank.items(),key=lambda p:(-sum(a is not None and a==b for a,b in zip(p[0],ys)),rank(p[1])))
        by_type=defaultdict(list)
        for sig,t in ranked:
            k=tuple(type(v).__name__ for v in sig)
            if len(by_type[k])<width//4:by_type[k].append(t)
        best=tuple(dict.fromkeys([*list(coverage.values())[:width//2],*[t for _,t in ranked[:width]],*[t for g in by_type.values() for t in g[:8]],*sorted(bank.values(),key=rank)[:width]]))[:width*3]
        grant=max(n,meter.remaining//(depth-level))
        # Interleave both operand orders. Derived intermediate programs remain
        # first-class terms, whether or not they already predict whole outputs.
        def interleave(a,b):
            streams=[iter(a),iter(b)]
            while streams:
                live=[]
                for s in streams:
                    try:yield next(s);live.append(s)
                    except StopIteration:pass
                streams=live
        batch(interleave(binaries(best,base),binaries(base,best)),f'composition_{level}',cap=grant)
        if hits:return finish()
        partition()
        if hits:return finish()
    return finish()


class FactorizedMemory(InquiryMemory):
    """Extend the persistent inquiry lifecycle with scoped conditional search.

    Existing modes remain byte-for-byte behavior-compatible with the prior
    interface. The new mode selects experiments and learns candidate programs
    under the same authority and audit requirements.
    """
    def register(self,key,pool,*,reuse='abstract'):
        if reuse not in ('factorized','factorized_fresh'):return super().register(key,pool,reuse=reuse)
        xs=tuple(dict.fromkeys(st.data(x) for x in pool))
        if len(xs)<16:raise ValueError('factorized inquiry requires at least sixteen distinct development inputs')
        result=super().register(key,xs,reuse='abstract' if reuse=='factorized' else 'none');self.episodes[key]['factorized']=True
        return {**result,'mode':reuse}

    def _fragments(self,e):
        patterns=[];parents=[];cached=[]
        if e['reuse']=='none':return (),(),()
        for k,m in self.models.items():
            source=self.episodes[k]
            if not m['active'] or source['suspect']:continue
            cached.append(m['term']);parents.append((k,digest(m['scope'])))
            for p in fragments(m['term'],atoms_for(tuple(source['rows']))):
                if p not in patterns:patterns.append(p)
        return tuple(patterns[-12:]),tuple(cached[-8:]),tuple(parents)

    def tick(self,measure,*,work,queries):
        if type(work) is not int or not 1<=work<=2_000_000 or type(queries) is not int or not 1<=queries<=16:raise ValueError('bounded inquiry grant')
        eligible=[(k,e) for k,e in self.episodes.items() if e['state'] not in ('audited','candidate','awaiting_audit','blocked') and e['scope'] is None]
        if not eligible:return {'status':'no_eligible_inquiry'}
        key,e=min(eligible,key=lambda p:(p[1]['queries'],p[1]['work'],p[0]))
        if not e.get('factorized'):return super().tick(measure,work=work,queries=queries)
        spent=0;requests=[]
        for _ in range(queries):
            terms=()
            if len(e['rows'])>=8 and e['state']!='recovery':
                sig=digest(list(e['rows'].items()))
                if sig not in e['attempted'] or e['report'] is None or e['report']['status']=='budget' and work-spent>e['report']['work']:
                    if work-spent<len(e['rows']):break
                    pats,cached,parents=self._fragments(e)
                    if e['prior_term'] is not None:cached=(e['prior_term'],*cached);parents=(e['prior_identity'],*parents)
                    # Keep the previously demonstrated search available. If a
                    # global expression fails, investigate a partition. The
                    # alternating order is a fixed control policy, not an
                    # autonomously invented meta-learning method.
                    grant=work-spent;n=len(e['rows']);reports=[]
                    first='factor' if e['failures']%2 else 'global'
                    for method in (first,'global' if first=='factor' else 'factor'):
                        remaining=work-spent
                        cap=min(remaining,max(n,grant//2)) if not reports else remaining
                        if cap<n:break
                        if method=='factor':r=factor_search(e['rows'],work=cap,productions=pats,cached=cached)
                        else:r=search(e['rows'],work=cap,productions=pats,cached=cached,failures=e['failures'])
                        spent+=r['work'];e['work']+=r['work'];reports.append({'method':method,**r})
                        if r['terms']:break
                    report=reports[-1];e['report']={**report,'portfolio_reports':reports,'work':sum(r['work'] for r in reports)};e['parents']=parents;e['attempted'].add(sig)
                    e['failures']=0 if report['terms'] else e['failures']+1
                terms=e['report']['terms']
                if terms and len(e['rows'])>=16:
                    e['term']=terms[0];e['state']='candidate';break
            if len(e['rows'])>=64:e['state']='blocked';break
            x,used=self._probe(e,terms,work-spent);spent+=used;e['work']+=used
            if x is None:e['state']='blocked';break
            try:y=st.data(measure(key,x))
            except (ResourceStop,OSError,ValueError,TypeError):
                e['denials'].add(x);requests.append({'input':x,'status':'denied_or_invalid'});continue
            e['rows'][x]=y;e['queries']+=1;requests.append({'input':x,'observed':y});e['state']='developing'
            if spent>=work:break
        out={'key':key,'status':e['state'],'requests':requests,'work':spent,'cumulative_work':e['work'],'queries':e['queries'],'search':e['report']}
        self.events.append(out);return deepcopy(out)

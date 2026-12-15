"""Active structural inquiry with acquired, role-abstracted productions.

An audited program can suggest an executable grammar production for a future
investigation. Its role bindings are inferred anew; no source answer is a
licensed target prediction. Development and audit observations are disjoint.
"""
from copy import deepcopy
from itertools import product
from collections import Counter
from . import structural as st
from .adaptive import digest, Meter, synthesize
from .predictive_grounding import ResourceStop

OPS=('add','sub','mul','floordiv','mod','xor','min','max','eq','lt')
UNARY=('neg','abs','length','first','last')
ARG=('arg',)


def atoms_for(xs):
    """Generate typed views of observed input structures, without output labels."""
    views=[ARG]
    if all(type(x) is tuple for x in xs):
        views.extend(('get',ARG,('const',i)) for i in range(min(min(map(len,xs)),8)))
    # Sequence-to-scalar and nested projections are valid only if every
    # development input supports them. No task-name-based representation choice.
    for t in tuple(views):
        vals=xs if t==ARG else tuple(x[t[2][1]] for x in xs)
        if all(type(v) is tuple for v in vals):
            views.extend((op,t) for op in ('length','first','last'))
            if t!=ARG:
                views.extend(('get',t,('const',i)) for i in range(min(min(map(len,vals)),4)))
    return tuple(dict.fromkeys(views))+tuple(('const',i) for i in range(-2,7))


def abstract(term,views):
    """Replace observed roles and literal leaves by consistently bound slots.

    The resulting production is constructed from a learned term, rather than
    a list of domain-specific formulas. Repeated roles preserve equality.
    """
    slots={}
    def visit(t):
        if t in views:
            if t not in slots:slots[t]=len(slots)
            return ('slot',slots[t],'literal' if t[0]=='const' else 'role')
        if t[0] not in OPS+UNARY:return None
        children=[visit(v) for v in t[1:]]
        return None if None in children else (t[0],*children)
    result=visit(term)
    return result if result is not None and result[0]!='slot' and 1<=len(slots)<=5 else None


def instantiate(pattern,atoms):
    slots={}
    def collect(t):
        if t[0]=='slot':slots[t[1]]=t[2]
        else:
            for v in t[1:]:collect(v)
    collect(pattern)
    choices=[tuple(t for t in atoms if (t[0]=='const')==(slots[i]=='literal')) for i in range(len(slots))]
    def bind(t,values):
        return values[t[1]] if t[0]=='slot' else (t[0],*(bind(v,values) for v in t[1:]))
    for values in product(*choices):yield bind(pattern,values)


def _structural_search(observed, *, work, productions=(), cached=(), max_depth=4):
    """Budgeted synthesis in a generic structural language.

    Both arms use exactly this search; the learned arm has extra productions.
    Candidate evaluation counts include invalid expressions and failed matches.
    Semantic signatures prune equivalent development behavior, not proofs.
    """
    xs=tuple(observed);ys=tuple(observed.values());meter=Meter(work)
    atoms=atoms_for(xs);seen=set();bank={};hits=[];first=None;first_stage=None;stages={}
    def emit(t,stage):
        nonlocal first,first_stage
        if t in seen:return True
        if meter.remaining<len(xs):return False
        seen.add(t);sig=meter.run(t,xs,{})
        stages[stage]=stages.get(stage,0)+len(xs)
        if sig is None or None in sig:return True
        if sig==ys:
            hits.append(t)
            if first is None:first=meter.used;first_stage=stage
        bank.setdefault(sig,t)
        # After the first consistent candidate allow a short, metered search for
        # alternative interpretations; discrimination is on fresh development.
        return first is None or meter.used-first<16*len(xs)
    def batch(stream,stage):
        for t in stream:
            if not emit(t,stage):return False
        return True
    def binaries(a,b):
        for x,y in product(a,b):
            if x[0]==y[0]=='const':continue
            for op in OPS:
                if op in st.COMM and repr(x)>repr(y) and x in b and y in a:continue
                yield (op,x,y)
    def finish():
        return {'terms':tuple(sorted(set(hits),key=lambda t:(st.cost(t),repr(t)))), 'work':meter.used,'first_match_work':first,'first_match_stage':first_stage,'stages':stages,'signatures':len(bank),'status':'candidate' if hits else 'budget' if meter.remaining<len(xs) else 'representation_gap'}
    if not batch(atoms,'views'):return finish()
    if not batch(cached,'exact_reuse'):return finish()
    # Learned productions are genuine additional grammar rules. Their
    # instantiations are ordinary executable structural terms, not answers.
    learned=[]
    for pattern in productions:
        for term in instantiate(pattern,atoms):
            if not emit(term,'acquired_production'):return finish()
            if term in bank.values() and len(learned)<256:learned.append(term)
    if hits:return finish()
    base=tuple(dict.fromkeys(bank.values()))
    if not batch(((op,t) for t in base for op in UNARY),'unary'):return finish()
    if not batch(binaries(base,base),'binary'):return finish()
    if hits:return finish()
    # Prefer learned intermediate structures to arbitrary deeper compositions,
    # but retain a common generic expansion when no production is useful.
    if learned:
        if not batch(binaries(learned,atoms),'acquired_composition'):return finish()
        if not batch(binaries(atoms,learned),'acquired_composition'):return finish()
    for depth in range(2,max_depth+1):
        if hits or meter.remaining<len(xs):break
        terms=tuple(bank.values())[:512]
        streams=[iter(binaries(terms,base)),iter(binaries(base,terms))]
        while streams:
            live=[]
            for stream in streams:
                try:t=next(stream)
                except StopIteration:continue
                if not emit(t,'depth_'+str(depth)):return finish()
                live.append(stream)
            streams=live
    return finish()


def search(observed, *, work, productions=(), cached=(), max_depth=4, failures=0):
    """Allocate a bounded search portfolio; failed transfer cannot monopolize it.

    Acquired productions get an early opportunity, not a permanent preference.
    After an unsuccessful previous search, enlist the existing structural
    synthesis mechanism (including its conditional language). No target-family
    names, audit observations or evaluator labels enter the allocation.
    """
    n=len(observed);remaining=work;reports=[];terms=();winner=None;selected=None
    def phase(name,grant,fn):
        nonlocal remaining,terms,winner,selected
        if grant<n or remaining<n:return
        r=fn(min(grant,remaining));remaining-=r['work']
        reports.append({'mechanism':name,**r})
        if r['terms']:terms=r['terms'];winner=name;selected=r
    # Source-derived terms include revoked same-episode programs only as
    # development hypotheses. Every revised law needs a fresh audit.
    if (productions or cached) and failures==0:
        phase('acquired',max(n,work//4),lambda g:_structural_search(observed,work=g,productions=productions,cached=cached,max_depth=1))
    if not terms and failures>0 and failures%2==0:
        def native(grant):
            meter=Meter(grant);hits,details=synthesize(observed,{},meter,depth=4,width=36,extra=cached)
            return {'terms':tuple(hits),'work':meter.used,'first_match_work':None,'first_match_stage':'native_expression' if hits else None,'stages':{'native_expression':meter.used},'signatures':details.get('retained_signatures',0),'status':'candidate' if hits else 'budget' if meter.remaining<n else 'representation_gap'}
        phase('native_expression',remaining,native)
    if not terms:
        phase('fresh_structure',remaining,lambda g:_structural_search(observed,work=g,cached=cached if failures==1 else (),max_depth=max_depth))
    report={'terms':terms,'work':work-remaining,'first_match_work':None,'first_match_stage':None,'stages':{},'signatures':0,'status':'candidate' if terms else 'budget' if remaining<n else 'representation_gap','mechanism':winner,'portfolio':reports}
    for r in reports:
        for k,v in r['stages'].items():report['stages'][r['mechanism']+':'+k]=v
        report['signatures']+=r['signatures']
    if selected is not None:
        report['first_match_stage']=selected['first_match_stage'];report['first_match_work']=None if selected['first_match_work'] is None else work-remaining-selected['work']+selected['first_match_work']
    return report


class InquiryMemory:
    """Persistent scoped models and a derived, revocable production library."""
    def __init__(self):self.episodes={};self.models={};self.events=[]

    def register(self,key,pool,*,reuse='abstract'):
        if type(key) is not str or not key or len(key)>80 or key in self.episodes or len(self.episodes)>=128:raise ValueError('fresh inquiry identity required')
        xs=tuple(dict.fromkeys(st.data(x) for x in pool))
        if not 6<=len(xs)<=256 or reuse not in ('none','exact','abstract'):raise ValueError('inquiry pool or reuse mode')
        self.episodes[key]={'pool':xs,'rows':{},'audit_inputs':set(),'scope':None,'term':None,'revision':0,'state':'unexplored','reuse':reuse,'work':0,'queries':0,'report':None,'denials':set(),'parents':(), 'attempted':set(),'monitor_counts':{},'suspect':False,'prior_term':None,'prior_identity':None,'failures':0}
        return {'key':key,'available_inputs':len(xs),'status':'unexplored'}

    def _library(self,e):
        models=[(k,m) for k,m in self.models.items() if m['active'] and not self.episodes[k]['suspect']]
        if e['reuse']=='none':return (),(),()
        if e['reuse']=='exact':return (),tuple(m['term'] for _,m in models),tuple((k,digest(m['scope'])) for k,m in models)
        pats=tuple(dict.fromkeys(m['pattern'] for _,m in models if m['pattern'] is not None))
        return pats[-8:],tuple(m['term'] for _,m in models)[-8:],tuple((k,digest(m['scope'])) for k,m in models)

    def _probe(self,e,terms,work):
        xs=[x for x in e['pool'] if x not in e['rows'] and x not in e['audit_inputs'] and x not in e['denials']]
        if not xs:return None,0
        if not e['rows']:return xs[0],0
        # Favor disagreement, then new input structure/value. Use only a
        # bounded prefix of candidates; every candidate-input evaluation counts.
        used=0;best=None
        def vector(x):
            if type(x) is int:return (x,)
            if type(x) is str:return (len(x),)
            return (len(x),)+tuple(v for a in x for v in vector(a))
        for x in xs:
            if used+len(terms)>work:break
            vals=[st.evaluate(t,x,{}) for t in terms];used+=len(terms);c=Counter(vals)
            disagreement=len(vals)**2-sum(v*v for v in c.values())
            a=vector(x);novelty=min(sum(abs(u-v) for u,v in zip(a,vector(y)))+abs(len(a)-len(vector(y))) for y in e['rows'])
            rank=(disagreement,novelty)
            if best is None or rank>best[0]:best=(rank,x)
        return (None if best is None else best[1]),used

    def tick(self,measure,*,work,queries):
        if type(work) is not int or not 1<=work<=2_000_000 or type(queries) is not int or not 1<=queries<=16:raise ValueError('bounded inquiry grant')
        eligible=[(k,e) for k,e in self.episodes.items() if e['state'] not in ('audited','candidate','awaiting_audit','blocked') and e['scope'] is None]
        if not eligible:return {'status':'no_eligible_inquiry'}
        key,e=min(eligible,key=lambda p:(p[1]['queries'],p[1]['work'],p[0]))
        spent=0;requests=[]
        for _ in range(queries):
            terms=()
            if len(e['rows'])>=5 and e['state']!='recovery':
                sig=digest(list(e['rows'].items()))
                if sig not in e['attempted'] or e['report'] is None or e['report']['status']=='budget' and work-spent>e['report']['work']:
                    if work-spent<len(e['rows']):break
                    patterns,cached,parents=self._library(e)
                    if e['prior_term'] is not None:
                        cached=(e['prior_term'],*cached);parents=(e['prior_identity'],*parents)
                    if e['reuse']=='abstract' or e['prior_term'] is not None:
                        report=search(e['rows'],work=work-spent,productions=patterns,cached=cached,failures=e['failures'])
                    else:
                        report=_structural_search(e['rows'],work=work-spent,productions=patterns,cached=cached)
                    e['failures']=0 if report['terms'] else e['failures']+1
                    spent+=report['work'];e['work']+=report['work'];e['report']=report;e['parents']=parents;e['attempted'].add(sig)
                terms=e['report']['terms']
                # Require additional fresh developmental observations after a
                # first fit; no final audit response enters the search.
                if terms and len(e['rows'])>=8:
                    e['term']=terms[0];e['state']='candidate';break
            x,used=self._probe(e,terms,work-spent);spent+=used;e['work']+=used
            if x is None:e['state']='blocked';break
            try:y=st.data(measure(key,x))
            except (OSError,ValueError,TypeError,ResourceStop):
                e['denials'].add(x);requests.append({'input':x,'status':'denied_or_invalid'});continue
            e['rows'][x]=y;e['queries']+=1;requests.append({'input':x,'observed':y});e['state']='developing'
            if spent>=work:break
        out={'key':key,'status':e['state'],'requests':requests,'work':spent,'cumulative_work':e['work'],'queries':e['queries'],'search':e['report']}
        self.events.append(out);return deepcopy(out)

    def freeze(self,key):
        e=self.episodes[key]
        if e['state']!='candidate' or e['scope'] is not None:raise ValueError('eligible candidate required')
        e['revision']+=1;e['scope']={'kind':'transfer_inquiry','key':key,'revision':e['revision'],'term':digest(e['term']),'development':digest(list(e['rows'].items())),'prior_audit':digest(sorted(e['audit_inputs'],key=repr)),'productions':[list(v) for v in e['parents']]};e['state']='awaiting_audit'
        return deepcopy(e['scope'])

    def audit(self,key,authority,receipts):
        e=self.episodes[key];scope=e['scope']
        if scope is None:raise ValueError('freeze candidate first')
        if scope['term']!=digest(e['term']) or scope['development']!=digest(list(e['rows'].items())):raise ValueError('frozen inquiry changed')
        accepted=authority.verify(receipts,scope);inputs=set(next(iter(accepted.values())))
        if not 5<=len(inputs)<=64 or inputs&set(e['rows']) or inputs&e['audit_inputs'] or inputs&set(e['pool']) or any(set(v)!=inputs for v in accepted.values()):raise ValueError('fresh disjoint audit inputs required')
        checks=[(x,st.evaluate(e['term'],x,{}),[v[x] for v in accepted.values()]) for x in sorted(inputs,key=repr)]
        good=all(p is not None and all(y==p for y in votes) for _,p,votes in checks)
        e['audit_inputs'].update(inputs);e['scope']=None
        if good:
            e['state']='audited';e['suspect']=False;self.models[key]={'term':e['term'],'pattern':abstract(e['term'],atoms_for(tuple(e['rows']))),'active':True,'scope':scope,'parents':e['parents']}
        else:
            e['state']='developing';e['term']=None;e['report']=None
            # A rejected fit cannot simply be frozen again. Require a fresh
            # development observation; sealed values are never training data.
            e['state']='blocked' if not set(e['pool'])-set(e['rows'])-e['denials'] else 'recovery'
        result={'key':key,'promoted':good,'checks':checks,'scope':scope,'term':self.models[key]['term'] if good else None,'actual_source_independence_verified':False}
        self.events.append(result);return deepcopy(result)

    def predict(self,key,x):
        m=self.models.get(key)
        return None if m is None or not m['active'] or self.episodes[key]['suspect'] else st.evaluate(m['term'],x,{})

    def challenge(self,key,x,observed):
        e=self.episodes[key];x=st.data(x);y=st.data(observed)
        if x in e['audit_inputs']:raise ValueError('sealed audit input cannot enter development')
        m=self.models.get(key);p=None if m is None or not m['active'] else st.evaluate(m['term'],x,{})
        if p==y and p is not None:return {'retained':True,'prediction':p}
        if key not in self.models or not self.models[key]['active']:raise ValueError('no current model')
        self.models[key]['active']=False
        # The changed law may invalidate old evidence. Begin a fresh epoch,
        # keeping the old model and observations in the event history.
        self.events.append({'key':key,'event':'contradiction','old_rows':list(e['rows'].items()),'input':x,'observed':y,'prediction':p})
        e.update(rows={x:y},scope=None,term=None,state='developing',report=None,attempted=set(),denials=set(),suspect=False,monitor_counts={},prior_term=self.models[key]['term'],prior_identity=(key,digest(self.models[key]['scope'])),failures=0)
        return {'retained':False,'prediction':p,'status':'reopened'}

    def monitor(self,measure,*,queries):
        """Investigate a trusted law without a task-specific host question.

        Three repeat measurements are a bounded noise/change check, not an
        independence certificate. A suspicious model abstains until resolved.
        """
        if type(queries) is not int or not 3<=queries<=16:raise ValueError('monitor grant requires at least three observations')
        active=[(k,e) for k,e in self.episodes.items() if e['state']=='audited' and self.models[k]['active']]
        if not active:return {'status':'no_current_law'}
        key,e=min(active,key=lambda p:(not p[1]['suspect'],sum(p[1]['monitor_counts'].values()),p[0]))
        candidates=[x for x in e['pool'] if x not in e['audit_inputs']]
        if not candidates:return {'status':'no_authorized_probe','key':key}
        x=min(candidates,key=lambda x:(x!=e.get('suspect_input'),e['monitor_counts'].get(x,0),x in e['rows'],repr(x)))
        p=st.evaluate(self.models[key]['term'],x,{});votes=[];denied=0
        for _ in range(3):
            try:votes.append(st.data(measure(key,x)))
            except (ResourceStop,OSError,ValueError,TypeError):denied+=1
        e['monitor_counts'][x]=e['monitor_counts'].get(x,0)+1
        result={'key':key,'input':x,'prediction':p,'observations':votes,'denied':denied,'queries':3}
        if len(votes)==3 and len(set(votes))==1 and votes[0]!=p:
            result.update(status='persistent_contradiction',recovery=self.challenge(key,x,votes[0]))
        elif votes.count(p)>=2:
            # Retain on a majority, but do not treat this as fresh promotion or
            # an independent audit. An earlier unresolved different probe is
            # conservatively kept quarantined until that same probe is checked.
            if not e['suspect'] or e.get('suspect_input')==x:e['suspect']=False;e.pop('suspect_input',None)
            result['status']='consistent' if votes.count(p)==3 else 'isolated_disagreement'
        else:
            e['suspect']=True;e['suspect_input']=x;result['status']='uncertain_observations'
        self.events.append(deepcopy(result));return result

    def objective(self,key,goal,axes,offered,*,work):
        """Construct a new input from authorized axes using an acquired law.

        The axes describe allowed values, not a list of candidate answers.
        Output is a proposal; the host must check it in the actual environment.
        """
        if type(work) is not int or not 1<=work<=100000:raise ValueError('bounded objective grant')
        if not isinstance(axes,(tuple,list)) or not 1<=len(axes)<=8:raise ValueError('authorized axes required')
        if any(not isinstance(a,(list,tuple)) or not 1<=len(a)<=64 for a in axes):raise ValueError('bounded nonempty axis')
        axes=tuple(tuple(dict.fromkeys(st.data(v) for v in a)) for a in axes)
        if any(not a or len(a)>64 for a in axes):raise ValueError('bounded nonempty axis')
        if not isinstance(offered,dict) or len(offered)>32 or any(type(k) is not str for k in offered):raise ValueError('bounded choice inventory')
        goal=st.data(goal);choices={};used=0;unresolved=False
        if key not in self.models or not self.models[key]['active'] or self.episodes[key]['suspect']:return {'status':'unverified_law','proposal':None,'work':0}
        for label,v in sorted(offered.items()):
            x=st.data(v)
            if type(x) is not tuple or len(x)!=len(axes) or any(a not in allowed for a,allowed in zip(x,axes)):
                choices[label]='outside_authorized_axes';continue
            if used>=work:choices[label]='budget';continue
            used+=1;y=self.predict(key,x);choices[label]='model_valid' if y==goal else 'unresolved' if y is None else 'goal_not_met'
        for label in choices:
            if choices[label]=='model_valid':return {'status':'offered_solution','selected':label,'proposal':st.data(offered[label]),'choices':choices,'work':used,'world_verified':False}
        for x in product(*axes):
            if used>=work:return {'status':'search_budget','proposal':None,'choices':choices,'work':used,'world_verified':False}
            used+=1
            y=self.predict(key,x);unresolved|=y is None
            if y==goal:return {'status':'constructed_alternative','proposal':x,'choices':choices,'work':used,'world_verified':False}
        return {'status':'unresolved_model_coverage' if unresolved else 'no_model_solution_in_axes','proposal':None,'choices':choices,'work':used,'world_verified':False}

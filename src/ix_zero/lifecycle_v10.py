"""Host-bounded v10 lifecycle: acquisition, execution, quarantine and repair.

All results are conditional on declared static scope and supplied references.
The host chooses context and supplies calibration cohorts and actions. The
learner never receives evaluator truth at deployment, never runs source code,
and never invents new action grants. This is not an unrestricted agent.
"""
from dataclasses import dataclass
from copy import deepcopy
from .capability_v10 import digest, compose_relational
from .instrument_v10 import Corpus, Recorder, learn, execute, seal, restore_tool, bit
from .cumulative_v10 import Trace, features, raw_features, fit, fit_raw_tree, tool_record, validate_bank
from .reciprocal_v10 import truth, relation_table, repair, program, rebind, validate_candidate, constraints
from .evidence_v10 import readout

@dataclass(frozen=True)
class Grant:
    episode: str
    slots: int
    read: object
    reference: object = None
    static: bool = True
    budget: int | None = None

class Lifecycle:
    """One explicit context; snapshots are detached, and old banks stay intact.

    `Grant` callbacks are trusted host capabilities. No authenticity is implied
    by hashing. Reference callbacks are used only for training/validation.
    """
    def __init__(self, *, raw_only=False):
        self.raw_only=bool(raw_only);self._bank={};self._aliases={};self._blocked=set()
        self._used=set();self._events=[];self._history=[]

    def state(self):
        return deepcopy({'bank':self._bank,'aliases':self._aliases,'blocked':sorted(self._blocked),'history':self._history,'events':self._events})

    def _event(self,kind,record):
        row={'seq':len(self._events),'kind':kind,'record':deepcopy(record),'previous':self._events[-1]['digest'] if self._events else '0'*64}
        self._events.append(dict(row,digest=digest(row)))
        return deepcopy(record)

    def _claim(self,g,*,reference=False):
        if type(g) is not Grant or not isinstance(g.episode,str) or not g.episode or g.episode in self._used or type(g.static) is not bool or not callable(g.read):raise ValueError('invalid or reused grant')
        raw_features(g.slots)
        if reference != callable(g.reference) or (not reference and g.reference is not None):raise ValueError('reference grant mismatch')
        if g.budget is not None and (type(g.budget) is not int or not 0<=g.budget<=3*g.slots):raise ValueError('grant budget')
        self._used.add(g.episode)

    def _trace(self,g,bank,*,reference=False):
        self._claim(g,reference=reference)
        return Trace(g.episode,g.slots,g.read,bank,budget=g.budget) if g.static else None

    def _evaluate(self,g,p,bank,*,key=None,reference=False):
        tr=self._trace(g,bank,reference=reference)
        value=None if tr is None or (p is None and key is None) else tr.call(key,tuple(range(g.slots))) if key is not None else tr.evaluate(p)
        ref=g.reference() if reference and tr is not None else None
        if ref is not None and not bit(ref):raise ValueError('invalid reference')
        return {'episode':g.episode,'value':value,'reference':ref,'trace':None if tr is None else tr.snapshot(),'status':'unsupported_dynamic_scope' if tr is None else 'withheld' if value is None else 'conditional_proposal','authorization':False}

    def _admit(self,name,t):
        if not isinstance(name,str) or not name or name in self._aliases:raise ValueError('duplicate task name')
        new=dict(self._bank);new[t['identity']]=deepcopy(t);validate_bank(new)
        self._bank=new;self._aliases[name]=t['identity']

    def acquire_instrument(self,name,corpus,validation):
        if self.raw_only:raise ValueError('raw-only control')
        if not isinstance(corpus,Corpus) or len(corpus.actions)!=3 or self._used.intersection(corpus.episodes):raise ValueError('instrument corpus scope')
        if name in self._aliases:raise ValueError('duplicate task name')
        self._used.update(corpus.episodes);learned=learn(corpus);rows=[]
        for g in validation:
            if g.slots!=1 or not g.static or g.budget not in (None,corpus.depth):raise ValueError('instrument validation scope')
            self._claim(g,reference=True)
            rec=Recorder(g.episode,corpus.actions,corpus.depth,lambda a:g.read(0,corpus.actions.index(a)),reference=g.reference)
            execute(learned['program'],rec);rec.reference();rows.append(rec.receipts)
        t=restore_tool(seal(learned,rows,corpus));admitted=t['admitted'] and t['validation']['withheld']==0
        wrapper=tool_record(1,{'kind':'tree','instrument':t},t['source'],t['validation_digest']) if admitted else None
        if wrapper:self._admit(name,wrapper)
        from dataclasses import asdict
        return self._event('instrument',{'name':name,'learned':learned,'source_receipts':corpus.receipt_count,'validation':[[asdict(r) for r in q] for q in rows],'tool':wrapper})

    def _usable(self):return {k:v for k,v in self._bank.items() if k not in self._blocked}

    def acquire_round(self,jobs):
        """All offered tasks see one frozen bank; successful tools admitted together.

        Jobs map opaque task IDs to (arity, source grants, validation grants).
        No built-in A/B/C sequence. Source policy calls available tools first,
        then reads raw ports. Raw-only control receives same host probe caps.
        """
        if len(jobs)>12 or set(jobs)&set(self._aliases):raise ValueError('job inventory')
        bank={} if self.raw_only else self._usable();records={};admissions={}
        for name,(arity,source,validation) in jobs.items():
            fs=features(arity,bank);rows=[]
            if not 1<=len(source)<=512 or not 1<=len(validation)<=512:raise ValueError('cohort cap')
            for g in source:
                if g.slots!=arity:raise ValueError('source arity')
                tr=self._trace(g,bank,reference=True)
                observed={} if tr is None else {f:tr.feature(f) for f in fs if f[0]=='call'}
                if tr is not None:observed.update((f,tr.feature(f)) for f in fs if f[0]=='raw')
                y=g.reference() if tr is not None else None
                if y is not None and not bit(y):raise ValueError('invalid reference')
                rows.append({'episode':g.episode,'features':tuple(observed.get(f) for f in fs),'reference':y,'trace':None if tr is None else tr.snapshot()})
            valid=[r for r in rows if bit(r['reference'])];matrix=[r['features'] for r in valid];labels=[r['reference'] for r in valid]
            p=None;work={}
            if valid:
                p,work=fit_raw_tree(matrix,labels,fs,allow_missing=True) if self.raw_only else fit(matrix,labels,fs)
            checks=[]
            for g in validation:
                if g.slots!=arity:raise ValueError('validation arity')
                checks.append(self._evaluate(g,p,bank,reference=True))
            accepted=p is not None and all(bit(r['reference']) and r['value']==r['reference'] for r in checks)
            t=tool_record(arity,p,digest({'features':fs,'rows':rows}),digest(checks)) if accepted else None
            if t:admissions[name]=t
            records[name]={'arity':arity,'features':fs,'source':rows,'program':p,'work':work,'validation':checks,'tool':t}
        # Validate whole admission transaction before publishing any of it.
        nextbank=dict(self._bank);nextbank.update((t['identity'],t) for t in admissions.values());validate_bank(nextbank)
        self._bank=nextbank;self._aliases.update((n,t['identity']) for n,t in admissions.items())
        return self._event('acquisition_round',records)

    def predict(self,name,g):
        key=self._aliases.get(name);bank=self._usable()
        if key not in bank:key=None
        if key is not None and bank[key]['arity']!=g.slots:raise ValueError('target arity')
        return self._event('prediction',dict(self._evaluate(g,None,bank,key=key),name=name))

    def _dependents(self,key):
        result={key}
        while True:
            nxt=result|{k for k,t in self._bank.items() if any(f[0]=='call' and f[1] in result for f in t['program'].get('features',()))}
            if nxt==result:return result
            result=nxt

    def monitor(self,name,g):
        key=self._aliases[name];t=self._bank[key]
        if t['arity']!=g.slots:raise ValueError('monitor arity')
        r=self._evaluate(g,None,self._bank,key=key,reference=True)
        # Missing reference, denied action, dynamic contract or mismatch cannot
        # establish validity. Quarantine affected descendants in this context.
        if not bit(r['reference']) or r['value']!=r['reference']:
            self._blocked.update(self._dependents(key))
        return self._event('monitor',dict(r,name=name,blocked=sorted(self._blocked)))

    def repair_instrument(self,name,relation_name,rows,direct_validation,descendant_grants,*,language='full'):
        """A later acquired relation constrains earlier map repairs.

        Rows and direct validation are host-granted independent reference
        records, not descendant predictions. Full direct validation over the
        eight input rows is mandatory. No failed repair reactivates a stale tool.
        """
        key=self._aliases[name];rel=self._aliases[relation_name];old=truth(key,self._bank)
        rule=relation_table(rel,self._bank,key);affected=self._dependents(key)
        self._blocked.update(affected)
        # Disallow evidence replay as fresh acquisition/validation.
        ids=[r['episode'] for r in list(rows)+list(direct_validation)]
        if len(set(ids))!=len(ids) or self._used.intersection(ids):raise ValueError('reused repair evidence')
        self._used.update(ids)
        search=repair(old,rows,rule,language=language);candidate=search['candidate'];validation=None;checks={};admitted=False;lineage=None;work=None
        required={n for n,k in self._aliases.items() if k in affected and k!=key}
        if set(descendant_grants)!=required:raise ValueError('descendant validation inventory')
        if candidate is not None:
            validation=validate_candidate(candidate,direct_validation)
            complete={inds[0] for inds,y in constraints(direct_validation) if len(inds)==1}==set(range(8))
            if complete and validation['wrong']==validation['missing']==0:
                p,work=program(candidate);new=tool_record(1,p,digest(rows),digest(direct_validation))
                provisional,link=rebind(self._bank,key,new,digest(direct_validation))
                for n,grants in descendant_grants.items():
                    if not grants or len(grants)>512:raise ValueError('descendant validation scope')
                    newkey=link[self._aliases[n]]
                    checks[n]=[]
                    for g in grants:
                        if g.slots!=provisional[newkey]['arity']:raise ValueError('descendant validation arity')
                        checks[n].append(self._evaluate(g,None,provisional,key=newkey,reference=True))
                admitted=all(bit(r['reference']) and r['value']==r['reference'] for rs in checks.values() for r in rs)
                if admitted:
                    sealed,link=rebind(self._bank,key,new,digest({'bank':provisional,'checks':checks}))
                    self._history.append({'bank':deepcopy(self._bank),'aliases':dict(self._aliases),'blocked':sorted(self._blocked)})
                    self._bank=sealed;self._aliases={n:link[k] for n,k in self._aliases.items()};self._blocked={link[k] for k in self._blocked-affected};lineage=link
        return self._event('repair',{'name':name,'relation':relation_name,'rows':rows,'direct_validation':direct_validation,'search':search,'validation':validation,'descendant_checks':checks,'admitted':admitted,'lineage':lineage,'program_work':work})

    def predict_retained(self,index,name,g,*,prior_context=False):
        """Explicit host selection of a previous context, not inferred context.

        A retained capability is still conditional on the prior contract.
        The host must explicitly assert that contract before any action.
        """
        if prior_context is not True or type(index) is not int or not 0<=index<len(self._history):raise ValueError('prior context grant')
        old=self._history[index];key=old['aliases'].get(name)
        if key is not None and old['bank'][key]['arity']!=g.slots:raise ValueError('retained target arity')
        return self._event('retained_prediction',dict(self._evaluate(g,None,old['bank'],key=key),name=name,archive_index=index))

    def grid(self,train,inputs,*,library=None,ranker=None,prefix_limit=8,budget=10000,per_call=2000):
        """Grid path accepts demonstrations, not held-out expected outputs.

        Grid macros and slot instruments have different types: no invented
        cross-domain translation. Neural rankers are optional proposal orderers.
        """
        return self._event('grid',compose_relational(train,inputs,library=library,ranker=ranker,prefix_limit=prefix_limit,budget=budget,per_call=per_call))

    def evidence(self,session,channel,x):return self._event('evidence',readout(session,channel,x))

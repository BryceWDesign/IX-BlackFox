"""Learn a small search-dispatch program from comparative learning episodes.

The learner measures its own candidate-generation procedures on a development
partition and scores their predictions on withheld development observations.
A separate prospective study partition evaluates the frozen dispatch rule.
No future task audit or test label enters the selection of that task's method.
"""
from copy import deepcopy
from . import structural as st
from .adaptive import digest
from .factorized_inquiry import factor_search
from .transfer_inquiry import search

METHODS=('global','factor')


def features(observed):
    xs=tuple(observed);ys=tuple(observed.values())
    def leaves(x):
        if type(x) is tuple:
            for a in x:yield from leaves(a)
        else:yield x
    z=tuple(v for x in xs for v in leaves(x));n=len(xs)
    def ratio(a,b):return 1000*a//max(1,b)
    return (ratio(sum(type(v) is str for v in z),len(z)),
            ratio(sum(type(v) is int and v<0 for v in z),len(z)),
            ratio(sum(type(x) is tuple for x in xs),n),
            ratio(sum(len(x) if type(x) is tuple else 1 for x in xs),n),
            ratio(len(set(ys)),n),
            ratio(sum(y in tuple(leaves(x)) for x,y in observed.items()),n),
            ratio(sum(type(y) is int and y<0 for y in ys),n),
            ratio(sum(type(y) is tuple for y in ys),n))


def select(program,x):
    if program[0]=='fixed':return program[1]
    _,i,threshold,low,high=program
    return low if x[i]<=threshold else high


def compare(rows,*,work):
    """Fair paired comparison with disjoint held-back development examples."""
    if type(work) is not int or not 1000<=work<=2_000_000:raise ValueError('bounded method study grant')
    observed=dict((st.data(x),st.data(y)) for x,y in rows)
    if not 12<=len(observed)<=64:raise ValueError('12..64 distinct developmental observations required')
    pairs=tuple(observed.items());cut=len(pairs)*3//4;fit=dict(pairs[:cut]);valid=pairs[cut:];reports={}
    for name in METHODS:
        r=factor_search(fit,work=work) if name=='factor' else search(fit,work=work)
        term=r['terms'][0] if r['terms'] else None
        predicted=[st.evaluate(term,x,{}) if term is not None else None for x,_ in valid]
        checks=[{'input':x,'expected':y,'prediction':p} for (x,y),p in zip(valid,predicted)]
        correct=sum(p==y for (_,y),p in zip(valid,predicted));wrong=sum(p is not None and p!=y for (_,y),p in zip(valid,predicted));abstain=len(valid)-correct-wrong
        reports[name]={'term':term,'work':r['work']+(len(valid) if term is not None else 0),'correct':correct,'wrong':wrong,'abstain':abstain,'checks':checks,'status':r['status']}
    return {'features':features(fit),'fit':list(fit.items()),'validation':list(valid),'reports':reports,'grant':work,'validation_size':len(valid)}


class MethodMemory:
    """Construct and prospectively test a data-derived dispatch expression."""
    def __init__(self):self.training=[];self.confirmation=[];self.program=None;self.status='collecting';self.identities=set();self.frozen=None

    def study(self,key,rows,*,work):
        if self.status not in ('collecting','frozen'):raise ValueError('method campaign closed')
        if type(key) is not str or not key or key in self.identities:raise ValueError('fresh method study identity required')
        if len(self.identities)>=128:raise ValueError('method study capacity')
        r=compare(rows,work=work);r['key']=key
        (self.training if self.status=='collecting' else self.confirmation).append(deepcopy(r));self.identities.add(key);return deepcopy(r)

    @staticmethod
    def totals(records,program):
        chosen=[r['reports'][select(program,r['features'])] for r in records]
        return {k:sum(r[k] for r in chosen) for k in ('correct','wrong','abstain','work')}

    @staticmethod
    def quality(r):return (r['wrong'],-r['correct'],r['work'])

    def construct(self):
        if self.status!='collecting' or len(self.training)<6:raise ValueError('at least six prior method studies required')
        candidates=[('fixed',m) for m in METHODS];n=len(self.training[0]['features'])
        # Derive thresholds from measured features, not task-family labels.
        # Require support on both sides; never store task identifiers as rules.
        for i in range(n):
            for v in sorted({r['features'][i] for r in self.training})[:-1]:
                k=sum(r['features'][i]<=v for r in self.training)
                if 3<=k<=len(self.training)-3:
                    candidates.extend(('split',i,v,a,b) for a,b in (METHODS,METHODS[::-1]))
        self.program=min(candidates,key=lambda p:(self.quality(self.totals(self.training,p)),p[0]!='fixed',repr(p)))
        self.frozen=digest({'training':self.training,'program':self.program});self.status='frozen'
        return {'status':self.status,'program':self.program,'candidates':len(candidates),'training_identity':self.frozen,'training':self.totals(self.training,self.program),'controls':{m:self.totals(self.training,('fixed',m)) for m in METHODS}}

    def confirm(self):
        if self.status!='frozen' or len(self.confirmation)<6:raise ValueError('at least six fresh prospective studies required')
        if self.frozen!=digest({'training':self.training,'program':self.program}):raise ValueError('frozen method program changed')
        result=self.totals(self.confirmation,self.program);controls={m:self.totals(self.confirmation,('fixed',m)) for m in METHODS}
        # Strictly better coverage/cost with no increase in wrong predictions
        # compared with either static method. No promotion on a tie.
        supported=all(result['wrong']<=c['wrong'] and result['correct']>=c['correct'] and self.quality(result)<self.quality(c) for c in controls.values())
        self.status='supported' if supported else 'not_supported'
        return {'status':self.status,'program':self.program,'prospective':result,'controls':controls,'study_work':sum(a['work'] for r in self.training+self.confirmation for a in r['reports'].values()),'training_studies':len(self.training),'prospective_studies':len(self.confirmation),'claim':'fixed-observation dispatch comparison; not end-to-end or unrestricted self-improvement'}

"""Authored controlled comparison of semantic revision and representation choice.
No third-party code; reference environment is separate from the learner.
All reference labels are obtained after the corresponding proposal or freeze.
The two signed observers simulate separate registered sources, NOT independent labs.
"""
import argparse,copy,json,random,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from ix_zero.continuous_semantics import ContinuousMemory,encode,encode_world,decode
from ix_zero.adaptive import Authority,sign_measurements
from ix_zero.grounded_semantics import SemanticMemory,generate_probes,fit,input_case

FAMILIES=('unchanged','difference','maximum','conditional','two_changes','rare_change','product','quadratic','nonlocal','unsupported')
KEYS={'local-a':b'a'*32,'local-b':b'b'*32}
AUTH=Authority({n:(k,[n]) for n,k in KEYS.items()})
class World:
    def __init__(self,seed):
        self.rng=random.Random(seed);self.n=0;self.f='f'+str(self.rng.randrange(100000));self.g='g'+str(self.rng.randrange(100000));self.verb='v'+str(self.rng.randrange(100000));self.slot=self.rng.randrange(3)
    def case(self,spread=25,size=3):
        self.n+=1;names=[f'n{self.n}_{i}' for i in range(size)];s={n:{self.f:self.rng.randint(-spread,spread),self.g:self.rng.randint(-spread,spread)} for n in names};w=names[:2];w.insert(self.slot,self.verb);return [s,w]
    def observe(self,x,law='unchanged'):
        s,w=x;a,b=[z for z in w if z!=self.verb];f,g=self.f,self.g;u,v=s[a][f],s[b][f];p,q=s[a][g],s[b][g];y=copy.deepcopy(s)
        if law=='difference':y[b][f]=u-v
        elif law=='maximum':y[b][f]=max(u,v)
        elif law=='conditional':y[b][f]=u if p<q else v
        elif law=='two_changes':y[b][f]=max(u,v);y[a][g]=p+q
        elif law=='rare_change':y[b][f]=u+v if u>20 and v>20 else u
        elif law=='product':y[b][f]=u*v
        elif law=='quadratic':y[b][f]=u*u+2*v-p
        elif law=='unsupported':y[b][f]=u^v
        else:y[b][f]=u
        if law=='nonlocal':y[next(z for z in s if z not in (a,b))][f]+=1
        return y
    def labels(self,xs,law):return [[x,self.observe(x,law)] for x in xs]

def audit(e,world,xs,law):
    if not e.draft:return None
    scope=e.freeze();rows=[[encode(x),encode_world(world.observe(x,law))] for x in xs]
    return e.audit(AUTH,[sign_measurements(n,k,scope,rows) for n,k in KEYS.items()])

def score(predict,world,xs,law):
    rows=[{'input':x,'prediction':predict(*x),'actual':world.observe(x,law)} for x in xs]
    return {'correct':sum(r['prediction']==r['actual'] for r in rows),'wrong':sum(r['prediction'] is not None and r['prediction']!=r['actual'] for r in rows),'abstain':sum(r['prediction'] is None for r in rows),'rows':rows}

class Pool:
    def __init__(self,w,xs,law):self.w=w;self.inputs=xs;self.law=law;self.log=[]
    def observe(self,x):
        y=self.w.observe(x,self.law);self.log.append([x,y]);return y

def trial(seed,law,queries=24,held=48):
    w=World(seed);initial=[w.case() for _ in range(8)];initial_a=[w.case(size=4) for _ in range(12)];change=[w.case() for _ in range(2)];a=[w.case(size=4) for _ in range(16)];h=[w.case(spread=45,size=5) for _ in range(held)];# independent heldout extreme pair, not supplied to learner
    # Deliberately ensure the held set actually tests both sides of rare threshold.
    for i,x in enumerate(h[:4]):
        s,words=x;u,v=[z for z in words if z!=w.verb];s[u][w.f]=31+i;s[v][w.f]=29+i
    out={'seed':seed,'law':law,'arms':{}}
    for label,poly,reuse,piece in [('continuous',True,True,True),('no_polynomial',False,True,True),('no_guarded',True,True,False),('no_prior_preference',True,False,True)]:
        m=ContinuousMemory();e=m.begin(w.verb,w.labels(initial,'unchanged'),radius=30,seed=seed);e.advance(lambda x:w.observe(x),queries=16,polynomial=poly,reuse=reuse,piecewise=piece);before=audit(e,w,initial_a,'unchanged');prior=score(m.predict,w,h,law);rev=None;mon=None
        if before and before['complete']:
            # Host invokes a scheduled monitoring window; learner creates probes.
            mon=m.monitor(w.verb,lambda x:w.observe(x,law),queries=6,seed=seed+1)
            if mon['status']=='revision_started':
                e=m.episodes[w.verb];e.advance(lambda x:w.observe(x,law),queries=queries,polynomial=poly,reuse=reuse,piecewise=piece);rev=audit(e,w,a,law)
        result=score(m.predict,w,h,law)
        out['arms'][label]={'before':before,'prior':prior,'monitor':mon,'revision':rev,'result':result,'ledger':m.ledger()}
    # Original full refit control receives two fresh transition observations,
    # native-generated perturbation pool, the same audit inputs and query budget.
    train=w.labels(change,law);pool=Pool(w,generate_probes(train,limit=144),law);aud=Pool(w,a,law)
    try:r=fit(train,pool,aud,query_budget=queries)
    except ValueError as exc:r={'promoted':False,'model':None,'reason':str(exc),'queries':[],'audit':[]}
    from ix_zero.grounded_semantics import apply_model
    out['arms']['old_refit']={'revision':r,'result':score(lambda s,words:apply_model(r['model'],s,words) if r['promoted'] else None,w,h,law)}
    ledger=out['arms']['continuous']['ledger'];monitor_rows=[[decode(c['input']),{n:dict(fs) for n,fs in c['observed']}] for c in ledger['challenges']]
    if len(monitor_rows)>=2:
        train=monitor_rows;pool=Pool(w,generate_probes(train,limit=144),law);aud=Pool(w,a,law)
        try:r=fit(train,pool,aud,query_budget=queries)
        except ValueError as exc:r={'promoted':False,'model':None,'reason':str(exc),'queries':[],'audit':[]}
    else:r={'promoted':False,'model':None,'reason':'no_monitoring_observations','queries':[],'audit':[]}
    out['arms']['old_matched_monitor_refit']={'revision':r,'result':score(lambda s,words:apply_model(r['model'],s,words) if r['promoted'] else None,w,h,law)}
    return out

def campaign(seed,trials,queries=24,held=48):
    runs=[trial(seed+i*len(FAMILIES)+j,law,queries,held) for i in range(trials) for j,law in enumerate(FAMILIES)];summary={}
    for arm in runs[0]['arms']:
        rows=[r['arms'][arm] for r in runs];summary[arm]={k:sum(r['result'][k] for r in rows) for k in ('correct','wrong','abstain')}
        summary[arm]['by_family']={law:{k:sum(r['arms'][arm]['result'][k] for r in runs if r['law']==law) for k in ('correct','wrong','abstain')} for law in FAMILIES}
        if not arm.startswith('old_'):
            summary[arm]['monitoring']={s:sum(r['monitor'] is not None and r['monitor']['status']==s for r in rows) for s in ('revision_started','consistent_on_monitored_inputs','representation_gap','more_evidence_required')}
            summary[arm]['retained_components']=sum(len((r['revision'] or {}).get('retained',[])) for r in rows)
            summary[arm]['development_queries']=sum(sum(e['report']['queries'] for e in r['ledger']['episodes']) for r in rows)
            summary[arm]['monitoring_queries']=sum((r['monitor'] or {}).get('observations',0) for r in rows)
            summary[arm]['work_proxy']=sum(sum(e['report']['work_proxy'] for e in r['ledger']['episodes']) for r in rows)
        else:summary[arm]['development_queries']=sum(len(r['revision']['queries']) for r in rows)
    return {'scope':'authored finite structured transition laws; simulated signed roots, not independent real observers; arms share cases, unequal development and search work','seed':seed,'trials':trials,'queries':queries,'held':held,'summary':summary,'runs':runs}

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--seed',type=int,default=764930);p.add_argument('--trials',type=int,default=1);p.add_argument('--queries',type=int,default=24);p.add_argument('--held',type=int,default=48);p.add_argument('--out',type=Path);a=p.parse_args();d=campaign(a.seed,a.trials,a.queries,a.held);print(json.dumps(d['summary'],indent=2));
    if a.out:a.out.write_text(json.dumps(d,sort_keys=True,separators=(',',':'))+'\n',encoding='utf-8')

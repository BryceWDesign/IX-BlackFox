"""Replay the retained project-owned Unfamiliar World test under the new API.
Historical input partitions are known research fixtures, not fresh external tests.
"""
import argparse,copy,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from ix_zero.continuous_semantics import ContinuousMemory,encode,encode_world
from ix_zero.adaptive import Authority,sign_measurements

KEYS={'fixture-a':b'a'*32,'fixture-b':b'b'*32}
AUTH=Authority({n:(k,[n]) for n,k in KEYS.items()})
def observe(raw,shift=False):
    s,w=raw;a,v,b=w;y=copy.deepcopy(s)
    if v=='tal':y[b]['mur']=s[a]['mur']-s[b]['mur'] if shift else s[a]['mur']
    elif v=='vrek':y[a]['pel'],y[b]['pel']=s[b]['pel'],s[a]['pel']
    elif v=='sorn':
        if s[a]['pel']<s[b]['pel']:y[b]['mur']=s[a]['mur']
    else:raise ValueError('unknown action')
    return y

def same_name(raw):
    s,w=raw;return [s,['tal' if v=='tal2' else v for v in w]]

def audit(ep,raws,shift=False):
    scope=ep.freeze();rows=[[encode(x),encode_world(observe(x,shift))] for x in raws]
    return ep.audit(AUTH,[sign_measurements(n,k,scope,rows) for n,k in KEYS.items()])

def score(m,rows,shift=False):
    results=[]
    for r in rows:
        x=same_name(r['input']);truth=observe(x,shift)
        if truth!=r['expected']:raise ValueError('historical oracle discrepancy')
        results.append({'input':x,'actual':truth,'prediction':m.predict(*x)})
    return {'correct':sum(r['prediction']==r['actual'] for r in results),'wrong':sum(r['prediction'] is not None and r['prediction']!=r['actual'] for r in results),'abstain':sum(r['prediction'] is None for r in results),'rows':results}

def plan(m,q,shift=False):
    r=m.plan(q['start'],q['goal'],depth=q['max_depth'],work=q['state_budget']);s=q['start']
    for w in r['actions'] or []:s=observe([s,w],shift)
    return {'plan':r,'achieved':all(s[n][f]==v for n,fs in q['goal'].items() for f,v in fs.items()),'actual_final':s}

def run():
    d=json.loads((ROOT/'results/v7_regressions/world.json').read_bytes());m=ContinuousMemory();out={'scope':'historical authored fixture; original initial/audit/heldout cases; newly generated learner development probes; simulated signed roots','initial':{}}
    for i,(v,raw) in enumerate(d['initial'].items()):
        tr=raw['request']['train'];e=m.begin(v,tr,seed=d['seed']+i,radius=30);e.advance(observe,queries=24);r=audit(e,[x for x,_ in raw['request']['audit']]);out['initial'][v]={'audit':r,'score':score(m,raw['score']['rows'])}
    out['initial_plan']=plan(m,d['initial_plan']['request'])
    out['before_detection']=score(m,d['shift_before_detection']['rows'],True)
    out['monitor']=m.monitor('tal',lambda x:observe(x,True),queries=6,seed=d['seed']+3)
    out['after_detection']=score(m,d['shift_after_detection']['rows'],True)
    e=m.episodes['tal'];e.advance(lambda x:observe(x,True),queries=24);out['recovery_audit']=audit(e,[same_name(x) for x,_ in d['recovery']['request']['audit']],True)
    out['recovery']=score(m,d['recovery']['score']['rows'],True);out['recovered_plan']=plan(m,d['recovered_plan']['request'],True);out['ledger']=m.ledger();return out

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path);a=p.parse_args();r=run();print('Initial:',{v:{k:x for k,x in a['score'].items() if k!='rows'} for v,a in r['initial'].items()});print('Shift:',{v:{k:x for k,x in r[v].items() if k!='rows'} for v in ('before_detection','after_detection','recovery')});print('Monitoring:',r['monitor']);print('Recovery audit:',r['recovery_audit']);print('Plans:',r['initial_plan']['achieved'],r['recovered_plan']['achieved'])
    if a.out:a.out.write_text(json.dumps(r,sort_keys=True,separators=(',',':'))+'\n',encoding='utf-8')

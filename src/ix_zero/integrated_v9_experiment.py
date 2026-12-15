"""Authored end-to-end Stage 5 experiment. Host and scorer kept outside learner.

Not an independent AGI benchmark. Train method on scalar source laws only;
then transfer to different 2-D action/context measurement tasks. A fixed
method and no-recall control are compared under equal offered action counts.
"""
import argparse
from collections import Counter
from dataclasses import asdict
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import random
from .cognitive_v9 import Source, canonical
from .continual_v9 import EpisodicStore, learn_method
from .continual_v9_experiment import source_episode
from .integrated_v9 import IntegratedInquiry

FAMILIES=('recurring','threshold','coupled','three_rows','factor_outside_eq','unseen','common_bias','uncalibrated','denied','contradictory_relation','changed')
ARMS=('recall_acquired','recall_fixed','cold_fixed')


def truth(family,x):
    i,j=x
    if family in ('recurring','common_bias','uncalibrated','denied','contradictory_relation','threshold','unseen'):
        return int(i>0),j
    if family=='changed':return 1-int(i>0),1-j
    if family=='factor_outside_eq':return int(i==j),int(i==j)
    if family=='coupled':return i^(j%2),int(i==j)
    if family=='three_rows':return int((i,j) in ((1,1),(2,0))),j
    raise ValueError(family)


def spec(seed,family):
    shape=(2,3) if family in ('coupled','factor_outside_eq') else (3,2)
    # Opaque IDs, host-defined port order. Held-out point varies; source and
    # changed context have identical encoding to permit a legitimate review.
    rng=random.Random(9000+seed)
    names=rng.sample(range(100,999),sum(shape)+2)
    a=tuple('a'+str(k) for k in names[:shape[0]])
    c=tuple('c'+str(k) for k in names[shape[0]:sum(shape)])
    channels=tuple(sorted('s'+str(k) for k in names[-2:]))
    domain=tuple(product(a,c));holdout=5 if family=='factor_outside_eq' else 0 if family in ('recurring','changed','common_bias','uncalibrated','contradictory_relation','denied') else seed%6
    direct=tuple(p for k,p in enumerate(domain) if k!=holdout)
    # Relation at the held-out direct point is actual extra information, not
    # an unseen joint query. For a fully unobserved point use only other points.
    rel=((holdout+1)%6,) if family in ('contradictory_relation','unseen') else (holdout,(holdout+1)%6)
    source=Source('cal','one_host_sensor_group',family!='uncalibrated')
    return a,c,channels,direct,rel,source,holdout


def episode(seed,family,arm,method,store,context,*,training=False):
    a,c,ch,direct,rel,source,holdout=spec(seed,family)
    if training:direct=tuple(product(a,c))
    obj=IntegratedInquiry(a,c,ch,direct,rel,source,memory=store,memory_context=context,
        method=method if arm=='recall_acquired' else ('feature',0),recall=arm!='cold_fixed',depth=2,seed=seed)
    direct_attempts=[]
    def measure(p):
        x=obj.encode(p);y=truth(family,x)
        if family=='common_bias':y=tuple(1-v for v in y)
        denied=family=='denied' and len(direct_attempts)==1
        direct_attempts.append({'point':x,'denied':denied,'value':None if denied else y})
        obj.observe_vector(p,None if denied else y,denied=denied)
    for _ in range(3):
        p=obj.choose_warm()
        if p is None:break
        measure(p)
    obj.build()
    for _ in range(3 if training else 2):
        p=obj.choose_direct()
        if p is None:break
        measure(p)
    obj.organize();relation_attempts=[]
    # Score predictions before actual relation measurement and after it.
    x=obj.domain[holdout]
    before={k:obj.forecast(k,x) for k in ch}
    p=obj.choose_relation()
    if p is not None:
        vals=truth(family,obj.domain[p.point]);y=vals[0]^vals[1]
        if family=='contradictory_relation':y^=1
        denied=family=='denied'
        relation_attempts.append({'point':p.point,'denied':denied,'value':None if denied else y})
        obj.observe_relation(p,None if denied else y,denied=denied)
    obj.consolidate()
    predictions=[]
    for k,expected in zip(ch,truth(family,x)):
        f=obj.forecast(k,x)
        views={'integrated':f,'before_relation':before[k],**f['parts']}
        scored={n:{'value':v['value'],'status':'withheld' if v['value'] is None else 'correct' if v['value']==expected else 'wrong','scope':v['status']} for n,v in views.items()}
        predictions.append({'channel':k,'point':x,'truth':expected,'views':scored})
    return {'seed':seed,'family':family,'arm':arm,'context':context,'holdout':holdout,'training':training,'relation_grant':rel,
            'direct_attempts':direct_attempts,'relation_attempts':relation_attempts,'predictions':predictions,'evidence':obj.evidence()}


def run(trials=4):
    if type(trials) is not int or not 1<=trials<=8:raise ValueError('trials 1..8')
    training=[source_episode(seed,family) for seed in (731,732) for family in ('twice','absolute')]
    groups=[[(r['features'],r['gain']) for r in ep['rows']] for ep in training]
    method=learn_method(groups)
    sources=[];runs=[];archives=[]
    for seed in range(trials):
        # Each arm and target starts with the same frozen source memory. No
        # target experiment trains the method or contaminates another arm.
        store=EpisodicStore();ctx='source-'+str(seed)
        src=episode(seed,'recurring','recall_fixed',method['term'],store,ctx,training=True)
        sources.append(src);frozen=store.export()
        policy={ctx+':'+c:(Source('cal','one_host_sensor_group',True),) for c in src['evidence']['embodiment']['channels']}
        for family in FAMILIES:
            for arm in ARMS:
                mem=EpisodicStore.restore(frozen,source_policies=policy)
                context=ctx if family=='changed' else 'target-'+family+'-'+str(seed)
                r=episode(seed,family,arm,method['term'],mem,context);runs.append(r)
                # Independently restore each final event history under explicit
                # host policy, including uncalibrated negative-control policy.
                policy2=dict(policy)
                policy2.update({context+':'+c:(Source('cal','one_host_sensor_group',family!='uncalibrated'),) for c in r['evidence']['embodiment']['channels']})
                exported=mem.export();restored=EpisodicStore.restore(exported,source_policies=policy2)
                if restored.export()!=exported:raise AssertionError('memory restore mismatch')
                archives.append({'seed':seed,'family':family,'arm':arm,'archive':exported.decode('ascii'),
                                 'sha256':sha256(exported).hexdigest()})
    totals={}
    for r in runs:
        for p in r['predictions']:
            for view,v in p['views'].items():
                key=(r['arm'],r['family'],view)
                totals.setdefault(key,Counter())[v['status']]+=1
    summary=[{'arm':a,'family':f,'view':v,**{k:counts[k] for k in ('correct','wrong','withheld')}} for (a,f,v),counts in sorted(totals.items())]
    return {'schema':1,'trials':trials,'training':training,'method':method,'sources':sources,'runs':runs,'archives':archives,'summary':summary}


def main():
    p=argparse.ArgumentParser();p.add_argument('--trials',type=int,default=1);p.add_argument('--check',action='store_true');p.add_argument('--out',type=Path,required=True);args=p.parse_args()
    result=run(args.trials);args.out.write_bytes(canonical(result))
    if args.check:
        assert len(result['runs'])==args.trials*len(FAMILIES)*len(ARMS)
        assert any(r['evidence']['bridge'] for r in (*result['sources'],*result['runs']))
        assert any(r['evidence']['retained'] for r in result['sources'])
        assert all(p['views']['integrated']['value'] is None for r in result['runs'] if r['family'] in ('uncalibrated','contradictory_relation') for p in r['predictions'])
    print('Integrated v9:',len(result['runs']),'target episodes,',len(result['archives']),'restored archives; training term',result['method']['term'])
    for arm in ARMS:
        for view in ('embodiment','organization','reflection','memory_candidate_bank','strict_agreement','integrated'):
            counts=Counter()
            for s in result['summary']:
                if s['arm']==arm and s['view']==view:
                    for k in ('correct','wrong','withheld'):counts[k]+=s[k]
            print(arm,view,dict(counts))

if __name__=='__main__':main()

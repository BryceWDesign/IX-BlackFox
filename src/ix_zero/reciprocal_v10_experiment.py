"""Authored reciprocal repair experiment. All truth and profile names stay host-side."""
import argparse,gzip,json
from itertools import product
from pathlib import Path
from random import Random
from .cumulative_v10_experiment import anchor,acquire,canonical
from .cumulative_v10 import Trace,tool_record
from .reciprocal_v10 import (INPUTS,MAPS,truth,local_maps,relation_table,measure,constraints,repair,program,rebind,validate_candidate,evaluate_constraint)
from .capability_v10 import digest

PROFILES=('native','swapped','selector_moved','inverted','nonlocal','nonlocal_majority','blind','denied','biased_relation','biased_all','no_anchor','dynamic')
ARMS=('frozen','guarded_old','direct_local','relation_local','relation_full','supplied_relation_full','fresh_direct_full','removed','restored','sham')

class Host:
    def __init__(self,old,profile,seed):
        self.old=old;self.profile=profile;self.seed=seed
    def label(self,row,variant=0):
        p=self.profile
        if p in ('swapped','biased_relation','biased_all','no_anchor','denied','dynamic'):
            return self.old[INPUTS.index((row[0],row[2],row[1]))]
        if p=='selector_moved':return self.old[INPUTS.index((row[1],row[0],row[2]))]
        if p=='inverted':return 1-self.old[INPUTS.index(row)]
        if p=='nonlocal':return sum(row)%2
        if p=='nonlocal_majority':return int(sum(row)>=2)
        if p=='blind':return variant%2
        return self.old[INPUTS.index(row)]
    def readings(self,tag,tuples,*,source=False,variant=0):
        expected=sum(self.label(r,variant+i) for i,r in enumerate(tuples))%2
        # References are separate host channels, not outputs of A or B.
        reported=expected
        if self.profile=='biased_relation' and source and len(tuples)==2:reported^=1
        if self.profile=='biased_all':
            # Consistent but false direct reference: parity is invariant under
            # global complement for even arity. This includes validation.
            reported^=len(tuples)%2
        if self.profile=='no_anchor' and source and len(tuples)==1:reported=None
        def read(i,j):
            if self.profile=='denied' and i==0 and j==0:return None
            return tuples[i][j]
        return measure(tag,len(tuples),read,lambda:reported,static=self.profile!='dynamic')


def dataset(host,seed,tag):
    order=list(INPUTS);Random(seed).shuffle(order);a=order[0]
    sparse=[host.readings(tag+':anchor',(a,),source=True)]
    sparse.extend(host.readings(tag+f':edge:{i}',(a,r),source=True) for i,r in enumerate(order[1:]))
    if host.profile=='blind':sparse.append(host.readings(tag+':contradict',(a,),source=True,variant=1))
    full=[host.readings(tag+f':direct:{i}',(r,),source=True) for i,r in enumerate(order)]
    if host.profile=='blind':full.append(host.readings(tag+':direct-contradict',(a,),source=True,variant=1))
    valid=[host.readings(tag+f':validation:{i}',(r,)) for i,r in enumerate(reversed(order))]
    if host.profile=='blind':valid.append(host.readings(tag+':validation-contradict',(a,),variant=1))
    return {'sparse':sparse,'full':full,'validation':valid}


def check_bank(bank,ids,host,tag,*,reported):
    # Separate cloned target episodes. Test all eight unary inputs and fixed seed-specific 32/64 pair/triple
    # samples. Prior calibration is exhaustive; these are not blind tasks. Actual interpreter calls generate receipt histories.
    outcomes={};traces=[]
    for name,key in ids.items():
        t=bank[key];n=t['arity'];counts={'correct':0,'wrong':0,'withheld':0,'probes':0,'calls':0,'reference_reads':0}
        # The unrelated direct tool uses a distinct, unchanged host interface.
        cases=list(product(INPUTS,repeat=n))
        if n>1:
            Random(host.seed+n).shuffle(cases);cases=cases[:32 if n==2 else 64]
        for i,rs in enumerate(cases):
            def read(slot,port):
                if host.profile=='denied' and slot==0 and port==0 and name!='unrelated':return None
                return rs[slot][port]
            ep=f'{tag}:{name}:{i}'
            if name!='unrelated' and host.profile=='dynamic':v=None;snap=None
            else:
                tr=Trace(ep,n,read,bank);v=tr.call(key,tuple(range(n)));snap=tr.snapshot()
            y=rs[0][0] if name=='unrelated' else sum(host.label(r,j) for j,r in enumerate(rs))%2
            if reported and name!='unrelated' and host.profile=='biased_all':y^=n%2
            # No evaluator truth is fed back during target execution.
            counts['withheld' if v is None else 'correct' if v==y else 'wrong']+=1
            counts['reference_reads']+=1
            if snap:counts['probes']+=len(snap['receipts']);counts['calls']+=len(snap['calls'])
            traces.append({'name':name,'episode':ep,'inputs':rs,'value':v,'reference':y,'trace':snap})
        outcomes[name]=counts
    return {'summary':outcomes,'traces':traces}


def prepare(seed):
    a,ar=anchor(seed);base={a['identity']:a};b=acquire('pair',seed,'m4:b',base);bt=b['tool'];base[bt['identity']]=bt
    c=acquire('triple',seed,'m4:c',base);ct=c['tool'];base[ct['identity']]=ct
    d=acquire('direct',seed,'m4:d',{});dt=d['tool'];base[dt['identity']]=dt
    ids={'A':a['identity'],'B':bt['identity'],'C':ct['identity'],'unrelated':dt['identity']}
    return base,ids,{'anchor':ar,'B':b,'C':c,'unrelated':d}


def run_arm(bank,ids,old,rule,host,data,tag,arm,*,target=True):
    # All compared arms use the same retained prior chain. Source evidence
    # is shared explicitly, not counted as free. Fresh-direct is a stronger
    # alternative reference grant, not an observation-matched arm.
    if arm=='restored':
        bank=json.loads(json.dumps(bank));rule=relation_table(ids['B'],bank,ids['A'])
    rows=data['full'] if arm=='fresh_direct_full' else data['sparse']
    used_rule=rule if arm in ('relation_local','relation_full','restored','guarded_old') else (0,1,1,0) if arm=='supplied_relation_full' else (0,0,0,0) if arm=='sham' else None
    lang='full' if arm in ('relation_full','supplied_relation_full','fresh_direct_full') else 'local'
    r=repair(old,rows,used_rule,language=lang)
    candidate=old if arm=='frozen' or (arm=='guarded_old' and not r['contradiction'] and r['candidate']==old) else None if arm=='guarded_old' else r['candidate']
    validation=None if candidate is None or arm=='frozen' else validate_candidate(candidate,data['validation'])
    admitted=arm=='frozen' or (validation is not None and validation['correct']>0 and validation['wrong']==validation['missing']==0)
    updated=bank;newids=ids;pw=None;desc=None
    if admitted and arm not in ('frozen','guarded_old'):
        p,pw=program(candidate)
        new=tool_record(1,p,digest(rows),digest(data['validation']))
        provisional,link=rebind(bank,ids['A'],new,digest({'direct_validation':data['validation'],'profile':tag,'scope':'pending_descendant_validation'}))
        newids={k:link[v] for k,v in ids.items()}
        desc=check_bank(provisional,newids,host,tag+':descendant-validation',reported=True)
        admitted=all(z['wrong']==z['withheld']==0 for z in desc['summary'].values())
        if admitted:
            # Seal descendant lineage with the actual validation record hash,
            # not the provisional identifier. The validation record retains
            # the exact provisional program bank and execution IDs.
            desc['provisional_bank']=provisional;desc['provisional_ids']=newids
            updated,link=rebind(bank,ids['A'],new,digest(desc))
            newids={k:link[v] for k,v in ids.items()}
        else:newids=ids
    # No fallback to a stale tool if a repair is rejected. Unrelated tool
    # remains usable. Frozen is deliberately unsafe negative control.
    active=newids if admitted else {'unrelated':ids['unrelated']}
    results=check_bank(updated,active,host,tag+':target',reported=False) if target else None
    if results is not None:
        for name in ids:
            if name not in active:results['summary'][name]={'correct':0,'wrong':0,'withheld':{1:8,2:32,3:64}[bank[ids[name]]['arity']],'probes':0,'calls':0,'reference_reads':0}
    return {'arm':arm,'search':r,'candidate':candidate,'validation':validation,'admitted':admitted,'program_work':pw,'bank':updated if admitted else None,'ids':newids if admitted else None,'descendant_validation':desc,'target':results,
            'cost':{'source_raw':sum(len(x['trace']['receipts']) for x in rows if x['trace']),'source_refs':sum(x['reference'] is not None for x in rows),'direct_validation_raw':sum(len(x['trace']['receipts']) for x in data['validation'] if x['trace']) if candidate is not None and arm!='frozen' else 0,'direct_validation_refs':sum(x['reference'] is not None for x in data['validation']) if candidate is not None and arm!='frozen' else 0}}


def summarize(runs):
    out={}
    for run in runs:
        for p,r in run['profiles'].items():
            for arm,z in r['arms'].items():
                t=out.setdefault(p,{}).setdefault(arm,{'admitted':0,'contradictions':0,'viable':0,'work':{},'cost':{},'target':{},'descendant_validation':{}})
                t['admitted']+=z['admitted'];t['contradictions']+=z['search']['contradiction'];t['viable']+=len(z['search']['viable'])
                for group in ('work','cost'):
                    for k,v in (z['search']['work'] if group=='work' else z['cost']).items():t[group][k]=t[group].get(k,0)+v
                for group,key in [('target','target'),('descendant_validation','descendant_validation')]:
                    if z[key]:
                        for name,c in z[key]['summary'].items():
                            d=t[group].setdefault(name,{})
                            for k,v in c.items():d[k]=d.get(k,0)+v
    return out


def campaign(trials=2):
    if type(trials) is not int or not 1<=trials<=8:raise ValueError('trial cap')
    runs=[]
    for seed in range(74001,74001+trials):
        bank,ids,prior=prepare(seed);old=truth(ids['A'],bank);rule=relation_table(ids['B'],bank,ids['A']);profiles={}
        for p in PROFILES:
            host=Host(old,p,seed);data=dataset(host,seed,f'{seed}:{p}');arms={}
            for arm in ARMS:arms[arm]=run_arm(bank,ids,old,rule,host,data,f'{seed}:{p}:{arm}',arm)
            profiles[p]={'data':data,'arms':arms}
        retained=check_bank(bank,ids,Host(old,'native',seed),f'{seed}:retained-native',reported=False)
        runs.append({'seed':seed,'bank':bank,'ids':ids,'prior':prior,'old':old,'relation':rule,'profiles':profiles,'retained_native':retained})
    return {'protocol':'m4-v2','trials':trials,'runs':runs,'summary':summarize(runs)}


def main():
    p=argparse.ArgumentParser();p.add_argument('--trials',type=int,default=2);p.add_argument('--out',type=Path,required=True);a=p.parse_args();r=campaign(a.trials);a.out.write_bytes(gzip.compress(canonical(r),mtime=0));print('digest',digest(r))

if __name__=='__main__':main()

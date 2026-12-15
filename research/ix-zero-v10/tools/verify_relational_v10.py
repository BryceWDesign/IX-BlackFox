"""Audit transformed inputs and replay every native relational prefix call."""
import argparse
import gzip
import hashlib
import json
from collections import Counter
from pathlib import Path
from verify_capability_v10 import req,same,restore,programs,decode,exec_program,score
from ix_zero.capability_v10_experiment import data,order,task_parts,expected,random_rank,geometry_rank,sham_library
from ix_zero.relational_v10_experiment import TAG
from ix_zero.neural_v10 import CustomMLP
from ix_zero.grid_relational import infer


def audit(parent,path):
    prior=json.loads(gzip.decompress(parent.read_bytes()));report=json.loads(gzip.decompress(path.read_bytes()))
    req(report['protocol']==TAG and report['parent_campaign_sha256']==hashlib.sha256(parent.read_bytes()).hexdigest(),'parent identity')
    req((report['budget'],report['per_call'],report['prefix_limit'])==(10000,2000,8),'protocol bounds')
    tasks=data('evaluation');ids=report['ids'];req(ids==order(tasks,TAG)[:len(ids)],'selection')
    lib=restore(prior['library']);sham=sham_library(lib);n=prior['neural'];m=CustomMLP(n['width'],seed=n['initial_seed']).restore(n['state']);cold=CustomMLP(n['width'],seed=n['initial_seed'])
    configs=[('fixed_prefix',{},None),('geometry_prefix',{},geometry_rank),('random_prefix',{},random_rank),('cold_neural_prefix',{},cold.rank),('trained_prefix',{},m.rank),('trained_macro_prefix',lib,m.rank),('trained_sham_prefix',sham,m.rank)]
    req(set(report['arms'])=={'native',*(a for a,_,_ in configs)},'arm set');total_calls=0;total=0
    for name in report['arms']:req([r['id'] for r in report['arms'][name]]==ids,'arm order')
    for name in report['arms']:
        counts=Counter();worksum=Counter()
        for row in report['arms'][name]:
            tr,ins=task_parts(tasks[row['id']]);truth=expected(tasks[row['id']]);total+=len(ins)
            if name=='native':
                result=infer(tr,ins,budget=10000);req(same(result,row['native']) and row['work']=={'relational_candidates':result['attempted'],'calls':1},'native replay');p=result['predictions'];total_calls+=1
            else:
                bank,rank=next((b,r) for a,b,r in configs if a==name);ps=programs(1,bank)
                work=dict.fromkeys(('candidates','examples','instructions','input_cells','mapping_cells','ranking_rows','relational_candidates','calls'),0)
                if rank:ps=rank(tr,ps,bank);work['ranking_rows']=len(ps)
                chosen=((),)+tuple(p for p in ps if p)[:7];req(same(chosen,row['selected']) and row['prefix_bank_size']==len(ps),'selection order')
                rec=[];fits=[]
                for tokens in chosen:
                    if work['relational_candidates']>=10000:break
                    seq=decode(tokens,bank);work['candidates']+=1
                    z=tuple((exec_program(seq,x,work),y) for x,y in tr);inputs=tuple(exec_program(seq,x,work) for x in ins)
                    if any(x is None for x,_ in z) or any(x is None for x in inputs):rec.append(dict(tokens=tokens,expanded=seq,status='invalid_transform',result=None));continue
                    cap=min(2000,10000-work['relational_candidates']);r=infer(z,inputs,budget=cap);work['relational_candidates']+=r['attempted'];work['calls']+=1;total_calls+=1
                    cost=None if r['minimum_cost'] is None else len(seq)+r['minimum_cost'];rec.append(dict(tokens=tokens,expanded=seq,status='executed',cap=cap,cost=cost,result=r))
                    if cost is not None and not r['budget_exhausted']:fits.append(rec[-1])
                best=min((r['cost'] for r in fits),default=None);low=[f for f in fits if f['cost']==best];p=[];states=[];rivals=[]
                for i,x in enumerate(ins):
                    obs={y for g,y in tr if g==x};v={f['result']['predictions'][i] for f in low};rivals.append(len({f['result']['predictions'][i] for f in fits}))
                    if len(obs)>1:y,s=None,'conflicting_observations'
                    elif len(obs)==1:y,s=next(iter(obs)),'observed'
                    elif len(v)==1 and None not in v:y,s=next(iter(v)),'conditional_minimum_cost'
                    else:y,s=None,'disputed' if low else 'no_fitting_program'
                    p.append(y);states.append(s)
                req(same(rec,row['records']) and same(p,row['predictions']) and states==row['states'] and rivals==row['rival_counts'] and best==row['minimum_cost'] and work==row['work'] and not row['authorization'] and row['complete_prefix_scan']==(len(rec)==len(ps)),'prefix replay '+name+'/'+row['id'])
            req(row['score']==score(p,truth),'score');counts.update(row['score']);worksum.update(row['work'])
        req(report['summary'][name]=={'tasks':len(ids),'score':dict(counts),'work':dict(worksum)},'summary '+name);print('Verified relational arm',name,len(ids),'tasks',flush=True)
    print(f'Verified {total_calls} actual relational calls and {total} target forecasts across {len(report["arms"])} arms.')

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('parent',type=Path);p.add_argument('report',type=Path);a=p.parse_args();audit(a.parent,a.report)

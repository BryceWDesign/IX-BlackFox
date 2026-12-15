"""Learn a local-vs-broad repair search preference from earlier episodes.

Uses actual receipt-derived features and independent source validation outcomes.
The selected method still needs exact finite search and fresh validation.
No target truth or profile identifiers are features. This is learned selection
between authored methods, not autonomous invention of a neural architecture.
"""
import argparse,gzip,json
from pathlib import Path
from .reciprocal_v10 import INPUTS,constraints,evaluate_constraint,repair,validate_candidate
from .reciprocal_v10_experiment import Host,dataset,prepare,truth,relation_table,PROFILES
from .neural_v10 import CustomMLP,torch_train
from .cumulative_v10_experiment import canonical
from .capability_v10 import digest


def features(old,rule,rows):
    cs=constraints(rows);d=[c for c in cs if len(c[0])==1];pairs=[c for c in cs if len(c[0])==2]
    from .reciprocal_v10 import INPUTS
    mismatch=[c for c in pairs if not evaluate_constraint(old,rule,c)]
    return [len(d)/2,len(pairs)/7,sum(not evaluate_constraint(old,rule,c) for c in d)/2,len(mismatch)/7]+[
        sum(INPUTS[c[0][0]][j]!=INPUTS[c[0][1]][j] for c in mismatch)/7 for j in range(3)]


def attempt(old,rule,data,lang):
    r=repair(old,data['sparse'],rule,language=lang);p=r['candidate'];v=None if p is None else validate_candidate(p,data['validation'])
    admitted=v is not None and v['correct']>0 and v['wrong']==v['missing']==0
    return {'search':r,'validation':v,'admitted':admitted}


def campaign(trials=4):
    import numpy as np
    import torch
    torch.set_num_threads(1)
    bank,ids,prior=prepare(73901);old=truth(ids['A'],bank);rule=relation_table(ids['B'],bank,ids['A']);source=[];target=[]
    # Source episodes separate from targets. Exclude majority profile entirely
    # from training, while noting the remaining task families overlap.
    for i in range(8):
        for p in PROFILES:
            if p=='nonlocal_majority':continue
            h=Host(old,p,73910+i);d=dataset(h,73910+i,f'neural:source:{i}:{p}')
            a=attempt(old,rule,d,'local');b=attempt(old,rule,d,'full')
            source.append({'profile':p,'data':d,'features':features(old,rule,d['sparse']),'local':a,'full':b,'label':int(b['admitted'] and not a['admitted'])})
    x=np.asarray([r['features'] for r in source]);y=np.asarray([r['label'] for r in source]);m=CustomMLP(x.shape[1],hidden=8,seed=73901);initial=m.state();m.train(x,y,steps=80,lr=.2);custom=m.state();torch_train(m,x,y,steps=80,lr=.2);final=m.state()
    custom_model=CustomMLP(x.shape[1],hidden=8,seed=0).restore(custom)
    untrained=CustomMLP(x.shape[1],hidden=8,seed=0).restore(initial)
    for i in range(trials):
        for p in PROFILES:
            h=Host(old,p,74101+i);d=dataset(h,74101+i,f'neural:target:{i}:{p}');f=features(old,rule,d['sparse']);row=np.asarray([f]);scores={k:round(float(mod.logits(row)[0]),10) for k,mod in [('untrained',untrained),('custom',custom_model),('hybrid',m)]}
            arms={'fixed_local':'local','fixed_full':'full',**{k:'full' if v>=0 else 'local' for k,v in scores.items()}};results={}
            for k,lang in arms.items():
                r=attempt(old,rule,d,lang);pmap=r['search']['candidate'];correct=sum(v==h.label(raw) for raw,v in zip(INPUTS,pmap)) if r['admitted'] else 0
                r['correct']=correct;r['wrong']=8-correct if r['admitted'] else 0;r['withheld']=0 if r['admitted'] else 8;results[k]=r
            target.append({'profile':p,'data':d,'features':f,'scores':scores,'results':results})
    summary={}
    for r in target:
        for k,z in r['results'].items():
            t=summary.setdefault(k,{'correct':0,'wrong':0,'withheld':0,'candidates':0,'constraint_checks':0})
            for q in ('correct','wrong','withheld'):t[q]+=z[q]
            for q in ('candidates','constraint_checks'):t[q]+=z['search']['work'][q]
    return {'protocol':'m4-neural-v1','trials':trials,'prior':prior,'bank':bank,'ids':ids,'old':old,'rule':rule,'source':source,'target':target,'initial':initial,'custom':custom,'final':final,'training':{'rows':len(source),'steps':m.steps,'row_updates':m.rows,'feature_count':x.shape[1],'custom_steps':80,'torch_steps':80,'lr':.2},'summary':summary}


def main():
    p=argparse.ArgumentParser();p.add_argument('--trials',type=int,default=4);p.add_argument('--out',type=Path,required=True);a=p.parse_args();r=campaign(a.trials);a.out.write_bytes(gzip.compress(canonical(r),mtime=0));print(json.dumps(r['summary'],indent=2));print('digest',digest(r))

if __name__=='__main__':main()

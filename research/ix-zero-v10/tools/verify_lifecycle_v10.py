"""Independent receipt and lifecycle audit; optional exact fresh replay.

Reuses the separate M2/M3/M4 audit interpreters, not the lifecycle learner.
Checks source host equations, fits, validation gates, repair, lineage, and
held-out scoring. No independent task authorship is implied by this audit.
"""
import argparse,gzip,json
from collections import Counter,defaultdict
from copy import deepcopy
from itertools import product
from pathlib import Path
from random import Random
from verify_cumulative_v10 import Logged,ports_for,best_tree,best_table,state_order,reading,label,require,sha,canonical,as_tuple
from verify_instrument_v10 import STATES,trace,optimal,read_program
from verify_reciprocal_v10 import RAW,offline,measured,check_search,vcount,reference

N={'anchor':1,'pair':2,'triple':3,'direct':1,'blind':1,'majority':3}


def identity(obj):return dict(obj,identity=sha(obj))
def tool(n,p,src,val):return identity({'arity':n,'program':p,'source':src,'validation':val})

def deps(bank,key):
    affected={key}
    while True:
        nxt=affected|{k for k,t in bank.items() if any(f[0]=='call' and f[1] in affected for f in t['program'].get('features',[]))}
        if nxt==affected:return affected
        affected=nxt

def rebind(bank,key,new,validation):
    mapping={key:new['identity']};after={new['identity']:new};pending=set(bank)-{key}
    while pending:
        ready=[k for k in sorted(pending) if {f[1] for f in bank[k]['program'].get('features',[]) if f[0]=='call'}<=set(mapping)]
        require(bool(ready),'cyclic lineage')
        for k in ready:
            old=bank[k];p=deepcopy(old['program']);ds={f[1] for f in p.get('features',[]) if f[0]=='call'}
            if any(mapping[x]!=x for x in ds):
                p['features']=[['call',mapping[f[1]],f[2]] if f[0]=='call' else f for f in p['features']]
                t=tool(old['arity'],p,sha({'parent':k,'dependencies':sorted((d,mapping[d]) for d in ds)}),validation)
            else:t=old
            mapping[k]=t['identity'];after[t['identity']]=t;pending.remove(k)
    return after,mapping


def jsonsame(x,y):return canonical(x)==canonical(y)

def instrument(a,rec,seed,used,cost):
    acts=a['actions'];groups=a['groups'];rng=Random(seed);require(acts==[f'p{rng.randrange(10**8):08d}' for _ in range(3)],'ports');training=[]
    require(len(groups)==8,'instrument cohorts')
    for i,(state,g) in enumerate(zip(STATES,groups)):
        require(len(g)==9,'instrument paths');prefix={}
        for j,(path,rs) in enumerate(zip(product(range(3),repeat=2),g)):
            ep=f'{seed}:anchor:{i}:{j}';require(ep not in used,'episode reuse');used.add(ep);h,vs=trace(rs,acts,'gated','native',state,ep,True);require(h==path,'path')
            for k,v in enumerate(vs,1):require(prefix.get(h[:k],v)==v,'prefix');prefix[h[:k]]=v
            cost['source_raw']+=len(rs)-1;cost['source_refs']+=1
        training.append((prefix,state[0]))
    l=rec['learned'];best=optimal(acts,training,'adaptive',None)
    require((as_tuple(l['program']),l['training_correct'],l['training_policy_probes'],l['syntax_nodes'])==best and l['corpus_digest']==sha(groups),'instrument fit')
    require(len(rec['validation'])==8,'instrument validation')
    for i,(state,rs) in enumerate(zip(STATES,rec['validation'])):
        ep=f'{seed}:anchor:valid:{i}';require(ep not in used,'episode reuse');used.add(ep);trace(rs,acts,'gated','native',state,ep,True);require(read_program(l['program'],rs[:-1])['value']==state[0],'instrument validation');cost['validation_raw']+=len(rs)-1;cost['validation_refs']+=1
    t=rec['tool'];ins=t['program']['instrument'];require(ins['program']==l['program'] and ins['source']==sha(groups) and ins['validation_digest']==sha(rec['validation']) and ins['admitted'] is True and ins['validation']=={'correct':8,'wrong':0,'withheld':0},'instrument seal')
    require(ins['identity']==sha({k:v for k,v in ins.items() if k!='identity'}) and t==tool(1,{'kind':'tree','instrument':ins},ins['source'],ins['validation_digest']),'instrument lineage')
    for k,v in l['work'].items():cost['instrument_'+k]+=v
    return t


def host_spec(case,ep,task=None,*,phase='target',fresh=False,balloon=False):
    seed=case['seed'];parts=ep.split(':');i=int(parts[-1]);require(int(parts[0])==seed,'episode seed');arm=case['arm'];cap=3 if arm=='raw_full' else 2
    if balloon:
        task=parts[1];one=[((a,b,0),) for a,b in product(range(2),repeat=2)];two=list(product([x[0] for x in one],repeat=2));Random(seed).shuffle(two)
        rows=(two[:12] if parts[2]=='src' else two[12:] if parts[2]=='val' else two) if task=='mixed' else one
        rs=rows[i];a,b=rs[0][:2];y=(a&b) if task=='and' else (a|b) if task=='or' else (a&b)|(rs[1][0]&rs[1][1]);return rs,y,y,3*len(rs),True
    if parts[1].startswith('r') and parts[1][1:].isdigit() or parts[1]=='native':
        t=parts[-2];s=state_order(t,seed+(359 if parts[1]=='native' else 177 if parts[2]=='v' else 0))[i]
        rs=tuple(tuple(reading(t,'native',s,j,k) for k in range(3)) for j in range(len(s)));y=label(t,s);return rs,y,y,cap*len(s),True
    if parts[1] in ('raw-anchor','raw-anchor-valid'):
        s=(STATES[i],);rs=tuple(tuple(reading('pair','native',s,j,k) for k in range(3)) for j in range(1));return rs,s[0][0],s[0][0],cap,True
    # Changed world. Old truth is reconstructed from original acquired anchor,
    # or the evaluator's gated mapping when the sparse raw learner failed.
    old=case['_old'];p='native' if parts[1]=='retained' else case['profile'];n=N[task or ('anchor' if parts[1]=='monitor' else parts[-2])]
    rows=list(product(RAW,repeat=n));Random(seed+n).shuffle(rows);rs=rows[i];y=reference(old,p,rs,False,0) if p!='biased_all' else reference(old,p,rs,False,0)^(n%2)
    reported=y^(n%2) if p=='biased_all' else y
    return rs,y,reported,3*n,p!='dynamic'


def log_for(record,bank,spec,used,cost,kind):
    ep=record['episode'];require(ep not in used,'duplicate episode');used.add(ep);rs,y,reported,cap,static=spec;tr=record['trace'];cost[kind+'_episodes']+=1
    if not static:
        require(tr is None,'dynamic trace');return None
    require(tr is not None and tr['episode']==ep and tr['budget']==cap,'trace grant');prev='0'*64;ports=set();denied=False
    require(len(tr['receipts'])<=cap,'trace cap')
    for j,r in enumerate(tr['receipts']):
        a,b=r['slot'],r['port'];require(type(a)is int and type(b)is int and 0<=a<len(rs) and 0<=b<3 and not denied and (a,b) not in ports,'receipt ports')
        require(r['episode']==ep and r['seq']==j and r['previous']==prev and r['digest']==sha({k:v for k,v in r.items() if k!='digest'}) and r['value']==rs[a][b],'receipt content');prev=r['digest'];ports.add((a,b));denied=r['value'] is None
    cost[kind+'_raw']+=len(tr['receipts']);cost[kind+'_calls']+=len(tr['calls']);cost[kind+'_features']+=tr['feature_requests']
    z=Logged.__new__(Logged);z.r=tr;z.bank=bank;z.sham=set();z.cap=cap;z.memo={};z.outputs={};z.pos=z.cpos=z.requests=0;z.denied=False
    return z


def evaluate(record,bank,spec,used,cost,kind,*,p=None,key=None,ref=False):
    z=log_for(record,bank,spec,used,cost,kind);rs,y,reported,cap,static=spec
    v=None if z is None or (p is None and key is None) else z.call(key,tuple(range(len(rs)))) if key is not None else z.eval(p,tuple(range(len(rs))))
    if z:z.finish()
    require(v==record['value'] and record['authorization'] is False and record['reference']==(reported if ref and static else None),'evaluation value/reference')
    require(record['status']==('unsupported_dynamic_scope' if not static else 'withheld' if v is None else 'conditional_proposal'),'evaluation status')
    if ref and static:cost[kind+'_refs']+=1
    return v


def state_audit(state,case,anchor_source,*,fresh=False,balloon=False):
    bank={};aliases={};blocked=set();history=[];prev='0'*64;used=set();targets={};cost=Counter();raw_only=case['arm']!='cumulative';before_checked=False
    for i,e in enumerate(state['events']):
        require(e['seq']==i and e['previous']==prev and e['digest']==sha({k:v for k,v in e.items() if k!='digest'}),'event chain');prev=e['digest'];kind=e['kind'];rec=e['record']
        if kind=='instrument':
            require(not raw_only and not bank,'instrument order');t=instrument(anchor_source,rec,case['seed'],used,cost);bank[t['identity']]=t;aliases[rec['name']]=t['identity'];continue
        if kind=='acquisition_round':
            new={};use={} if raw_only else {k:v for k,v in bank.items() if k not in blocked}
            for name,r in rec.items():
                require(name not in aliases,'duplicate admission');n=r['arity'];fs=ports_for(n,use);require(jsonsame(r['features'],fs),'feature inventory');rows=[]
                for row in r['source']:
                    spec=host_spec(case,row['episode'],name,phase='source',fresh=fresh,balloon=balloon);z=log_for(row,use,spec,used,cost,'source');actual={} if z is None else {f:z.feat(f,tuple(range(n))) for f in fs if f[0]=='call'}
                    if z is not None:actual.update((f,z.feat(f,tuple(range(n)))) for f in fs if f[0]=='raw');z.finish();cost['source_refs']+=1
                    require(row['features']==[actual.get(f) for f in fs] and row['reference']==(spec[2] if spec[4] else None),'source features')
                    if row['reference'] is not None:rows.append(row)
                p=(best_tree({'features':r['features'],'rows':rows}) if raw_only else best_table({'features':r['features'],'rows':rows},False)) if rows else None
                require(jsonsame(p,r['program']),'selected program');cost['acquisitions']+=1
                for k,v in r['work'].items():cost['search_'+k]+=v
                for row in r['validation']:evaluate(row,use,host_spec(case,row['episode'],name,phase='validation',fresh=fresh,balloon=balloon),used,cost,'validation',p=p,ref=True)
                admitted=p is not None and all(row['reference'] is not None and row['value']==row['reference'] for row in r['validation'])
                want=tool(n,r['program'],sha({'features':r['features'],'rows':r['source']}),sha(r['validation'])) if admitted else None
                require(want==r['tool'],'admission lineage')
                if want:new[name]=want
            for name,t in new.items():bank[t['identity']]=t;aliases[name]=t['identity']
            continue
        if not before_checked and not fresh and not balloon:
            require(case['before']=={'bank':bank,'aliases':aliases,'blocked':sorted(blocked)},'frozen prior state');before_checked=True
        if kind in ('prediction','monitor','retained_prediction'):
            name=rec['name'];use=bank;key=aliases.get(name)
            if kind=='retained_prediction':use=history[rec['archive_index']]['bank'];key=history[rec['archive_index']]['aliases'].get(name)
            elif kind=='prediction':use={k:v for k,v in bank.items() if k not in blocked};key=key if key in use else None
            spec=host_spec(case,rec['episode'],name,balloon=balloon);v=evaluate(rec,use,spec,used,cost,'monitor' if kind=='monitor' else 'target',key=key,ref=kind=='monitor')
            if kind=='monitor':
                if rec['reference'] is None or v!=rec['reference']:blocked.update(deps(bank,key))
                require(rec['blocked']==sorted(blocked),'quarantine')
            else:targets[rec['episode']]=(rec,spec[1])
            continue
        require(kind=='repair','unknown event')
        key=aliases[rec['name']];rel=aliases[rec['relation']];old=tuple(offline(bank,key,(r,)) for r in RAW);affected=deps(bank,key);blocked.update(affected);p=bank[rel]['program'];require({as_tuple(f) for f in p['features']}=={('call',key,(0,)),('call',key,(1,))},'acquired relation')
        tab=dict((tuple(k),v) for k,v in p['rows']);rule=tuple(tab[tuple(x[f[2][0]] for f in p['features'])] for x in product(range(2),repeat=2));order=list(RAW);Random(case['seed']).shuffle(order);a=order[0];cs=[];vs=[]
        for name,rows,specs,dest in [('repair_source',rec['rows'],[(a,)]+[(a,r) for r in order[1:]],cs),('repair_validation',rec['direct_validation'],[(r,) for r in reversed(order)],vs)]:
            require(len(rows)==len(specs),'repair cohort')
            for r,rs in zip(rows,specs):
                require(r['episode'] not in used,'repair evidence reuse');used.add(r['episode']);cnt=Counter();v=measured(r,old,case['profile'],rs,name=='repair_source',0,cnt);cost[name+'_raw']+=cnt['raw_receipts'];cost[name+'_refs']+=cnt['reference_receipts']
                if v is not None:dest.append(v)
        work=Counter();m=check_search(rec['search'],old,rule,cs,'full',work);cost.update(work)
        v=None if m is None else vcount(m,vs,len(rec['direct_validation'])-len(vs));require(rec['validation']==v,'repair direct validation')
        admitted=False
        if v is not None and not v['wrong'] and not v['missing'] and len({x[0][0] for x in vs})==8:
            fs=[['raw',0,i] for i in range(3)];p=best_tree({'features':fs,'rows':[{'features':r,'reference':y} for r,y in zip(RAW,m)]});new=tool(1,p,sha(rec['rows']),sha(rec['direct_validation']));provisional,link=rebind(bank,key,new,sha(rec['direct_validation']))
            names={n for n,k in aliases.items() if k in affected and k!=key};require(set(rec['descendant_checks'])==names,'descendant validation inventory')
            for name,rows in rec['descendant_checks'].items():
                for r in rows:evaluate(r,provisional,host_spec(case,r['episode'],name),used,cost,'descendant_validation',key=link[aliases[name]],ref=True)
            admitted=all(r['reference'] is not None and r['value']==r['reference'] for rows in rec['descendant_checks'].values() for r in rows)
            if admitted:
                newbank,link=rebind(bank,key,new,sha({'bank':provisional,'checks':rec['descendant_checks']}));require(rec['lineage']==link,'replacement lineage');history.append({'bank':bank,'aliases':aliases,'blocked':sorted(blocked)});bank=newbank;aliases={n:link[k] for n,k in aliases.items()};blocked={link[k] for k in blocked-affected}
        require(admitted==rec['admitted'],'repair admission')
    require(jsonsame({'bank':bank,'aliases':aliases,'blocked':sorted(blocked),'history':history},{k:state[k] for k in ('bank','aliases','blocked','history')}),'final lifecycle state')
    return targets,cost


def tally_refs(refs,targets):
    c=Counter(correct=0,wrong=0,withheld=0,raw=0,calls=0)
    for x in refs:
        r,y=targets.pop(x['episode']);require(x['expected']==y,'evaluator label');v=r['value'];c['withheld' if v is None else 'correct' if v==y else 'wrong']+=1
        if r['trace'] is not None:c['raw']+=len(r['trace']['receipts']);c['calls']+=len(r['trace']['calls'])
    return dict(c)


def audit(data):
    require(data['protocol']=='m5-lifecycle-v2','protocol');summary={};costs={};audit_counts=Counter()
    for case in data['cases']:
        case=dict(case);prior=case['before'];key=prior['aliases'].get('anchor');case['_old']=tuple(offline(prior['bank'],key,(r,)) for r in RAW) if key is not None else tuple(r[1+r[0]] for r in RAW)
        targets,cost=state_audit(case['state'],case,case['anchor_source']);
        if case['fresh_state']:
            other,more=state_audit(case['fresh_state'],case,None,fresh=True);require(not set(other)&set(targets),'target duplicate');targets.update(other);cost.update(more)
        score={k:{n:tally_refs(rows,targets) for n,rows in sub.items()} for k,sub in case['targets'].items()};require(score==case['summary'] and not targets,'target summary');a=case['arm'];p=case['profile'];costs.setdefault(a,Counter()).update(cost);audit_counts.update(cost)
        q=summary.setdefault(p,{}).setdefault(a,{})
        for phase,rows in score.items():
            dest=q.setdefault(phase,Counter())
            for n,c in rows.items():dest.update(c)
    bsum={};bcost={}
    for b in data['balloons']:
        targets,cost=state_audit(b['state'],b,None,balloon=True);refs=[{'episode':r['record']['episode'],'expected':r['expected']} for r in b['targets']];s=tally_refs(refs,targets);require(s==b['summary'] and not targets,'balloon score');bsum.setdefault(b['arm'],Counter()).update(s);bcost.setdefault(b['arm'],Counter()).update(cost);audit_counts.update(cost)
    # Conventional expression arm: verify each frozen truth table and score;
    # complete independent grammar enumeration with bit vectors.
    for b in data['expression_controls']:
        rows=as_tuple(b['rows']);ys=tuple((rs[0][0]&rs[0][1])|(rs[1][0]&rs[1][1]) for rs in rows);require(as_tuple(b['expected'])==ys,'expression labels')
        cols=[sum(r[j//2][j%2]<<i for i,r in enumerate(rows)) for j in range(4)];bank={x:0 for x in cols};checks=0
        for _ in range(2):
            prior=dict(bank)
            for x,xc in prior.items():
                for y,yc in prior.items():
                    for v in (x&y,x|y,x^y):checks+=1;bank[v]=min(bank.get(v,1000),xc+yc+1)
        mask=(1<<12)-1;target=sum(y<<i for i,y in enumerate(ys));fit={v:c for v,c in bank.items() if v&mask==target&mask};m=min(fit.values(),default=None);best=[v for v,c in fit.items() if c==m];pred=[next(iter(z)) if len(z:={v>>i&1 for v in best})==1 else None for i in range(16)];admitted=tuple(pred[12:])==ys[12:];pred=pred if admitted else [None]*16
        require(pred==b['predictions'] and admitted==b['admitted'] and b['work']=={'compositions':checks,'unique_truth_tables':len(bank),'fitting_tables':len(fit)},'expression control');s={'correct':sum(v==y for v,y in zip(pred,ys)),'wrong':sum(v is not None and v!=y for v,y in zip(pred,ys)),'withheld':pred.count(None)};require(s==b['summary'],'expression score');bsum.setdefault(b['arm'],Counter()).update(s);bcost.setdefault(b['arm'],Counter()).update(b['work'])
    return {'lifecycle':summary,'lifecycle_cost':costs,'public_rules':bsum,'public_rule_cost':bcost,'audit_counts':dict(audit_counts)}

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('artifact',type=Path);p.add_argument('--summary',type=Path);p.add_argument('--replay',action='store_true');a=p.parse_args();raw=gzip.decompress(a.artifact.read_bytes());d=json.loads(raw);require(canonical(d)==raw,'canonical evidence');s=audit(d);print('Independent lifecycle audit passed',sha(d),flush=True);print(json.dumps(s,sort_keys=True,indent=2),flush=True)
    if a.summary:a.summary.write_text(json.dumps(s,indent=2,sort_keys=True)+'\n')
    if a.replay:
        from ix_zero.lifecycle_v10_experiment import campaign
        trials=d['trials'];del d;require(canonical(campaign(trials))==raw,'replay mismatch');print('Fresh lifecycle replay byte-identical.',flush=True)

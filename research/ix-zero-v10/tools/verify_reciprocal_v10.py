"""Independent M4 audit of finite repair hypotheses, raw receipts, acquired
ancestor/descendant provenance, validation gates and target outputs. Optional
replay checks the original experiment independently of gzip metadata.
"""
import argparse,gzip,json,sys
from pathlib import Path
from itertools import permutations,product
from collections import Counter
from random import Random
from verify_cumulative_v10 import Logged,audit_anchor,audit_acquisition,require,sha,canonical,as_tuple
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
RAW=tuple(product(range(2),repeat=3));ALL=tuple(product(range(2),repeat=8));N={1:8,2:32,3:64}
PROFILES=('native','swapped','selector_moved','inverted','nonlocal','nonlocal_majority','blind','denied','biased_relation','biased_all','no_anchor','dynamic')
ARMS=('frozen','guarded_old','direct_local','relation_local','relation_full','supplied_relation_full','fresh_direct_full','removed','restored','sham')


def label(old,p,r,variant=0):
    if p in ('swapped','biased_relation','biased_all','no_anchor','denied','dynamic'):r=(r[0],r[2],r[1])
    elif p=='selector_moved':r=(r[1],r[0],r[2])
    elif p=='inverted':return 1-old[RAW.index(tuple(r))]
    elif p=='nonlocal':return sum(r)%2
    elif p=='nonlocal_majority':return int(sum(r)>=2)
    elif p=='blind':return variant%2
    return old[RAW.index(tuple(r))]


def reference(old,p,rs,source,variant):
    v=sum(label(old,p,r,variant+i) for i,r in enumerate(rs))%2
    if p=='biased_relation' and source and len(rs)==2:v=1-v
    if p=='biased_all':v^=len(rs)%2
    if p=='no_anchor' and source and len(rs)==1:v=None
    return v


def raw_audit(tr,ep,rs,p,counts):
    require(tr['episode']==ep and tr['budget']==3*len(rs),'trace grant')
    previous='0'*64;ports=set();denied=False
    for i,r in enumerate(tr['receipts']):
        j,k=r['slot'],r['port'];require(type(j)is int and type(k)is int and 0<=j<len(rs) and 0<=k<3 and (j,k) not in ports and not denied,'port contract')
        require(r['episode']==ep and r['seq']==i and r['previous']==previous and sha({a:b for a,b in r.items() if a!='digest'})==r['digest'],'raw hash')
        val=None if p=='denied' and j==k==0 else rs[j][k];require(r['value']==val,'raw host value')
        denied=val is None;previous=r['digest'];ports.add((j,k))
    counts['raw_receipts']+=len(tr['receipts']);counts['tool_calls']+=len(tr['calls'])


def measured(row,old,p,rs,source,variant,counts):
    counts['measurement_episodes']+=1;ep=row['episode']
    if p=='dynamic':require(row['status']=='unsupported_dynamic_scope' and all(row[k] is None for k in ('trace','reference','readings')),'dynamic refusal');return None
    tr=row['trace'];raw_audit(tr,ep,rs,p,counts);require(not tr['calls'] and tr['feature_requests']==0,'measurement interpreter')
    want=[(j,k) for j in range(len(rs)) for k in range(3)];want=want[:1] if p=='denied' else want
    require([(r['slot'],r['port']) for r in tr['receipts']]==want,'measurement sequence')
    y=reference(old,p,rs,source,variant);ref=row['reference'];counts['reference_receipts']+=1
    require(ref['episode']==ep and ref['source']=='host_reference' and ref['value']==y and ref['trace']==sha(tr) and ref['digest']==sha({k:v for k,v in ref.items() if k!='digest'}),'reference receipt')
    rr=tuple(tuple(None for _ in r) for r in rs) if p=='denied' else tuple(map(tuple,rs))
    require(as_tuple(row['readings'])==rr,'readings');complete=p!='denied' and y is not None
    require(row['status']==('complete' if complete else 'incomplete'),'measurement status')
    return (tuple(RAW.index(r) for r in rr),y) if complete else None


def data_audit(data,old,p,seed,counts):
    order=list(RAW);Random(seed).shuffle(order);a=order[0]
    specs={'sparse':[( (a,),True,0)]+[((a,r),True,0) for r in order[1:]],'full':[((r,),True,0) for r in order], 'validation':[((r,),False,0) for r in reversed(order)]}
    if p=='blind':
        for k in specs:specs[k].append(((a,),k!='validation',1))
    cs={};ids=set()
    for k,ss in specs.items():
        require(len(data[k])==len(ss),'data length');cs[k]=[]
        for row,(rs,source,variant) in zip(data[k],ss):
            require(row['episode'] not in ids,'duplicate measured episode');ids.add(row['episode'])
            v=measured(row,old,p,rs,source,variant,counts)
            if v is not None:cs[k].append(v)
    return cs


def maps(old,lang):
    if lang=='full':return ALL
    return sorted({tuple(old[RAW.index(tuple(r[i] for i in perm))]^flip for r in RAW) for perm in permutations(range(3)) for flip in range(2)})


def check_search(s,old,rule,cs,lang,counts):
    cs=[c for c in cs if len(c[0])==1 or rule is not None]
    def matches(m,c):
        i,y=c
        return (m[i[0]] if len(i)==1 else rule[m[i[0]]*2+m[i[1]]])==y
    candidates=maps(old,lang);viable=[];checks=0
    for m in candidates:
        for c in cs:
            checks+=1
            if not matches(m,c):break
        else:viable.append(m)
    require(s['language']==lang and s['constraints']==len(cs) and s['complete'] is True and s['authorization'] is False,'search contract')
    require(s['contradiction']==any(not matches(old,c) for c in cs) and as_tuple(s['viable'])==tuple(viable),'viable set')
    candidate=viable[0] if len(viable)==1 else None
    require(as_tuple(s['candidate'])==candidate and as_tuple(s['first_consistent'])==(viable[0] if viable else None),'search result')
    require(s['work']=={'candidates':len(candidates),'constraint_checks':checks,'unsearched':0},'search work');counts['candidate_maps']+=len(candidates);counts['constraint_checks']+=checks
    return candidate


def vcount(m,cs,missing):
    return {'correct':sum(m[inds[0]]==y for inds,y in cs),'wrong':sum(m[inds[0]]!=y for inds,y in cs),'missing':missing}


def offline(bank,key,rs):
    p=bank[key]['program']
    if p['kind']=='tree':
        ins=p['instrument'];q=ins['program']
        while q[0]=='probe':q=q[2+rs[0][ins['actions'].index(q[1])]]
        return q[1]
    def f(feature):return rs[feature[1]][feature[2]] if feature[0]=='raw' else offline(bank,feature[1],tuple(rs[j] for j in feature[2]))
    if p['kind']=='raw_tree':
        q=p['tree']
        while q[0]=='probe':q=q[2+f(q[1])]
        return q[1]
    return dict((tuple(k),v) for k,v in p['rows']).get(tuple(f(x) for x in p['features']))


def prior_audit(run,seed,counts):
    prior=run['prior'];seen=set();a=audit_anchor(prior['anchor'],seed,seen,counts);bank={a['identity']:a}
    b=audit_acquisition(prior['B'],'pair',seed,'m4:b',bank,seen,counts);bank[b['identity']]=b
    c=audit_acquisition(prior['C'],'triple',seed,'m4:c',bank,seen,counts);bank[c['identity']]=c
    d=audit_acquisition(prior['unrelated'],'direct',seed,'m4:d',{},seen,counts);bank[d['identity']]=d
    ids={'A':a['identity'],'B':b['identity'],'C':c['identity'],'unrelated':d['identity']}
    require(bank==run['bank'] and ids==run['ids'],'prior acquired bank')
    old=tuple(offline(bank,ids['A'],(r,)) for r in RAW)
    # Derive relation from the actual acquired B table and check exact dependencies.
    p=b['program'];require(p['kind']=='table' and {as_tuple(f) for f in p['features']}=={('call',ids['A'],(0,)),('call',ids['A'],(1,))},'descendant dependency')
    rows=dict((tuple(k),v) for k,v in p['rows']);rule=tuple(rows[tuple(x[f[2][0]] for f in p['features'])] for x in product(range(2),repeat=2))
    require(as_tuple(run['old'])==old and as_tuple(run.get('relation',run.get('rule')))==rule,'acquired map and relation')
    return bank,ids,old,rule


def bank_score(record,bank,ids,old,p,seed,counts,reported):
    totals={};rows=iter(record['traces'])
    for name,key in ids.items():
        n=bank[key]['arity'];cases=list(product(RAW,repeat=n))
        if n>1:Random(seed+n).shuffle(cases);cases=cases[:N[n]]
        s=Counter({k:0 for k in ('correct','wrong','withheld','probes','calls','reference_reads')})
        for rs in cases:
            row=next(rows);require(row['name']==name and as_tuple(row['inputs'])==rs,'target inventory')
            y=rs[0][0] if name=='unrelated' else sum(label(old,p,r,j) for j,r in enumerate(rs))%2
            if reported and name!='unrelated' and p=='biased_all':y^=n%2
            require(row['reference']==y,'evaluation label');s['reference_reads']+=1;counts['forecasts']+=1
            tr=row['trace']
            if p=='dynamic' and name!='unrelated':require(tr is None,'dynamic target');v=None
            else:
                raw_audit(tr,row['episode'],rs,'native' if name=='unrelated' else p,counts)
                # Reuse independent M3 replay interpreter, initialize only its
                # receipt consumer; host equation is audited above separately.
                z=Logged.__new__(Logged);z.r=tr;z.bank=bank;z.sham=set();z.cap=3*n;z.memo={};z.outputs={};z.pos=z.cpos=z.requests=0;z.denied=False
                v=z.call(key,tuple(range(n)));z.finish();s['probes']+=len(tr['receipts']);s['calls']+=len(tr['calls'])
            require(v==row['value'],'replayed forecast');s['withheld' if v is None else 'correct' if v==y else 'wrong']+=1
        totals[name]=dict(s)
    require(next(rows,None) is None,'extra target');return totals


def check_lineage(before,ids,after,newids,candidate,source,validation,desc):
    require(set(after)==set(newids.values()) and newids['unrelated']==ids['unrelated'] and after[ids['unrelated']]==before[ids['unrelated']],'unrelated continuity')
    for name,key in newids.items():
        t=after[key];require(t['identity']==key and sha({k:v for k,v in t.items() if k!='identity'})==key,'replacement identity')
        if name=='A':
            require(t['source']==sha(source) and t['validation']==sha(validation) and tuple(offline(after,key,(r,)) for r in RAW)==candidate,'replacement evidence')
        elif name!='unrelated':
            p=before[ids[name]]['program'];mapping={v:newids[k] for k,v in ids.items()};q=after[key]['program'];expected=json.loads(json.dumps(p));expected['features']=[['call',mapping[f[1]],f[2]] if f[0]=='call' else f for f in p['features']]
            require(q==expected and t['validation']==sha(desc),'descendant rebind')
            deps={f[1] for f in p['features'] if f[0]=='call'};require(t['source']==sha({'parent':ids[name],'dependencies':sorted((d,mapping[d]) for d in deps)}),'descendant parent')


def audit(data):
    counts=Counter();summary={}
    require(data['protocol']=='m4-v2' and len(data['runs'])==data['trials'],'protocol')
    for seed,run in zip(range(74001,74001+data['trials']),data['runs']):
        require(seed==run['seed'],'seed');bank,ids,old,rule=prior_audit(run,seed,counts)
        require(set(run['profiles'])==set(PROFILES),'profiles')
        for p in PROFILES:
            rec=run['profiles'][p];d=rec['data'];cs=data_audit(d,old,p,seed,counts);require(set(rec['arms'])==set(ARMS),'arms')
            for arm,z in rec['arms'].items():
                src='full' if arm=='fresh_direct_full' else 'sparse';r=rule if arm in ('relation_local','relation_full','restored','guarded_old') else (0,1,1,0) if arm=='supplied_relation_full' else (0,0,0,0) if arm=='sham' else None
                lang='full' if arm in ('relation_full','supplied_relation_full','fresh_direct_full') else 'local';m=check_search(z['search'],old,r,cs[src],lang,counts)
                if arm=='frozen':m=old
                elif arm=='guarded_old' and (m!=old or z['search']['contradiction']):m=None
                require(as_tuple(z['candidate'])==m,'candidate selection')
                v=None if m is None or arm=='frozen' else vcount(m,cs['validation'],len(d['validation'])-len(cs['validation']))
                require(z['validation']==v,'direct validation');admitted=arm=='frozen' or (v is not None and v['correct']>0 and v['wrong']==v['missing']==0)
                if admitted and arm not in ('frozen','guarded_old'):
                    desc=z['descendant_validation'];require(desc is not None,'descendant validation missing')
                    pb=desc['provisional_bank'];pi=desc['provisional_ids'];val=bank_score(desc,pb,pi,old,p,seed,counts,True);require(val==desc['summary'],'descendant validation score')
                    admitted=all(c['wrong']==c['withheld']==0 for c in val.values());require(admitted,'unexpected rejected provisional candidate in protocol')
                    check_lineage(bank,ids,z['bank'],z['ids'],m,d[src],d['validation'],desc)
                require(z['admitted']==admitted,'admission')
                use=z['bank'] if admitted else bank;active=z['ids'] if admitted else {'unrelated':ids['unrelated']}
                if admitted and arm in ('frozen','guarded_old'):require(use==bank and active==ids,'frozen bank')
                t=bank_score(z['target'],use,active,old,p,seed,counts,False)
                for name in ids:
                    if name not in active:t[name]={'correct':0,'wrong':0,'withheld':N[bank[ids[name]]['arity']],'probes':0,'calls':0,'reference_reads':0}
                require(t==z['target']['summary'],'target tally')
                counts['withheld_without_execution']+=sum(t[k]['withheld'] for k in ids if k not in active)
                expectcost={'source_raw':sum(len(x['trace']['receipts']) for x in d[src] if x['trace']),'source_refs':sum(x['reference'] is not None for x in d[src]),'direct_validation_raw':sum(len(x['trace']['receipts']) for x in d['validation'] if x['trace']) if m is not None and arm!='frozen' else 0,'direct_validation_refs':sum(x['reference'] is not None for x in d['validation']) if m is not None and arm!='frozen' else 0}
                require(z['cost']==expectcost,'cost')
                q=summary.setdefault(p,{}).setdefault(arm,{'admitted':0,'contradictions':0,'viable':0,'work':{},'cost':{},'target':{},'descendant_validation':{}});q['admitted']+=admitted;q['contradictions']+=z['search']['contradiction'];q['viable']+=len(z['search']['viable'])
                for k,vals in [('work',z['search']['work']),('cost',expectcost)]:
                    for a,b in vals.items():q[k][a]=q[k].get(a,0)+b
                for k,vals in [('target',t),('descendant_validation',z['descendant_validation']['summary'] if z['descendant_validation'] else {})]:
                    for a,b in vals.items():
                        dest=q[k].setdefault(a,{})
                        for c,dv in b.items():dest[c]=dest.get(c,0)+dv
        require(bank_score(run['retained_native'],bank,ids,old,'native',seed,counts,False)==run['retained_native']['summary'],'retained competence')
    require(summary==data['summary'],'aggregate')
    return dict(counts)


def main():
    p=argparse.ArgumentParser();p.add_argument('artifact',type=Path);p.add_argument('--replay',action='store_true');a=p.parse_args();raw=gzip.decompress(a.artifact.read_bytes());data=json.loads(raw);require(canonical(data)==raw,'canonical record');print(json.dumps(audit(data),sort_keys=True),flush=True);print('Independent M4 audit passed',sha(data),flush=True)
    if a.replay:
        from ix_zero.reciprocal_v10_experiment import campaign
        trials=data['trials'];del data;require(canonical(campaign(trials))==raw,'fresh replay mismatch');print('Fresh M4 replay byte-identical.',flush=True)
if __name__=='__main__':main()

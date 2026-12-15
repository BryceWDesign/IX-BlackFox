"""Independent host/receipt/catalog/union/score and archive audit for Stage 5.

Uses the previously independent pure-term and matrix evaluators. Reconstructs
finite semantic closure, fresh audit commitments, relation selection, and memory
lineage without calling the Stage 5 learner. Optional fresh full replay is a
separate check, not independent task authorship.
"""
import argparse
from collections import Counter
from functools import lru_cache
from hashlib import sha256
from itertools import product
import gzip
import json
from pathlib import Path
import random
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from verify_continual_v9 import (tup,val,apply,catalog as scalar_catalog,compatible,forecast,
    receipts_check,feature_rows,expr,truth as source_truth,decode_archive)
from verify_organization_v9 import catalog as factor_catalog,models as factor_models,check_chain


def require(ok,message):
    if not ok:raise ValueError(message)


def canonical(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode('ascii')
def digest(v):return sha256(canonical(v)).hexdigest()
def normalize(v):return json.loads(canonical(v))

FAMILIES=('recurring','threshold','coupled','three_rows','factor_outside_eq','unseen','common_bias','uncalibrated','denied','contradictory_relation','changed')
ARMS=('recall_acquired','recall_fixed','cold_fixed')
UNARY=('length','first','last','tail','reverse','unique','neg','abs')
BINARY=('add','sub','mul','mod','eq','lt','min','max','xor')
COMM={'add','mul','eq','min','max'}


def oracle(f,i,j):
    if f in ('recurring','threshold','unseen','common_bias','uncalibrated','denied','contradictory_relation'):
        return (0 if i==0 else 1,j)
    if f=='changed':return (int(i==0),1-j)
    if f=='factor_outside_eq':return (int(i-j==0),)*2
    if f=='coupled':return ((i+j)%2,int(i-j==0))
    if f=='three_rows':return (int(i+j==2 and i!=0),j)
    raise ValueError('unknown task')


def declared(r):
    f=r['family'];seed=r['seed'];shape=(2,3) if f in ('coupled','factor_outside_eq') else (3,2)
    names=random.Random(9000+seed).sample(range(100,999),sum(shape)+2)
    a=tuple('a'+str(k) for k in names[:shape[0]]);c=tuple('c'+str(k) for k in names[shape[0]:sum(shape)])
    ch=tuple(sorted('s'+str(k) for k in names[-2:]));domain=tuple(product(range(shape[0]),range(shape[1])))
    hold=5 if f=='factor_outside_eq' else 0 if f in ('recurring','changed','common_bias','uncalibrated','contradictory_relation','denied') else seed%6
    rel=((hold+1)%6,) if f in ('contradictory_relation','unseen') else (hold,(hold+1)%6)
    return shape,a,c,ch,domain,hold,rel


@lru_cache(maxsize=8)
def reflective_catalog(pool,depth):
    """Enumerate semantic classes independently, with no output observations."""
    seeds={pool,*(tuple([i]*len(pool)) for i in range(-2,4)),tuple([()]*len(pool))}
    all_s=set(seeds);front=set(seeds)
    for layer in range(1,depth+1):
        new=set()
        for op in UNARY:
            for a in front:new.add(tuple(apply(op,v) for v in a))
        for op in BINARY:
            for a,b in product(front,seeds):
                new.add(tuple(apply(op,v,w) for v,w in zip(a,b)))
                if op not in COMM:new.add(tuple(apply(op,w,v) for v,w in zip(a,b)))
            if layer==2:
                for a,b in product(front,front):new.add(tuple(apply(op,v,w) for v,w in zip(a,b)))
        front={v for v in new if None not in v}-all_s;all_s.update(front)
    return all_s


def receipt_chain(rows,pool,expected,source,stats):
    require(len(rows)==len(expected),'scalar receipt inventory')
    prev='0'*64
    for i,(r,(x,y,denied)) in enumerate(zip(rows,expected)):
        require(r['sequence']==i and r['previous']==prev and r['digest']==digest({k:v for k,v in r.items() if k!='digest'}),'scalar receipt chain')
        require(r['epoch']==0 and r['source']==source['name'] and r['group']==source['group'] and r['calibrated']==source['calibrated'],'scalar source policy')
        require(tup(r['x'])==x and x in pool and r['value']==y and (r['status']=='denied')==denied,'scalar label or source view mismatch')
        prev=r['digest'];stats['scalar_receipts']+=1


def audit_events(events,rows,signatures,pool,reflective=False):
    """Reconstruct every freeze from only the earlier observed receipts."""
    index={x:i for i,x in enumerate(pool)};seen=set();live=set(signatures);frozen=None;confirmed=False;cursor=0;confirm_at=set()
    for kind,value in events:
        if kind=='expand':continue
        if kind=='freeze':
            inputs={tup(x) for x in value};require(inputs and not inputs&seen and inputs<=set(pool),'nonfresh freeze')
            require(live and all(len({s[index[x]] for s in live})==1 for x in inputs),'unresolved freeze')
            frozen=(dict((x,next(iter({s[index[x]] for s in live}))) for x in inputs),set(inputs),True);confirmed=False
        elif kind=='receipt':
            r=rows[cursor];require(cursor==value,'receipt order');cursor+=1;x=tup(r['x']);seen.add(x)
            if r['status']=='denied':continue
            confirmed=False
            if frozen is not None:
                prediction,pending,ok=frozen
                if r['phase']=='audit' and x in pending and r['calibrated']:
                    pending.remove(x);ok=ok and prediction[x]==tup(r['value']);frozen=(prediction,pending,ok)
                    confirmed=ok and not pending
                    if confirmed:confirm_at.add(r['digest'])
                else:frozen=None
            if r['calibrated']:live={s for s in live if s[index[x]]==tup(r['value'])}
        else:raise ValueError('unknown audit event')
    require(cursor==len(rows),'missing event receipt')
    return live,confirmed,confirm_at


def scalar(d,expected,source,stats):
    pool=tup(d['pool']);probes=tup(d['probe_pool']);refs=tuple(tup(v['term']) for v in d['references']);rows=d['receipts']
    require(not d['wide'] and not d['initial_wide'] and d['epoch']==0 and d['report']['complete_catalog'],'unexpected scalar catalog state')
    receipt_chain(rows,probes,expected,source,stats)
    total,partial=scalar_catalog(pool,False,refs)
    require({k:tup(t) for k,t in d['models']}=={k:t for k,(t,_) in total.items()} and set(d['partial'])==partial,'scalar catalog completeness')
    stats['scalar_terms']+=len(total);stats['term_input_evaluations']+=len(total)*len(pool)
    ix={x:i for i,x in enumerate(pool)};bad={}
    for k,(_,s) in total.items():
        for r in rows:
            if r['calibrated'] and r['status']=='observed' and s[ix[tup(r['x'])]]!=tup(r['value']):bad[k]=r['digest'];break
    live_ids=set(total)-set(bad);require(d['refutations']==bad and set(d['viable'])==live_ids,'scalar refutation ledger')
    live,confirmed,_=audit_events(d['events'],rows,[s for _,s in total.values()],pool)
    require(live=={total[k][1] for k in live_ids} and confirmed==d['report']['audit_confirmed'],'scalar frozen audit')
    return {s for _,s in total.values()},live,confirmed


def reflection(d,expected,source,stats):
    pool=tup(d['scope']);probes=tup(d['probes']);report=d['report'];rows=[v['receipt'] for v in d['history'] if v['operation']=='observe']
    receipt_chain(rows,probes,expected,source,stats)
    require(not report['truncated'] and report['level']==report['depth'],'reflective incomplete campaign')
    classes={tup(v['signature']):v for v in d['classes']};require(len(classes)==len(d['classes']) and set(classes)==reflective_catalog(pool,report['depth']),'reflective closure mismatch')
    ix={x:i for i,x in enumerate(pool)};live=set()
    for sig,m in classes.items():
        require(tuple(val(tup(m['term']),x) for x in pool)==sig,'reflective executable signature')
        ref=next((r['digest'] for r in rows if r['calibrated'] and r['status']=='observed' and sig[ix[tup(r['x'])]]!=tup(r['value'])),None)
        require(m['refuted_by']==ref,'reflective refutation')
        if ref is None:live.add(sig)
    ev=[];i=0
    for e in d['history']:
        if e['operation']=='observe':ev.append(('receipt',i));i+=1
        elif e['operation']=='freeze':ev.append(('freeze',e['inputs']))
        else:ev.append(('expand',None))
    rebuilt,confirmed,at=audit_events(ev,rows,classes,pool,True)
    require(rebuilt==live and confirmed==report['audit_confirmed'] and len(live)==report['viable'],'reflective audit or live classes')
    stats['reflective_classes']+=len(classes);stats['term_input_evaluations']+=len(classes)*len(pool)
    return set(classes),live,classes,rows,at


def agreement(sigs,i):
    v={s[i] for s in sigs};return next(iter(v)) if len(v)==1 else None


def archive_check(archive,source_entries,r,source,stats):
    require(digest(archive['archive'])==archive['sha256'] if not isinstance(archive['archive'],str) else sha256(archive['archive'].encode('ascii')).hexdigest()==archive['sha256'],'portable archive identity')
    d=json.loads(archive['archive']);decoded=decode_archive(d);entries={};stale=set();source_seen=set()
    target_snaps={c:json.loads(v) for c,v in r['evidence']['cognitive'].items()}
    for e in d['events']:
        snap=decoded[e['blob']];pool=tup(snap['pool']);rows=snap['receipts'];ref_list=snap['references']
        # A memory event uses either the actual source snapshot or actual target
        # snapshot; only post-retention work counters may differ.
        expected=source_entries.get(digest(e)) if e['kind']=='retain' else None
        if expected is None:
            channel=e['context'].rsplit(':',1)[-1];expected=target_snaps[channel]
        for k in ('pool','probe_pool','sources','references','models','receipts','events','viable','refutations'):
            require(snap[k]==expected[k],'memory archive is not an acquired snapshot: '+k)
        if e['kind']=='retain':
            k=digest(e);parents=sorted(q for q,p in entries.items() if p['ref'] in ref_list)
            require(e['parents']==parents and not set(parents)&stale,'archive ancestry')
            ref=e['reference'];require(ref['provenance']==digest([q['digest'] for q in rows]) and digest(ref['term']) in snap['viable'],'retained reference origin')
            require(snap['report']['audit_confirmed'],'retention without audit')
            entries[k]={'ref':ref,'context':e['context'],'pool':pool,'parents':parents}
            if k in source_entries:source_seen.add(k)
            else:require(k in r['evidence']['retained'].values(),'unreported new memory')
        elif e['kind']=='review':
            roots={}
            for k,p in entries.items():
                if p['context']!=e['context'] or k in stale:continue
                for q in rows:
                    if q['calibrated'] and q['status']=='observed' and tup(q['x']) in p['pool'] and val(tup(p['ref']['term']),tup(q['x']))!=q['value']:
                        roots.setdefault(k,[]).append(q['digest'])
            require(roots==e['roots'],'memory invalidation evidence')
            affected=set(roots)
            for _ in entries:affected.update(k for k,p in entries.items() if set(p['parents'])&affected)
            require(sorted(affected-stale)==e['invalidated'],'memory descendant invalidation');stale.update(affected)
        else:raise ValueError('unknown memory event')
    require(source_seen==set(source_entries) and sorted(stale)==r['evidence']['memory_report']['stale'],'memory event inventory')
    require(set(entries)-set(source_entries)==set(r['evidence']['retained'].values()),'retained key inventory')
    stats['archives']+=1;stats['memory_events']+=len(d['events'])
    return entries


def run_check(r,stats):
    shape,a,c,ch,domain,hold,rel=declared(r);e=r['evidence'];b=e['embodiment'];o=e['organization'];source=e['source'];family=r['family']
    require((tuple(b['actions']),tuple(b['contexts']),tuple(b['channels']))==(a,c,ch),'opaque scope')
    require(r['holdout']==hold and tuple(r['relation_grant'])==rel and source=={'name':'cal','group':'one_host_sensor_group','calibrated':family!='uncalibrated'},'measurement policy')
    raw=b['receipts'];legal=[(a[i],c[j]) for k,(i,j) in enumerate(domain) if r['training'] or k!=hold]
    require(tup(b['legal'])==tuple(legal) and len(raw)==len(legal)==len(r['direct_attempts']),'direct grant or count')
    factor=set(factor_catalog(shape));direct=[];prev='0'*64
    for n,(q,m) in enumerate(zip(raw,r['direct_attempts'])):
        p=tuple(q['pair']);x=(a.index(p[0]),c.index(p[1]));denied=family=='denied' and n==1
        y=oracle(family,*x);y=tuple(1-v for v in y) if family=='common_bias' else y
        require(p in legal and p not in [v['pair'] for v in direct],'duplicate direct trial')
        require(q['sequence']==n and q['previous']==prev and q['digest']==digest({k:v for k,v in q.items() if k!='digest'}),'primary receipt identity')
        require(q['source']==source['name'] and q['group']==source['group'] and q['calibrated']==source['calibrated'] and q['denied']==denied and tup(q['value'])==(None if denied else y),'primary host receipt')
        require(m==normalize({'point':x,'denied':denied,'value':None if denied else y}),'host attempt record')
        direct.append(dict(pair=p,x=x,y=None if denied else y,denied=denied,digest=q['digest']));prev=q['digest']
    stats['primary_receipts']+=len(raw)
    rr=o['receipts'];check_chain(rr,{source['name']:source});nr=len(direct)*2
    require(len(rr)==nr+len(r['relation_attempts']),'organization inventory')
    for n,v in enumerate(direct):
        for k,t in enumerate(ch):
            q=rr[n*2+k];require(q['probe']=={'source':source['name'],'tasks':[t],'point':domain.index(v['x'])} and q['origin']==v['digest'] and q['denied']==v['denied'] and q['value']==(None if v['denied'] else v['y'][k]),'vector adapter provenance')
    for q,m in zip(rr[nr:],r['relation_attempts']):
        point=q['probe']['point'];v=oracle(family,*domain[point]);y=v[0]^v[1]^(family=='contradictory_relation');denied=family=='denied'
        require(point in rel and q['origin'] is None and q['probe']['tasks']==list(ch) and q['denied']==denied and q['value']==(None if denied else y),'actual relation receipt')
        require(m=={'point':point,'denied':denied,'value':None if denied else y},'relation attempt')
    stats['organization_receipts']+=len(rr);stats['relation_receipts']+=len(rr)-nr
    # Independent monolithic factor assignment enumeration, not Stage 3 solver.
    factor_list=sorted(factor);fb=factor_models(ch,factor_list,rr[:nr]);fa=factor_models(ch,factor_list,rr)
    require(o['count']==len(fa) and o['status']==('complete' if fa else 'refuted'),'organization model count')
    scalar_sets={};reflect_sets={};origins={};domains={};scalars={};reflection_info={}
    for k,t in enumerate(ch):
        expected=[(v['x'],None if v['denied'] else v['y'][k],v['denied']) for v in direct]
        d=json.loads(e['cognitive'][t]);scalars[t]=d;total,live,confirmed=scalar(d,expected,source,stats);scalar_sets[t]=live
        if t in e['reflection']:
            rt,rl,classes,rows,at=reflection(e['reflection'][t],expected,source,stats);reflect_sets[t]=rl;reflection_info[t]=(classes,rows,at)
        else:
            require(not source['calibrated'],'missing reflective evidence');rt=set();reflect_sets[t]=set()
        table={}
        for sigs,name in ((factor,'factor'),(rt,'reflective'),(total,'cognitive')):
            for s in sigs:
                if all(type(v) is int and v in (0,1) for v in s):table.setdefault(s,set()).add(name)
        origins[t]=[(s,sorted(table[s])) for s in sorted(table)]
        domains[t]=tuple(s for s in sorted(table) if all(not source['calibrated'] or v['denied'] or s[domain.index(v['x'])]==v['y'][k] for v in direct))
    # Verify reference bridge evidence: actually generated term, unique full
    # signature on prefix, actual precommitted audit, and later validation.
    for item in e['bridge']:
        t=item['channel'];classes,rows,at=reflection_info[t];ref=item['reference'];term=tup(ref['term'])
        n=next(i for i,v in enumerate(direct) if v['digest']==item['through_receipt'])
        prefix=rows[:n+1];sig=tuple(val(term,x) for x in domain)
        viable={s for s in classes if all(not q['calibrated'] or q['status']=='denied' or s[domain.index(tup(q['x']))]==q['value'] for q in prefix)}
        require(viable=={sig} and tup(classes[sig]['term'])==term and prefix[-1]['digest'] in at,'reflective bridge audit')
        require(ref['provenance']==digest({'scope':domain,'receipts':[q['digest'] for q in prefix],'signature':sig}) and ref in scalars[t]['references'],'bridge provenance')
        require(len(direct)>n+1,'no later validation opportunity');stats['bridges']+=1
    pre=list(product(*(domains[t] for t in ch))) if source['calibrated'] else []
    post=[v for v in pre if all(q['denied'] or not q['calibrated'] or v[0][q['probe']['point']]^v[1][q['probe']['point']]==q['value'] for q in rr[nr:])]
    joint={'status':('complete' if post else 'refuted') if source['calibrated'] else 'no_calibrated_evidence',
           'domains':domains if source['calibrated'] else {},'origins':origins if source['calibrated'] else {},'assignments':post}
    require(normalize(joint)==e['joint_bank'],'joint hypothesis union mismatch')
    # Verify prospective relation ranking without its actual result.
    decisions=[v for v in e['events'] if v['kind']=='union_relation_proposal']
    require(len(decisions)==len(rr)-nr,'relation decision inventory')
    if decisions:
        opts=[]
        for point in sorted(rel):
            ones=sum(v[0][point]^v[1][point] for v in pre);opts.append({'probe':{'source':source['name'],'tasks':list(ch),'point':point},'zeros':len(pre)-ones,'ones':ones})
        selected=max(opts,key=lambda d:d['zeros']*d['ones']);d=decisions[0]
        require(d['options']==opts and all(d[k]==selected[k] for k in ('probe','zeros','ones')) and d['probe']==rr[nr]['probe'],'relation choice used future label or wrong rank')
    for k,p in enumerate(r['predictions']):
        x=domain[hold];expected=oracle(family,*x)[k];t=ch[k]
        direct_factor={v[k] for v in fb}; # fb contains no relation evidence
        # Scalar and reflective sets are direct-only. Factor channel standalone
        # may remain viable when the other channel has no factor model.
        emb={s for s in factor if all(not source['calibrated'] or q['denied'] or s[domain.index(q['x'])]==q['y'][k] for q in direct)}
        bv=agreement(emb,hold) if source['calibrated'] else None
        ov=agreement([v[k] for v in fa],hold)
        cv=agreement(scalar_sets[t],hold) if source['calibrated'] else None
        rv=agreement(reflect_sets[t],hold) if source['calibrated'] else None
        strict=cv if cv is not None and cv==rv==ov and (bv is None or bv==cv) else None
        pred={'embodiment':bv,'organization':ov,'reflection':rv,'memory_candidate_bank':cv,'strict_agreement':strict,
              'integrated':agreement([v[k] for v in post],hold),'before_relation':agreement([v[k] for v in pre],hold)}
        require(p['channel']==t and tup(p['point'])==x and p['truth']==expected and set(p['views'])==set(pred),'forecast scope')
        for key,value in pred.items():
            v=p['views'][key];status='withheld' if value is None else 'correct' if value==expected else 'wrong'
            require(v['value']==normalize(value) and v['status']==status,'score mismatch: '+family+'/'+key)
            stats['scored_views']+=1
        stats['query_labels']+=1
    stats['episodes']+=1
    return scalars


def audit(data):
    n=data['trials'];require(data['schema']==1 and len(data['sources'])==n and len(data['runs'])==n*len(FAMILIES)*len(ARMS),'campaign inventory')
    require(len(data['archives'])==len(data['runs']),'archive inventory')
    stats=Counter();train=data['training'];method=data['method'];regret=0
    for ep in train:
        require(ep['family'] in ('twice','absolute'),'source family leak');pool=tup(ep['pool']);probes=tup(ep['probes']);rows=[ep['initial']]+[r['receipt'] for r in ep['rows']]
        stats['training_receipts']+=receipts_check(rows,probes,ep['family']);bank=compatible(pool,False,(),rows[:1]);opts=feature_rows(pool,probes,bank,rows[:1])
        require(len(bank)==ep['initial_bank'] and len(opts)==len(ep['rows']),'training bank')
        for opt,r in zip(opts,ep['rows']):
            x,features=opt;left=sum(s[pool.index(x)]==source_truth(ep['family'],x) for s in bank)
            require(opt==[r['x'],r['features']] and r['gain']==(len(bank)-left)*1000//len(bank),'training gain')
        regret+=max(r['gain'] for r in ep['rows'])-max(ep['rows'],key=lambda r:expr(method['term'],r['features']))['gain']
    require(regret==method['training_regret'] and method['source_groups']==len(train) and method['source_measurements']==sum(len(ep['rows']) for ep in train),'method regret')
    source_maps={};source_refs={}
    for r in data['sources']:
        require(r['training'] and r['family']=='recurring','invalid source episode');snaps=run_check(r,stats)
        source_maps[r['seed']]={k:snaps[c] for c,k in r['evidence']['retained'].items()}
        source_refs[r['seed']]=r
    totals={};seen=set()
    for r,arc in zip(data['runs'],data['archives']):
        key=(r['seed'],r['family'],r['arm']);require(key not in seen and key==(arc['seed'],arc['family'],arc['arm']) and not r['training'],'target identity');seen.add(key)
        snaps=run_check(r,stats);entries=archive_check(arc,source_maps[r['seed']],r,r['evidence']['source'],stats)
        # Retrieval may use only source-retained terms that fit actual warm
        # target observations. Reference additions from reflection are separate.
        for c,d in snaps.items():
            initial=d['receipts'][:3];eligible={k for k in source_maps[r['seed']] if all(q['status']=='denied' or not q['calibrated'] or val(tup(entries[k]['ref']['term']),tup(q['x']))==q['value'] for q in initial)} if any(q['calibrated'] and q['status']=='observed' for q in initial) else set()
            actual=set(r['evidence']['retrieval'].get(c,{}).get('selected',()))
            require(actual==(eligible if r['arm']!='cold_fixed' else set()),'retrieval selected incompatible or unobserved term')
            expected_refs=[entries[k]['ref'] for k in actual]+[q['reference'] for q in r['evidence']['bridge'] if q['channel']==c]
            require(sorted(map(canonical,expected_refs))==sorted(map(canonical,d['references'])),'untracked candidate reference')
        for p in r['predictions']:
            for name,v in p['views'].items():totals.setdefault((r['arm'],r['family'],name),Counter())[v['status']]+=1
    expected=[{'arm':a,'family':f,'view':v,**{k:co[k] for k in ('correct','wrong','withheld')}} for (a,f,v),co in sorted(totals.items())]
    require(expected==data['summary'],'summary mismatch')
    return dict(stats)


def main():
    p=argparse.ArgumentParser();p.add_argument('path',type=Path);p.add_argument('--replay',action='store_true');a=p.parse_args()
    raw=gzip.decompress(a.path.read_bytes()) if a.path.suffix=='.gz' else a.path.read_bytes();d=json.loads(raw)
    print(json.dumps(audit(d),sort_keys=True),flush=True)
    if a.replay:
        from ix_zero.integrated_v9_experiment import run
        fresh=canonical(run(d['trials']));require(fresh==raw,'fresh replay mismatch');print('Fresh campaign byte-identical',flush=True)

if __name__=='__main__':main()

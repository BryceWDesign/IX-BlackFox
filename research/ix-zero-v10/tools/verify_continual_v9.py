"""Independent finite-catalog and receipt audit, plus optional exact replay.

Independent evaluator for the flat integer/sequence experiment subset. The
catalog grammar and scorer laws are intentionally the same declared protocol;
this is not an independent environment author or general cognition benchmark.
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
import zlib

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from ix_zero.cognitive_v9 import canonical

UNARY=('length','first','last','tail','reverse','unique','neg','abs')
BINARY=('add','sub','mul','mod','eq','lt','min','max','xor')
FAMILIES=('twice','shift','absolute','square','mod','outside')
POLICIES=('random','separation','worst','novelty','acquired')


def require(ok,message):
    if not ok:raise ValueError(message)


def tup(v):return tuple(tup(x) for x in v) if isinstance(v,list) else v

def digest(x):return sha256(canonical(x)).hexdigest()


def apply(op,a,b=None):
    if a is None:return None
    seq=isinstance(a,tuple)
    if op=='length':return len(a) if seq else None
    if op=='first':return a[0] if seq and a else None
    if op=='last':return a[-1] if seq and a else None
    if op=='tail':return a[1:] if seq else None
    if op=='reverse':return a[::-1] if seq else None
    if op=='unique':return tuple(dict.fromkeys(a)) if seq else None
    if op=='neg':return -a if type(a) is int else None
    if op=='abs':return abs(a) if type(a) is int else None
    if b is None:return None
    if op=='eq':return int(type(a) is type(b) and a==b)
    if op=='get':return a[b] if seq and type(b) is int and 0<=b<len(a) else None
    if type(a) is not int or type(b) is not int:return None
    if op=='mod':return a%b if b>0 else None
    return {'add':lambda:a+b,'sub':lambda:a-b,'mul':lambda:a*b,'lt':lambda:int(a<b),'min':lambda:min(a,b),'max':lambda:max(a,b),'xor':lambda:a^b}[op]()


def val(t,x):
    op=t[0]
    if op=='arg':return x
    if op=='const':return t[1]
    a=val(t[1],x)
    if op=='fold':
        if not isinstance(a,tuple):return None
        b=t[3]
        for v in a:b=apply(t[2],b,v)
        return b
    return apply(op,a,None if len(t)==2 else val(t[2],x))


@lru_cache(maxsize=16)
def catalog(pool,wide,refs):
    arg=('arg',);views=[arg]
    if all(isinstance(x,tuple) for x in pool):
        views.extend(('get',arg,('const',i)) for i in range(min(min(map(len,pool)),8)))
        # Flat integer sequences in this protocol: only argument is a sequence view.
        views.extend((op,arg) for op in ('length','first','last'))
    views=list(dict.fromkeys(views));atoms=views+[('const',i) for i in range(-2,7)]
    unary=[(op,a) for a in views for op in UNARY]
    terms=set(refs)|set(atoms)|set(unary)
    terms.update((op,a,b) for op,a,b in product(BINARY,atoms,atoms) if not a[0]==b[0]=='const')
    if wide:
        terms.update((op,a) for op,a in product(UNARY,unary))
        for op,a,b in product(BINARY,unary,atoms):
            terms.add((op,a,b))
            if op not in {'add','mul','eq','min','max'}:terms.add((op,b,a))
        terms.update(('fold',a,op,1 if op=='mul' else 0) for a,op in product(views,('add','mul','min','max')))
    total={};partial=set()
    for t in terms:
        sig=tuple(val(t,x) for x in pool)
        if None in sig:partial.add(digest(t))
        else:total[digest(t)]=(t,sig)
    return total,partial


def compatible(pool,wide,refs,receipts):
    total,_=catalog(pool,wide,refs);idx={x:i for i,x in enumerate(pool)}
    return {s for _,s in total.values() if all(s[idx[tup(r['x'])]]==tup(r['value']) for r in receipts if r['calibrated'] and r['status']=='observed')}


def forecast(pool,bank,x):
    vals={s[pool.index(x)] for s in bank}
    return next(iter(vals)) if len(vals)==1 else None


def truth(f,x):
    return {'twice':lambda:2*x,'shift':lambda:x+1,'absolute':lambda:abs(x),'square':lambda:x*x,
            'mod':lambda:x%3,'outside':lambda:'outside-language','distinct':lambda:len(set(x)),'length':lambda:len(x)}[f]()


def receipts_check(rows,probes,family=None):
    prev='0'*64
    for i,r in enumerate(rows):
        payload={k:v for k,v in r.items() if k!='digest'}
        require(r['sequence']==i and r['previous']==prev and r['digest']==digest(payload),'receipt chain')
        require(r['epoch']==0 and r['source']=='cal' and r['group']=='host_calibration' and r['calibrated'] and r['status']=='observed' and tup(r['x']) in probes,'receipt contract')
        if family is not None:require(tup(r['value'])==truth(family,tup(r['x'])),'host observation')
        prev=r['digest']
    return len(rows)


def feature_rows(pool,probes,bank,rows):
    if not bank:return []
    seen={tup(r['x']) for r in rows};n=len(bank);out=[]
    for x in probes:
        if x in seen:continue
        groups=Counter(s[pool.index(x)] for s in bank)
        split=sum(a*b for i,a in enumerate(groups.values()) for j,b in enumerate(groups.values()) if i!=j)
        out.append([x,[split*1000//(n*n),(n-max(groups.values()))*1000//n,len(groups)*1000//n,
                       min(min(1000,abs(x-tup(r['x']))*100) for r in rows)]])
    return out


def expr(t,f):
    if t[0]=='feature':return f[t[1]]
    a,b=expr(t[1],f),expr(t[2],f)
    return {'add':a+b,'sub':a-b,'min':min(a,b),'max':max(a,b),'mul':a*b//1000}[t[0]]


def score_check(records,pool,bank,family):
    counts=Counter()
    for p in records:
        x=tup(p['x']);expected=truth(family,x);pred=forecast(pool,bank,x)
        status='withheld' if pred is None else 'correct' if pred==expected else 'wrong'
        require(tup(p['truth'])==expected and tup(p['forecast'])==pred and p['status']==status,'forecast mismatch')
        counts[status]+=1
    return counts


def decode_archive(archive):
    decoded={}
    for k,h in archive['blobs'].items():
        blob=bytes.fromhex(h);size=int.from_bytes(blob[1:5],'big')
        require(0<=size<=2_000_000 and blob[:1] in (b'R',b'Z'),'archive header')
        if blob[:1]==b'Z':
            dec=zlib.decompressobj();raw=dec.decompress(blob[37:],size+1)
            require(dec.eof and not dec.unused_data and not dec.unconsumed_tail,'archive compressed stream')
        else:raw=blob[37:]
        require(len(raw)==size and sha256(raw).digest()==blob[5:37] and sha256(raw).hexdigest()==k,'archive integrity')
        decoded[k]=json.loads(raw)
    return decoded


def audit_memory(m):
    decoded=decode_archive(m['archive']);entries={};stale=set();raw_receipts=0
    for e in m['archive']['events']:
        d=decoded[e['blob']];pool=tup(d['pool']);probes=tup(d['probe_pool']);refs=tuple(tup(r['term']) for r in d['references'])
        require(d['epoch']==0 and d['report']['complete_catalog'],'snapshot scope')
        raw_receipts+=receipts_check(d['receipts'],probes)
        total,partial=catalog(pool,d['wide'],refs)
        require({k:tup(t) for k,t in d['models']}=={k:t for k,(t,_) in total.items()} and set(d['partial'])==partial,'independent archive term inventory')
        idx={x:i for i,x in enumerate(pool)};bad={}
        for k,(_,s) in total.items():
            for r in d['receipts']:
                if s[idx[tup(r['x'])]]!=tup(r['value']):bad[k]=r['digest'];break
        require(bad==d['refutations'] and set(d['viable'])==set(total)-set(bad),'archive candidate status')
        if e['kind']=='retain':
            parents=sorted(k for k,p in entries.items() if p['ref'] in d['references'])
            require(e['parents']==parents and not set(parents)&stale,'derived provenance')
            ref=e['reference'];require(ref['provenance']==digest([r['digest'] for r in d['receipts']]) and digest(tup(ref['term'])) in d['viable'],'retained term provenance')
            audit=[r for r in d['receipts'] if r['phase']=='audit'];warm=[r for r in d['receipts'] if r['phase']!='audit'];bank=compatible(pool,d['wide'],refs,warm)
            require(audit and all(tup(r['x']) not in {tup(w['x']) for w in warm} and forecast(pool,bank,tup(r['x']))==tup(r['value']) for r in audit),'fresh frozen audit')
            entries[digest(e)]={'ref':ref,'context':e['context'],'pool':pool,'parents':parents}
        else:
            roots={}
            for k,p in entries.items():
                if p['context']!=e['context'] or k in stale:continue
                for r in d['receipts']:
                    if tup(r['x']) in p['pool'] and val(tup(p['ref']['term']),tup(r['x']))!=tup(r['value']):roots.setdefault(k,[]).append(r['digest'])
            require(roots==e['roots'],'monitor refutations')
            invalid=set(roots)
            for _ in entries:invalid.update(k for k,p in entries.items() if set(p['parents'])&invalid)
            require(sorted(invalid-stale)==e['invalidated'],'local invalidation');stale.update(invalid)
    require(sorted(stale)==m['restored_stale']==m['memory']['stale'],'restored stale ledger')
    require(m['independent_key'] not in stale and {m['source_key'],m['derived_key']}==stale,'invalidation control')
    require(digest(m['archive'])==m['archive_sha256'],'portable archive digest')
    source=entries[m['source_key']]['ref'];require(source==m['source_reference'],'source reference')
    stats={};forecasts=0
    for r in m['rows']:
        pool=tup(r['pool']);wide=r['mode']=='fresh-wide';refs=tuple(tup(q['term']) for q in r['references']);rs=r['receipts'];raw_receipts+=receipts_check(rs,pool[:12],r['family'])
        require([tup(q['x']) for q in rs]==list(pool[:12]),'matched memory receipts')
        expected_refs=[source] if r['mode']=='recall-shallow' and all(val(tup(source['term']),tup(q['x']))==tup(q['value']) for q in rs[:10]) else []
        require(r['references']==expected_refs,'target retrieval selection')
        bank=compatible(pool,wide,refs,rs);counts=score_check(r['predictions'],pool,bank,r['family']);forecasts+=len(r['predictions'])
        key=r['family']+'/'+r['mode'];t=stats.setdefault(key,Counter());t.update(counts);t['work']+=r['work']+r['retrieval_work']+r['retrieval_setup_work']
        warm=compatible(pool,wide,refs,rs[:10]);frozen=all(forecast(pool,warm,tup(q['x']))==tup(q['value']) for q in rs[10:])
        require(r['audit_confirmed']==frozen,'audit status')
    i=m['interference'];p=tup(i['pool']);refs=tuple(tup(q['term']) for q in i['references']);rs=i['receipts'];raw_receipts+=receipts_check(rs,p[:-1],'length')
    require(i['before']['value']==forecast(p,compatible(p,False,refs,rs[:4]),p[-1]) and i['after']['value']==forecast(p,compatible(p,False,refs,rs),p[-1]),'interference prediction')
    return stats,forecasts,raw_receipts


def audit(data):
    n=data['trials'];require(len(data['sources'])==5*n and len(data['targets'])==6*n*5,'campaign inventory');receipts=0;forecasts=0;decisions=0
    for r in data['sources']:
        pool=tup(r['pool']);p=tup(r['probes']);rs=[r['initial']]+[q['receipt'] for q in r['rows']];receipts+=receipts_check(rs,p,r['family'])
        bank=compatible(pool,False,(),rs[:1]);options=feature_rows(pool,p,bank,rs[:1]);require(r['initial_bank']==len(bank) and len(options)==len(r['rows']),'source bank')
        for o,q in zip(options,r['rows']):
            x,f=o;left=sum(s[pool.index(x)]==truth(r['family'],x) for s in bank)
            require([q['x'],q['features']]==o and q['gain']==(len(bank)-left)*1000//len(bank),'measured training feedback')
    # Check source fold boundaries and independently compute regret of the
    # selected expression. Exact candidate search and cost replay is optional.
    for family,m in data['methods'].items():
        groups=[e['rows'] for e in data['sources'] if e['family']!=family and len(e['rows'])>=2]
        regret=sum(max(q['gain'] for q in g)-max(g,key=lambda q:expr(m['term'],q['features']))['gain'] for g in groups)
        require(m['source_groups']==len(groups) and m['source_measurements']==sum(map(len,groups)) and regret==m['training_regret'],'held-family training regret')
    totals={}
    for r in data['targets']:
        pool=tup(r['pool']);p=tup(r['probes']);xs=list(range(-5,7));random.Random(r['seed']).shuffle(xs)
        require(pool==tuple(xs) and p==pool[:9],'target scope');rs=[r['initial']];rng=random.Random(r['seed']+8107)
        for q in r['decisions']:
            left=[x for x in p if x not in {v['x'] for v in rs}];bank=compatible(pool,False,(),rs)
            if r['policy']=='random':x=rng.choice(left);opts=[]
            else:
                opts=feature_rows(pool,p,bank,rs)
                if not opts:x=left[0]
                else:
                    t=data['methods'][r['family']]['term'] if r['policy']=='acquired' else ('feature',{'separation':0,'worst':1,'novelty':3}[r['policy']])
                    x=max(opts,key=lambda o:expr(t,o[1]))[0]
            require(x==q['x']==q['receipt']['x'] and opts==q['options'],'prospective decision');rs.append(q['receipt']);decisions+=1
        receipts+=receipts_check(rs,p,r['family']);bank=compatible(pool,False,(),rs)
        require(tuple(v['x'] for v in r['predictions'])==pool[9:],'withheld query scope')
        counts=score_check(r['predictions'],pool,bank,r['family']);forecasts+=len(r['predictions']);t=totals.setdefault(r['policy'],Counter());t.update(counts);t['work']+=r['inquiry_work']+r['planning_work'];t['observations']+=len(rs)
    require(totals==data['totals'],'target aggregate')
    mem,fc,rc=audit_memory(data['memory']);require(mem==data['memory_totals'],'memory aggregate')
    return {'source_episodes':len(data['sources']),'target_trajectories':len(data['targets']),'memory_trajectories':len(data['memory']['rows']),
            'target_decisions':decisions,'source_target_receipts':receipts,'memory_receipts_including_archived_and_interference':rc,
            'target_forecasts':forecasts,'memory_forecasts':fc}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('path',type=Path);p.add_argument('--replay',action='store_true');a=p.parse_args()
    raw=gzip.decompress(a.path.read_bytes()) if a.path.suffix=='.gz' else a.path.read_bytes();d=json.loads(raw)
    print(json.dumps(audit(d),sort_keys=True))
    if a.replay:
        from ix_zero.continual_v9_experiment import campaign,check
        fresh=campaign(d['trials']);check(fresh);require(canonical(fresh)+b'\n'==raw,'fresh campaign replay mismatch');print('Fresh full Stage 4 campaign: byte-identical.')
if __name__=='__main__':main()

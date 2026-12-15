"""Independent raw-evidence audit using exhaustive monolithic assignments.

Does not import the organization learner to reconstruct hypotheses, constraints,
forecast counts, receipts or summary. Optional fresh replay is a separate check.
"""
import argparse
from collections import Counter
from fractions import Fraction
import gzip
import hashlib
from itertools import product, combinations
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT=Path(__file__).resolve().parents[1]
def require(ok,reason):
    if not ok:raise ValueError(reason)
def canonical(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode('ascii')
def digest(v):return hashlib.sha256(canonical(v)).hexdigest()
def catalog(shape):
    n,m=shape
    # A binary matrix factorable through two binary partitions has at most
    # two distinct rows and two distinct columns. Enumerate all matrices,
    # not the learner's partition/truth-table construction.
    return tuple(bits for bits in product((0,1),repeat=n*m) if len({bits[i*m:(i+1)*m] for i in range(n)})<=2 and len({bits[j::m] for j in range(m)})<=2)
def key(p):return (p['source'],tuple(p['tasks']),p['point'])
def constraints(receipts):return {(tuple(r['probe']['tasks']),r['probe']['point'],r['value']) for r in receipts if r['calibrated'] and not r['denied']}
def models(tasks,bank,receipts):
    rows=constraints(receipts);domains=[];index={t:i for i,t in enumerate(tasks)}
    for t in tasks:
        domains.append([v for v in bank if all(v[x]==y for ts,x,y in rows if ts==(t,))])
    relations=[(index[ts[0]],index[ts[1]],x,y) for ts,x,y in rows if len(ts)==2]
    return [v for v in product(*domains) if all(v[i][x]^v[j][x]==y for i,j,x,y in relations)]
def counts(tasks,viable,query,point):
    indexes=[tasks.index(t) for t in query];ones=sum(sum(v[i][point] for i in indexes)%2 for v in viable);return [len(viable)-ones,ones]
def expected_forecast(tasks,viable,query,point):
    if not viable:return dict(authorization=False,counts=None,status='refuted',value=None)
    c=counts(tasks,viable,query,point);return dict(authorization=False,counts=c,status='conditional_agreement' if 0 in c else 'disputed',value=int(c[0]==0) if 0 in c else None)
def check_chain(receipts,source_map):
    prev='0'*64
    for i,r in enumerate(receipts):
        require(r['sequence']==i and r['previous']==prev,'chain sequence');s=source_map[r['probe']['source']];require(r['group']==s['group'] and r['calibrated']==s['calibrated'],'source policy')
        require(r['value'] is None if r['denied'] else type(r['value']) is int and r['value'] in (0,1),'receipt value')
        require(digest({k:v for k,v in r.items() if k!='digest'})==r['digest'],'receipt hash');prev=r['digest']
def topology(tasks,bank,receipts,mode):
    rows=constraints(receipts);domains={t:[v for v in bank if all(v[x]==y for ts,x,y in rows if ts==(t,))] for t in tasks};edge=[];redundant=[]
    for a,b in combinations(sorted(tasks),2):
        rel=[(x,y) for ts,x,y in rows if ts==(a,b)]
        if not rel:continue
        if all(all(u[x]^v[x]==y for x,y in rel) for u,v in product(domains[a],domains[b])):redundant.append([a,b])
        else:edge.append([a,b])
    if mode=='global':return [sorted(tasks)],edge,redundant
    links=[set(e) for e in edge]
    if mode=='fixed':links.extend(set(tasks[i:i+2]) for i in range(0,len(tasks),2))
    groups=[{t} for t in tasks]
    for link in links:
        hits=[g for g in groups if g&link]
        groups=[g for g in groups if g not in hits]+[set.union(*hits)]
    return sorted(sorted(g) for g in groups),edge,redundant

def host_truth(run):
    a=run['spec']['action_bits'];c=run['spec']['context_bits'];p=run['spec']['permutation'];fam=run['family']
    require(sorted(a)==[0,1] and sorted(c)==[0,0,1] and sorted(p)==list(range(4)), 'host spec')
    out=[]
    for i in range(2):
        for j in range(3):
            u,v=a[i],c[j]
            if fam=='separate':raw=[u,v,(u+v)%2,u*v]
            elif fam=='paired':raw=[(u+v)%2,1-(u+v)%2,u*v,1-u*v]
            elif fam=='chain':raw=[u,(u+v)%2,v,1-v]
            elif fam=='outside':raw=[int(i==j),v,(u+v)%2,u*v]
            else:raise ValueError('unknown family')
            out.append([raw[k] for k in p])
    return out

def audit_run(r,stats):
    tasks=r['tasks'];bank=catalog(r['shape']);truth=host_truth(r);receipts=r['ledger']['receipts'];sources={s['name']:s for s in r['sources']};check_chain(receipts,sources)
    def host(ts,x):return sum(truth[x][tasks.index(t)] for t in ts)%2
    def permitted(ts,x):return ('A' if (tasks.index(ts[0])+x)%2==0 else 'B',tuple(sorted(ts)),x)
    # The host assigns pair source by task order before sorting the scope.
    legal={permitted([t],x) for t in tasks for x in range(4)}
    if r['family']!='separate':legal|={permitted(ts,x) for ts in combinations(tasks,2) for x in range(6)}
    warm=[permitted([t],x) for t in tasks for x in (0,1)]
    if r['family']!='separate':warm.extend(permitted(ts,2) for ts in [(tasks[0],tasks[1]),(tasks[2],tasks[3])])
    if r['family']=='chain':warm.append(permitted((tasks[1],tasks[2]),3))
    deny={permitted([t],2) for t in tasks} if r['profile']=='denial' else set()
    require(legal=={key(p) for p in r['legal']} and warm==[key(p) for p in r['warm']] and deny=={key(p) for p in r['deny']},'grant inventory')
    require([key(x['probe']) for x in receipts[:len(warm)]]==warm and len(receipts)<=len(warm)+6,'warm/grant')
    require(len({key(x['probe']) for x in receipts})==len(receipts),'duplicate campaign measurement')
    for receipt in receipts:
        q=receipt['probe'];k=key(q);y=host(q['tasks'],q['point'])^int(r['profile']=='misdeclared' and tasks[0] in q['tasks'])
        require(k in legal and receipt['denied']==(k in deny) and receipt['value']==(None if k in deny else y),'physical observation');stats['receipts']+=1
    # Independently reconstruct each acquired prefix, using all candidate
    # combinations. Scorer has no role in acquisition.
    before=models(tasks,bank,receipts[:len(warm)])
    require(len(r['ledger']['decisions'])==len(receipts)-len(warm),'decision count')
    for i,d in enumerate(r['ledger']['decisions'],len(warm)):
        q=receipts[i];require(d['probe']==q['probe'] and d['receipt']==q['digest'] and d['before']==len(before),'decision receipt/starting count')
        after=models(tasks,bank,receipts[:i+1]);require(d['after']==len(after),'post-observation model count')
        gain=Fraction(len(before)-len(after),len(before)) if before and not q['denied'] and q['calibrated'] else Fraction(0)
        require(Fraction(d['gain'])==gain,'realized gain');before=after;stats['decisions']+=1
    require(len(before)==r['ledger']['count'],'final model count')
    final=before;status='complete' if final else 'refuted';require(status==r['ledger']['status'],'final status')
    def verify_forecasts(fs):
        totals=Counter();seen=set()
        for f in fs:
            ts,x=f['tasks'],f['point'];require(x in (4,5) and len(ts) in (1,2) and (tuple(ts),x) not in seen,'holdout scope');seen.add((tuple(ts),x));p=expected_forecast(tasks,final,ts,x);y=host(ts,x)
            require(f['forecast']==p and f['expected']==y,'forecast or label mismatch');v=p['value'];totals['withheld' if v is None else 'correct' if v==y else 'wrong']+=1;stats['forecasts']+=1
        require(len(seen)==20,'forecast inventory');return {k:totals[k] for k in ('correct','wrong','withheld')}
    total=verify_forecasts(r['forecasts']);require(total==r['counts'],'score mismatch')
    for mode,ledger in [('adaptive',r['ledger'])]+[(c['mode'],c) for c in r['comparisons']]:
        if ledger.get('components') is not None and final:
            groups,edges,red=topology(tasks,bank,receipts,mode);require(groups==ledger['components'] and edges==ledger['edges'] and red==ledger['redundant'],'final topology')
        last=None
        for tr in ledger['transitions']:
            n=tr['after_receipts'];groups,edges,red=topology(tasks,bank,receipts[:n],mode)
            require(len(warm)<=n<=len(receipts) and groups==tr['components'] and edges==tr['edges'] and red==tr['redundant'] and tr['previous']==last and groups!=last,'transition topology');last=groups;stats['topology_transitions']+=1
    for c in r['comparisons']:
        require(c['status']==status and c['count']==len(final) and verify_forecasts(c['forecasts'])==total,'matched decomposition changed answer')
    stats['runs']+=1;return total

def audit_aux(d,stats):
    c=d['cooperation'];rs=c['ledger']['receipts'];sources={s:dict(group=g,calibrated=k) for s,g,k in [('A','A',True),('B','B',True),('copy','A',True),('U','U',False)]};check_chain(rs,sources);tasks=['a','b'];bank=catalog((2,2))
    for name,p in zip(('A','B'),c['local']):
        local=[r for r in rs[:2] if r['probe']['source']==name];expected=expected_forecast(tasks,models(tasks,bank,local),['b'],0);expected['evidence']=[r['digest'] for r in local];require(p==expected,'perspective')
    for field,n in [('joint',2),('after_duplicate_and_uncalibrated',4),('after_conflict',5)]:require(c[field]==expected_forecast(tasks,models(tasks,bank,rs[:n]),['b'],0),'joint perspective')
    b=d['bridge'];previous='0'*64;expected=[]
    for i,r in enumerate(b['original']):
        require(r['sequence']==i and r['previous']==previous and r['digest']==digest({k:v for k,v in r.items() if k!='digest'}),'embodiment chain');previous=r['digest'];point=[['x','u'],['x','v'],['y','u'],['y','v']].index(r['pair'])
        for j,t in enumerate(tasks):expected.append((t,point,None if r['denied'] else r['value'][j],r['denied'],r['digest']))
    rs2=b['ledger']['receipts'];check_chain(rs2,{'measurement':dict(group='host',calibrated=True)});actual=[(r['probe']['tasks'][0],r['probe']['point'],r['value'],r['denied'],r['origin']) for r in rs2];require(expected==actual and b['imported']==len(expected),'embodiment adapter receipts');v=models(tasks,bank,rs2)
    require(b['forecast']==expected_forecast(tasks,v,['b'],0) and b['unseen']==expected_forecast(tasks,v,['b'],2),'embodiment adapter forecasts');stats['auxiliary_receipts']=len(rs)+len(rs2)

def audit(d):
    require(d['protocol']=='organization-v9-1','protocol');stats=Counter();summary={};matched={m:Counter() for m in ('global','fixed','adaptive')}
    for r in d['runs']:
        totals=audit_run(r,stats);row=summary.setdefault(r['profile']+'/'+r['policy'],Counter());row.update(totals);row['runs']+=1;row['receipts']+=len(r['ledger']['receipts']);row['work']+=sum(r['ledger']['work'].values());row['reorganizations']+=max(0,len(r['ledger']['transitions'])-1)
        for c in r['comparisons']:
            row=matched[c['mode']];row.update(totals);row['runs']+=1;row['work']+=sum(c['work'].values());row['assignments']+=c['work'].get('materialized_assignments',0)
    require(summary==d['summary'] and matched==d['matched'],'summary mismatch');audit_aux(d,stats)
    expected=d['trials']*16+min(4,d['trials'])*4;require(stats['runs']==expected,'run inventory');return dict(stats)

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('evidence',type=Path);p.add_argument('--replay',action='store_true');a=p.parse_args();raw=gzip.decompress(a.evidence.read_bytes()) if a.evidence.suffix=='.gz' else a.evidence.read_bytes();d=json.loads(raw);print(json.dumps(audit(d),sort_keys=True))
    if a.replay:
        with tempfile.TemporaryDirectory() as tmp:
            dest=Path(tmp)/'replay.json';subprocess.run([sys.executable,'-m','ix_zero.organization_experiment','--trials',str(d['trials']),'--check','--out',str(dest)],cwd=ROOT,check=True,stdout=subprocess.DEVNULL);require(dest.read_bytes()==raw,'fresh replay mismatch');print('Fresh replay: byte-identical.')
if __name__=='__main__':main()

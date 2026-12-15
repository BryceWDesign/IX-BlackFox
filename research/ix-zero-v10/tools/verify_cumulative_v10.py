"""Independent M3 audit: host equations, trace interpreter, exact table and tree
optimizer, acquisition lineage, interventions and aggregate scores. No import
of the M3 learner or host during audit. --replay additionally runs original code
and compares canonical uncompressed bytes, not gzip implementation details.
"""
import argparse
from collections import Counter,defaultdict
from functools import lru_cache
import gzip
from itertools import combinations,permutations,product
import json
from pathlib import Path
from random import Random
import sys

from verify_instrument_v10 import require,sha,canonical,as_tuple,trace,read_program,optimal,STATES
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
TASKS={'pair':2,'triple':3,'direct':1,'blind':1,'majority':3}
PROFILES=('native','shifted','blind','denied')
FULL=('intact','removed','restored','sham','evidence_replay','raw_flat','raw_tree','raw_evidence_replay')
SPARSE=('intact','removed','restored','sham','derived_replay','raw_replay_tree','sham_raw_tree','raw_fixed_tree','raw_random_tree')


def state_order(task,seed):
    rows=list(product(STATES,repeat=TASKS[task]));Random(seed).shuffle(rows);return rows


def ports_for(n,bank):
    raw=[('raw',i,j) for i in range(n) for j in range(3)]
    for k in sorted(bank):
        for mapping in permutations(range(n),bank[k]['arity']):raw.append(('call',k,mapping))
    return raw


def reading(task,profile,state,i,j):
    x,s,t=state[i]
    if profile=='denied' and i==j==0:return None
    if task=='blind' or profile=='blind':return (s,t,s^t)[j]
    if task=='direct':return (x^int(profile=='shifted'),s,t)[j]
    good=(s+1==j) != (profile=='shifted')
    return s if j==0 else x if good else t


def label(task,state):
    total=sum(x for x,s,t in state)
    return int(total>1) if task=='majority' else total%2


class Logged:
    """Interpret from a read-only trace, consuming the exact observed sequence."""
    def __init__(self,record,task,state,profile,bank,sham,ep,cap,seen,counts):
        self.r=record;self.bank=bank;self.sham=set(sham);self.cap=cap;self.memo={};self.outputs={};self.pos=0;self.cpos=0;self.requests=0;self.denied=False
        require(record['episode']==ep and ep not in seen and record['budget']==cap,'episode scope');seen.add(ep)
        rows=record['receipts'];require(len(rows)<=cap,'raw cap');previous='0'*64;ports=set();denied=False
        for i,r in enumerate(rows):
            v=r['value'];pair=(r['slot'],r['port']);require(set(r)=={'episode','seq','slot','port','value','previous','digest'} and not denied and pair not in ports,'raw receipt contract')
            require(type(pair[0]) is int and 0<=pair[0]<TASKS[task] and type(pair[1]) is int and 0<=pair[1]<3,'port scope')
            require(r['episode']==ep and r['seq']==i and r['previous']==previous and r['digest']==sha({k:v for k,v in r.items() if k!='digest'}),'receipt hash')
            require(v==reading(task,profile,state,*pair) and (v is None or type(v) is int and v in (0,1)),'host reading')
            previous=r['digest'];ports.add(pair);denied=v is None
        counts['episodes']+=1;counts['raw_receipts']+=len(rows);counts['calls']+=len(record['calls'])
        counts['denied_receipts']+=sum(r['value'] is None for r in rows)
    def raw(self,i,j):
        if self.denied:return None
        if (i,j) in self.memo:return self.memo[i,j]
        if self.pos==self.cap:return None
        require(self.pos<len(self.r['receipts']),'unlogged raw request');row=self.r['receipts'][self.pos]
        require((row['slot'],row['port'])==(i,j),'raw request order');self.pos+=1;v=row['value'];self.memo[i,j]=v
        self.denied=v is None;return v
    def feat(self,f,slots):
        self.requests+=1
        if f[0]=='raw':return self.raw(slots[f[1]],f[2])
        return self.call(f[1],tuple(slots[i] for i in f[2]))
    def call(self,key,slots):
        if key not in self.bank or self.denied:return None
        t=self.bank[key];require(len(slots)==t['arity'] and len(set(slots))==len(slots),'call mapping')
        if (key,slots) in self.outputs:return self.outputs[key,slots]
        start=self.pos;p=t['program']
        if p['kind']=='tree':
            inst=p['instrument'];node=inst['program'];v=None
            while node[0]=='probe':
                val=self.raw(slots[0],inst['actions'].index(node[1]))
                if val is None:break
                node=node[2+val]
            if node[0]=='emit':v=node[1]
        else:v=self.eval(p,slots)
        original=v;sham=key in self.sham
        if sham and v is not None:v=0
        want={'tool':key,'slots':list(slots),'start':start,'end':self.pos,'original':original,'value':v,'sham':sham}
        require(self.cpos<len(self.r['calls']) and self.r['calls'][self.cpos]==want,'call lineage');self.cpos+=1;self.outputs[key,slots]=v;return v
    def eval(self,p,slots):
        if p['kind']=='raw_tree':
            q=p['tree']
            while q[0]=='probe':
                value=self.feat(q[1],slots)
                if value is None:return None
                q=q[2+value]
            require(q[0]=='emit','tree terminal');return q[1]
        require(p['kind']=='table','table');key=tuple(self.feat(f,slots) for f in p['features'])
        if None in key:return None
        return dict((tuple(x),v) for x,v in p['rows']).get(key)
    def finish(self):
        require(self.pos==len(self.r['receipts']) and self.cpos==len(self.r['calls']) and self.requests==self.r['feature_requests'],'unused or missing trace')


def best_table(data,flat):
    fs=[as_tuple(f) for f in data['features']];rows=data['rows'];best=None
    ids=[tuple(i for i,f in enumerate(fs) if f[0]=='raw')] if flat else [*combinations(range(len(fs)),1),*combinations(range(len(fs)),2)]
    for inds in ids:
        groups=defaultdict(set)
        for r in rows:groups[tuple(r['features'][i] for i in inds)].add(r['reference'])
        if any(None in k or len(v)!=1 for k,v in groups.items()):continue
        chosen=tuple(fs[i] for i in inds);rank=(len(inds),sum(f[0]=='call' for f in chosen),repr(chosen))
        p={'kind':'table','features':chosen,'rows':tuple((k,next(iter(groups[k]))) for k in sorted(groups))}
        if best is None or rank<best[0]:best=(rank,p)
    return None if best is None else best[1]


def best_tree(data):
    # Independent bitset optimizer. Missing values prohibit a split only at
    # nodes where that reading is not observed for every reachable row.
    fs=[as_tuple(f) for f in data['features']];rows=data['rows'];ids=[i for i,f in enumerate(fs) if f[0]=='raw'];allrows=(1<<len(rows))-1
    ones=sum(1<<i for i,r in enumerate(rows) if r['reference']==1)
    masks=[tuple(sum(1<<j for j,r in enumerate(rows) if r['features'][i]==v) for v in (0,1)) for i in ids]
    @lru_cache(None)
    def solve(mask,available):
        if not mask&ones:return (0,1,('emit',0))
        if not mask&~ones:return (0,1,('emit',1))
        best=None
        for i in range(len(ids)):
            if not available>>i&1:continue
            zero,one=(mask&m for m in masks[i])
            if not zero or not one or zero|one!=mask:continue
            a=solve(zero,available^(1<<i));b=solve(one,available^(1<<i))
            if a is None or b is None:continue
            r=(mask.bit_count()+a[0]+b[0],1+a[1]+b[1],('probe',fs[ids[i]],a[2],b[2]))
            if best is None or (r[0],r[1],repr(r[2]))<(best[0],best[1],repr(best[2])):best=r
        return best
    r=solve(allrows,(1<<len(ids))-1)
    return None if r is None else {'kind':'raw_tree','tree':r[2]}


def sum_score(rows):
    c=Counter({k:0 for k in ('correct','wrong','withheld','raw_attempts','feature_requests','calls')})
    for r in rows:
        v=r['value'];c['withheld' if v is None else 'correct' if v==r['reference'] else 'wrong']+=1
        c['raw_attempts']+=len(r['trace']['receipts']);c['feature_requests']+=r['trace']['feature_requests'];c['calls']+=len(r['trace']['calls'])
    return dict(c)


def audit_anchor(a,seed,seen,counts):
    rng=Random(seed);actions=tuple(f'p{rng.randrange(10**8):08d}' for _ in range(3));training=[]
    require(len(a['source'])==len(STATES),'anchor corpus')
    for i,(state,g) in enumerate(zip(STATES,a['source'])):
        require(len(g)==9,'anchor schedules');prefix={}
        for j,(path,r) in enumerate(zip(product(range(3),repeat=2),g)):
            ep=f'{seed}:anchor:source:{i}:{j}';require(ep not in seen,'anchor episode duplicate');seen.add(ep)
            hist,vs=trace(r,actions,'gated','native',state,ep,True);require(hist==path,'anchor path')
            for k,v in enumerate(vs,1):require(prefix.get(hist[:k],v)==v,'anchor prefix');prefix[hist[:k]]=v
            counts['anchor_receipts']+=len(r)
        training.append((prefix,state[0]))
    best=optimal(actions,training,'adaptive',None);l=a['learned'];require((as_tuple(l['program']),l['training_correct'],l['training_policy_probes'],l['syntax_nodes'])==best,'anchor synthesis');require(l['corpus_digest']==sha(a['source']),'anchor corpus identity')
    require(len(a['validation'])==8,'anchor validation count')
    for i,(state,rows) in enumerate(zip(reversed(STATES),a['validation'])):
        ep=f'{seed}:anchor:validation:{i}';require(ep not in seen,'anchor validation duplicate');seen.add(ep);trace(rows,actions,'gated','native',state,ep,True);require(read_program(l['program'],rows[:-1])['value']==state[0],'anchor validation result');counts['anchor_receipts']+=len(rows)
    t=a['tool'];ins=t['program']['instrument'];require(ins['source']==sha(a['source']) and ins['validation_digest']==sha(a['validation']) and ins['program']==l['program'] and ins['admitted'] is True and ins['actions']==list(actions) and ins['validation']=={'correct':8,'wrong':0,'withheld':0},'anchor seal')
    require(ins['identity']==sha({k:v for k,v in ins.items() if k!='identity'}),'anchor instrument hash')
    require(t['arity']==1 and t['source']==ins['source'] and t['validation']==ins['validation_digest'] and t['identity']==sha({k:v for k,v in t.items() if k!='identity'}),'anchor wrapper')
    counts['anchor_tools']+=1
    return t


def audit_acquisition(r,task,seed,tag,bank,seen,counts,*,sparse=False,sham=(),replayed=None,tree=False,flat=False,random_order=False):
    n=TASKS[task];cap=n*(2 if sparse else 3);slots=tuple(range(n))
    if replayed is not None:
        require(r['source'] is None and r['source_replay']==sha(replayed),'replay source binding');data=replayed;counts['replay_acquisitions']+=1
    else:
        data=r['source'];require(r['source_replay'] is None,'fresh source binding');fs=ports_for(n,bank);require(data['features']==json.loads(canonical(fs)),'feature inventory');order=state_order(task,seed);require(len(order)==len(data['rows']),'source cases')
        for i,(state,row) in enumerate(zip(order,data['rows'])):
            ep=f'{seed}:{tag}:source:{i}' if sparse else f'{seed}:{tag}:source:{task}:{i}'
            log=Logged(row['trace'],task,state,'native',bank,sham,ep,cap,seen,counts)
            calls=[f for f in fs if f[0]=='call'];raw=[f for f in fs if f[0]=='raw']
            if random_order:Random(seed+104729*i).shuffle(raw)
            actual={f:log.feat(f,slots) for f in calls+raw};require(row['features']==[actual[f] for f in fs] and row['reference']==label(task,state),'source features/reference');log.finish();counts['source_cases']+=1
    best=best_tree(data) if tree else best_table(data,flat);require(canonical(best)==canonical(r['program']),'selected program not optimal');counts['acquisitions']+=1
    def verify_cases(rows,profile,phase,p):
        order=state_order(task,seed+(177 if phase=='validation' else 359));order=order[:32] if profile!='native' else order
        require(len(rows)==len(order),'evaluation case inventory')
        for i,(state,row) in enumerate(zip(order,rows)):
            ep=f'{seed}:{tag}:{phase}:{profile}:{i}';log=Logged(row['trace'],task,state,profile,bank,sham,ep,cap,seen,counts)
            actual=log.eval(p,slots) if p is not None else None;require(row['value']==actual and row['reference']==label(task,state),'forecast or reference mismatch');log.finish();counts[phase+'_cases']+=1
        return sum_score(rows)
    val=verify_cases(r['validation'],'native','validation',r['program']);admitted=r['program'] is not None and val['correct']==len(r['validation']);require(r['admitted'] is admitted,'admission')
    if admitted and not sham:
        t=r['tool'];require(t['program']==r['program'] and t['arity']==n and t['source']==sha(data) and t['validation']==sha(r['validation']) and t['identity']==sha({k:v for k,v in t.items() if k!='identity'}),'acquired tool lineage')
    else:require(r['tool'] is None,'unadmitted tool')
    require(set(r['target'])==set(PROFILES),'target profiles');target={profile:verify_cases(r['target'][profile],profile,'target',r['program'] if admitted else None) for profile in PROFILES}
    s={'validation':val,'target':target,'source_raw_attempts':sum(len(z['trace']['receipts']) for z in data['rows']),'source_reference_reads':len(data['rows']),'validation_reference_reads':len(r['validation']),'source_feature_requests':sum(z['trace']['feature_requests'] for z in data['rows']),'source_tool_calls':sum(len(z['trace']['calls']) for z in data['rows'])}
    if sparse:s['missing_source_cells']=sum(x is None for row in data['rows'] for x in row['features'])
    require(s==r['summary'],'summary mismatch');require(all(type(v) is int and v>=0 for v in r['work'].values()),'work format')
    return r['tool']


def add_dict(dest,src):
    for k,v in src.items():dest[k]=dest.get(k,0)+v


def audit(data):
    sparse=data['protocol']=='m3-sparse-v1';require(sparse or data['protocol']=='m3-v2','protocol');require(1<=data['trials']<=8 and len(data['runs'])==data['trials'],'trial count');counts=Counter();seen=set();fork_summary={};opens={};acost=Counter();ocost=Counter()
    for seed,run in zip(range(73001,73001+data['trials']),data['runs']):
        require(seed==run['seed'],'seed');a=audit_anchor(run['anchor'],seed,seen,counts);bank={a['identity']:a};anchor=run['anchor'];acost.update(source_raw=sum(len(r)-1 for g in anchor['source'] for r in g),source_reference=sum(map(len,anchor['source'])),validation_raw=sum(len(r)-1 for r in anchor['validation']),validation_reference=len(anchor['validation']),search_nodes=anchor['learned']['work']['nodes'],prefix_reads=anchor['learned']['work']['prefix_reads'],label_reads=anchor['learned']['work']['label_reads'])
        if not sparse:
            remaining=list(TASKS);admissions={};require(1<=len(run['rounds'])<=3,'round cap');expected_stop=False
            for epoch,round_ in enumerate(run['rounds']):
                require(not expected_stop and round_['bank_before']==bank,'round bank');order=remaining.copy();Random(seed+epoch).shuffle(order);require(order==round_['order'] and set(order)==set(round_['attempts']),'open task availability');new={}
                for task in order:
                    r=round_['attempts'][task];t=audit_acquisition(r,task,seed,f'open:{epoch}:{task}',bank,seen,counts)
                    if t is not None:new[task]=t
                    s=r['summary'];ocost.update(attempts=1,source_raw=s['source_raw_attempts'],source_reference=s['source_reference_reads'],validation_raw=s['validation']['raw_attempts'],validation_reference=s['validation_reference_reads'],target_raw=sum(v['raw_attempts'] for v in s['target'].values()),candidates=r['work']['candidates'],row_checks=r['work']['row_checks'],source_feature_requests=s['source_feature_requests'],source_tool_calls=s['source_tool_calls'])
                for task,t in new.items():bank[t['identity']]=t;remaining.remove(task);admissions[task]=t['identity'];opens[task]=opens.get(task,0)+1
                expected_stop=not new or not remaining
            require(expected_stop or len(run['rounds'])==3,'early stop');require(admissions==run['acquired'],'open admission lineage')
        bank={a['identity']:a};key=a['identity']
        for step,task in enumerate(('pair','triple'),1):
            f=run['forks'][task];require(f is not None and f['prior_bank']==bank and f['tool_removed']==key,'fork identical prior');removed={k:t for k,t in bank.items() if k!=key};arms=f['arms'];require(set(arms)==set(SPARSE if sparse else FULL),'arm inventory');tag=('sparse:' if sparse else '')+f'fork{step}'
            for arm in SPARSE if sparse else FULL:
                r=arms[arm];use=bank;sham=();rep=None;tree=False;flat=False;random_order=False
                if arm in ('removed','derived_replay','evidence_replay'):use=removed
                if arm=='sham':sham=(key,)
                if arm in ('derived_replay','evidence_replay','raw_replay_tree','raw_evidence_replay'):rep=arms['intact']['source']
                if arm=='sham_raw_tree':rep=arms['sham']['source']
                if arm in ('raw_replay_tree','sham_raw_tree','raw_fixed_tree','raw_random_tree','raw_tree','raw_evidence_replay','raw_flat'):use={};tree=arm!='raw_flat';flat=arm=='raw_flat';random_order=arm=='raw_random_tree'
                audit_acquisition(r,task,seed,tag+':'+arm,use,seen,counts,sparse=sparse,sham=sham,replayed=rep,tree=tree,flat=flat,random_order=random_order)
                s=r['summary'];d=fork_summary.setdefault(task,{}).setdefault(arm,{'admitted':0,'source_raw_attempts':0,'source_reference_reads':0,'validation_reference_reads':0,'source_feature_requests':0,'source_tool_calls':0,'validation':{},'target':{}})
                d['admitted']+=r['admitted']
                for k in ('source_raw_attempts','source_reference_reads','validation_reference_reads','source_feature_requests','source_tool_calls'):d[k]+=s[k]
                if sparse:d['missing_source_cells']=d.get('missing_source_cells',0)+s['missing_source_cells'];add_dict(d.setdefault('work',{}),r['work'])
                else:add_dict(d,r['work'])
                add_dict(d['validation'],s['validation'])
                for profile,v in s['target'].items():add_dict(d['target'].setdefault(profile,{}),v)
            # Matched source raw evidence of sham/intact; code restoration is
            # compared after removing different episode identifiers.
            def observed(r):return [[(x['slot'],x['port'],x['value']) for x in z['trace']['receipts']] for z in r['source']['rows']]
            require(observed(arms['intact'])==observed(arms['restored'])==observed(arms['sham']),'sham/restored raw work')
            require(arms['intact']['program']==arms['restored']['program'],'restored program mismatch')
            b=arms['intact']['tool'];require(b is not None,'expected intact acquisition');bank[b['identity']]=b;key=b['identity']
    expected=fork_summary if sparse else {'forks':fork_summary,'open_admissions':opens,'anchor_cost':dict(acost),'open_cost':dict(ocost)}
    require(expected==data['summary'],'aggregate summary mismatch')
    return dict(counts)


def main():
    p=argparse.ArgumentParser();p.add_argument('artifact',type=Path);p.add_argument('--replay',action='store_true');a=p.parse_args();raw=gzip.decompress(a.artifact.read_bytes());data=json.loads(raw);require(canonical(data)==raw,'canonical input');counts=audit(data);print(json.dumps(counts,sort_keys=True));print('Independent M3 audit passed. canonical digest',sha(data),flush=True)
    if a.replay:
        n=data['trials'];sparse=data['protocol']=='m3-sparse-v1';del data
        if sparse:from ix_zero.cumulative_sparse_v10_experiment import campaign
        else:from ix_zero.cumulative_v10_experiment import campaign
        require(canonical(campaign(n))==raw,'fresh replay mismatch');print('Fresh canonical replay byte-identical.',flush=True)

if __name__=='__main__':main()

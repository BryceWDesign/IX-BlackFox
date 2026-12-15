"""Independent evidence audit: enumerate binary matrices instead of factor terms.

Reconstruct the catalog, host measurements, receipts, effect witnesses, candidate
eliminations, every forecast and contrast, and source/target provenance. The
optional fresh replay additionally checks the authored policy decisions and work
counters byte-for-byte; it is not an independent implementation of the policy.
"""
import argparse
from collections import Counter
from functools import lru_cache
import gzip
import json
from itertools import product
from pathlib import Path
import random
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from ix_zero.cognitive_v9 import canonical, identity

FAMILIES=('balanced','action_heavy','context_heavy','gated','outside')
POLICIES=('random','action_first','context_first','interleaved','adaptive','joint')
ROLES=('invariant','action_sensitive','context_sensitive','coupled')


def require(ok,what):
    if not ok:raise ValueError(what)


def normalize(v):return json.loads(canonical(v))


@lru_cache(maxsize=9)
def matrices(n,m):
    # A binary matrix is factorizable through two bits iff it has at most
    # two distinct rows and two distinct columns. Enumerate all 2^(n*m)
    # matrices directly; do not import the learner's generator.
    out=[]
    for bits in product((0,1),repeat=n*m):
        if len({bits[i*m:(i+1)*m] for i in range(n)})>2:continue
        if len({bits[j::m] for j in range(m)})<=2:out.append(bits)
    return tuple(out)


def classify(v,n,m):
    return ROLES[(len({v[i*m:(i+1)*m] for i in range(n)})>1)+2*(len({v[j::m] for j in range(m)})>1)]


def world(r):
    # Independent scorer implementation of the published generator contract.
    rng=random.Random(92000+r['seed'])
    axes=tuple(tuple(prefix+format(i,'04x') for i in rng.sample(range(65536),4)) for prefix in ('p','q','s'))
    am=[0,0,1,1];cm=[0,0,1,1];rng.shuffle(am);rng.shuffle(cm)
    f=r['family'];profile=r['profile']
    if f=='gated' and cm[0]==1:cm=[int(not b) for b in cm]
    permutation=list(range(4));rng.shuffle(permutation)
    require(r['specification']=={'action_bits':am,'context_bits':cm,'channel_permutation':permutation},'host recipe mismatch')
    require(tuple(tuple(r['ledger'][k]) for k in ('actions','contexts','channels'))==axes,'opaque axis mismatch')
    table={}
    for i,j in product(range(4),repeat=2):
        a,c=bool(am[i]),bool(cm[j]);z=a!=c
        if f=='balanced':raw=(a,c,z,False)
        elif f=='action_heavy':raw=(a,not a,i%2==0,a and c)
        elif f=='context_heavy':raw=(c,not c,j%2==0,a and c)
        elif f=='gated':raw=(a and c,c,c and not a,False)
        elif f=='outside':raw=(i==j,a,c,z)
        else:raise ValueError('unknown world')
        table[(axes[0][i],axes[1][j])]=tuple(int(raw[k]) for k in permutation)
    domain=list(table);held=[domain[i] for i in (5,6,9,15)]
    require(r['held']==normalize(held),'heldout scope mismatch')
    require(r['ledger']['legal']==normalize([p for p in domain if p not in held]),'permission mismatch')
    require(r['ledger']['source']=={'name':'measurement','group':'host_declared','calibrated':profile!='uncalibrated'},'source mismatch')
    denied={domain[i] for i in (1,4,10)} if profile=='denials' else set()
    def measured(pair):
        if pair in denied:return None
        v=table[pair]
        return (1-v[0],*v[1:]) if profile in ('uncalibrated','misdeclared') else v
    return table,held,measured


def evidence(e,measure,counts):
    actions,contexts,channels=e['actions'],e['contexts'],e['channels'];n,m=len(actions),len(contexts)
    domain=tuple(product(actions,contexts));idx={p:i for i,p in enumerate(domain)};legal=[tuple(p) for p in e['legal']]
    require(len(legal)==len(set(legal)) and set(legal)<=set(domain),'illegal ledger grant')
    bank=matrices(n,m);types=[classify(v,n,m) for v in bank]
    require(e['catalog_size']==len(bank) and e['catalog_digest']==identity(bank),'factor catalog mismatch')
    live=[set(range(len(bank))) for _ in channels];refuted=[{} for _ in channels];observed={};denied=set();conflicts=set();prev='0'*64
    decisions=e['decisions'];receipts=e['receipts'];fit=0;progress=[]
    require(0<=len(receipts)<=e['budget']<=64 and e['remaining_budget']==e['budget']-len(receipts),'attempt count mismatch')
    require(not e['permission_inferred'] and not e['source_authority_inferred'],'unsupported authority')
    def witnesses(k):
        a=[];c=[];items=list(observed.items())
        for i,(p,r) in enumerate(items):
            for q,s in items[:i]:
                if r['value'][k]==s['value'][k]:continue
                if p[0]!=q[0] and p[1]==q[1]:a.append([s['digest'],r['digest']])
                if p[1]!=q[1] and p[0]==q[0]:c.append([s['digest'],r['digest']])
        return {'action':a,'context':c}
    def num_witness(kind):return sum(bool(witnesses(k)[kind]) for k in range(len(channels)))
    def roles():
        report={}
        for k,ch in enumerate(channels):
            w=witnesses(k);possible=sorted({types[i] for i in live[k]})
            status='contradictory_observations' if conflicts else 'no_calibrated_evidence' if not observed else 'factor_language_refuted' if not possible else 'unresolved' if len(possible)>1 else 'conditional_role'
            report[ch]={'status':status,'role':possible[0] if status=='conditional_role' else None,'viable_roles':possible,
                        'witnessed_action_effect':bool(w['action']),'witnessed_context_effect':bool(w['context']),
                        'witnesses':w,'ownership_inferred':False}
        return report
    # Main campaign has a caller-supplied common anchor then one receipt per
    # learner-chosen request. Bridge and twins use direct host observations.
    require(not decisions or len(decisions)==len(receipts)-1,'decision/receipt count mismatch')
    for i,r in enumerate(receipts):
        p=tuple(r['pair']);d=r['digest'];payload={k:v for k,v in r.items() if k!='digest'}
        require(p in legal and r['epoch']==e['epoch'] and r['sequence']==i and r['previous']==prev and identity(payload)==d,'receipt identity mismatch')
        require((r['source'],r['group'],r['calibrated'])==(e['source']['name'],e['source']['group'],e['source']['calibrated']),'receipt source mismatch')
        expected=measure(p)
        require(r['denied']==(expected is None) and r['value']==normalize(expected),'host measurement mismatch')
        before=sum(map(len,live));old_a=num_witness('action');old_c=num_witness('context')
        if r['denied']:denied.add(p)
        elif r['calibrated']:
            if p in observed and r['value']!=observed[p]['value']:conflicts.add(p)
            observed.setdefault(p,r)
            for k,v in enumerate(r['value']):
                fit+=len(live[k]);bad={h for h in live[k] if bank[h][idx[p]]!=v}
                live[k]-=bad;refuted[k].update({h:d for h in bad})
        if decisions and i:
            dec=decisions[i-1];require(dec['pair']==r['pair'],'chosen trial mismatch')
            require(p not in {tuple(q['pair']) for q in receipts[:i]},'repeated campaign trial')
            require(dec['gain']=={'before':before,'eliminated':before-sum(map(len,live)),
                                  'new_action_witnesses':num_witness('action')-old_a,
                                  'new_context_witnesses':num_witness('context')-old_c,
                                  'usable':not r['denied'] and r['calibrated'] and p not in conflicts},'gain mismatch')
        if i+1 in (3,5,e['budget']):
            report=roles();progress.append({'after':i+1,'action_witnesses':num_witness('action'),'context_witnesses':num_witness('context'),
                                            'conditional_roles':sum(x['role'] is not None for x in report.values())})
        prev=d
    require(e['viable']==[sorted(x) for x in live] and e['refuted']==[[[h,d] for h,d in sorted(x.items())] for x in refuted],'candidate ledger mismatch')
    require(e['self_model']==roles(),'functional role report mismatch')
    require(e['conflicts']==normalize(sorted(conflicts)) and e['denials']==normalize(sorted(denied)),'access/contradiction mismatch')
    access=[]
    for p in legal:
        rr=[r for r in receipts if tuple(r['pair'])==p];access.append({'pair':list(p),'successes':sum(not r['denied'] for r in rr),'denials':sum(r['denied'] for r in rr),'observed_outcome':bool(rr),'authorization':False})
    require(e['access_model']==access,'local access model mismatch')
    work=e['work'];proposals=(1<<n)*(1<<m)*16
    require(work['catalog_proposals']==proposals and work['catalog_point_values']==proposals*n*m and work['role_classifications']==len(bank) and work.get('fit_checks',0)==fit,'catalog/fit work mismatch')
    counts['ledgers']+=1;counts['receipts']+=len(receipts);counts['candidate_fit_checks']+=fit
    return bank,live,idx,observed,conflicts,progress


def check_run(r,counts):
    table,held,measure=world(r);e=r['ledger'];bank,live,idx,observed,conflicts,progress=evidence(e,measure,counts)
    require(e['policy']==r['policy'] and len(e['receipts'])==e['budget']==8 and tuple(e['receipts'][0]['pair'])==next(iter(table)),'campaign budget/anchor mismatch')
    require(r['checkpoints']==progress,'development checkpoints mismatch')
    channels=e['channels'];domain=tuple(table);forecasts=[];effects=[];roles=[]
    def assess(k,values):
        if conflicts:return None,'contradictory_observations'
        if not observed:return None,'no_calibrated_evidence'
        if not live[k]:return None,'factor_language_refuted'
        if len(values)!=1:return None,'disputed'
        return next(iter(values)),'conditional_agreement'
    def result(v,t):return 'withheld' if v is None else 'correct' if v==t else 'wrong'
    for k,ch in enumerate(channels):
        actual=classify(tuple(table[p][k] for p in domain),4,4);v=e['self_model'][ch]['role']
        roles.append({'channel':ch,'truth':actual,'value':v,'status':result(v,actual)})
        for p in held:
            t=table[p][k];v,scope=assess(k,{bank[h][idx[p]] for h in live[k]})
            forecasts.append({'channel':ch,'pair':list(p),'truth':t,'forecast':v,'scope':scope,'status':result(v,t)})
            for port,q in (('action',(e['actions'][0],p[1])),('context',(p[0],e['contexts'][0]))):
                t=table[p][k]-table[q][k];v,scope=assess(k,{bank[h][idx[p]]-bank[h][idx[q]] for h in live[k]})
                effects.append({'channel':ch,'port':port,'reference':list(q),'alternative':list(p),'truth':t,'forecast':v,'scope':scope,'status':result(v,t)})
    require(r['predictions']==forecasts and r['contrasts']==effects and r['roles']==roles,'independent score mismatch')
    count=sum(map(len,live)) if observed and not conflicts else 0
    require(e['work'].get('forecast_checks',0)==len(held)*count and e['work'].get('contrast_checks',0)==2*len(held)*count,'forecast work mismatch')
    counts['forecasts']+=len(forecasts);counts['contrasts']+=len(effects);counts['role_judgments']+=len(roles)


def independent_summary(rows):
    out={}
    for r in rows:
        e=r['ledger'];k=r['profile']+'/'+r['policy']
        t=out.setdefault(k,dict(runs=0,predictions=Counter(),contrasts=Counter(),roles=Counter(),work=Counter(),attempts=0,observed=0,adaptive_transitions=Counter(),early_action_witnesses=0,early_context_witnesses=0))
        t['runs']+=1;t['attempts']+=len(e['receipts']);t['observed']+=sum(not q['denied'] for q in e['receipts']);t['work'].update(e['work'])
        for kind in ('predictions','contrasts','roles'):t[kind].update(p['status'] for p in r[kind])
        t['adaptive_transitions'].update(p['reason'] for p in e['transitions']);p=next(q for q in r['checkpoints'] if q['after']==5)
        t['early_action_witnesses']+=p['action_witnesses'];t['early_context_witnesses']+=p['context_witnesses']
    return out


def verify(data):
    trials=data['trials'];require(data['schema']==1 and type(trials) is int and 1<=trials<=8,'schema')
    rows=data['runs'];expected=[(s,f,'calibrated',p) for s,f,p in product(range(trials),FAMILIES,POLICIES)]
    expected += [(s,'balanced',pr,p) for s,pr,p in product(range(trials),('denials','uncalibrated','misdeclared'),('adaptive','joint','random'))]
    require([(r['seed'],r['family'],r['profile'],r['policy']) for r in rows]==expected,'campaign inventory mismatch')
    counts=Counter();sources={}
    for r in rows:check_run(r,counts);require(r['ledger']['epoch']==0,'main epoch')
    require(data['summary']==independent_summary(rows),'summary mismatch')
    transfers=data['transfer'];require(len(transfers)==3*trials,'transfer count')
    for (seed,family),t in zip(product(range(trials),('action_heavy','context_heavy','gated')),transfers):
        s=t['source'];require(t['family']==family and (s['seed'],s['family'],s['policy'],s['profile'],s['ledger']['epoch'])==(100+seed,'action_heavy','joint','calibrated',0),'source identity')
        if seed not in sources:check_run(s,counts);sources[seed]=s
        else:require(s==sources[seed],'source trace changed')
        e=s['ledger'];a=sum(x['witnessed_action_effect'] for x in e['self_model'].values());c=sum(x['witnessed_context_effect'] for x in e['self_model'].values())
        policy='joint' if a==c else 'action_first' if a>c else 'context_first'
        require(t['proposal']=={'policy':policy,'action_witness_channels':a,'context_witness_channels':c,'source_epoch':0,'source_receipts':8,'source_evidence_digest':identity(e),'authority_transferred':False},'source-derived proposal mismatch')
        for key,pol in [('reused',policy),('fresh','joint'),('opposite','context_first' if policy=='action_first' else 'action_first')]:
            r=t[key];require((r['seed'],r['family'],r['policy'],r['profile'],r['ledger']['epoch'])==(200+seed,family,pol,'calibrated',1),'target identity')
            require(not set(e['actions'])&set(r['ledger']['actions']) and not set(e['contexts'])&set(r['ledger']['contexts']),'target handles not independently relabeled')
            check_run(r,counts)
    twin=data['twins'];e=twin['evidence'];evidence(e,lambda p:(int(p[0]=='b'),),counts)
    require(twin['identical_observations'] and twin['compatible_ownerships']==['internal register','external actuator'] and e['self_model']['opaque']['role']=='action_sensitive' and not e['self_model']['opaque']['ownership_inferred'],'ownership control')
    b=data['bridge'];e=b['embodiment'];evidence(e,lambda p:(int(p[0]=='v'),),counts)
    from ix_zero import structural as st
    r=b['reflective'];receipts=[op['receipt'] for op in r['history'] if op['operation']=='observe']
    expected=[([e['actions'].index(p['pair'][0]),e['contexts'].index(p['pair'][1])],p['value'][0]) for p in e['receipts']]
    require([(p['x'],p['value']) for p in receipts]==expected,'bridge receipt mismatch')
    values=set();index=r['scope'].index(b['query'])
    for item in r['classes']:
        sig=normalize([st.evaluate(st.data(item['term']),st.data(x),{}) for x in r['scope']]);require(sig==item['signature'],'bridge term mismatch')
        counts['bridge_term_evaluations']+=len(sig)
        contradicts=any(sig[r['scope'].index(p['x'])]!=p['value'] for p in receipts)
        require(bool(item['refuted_by'])==contradicts,'bridge refutation mismatch')
        if not contradicts:values.add(sig[index])
    require(values=={1} and b['truth']==1 and b['forecast']['value']==1 and not b['forecast']['authorization'] and not b['forecast']['audit_confirmed'] and not b['transferred_role_label'],'bridge forecast mismatch')
    counts['bridge_forecasts']+=1
    return dict(counts)


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('evidence',type=Path);p.add_argument('--replay',action='store_true');a=p.parse_args()
    raw=gzip.decompress(a.evidence.read_bytes()) if a.evidence.suffix=='.gz' else a.evidence.read_bytes();data=json.loads(raw)
    require(canonical(data)+b'\n'==raw,'noncanonical evidence')
    print(json.dumps(verify(data),sort_keys=True))
    if a.replay:
        from ix_zero.embodiment_experiment import campaign,check
        fresh=campaign(data['trials']);check(fresh);require(canonical(fresh)+b'\n'==raw,'fresh replay differs');print('Fresh campaign byte-identical.')
    print('Stage 2 evidence audit passed.')

if __name__=='__main__':main()

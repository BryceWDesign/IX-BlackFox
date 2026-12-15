"""Recompute Stage 1 terms, evidence custody, refutations and forecast outcomes.

This verifier is separate from the learner. It checks the archived generated
classes; it does not prove the search is complete beyond its defined grammar.
Use --replay to additionally rerun the deterministic campaign byte-for-byte.
"""
import argparse
from collections import Counter
import gzip
import json
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from ix_zero import structural as st
from ix_zero.cognitive_v9 import canonical, identity


def require(ok,message):
    if not ok:raise ValueError(message)


def oracle(family,x):
    # Independently stated host rules, not learner output.
    if family=='tail_distinct':return len(dict.fromkeys(x[1:]))
    if family=='absolute_gap':return max(x[0],x[-1])-min(x[0],x[-1])
    if family=='length':return sum(1 for _ in x)
    if family=='outside':return 'unknown-symbol'
    if family=='twice':return x+x
    if family=='shift':return 1+x
    if family=='misdeclared':return x
    raise ValueError('unknown family')


def verify(data):
    require(data['schema']==1 and type(data['trials']) is int and 1<=data['trials']<=4,'invalid schema')
    groups={};metrics=Counter();identities=set()
    matched={}
    for run in data['runs']:
        family,mode,profile=run['family'],run['mode'],run['profile']
        key=(run['seed'],family,mode,profile);require(key not in identities,'duplicate run');identities.add(key)
        l=run['ledger'];r=run['report'];require(r==l['report'],'report mismatch')
        old=mode=='prior_v9';pool=tuple(st.data(x) for x in run['pool']);require(pool==tuple(st.data(x) for x in l['pool' if old else 'scope']),'scope mismatch')
        probes={st.data(x) for x in l['probe_pool' if old else 'probes']};ix={x:i for i,x in enumerate(pool)}
        sources={s['name']:s for s in l['sources']}
        queries=tuple(st.data(x) for x in run['queries']);require(not set(queries)&probes,'heldout labels accessible')
        receipts=l['receipts'] if old else [e['receipt'] for e in l['history'] if e['operation']=='observe']
        require(r['receipts']==len(receipts),'receipt count')
        prev='0'*64;observed={};all_receipts={};measurements=[]
        for i,rr in enumerate(receipts):
            content={k:v for k,v in rr.items() if k!='digest'}
            require(rr['sequence']==i and rr['previous']==prev and identity(content)==rr['digest'],'receipt chain')
            prev=rr['digest'];all_receipts[prev]=rr
            x=st.data(rr['x']);s=sources[rr['source']];require(x in probes and rr['group']==s['group'] and rr['calibrated']==s['calibrated'],'source/permission mismatch')
            if rr['status']=='denied':require(rr['value'] is None,'denied label');continue
            y=oracle(family,x)+(1 if family=='misdeclared' else 0) if family=='misdeclared' else oracle(family,x)
            require(st.data(rr['value'])==y,'host observation mismatch')
            measurements.append((x,y))
            if rr['calibrated']:observed[x]=y
        if mode in ('prior_v9','shallow','deep'):
            mk=(run['seed'],family);prev_measure=matched.setdefault(mk,measurements);require(prev_measure==measurements,'unmatched observations')
            require(len(receipts)==len(run['train'])+len(run['audit']),'observation count')
        if old:
            models=[(k,st.data(t),None,l['refutations'].get(k)) for k,t in l['models']]
        else:
            models=[(identity(m['signature']),st.data(m['term']),tuple(st.data(v) for v in m['signature']),m['refuted_by']) for m in l['classes']]
            require(r['classes']==len(models) and r['aliases']==sum(m['aliases'] for m in l['classes']),'class accounting')
        surviving=[];seen=set();refuted=0;full_signatures=[]
        for k,t,recorded,ref in models:
            sig=tuple(st.evaluate(t,x,{}) for x in pool)
            require(None not in sig,'non-total term');full_signatures.append(sig)
            if old:require(identity(t)==k,'term digest')
            else:require(recorded==sig and sig not in seen,'semantic signature');seen.add(sig)
            incompatible=any(sig[ix[x]]!=y for x,y in observed.items())
            require(incompatible==(ref is not None),'refutation completeness')
            if ref is not None:
                e=all_receipts[ref];require(e['calibrated'] and e['status']=='observed' and sig[ix[st.data(e['x'])]]!=st.data(e['value']),'refutation witness');refuted+=1
            else:surviving.append((k,sig))
            metrics['term_input_evaluations']+=len(pool)
        require(r['refuted']==refuted and r['viable']==len(surviving),'viability count')
        if old:require(set(l['viable'])=={k for k,_ in surviving},'old viability identities')
        # The campaign does not expand after freezing. Reconstruct the bank at
        # commitment from pre-audit receipts, independently of final filtering.
        freeze_events=[];before_count=0
        if old:
            for event in l['events']:
                if event[0]=='receipt':before_count+=1
                elif event[0]=='freeze':freeze_events.append((before_count,event[1]))
        else:
            for event in l['history']:
                if event['operation']=='observe':before_count+=1
                elif event['operation']=='freeze':freeze_events.append((before_count,event['inputs']))
        require(len(freeze_events)<=1,'unexpected multiple freezes in campaign')
        confirmed=False
        if freeze_events:
            start,inputs=freeze_events[0];inputs={st.data(x) for x in inputs}
            prior=receipts[:start];later=receipts[start:];require(not inputs&{st.data(e['x']) for e in prior},'audit not fresh')
            bank=[sig for sig in full_signatures if all(sig[ix[st.data(e['x'])]]==st.data(e['value']) for e in prior if e['calibrated'] and e['status']=='observed')]
            require(bool(bank),'empty frozen bank')
            require(all(len({sig[ix[x]] for sig in bank})==1 for x in inputs),'audit not precommitted')
            confirmed=bool(later) and {st.data(e['x']) for e in later}==inputs and all(e['phase']=='audit' and e['calibrated'] and e['status']=='observed' and {sig[ix[st.data(e['x'])]] for sig in bank}=={st.data(e['value'])} for e in later)
        require(r['audit_confirmed']==confirmed,'audit status mismatch')
        complete=r['complete_catalog'] if old else not r['truncated'] and r['level']==r['depth']
        require(tuple(st.data(p['x']) for p in run['predictions'])==queries,'forecast scope mismatch')
        count=groups.setdefault(mode+'/'+profile,Counter());count['runs']+=1
        for p,x in zip(run['predictions'],queries):
            values={sig[ix[x]] for _,sig in surviving}
            predicted=next(iter(values)) if complete and observed and len(values)==1 else None
            require(p['forecast']==predicted,'forecast recomputation mismatch')
            actual=oracle(family,x);status='withheld' if predicted is None else 'correct' if predicted==actual else 'wrong'
            require(p['truth']==actual and p['status']==status,'forecast scoring mismatch')
            count[status]+=1;metrics['forecasts']+=1
        metrics['receipts']+=len(receipts);metrics['classes_or_terms']+=len(models);metrics['runs']+=1
    require(dict(groups)==data['totals'],'aggregate mismatch')
    require(metrics['runs']==16*data['trials']+2,'campaign count')
    return dict(metrics)


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('evidence',type=Path);p.add_argument('--replay',action='store_true');a=p.parse_args()
    raw=a.evidence.read_bytes();raw=gzip.decompress(raw) if a.evidence.suffix=='.gz' else raw
    data=json.loads(raw);metrics=verify(data)
    if a.replay:
        from ix_zero.reflective_experiment import campaign,check
        replay=campaign(data['trials']);check(replay)
        require(canonical(replay)+b'\n'==raw,'fresh replay mismatch')
        metrics['fresh_replay']='byte-identical'
    print(json.dumps(metrics,sort_keys=True))
if __name__=='__main__':main()

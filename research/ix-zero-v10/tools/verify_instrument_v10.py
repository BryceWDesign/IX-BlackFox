"""Independent finite audit of M2 raw traces and selected procedures.

This implementation uses direct history equations and enumerates every
full two-level action tree (27), then evaluates optimal early stops. It
never imports the learning algorithm or host simulator during the audit.
Optional replay imports the original campaign only after the audit passes.
"""
import argparse
from collections import Counter
import gzip
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
from random import Random
import sys

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
FAMILIES=('gated','unlock','parity','direct','blind','gated_bias')
CALIBRATIONS=('complete','sparse')
PROFILES=('native','permuted','shifted','blind','denied')
ARMS=('adaptive','fixed','random_schedule','one_probe','memory_only')
STATES=tuple(product((0,1),repeat=3))

def require(b,msg):
    if not b:raise ValueError(msg)
def canonical(x):return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def sha(x):return sha256(canonical(x)).hexdigest()
def as_tuple(x):return tuple(as_tuple(v) for v in x) if isinstance(x,list) else x


def host_value(f,profile,state,history):
    x,s,t=state;i=history[-1]
    if profile=='denied' and i==0:return None
    h=[(1,0,2)[a] for a in history] if profile=='permuted' else history
    i=h[-1]
    if f=='blind' or profile=='blind':return [s,t,s^t][i]
    if f in ('gated','gated_bias'):
        return s if i==0 else x if (i==s+1)!=(profile=='shifted') else t
    if f=='unlock':
        trigger=2 if profile=='shifted' else 0
        return s if i==trigger else x if i==1 and trigger in h[:-1] else t
    if f=='parity':return [s,x^s^int(profile=='shifted'),t][i]
    if f=='direct':return [x^int(profile=='shifted'),s,t][i]
    raise ValueError('family')


def trace(rows,actions,f,profile,state,episode,ref=False):
    previous='0'*64;history=[];vals=[];denied=False
    require(len(rows)<=2+int(ref),'receipt cap')
    for i,r in enumerate(rows):
        obj={k:v for k,v in r.items() if k!='digest'}
        require(set(r)=={'episode','seq','source','action','value','denied','previous','digest'},'receipt keys')
        require(r['episode']==episode and type(r['seq']) is int and r['seq']==i and r['previous']==previous and r['digest']==sha(obj),'receipt identity')
        previous=r['digest'];require(type(r['denied']) is bool and r['denied']==(r['value'] is None),'denial')
        require(r['value'] is None or type(r['value']) is int and r['value'] in (0,1),'binary reading')
        if ref and i==len(rows)-1:
            require(r['source']=='reference' and r['action']=='reference' and r['value']==state[0]^int(f=='gated_bias'),'reference')
        else:
            require(not denied and r['source']=='action' and r['action'] in actions and len(history)<2,'authorized probe')
            history.append(actions.index(r['action']));want=host_value(f,profile,state,history)
            require(r['value']==want,'host reading');denied=want is None;vals.append(want)
    if ref:require(bool(rows) and rows[-1]['source']=='reference','missing reference')
    return tuple(history),tuple(vals)


def read_program(p,rows,admitted=True):
    if not admitted:
        require(not rows,'unadmitted action');return {'value':None,'status':'not_admitted','authorization':False}
    pos=0
    while p[0]=='probe':
        require(pos<len(rows) and rows[pos]['action']==p[1],'program action')
        v=rows[pos]['value'];pos+=1
        if v is None:
            require(pos==len(rows),'denied trailing');return {'value':None,'status':'denied','authorization':False}
        p=p[2+v]
    require(p[0]=='emit' and pos==len(rows),'program terminal')
    return {'value':p[1],'status':'withheld' if p[1] is None else 'conditional_proposal','authorization':False}


def optimal(actions,training,arm,schedule):
    """Brute force over fixed complete tree shapes; prune from leaves upward.

    training is (recorded history→reading, reference) for each cohort.
    No truth labels or evaluator states enter optimization.
    """
    def leaf(indices):
        labels={training[i][1] for i in indices};v=next(iter(labels)) if len(labels)==1 else None
        return (('emit',v),len(indices) if v is not None else 0,0,1)
    def key(z):return (-z[1],z[2],z[3],repr(z[0]))
    def eval_shape(shape,ids,history):
        stop=leaf(ids)
        if shape is None or stop[1]==len(ids):return stop
        a,l,r=shape;h=history+(a,)
        parts=[[i for i in ids if training[i][0][h]==v] for v in (0,1)]
        left=eval_shape(l,parts[0],h);right=eval_shape(r,parts[1],h)
        p=(('probe',actions[a],left[0],right[0]),left[1]+right[1],len(ids)+left[2]+right[2],1+left[3]+right[3])
        return min(stop,p,key=key)
    if arm=='adaptive':shapes=[(a,(b,None,None),(c,None,None)) for a,b,c in product(range(3),repeat=3)]
    elif arm=='fixed':shapes=[(a,(b,None,None),(b,None,None)) for a,b in product(range(3),repeat=2)]
    elif arm=='random_schedule':
        a,b=map(actions.index,schedule);shapes=[(a,(b,None,None),(b,None,None))]
    elif arm=='one_probe':shapes=[(a,None,None) for a in range(3)]
    else:shapes=[None]
    return min((eval_shape(s,list(range(len(training))),()) for s in shapes),key=key)


def blank():return {'correct':0,'wrong':0,'withheld':0,'probes':0,'denied':0}
def score(row,value,expected,receipts):
    row['withheld' if value is None else 'correct' if value==expected else 'wrong']+=1
    row['probes']+=len(receipts);row['denied']+=sum(r['denied'] for r in receipts)


def audit(data):
    n=data['protocol']['trials'];require(type(n) is int and 1<=n<=32,'trials')
    require(data['protocol']['name']=='v10-m2-binary-interventions-v1' and data['protocol']['depth']==2,'protocol')
    require(data['protocol']['families']==list(FAMILIES) and data['protocol']['calibrations']==list(CALIBRATIONS) and data['protocol']['profiles']==list(PROFILES) and data['protocol']['arms']==list(ARMS),'protocol inventory')
    summary={c:{f:{p:{a:blank() for a in ARMS} for p in PROFILES} for f in FAMILIES} for c in CALIBRATIONS}
    work={c:{a:Counter() for a in ARMS} for c in CALIBRATIONS};counts=Counter();seen=set()
    order_runs=list(product(range(61001,61001+n),CALIBRATIONS,FAMILIES))
    require(len(data['runs'])==len(order_runs),'run inventory')
    for run,(seed,cal,f) in zip(data['runs'],order_runs):
        require((run['seed'],run['calibration'],run['family'])==(seed,cal,f),'run order')
        rng=Random(seed);actions=tuple(f'p{rng.randrange(10**8):08d}' for _ in range(3));require(tuple(run['actions'])==actions,'action ids')
        base=f'{seed}:{cal}:{f}';order=list(STATES);Random(seed+733).shuffle(order)
        train=STATES if cal=='complete' else tuple(order[:6]);valid=tuple(reversed(STATES)) if cal=='complete' else tuple(order[6:])
        require(len(run['source'])==len(train),'source count');training=[]
        for j,(state,cohort) in enumerate(zip(train,run['source'])):
            require(len(cohort)==9,'schedule count');prefixes={};refs=set()
            for k,(path,rows) in enumerate(zip(product(range(3),repeat=2),cohort)):
                ep=f'{base}:source:{j}:{k}';require(ep not in seen,'duplicate episode');seen.add(ep)
                h,v=trace(rows,actions,f,'native',state,ep,True);require(h==path and None not in v,'source path')
                for i,r in enumerate(v,1):
                    require(h[:i] not in prefixes or prefixes[h[:i]]==r,'prefix mismatch');prefixes[h[:i]]=r
                refs.add(rows[-1]['value']);counts['source_receipts']+=len(rows);counts['source_episodes']+=1
            require(len(refs)==1,'reference conflict');training.append((prefixes,next(iter(refs))))
        counts['source_corpora']+=1;require(set(run['arms'])==set(ARMS),'arms')
        rng=Random(seed+991);schedule=tuple(rng.choice(actions) for _ in range(2))
        source_digest=sha(run['source'])
        for arm in ARMS:
            row=run['arms'][arm];learned=row['learned'];tool=row['tool'];p=as_tuple(learned['program'])
            best=optimal(actions,training,arm,schedule)
            require((p,learned['training_correct'],learned['training_policy_probes'],learned['syntax_nodes'])==best,'suboptimal source program')
            require(learned['training_wrong']==0 and learned['training_withheld']==len(train)-best[1] and learned['corpus_digest']==source_digest,'source summary')
            require(learned['mode']=={'adaptive':'adaptive','fixed':'fixed','random_schedule':'schedule','one_probe':'one_probe','memory_only':'passive'}[arm],'learner mode')
            require(as_tuple(learned['schedule'])==(schedule if arm=='random_schedule' else None),'random schedule')
            w=work[cal][arm];w['source_action_receipts']+=len(train)*18;w['source_reference_receipts']+=len(train)*9
            require(set(learned['work'])=={'nodes','label_reads','prefix_reads','alternatives'} and all(type(v) is int and v>=0 for v in learned['work'].values()),'work format')
            # These search counters are separately replayed by --replay. The
            # independent optimizer above intentionally uses a different algorithm.
            for k,v in learned['work'].items():w['search_nodes' if k=='nodes' else k]+=v
            require(len(row['validation'])==len(valid),'validation size');vcounts={'correct':0,'wrong':0,'withheld':0}
            for j,(state,rows) in enumerate(zip(valid,row['validation'])):
                ep=f'{base}:{arm}:validation:{j}';require(ep not in seen,'duplicate validation');seen.add(ep)
                trace(rows,actions,f,'native',state,ep,True);out=read_program(p,rows[:-1]);value=out['value'];expected=rows[-1]['value']
                vcounts['withheld' if value is None else 'correct' if value==expected else 'wrong']+=1
                w['validation_action_receipts']+=len(rows)-1;w['validation_reference_receipts']+=1;counts['validation_receipts']+=len(rows);counts['validation_episodes']+=1
            admitted=vcounts['wrong']==0 and vcounts['correct']>0
            obj={'program':learned['program'],'actions':list(actions),'depth':2,'source':source_digest,'validation_digest':sha(row['validation']),'validation':vcounts,'admitted':admitted}
            require(tool==dict(obj,identity=sha(obj)),'sealed tool');w['admitted_tools']+=int(admitted);counts['tools']+=1
            order=list(STATES);Random(seed+177).shuffle(order);require(set(row['targets'])==set(PROFILES),'target profiles')
            for profile in PROFILES:
                require(len(row['targets'][profile])==8,'target episodes')
                for j,(state,episode) in enumerate(zip(order,row['targets'][profile])):
                    ep=f'{base}:{arm}:{profile}:{j}';require(ep not in seen,'duplicate target');seen.add(ep)
                    rows=episode['receipts'];trace(rows,actions,f,profile,state,ep)
                    out=read_program(p,rows,admitted);require(episode['output']==out==episode['replayed'] and episode['expected']==state[0],'target readout')
                    score(summary[cal][f][profile][arm],out['value'],state[0],rows);w['target_action_receipts']+=len(rows);w['target_episodes']+=1
                    counts['target_receipts']+=len(rows);counts['target_episodes']+=1
    # Counter keys with zero counts are retained in the archived summary.
    require(data['summary']==summary,'aggregate scores')
    require(all(dict(work[c][a])==data['work'][c][a] for c in CALIBRATIONS for a in ARMS),'aggregate work')
    # For blind worlds, prove identical observations for both hidden values
    # for every nuisance pair and every legal action word of length 1 or 2.
    for s,t in product((0,1),repeat=2):
        for length in (1,2):
            for path in product(range(3),repeat=length):
                require(host_value('blind','native',(0,s,t),list(path))==host_value('blind','native',(1,s,t),list(path)),'blind distinguishability');counts['blind_word_checks']+=1
    return dict(counts)


def main():
    p=argparse.ArgumentParser();p.add_argument('path',type=Path);p.add_argument('--replay',action='store_true');a=p.parse_args()
    raw=a.path.read_bytes();raw=gzip.decompress(raw) if a.path.suffix=='.gz' else raw;data=json.loads(raw)
    counts=audit(data);print('Independent audit:',json.dumps(counts,sort_keys=True))
    if a.replay:
        from ix_zero.instrument_v10_experiment import campaign,encode
        require(encode(campaign(data['protocol']['trials']))==raw,'fresh canonical replay mismatch');print('Fresh full campaign replay: byte-identical uncompressed canonical JSON.')
    print('Canonical campaign digest:',sha(data))
if __name__=='__main__':main()

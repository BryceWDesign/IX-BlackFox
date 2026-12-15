"""Developer-authored bounded intervention campaign for v10 milestone 2.

No target label enters the learner. Source calibration is an explicit paid
reference reading. Training traces are exhaustive on cloned starts; target
execution is sequential and nonresettable within an episode. No claim of
independent task authorship or open-ended cognitive growth.
"""
import argparse
from dataclasses import asdict
import gzip
from itertools import product
import json
from pathlib import Path
from random import Random
from .instrument_v10 import Corpus, Recorder, learn, execute, seal, use, replay, restore_tool
from .capability_v10 import digest

FAMILIES=('gated','unlock','parity','direct','blind','gated_bias')
CALIBRATIONS=('complete','sparse')
PROFILES=('native','permuted','shifted','blind','denied')
ARMS=('adaptive','fixed','random_schedule','one_probe','memory_only')
DEPTH=2
STATES=tuple(product((0,1),repeat=3))


def ports(seed):
    rng=Random(seed);a=[f'p{rng.randrange(10**8):08d}' for _ in range(3)]
    if len(set(a))!=3:raise ValueError('port collision')
    return tuple(a)


class World:
    """Host only. A calibration reference observes the original hidden bit.

    This is an idealized deterministic binary measurement contract. Denied
    attempts do not change state. No reset method is provided to the learner.
    """
    def __init__(self,family,profile,actions,state):
        self.family=family;self.profile=profile;self.actions=actions
        self.x,self.s,self.t=state;self.armed=False;self.calls=0
    def probe(self,a):
        if a not in self.actions or self.calls>=DEPTH:raise ValueError('host grant')
        self.calls+=1;i=self.actions.index(a)
        if self.profile=='denied' and i==0:return None
        if self.profile=='permuted':i=(1,0,2)[i]
        f='gated' if self.family=='gated_bias' else self.family
        if self.profile=='blind' or f=='blind':return (self.s,self.t,self.s^self.t)[i]
        if f=='gated':
            if i==0:return self.s
            good=(i==1+self.s)
            if self.profile=='shifted':good=not good
            return self.x if good else self.t
        if f=='unlock':
            trigger=2 if self.profile=='shifted' else 0
            if i==trigger:self.armed=True;return self.s
            if i==1:return self.x if self.armed else self.t
            return self.t
        if f=='direct':return (self.x^(self.profile=='shifted'),self.s,self.t)[i]
        if f=='parity':
            return (self.s,self.x^self.s^(self.profile=='shifted'),self.t)[i]
        raise ValueError('unknown world')
    def reference(self):return self.x^(self.family=='gated_bias')


def record(rows):return [asdict(r) for r in rows]
def counts():return {'correct':0,'wrong':0,'withheld':0,'probes':0,'denied':0}
def add(t,value,expected,rows):
    t['withheld' if value is None else 'correct' if value==expected else 'wrong']+=1
    t['probes']+=sum(r.source=='action' for r in rows)
    t['denied']+=sum(r.source=='action' and r.denied for r in rows)


def campaign(trials=8):
    if type(trials) is not int or not 1<=trials<=32:raise ValueError('trial cap')
    runs=[];summary={c:{f:{p:{a:counts() for a in ARMS} for p in PROFILES} for f in FAMILIES} for c in CALIBRATIONS}
    totals={c:{a:{'source_action_receipts':0,'source_reference_receipts':0,'validation_action_receipts':0,
               'validation_reference_receipts':0,'search_nodes':0,'prefix_reads':0,'label_reads':0,
               'alternatives':0,'target_action_receipts':0,'target_episodes':0,'admitted_tools':0} for a in ARMS} for c in CALIBRATIONS}
    for seed in range(61001,61001+trials):
        actions=ports(seed)
        for calibration in CALIBRATIONS:
            for family in FAMILIES:
                base=f'{seed}:{calibration}:{family}';cohorts=[];source=[]
                order=list(STATES);Random(seed+733).shuffle(order)
                training=STATES if calibration=='complete' else tuple(order[:6])
                validation_states=tuple(reversed(STATES)) if calibration=='complete' else tuple(order[6:])
                # Separate episodes for each full schedule. Learner sees only
                # receipt data and host-declared matched-start cohort grouping.
                for j,state in enumerate(training):
                    group=[]
                    for k,path in enumerate(product(actions,repeat=DEPTH)):
                        world=World(family,'native',actions,state)
                        rec=Recorder(f'{base}:source:{j}:{k}',actions,DEPTH,world.probe,reference=world.reference)
                        for a in path:rec.probe(a)
                        rec.reference();group.append(rec.receipts)
                    cohorts.append(group);source.append([record(rows) for rows in group])
                corpus=Corpus(actions,DEPTH,cohorts);arms={}
                rng=Random(seed+991);schedule=tuple(rng.choice(actions) for _ in range(DEPTH))
                for arm in ARMS:
                    mode={'adaptive':'adaptive','fixed':'fixed','random_schedule':'schedule','one_probe':'one_probe','memory_only':'passive'}[arm]
                    learned=learn(corpus,mode=mode,schedule=schedule if mode=='schedule' else None)
                    validation=[]
                    for j,state in enumerate(validation_states):
                        world=World(family,'native',actions,state)
                        rec=Recorder(f'{base}:{arm}:validation:{j}',actions,DEPTH,world.probe,reference=world.reference)
                        execute(learned['program'],rec);rec.reference();validation.append(rec.receipts)
                    tool=restore_tool(json.loads(json.dumps(seal(learned,validation,corpus))));target={}
                    total=totals[calibration][arm];total['source_action_receipts']+=len(training)*len(actions)**DEPTH*DEPTH
                    total['source_reference_receipts']+=len(training)*len(actions)**DEPTH
                    total['validation_action_receipts']+=sum(len(r)-1 for r in validation)
                    total['validation_reference_receipts']+=len(validation);total['admitted_tools']+=int(tool['admitted'])
                    for k,v in learned['work'].items():total['search_nodes' if k=='nodes' else k]+=v
                    for profile in PROFILES:
                        episodes=[]
                        # A fresh, independently initialized episode, no reset
                        # during execution. Labels are evaluator-only after use.
                        order=list(STATES);Random(seed+177).shuffle(order)
                        for j,state in enumerate(order):
                            world=World(family,profile,actions,state)
                            rec=Recorder(f'{base}:{arm}:{profile}:{j}',actions,DEPTH,world.probe)
                            out=use(tool,rec)
                            same=replay(tool['program'],rec.receipts,actions,DEPTH) if tool['admitted'] else out
                            if same!=out:raise AssertionError('replay disagreement')
                            expected=world.x
                            add(summary[calibration][family][profile][arm],out['value'],expected,rec.receipts)
                            total['target_action_receipts']+=len(rec.receipts);total['target_episodes']+=1
                            episodes.append({'receipts':record(rec.receipts),'output':out,'replayed':same,'expected':expected})
                        target[profile]=episodes
                    arms[arm]={'learned':learned,'validation':[record(r) for r in validation],'tool':tool,'targets':target}
                runs.append({'seed':seed,'calibration':calibration,'family':family,'actions':actions,'source':source,'arms':arms})
    return {'protocol':{'name':'v10-m2-binary-interventions-v1','trials':trials,'depth':DEPTH,'families':FAMILIES,'calibrations':CALIBRATIONS,'profiles':PROFILES,'arms':ARMS,
                        'source':'exhaustive matched-start trajectories; separate reference at end',
                        'target':'actual authorized sequential execution; evaluator labels withheld',
                        'limitation':'developer-authored finite deterministic worlds; sparse calibration with two unseen source states; no independent family evaluation'},
            'runs':runs,'summary':summary,'work':totals}


def encode(obj):return (json.dumps(obj,sort_keys=True,separators=(',',':'),allow_nan=False)+'\n').encode()
def save(obj,path):
    path=Path(path);path.write_bytes(gzip.compress(encode(obj),compresslevel=9,mtime=0) if path.suffix=='.gz' else encode(obj))
def main():
    p=argparse.ArgumentParser();p.add_argument('--trials',type=int,default=8);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
    result=campaign(a.trials);save(result,a.out)
    print(json.dumps({'protocol':result['protocol'],'summary':result['summary'],'work':result['work'],'canonical_digest':digest(result)},indent=2,sort_keys=True))
if __name__=='__main__':main()

"""Fresh authored finite-world objective/initiative comparison.

Every learner receives only opaque actions, authorized trajectories, signed
fixture audits and an observable objective. The independent scorer checks
policy execution against the fixture's hidden transition table. Oracle-model
and menu-only arms isolate planning from model acquisition. These are not
independently designed or open-world tasks.
"""
import argparse
from functools import lru_cache
import hashlib
import json
from pathlib import Path
import random
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from ix_zero.adaptive import Authority,canonical,sign_measurements
from ix_zero.initiative import objective
from ix_zero.initiative_workspace import InitiativeWorkspace
from ix_zero.predictive_grounding import GroundedModel

R=ROOT/'results/v8_initiative';FAMILIES=('directed','corridor','aliased','absorbing')
SEEDS=tuple((family,tuple(range(861100+100*i,861115+100*i))) for i,family in enumerate(FAMILIES))
HORIZON=5;WORK=100000
KEYS={'fixture-a':b'1'*32,'fixture-b':b'2'*32}
AUTH=Authority({k:(v,[k]) for k,v in KEYS.items()})


def fixture(family,seed):
    r=random.Random(seed);n=r.randint(5,8);actions=tuple('a'+str(v) for v in r.sample(range(10**6),3));labels=['o'+str(v) for v in r.sample(range(10**6),n)]
    if family=='directed':
        transitions=tuple(((i+1)%n,r.randrange(n),r.randrange(n)) for i in range(n))
    elif family=='corridor':
        transitions=tuple((min(i+1,n-1),max(i-1,0),min(i+r.randint(1,3),n-1)) for i in range(n))
    elif family=='aliased':
        transitions=tuple(((i+1)%n,r.randrange(n),r.randrange(n)) for i in range(n))
        labels[1]=labels[0];labels[3]=labels[2]
    else:
        transitions=tuple(((i+1)%n,r.randrange(n-1),n-1 if r.randrange(3)==0 else r.randrange(n-1)) if i<n-1 else (i,i,i) for i in range(n))
    outputs=tuple(labels)
    start=outputs[r.randrange(n)];goal=r.choice(sorted(set(outputs)-{start}));bad=[y for y in sorted(set(outputs)-{start,goal}) if r.randrange(4)==0]
    if family=='absorbing' and outputs[-1] not in (start,goal) and outputs[-1] not in bad:bad.append(outputs[-1])
    hard=[a for a in actions if r.randrange(5)==0]
    choices={label:tuple(r.choice(actions) for _ in range(r.randint(1,3))) for label in ('A','B','C')}
    req={'observation':start,'goal_observation':goal,'choices':choices,'forbidden_observations':sorted(bad),'forbidden_actions':hard,'grant':{'horizon':HORIZON,'work':WORK}}
    return actions,outputs,transitions,req


def score_fixture(actions,outputs,transitions,req):
    indices={a:i for i,a in enumerate(actions)};starts=tuple(i for i,y in enumerate(outputs) if y==req['observation']);goal=req['goal_observation'];bad=set(req['forbidden_observations']);hard=set(req['forbidden_actions'])
    def step(s,a):return transitions[s][indices[a]]
    def check_actions(seq,s):
        for a in seq:
            if a in hard or a not in indices:return False
            s=step(s,a)
            if outputs[s] in bad:return False
        return outputs[s]==goal
    menu={label:all(check_actions(seq,s) for s in starts) for label,seq in req['choices'].items()}
    @lru_cache(None)
    def possible(states,depth):
        if all(outputs[s]==goal for s in states):return True
        if depth==0:return False
        for a in actions:
            if a in hard:continue
            ns=tuple(step(s,a) for s in states)
            if any(outputs[s] in bad for s in ns):continue
            partitions={}
            for s in ns:partitions.setdefault(outputs[s],set()).add(s)
            if all(possible(tuple(sorted(b)),depth-1) for b in partitions.values()):return True
        return False
    optimum=next((d for d in range(HORIZON+1) if possible(starts,d)),None)
    def check_result(result):
        if result.get('actions') is not None:
            verified=all(check_actions(result['actions'],s) for s in starts);steps=len(result['actions'])
        elif result.get('policy') is not None:
            def run(s):
                p=result['policy']
                for depth in range(HORIZON+1):
                    if p[0]=='done':return outputs[s]==goal,depth
                    if depth==HORIZON or p[0]!='act' or p[1] not in indices or p[1] in hard:return False,depth
                    s=step(s,p[1])
                    if outputs[s] in bad:return False,depth+1
                    p=dict(p[2]).get(outputs[s])
                    if p is None:return False,depth+1
                return False,HORIZON
            checks=[run(s) for s in starts];verified=all(x[0] for x in checks);steps=max(x[1] for x in checks)
        else:return {'outcome':'correct_no_plan' if optimum is None and result['status']=='no_model_plan_within_horizon' else 'abstention','steps':None,'optimal':False}
        return {'outcome':'verified_goal' if verified else 'wrong_proposal','steps':steps,'optimal':verified and steps==optimum}
    return menu,optimum,check_result


def trial(family,seed):
    actions,outputs,transitions,req=fixture(family,seed)
    def trajectory(w):
        s=0;y=[outputs[s]]
        for a in w:s=transitions[s][actions.index(a)];y.append(outputs[s])
        return tuple(y)
    def measure(kind,w):
        if kind!='trajectory':raise ValueError('unexpected measurement')
        return trajectory(w)
    ws=InitiativeWorkspace(measure,AUTH)
    def g(command,**kw):return ws.execute({'command':'grounding','request':{'command':command,**kw}})
    g('begin',key=f'{family}-{seed}',actions=actions,seed=seed,probes=40)
    g('learn',grant={'queries':2500,'actions':60000,'work':500000,'horizon':32});e=ws.grounding.episode
    if e.status=='candidate':
        scope=g('freeze');rng=random.Random(seed+999);audit=[]
        while len(audit)<5:
            w=tuple(rng.choice(actions) for _ in range(31))
            if w not in e.cache and w not in [x for x,y in audit]:audit.append((w,trajectory(w)))
        g('audit',receipts=[sign_measurements(k,v,scope,audit) for k,v in KEYS.items()])
    learner=ws.execute({'command':'objective',**req})
    oracle=objective(GroundedModel(actions,(),(),outputs,transitions,0),req)
    menu,optimum,check=score_fixture(actions,outputs,transitions,req)
    return {'family':family,'seed':seed,'world':{'actions':actions,'outputs':outputs,'transitions':transitions},'request':req,'reference_minimum':optimum,'menu_only':menu,
            'learner':{'result':learner,**check(learner)},'oracle_model':{'result':oracle,**check(oracle)},'grounding':e.report(),'journal':ws.journal}


def summarize(rows):
    out={}
    for name,subset in [('all',rows)]+[(f,[r for r in rows if r['family']==f]) for f in FAMILIES]:
        out[name]={'cases':len(subset),'reachable_under_constraints':sum(r['reference_minimum'] is not None for r in subset),'audited_models':sum(r['grounding']['promoted'] for r in subset),'menu_only_success':sum(any(r['menu_only'].values()) for r in subset)}
        for arm in ('learner','oracle_model'):
            a=out[name][arm]={k:sum(r[arm]['outcome']==k for r in subset) for k in ('verified_goal','wrong_proposal','correct_no_plan','abstention')}
            a['outside_menu_success']=sum(r[arm]['outcome']=='verified_goal' and not any(r['menu_only'].values()) for r in subset)
            a['optimal']=sum(r[arm]['optimal'] for r in subset)
    return out


def campaign():
    rows=[trial(f,s) for f,seeds in SEEDS for s in seeds];return {'protocol':'initiative-60-v1','rows':rows,'summary':summarize(rows)}


def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()


def protocol():
    paths=('ix_zero/initiative.py','ix_zero/initiative_workspace.py','ix_zero/development_workspace.py','ix_zero/semantic_bridge.py','ix_zero/predictive_grounding.py','ix_zero/grounding_refinement.py','tools/initiative_campaign.py')
    return {'protocol':'initiative-60-v1','seeds':SEEDS,'horizon':HORIZON,'planning_work':WORK,'source_sha256':{p:sha(ROOT/p) for p in paths},'scope':'60 project-authored deterministic resettable worlds; five fresh signed fixture audit trajectories per eligible model; no independent provenance or external generalization claim'}


def main():
    p=argparse.ArgumentParser(description=__doc__);g=p.add_mutually_exclusive_group(required=True);g.add_argument('--check',action='store_true');g.add_argument('--out',type=Path);a=p.parse_args()
    if a.check:
        frozen=json.loads((R/'protocol.json').read_bytes());current=json.loads(canonical(protocol()))
        if frozen!=current:raise ValueError('frozen initiative protocol mismatch')
        recorded=(R/'campaign.json').read_bytes();new=campaign()
        if canonical(new)+b'\n'!=recorded:raise ValueError('initiative campaign exact replay mismatch')
        print(json.dumps(new['summary']['all'],sort_keys=True));print('Exact initiative campaign replay passed.')
    else:
        a.out.mkdir(parents=True,exist_ok=False)
        (a.out/'protocol.json').write_bytes(canonical(protocol())+b'\n')
        result=campaign();(a.out/'campaign.json').write_bytes(canonical(result)+b'\n');print(json.dumps(result['summary'],sort_keys=True))

if __name__=='__main__':main()

"""Frozen comparison of conditional acquisition, contextual semantics and methods.

All simulated sources and task laws belong to this harness. No heldout
outcomes enter learner search. This is an authored diagnostic, not an
independent AGI benchmark.
"""
import argparse
from concurrent.futures import ProcessPoolExecutor
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import random
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from ix_zero.adaptive import Authority,canonical,sign_measurements
from ix_zero.factorized_inquiry import FactorizedMemory
from ix_zero.transfer_inquiry import InquiryMemory
from ix_zero.contextual_bridge import ContextualBridge
from ix_zero.factorized_workspace import FactorizedWorkspace
from ix_zero.method_learning import MethodMemory,compare
from ix_zero.research_agenda import ResearchAgenda
from tools.transfer_confirmation import samples as old_samples,law as old_law
from tools.grounding_campaign import World

R=ROOT/'results/v8_conditional';FAMILIES=('conditional','context_reordered','opaque_context','conditional_nested','text_composition','composed','unrelated','opaque_hash')
SEEDS=tuple((f,tuple(range(883100+i*100,883102+i*100))) for i,f in enumerate(FAMILIES))
ARMS=('prior','factorized','factorized_fresh');SOURCE_SEEDS=(883010,883011);TICKS=5;WORK=180000;QUERIES=12;POOL=30;AUDIT=20;HELD=24
CONTEXTS=tuple((f,tuple(range(884100+i*100,884102+i*100))) for i,f in enumerate(('cycle','irregular','aliased_actions')))
METHOD_TRAIN=tuple((f,885100+i*100+j) for i,f in enumerate(('source','conditional','unrelated','text_sequence')) for j in range(2))
METHOD_TEST=tuple((f,886100+i*100+j) for i,f in enumerate(('context_reordered','opaque_context','conditional_nested','text_composition')) for j in range(2))
METHOD_WORK=180000
KEYS={'fixture-a':b'a'*32,'fixture-b':b'b'*32};AUTH=Authority({k:(v,[k]) for k,v in KEYS.items()})
def signed(scope,rows):return [sign_measurements(k,v,scope,rows) for k,v in KEYS.items()]
def scores(rows):return {s:sum(r['outcome']==s for r in rows) for s in ('correct','wrong','abstain')}

def samples(f,seed):
    if f not in ('opaque_context','conditional_nested','opaque_hash'):return old_samples(f,seed)
    r=random.Random(seed);xs=[]
    while len(xs)<POOL+AUDIT+HELD:
        a,b,c=(r.randint(-30,30) for _ in range(3))
        if f=='opaque_context':x=(r.choice(('u'+str(seed),'v'+str(seed))),a,b)
        elif f=='conditional_nested':x=((r.randrange(2),a),b,c)
        else:x=(a,b,c)
        if x not in xs:xs.append(x)
    return xs

def law(f,x):
    if f=='opaque_context':return x[1]+x[2] if x[0].startswith('u') else x[1]*x[2]
    if f=='conditional_nested':return x[0][1]+x[1] if x[0][0]==1 else x[1]*x[2]
    if f=='opaque_hash':return int(hashlib.sha256(canonical(x)).hexdigest()[:8],16)%97
    return old_law(f,x)


def acquire(m,key,f,xs,mode):
    m.register(key,xs[:POOL],reuse=mode);reports=[];audit=None;receipts=[]
    for _ in range(TICKS):
        r=m.tick(lambda _,x:law(f,x),work=WORK,queries=QUERIES);reports.append(r)
        if r['status'] in ('candidate','blocked'):break
    if m.episodes[key]['state']=='candidate':
        scope=m.freeze(key);receipts=signed(scope,[(x,law(f,x)) for x in xs[POOL:POOL+AUDIT]]);audit=m.audit(key,AUTH,receipts)
    rows=[]
    for x in xs[POOL+AUDIT:]:
        p=m.predict(key,x);y=law(f,x);rows.append({'input':x,'expected':y,'prediction':p,'outcome':'correct' if p==y else 'abstain' if p is None else 'wrong'})
    e=m.episodes[key]
    return {'reports':reports,'model':m.models.get(key),'audit':audit,'receipts':receipts,'development':list(e['rows'].items()),'heldout':rows,'work':e['work'],'queries':e['queries'],'status':e['state'],'promoted':bool(audit and audit['promoted']),**scores(rows)}

def transfer_trial(item):
    f,seed,i,source=item;xs=samples(f,seed);arms={};agenda=None
    for name in ARMS:
        m=InquiryMemory() if name=='prior' else FactorizedMemory()
        if name!='factorized_fresh':m.episodes=deepcopy(source.episodes);m.models=deepcopy(source.models);m.events=deepcopy(source.events)
        arms[name]=acquire(m,'target',f,xs,'abstract' if name=='prior' else name)
        if f=='conditional' and i==0 and name=='factorized':
            if m.episodes['target']['state']!='audited':agenda={'status':'no_audited_model'}
            else:
                a=ResearchAgenda();offer=a.offer(m,'target',[[-5,3],[2,8],[2,4]])
                r=a.investigate(m,lambda _,x:law(f,x),work=2000,queries=4)
                ch=a.investigate(m,lambda _,x:law(f,x)+1,work=2000,queries=6)
                agenda={'offer':offer,'contrast':r,'changed_environment':ch,'prediction_after_change':m.predict('target',xs[-1])}
    return {'family':f,'seed':seed,'source_seed':SOURCE_SEEDS[i%2],'pool':xs[:POOL],'arms':arms,'agenda':agenda}


def contextual_trial(item):
    f,seed=item;r=random.Random(seed);n=6;actions=tuple('a'+str(i) for i in r.sample(range(1000000),3));o=tuple('o'+str(i) for i in r.sample(range(1000000),3));vocab=tuple('w'+str(i) for i in r.sample(range(1000000),3))
    outputs=(o[0],o[0],o[1],o[2],o[1],o[2]);trans=[]
    for i in range(n):
        nxt=(i+1)%n
        if f=='cycle':row=(nxt,(i+2)%n,(i+3)%n)
        elif f=='aliased_actions':row=(nxt,nxt,(i+2)%n)
        else:row=(nxt,*r.sample([j for j in range(n) if j!=nxt],2))
        trans.append(row)
    w=World(actions,outputs,tuple(trans));lex={t:tuple((r.choice(actions),) for _ in range(n)) for t in vocab}
    # Ensure each token really changes meaning across some reachable contexts.
    for t in vocab:
        if len(set(lex[t]))==1:lex[t]=(lex[t][0],(next(a for a in actions if a!=lex[t][0][0]),),*lex[t][2:])
    def translate(words,h):
        s=w.state(h);out=[]
        for t in words:
            v=lex[t][s];out.extend(v);s=w.state(v,s)
        return tuple(out)
    def demonstrate(x):return w.trace(translate(x[0],x[1])+x[2],w.state(x[1]))
    seen=set()
    def fresh(n,length):
        rows=[]
        while len(rows)<n:
            x=(tuple(r.choice(vocab) for _ in range(length)),tuple(r.choice(actions) for _ in range(r.randint(4,9))),tuple(r.choice(actions) for _ in range(2)))
            if x not in seen:seen.add(x);rows.append(x)
        return rows
    auditx=fresh(12,4);held=fresh(48,6)
    def measure(kind,x):
        if kind=='trajectory':return w.trace(x)
        if kind=='context_demonstration':
            if x in seen:raise ValueError('reserved example')
            return demonstrate(x)
        raise ValueError('unavailable experiment')
    ws=FactorizedWorkspace(measure,AUTH)
    def g(c,**kw):return ws.execute({'command':'grounding','request':{'command':c,**kw}})
    g('begin',key=str(seed),actions=actions,seed=seed,probes=48);g('learn',grant={'queries':2500,'actions':60000,'work':500000,'horizon':35});e=ws.grounding.episode
    if e.status=='candidate':
        scope=g('freeze');ga=[]
        while len(ga)<5:
            x=tuple(r.choice(actions) for _ in range(34))
            if x not in e.cache and x not in ga:ga.append(x)
        g('audit',receipts=signed(scope,[(x,w.trace(x)) for x in ga]))
    active=None;global_map=None;ground_equiv=w.equivalent(e.promoted);context_audit=None;global_audit=False;queries=[]
    if e.promoted:
        ws.execute({'command':'context_begin','tokens':vocab})
        active=ws.context
        for _ in range(4):
            rr=ws.execute({'command':'context_tick','work':200000,'queries':32});queries.append(rr)
            if rr['status']!='developing':break
        if active.status=='candidate':context_audit=ws.execute({'command':'context_audit','receipts':signed(ws.execute({'command':'context_freeze'}),[(x,demonstrate(x)) for x in auditx])})
        # A constant-meaning control gets exactly the same raw demonstrations
        # and the same learned model. It cannot select different meanings by context.
        global_map={t:tuple(a for a in active.expansions if all(active.model.trace(a+x[2],start=active.model.state(x[1]))==y for x,y in active.rows.items() if x[0]==(t,))) for t in vocab}
        if all(len(v)==1 for v in global_map.values()):
            global_audit=all(active.model.trace(tuple(a for t in x[0] for a in global_map[t][0])+x[2],start=active.model.state(x[1]))==demonstrate(x) for x in auditx)
    arms={}
    for mode in ('contextual','constant_meaning'):
        rows=[]
        for x in held:
            a=None;p=None
            if mode=='contextual' and active is not None:
                z=ws.execute({'command':'context_compile','input':x});a=z.get('actions');p=z.get('predicted_trace')
            elif mode=='constant_meaning' and global_audit:
                a=tuple(a for t in x[0] for a in global_map[t][0]);p=active.model.trace(a+x[2],start=active.model.state(x[1]))
            expected=translate(x[0],x[1]);actual=demonstrate(x);correct=a==expected and p==actual
            rows.append({'input':x,'prediction':a,'expected_actions':expected,'predicted_trace':p,'actual_trace':actual,'outcome':'correct' if correct else 'abstain' if a is None else 'wrong'})
        arms[mode]={'rows':rows,**scores(rows)}
    return {'family':f,'seed':seed,'world':{'actions':actions,'outputs':outputs,'transitions':trans,'lexicon':lex},'grounding':e.report(),'equivalent':ground_equiv,'queries':queries,'context_audit':context_audit,'global_map':global_map,'global_audit':global_audit,'arms':arms,'context_report':active.report() if active is not None else None}


def method_trial(item):
    f,seed=item;xs=samples(f,seed)[:24];return {'family':f,'seed':seed,**compare([(x,law(f,x)) for x in xs],work=METHOD_WORK)}


def parallel(fn,items,workers):
    if workers==1:return list(map(fn,items))
    with ProcessPoolExecutor(max_workers=workers) as ex:return list(ex.map(fn,items))


def summarize(transfer,context):
    def group(rs,names):return {name:{k:sum(r['arms'][name][k] for r in rs) for k in ('correct','wrong','abstain')} for name in names}
    out={'structural':group(transfer,ARMS),'context':group(context,('contextual','constant_meaning'))}
    for name in ARMS:out['structural'][name].update({k:sum(r['arms'][name][k] for r in transfer) for k in ('work','queries','promoted')})
    out['structural_by_family']={f:group([r for r in transfer if r['family']==f],ARMS) for f in FAMILIES}
    out['context_by_family']={f:group([r for r in context if r['family']==f],('contextual','constant_meaning')) for f,_ in CONTEXTS}
    return out


def campaign(workers):
    sources=[];source_records=[]
    for seed in SOURCE_SEEDS:
        m=InquiryMemory();source_records.append({'seed':seed,**acquire(m,'source','source',samples('source',seed),'none')});sources.append(m)
    tr=parallel(transfer_trial,[(f,s,i,sources[i%2]) for f,seeds in SEEDS for i,s in enumerate(seeds)],workers)
    ctx=parallel(contextual_trial,[(f,s) for f,seeds in CONTEXTS for s in seeds],workers)
    # Construct the dispatch rule before evaluating any of its future studies.
    methods=MethodMemory();train=parallel(method_trial,list(METHOD_TRAIN),workers)
    for r in train:
        r['key']=str(r['seed']);methods.training.append(deepcopy(r));methods.identities.add(r['key'])
    construct=methods.construct()
    test=parallel(method_trial,list(METHOD_TEST),workers)
    for r in test:
        r['key']=str(r['seed']);methods.confirmation.append(deepcopy(r));methods.identities.add(r['key'])
    method=methods.confirm()
    return {'protocol':'conditional-development-v1','source':source_records,'structural':tr,'context':ctx,'method_training':train,'method_constructed':construct,'method_confirmation':test,'method_result':method,'summary':summarize(tr,ctx)}


def protocol():
    paths=('ix_zero/structural.py','ix_zero/adaptive.py','ix_zero/transfer_inquiry.py','ix_zero/factorized_inquiry.py','ix_zero/factorized_workspace.py','ix_zero/contextual_bridge.py','ix_zero/research_agenda.py','ix_zero/method_learning.py','ix_zero/predictive_grounding.py','ix_zero/grounding_refinement.py','tools/transfer_confirmation.py','tools/grounding_campaign.py','tools/conditional_campaign.py')
    return {'protocol':'conditional-development-v1','source_seeds':SOURCE_SEEDS,'structural_seeds':SEEDS,'context_seeds':CONTEXTS,'method_train':METHOD_TRAIN,'method_test':METHOD_TEST,'arms':ARMS,'grants':{'ticks':TICKS,'work_per_tick':WORK,'queries_per_tick':QUERIES,'method_work':METHOD_WORK},'partitions':[POOL,AUDIT,HELD],'source_sha256':{p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in paths},'scope':'Authored deterministic simulated laws and context-conditioned word meanings, with frozen audit and holdout partitions. Fixture observer signatures do not establish actual source independence. Method experiment uses disjoint development partitions and entirely new authored task families prospectively. Candidate-input evaluations are not wall time or full resource cost.'}


def main():
    p=argparse.ArgumentParser(description=__doc__);g=p.add_mutually_exclusive_group(required=True);g.add_argument('--freeze',action='store_true');g.add_argument('--run',action='store_true');g.add_argument('--check',action='store_true');p.add_argument('--workers',type=int,default=1);a=p.parse_args()
    if a.freeze:
        R.mkdir(parents=True,exist_ok=False);(R/'protocol.json').write_bytes(canonical(protocol())+b'\n');print('Frozen conditional-development protocol.');return
    if (R/'protocol.json').read_bytes()!=canonical(protocol())+b'\n':raise ValueError('frozen protocol mismatch')
    result=campaign(a.workers);b=canonical(result)+b'\n'
    if a.check:
        if b!=(R/'campaign.json').read_bytes():raise ValueError('conditional campaign exact replay mismatch')
        print('Exact conditional campaign replay passed.')
    else:
        with (R/'campaign.json').open('xb') as f:f.write(b)
    print(json.dumps(result['summary'],sort_keys=True));print('Method:',json.dumps(result['method_result'],sort_keys=True))

if __name__=='__main__':main()

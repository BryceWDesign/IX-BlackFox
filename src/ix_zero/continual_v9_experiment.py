"""Stage 4 authored, finite continual-learning experiments and negative controls."""
import argparse
from collections import Counter
from dataclasses import asdict
import json
from pathlib import Path
import random

from .cognitive_v9 import CognitiveInquiry, Source, canonical, identity
from .continual_v9 import EpisodicStore, probe_features, learn_method, select_method, freeze_experience, complete_experience
from .reflective_experiment import SEQUENCES

CAL=(Source('cal','host_calibration',True),)
FAMILIES=('twice','shift','absolute','square','mod','outside')
POLICIES=('random','separation','worst','novelty','acquired')


def law(family,x):
    if family=='twice':return 2*x
    if family=='shift':return x+1
    if family=='absolute':return abs(x)
    if family=='square':return x*x
    if family=='mod':return x%3
    if family=='outside':return 'outside-language'
    raise ValueError(family)


def scope(seed):
    rng=random.Random(seed);pool=list(range(-5,7));rng.shuffle(pool)
    return tuple(pool),tuple(pool[:9]),tuple(pool[9:])


def starting(seed,family):
    pool,probes,queries=scope(seed)
    a=CognitiveInquiry(pool,CAL,wide=False,probe_pool=probes)
    a.observe('cal',probes[0],law(family,probes[0]))
    return a,queries


def signatures(a):return tuple(dict.fromkeys(a._models[k][1] for k in a.viable))


def source_episode(seed,family):
    a,_=starting(seed,family)
    frozen=freeze_experience(a,'cal');options=frozen.options
    # Static source task: every offered input is actually measured. The runtime
    # experience API recovers gains against the frozen, replay-verified bank.
    for x,_ in options:a.observe('cal',x,law(family,x))
    measured=complete_experience(frozen,a)
    return {'seed':seed,'family':family,'pool':a.pool,'probes':a.probe_pool,'initial':asdict(a.receipts[0]),
            **measured,'inquiry_work':a.work}



def target_episode(seed,family,policy,method):
    a,queries=starting(seed,family);rng=random.Random(seed+8107);decisions=[];work=0
    for _ in range(2):
        # Match actual observation counts even if the bank becomes refuted.
        remaining=[x for x in a.probe_pool if x not in {r.x for r in a.receipts}]
        if not remaining:break
        options=();feature_work=rank_work=0
        if policy=='random':x=rng.choice(remaining)
        else:
            options,feature_work=probe_features(a,'cal')
            if not options:x=remaining[0]
            else:
                term=method['term'] if policy=='acquired' else ('feature',{'separation':0,'worst':1,'novelty':3}[policy])
                x,rank_work=select_method(options,term)
        r=a.observe('cal',x,law(family,x));work+=feature_work+rank_work
        decisions.append({'x':x,'receipt':asdict(r),'options':options,'feature_work':feature_work,'rank_work':rank_work})
    predictions=[]
    for x in queries:
        f=a.forecast(x);y=f['value'];truth=law(family,x)
        predictions.append({'x':x,'truth':truth,'forecast':y,'status':'withheld' if y is None else 'correct' if y==truth else 'wrong','scope':f['status']})
    return {'seed':seed,'family':family,'policy':policy,'pool':a.pool,'probes':a.probe_pool,'initial':asdict(a.receipts[0]),
            'decisions':decisions,'predictions':predictions,'inquiry_work':a.work,'planning_work':work}


def sequence_pool(seed):
    rng=random.Random(seed);mapping=list(range(4));rng.shuffle(mapping)
    # Change both raw symbols and their order. Retain diverse sequence shapes.
    return tuple(tuple(mapping[v]+5*(seed%3) for v in x) for x in SEQUENCES)


def seq_law(family,x):return len(set(x)) if family=='distinct' else len(x)


def sequence_episode(pool,family,*,wide,references=()):
    a=CognitiveInquiry(pool,CAL,wide=wide,references=references,probe_pool=pool[:12])
    for x in pool[:10]:a.observe('cal',x,seq_law(family,x))
    return a


def finish_sequence(a,family):
    audit=a.pool[10:12];frozen=all(a.forecast(x)['status']=='conditional_agreement' for x in audit)
    if frozen:a.freeze(audit)
    for x in audit:a.observe('cal',x,seq_law(family,x),phase='audit' if frozen else 'development')
    scores=[]
    for x in a.pool[12:]:
        y=a.forecast(x)['value'];truth=seq_law(family,x)
        scores.append({'x':x,'truth':truth,'forecast':y,'status':'withheld' if y is None else 'correct' if y==truth else 'wrong'})
    return scores


def memory_experiment(trials):
    store=EpisodicStore();source=sequence_episode(sequence_pool(21),'distinct',wide=True)
    source_scores=finish_sequence(source,'distinct');source_key=store.retain('source',source,'distinct-count')
    source_ref=store._episodes[source_key]['reference']
    rows=[];derived_key=None;derived=None
    for seed in range(trials):
        for family in ('distinct','length'):
            pool=sequence_pool(100+seed);cold=sequence_episode(pool,family,wide=False)
            selection=store.select(cold,work=1000);setup_work=cold.work;warm=tuple(cold.receipts)
            for mode in ('cold-shallow','recall-shallow','fresh-wide'):
                if mode=='cold-shallow':a=cold
                elif mode=='recall-shallow':
                    a=CognitiveInquiry(pool,CAL,wide=False,references=selection['references'],probe_pool=pool[:12])
                    for r in warm:a.observe(r.source,r.x,r.value)
                else:a=sequence_episode(pool,family,wide=True)
                scores=finish_sequence(a,family)
                rows.append({'seed':seed,'family':family,'mode':mode,'pool':pool,'references':[asdict(r) for r in a.references],
                             'selected':selection['selected'] if mode=='recall-shallow' else (), 'retrieval_work':selection['work'] if mode=='recall-shallow' else 0,
                             'retrieval_setup_work':setup_work if mode=='recall-shallow' else 0,
                             'predictions':scores,'receipts':[asdict(r) for r in a.receipts],'audit_confirmed':a.report()['audit_confirmed'],'work':a.work})
                if derived is None and family=='distinct' and mode=='recall-shallow':derived=a
    derived_key=store.retain('derived',derived,'rebound-distinct')
    # An independent memory must survive a contradiction of the source context.
    independent=sequence_episode(sequence_pool(33),'length',wide=False);finish_sequence(independent,'length')
    independent_key=store.retain('independent',independent,'sequence-length')
    # Interference: old distinct-count and length agree on unique-only warm
    # examples, but disagree on a repeated-symbol query. No source is erased
    # merely because a different target law rejects a recalled term.
    alias_pool=((0,),(0,1),(1,2,3),(3,2,1,0),(0,0),(1,1,2),(3,3,3))
    warm_alias=CognitiveInquiry(alias_pool,CAL,wide=False,probe_pool=alias_pool[:-1])
    for x in alias_pool[:4]:warm_alias.observe('cal',x,len(x))
    options=store.select(warm_alias,work=1000)
    alias=CognitiveInquiry(alias_pool,CAL,wide=False,references=options['references'],probe_pool=alias_pool[:-1])
    for r in warm_alias.receipts:alias.observe(r.source,r.x,r.value)
    before=alias.forecast(alias_pool[-1]);alias.observe('cal',alias_pool[4],len(alias_pool[4]));alias.observe('cal',alias_pool[5],len(alias_pool[5]));after=alias.forecast(alias_pool[-1])
    interference={'pool':alias_pool,'references':[asdict(r) for r in alias.references],'before':before,'after':after,'receipts':[asdict(r) for r in alias.receipts],'source_stale_before_review':source_key in store._stale}
    # A fresh host report within the old scope contradicts the original rule.
    review=CognitiveInquiry(source.pool,CAL,wide=False,probe_pool=source.pool)
    x=source.pool[0];review.observe('cal',x,len(set(x))+1)
    event=store.review('source',review)
    recalled=store.recall(source_key,sources=CAL)
    export=store.export();restored=EpisodicStore.restore(export,source_policies={k:CAL for k in ('source','derived','independent')})
    return {'source_key':source_key,'source_reference':asdict(source_ref),'source_predictions':source_scores,'source_work':source.work,'source_receipts':len(source.receipts),
            'rows':rows,'interference':interference,'derived_key':derived_key,'independent_key':independent_key,'review':event,'memory':store.report(),
            'stale_recall_preserved':recalled['stale'] and recalled['inquiry'].snapshot()==source.snapshot(),
            'restored_stale':restored.report()['stale'],'restore_work':restored.replay_work,'archive_sha256':identity(json.loads(export)),
            'archive':json.loads(export)}


def campaign(trials=2):
    if type(trials) is not int or not 1<=trials<=8:raise ValueError('trials 1..8')
    # Outside-language cases are held out as negative targets, never training
    # because the initial evidence refutes their entire candidate set.
    sources=[source_episode(1000+s,f) for f in FAMILIES[:-1] for s in range(trials)]
    methods={}
    for family in FAMILIES:
        train=[[(r['features'],r['gain']) for r in e['rows']] for e in sources if e['family']!=family and len(e['rows'])>=2]
        m=learn_method(train);selected=[e for e in sources if e['family']!=family and len(e['rows'])>=2]
        m['source_observations_total']=sum(1+len(e['rows']) for e in selected)
        m['source_inquiry_work']=sum(e['inquiry_work']+e['feature_work']+e['gain_checks'] for e in selected)
        m['source_replay_work']=sum(e['replay_work'] for e in selected)
        methods[family]=m
    targets=[target_episode(2000+s,f,p,methods[f]) for f in FAMILIES for s in range(trials) for p in POLICIES]
    mem=memory_experiment(trials)
    totals={}
    for r in targets:
        t=totals.setdefault(r['policy'],Counter());t.update(p['status'] for p in r['predictions']);t['work']+=r['inquiry_work']+r['planning_work'];t['observations']+=1+len(r['decisions'])
    memory_totals={}
    for r in mem['rows']:
        t=memory_totals.setdefault(r['family']+'/'+r['mode'],Counter());t.update(p['status'] for p in r['predictions']);t['work']+=r['work']+r['retrieval_work']+r['retrieval_setup_work']
    return {'schema':1,'trials':trials,'sources':sources,'methods':methods,'targets':targets,'memory':mem,'totals':dict(totals),'memory_totals':dict(memory_totals)}


def check(data):
    m=data['memory'];assert m['derived_key'] is not None
    assert m['restored_stale']==sorted((m['source_key'],m['derived_key']))
    assert m['independent_key'] not in m['restored_stale'] and m['stale_recall_preserved']
    assert m['memory']['folded_episode_bytes']<m['memory']['raw_episode_bytes']
    assert m['interference']['before']['status']=='disputed' and m['interference']['after']['value']==3 and not m['interference']['source_stale_before_review']
    assert data['memory_totals']['distinct/recall-shallow']['correct']>data['memory_totals']['distinct/cold-shallow'].get('correct',0)
    assert all(p['status']=='withheld' for r in data['targets'] if r['family']=='outside' for p in r['predictions'])
    assert all(len(r['decisions'])==2 for r in data['targets'])


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--trials',type=int,default=1);p.add_argument('--out',type=Path,required=True);p.add_argument('--check',action='store_true');a=p.parse_args()
    d=campaign(a.trials)
    if a.check:check(d)
    a.out.write_bytes(canonical(d)+b'\n');print(json.dumps({'totals':d['totals'],'memory_totals':d['memory_totals'],'memory':d['memory']['memory'],'methods':d['methods']},sort_keys=True))
if __name__=='__main__':main()

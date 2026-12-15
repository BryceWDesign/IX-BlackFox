"""Matched-grant, fresh-family comparison of two counterexample strategies."""
from __future__ import annotations
import argparse
import json
from pathlib import Path
import random
import sys
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from tools.grounding_campaign import make_world, unique_words, authority, receipts, tally
from ix_zero.predictive_grounding import Grant, GroundingEpisode
from ix_zero.grounding_refinement import RefinedGroundingEpisode


def case(family, seed, held_count):
    world=make_world(family,seed); forbidden=set()
    audit_words=unique_words(random.Random(seed+331),world.actions,12,30,33,forbidden)
    held_words=unique_words(random.Random(seed+332),world.actions,held_count,36,42,forbidden)
    result={'family':family,'seed':seed,'true_behavioral_classes':world.minimal_count(),'arms':[]}
    for name,cls in (('prefix',GroundingEpisode),('adaptive_refinement',RefinedGroundingEpisode)):
        ep=cls(f'refinement-{family}-{seed}-{name}',world.actions,seed=seed+993,probes=128)
        ep.learn(world.trace,Grant(4000,100000,2000000,28));audit=None
        if ep.candidate is not None:
            scope=ep.freeze();audit=ep.audit(authority(),receipts(scope,[(w,world.trace(w)) for w in audit_words]))
        held=[{'experiment':w,'expected':world.trace(w),'prediction':ep.predict(w)} for w in held_words]
        result['arms'].append({'arm':name,'report':ep.report(),'audit':audit,'events':ep.events,'held':held,'summary':tally(held,'prediction'),
                               'model':None if ep.promoted is None else ep.promoted.record(),'equivalent_to_fixture':world.equivalent(ep.promoted),
                               'localized_refinements':sum(e['event']=='localized_distinction' for e in ep.events),
                               'prefix_fallbacks':sum(e['event']=='prefix_fallback' for e in ep.events)})
    return result


def campaign(seed,trials,held_count):
    # No overlap with the earlier primary/confirmation family-seed pairs.
    # More spatial trials because the initial campaign found a horizon stop.
    cases=[case(family,seed+10000*i+j,held_count) for i,family in enumerate(('random','latch','spatial','aliased'))
           for j in range(trials*(2 if family=='spatial' else 1))]
    summary={}
    for arm in ('prefix','adaptive_refinement'):
        rows=[r for c in cases for r in c['arms'] if r['arm']==arm]
        summary[arm]={k:sum(r['summary'][k] for r in rows) for k in ('correct','wrong','abstain')}
        summary[arm].update({k:sum(r['report'][k] for r in rows) for k in ('queries','actions','search_work')})
        summary[arm].update({'promoted':sum(r['report']['promoted'] for r in rows),
                             'equivalent':sum(r['equivalent_to_fixture'] is True for r in rows),
                             'localized_refinements':sum(r['localized_refinements'] for r in rows),
                             'prefix_fallbacks':sum(r['prefix_fallbacks'] for r in rows)})
    return {'protocol':1,'seed':seed,'trials':trials,'held_count':held_count,'cases':cases,'summary':summary}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--seed',type=int,default=800100);p.add_argument('--trials',type=int,default=4);p.add_argument('--held-count',type=int,default=100);p.add_argument('--out',type=Path);p.add_argument('--check',action='store_true');a=p.parse_args()
    if a.trials<1 or a.held_count<1:p.error('positive trial counts required')
    result=campaign(a.seed,a.trials,a.held_count)
    if a.out:
        with a.out.open('x',encoding='utf-8',newline='\n') as f:json.dump(result,f,sort_keys=True,separators=(',',':'));f.write('\n')
    print(json.dumps(result['summary'],indent=2,sort_keys=True))
    if a.check:
        assert len(result['cases'])==5*a.trials
        for c in result['cases']:
            a,b=c['arms'];assert [(r['experiment'],r['expected']) for r in a['held']]==[(r['experiment'],r['expected']) for r in b['held']]
            for arm in c['arms']:
                assert sum(arm['summary'].values())==len(arm['held']) and arm['report']['queries']<=4000 and arm['report']['actions']<=100000 and arm['report']['search_work']<=2000000

if __name__=='__main__':main()

"""Authored, seeded grounding campaigns; hidden worlds stay outside the learner.

No external benchmark or independent observer claim. The fixture keys are public
and both signed observers use the same generator. Scores never select a model.
"""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict, deque
from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
import random
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from ix_zero.adaptive import Authority, sign_measurements
from ix_zero.predictive_grounding import ConceptLexicon, Grant, GroundingEpisode


@dataclass(frozen=True)
class World:
    actions: tuple
    outputs: tuple
    transitions: tuple
    initial: int = 0

    def state(self, w, start=None):
        s = self.initial if start is None else start
        for a in w:
            s = self.transitions[s][self.actions.index(a)]
        return s

    def trace(self, w, start=None):
        s = self.initial if start is None else start; out = [self.outputs[s]]
        for a in w:
            s = self.transitions[s][self.actions.index(a)]; out.append(self.outputs[s])
        return tuple(out)

    def reachable(self):
        q = deque([self.initial]); seen = {self.initial}
        while q:
            for t in self.transitions[q.popleft()]:
                if t not in seen:
                    q.append(t); seen.add(t)
        return sorted(seen)

    def minimal_count(self):
        states = self.reachable()
        labels = {s: self.outputs[s] for s in states}
        while True:
            signatures = {s: (labels[s], tuple(labels[t] for t in self.transitions[s])) for s in states}
            ids = {}; new = {s: ids.setdefault(k, len(ids)) for s, k in signatures.items()}
            if len(set(labels.values())) == len(ids):
                return len(ids)
            labels = new

    def equivalent(self, model):
        if model is None:
            return None
        queue = deque([(self.initial, model.initial)]); seen = set(queue)
        while queue:
            a, b = queue.popleft()
            if self.outputs[a] != model.outputs[b]:
                return False
            for x, y in zip(self.transitions[a], model.transitions[b]):
                if (x, y) not in seen:
                    seen.add((x, y)); queue.append((x, y))
        return True

    def shortest(self, start, predicate):
        q = deque([(start, ())]); seen = {start}
        while q:
            s, w = q.popleft()
            if predicate(s):
                return w
            for a, t in zip(self.actions, self.transitions[s]):
                if t not in seen:
                    seen.add(t); q.append((t, w + (a,)))
        return None


def make_world(family, seed):
    r = random.Random(seed)
    actions = tuple(f'a{r.randrange(10**7):07}' for _ in range(4 if family == 'spatial' else 3))
    if family == 'random':
        n = r.randrange(5, 12); order = list(range(n)); r.shuffle(order)
        cycle = {s: order[(i + 1) % n] for i, s in enumerate(order)}
        labels = tuple(f'o{r.randrange(10**7):07}' for _ in range(3))
        obs = tuple(labels[s % 3] for s in range(n))
        trans = tuple((cycle[s], r.randrange(n), r.randrange(n)) for s in range(n))
    elif family == 'latch':
        n = r.randrange(3, 6); states = [(p, b) for p in range(n) for b in range(2)]
        labels = tuple(f'o{r.randrange(10**7):07}' for _ in range(3))
        obs = tuple((labels[p % 2], labels[2] if p == n-1 else labels[0]) for p, b in states)
        trans = tuple(tuple(states.index(t) for t in (((p + (1 if b else -1)) % n, b), (p, 1-b), ((p+2) % n if b else p, b))) for p, b in states)
    elif family == 'spatial':
        width, height = r.choice((4, 5)), 3; mid = width // 2
        start = (0, 1); end = (width-1, 1)
        # An isolated impassable element on the direct route. Coordinates and
        # movement directions are evaluator-only and never supplied to Zero.
        blocked = {(mid, 1)}
        states = [start] + [(x, y) for y in range(height) for x in range(width) if (x,y) != start and (x,y) not in blocked]
        labels = tuple(f'o{r.randrange(10**7):07}' for _ in range(3))
        obs = tuple(labels[2] if (x,y) == end else labels[(x+y) % 2] for x,y in states)
        moves = [(1,0),(-1,0),(0,1),(0,-1)]; r.shuffle(moves)
        trans = tuple(tuple(states.index((x+dx,y+dy)) if (x+dx,y+dy) in states else i for dx,dy in moves) for i,(x,y) in enumerate(states))
    elif family == 'aliased':
        # Six reachable physical states but only three behavioral classes.
        obs = tuple(('p','q','r')[s % 3] for s in range(6))
        trans = tuple(((s+1)%6,(s+3)%6,s) for s in range(6))
    else:
        raise ValueError('unknown fixture family')
    return World(actions, obs, trans)


def lexical_target(world, family):
    """Freeze a behavioral target before search, without exposing its definition."""
    states = world.reachable(); start = world.initial
    if family == 'spatial':
        c = next(v for v, n in Counter(world.outputs).items() if n == 1 and v != world.outputs[start])
        return (), c
    for a in world.actions:
        for label in dict.fromkeys(world.outputs):
            outcome = {s: world.trace((a,), s)[-1] == label for s in states}
            if not outcome[start] and any(outcome.values()) and any(world.outputs[s] == world.outputs[t] and outcome[s] != outcome[t] for s in states for t in states):
                return (a,), label
    label = next((v for v in world.outputs if v != world.outputs[start]), None)
    return (), label


def unique_words(rng, actions, n, lo, hi, forbidden):
    selected = []
    while len(selected) < n:
        w = tuple(rng.choice(actions) for _ in range(rng.randint(lo, hi)))
        if w not in forbidden:
            forbidden.add(w); selected.append(w)
    return selected


FIXTURE_KEYS = {'fixture-a': hashlib.sha256(b'grounding campaign public fixture A').digest(),
                'fixture-b': hashlib.sha256(b'grounding campaign public fixture B').digest()}


def authority():
    # These labels are synthetic protocol fixtures, not independent sources.
    return Authority({name: (key, [name]) for name, key in FIXTURE_KEYS.items()})


def receipts(scope, rows):
    return [sign_measurements(name, key, scope, rows) for name, key in FIXTURE_KEYS.items()]


class HistoryControl:
    """Fixed finite history, no active state partition, same development traces.

    Majority next-observation prediction with shorter-history backoff; each
    control receives every measured action and observation including repeats.
    """
    def __init__(self, depth, events):
        self.depth = depth; self.counts = defaultdict(Counter); self.initial = None
        for e in events:
            if e['event'] != 'measurement':
                continue
            w, y = e['experiment'], e['observations']; self.initial = y[0]
            for i, a in enumerate(w):
                for k in range(min(depth, i)+1):
                    self.counts[(w[i-k:i], y[i-k:i+1], a)][y[i+1]] += 1

    def trace(self, w):
        if self.initial is None:
            return None
        out = [self.initial]
        for i, a in enumerate(w):
            for k in range(min(self.depth, i), -1, -1):
                votes = self.counts.get((w[i-k:i], tuple(out[i-k:i+1]), a))
                if votes:
                    out.append(sorted(votes, key=lambda v: (-votes[v], repr(v)))[0]); break
            else:
                return None
        return tuple(out)


def classify(p, y):
    return 'abstain' if p is None else 'correct' if p == y else 'wrong'


def tally(rows, key):
    c = Counter(classify(row[key], row['expected']) for row in rows)
    return {k: c[k] for k in ('correct', 'wrong', 'abstain')}


def run_case(family, seed, *, prior=(), lexical=True, held_count=100, probes=128):
    world = make_world(family, seed); target = lexical_target(world, family)
    ep = GroundingEpisode(f'{family}-{seed}', world.actions, seed=seed+123456, probes=probes, prior_suffixes=prior)
    ep.learn(world.trace, Grant(4000, 100000, 2000000, 28))
    forbidden = set(ep.cache); r = random.Random(seed+8675309)
    audit_words = unique_words(r, world.actions, 12, 30, 33, forbidden)
    audit = None
    if ep.candidate is not None:
        scope = ep.freeze(); audit = ep.audit(authority(), receipts(scope, [(w, world.trace(w)) for w in audit_words]))
    controls = {f'history_{k}': HistoryControl(k, ep.events) for k in (0, 1, 2, 4, 8)}
    held = []
    for w in unique_words(random.Random(seed+72591), world.actions, held_count, 36, 42, forbidden):
        row = {'experiment': w, 'expected': world.trace(w), 'grounded': ep.predict(w)}
        row.update({name: control.trace(w) for name, control in controls.items()}); held.append(row)
    eq = world.equivalent(ep.promoted)
    lex = None
    if ep.promoted is not None and lexical:
        suffix, value = target
        predicate = lambda state: world.trace(suffix, state)[-1] == value
        token = f'w{seed:08x}'
        # Stratified demonstrations, selected by the evaluator before fitting.
        pool = unique_words(random.Random(seed+889), world.actions, 100, 9, 16, forbidden)
        pos = [w for w in pool if predicate(world.state(w))]; neg = [w for w in pool if not predicate(world.state(w))]
        demos = [(w, predicate(world.state(w))) for w in pos[:1]+neg[:1]]
        lexicon = ConceptLexicon(ep); approval = None
        if pos and neg:
            lexicon.fit(token, demos)
            # Expand the native hypothesis vocabulary using only its learned world
            # graph; obtain additional labels by generated disagreement queries.
            lexicon.expand(token, max_depth=3, work=160)
            for _ in range(8):
                proposal = lexicon.propose(token, max_steps=24, work=1000)
                if proposal is None:break
                w = proposal['experiment']; label = predicate(world.state(w))
                lexicon.fit(token, [(w, label)]); demos.append((w, label)); forbidden.add(w)
            if lexicon.bindings[token]:
                scope = lexicon.freeze(token)
                words = unique_words(random.Random(seed+811), world.actions, 12, 24, 27, forbidden)
                labels = [(w, int(predicate(world.state(w)))) for w in words]
                approval = lexicon.audit(token, authority(), receipts(scope, labels))
        test = [{'experiment': w, 'expected': predicate(world.state(w)), 'prediction': lexicon.predict(token, w)}
                for w in unique_words(random.Random(seed+921), world.actions, 64, 17, 22, forbidden)]
        plan = lexicon.plan(token, (), max_steps=32, work=10000)
        path = plan['actions']; optimal = world.shortest(world.initial, predicate)
        achieved = None if path is None else predicate(world.state(path))
        lex = {'token': token, 'target': target, 'demonstrations': demos, 'candidates': lexicon.bindings.get(token, ()),
               'audit': approval, 'events': lexicon.events, 'held': test, 'summary': tally(test, 'prediction'),
               'plan': plan, 'goal_achieved': achieved, 'optimal_length': None if optimal is None else len(optimal),
               'active_labels': len(demos)-2 if pos and neg else 0}
    return {'family': family, 'seed': seed, 'actions': world.actions, 'true_reachable_states': len(world.reachable()),
            'true_behavioral_classes': world.minimal_count(), 'report': ep.report(), 'events': ep.events,
            'audit_words': audit_words, 'audit': audit, 'equivalent_to_fixture': eq,
            'model': None if ep.promoted is None else ep.promoted.record(), 'held': held,
            'summary': {key: tally(held, key) for key in ['grounded', *controls]}, 'lexical': lex}


def run_negative(seed):
    w = make_world('aliased', seed); e = GroundingEpisode('negative-noise', w.actions, seed=seed, probes=32)
    counter = 0
    def noise(actions):
        nonlocal counter
        counter += 1; v = list(w.trace(actions))
        if counter % 2 == 0:
            v[0] = 'conflicting_reset'
        return tuple(v)
    noisy = e.learn(noise, Grant(200, 5000, 10000, 20))
    small = GroundingEpisode('negative-budget', w.actions, seed=seed, probes=32)
    exhausted = small.learn(w.trace, Grant(2, 5, 100, 20))
    resumed = small.learn(w.trace, Grant(2000, 50000, 100000, 28))
    return {'noise': noisy, 'noise_events': e.events, 'exhausted': exhausted, 'resumed': resumed,
            'resume_events': small.events}


def run_revision(seed):
    world = make_world('latch', seed); ep = GroundingEpisode('change', world.actions, seed=seed+8, probes=96)
    ep.learn(world.trace, Grant(4000,100000,2000000,28)); r = random.Random(seed+911)
    forbidden = set(ep.cache); aud = unique_words(r, world.actions, 12,30,33,forbidden)
    if ep.candidate is None:
        return {'status':'initial_unresolved','report':ep.report(),'events':ep.events}
    scope=ep.freeze(); audit=ep.audit(authority(),receipts(scope,[(w,world.trace(w)) for w in aud]))
    if not audit['promoted']:
        return {'status':'initial_audit_rejected','report':ep.report(),'events':ep.events}
    initial_model=ep.promoted.record(); old_suffixes=tuple(ep.suffixes)
    # An independently specified law change: swap two action effects globally.
    changed=World(world.actions,world.outputs,tuple((row[2],row[1],row[0]) for row in world.transitions))
    attempts=[]
    for w in unique_words(r,world.actions,64,7,15,forbidden):
        before=ep.predict(w); after=changed.trace(w)
        ok=ep.monitor(w,changed.trace,Grant(10,1000,1000,28))
        attempts.append({'experiment':w,'predicted':before,'actual':after,'model_retained':ok})
        if not ok:break
    if ep.promoted is not None:
        return {'status':'change_undetected','attempts':attempts,'events':ep.events}
    warm=ep.restart(seed=seed+55); cold=GroundingEpisode('cold',world.actions,seed=seed+55,probes=96)
    rows=[]
    for name,learner in (('warm',warm),('cold',cold)):
        learner.learn(changed.trace,Grant(4000,100000,2000000,28))
        fresh=unique_words(random.Random(seed+998),world.actions,12,30,33,set(learner.cache))
        if learner.candidate is not None:
            scope=learner.freeze();learner.audit(authority(),receipts(scope,[(w,changed.trace(w)) for w in fresh]))
        rows.append({'arm':name,'report':learner.report(),'events':learner.events,
                     'model':None if learner.promoted is None else learner.promoted.record(),
                     'equivalent_to_changed_fixture':changed.equivalent(learner.promoted)})
    return {'status':'withdrawn','initial_model':initial_model,'prior_suffixes':old_suffixes,
            'attempts':attempts,'withdrawn_report':ep.report(),'events':ep.events,'recovery':rows}


def run_compression(seed):
    world = make_world('aliased', seed)
    ep = GroundingEpisode('derived-compression', world.actions, seed=seed, probes=64)
    ep.learn(world.trace, Grant(4000,100000,2000000,28))
    if ep.candidate is None:
        return {'status': 'no_grounded_candidate'}
    w = unique_words(random.Random(seed+11), world.actions, 12,30,33,set(ep.cache))
    scope=ep.freeze(); ep.audit(authority(),receipts(scope,[(x,world.trace(x)) for x in w]))
    if ep.promoted is None:
        return {'status':'world_audit_rejected','events':ep.events}
    result=ep.synthesize_transition(world.actions[0],30000)
    return {'status':result['status'],'result':result,'events':ep.events,'model':ep.promoted.record()}


def campaign(seed, trials, held_count):
    cases=[run_case(family,seed+1000*i+j,held_count=held_count)
           for i,family in enumerate(('random','latch','spatial','aliased')) for j in range(trials)]
    summary={name:{k:sum(c['summary'][name][k] for c in cases) for k in ('correct','wrong','abstain')}
             for name in cases[0]['summary']}
    lexical=[c['lexical'] for c in cases if c['lexical'] is not None]
    summary['lexical']={k:sum(c['summary'][k] for c in lexical) for k in ('correct','wrong','abstain')}
    summary['plans']={'attempted':sum(c['plan']['actions'] is not None for c in lexical),
                      'achieved':sum(c['goal_achieved'] is True for c in lexical),
                      'opportunities':len(lexical)}
    summary['promoted']=sum(c['report']['promoted'] for c in cases)
    summary['equivalent']=sum(c['equivalent_to_fixture'] is True for c in cases)
    summary['minimal_size']=sum(c['report']['promoted'] and c['report']['states']==c['true_behavioral_classes'] for c in cases)
    return {'protocol':1,'seed':seed,'trials':trials,'held_count':held_count,'cases':cases,
            'negative':run_negative(seed+7000),'revision':run_revision(seed+8000),'cross_mechanism':run_compression(seed+9000),'summary':summary}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--seed',type=int,default=780100)
    p.add_argument('--trials',type=int,default=3);p.add_argument('--held-count',type=int,default=100)
    p.add_argument('--out',type=Path);p.add_argument('--check',action='store_true');args=p.parse_args()
    if args.trials<1 or args.held_count<1: p.error('positive trial counts required')
    report=campaign(args.seed,args.trials,args.held_count)
    if args.out:
        with args.out.open('x',encoding='utf-8',newline='\n') as f:json.dump(report,f,ensure_ascii=True,sort_keys=True,separators=(',',':'));f.write('\n')
    print(json.dumps(report['summary'],indent=2,sort_keys=True))
    print('Negative:',report['negative']['noise']['status'],report['negative']['exhausted']['status'],report['negative']['resumed']['status'])
    print('Change:',report['revision']['status'])
    if args.check:
        # Engineering smoke gate: deterministic fixture contracts, not a general
        # benchmark score threshold. Keep scientific failures visible.
        assert report['negative']['noise']['status']=='measurement_conflict'
        assert report['negative']['exhausted']['status']=='resource_exhausted'
        assert report['negative']['resumed']['status']=='candidate'
        assert report['summary']['grounded']['correct']+report['summary']['grounded']['wrong']+report['summary']['grounded']['abstain']==4*args.trials*args.held_count
        assert all(c['report']['promoted']==(c['model'] is not None) for c in report['cases'])

if __name__=='__main__':main()

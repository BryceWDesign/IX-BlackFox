"""Active grounding of opaque actions and observations in resettable environments.

The learner constructs behavioral equivalence classes, not hidden-state labels.
It discovers distinguishing experiments and builds an executable quotient graph.
The host defines the action interface, reset, measurement and resource grants.
An observation-table learner is one hypothesis class, not a universal ontology.
"""
from __future__ import annotations

from collections import deque
from copy import deepcopy
from dataclasses import dataclass
from itertools import combinations
import random
from typing import Callable

from .adaptive import Authority, digest
from .structural import data


class ResourceStop(Exception):
    """An authorized resource grant has been consumed."""


class MeasurementConflict(Exception):
    """A supposedly repeatable experiment yielded inconsistent observations."""


def word(raw, actions):
    if not isinstance(raw, (tuple, list)) or any(type(a) is not str or a not in actions for a in raw):
        raise ValueError('experiment contains an unavailable action')
    return tuple(raw)


@dataclass
class Grant:
    queries: int
    actions: int
    work: int
    horizon: int

    def __post_init__(self):
        if any(type(v) is not int or v < 1 for v in (self.queries, self.actions, self.work, self.horizon)):
            raise ValueError('positive host grants required')

    def tick(self):
        if self.work <= 0:
            raise ResourceStop('model-search work grant exhausted')
        self.work -= 1

    def measure(self, length):
        if length > self.horizon:
            raise ResourceStop('experiment horizon grant exhausted')
        if self.queries <= 0 or self.actions < length:
            raise ResourceStop('measurement grant exhausted')
        self.queries -= 1
        self.actions -= length


@dataclass(frozen=True)
class GroundedModel:
    actions: tuple
    signatures: tuple
    suffixes: tuple
    outputs: tuple
    transitions: tuple
    initial: int

    def state(self, actions, *, start=None):
        s = self.initial if start is None else start
        if type(s) is not int or not 0 <= s < len(self.outputs):
            raise ValueError('unknown learned state')
        for a in word(actions, self.actions):
            s = self.transitions[s][self.actions.index(a)]
        return s

    def trace(self, actions, *, start=None):
        s = self.initial if start is None else start
        if type(s) is not int or not 0 <= s < len(self.outputs):
            raise ValueError('unknown learned state')
        out = [self.outputs[s]]
        for a in word(actions, self.actions):
            s = self.transitions[s][self.actions.index(a)]
            out.append(self.outputs[s])
        return tuple(out)

    def record(self):
        return {'actions': self.actions, 'signatures': self.signatures, 'suffixes': self.suffixes,
                'outputs': self.outputs, 'transitions': self.transitions, 'initial': self.initial}

    def behavior_digest(self):
        """Canonical minimized behavior, independent of arbitrary state IDs."""
        labels = self.outputs
        while True:
            classes = {}; partition = tuple(classes.setdefault((labels[s], tuple(labels[t] for t in row)), len(classes))
                                               for s, row in enumerate(self.transitions))
            if len(set(labels)) == len(classes):
                break
            labels = partition
        # BFS canonical numbering starting from the reset behavior.
        reps = {c: s for s, c in reversed(list(enumerate(partition)))}
        initial = partition[self.initial]; numbering = {initial: 0}; q = deque([initial]); rows = []
        while q:
            c = q.popleft(); s = reps[c]; targets = []
            for t in self.transitions[s]:
                t = partition[t]
                if t not in numbering:
                    numbering[t] = len(numbering); q.append(t)
                targets.append(numbering[t])
            rows.append((self.outputs[s], tuple(targets)))
        return digest({'actions': self.actions, 'behavior': rows})

    def concepts(self, experiments=None):
        """Generate extensional predicates from discovered or composed experiments.

        A concept denotes states with a particular observable consequence of a
        test. Equivalent extensions are grouped, not arbitrarily renamed.
        """
        ext = {}
        for suffix in self.suffixes if experiments is None else tuple(dict.fromkeys(word(w, self.actions) for w in experiments)):
            groups = {}
            for state in range(len(self.outputs)):
                groups.setdefault(self.trace(suffix, start=state)[-1], []).append(state)
            for result, states in groups.items():
                key = tuple(states)
                ext.setdefault(key, []).append({'experiment': suffix, 'outcome': result})
        return {digest({'model': digest(self.record()), 'states': states}):
                {'states': states, 'definitions': tuple(definitions)}
                for states, definitions in ext.items()}

    def plan(self, history, goal_states, *, max_steps, work):
        if type(max_steps) is not int or max_steps < 0 or type(work) is not int or work < 1:
            raise ValueError('positive planning work grant and nonnegative horizon required')
        goal = frozenset(goal_states)
        if not goal or any(type(s) is not int or not 0 <= s < len(self.outputs) for s in goal):
            raise ValueError('unknown goal concept')
        start = self.state(history)
        queue = deque([(start, ())]); seen = {start}
        while queue:
            s, path = queue.popleft()
            if s in goal:
                return {'status': 'model_plan', 'actions': path, 'state': s}
            if len(path) == max_steps:
                continue
            for a, t in zip(self.actions, self.transitions[s]):
                if work <= 0:
                    return {'status': 'resource_exhausted', 'actions': None}
                work -= 1
                if t not in seen:
                    seen.add(t); queue.append((t, path + (a,)))
        return {'status': 'no_route_within_model_and_grant', 'actions': None}

    def transition_examples(self):
        """Derived development hypotheses for other native learners, not measurements."""
        return [((s, a), t) for s, row in enumerate(self.transitions)
                for a, t in zip(self.actions, row)]


class GroundingEpisode:
    """Resumable active observation-table inference, with a separate audit.

    The callback receives an experiment (action tuple) and returns all sensor
    observations, including the initial one. It must reset for every query.
    No hidden state, target rules, labels or equivalence oracle enter search.
    """
    def __init__(self, key, actions, *, seed=0, probes=96, prior_suffixes=()):
        if type(key) is not str or not key:
            raise ValueError('episode identity required')
        if not isinstance(actions, (tuple, list)) or not actions or any(type(a) is not str or not a or len(a) > 80 for a in actions) or len(set(actions)) != len(actions):
            raise ValueError('distinct opaque action tokens required')
        if type(probes) is not int or probes < 1:
            raise ValueError('positive development challenge count required')
        self.key = key; self.actions = tuple(actions); self.rng = random.Random(seed)
        self.probes = probes; self.prefixes = [()]; self.suffixes = list(dict.fromkeys([()] + [word(s, self.actions) for s in prior_suffixes]))
        self.cache = {}; self.audit_inputs = set(); self.events = []; self.candidate = None
        self.rejected_candidates = set(); self.rejected_development = set()
        self.scope = None; self.promoted = None; self.revision = 0; self.invalid = False
        self.query_count = 0; self.action_count = 0; self.search_work = 0
        self.status = 'unexplored'; self.reason = 'no observations'; self.rounds = 0

    def _record(self, event, **fields):
        self.events.append(deepcopy({'event': event, **fields}))

    def _measure(self, w, callback, grant, *, repeat=False):
        grant.tick(); self.search_work += 1
        if any(w[:i] in self.audit_inputs for i in range(len(w) + 1)):
            raise ResourceStop('experiment would reuse a sealed audit trajectory')
        if w in self.cache and not repeat:
            return self.cache[w]
        grant.measure(len(w)); self.query_count += 1; self.action_count += len(w)
        raw = callback(w)
        if not isinstance(raw, (tuple, list)) or len(raw) != len(w) + 1:
            raise ValueError('measurement must contain initial observation and one per action')
        result = tuple(data(v) for v in raw)
        # Reset consistency and determinism can be falsified by overlapping paths.
        for i in range(len(w) + 1):
            p = w[:i]; observed = self.cache.get(p)
            if observed is not None and observed != result[:i + 1]:
                self._record('measurement_conflict', experiment=w, prefix=p, prior=observed, received=result)
                self.invalid = True; self.promoted = None; self.candidate = None
                raise MeasurementConflict('reset, environment drift or stochastic measurement conflict')
        self.cache[w] = result
        for i in range(len(w)):
            p = w[:i]
            if p not in self.audit_inputs:
                self.cache.setdefault(p, result[:i + 1])
        self._record('measurement', experiment=w, observations=result, repeated=repeat)
        return result

    def _row(self, prefix, callback, grant):
        return tuple(self._measure(prefix + suffix, callback, grant)[-1] for suffix in self.suffixes)

    def _add_prefixes(self, w):
        for i in range(len(w) + 1):
            p = w[:i]
            if p not in self.prefixes:
                self.prefixes.append(p)

    def _table(self, callback, grant):
        while True:
            rows = {s: self._row(s, callback, grant) for s in self.prefixes}
            reps = {}
            for s, sig in rows.items():
                reps.setdefault(sig, s)
            next_rows = {}
            missing = None
            for s in self.prefixes:
                for a in self.actions:
                    t = s + (a,); sig = self._row(t, callback, grant); next_rows[t] = sig
                    if sig not in reps:
                        missing = t; break
                if missing is not None:
                    break
            if missing is not None:
                self._add_prefixes(missing); self._record('new_predictive_state', prefix=missing); continue
            distinction = None
            for s, t in combinations(self.prefixes, 2):
                grant.tick(); self.search_work += 1
                if rows[s] != rows[t]:
                    continue
                for a in self.actions:
                    r1, r2 = next_rows[s + (a,)], next_rows[t + (a,)]
                    if r1 != r2:
                        distinction = (a,) + next(e for e, u, v in zip(self.suffixes, r1, r2) if u != v); break
                if distinction is not None:
                    break
            if distinction is not None:
                self.suffixes.append(distinction); self._record('new_distinguishing_experiment', suffix=distinction); continue
            signatures = tuple(reps); ids = {sig: i for i, sig in enumerate(signatures)}
            return GroundedModel(self.actions, signatures, tuple(self.suffixes), tuple(sig[0] for sig in signatures),
                                 tuple(tuple(ids[next_rows[s + (a,)]] for a in self.actions) for s in reps.values()), ids[rows[()]])

    def _challenge(self, model, callback, grant):
        # First investigate learned state/action boundaries, then generate varied
        # action sequences. No evaluator answers or task-specific symbols.
        checks = []
        for s in self.prefixes:
            for a in self.actions:
                for suffix in self.suffixes:
                    w = s + (a,) + suffix
                    if w not in self.cache and w not in self.audit_inputs and len(w) <= grant.horizon:
                        checks.append(w)
        self.rng.shuffle(checks)
        for i in range(self.probes):
            grant.tick(); self.search_work += 1
            if i < len(checks):
                w = checks[i]
            else:
                # Scale the development probe depth with the discovered graph.
                depth = min(grant.horizon, max(2, 2 * len(model.outputs) + len(self.suffixes)))
                w = tuple(self.rng.choice(self.actions) for _ in range(self.rng.randint(1, depth)))
            if any(w[:j] in self.audit_inputs for j in range(len(w) + 1)):
                continue
            actual = self._measure(w, callback, grant, repeat=(i == 0 or i % 32 == 0))
            if model.trace(w) != actual:
                return w
        return None

    def learn(self, callback: Callable, grant: Grant):
        if self.invalid or self.scope is not None or self.promoted is not None:
            raise ValueError('invalid, frozen or promoted episode; use a fresh revision')
        self.candidate = None; self.status = 'investigating'
        try:
            while True:
                model = self._table(callback, grant); self.rounds += 1
                # An earlier counterexample may already be in the cache.
                bad = None
                for w, y in self.cache.items():
                    grant.tick(); self.search_work += 1
                    if model.trace(w) != y:
                        bad = w; break
                if bad is None:
                    bad = self._challenge(model, callback, grant)
                if bad is None:
                    self.candidate = model; self.status = 'candidate'; self.reason = 'development challenges consistent; independent audit required'
                    if model.behavior_digest() in self.rejected_candidates:
                        self.status = 'rejected_hypothesis'; self.reason = 'previously contradicted hypothesis; seek fresh discriminating evidence or alternative representation'
                    self._record('candidate', model=model.record()); return self.report()
                self._record('counterexample', experiment=bad, prediction=model.trace(bad), observation=self.cache[bad]); self._add_prefixes(bad)
        except ResourceStop as exc:
            self.status = 'resource_exhausted'; self.reason = str(exc)
        except MeasurementConflict as exc:
            self.invalid = True; self.status = 'measurement_conflict'; self.reason = str(exc)
        self._record('stop', status=self.status, reason=self.reason)
        return self.report()

    def report(self):
        return {'status': self.status, 'reason': self.reason, 'queries': self.query_count,
                'actions': self.action_count, 'search_work': self.search_work, 'rounds': self.rounds,
                'prefixes': len(self.prefixes), 'suffixes': tuple(self.suffixes),
                'states': None if self.candidate is None else len(self.candidate.outputs),
                'promoted': self.promoted is not None, 'revision': self.revision}

    def freeze(self):
        if self.invalid or self.candidate is None or self.scope is not None or self.promoted is not None:
            raise ValueError('no auditable draft')
        candidate = digest(self.candidate.record()); development = digest(sorted(self.cache.items()))
        behavior = self.candidate.behavior_digest()
        if behavior in self.rejected_candidates or development in self.rejected_development:
            raise ValueError('rejected hypothesis or unchanged development; do not shop against audits')
        self.scope = {'kind': 'predictive_grounding', 'episode': self.key, 'revision': self.revision,
                      'candidate': candidate, 'behavior': behavior, 'development': development,
                      'earlier_audits': digest(sorted(self.audit_inputs))}
        self._record('freeze', scope=self.scope.copy())
        return self.scope.copy()

    def audit(self, authority: Authority, receipts, *, minimum=3):
        if self.scope is None or self.candidate is None or self.invalid:
            raise ValueError('freeze an eligible draft first')
        if type(minimum) is not int or minimum < 3:
            raise ValueError('at least three audit experiments required')
        accepted = authority.verify(receipts, self.scope)
        keys = set(next(iter(accepted.values())))
        if len(keys) < minimum or any(set(r) != keys for r in accepted.values()):
            raise ValueError('audit sources must cover the same fresh experiments')
        if keys & (self.cache.keys() | self.audit_inputs) or any(
                any(w[:i] in self.audit_inputs for i in range(len(w))) for w in keys):
            raise ValueError('audit inputs must be disjoint from development and earlier audits')
        evidence = []
        for w in sorted(keys):
            w = word(w, self.actions); pred = self.candidate.trace(w)
            votes = {source: values[w] for source, values in accepted.items()}
            if any(type(y) is not tuple or len(y) != len(w) + 1 for y in votes.values()):
                raise ValueError('malformed audit trajectory')
            evidence.append({'experiment': w, 'prediction': pred, 'votes': votes,
                             'correct': all(y == pred for y in votes.values())})
        self.audit_inputs.update(keys)
        ok = all(r['correct'] for r in evidence)
        self._record('audit', scope=self.scope.copy(), receipts=receipts, evidence=evidence, promoted=ok)
        if not ok:
            self.rejected_candidates.add(self.scope['behavior']); self.rejected_development.add(self.scope['development'])
        self.scope = None
        if ok:
            self.promoted = self.candidate; self.status = 'promoted'; self.reason = 'scoped audit agreed; broader equivalence not established'
        else:
            self.candidate = None; self.status = 'audit_rejected'; self.reason = 'contradictory or disagreeing audit'; self.revision += 1
        return {'promoted': ok, 'evidence': evidence, 'reason': self.reason}

    def predict(self, history):
        return None if self.promoted is None else self.promoted.trace(history)

    def synthesize_transition(self, action, grant):
        """Ask the native adaptive synthesizer to compress a discovered graph.

        The examples are derived model predictions, not independent evidence.
        The resulting program is never promoted by this operation.
        """
        if self.promoted is None or action not in self.actions:
            raise ValueError('audited model and available action required')
        from .adaptive import Meter, synthesize
        column = self.actions.index(action)
        examples = {s: row[column] for s, row in enumerate(self.promoted.transitions)}
        meter = Meter(grant); candidates, details = synthesize(examples, {}, meter)
        result = {'status': 'unverified_derived_program' if candidates else 'no_derived_program',
                  'model': digest(self.promoted.record()), 'action': action,
                  'examples': list(examples.items()), 'candidates': tuple(candidates),
                  'evaluations': meter.used, 'details': details, 'promoted': False}
        self._record('derived_synthesis', **result); return result

    def concepts(self):
        return {} if self.promoted is None else self.promoted.concepts()

    def plan(self, history, concept, *, max_steps, work):
        if self.promoted is None:
            return {'status': 'unverified_world_model', 'actions': None}
        known = self.promoted.concepts()
        if concept not in known:
            raise ValueError('unknown scoped concept')
        return self.promoted.plan(history, known[concept]['states'], max_steps=max_steps, work=work)

    def monitor(self, experiment, callback, grant):
        """Check a promoted model with a fresh measurement and withdraw on conflict."""
        if self.promoted is None:
            raise ValueError('no promoted model to monitor')
        w = word(experiment, self.actions)
        if any(w[:i] in self.audit_inputs for i in range(len(w) + 1)):
            raise ValueError('audit input unavailable for monitoring')
        predicted = self.promoted.trace(w)
        try:
            actual = self._measure(w, callback, grant, repeat=True)
        except MeasurementConflict:
            self.status = 'withdrawn'; self.reason = 'inconsistent environment'; return False
        if actual != predicted:
            self._record('withdrawal', experiment=w, predicted=predicted, actual=actual)
            self.promoted = None; self.candidate = None; self.invalid = True
            self.status = 'withdrawn'; self.reason = 'fresh observation contradicts model'; return False
        return True

    def restart(self, *, seed=0):
        """Retain experimental vocabulary as proposals, not old truths."""
        if not self.invalid and self.status != 'withdrawn':
            raise ValueError('restart requires withdrawn or conflicting episode')
        return GroundingEpisode(f'{self.key}/revision-{self.revision + 1}', self.actions,
                                seed=seed, probes=self.probes, prior_suffixes=self.suffixes)


class ConceptLexicon:
    """Bounded word-to-experiment concept hypotheses, not natural language.

    Learn a token from positive and negative demonstrations. Preserve all
    compatible meanings; abstain when they disagree on a new history.
    The model's withdrawal invalidates every dependent binding.
    """
    def __init__(self, episode):
        if episode.promoted is None:
            raise ValueError('ground a world model before binding words')
        self.episode = episode; self.model = episode.promoted; self.bindings = {}
        self.examples = {}; self.scopes = {}; self.approved = set(); self.audit_inputs = {}; self.events = []
        self.catalog = {}; self.rejected = set()

    def _valid(self):
        return self.episode.promoted is self.model

    def fit(self, token, demonstrations):
        if not self._valid():
            raise ValueError('source model withdrawn')
        if type(token) is not str or not token:
            raise ValueError('opaque lexical token required')
        if token in self.scopes or token in self.approved:
            raise ValueError('binding frozen or audited')
        raw = [(word(w, self.model.actions), y) for w, y in demonstrations]
        if not raw or any(type(y) is not bool for _, y in raw):
            raise ValueError('positive/negative demonstrations required')
        observed = self.examples.setdefault(token, {})
        forbidden = self.audit_inputs.get(token, set())
        if len({w for w, _ in raw}) != len(raw) or any(w in observed or w in forbidden for w, _ in raw):
            raise ValueError('lexical examples must be fresh')
        examples = [(self.model.state(w), y) for w, y in raw]
        concepts = self.catalog.setdefault(token, self.model.concepts())
        previous = self.bindings.get(token, tuple(concepts))
        self.bindings[token] = tuple(k for k in previous if all((s in concepts[k]['states']) == y for s, y in examples))
        observed.update(raw); self.events.append({'event': 'word_observations', 'token': token, 'rows': raw, 'candidates': self.bindings[token]})
        return self.bindings[token]

    def expand(self, token, *, max_depth, work):
        """Compose new behavioral tests, deduplicated by their predicted state map.

        This is a model-relative hypothesis search, never independent evidence.
        All previously supplied development labels are checked again.
        """
        if not self._valid() or token not in self.examples or token in self.approved or token in self.scopes:
            raise ValueError('an unfrozen lexical investigation is required')
        if type(max_depth) is not int or max_depth < 1 or type(work) is not int or work < 1:
            raise ValueError('positive composition depth and work grants required')
        catalog = self.catalog[token]; n = len(self.model.outputs)
        start = tuple(range(n)); seen = {start}; q = deque([((), start)]); used = 0; experiments = []
        while q and used < work:
            w, effect = q.popleft()
            if len(w) >= max_depth:
                continue
            for index, a in enumerate(self.model.actions):
                if used >= work:
                    break
                used += 1; effect2 = tuple(self.model.transitions[state][index] for state in effect)
                if effect2 not in seen:
                    seen.add(effect2); w2 = w + (a,); experiments.append(w2); q.append((w2, effect2))
        new = self.model.concepts(experiments)
        for key, definition in new.items():
            if key not in catalog:
                catalog[key] = definition
        examples = [(self.model.state(w), y) for w, y in self.examples[token].items()]
        self.bindings[token] = tuple(k for k, v in catalog.items() if all((s in v['states']) == y for s, y in examples))
        report = {'token': token, 'work': used, 'experiments': experiments, 'concepts': len(catalog),
                  'candidates': self.bindings[token], 'frontier_remaining': bool(q)}
        self.events.append({'event': 'word_representation_expansion', **deepcopy(report)})
        return report

    def propose(self, token, *, max_steps, work):
        """Find a reachable history that distinguishes surviving meanings."""
        if not self._valid() or token not in self.bindings or token in self.scopes or token in self.approved:
            raise ValueError('unfrozen lexical investigation required')
        if type(max_steps) is not int or max_steps < 0 or type(work) is not int or work < 1:
            raise ValueError('positive inquiry work and nonnegative horizon required')
        options = self.bindings[token]; catalog = self.catalog[token]; forbidden = self.examples[token].keys() | self.audit_inputs.get(token, set())
        queue = deque([(self.model.initial, ())]); seen = {self.model.initial}; best = None; score = 0
        while queue and work > 0:
            state, history = queue.popleft(); work -= 1
            yes = sum(state in catalog[key]['states'] for key in options); disagreement = yes * (len(options) - yes)
            if disagreement > score and history not in forbidden:
                best, score = history, disagreement
            if len(history) < max_steps:
                for a, t in zip(self.model.actions, self.model.transitions[state]):
                    if t not in seen:
                        seen.add(t); queue.append((t, history + (a,)))
        report = None if best is None else {'experiment': best, 'disagreement': score, 'candidate_count': len(options)}
        self.events.append({'event': 'word_query', 'token': token, 'proposal': report})
        return report

    def draft_predict(self, token, history):
        if not self._valid() or not self.bindings.get(token):
            return None
        state = self.model.state(history); concepts = self.catalog[token]
        votes = {state in concepts[k]['states'] for k in self.bindings[token]}
        return next(iter(votes)) if len(votes) == 1 else None

    def freeze(self, token):
        if not self._valid() or not self.bindings.get(token) or token in self.approved or token in self.scopes:
            raise ValueError('no auditable lexical hypothesis')
        if (token, digest(sorted(self.bindings[token]))) in self.rejected:
            raise ValueError('previously rejected meanings; no repeated audit shopping')
        scope = {'kind': 'grounded_lexical_predicate', 'episode': self.episode.key,
                 'revision': self.episode.revision, 'model': digest(self.model.record()),
                 'token': token, 'candidates': digest(sorted(self.bindings[token])),
                 'examples': digest(sorted(self.examples[token].items())),
                 'earlier_audits': digest(sorted(self.audit_inputs.get(token, ())))}
        self.scopes[token] = scope
        self.events.append({'event': 'word_freeze', 'scope': scope.copy()})
        return scope.copy()

    def audit(self, token, authority, receipts, *, minimum=3):
        if not self._valid() or token not in self.scopes:
            raise ValueError('no frozen lexical hypothesis')
        if type(minimum) is not int or minimum < 3:
            raise ValueError('at least three lexical audit experiments required')
        scope = self.scopes[token]; accepted = authority.verify(receipts, scope)
        keys = set(next(iter(accepted.values())))
        previous = self.audit_inputs.setdefault(token, set())
        if len(keys) < minimum or any(set(rows) != keys for rows in accepted.values()) or keys & (self.examples[token].keys() | previous):
            raise ValueError('lexical audit requires matching fresh inputs')
        evidence = []
        for w in sorted(keys):
            w = word(w, self.model.actions); pred = self.draft_predict(token, w)
            votes = {source: values[w] for source, values in accepted.items()}
            if any(type(y) is not int or y not in (0, 1) for y in votes.values()):
                raise ValueError('lexical label must be 0 or 1')
            evidence.append({'experiment': w, 'prediction': pred, 'votes': votes,
                             'correct': pred is not None and all(int(pred) == y for y in votes.values())})
        previous.update(keys); ok = all(r['correct'] for r in evidence)
        if ok:
            self.approved.add(token)
        else:
            self.rejected.add((token, scope['candidates']))
        del self.scopes[token]
        self.events.append({'event': 'word_audit', 'scope': scope, 'receipts': receipts, 'evidence': evidence, 'promoted': ok})
        return {'promoted': ok, 'evidence': evidence}

    def predict(self, token, history):
        if token not in self.approved:
            return None
        return self.draft_predict(token, history)

    def plan(self, token, history, *, max_steps, work):
        if not self._valid() or token not in self.approved or len(self.bindings.get(token, ())) != 1:
            return {'status': 'ambiguous_unverified_or_withdrawn_meaning', 'actions': None}
        concept = self.catalog[token][self.bindings[token][0]]
        return self.model.plan(history, concept['states'], max_steps=max_steps, work=work)

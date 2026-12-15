"""Authored cumulative-development experiment with evidence-matched controls.

Static binary channel selection, parity and interlock predicates are abstract
engineering triage tasks, not physical measurements. No external inference.
"""
from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from functools import partial
from itertools import combinations, product
from random import Random
from time import perf_counter_ns, process_time_ns
from typing import Any

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from ix_blackfox.authority_crypto.encoding import canonical_bytes, digest
from ix_blackfox.engineering.cognition import AcquisitionJob, CognitiveLab
from ix_blackfox.engineering.contracts import Observation, detached
from ix_blackfox.engineering.development import develop
from ix_blackfox.engineering.recovery import propose_raw_recovery
from ix_blackfox.engineering.verification import accept, assess
from ix_zero.cumulative_v10 import Trace, fit, fit_raw_tree


@dataclass(frozen=True, slots=True)
class Task:
    name: str
    slots: int
    predicate: Callable[[list[int]], int]


ANCHOR = Task('channel', 1, lambda v: v[0])
TASKS = (Task('pair_disagreement', 2, lambda v: sum(v) % 2),
         Task('triple_disagreement', 3, lambda v: sum(v) % 2),
         Task('dual_interlock', 2, lambda v: int(all(v))),
         Task('majority', 3, lambda v: int(sum(v) >= 2)))


def cohort(task: Task, layout: tuple[int, ...], tag: str, seed: int) -> tuple[Observation, ...]:
    states = list(product((0, 1), repeat=3 * task.slots))
    Random(seed).shuffle(states)
    return tuple(Observation(f'{tag}-{i}', p, task.predicate([
        p[j + layout[1 + p[j + layout[0]]]] for j in range(0, len(p), 3)]))
        for i, p in enumerate(states))


def _job(task: Task, layout: tuple[int, ...], seed: int, epoch: int) -> AcquisitionJob:
    tag = f'{seed}-{task.name}-{epoch}'
    return AcquisitionJob(cohort(task, layout, tag + '-source', seed + epoch),
                          cohort(task, layout, tag + '-calibration', seed + epoch + 100),
                          2 * task.slots)


class Reader:
    """Independent static read accounting for the conventional controls."""

    def __init__(self, ports: tuple[int, ...], budget: int) -> None:
        self.ports = ports
        self.budget = budget
        self.observed: dict[int, int] = {}

    def read(self, index: int) -> int | None:
        if index not in self.observed and len(self.observed) < self.budget:
            self.observed[index] = self.ports[index]
        return self.observed.get(index)

    def vector(self) -> list[int | None]:
        return [self.observed.get(i) for i in range(len(self.ports))]


def _tree(program: Any, reader: Reader, *, offset: int = 0) -> int | None:
    if program is None:
        return None
    q = program['tree']
    while q[0] == 'probe':
        _, slot, port = q[1]
        v = reader.read(offset + 3 * slot + port)
        if v is None:
            return None
        q = q[2 + v]
    return int(q[1])


def _raw_features(slots: int) -> tuple[tuple[str, int, int], ...]:
    return tuple(('raw', i, j) for i in range(slots) for j in range(3))


def _raw_fit(matrix: list[list[int | None]], rows: tuple[Observation, ...]) -> tuple[Any, Any]:
    result: tuple[Any, Any] = fit_raw_tree(matrix, [r.reference for r in rows],
        _raw_features(len(rows[0].ports) // 3), allow_missing=True)
    return result


def _score(rows: list[dict[str, Any]]) -> dict[str, int]:
    return {'correct': sum(r['value'] is not None and r['value'] == r['reference'] for r in rows),
            'wrong': sum(r['value'] is not None and r['value'] != r['reference'] for r in rows),
            'withheld': sum(r['value'] is None for r in rows),
            'raw_reads': sum(r['raw_reads'] for r in rows)}


def _raw_eval(program: Any, rows: tuple[Observation, ...], budget: int) -> list[dict[str, Any]]:
    out = []
    for row in rows:
        reader = Reader(row.ports, budget)
        value = _tree(program, reader)
        out.append({'episode': row.episode, 'value': value, 'reference': row.reference,
                    'raw_reads': len(reader.observed), 'observed': reader.vector()})
    return out


def _raw_control(job: AcquisitionJob, targets: tuple[Observation, ...], *, mode: str,
                 anchor: Any = None, replay: list[Any] | None = None) -> dict[str, Any]:
    """Exact DP raw-tree fit with fixed, adaptive-prior, or replay source policy."""
    start, cpu = perf_counter_ns(), process_time_ns()
    budget = job.budget
    assert budget is not None
    matrix = []
    for i, row in enumerate(job.source):
        reader = Reader(row.ports, budget)
        if mode == 'adaptive_prior':
            # A conventional adaptive tree was itself learned on the anchor.
            # It is used only to choose observations, never as a derived feature.
            for slot in range(job.arity):
                _tree(anchor, reader, offset=3 * slot)
        elif mode == 'fixed':
            for slot in range(job.arity):
                for port in range(2):
                    reader.read(3 * slot + port)
        elif mode == 'replay':
            assert replay is not None
            record = replay[i]
            if record['episode'] != row.episode or record['reference'] != row.reference:
                raise ValueError('source replay mismatch')
            for receipt in record['trace']['receipts']:
                index = 3 * receipt['slot'] + receipt['port']
                if reader.read(index) != receipt['value']:
                    raise ValueError('source replay receipt mismatch')
        else:
            raise ValueError('unknown control')
        matrix.append(reader.vector())
    model, work = _raw_fit(matrix, job.source)
    checks = _raw_eval(model, job.calibration, budget)
    admitted = model is not None and _score(checks)['correct'] == len(checks)
    predictions = _raw_eval(model if admitted else None, targets, budget)
    result: dict[str, Any] = detached({'mode': mode, 'program': model, 'work': work, 'admitted': admitted,
        'source': [{'episode': r.episode, 'observed': m, 'reference': r.reference}
                   for r, m in zip(job.source, matrix, strict=True)],
        'calibration': checks, 'target': predictions,
        'source_raw_reads': sum(v is not None for row in matrix for v in row),
        'source_reference_labels': len(job.source), 'calibration_reference_labels': len(job.calibration),
        'calibration_score': _score(checks), 'target_score': _score(predictions),
        'wall_ns': perf_counter_ns() - start, 'cpu_ns': process_time_ns() - cpu})
    return result


def _fixed_upper_bound(job: AcquisitionJob) -> dict[str, Any]:
    """Diagnostic oracle: even using all source labels, can any fixed subset fit?"""
    assert job.budget is not None
    tested = consistent = 0
    for inds in combinations(range(3 * job.arity), job.budget):
        tested += 1
        table: dict[tuple[int, ...], int | None] = {}
        for row in job.source:
            x = tuple(row.ports[i] for i in inds)
            if x in table and table[x] != row.reference:
                break
            table[x] = row.reference
        else:
            consistent += 1
    return {'subsets_tested': tested, 'consistent_subsets': consistent,
            'note': 'Oracle diagnostic only, not a cost-matched training arm.'}


def _zero_eval(bank: dict[str, Any], model: Any, rows: tuple[Observation, ...], budget: int,
               *, sham: tuple[str, ...] = ()) -> list[dict[str, Any]]:
    out = []
    for row in rows:
        trace = Trace(row.episode, len(row.ports) // 3,
                      lambda i, j, row=row: row.ports[3*i+j], bank, budget=budget, sham=sham)
        value = trace.evaluate(model) if model is not None else None
        snapshot = trace.snapshot()
        out.append({'episode': row.episode, 'value': value, 'reference': row.reference,
                    'raw_reads': len(snapshot['receipts']), 'trace': snapshot})
    return out


def _ablation(record: dict[str, Any], prior: dict[str, Any], pair: str,
              targets: tuple[Observation, ...], budget: int) -> dict[str, Any]:
    """Paired feature removal/restoration on the exact acquired source matrix.

    Not a claim of independent source generation: all arms share the observed
    raw receipts. The sham exposes a zero instead of the tool's true output.
    """
    fs = record['features']
    drop = {i for i, f in enumerate(fs) if f[0] == 'call' and f[1] == pair}
    if not drop:
        raise ValueError('missing prior capability')
    source = record['source']
    labels = [r['reference'] for r in source]
    result: dict[str, Any] = {}
    for mode in ('intact', 'removed', 'restored', 'sham'):
        selected = [i for i in range(len(fs)) if mode != 'removed' or i not in drop]
        matrix = [[0 if mode == 'sham' and i in drop and r['features'][i] is not None
                   else r['features'][i] for i in selected] for r in source]
        p, work = fit(matrix, labels, [fs[i] for i in selected])
        # Removed programs must not have the removed capability available.
        bank = {k: v for k, v in prior.items() if mode != 'removed' or k != pair}
        predictions = _zero_eval(bank, p, targets, budget, sham=(pair,) if mode == 'sham' else ())
        result[mode] = {'program': detached(p), 'work': work, 'score': _score(predictions),
                        'target': predictions}
    return {'removed_identity': pair, 'source_matrix_digest': digest(source),
            'arms': result, 'authorization': False}


def _attempt_cost(record: dict[str, Any]) -> dict[str, int]:
    return {'source_raw_reads': sum(len(r['trace']['receipts']) for r in record['source']),
            'calibration_raw_reads': sum(len(r['trace']['receipts']) for r in record['validation']),
            'source_reference_labels': len(record['source']),
            'calibration_reference_labels': len(record['validation']),
            'source_tool_calls': sum(len(r['trace']['calls']) for r in record['source']),
            'search_candidates': record['work']['candidates'], 'row_checks': record['work']['row_checks']}


def run_trial(seed: int, layout: tuple[int, ...]) -> dict[str, Any]:
    if tuple(sorted(layout)) != (0, 1, 2):
        raise ValueError('layout')
    lab = CognitiveLab()
    a = _job(ANCHOR, layout, seed, 0)
    begin, cpu = perf_counter_ns(), process_time_ns()
    anchor = lab.acquire_instrument('channel', list(a.source), list(a.calibration))
    if anchor['tool'] is None:
        raise ValueError('anchor acquisition failed')
    anchor_time = {'wall_ns': perf_counter_ns() - begin, 'cpu_ns': process_time_ns() - cpu}
    begin, cpu = perf_counter_ns(), process_time_ns()
    development = develop(lab, {t.name: partial(_job, t, layout, seed) for t in TASKS})
    elapsed = {'wall_ns': perf_counter_ns() - begin, 'cpu_ns': process_time_ns() - cpu}
    candidate = lab.candidate()
    bank = candidate['payload']['bank']
    aliases = candidate['payload']['aliases']
    tasks = {t.name: t for t in (ANCHOR, *TASKS)}
    independent = {n: list(cohort(tasks[n], layout, f'{seed}-verify-{n}', seed + 900)) for n in aliases}
    key = Ed25519PrivateKey.generate()
    assessment = assess(candidate, independent, key)
    if not accept(candidate, assessment, key.public_key()):
        raise ValueError('independent candidate assessment failed')
    # A separately authored conventional learner receives the same anchor
    # static state inventory, not the acquired Zero program or target labels.
    begin, cpu = perf_counter_ns(), process_time_ns()
    conventional_anchor, control_anchor_work = _raw_fit([list(r.ports) for r in a.source], a.source)
    control_anchor_checks = _raw_eval(conventional_anchor, a.calibration, 2)
    if _score(control_anchor_checks)['correct'] != len(a.calibration):
        raise ValueError('control anchor calibration failed')
    control_anchor_cost = {'source_raw_reads': 3 * len(a.source), 'source_reference_labels': len(a.source),
                           'calibration_score': _score(control_anchor_checks),
                           'calibration_reference_labels': len(a.calibration),
                           'wall_ns': perf_counter_ns() - begin, 'cpu_ns': process_time_ns() - cpu}
    # Score each distinct task once on fresh clones of all states, regardless
    # of how many retries Zero required. Count all retries in its cost ledger.
    controls: dict[str, Any] = {}
    targets: dict[str, Any] = {}
    costs: dict[str, int] = {}
    for t in TASKS:
        first = _job(t, layout, seed, 0)
        target = cohort(t, layout, f'{seed}-target-{t.name}', seed + 1000)
        identity = aliases.get(t.name)
        targets[t.name] = _zero_eval(bank, bank[identity]['program'] if identity else None,
                                    target, 2*t.slots)
        controls[t.name] = {
            'fixed': _raw_control(first, target, mode='fixed'),
            'adaptive_prior': _raw_control(first, target, mode='adaptive_prior', anchor=conventional_anchor),
            'evidence_replay': _raw_control(first, target, mode='replay',
                replay=development['rounds'][0]['attempts'][t.name]['source']),
            'fixed_oracle': _fixed_upper_bound(first)}
    for epoch in development['rounds']:
        for record in epoch['attempts'].values():
            for name, value in _attempt_cost(record).items():
                costs[name] = costs.get(name, 0) + value
    pair = aliases['pair_disagreement']
    triple_round = next(r for r in development['rounds'] if 'triple_disagreement' in r['admitted'])
    prior = {k: bank[k] for k in triple_round['prior_aliases'].values()}
    ablation = _ablation(triple_round['attempts']['triple_disagreement'], prior, pair,
                         cohort(tasks['triple_disagreement'], layout, f'{seed}-ablation', seed + 1001), 6)
    # Conventional recovery reuses the last failed source trace, not new raw
    # source measurements. Keep both candidate versions and separate method attribution.
    recovery = propose_raw_recovery(candidate, assessment, key.public_key(), 'majority',
        cohort(tasks['majority'], layout, f'{seed}-recovery-calibration', seed + 1200), budget=6)
    hybrid = recovery['candidate']
    if hybrid is None:
        raise ValueError('conventional recovery failed in declared experiment')
    hybrid_refs = {n: list(cohort(tasks[n], layout, f'{seed}-hybrid-verify-{n}', seed + 1201))
                   for n in hybrid['payload']['aliases']}
    hybrid_assessment = assess(hybrid, hybrid_refs, key)
    hybrid_accepted = accept(hybrid, hybrid_assessment, key.public_key())
    if not hybrid_accepted:
        raise ValueError('hybrid candidate assessment failed')
    hybrid_program = hybrid['payload']['bank'][hybrid['payload']['aliases']['majority']]['program']
    hybrid_target = _raw_eval(hybrid_program,
        cohort(tasks['majority'], layout, f'{seed}-hybrid-target', seed + 1202), 6)
    # Changed reference regime is intentionally incompatible with the earlier
    # calibration. Monitor uses a fresh labeled host observation and blocks
    # the affected dependency chain. It does not discover source trust.
    shift = (layout[0], layout[2], layout[1])
    shifted = {n: list(cohort(tasks[n], shift, f'{seed}-shift-{n}', seed + 901)) for n in aliases}
    changed = assess(candidate, shifted, key)
    contradiction = next(r for r in changed['body']['checks']['channel'] if r['reference'] != r['value'])
    monitor = lab.monitor('channel', Observation(f'{seed}-monitor', tuple(contradiction['ports']), contradiction['reference']))
    remaining = lab.candidate()['payload']['aliases']
    blocked = lab.predict('triple_disagreement', Observation(f'{seed}-blocked', (0,)*9), budget=6)
    summary = {'round_admissions': [r['admitted'] for r in development['rounds']],
               'pending': development['pending'], 'stop_reason': development['status'],
               'independent_checks': sum(len(v) for v in assessment['body']['checks'].values()),
               'zero_target': {n: _score(rows) for n, rows in targets.items()},
               'control_target': {n: {m: v['target_score'] for m, v in modes.items() if m != 'fixed_oracle'}
                                  for n, modes in controls.items()},
               'zero_cost_all_attempts': costs, 'zero_anchor_receipts': anchor['source_receipts'],
               'zero_anchor_validation_receipts': sum(len(r) for r in anchor['validation']),
               'control_anchor_cost': control_anchor_cost,
               'serialized_candidate_bytes': len(canonical_bytes(candidate)),
               'serialized_bank_bytes': len(canonical_bytes(bank)),
               'ablation': {n: v['score'] for n, v in ablation['arms'].items()},
               'hybrid_recovery_target': _score(hybrid_target),
               'hybrid_independent_checks': sum(len(v) for v in hybrid_assessment['body']['checks'].values()),
               'hybrid_additional_source_reads': recovery['report']['additional_source_raw_reads'],
               'hybrid_assessment_accepted': hybrid_accepted,
               'shift_accepted': accept(candidate, changed, key.public_key()),
               'remaining_after_monitor': sorted(remaining), 'blocked_prediction': blocked['value'],
               'authorization': False}
    result: dict[str, Any] = detached({'seed': seed, 'layout': layout, 'anchor': anchor, 'anchor_time': anchor_time,
                     'development': development, 'development_time': elapsed, 'candidate': candidate,
                     'assessment': assessment, 'verifier_public_key': key.public_key().public_bytes_raw().hex(),
                     'controls': controls, 'control_anchor': {'program': conventional_anchor,
                        'work': control_anchor_work, 'checks': control_anchor_checks},
                     'targets': targets, 'ablation': ablation, 'changed_assessment': changed,
                     'recovery': {'report': recovery['report'], 'candidate_digest': hybrid['digest'],
                        'event': hybrid['payload']['events'][-1], 'tool': hybrid['payload']['bank'][hybrid['payload']['aliases']['majority']],
                        'assessment': hybrid_assessment, 'target': hybrid_target},
                     'monitor': monitor, 'blocked': blocked, 'summary': summary})
    return result


def run_campaign(trials: int = 1) -> dict[str, Any]:
    if type(trials) is not int or not 1 <= trials <= 2:
        raise ValueError('trial cap')
    layouts = ((0, 1, 2), (2, 0, 1))
    runs = [run_trial(20261215 + i, layouts[i]) for i in range(trials)]
    return {'schema': 'wave20.development-campaign.v1', 'runs': runs,
            'summary': [r['summary'] for r in runs], 'authorization': False}

"""Experimental conventional recovery using already acquired source evidence.

This does not rewrite Zero's learner, its accepted bank or its authority. A
separate candidate is produced for independent assessment and human admission.
The source receipts establish internal consistency, not sensor authenticity.
"""
from __future__ import annotations

from copy import deepcopy
from itertools import product
from typing import Any

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

from ix_blackfox.authority_crypto.encoding import digest
from ix_blackfox.engineering.contracts import Observation, detached
from ix_blackfox.engineering.verification import accept, evaluate
from ix_zero.cumulative_v10 import fit_raw_tree


def _episodes(value: Any, out: set[str]) -> None:
    if isinstance(value, dict):
        if isinstance(value.get('episode'), str):
            out.add(value['episode'])
        for item in value.values():
            _episodes(item, out)
    elif isinstance(value, list):
        for item in value:
            _episodes(item, out)


def _source(record: dict[str, Any], budget: int) -> tuple[list[list[int | None]], list[int]]:
    """Only observed raw receipts, never hidden ports or derived feature values."""
    width = 3 * record['arity']
    matrix: list[list[int | None]] = []
    labels: list[int] = []
    episodes: set[str] = set()
    if width not in (3, 6, 9) or not 1 <= len(record['source']) <= 512:
        raise ValueError('source bounds')
    for row in record['source']:
        episode, label, trace = row['episode'], row['reference'], row['trace']
        if (not isinstance(episode, str) or episode in episodes or type(label) is not int
                or label not in (0, 1) or trace is None or trace['episode'] != episode
                or trace['budget'] != budget or len(trace['receipts']) > budget):
            raise ValueError('invalid source trace')
        episodes.add(episode)
        values: list[int | None] = [None] * width
        prev = '0' * 64
        seen: set[int] = set()
        for seq, receipt in enumerate(trace['receipts']):
            if (set(receipt) != {'episode', 'seq', 'slot', 'port', 'value', 'previous', 'digest'}
                    or receipt['episode'] != episode or receipt['seq'] != seq or receipt['previous'] != prev
                    or receipt['digest'] != digest({k: v for k, v in receipt.items() if k != 'digest'})
                    or type(receipt['slot']) is not int or not 0 <= receipt['slot'] < width // 3
                    or type(receipt['port']) is not int or not 0 <= receipt['port'] < 3
                    or type(receipt['value']) is not int or receipt['value'] not in (0, 1)):
                raise ValueError('invalid receipt')
            index = 3 * receipt['slot'] + receipt['port']
            if index in seen:
                raise ValueError('duplicate raw receipt')
            seen.add(index)
            values[index] = receipt['value']
            prev = receipt['digest']
        matrix.append(values)
        labels.append(label)
    return matrix, labels


def _bounded_tree(tree: Any, row: Observation, budget: int) -> tuple[int | None, int]:
    """Independent read-budget replay of a conventional raw decision tree."""
    q = tree
    seen: set[int] = set()
    while q[0] == 'probe':
        _, slot, port = q[1]
        index = 3 * slot + port
        if index in seen or not 0 <= index < len(row.ports):
            raise ValueError('invalid raw tree')
        if len(seen) == budget:
            return None, len(seen)
        seen.add(index)
        q = q[2 + row.ports[index]]
    return int(q[1]), len(seen)


def propose_raw_recovery(candidate: dict[str, Any], assessment: dict[str, Any],
                         verifier: Ed25519PublicKey, name: str,
                         calibration: tuple[Observation, ...], *, budget: int) -> dict[str, Any]:
    """Fit one failed task from a verified experimental snapshot's raw evidence.

    Calibration can reject but never select an alternate model. The caller must
    separately assess the entire returned candidate using fresh references, and
    obtain the ordinary operator decision before operational eligibility. No
    automatic mutation, authority, dispatch, or new source measurements occur.
    """
    if not accept(candidate, assessment, verifier):
        raise ValueError('prior assessment rejected')
    if not name.isascii() or not name.isidentifier() or len(name) > 48:
        raise ValueError('invalid task name')
    payload = candidate['payload']
    if name in payload['aliases'] or len(payload['bank']) >= 12:
        raise ValueError('recovery inventory')
    records = [event['record'][name] for event in payload['events']
               if event['kind'] == 'acquisition_round' and name in event['record']]
    if not records or records[-1]['tool'] is not None:
        raise ValueError('no failed acquisition')
    record = records[-1]
    width = 3 * record['arity']
    if type(budget) is not int or not 0 <= budget <= width:
        raise ValueError('invalid recovery budget')
    if not 1 <= len(calibration) <= 512:
        raise ValueError('calibration bounds')
    used: set[str] = set()
    _episodes(payload['events'], used)
    _episodes(assessment['body']['checks'], used)
    for row in calibration:
        if row.episode in used or len(row.ports) != width or row.reference is None:
            raise ValueError('calibration replay or scope mismatch')
        used.add(row.episode)
    matrix, labels = _source(record, budget)
    fs = tuple(('raw', i, j) for i in range(width // 3) for j in range(3))
    p, work = fit_raw_tree(matrix, labels, fs, allow_missing=True)
    p = detached(p)
    checks = []
    for row in calibration:
        value, reads = _bounded_tree(p['tree'], row, budget) if p is not None else (None, 0)
        checks.append({'episode': row.episode, 'ports': list(row.ports), 'reference': row.reference,
                       'value': value, 'raw_reads': reads})
    # Prove the declared probe cap on all finite inputs without querying labels.
    bounded = p is not None and all(_bounded_tree(p['tree'], Observation('budget-check', ports), budget)[0] is not None
                                   for ports in product((0, 1), repeat=width))
    accepted = bounded and all(r['value'] == r['reference'] for r in checks)
    body: dict[str, Any] = {'name': name, 'method': 'conventional_exact_raw_tree',
        'source_candidate': candidate['digest'], 'source_attempt': digest(record),
        'source_reference_labels': len(labels), 'additional_source_raw_reads': 0,
        'work': detached(work), 'calibration': checks, 'program': p,
        'budget': budget, 'exhaustive_probe_bound': bounded, 'authorization': False}
    if not accepted:
        return {'status': 'withheld', 'candidate': None, 'report': body, 'authorization': False}
    new = deepcopy(payload)
    tool = {'arity': width // 3, 'program': p, 'source': digest(record['source']), 'validation': digest(checks)}
    identity = digest(tool)
    new['bank'][identity] = dict(tool, identity=identity)
    new['aliases'][name] = identity
    # Replay the new program with the separate BlackFox interpreter before
    # returning it. Independent signed exhaustive assessment is still required.
    if any(evaluate(new['bank'], identity, row.ports) != row.reference for row in calibration):
        raise ValueError('independent calibration replay failed')
    event = {'seq': len(new['events']), 'kind': 'conventional_recovery', 'record': body,
             'previous': new['events'][-1]['digest']}
    new['events'].append(dict(event, digest=digest(event)))
    return {'status': 'experimental_proposal', 'candidate': {'payload': new, 'digest': digest(new)},
            'report': body, 'authorization': False}

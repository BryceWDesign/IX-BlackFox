"""Detached finite static verification, not operational authorization."""
from __future__ import annotations

from itertools import product
from typing import Any

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import (
    Ed25519PrivateKey,
    Ed25519PublicKey,
)

from ix_blackfox.authority_crypto.encoding import canonical_bytes, digest
from ix_blackfox.engineering.contracts import Observation


def evaluate(bank: dict[str, Any], key: str, ports: tuple[int, ...]) -> int | None:
    """Replay closed tables and raw trees independently of Zero's interpreter."""
    Observation('verification-input', ports)
    def visit(identity: str, slots: tuple[int, ...], active: frozenset[str]) -> int | None:
        if identity in active or len(active) >= 12 or identity not in bank:
            raise ValueError("invalid dependency")
        tool = bank[identity]
        if set(tool) != {'arity', 'program', 'source', 'validation', 'identity'} or digest({k: v for k, v in tool.items() if k != 'identity'}) != identity or tool['identity'] != identity:
            raise ValueError("invalid tool digest")
        if type(tool['arity']) is not int or tool['arity'] != len(slots):
            raise ValueError("invalid arity")
        program = tool['program']
        if program['kind'] == 'tree':
            if set(program) != {'kind', 'instrument'} or len(slots) != 1:
                raise ValueError('invalid instrument scope')
            instrument = program['instrument']
            if (set(instrument) != {'program', 'actions', 'depth', 'source', 'validation_digest', 'validation', 'admitted', 'identity'}
                    or digest({k: v for k, v in instrument.items() if k != 'identity'}) != instrument['identity']
                    or instrument['admitted'] is not True or instrument['source'] != tool['source']
                    or instrument['validation_digest'] != tool['validation']):
                raise ValueError('invalid instrument lineage')
            actions = instrument['actions']
            depth = instrument['depth']
            validation = instrument['validation']
            if (not isinstance(actions, list) or len(actions) != 3 or len(set(actions)) != 3
                    or any(not isinstance(a, str) or not a or len(a) > 64 for a in actions)
                    or type(depth) is not int or not 1 <= depth <= 3
                    or set(validation) != {'correct', 'wrong', 'withheld'}
                    or any(type(n) is not int or n < 0 for n in validation.values())
                    or not 1 <= validation['correct'] <= 128 or validation['wrong'] or validation['withheld']):
                raise ValueError('invalid instrument contract')
            def instrument_walk(node: Any, remaining: int) -> int | None:
                if not isinstance(node, list):
                    raise ValueError('invalid instrument node')
                if len(node) == 2 and node[0] == 'emit' and (node[1] is None or (type(node[1]) is int and node[1] in (0, 1))):
                    return None if node[1] is None else int(node[1])
                if len(node) != 4 or node[0] != 'probe' or remaining == 0 or node[1] not in actions:
                    raise ValueError('invalid instrument instruction')
                zero = instrument_walk(node[2], remaining - 1)
                one = instrument_walk(node[3], remaining - 1)
                return one if ports[slots[0] * 3 + actions.index(node[1])] else zero
            return instrument_walk(instrument['program'], depth)
        if program['kind'] == 'raw_tree':
            if set(program) != {'kind', 'tree'}:
                raise ValueError('invalid raw tree shape')
            def walk(node: Any, seen: frozenset[tuple[int, int]]) -> int:
                if not isinstance(node, list):
                    raise ValueError('invalid raw tree node')
                if len(node) == 2 and node[0] == 'emit' and type(node[1]) is int and node[1] in (0, 1):
                    return int(node[1])
                if len(node) != 4 or node[0] != 'probe' or not isinstance(node[1], list) or len(node[1]) != 3:
                    raise ValueError('invalid raw tree branch')
                kind, slot, port = node[1]
                if kind != 'raw' or type(slot) is not int or not 0 <= slot < len(slots) or type(port) is not int or not 0 <= port < 3 or (slot, port) in seen:
                    raise ValueError('invalid raw tree probe')
                # Check both branches, not merely the one reached by this input.
                next_seen = seen | {(slot, port)}
                zero = walk(node[2], next_seen)
                one = walk(node[3], next_seen)
                return one if ports[3 * slots[slot] + port] else zero
            return walk(program['tree'], frozenset())
        if program['kind'] != 'table' or set(program) != {'kind', 'features', 'rows'} or not 1 <= len(program['features']) <= 2 or not 1 <= len(program['rows']) <= 4:
            raise ValueError("unsupported program")
        values: list[int | None] = []
        for feature in program['features']:
            kind, a, b = feature
            if kind == 'raw' and type(a) is int and 0 <= a < len(slots) and type(b) is int and 0 <= b < 3:
                values.append(ports[slots[a] * 3 + b])
            elif kind == 'call' and isinstance(a, str) and isinstance(b, list) and 1 <= len(b) <= len(slots) and all(type(i) is int and 0 <= i < len(slots) for i in b) and len(set(b)) == len(b):
                values.append(visit(a, tuple(slots[i] for i in b), active | {identity}))
            else:
                raise ValueError("invalid feature")
        if None in values:
            return None
        table: dict[tuple[int, ...], int] = {}
        for row, value in program['rows']:
            if len(row) != len(values) or any(type(i) is not int or i not in (0, 1) for i in row) or type(value) is not int or value not in (0, 1) or tuple(row) in table:
                raise ValueError("invalid table")
            table[tuple(row)] = value
        return table.get(tuple(v for v in values if v is not None))
    return visit(key, tuple(range(len(ports) // 3)), frozenset())


def assessment_body(candidate: dict[str, Any], cohorts: dict[str, list[Observation]]) -> dict[str, Any]:
    """Replay verifier-owned exhaustive references, disjoint episode identities."""
    payload = candidate['payload']
    if set(candidate) != {'payload', 'digest'} or set(payload) != {'schema', 'bank', 'aliases', 'events', 'authorization'} or candidate['digest'] != digest(payload) or payload['schema'] != 'wave20.candidate.v1' or payload['authorization'] is not False:
        raise ValueError("invalid candidate")
    bank, aliases = payload['bank'], payload['aliases']
    if not 1 <= len(bank) <= 12 or not aliases or set(aliases) != set(cohorts) or set(aliases.values()) != set(bank):
        raise ValueError("incomplete verification inventory")
    used: set[str] = set()

    def collect(value: Any) -> None:
        if isinstance(value, dict):
            if isinstance(value.get('episode'), str):
                used.add(value['episode'])
            for item in value.values():
                collect(item)
        elif isinstance(value, list):
            for item in value:
                collect(item)

    previous = '0' * 64
    for index, event in enumerate(payload['events']):
        if event['seq'] != index or event['previous'] != previous or digest({k: v for k, v in event.items() if k != 'digest'}) != event['digest']:
            raise ValueError("broken acquisition history")
        previous = event['digest']
        collect(event)
    results: dict[str, Any] = {}
    for name, rows in sorted(cohorts.items()):
        identity = aliases[name]
        width = 3 * bank[identity]['arity']
        if width not in (3, 6, 9) or len(rows) != 2**width or {r.ports for r in rows} != set(product((0, 1), repeat=width)):
            raise ValueError("exhaustive static verification required")
        checks = []
        for row in rows:
            if row.episode in used or row.reference is None:
                raise ValueError("reference replay or missing reference")
            used.add(row.episode)
            value = evaluate(bank, identity, row.ports)
            checks.append({'episode': row.episode, 'ports': list(row.ports), 'reference': row.reference, 'value': value})
        results[name] = checks
    passed = all(r['value'] == r['reference'] for rows in results.values() for r in rows)
    return {'schema': 'wave20.assessment.v1', 'candidate': candidate['digest'], 'checks': results,
            'passed': passed, 'authorization': False, 'scope': 'exhaustive declared static binary contract'}


def assess(candidate: dict[str, Any], cohorts: dict[str, list[Observation]], key: Ed25519PrivateKey) -> dict[str, Any]:
    body = assessment_body(candidate, cohorts)
    return {'body': body, 'signature': key.sign(canonical_bytes(body)).hex()}


def accept(candidate: dict[str, Any], assessment: dict[str, Any], verifier: Ed25519PublicKey) -> bool:
    """Advisory eligibility only; verifier key must be provisioned externally."""
    try:
        body = assessment['body']
        verifier.verify(bytes.fromhex(assessment['signature']), canonical_bytes(body))
        if body['passed'] is not True or set(assessment) != {'body', 'signature'}:
            return False
        # A trusted signature is necessary, not sufficient: reject incomplete
        # coverage, false reported values and malformed program/event history.
        cohorts = {name: [Observation(r['episode'], tuple(r['ports']), r['reference']) for r in rows]
                   for name, rows in body['checks'].items()}
        return canonical_bytes(body) == canonical_bytes(assessment_body(candidate, cohorts))
    except (InvalidSignature, ValueError, TypeError, KeyError, AttributeError, IndexError, OverflowError):
        return False

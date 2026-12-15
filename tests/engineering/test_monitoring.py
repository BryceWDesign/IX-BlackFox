from __future__ import annotations

from copy import deepcopy
from datetime import UTC, datetime, timedelta
from itertools import product
from pathlib import Path
from typing import Any

import pytest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from ix_blackfox.authority_crypto.encoding import canonical_bytes, digest
from ix_blackfox.engineering.cognition import CognitiveLab
from ix_blackfox.engineering.contracts import Observation
from ix_blackfox.engineering.monitoring import sign_contradiction
from ix_blackfox.engineering.recovery import propose_raw_recovery
from ix_blackfox.engineering.registry import AdvisoryRegistry, operator_decision
from ix_blackfox.engineering.verification import assess


def rows(prefix: str, *, parity: bool = False) -> list[Observation]:
    return [Observation(f'{prefix}-{i}', p, sum(p) % 2 if parity else p[1 + p[0]])
            for i, p in enumerate(product((0, 1), repeat=3))]


def deadline(minutes: int = 2) -> str:
    return (datetime.now(UTC) + timedelta(minutes=minutes)).isoformat()


def authorize(store: AdvisoryRegistry, candidate: dict[str, Any], report: dict[str, Any],
              operator: Ed25519PrivateKey) -> int:
    return store.admit(candidate, report, operator_decision(
        operator, scope=store.scope, epoch=store.epoch, action='admit', candidate=candidate['digest'],
        assessment=digest(report['body']), expires_at=deadline(60)))


def setup_hybrid(path: Path) -> tuple[Any, ...]:
    lab = CognitiveLab()
    assert lab.acquire_instrument('channel', rows('s'), rows('c'))['tool']
    assert lab.acquire('parity', rows('ps', parity=True), rows('pc', parity=True), budget=3)['tool'] is None
    prior = lab.candidate()
    verifier, operator = Ed25519PrivateKey.generate(), Ed25519PrivateKey.generate()
    first = assess(prior, {'channel': rows('v')}, verifier)
    hybrid = propose_raw_recovery(prior, first, verifier.public_key(), 'parity',
                                  tuple(rows('rc', parity=True)), budget=3)['candidate']
    report = assess(hybrid, {'channel': rows('hv'), 'parity': rows('hp', parity=True)}, verifier)
    store = AdvisoryRegistry(path, 'test', verifier.public_key(), operator.public_key())
    assert authorize(store, hybrid, report, operator) == 1
    return lab, prior, first, hybrid, report, verifier, operator, store


def test_monitor_revokes_hybrid_and_known_lineage_across_restart(tmp_path: Path) -> None:
    lab, prior, first, hybrid, report, verifier, operator, store = setup_hybrid(tmp_path / 'registry.db')
    row = Observation('fresh-contradiction', (0, 0, 0), 1)
    assert lab.monitor('channel', row)['blocked']
    assert store.advisory('parity', Observation('before', (0, 0, 1)))['value'] == 1
    finding = sign_contradiction(hybrid, scope='test', epoch=1, capability='channel', row=row,
                                 verifier=verifier, expires_at=deadline())
    assert store.revoke_on_contradiction(finding) == 2
    store = AdvisoryRegistry(store.path, 'test', verifier.public_key(), operator.public_key())
    with pytest.raises(ValueError, match='no active'):
        store.advisory('parity', Observation('after', (0, 0, 1)))
    for candidate, assessment in ((prior, first), (hybrid, report)):
        with pytest.raises(ValueError, match='invalidated cognitive lineage'):
            authorize(store, candidate, assessment, operator)
    altered = deepcopy(hybrid)
    altered['payload']['events'] = []
    altered['digest'] = digest(altered['payload'])
    fresh_report = assess(altered, {'channel': rows('altered-v'), 'parity': rows('altered-p', parity=True)}, verifier)
    with pytest.raises(ValueError, match='invalidated cognitive lineage'):
        authorize(store, altered, fresh_report, operator)
    new = CognitiveLab()
    assert new.acquire_instrument('channel', rows('new-s'), rows('new-c'))['tool']
    candidate = new.candidate()
    assessment = assess(candidate, {'channel': rows('new-v')}, verifier)
    assert authorize(store, candidate, assessment, operator) == 3
    with pytest.raises(ValueError, match='binding mismatch'):
        store.revoke_on_contradiction(finding)
    reused = sign_contradiction(candidate, scope='test', epoch=3, capability='channel', row=row,
                                verifier=verifier, expires_at=deadline())
    with pytest.raises(ValueError, match='episode replay'):
        store.revoke_on_contradiction(reused)
    assert store.advisory('channel', Observation('still-active', (0, 0, 1)))['value'] == 0


@pytest.mark.parametrize('attack', ['operator-key', 'tamper', 'signed-false-value', 'stale-epoch', 'wrong-scope', 'expired', 'replayed-reference'])
def test_monitor_fail_closed_without_state_mutation(tmp_path: Path, attack: str) -> None:
    _, _, _, hybrid, _, verifier, operator, store = setup_hybrid(tmp_path / 'registry.db')
    row = Observation('hv-0' if attack == 'replayed-reference' else 'new-monitor', (0, 0, 0), 1)
    finding = sign_contradiction(hybrid, scope='other' if attack == 'wrong-scope' else 'test',
                                 epoch=2 if attack == 'stale-epoch' else 1, capability='channel', row=row,
                                 verifier=operator if attack == 'operator-key' else verifier,
                                 expires_at=deadline(-1 if attack == 'expired' else 2))
    if attack in ('tamper', 'signed-false-value'):
        finding['body']['value'] = 1
        if attack == 'signed-false-value':
            finding['signature'] = verifier.sign(canonical_bytes(finding['body'])).hex()
    with pytest.raises(ValueError):
        store.revoke_on_contradiction(finding)
    assert store.epoch == 1
    assert store.advisory('channel', Observation('still-valid', (0, 0, 0)))['value'] == 0


def test_agreeing_observation_cannot_revoke(tmp_path: Path) -> None:
    _, _, _, hybrid, _, verifier, _, store = setup_hybrid(tmp_path / 'registry.db')
    with pytest.raises(ValueError, match='does not establish'):
        sign_contradiction(hybrid, scope='test', epoch=1, capability='channel',
                           row=Observation('agreeing', (0, 0, 0), 0), verifier=verifier, expires_at=deadline())
    assert store.epoch == 1


def test_missing_database_is_not_recreated_by_existing_registry(tmp_path: Path) -> None:
    import sqlite3

    _, _, _, _, _, verifier, operator, store = setup_hybrid(tmp_path / 'registry.db')
    store.path.unlink()
    with pytest.raises(sqlite3.Error):
        _ = store.epoch
    with pytest.raises(sqlite3.Error):
        AdvisoryRegistry(store.path, 'test', verifier.public_key(), operator.public_key(), create=False)
    assert not store.path.exists()


def test_transaction_failure_does_not_partially_revoke(tmp_path: Path) -> None:
    import sqlite3

    _, _, _, hybrid, _, verifier, _, store = setup_hybrid(tmp_path / 'registry.db')
    finding = sign_contradiction(hybrid, scope='test', epoch=1, capability='channel',
                                 row=Observation('fault', (0, 0, 0), 1), verifier=verifier, expires_at=deadline())
    with sqlite3.connect(store.path) as db:
        db.execute("CREATE TRIGGER fail_history BEFORE INSERT ON history BEGIN SELECT RAISE(ABORT, 'fault'); END")
    with pytest.raises(sqlite3.Error, match='fault'):
        store.revoke_on_contradiction(finding)
    assert store.epoch == 1
    assert store.advisory('channel', Observation('after-fault', (0, 0, 0)))['value'] == 0
    with sqlite3.connect(store.path) as db:
        assert db.execute('SELECT COUNT(*) FROM invalidated').fetchone() == (0,)
        assert db.execute('SELECT COUNT(*) FROM monitor_episodes').fetchone() == (0,)
        db.execute('DROP TRIGGER fail_history')
    assert store.revoke_on_contradiction(finding) == 2


def test_dispatch_guard_serializes_monitor_revocation(tmp_path: Path) -> None:
    from concurrent.futures import ThreadPoolExecutor
    from threading import Event

    from ix_blackfox.engineering.registry import operation_binding

    _, _, prior_assessment, hybrid, _, verifier, operator, store = setup_hybrid(tmp_path / 'registry.db')
    # Prior assessment is not a permit. The operation binds the current advisory.
    assert prior_assessment['body']['candidate'] != hybrid['digest']
    advisory = store.advisory('channel', Observation('dispatch', (0, 0, 0)))
    plan: dict[str, Any] = {'test': 'serial-entry'}
    contract = {'change': {'artifact_sha256': digest(advisory)}}
    signature = operator.sign(canonical_bytes(operation_binding(advisory, plan, contract))).hex()
    store.bind_operation(advisory, plan, contract, signature)
    finding = sign_contradiction(hybrid, scope='test', epoch=1, capability='channel',
                                 row=Observation('concurrent-contradiction', (0, 0, 0), 1),
                                 verifier=verifier, expires_at=deadline())
    started = Event()

    def revoke() -> int:
        started.set()
        return store.revoke_on_contradiction(finding)

    with ThreadPoolExecutor(max_workers=1) as pool:
        with store.operation_guard(plan, contract):
            future = pool.submit(revoke)
            assert started.wait(3)
            assert not future.done()
        assert future.result(timeout=12) == 2
    with pytest.raises(ValueError, match='revoked'):
        with store.operation_guard(plan, contract):
            pytest.fail('revoked operation entered dispatch guard')

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from itertools import product
from pathlib import Path

import pytest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from ix_blackfox.authority_crypto.encoding import digest
from ix_blackfox.engineering.advisory import verification_proposal
from ix_blackfox.engineering.cognition import CognitiveLab
from ix_blackfox.engineering.contracts import Observation
from ix_blackfox.engineering.registry import AdvisoryRegistry, operator_decision
from ix_blackfox.engineering.verification import assess
from ix_blackfox.verification.proof import verify_bundle

from .conftest import FIRST, OP, Client, future
from .test_verification import (
    assessment,
    change,
    complete,
    contract,
    enable,
    evidence,
    one,
    review,
)


def test_zero_advisory_becomes_wave19_proposal_not_authorization(system: Client, tmp_path: Path) -> None:
    signers = enable(system, tmp_path)
    lab = CognitiveLab()

    def rows(prefix: str) -> list[Observation]:
        return [Observation(f'{prefix}-{i}', x, x[0] ^ x[1]) for i, x in enumerate(product((0, 1), repeat=3))]

    assert lab.acquire('sensor', rows('s'), rows('c'))['tool']
    candidate = lab.candidate()
    signer = Ed25519PrivateKey.generate()
    operator = Ed25519PrivateKey.generate()
    report = assess(candidate, {'sensor': rows('v')}, signer)
    registry = AdvisoryRegistry(tmp_path / 'advisory.db', 'test', signer.public_key(), operator.public_key())
    decision = operator_decision(operator, scope='test', epoch=0, action='admit', candidate=candidate['digest'],
                                 assessment=digest(report['body']), expires_at=(datetime.now(UTC) + timedelta(hours=1)).isoformat())
    registry.admit(candidate, report, decision)
    advisory = registry.advisory('sensor', Observation('target', (1, 0, 0)))
    requirements = contract()
    requirements['change']['artifact_sha256'] = digest(advisory)
    packet = verification_proposal(advisory, one(), requirements)
    with system.running():
        result = system.ok('propose-verification', packet, 'stage')
        assert result['operation_id'] == FIRST['operation_id']
        status, _ = system.call('dispatch', {**FIRST, 'evidence_refs': ['unverified']}, 'stage')
        assert status >= 400
        # Separately authorized Wave 19 operation, then independent closure.
        system.approve(system.conditions())
        system.ok('dispatch', system.step_evidence(FIRST, 'human-stage'), 'stage')
        complete(system, signers)
        assert assessment(system)['status'] == 'verified'
        system.ok('verification-close', review(system, 'verified'))
        bundle = system.ok('verification-export', OP)
    assert advisory['authorization'] is False
    assert 'verification_digest' in result
    assert system.config.receipt_signing
    authority = system.config.receipt_signing.build().current_policy()
    assert verify_bundle(bundle, authority, {role: signer.policy for role, signer in signers.items()}, operation_id=OP['operation_id'])['current']


@pytest.mark.parametrize('revoke', [False, True, 'monitor', 'storage-loss'])
def test_cognitive_gate_rejects_unbound_and_revoked_operations(system: Client, tmp_path: Path, revoke: bool | str) -> None:
    from dataclasses import replace

    from ix_blackfox.authority_crypto.encoding import canonical_bytes
    from ix_blackfox.autonomy.contracts import parse_plan
    from ix_blackfox.engineering.gate import CognitiveGateConfig
    from ix_blackfox.engineering.registry import operation_binding
    from ix_blackfox.verification.contracts import parse_contract

    signers = enable(system, tmp_path)
    lab = CognitiveLab()
    def rows(prefix: str) -> list[Observation]:
        return [Observation(f'{prefix}-{i}', x, x[0] ^ x[1]) for i, x in enumerate(product((0, 1), repeat=3))]
    lab.acquire('sensor', rows('s'), rows('c'))
    candidate = lab.candidate()
    verifier, operator = Ed25519PrivateKey.generate(), Ed25519PrivateKey.generate()
    report = assess(candidate, {'sensor': rows('v')}, verifier)
    gate = CognitiveGateConfig(tmp_path / 'cognition.db', 'gate', verifier.public_key().public_bytes_raw().hex(), operator.public_key().public_bytes_raw().hex())
    store = gate.registry()
    fields = {'scope': 'gate', 'candidate': candidate['digest'], 'assessment': digest(report['body']), 'expires_at': (datetime.now(UTC) + timedelta(hours=1)).isoformat()}
    store.admit(candidate, report, operator_decision(operator, epoch=0, action='admit', **fields))
    advisory = store.advisory('sensor', Observation('target', (1, 0, 0)))
    raw_plan, requirements = one(), contract()
    requirements['change']['artifact_sha256'] = digest(advisory)
    packet = verification_proposal(advisory, raw_plan, requirements)
    plan = parse_plan(raw_plan)
    normalized = parse_contract(requirements, plan)
    binding = operation_binding(advisory, plan, normalized)
    signature = operator.sign(canonical_bytes(binding)).hex()
    with pytest.raises(ValueError, match='signature'):
        store.bind_operation(advisory, plan, normalized, verifier.sign(canonical_bytes(binding)).hex())
    assert system.config.autonomy
    system.config = replace(system.config, autonomy=replace(system.config.autonomy, cognitive_gate=gate))
    system.provider.config = system.config
    with system.running():
        status, _ = system.call('propose-verification', packet, 'stage')
        assert status >= 400
        store.bind_operation(advisory, plan, normalized, signature)
        modified = one(expected='different')
        status, _ = system.call('propose-verification', {'plan': modified, 'contract': requirements}, 'stage')
        assert status >= 400
        system.ok('propose-verification', packet, 'stage')
        system.approve(system.conditions())
        dispatch_evidence = system.step_evidence(FIRST, 'human-stage')
        if not revoke:
            system.ok('dispatch', dispatch_evidence, 'stage')
            assert len(system.provider.commands) == 1
            system.ok('verification-evidence', evidence(system, signers, 'state', {'state': 'incorrect'}))
            assert assessment(system)['status'] == 'failed'
            store.quarantine(operator_decision(operator, epoch=1, action='quarantine', **fields))
            child = {'operation_id': 'release-recovery'}
            system.ok('propose-followup', {'plan': one(child['operation_id'], expected='restored'),
                                          'change': change('rollback'), 'mode': 'rollback',
                                          'parent_operation_id': OP['operation_id']}, 'stage')
            snapshot = system.ok('conditions', {**child, 'epoch': 0, 'facts': {'freeze': False},
                                                'valid_until': future(), 'reason': 'Authorized recovery.'})
            system.ok('approve', {**child, 'snapshot_digest': snapshot['snapshot_digest'], 'reviewer': 'operator-1'})
            system.ok('dispatch', system.step_evidence({**child, 'step_id': 'stage'}, 'human-recovery'), 'stage')
            system.ok('verification-evidence', evidence(system, signers, 'rollback', {'state': 'restored'}, operation=child['operation_id']))
            system.ok('verification-close', review(system, 'verified', child['operation_id']))
            assert system.ok('verification-close', review(system, 'followup'))['outcome_at_closure'] == 'rolled_back'
            return
        if revoke == 'storage-loss':
            store.path.unlink()
            status, _ = system.call('dispatch', dispatch_evidence, 'stage')
            assert status >= 400
            assert not system.provider.commands
            assert not store.path.exists()
            return
        if revoke == 'monitor':
            from ix_blackfox.engineering.monitoring import sign_contradiction

            finding = sign_contradiction(candidate, scope='gate', epoch=1, capability='sensor',
                                         row=Observation('live-shift', (0, 0, 0), 1), verifier=verifier,
                                         expires_at=(datetime.now(UTC) + timedelta(minutes=2)).isoformat())
            assert store.revoke_on_contradiction(finding) == 2
        else:
            store.quarantine(operator_decision(operator, epoch=1, action='quarantine', **fields))
        status, _ = system.call('dispatch', dispatch_evidence, 'stage')
        assert status >= 400
        assert not system.provider.commands
        if revoke == 'monitor':
            with pytest.raises(ValueError, match='invalidated cognitive lineage'):
                store.admit(candidate, report, operator_decision(operator, epoch=2, action='admit', **fields))
            return
        # Re-admitting the same cognitive snapshot does not revive old permits.
        store.admit(candidate, report, operator_decision(operator, epoch=2, action='admit', **fields))
        status, _ = system.call('dispatch', dispatch_evidence, 'stage')
        assert status >= 400
        assert not system.provider.commands

from __future__ import annotations

from copy import deepcopy
from itertools import product

import pytest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from ix_blackfox.authority_crypto.encoding import digest
from ix_blackfox.engineering.advisory import recommend, review_plan
from ix_blackfox.engineering.cognition import CognitiveLab
from ix_blackfox.engineering.contracts import Observation
from ix_blackfox.engineering.verification import accept, assess


def rows(prefix, width=3, changed=False):
    result = []
    for i, x in enumerate(product((0, 1), repeat=width)):
        value = x[0] ^ x[1]
        if width == 6:
            value &= x[3] ^ x[4]
        result.append(Observation(f'{prefix}-{i}', x, value ^ int(changed)))
    return result


def trained():
    lab = CognitiveLab()
    assert lab.acquire('sensor_disagreement', rows('source'), rows('cal'))['tool']
    result = lab.acquire('dual_disagreement', rows('source2', 6), rows('cal2', 6))
    assert result['tool']
    assert all(f[0] == 'call' for f in result['program']['features'])
    return lab


def verified():
    lab = trained()
    candidate = lab.candidate()
    key = Ed25519PrivateKey.generate()
    assessment = assess(candidate, {'sensor_disagreement': rows('blind'), 'dual_disagreement': rows('blind2', 6)}, key)
    return lab, candidate, key, assessment


def test_cumulative_acquisition_and_independent_exhaustive_verification():
    lab, candidate, key, assessment = verified()
    assert accept(candidate, assessment, key.public_key())
    assert sum(map(len, assessment['body']['checks'].values())) == 72
    target = Observation('target', (1, 0, 0, 0, 1, 1))
    result = recommend(candidate, assessment, key.public_key(), 'dual_disagreement', target)
    assert result['value'] == lab.predict('dual_disagreement', target)['value'] == 1
    assert result['authorization'] is False


def test_raw_only_control_matches():
    lab = CognitiveLab(raw_only=True)
    assert lab.acquire('dual', rows('raw-s', 6), rows('raw-c', 6))['tool']
    assert all(lab.predict('dual', Observation('raw-t-' + str(i), r.ports))['value'] == r.reference for i, r in enumerate(rows('truth', 6)))


def test_tampering_and_wrong_key_fail_closed():
    _, candidate, key, assessment = verified()
    assert not accept(candidate, assessment, Ed25519PrivateKey.generate().public_key())
    modified = deepcopy(assessment)
    modified['body']['checks']['sensor_disagreement'][0]['value'] = 1
    assert not accept(candidate, modified, key.public_key())
    modified_candidate = deepcopy(candidate)
    modified_candidate['payload']['authorization'] = True
    modified_candidate['digest'] = digest(modified_candidate['payload'])
    assert not accept(modified_candidate, assessment, key.public_key())
    with pytest.raises(ValueError):
        recommend(candidate, modified, key.public_key(), 'dual_disagreement', Observation('x', (0,) * 6))


def test_changed_reference_rejects_and_dependency_quarantine():
    lab, candidate, key, old = verified()
    bad = assess(candidate, {'sensor_disagreement': rows('shift', changed=True), 'dual_disagreement': rows('shift2', 6)}, key)
    assert not accept(candidate, bad, key.public_key())
    lab.monitor('sensor_disagreement', Observation('monitor', (0, 0, 0), 1))
    new = lab.candidate()
    assert not new['payload']['aliases']
    assert not accept(new, old, key.public_key())
    assert lab.predict('dual_disagreement', Observation('blocked', (0,) * 6))['value'] is None


def test_missing_coverage_and_reference_replay_rejected():
    _, candidate, key, _ = verified()
    with pytest.raises(ValueError, match='exhaustive'):
        assess(candidate, {'sensor_disagreement': rows('v')[:-1], 'dual_disagreement': rows('v2', 6)}, key)
    with pytest.raises(ValueError, match='replay'):
        assess(candidate, {'sensor_disagreement': rows('source'), 'dual_disagreement': rows('v2', 6)}, key)


def test_reference_and_port_boundaries():
    with pytest.raises(ValueError):
        Observation('bad', (True, 0, 1))
    with pytest.raises(ValueError):
        Observation('bad', (0, 1))
    lab = trained()
    with pytest.raises(ValueError, match='reference boundary'):
        lab.predict('sensor_disagreement', Observation('target', (0, 0, 0), 0))


def test_plan_contract_does_not_authorize():
    _, candidate, key, assessment = verified()
    advice = recommend(candidate, assessment, key.public_key(), 'sensor_disagreement', Observation('t', (0, 1, 0)))
    plan = {'operation_id': 'investigate', 'expires_at': '2030-01-01T00:00:00Z', 'max_attempts': 1, 'max_cost': 1,
            'steps': [{'step_id': 'measure', 'agent_id': 'operator', 'tool_name': 'read_sensor', 'arguments': {}, 'depends_on': [], 'preconditions': {}, 'expected_outcome': {'reading': 1}, 'cost': 1, 'recovery': {'instruction': 'stop', 'expected_outcome': {}}}]}
    packet = review_plan(advice, plan)
    assert packet['authorization'] is False
    assert packet['plan']['steps']['measure']['tool_name'] == 'read_sensor'
    plan['steps'][0]['depends_on'] = ['measure']
    with pytest.raises(ValueError):
        review_plan(advice, plan)


def test_durable_admission_separate_operator_and_quarantine(tmp_path):
    from datetime import UTC, datetime, timedelta

    from ix_blackfox.engineering.registry import AdvisoryRegistry, operator_decision

    _, candidate, verifier, assessment = verified()
    operator = Ed25519PrivateKey.generate()
    path = tmp_path / 'registry.db'
    expires = (datetime.now(UTC) + timedelta(hours=1)).isoformat()
    with pytest.raises(ValueError, match='distinct'):
        AdvisoryRegistry(path, 'test', verifier.public_key(), verifier.public_key())
    store = AdvisoryRegistry(path, 'test', verifier.public_key(), operator.public_key())
    kwargs = {'scope': 'test', 'candidate': candidate['digest'], 'assessment': digest(assessment['body']), 'expires_at': expires}
    bad = operator_decision(verifier, epoch=0, action='admit', **kwargs)
    with pytest.raises(ValueError, match='signature'):
        store.admit(candidate, assessment, bad)
    decision = operator_decision(operator, epoch=0, action='admit', **kwargs)
    assert store.admit(candidate, assessment, decision) == 1
    with pytest.raises(ValueError, match='binding'):
        store.admit(candidate, assessment, decision)
    store = AdvisoryRegistry(path, 'test', verifier.public_key(), operator.public_key())
    assert store.advisory('sensor_disagreement', Observation('new', (1, 0, 0)))['registry_epoch'] == 1
    assert store.quarantine(operator_decision(operator, epoch=1, action='quarantine', **kwargs)) == 2
    with pytest.raises(ValueError, match='no active'):
        store.advisory('sensor_disagreement', Observation('new', (1, 0, 0)))
    with pytest.raises(ValueError, match='binding'):
        store.admit(candidate, assessment, decision)
    with pytest.raises(ValueError, match='trust binding'):
        AdvisoryRegistry(path, 'other', verifier.public_key(), operator.public_key())


def test_isolated_worker_proposal_and_rejected_untrusted_fields():
    from dataclasses import asdict

    from ix_blackfox.engineering.worker import run_experiment

    request = {'raw_only': False, 'jobs': [{'name': 'sensor', 'source': [asdict(r) for r in rows('s')], 'calibration': [asdict(r) for r in rows('c')]}]}
    # JSON wire format is arrays; convert tuple ports without exposing callbacks.
    for cohort in ('source', 'calibration'):
        for row in request['jobs'][0][cohort]:
            row['ports'] = list(row['ports'])
    candidate = run_experiment(request)
    key = Ed25519PrivateKey.generate()
    assessment = assess(candidate, {'sensor': rows('v')}, key)
    assert accept(candidate, assessment, key.public_key())
    request['command'] = 'not an allowed field'
    with pytest.raises(ValueError, match='worker rejected'):
        run_experiment(request)


def test_reciprocal_repair_and_independent_revalidation():
    lab = trained()
    old = lab.candidate()
    def shifted(prefix, width):
        return [Observation(f'{prefix}-{i}', x, (x[0] ^ x[2]) if width == 3 else (x[0] ^ x[2]) & (x[3] ^ x[5]))
                for i, x in enumerate(product((0, 1), repeat=width))]
    sparse = shifted('repair-pair', 6) + shifted('repair-anchor', 3)[:1]
    # Later pair constrains earlier anchor; direct references separately validate.
    report = lab.repair('sensor_disagreement', 'dual_disagreement', sparse, shifted('direct', 3),
                        {'dual_disagreement': shifted('descendant', 6)})
    assert report['admitted']
    repaired = lab.candidate()
    assert repaired['digest'] != old['digest']
    key = Ed25519PrivateKey.generate()
    verified_report = assess(repaired, {'sensor_disagreement': shifted('independent', 3), 'dual_disagreement': shifted('independent-pair', 6)}, key)
    assert accept(repaired, verified_report, key.public_key())
    assert lab.predict('sensor_disagreement', Observation('new-context', (0, 0, 1)))['value'] == 1
    with pytest.raises(ValueError):
        lab.retained(0, 'sensor_disagreement', Observation('ungranted', (0, 0, 1)), prior_context=False)
    assert lab.retained(0, 'sensor_disagreement', Observation('old-context', (0, 0, 1)), prior_context=True)['value'] == 0


def test_signed_but_incomplete_or_false_assessment_is_rejected():
    from ix_blackfox.authority_crypto.encoding import canonical_bytes

    _, candidate, key, assessment = verified()
    incomplete = deepcopy(assessment)
    incomplete['body']['checks']['sensor_disagreement'].pop()
    incomplete['signature'] = key.sign(canonical_bytes(incomplete['body'])).hex()
    assert not accept(candidate, incomplete, key.public_key())
    wrong = deepcopy(assessment)
    wrong['body']['checks']['sensor_disagreement'][0]['value'] ^= 1
    wrong['body']['checks']['sensor_disagreement'][0]['reference'] ^= 1
    wrong['signature'] = key.sign(canonical_bytes(wrong['body'])).hex()
    assert not accept(candidate, wrong, key.public_key())


def test_acquired_adaptive_instrument_against_fixed_and_raw_controls():
    def gated(prefix):
        return [Observation(f'{prefix}-{i}', x, x[1] if x[0] == 0 else x[2])
                for i, x in enumerate(product((0, 1), repeat=3))]
    lab = CognitiveLab()
    report = lab.acquire_instrument('gated', gated('source'), gated('calibration'))
    assert report['tool'] and report['learned']['training_correct'] == 8
    assert report['fixed_control']['training_correct'] == 4
    candidate = lab.candidate()
    key = Ed25519PrivateKey.generate()
    verified_report = assess(candidate, {'gated': gated('verification')}, key)
    assert accept(candidate, verified_report, key.public_key())
    control = CognitiveLab(raw_only=True)
    assert control.acquire('gated', gated('raw-source'), gated('raw-calibration'))['tool']
    for i, row in enumerate(gated('target')):
        a = lab.predict('gated', Observation(f'learned-{i}', row.ports))
        b = control.predict('gated', Observation(f'raw-{i}', row.ports))
        assert a['value'] == b['value'] == row.reference
        assert len(a['trace']['receipts']) == len(b['trace']['receipts']) == 2

from __future__ import annotations

from copy import deepcopy
from itertools import product

import pytest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from ix_blackfox.engineering.cognition import AcquisitionJob, CognitiveLab
from ix_blackfox.engineering.contracts import Observation
from ix_blackfox.engineering.development import develop
from ix_blackfox.engineering.recovery import propose_raw_recovery
from ix_blackfox.engineering.verification import accept, assess, evaluate


def rows(tag, *, width=3, mode='channel'):
    def label(p):
        values = [p[i + 1 + p[i]] for i in range(0, width, 3)]
        if mode == 'parity_raw':
            return sum(p) % 2
        if mode == 'parity':
            return sum(values) % 2
        return values[0]
    return tuple(Observation(f'{tag}-{i}', p, label(p)) for i, p in enumerate(product((0, 1), repeat=width)))


def job(tag, *, width=3, mode='channel', budget=None):
    return AcquisitionJob(rows(tag + '-s', width=width, mode=mode),
                          rows(tag + '-c', width=width, mode=mode), budget)


def test_host_scoped_rounds_reuse_frozen_bank_and_stop_at_plateau():
    lab = CognitiveLab()
    anchor = job('anchor')
    assert lab.acquire_instrument('channel', list(anchor.source), list(anchor.calibration))['tool']
    result = develop(lab, {
        'pair': lambda epoch: job(f'pair-{epoch}', width=6, mode='parity', budget=4),
        'triple': lambda epoch: job(f'triple-{epoch}', width=9, mode='parity', budget=6),
        'unavailable': lambda epoch: job(f'bad-{epoch}', mode='parity_raw', budget=0),
    })
    assert [r['admitted'] for r in result['rounds']] == [['pair'], ['triple'], []]
    assert result['pending'] == ['unavailable'] and result['status'] == 'plateau'
    candidate = lab.candidate()
    keys = candidate['payload']['aliases']
    program = candidate['payload']['bank'][keys['triple']]['program']
    assert any(f[0] == 'call' and f[1] == keys['pair'] for f in program['features'])
    assert lab.predict('triple', Observation('new', (0, 1, 0)*3), budget=6)['value'] == 1
    assert lab.predict('triple', Observation('low-budget', (0, 1, 0)*3), budget=5)['value'] is None
    assert result['authorization'] is False


def test_round_validates_all_jobs_before_acquisition():
    lab = CognitiveLab(raw_only=True)
    a = job('duplicate')
    with pytest.raises(ValueError, match='duplicate episode'):
        lab.acquire_round({'first': a, 'second': a})
    assert lab.candidate()['payload']['events'] == []
    with pytest.raises(ValueError, match='budget'):
        job('bad', budget=True)
    with pytest.raises(ValueError, match='bounds'):
        develop(lab, {'first': lambda epoch: a}, max_rounds=0)
    with pytest.raises(ValueError, match='labeled cohort'):
        AcquisitionJob((Observation('unlabeled', (0, 0, 0)),), a.calibration)
    assert lab.acquire_round({'first': a})['first']['tool'] is not None


def prior_candidate():
    lab = CognitiveLab()
    anchor = job('anchor')
    assert lab.acquire_instrument('channel', list(anchor.source), list(anchor.calibration))['tool']
    p = job('raw-parity', mode='parity_raw', budget=3)
    assert lab.acquire_round({'parity': p})['parity']['tool'] is None
    candidate = lab.candidate()
    key = Ed25519PrivateKey.generate()
    signed = assess(candidate, {'channel': list(rows('verify'))}, key)
    return candidate, signed, key


def test_conventional_recovery_is_separate_and_requires_new_assessment():
    candidate, signed, key = prior_candidate()
    original = deepcopy(candidate)
    recovery = propose_raw_recovery(candidate, signed, key.public_key(), 'parity',
                                    rows('recovery', mode='parity_raw'), budget=3)
    new = recovery['candidate']
    assert recovery['status'] == 'experimental_proposal'
    assert recovery['report']['method'] == 'conventional_exact_raw_tree'
    assert recovery['report']['additional_source_raw_reads'] == 0
    assert recovery['report']['exhaustive_probe_bound'] is True
    assert recovery['authorization'] is False and candidate == original
    assert not accept(new, signed, key.public_key())
    fresh = assess(new, {'channel': list(rows('verify-new')), 'parity': list(rows('verify-p', mode='parity_raw'))}, key)
    assert accept(new, fresh, key.public_key())
    identity = new['payload']['aliases']['parity']
    assert all(evaluate(new['payload']['bank'], identity, r.ports) == r.reference for r in rows('target', mode='parity_raw'))


def test_recovery_fails_closed_on_wrong_key_budget_replay_and_bad_calibration():
    candidate, signed, key = prior_candidate()
    calib = rows('recovery', mode='parity_raw')
    with pytest.raises(ValueError, match='prior assessment'):
        propose_raw_recovery(candidate, signed, Ed25519PrivateKey.generate().public_key(), 'parity', calib, budget=3)
    with pytest.raises(ValueError, match='source trace'):
        propose_raw_recovery(candidate, signed, key.public_key(), 'parity', calib, budget=2)
    with pytest.raises(ValueError, match='calibration replay'):
        propose_raw_recovery(candidate, signed, key.public_key(), 'parity', rows('raw-parity-c', mode='parity_raw'), budget=3)
    changed = tuple(Observation(r.episode, r.ports, 1 - r.reference) for r in calib)
    result = propose_raw_recovery(candidate, signed, key.public_key(), 'parity', changed, budget=3)
    assert result['status'] == 'withheld' and result['candidate'] is None


def test_recovery_rejects_invalid_receipt_even_if_event_history_is_rehashed():
    from ix_blackfox.authority_crypto.encoding import digest

    candidate, _, key = prior_candidate()
    event = candidate['payload']['events'][-1]
    receipt = event['record']['parity']['source'][0]['trace']['receipts'][0]
    receipt['value'] ^= 1
    event['digest'] = digest({k: v for k, v in event.items() if k != 'digest'})
    candidate['digest'] = digest(candidate['payload'])
    signed = assess(candidate, {'channel': list(rows('fresh'))}, key)
    assert accept(candidate, signed, key.public_key())  # only admitted behavior and event chain verified here
    with pytest.raises(ValueError, match='invalid receipt'):
        propose_raw_recovery(candidate, signed, key.public_key(), 'parity', rows('calibration', mode='parity_raw'), budget=3)

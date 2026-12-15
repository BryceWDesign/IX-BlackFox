from __future__ import annotations

from copy import deepcopy

from ix_blackfox.engineering.investigation import Probe, investigate, verify_evidence


PROBES = (Probe('uninformative', 1, 0.1), Probe('distinguish', 1, 0.1))
MODELS = {'a': {'uninformative': 0., 'distinguish': 1.}, 'b': {'uninformative': 0., 'distinguish': 2.}}


def test_adaptive_investigation_matched_budget_and_replay():
    measure = MODELS['b'].__getitem__
    fixed = investigate(PROBES, MODELS, measure, budget=1, adaptive=False)
    adaptive = investigate(PROBES, MODELS, measure, budget=1)
    assert fixed['proposed_model'] is None
    assert adaptive['proposed_model'] == 'b'
    assert adaptive['spent'] == fixed['spent'] == 1
    assert verify_evidence(PROBES, MODELS, adaptive)
    forged = deepcopy(adaptive)
    forged['records'][0]['value'] = 1.
    assert not verify_evidence(PROBES, MODELS, forged)


def test_contradiction_and_measurement_failure_and_ambiguity():
    result = investigate(PROBES, MODELS, lambda _: 100., budget=2)
    assert result['status'] == 'contradiction' and result['proposed_model'] is None
    assert verify_evidence(PROBES, MODELS, result)
    failure = investigate(PROBES, MODELS, lambda _: float('nan'), budget=2)
    assert failure['status'] == 'measurement_failed' and failure['spent'] == 1
    assert verify_evidence(PROBES, MODELS, failure)
    withheld = investigate(PROBES[:1], {m: {'uninformative': 0.} for m in MODELS}, lambda _: 0., budget=2)
    assert withheld['status'] == 'withheld_ambiguity' and withheld['spent'] == 0


def test_multidomain_campaign():
    from ix_blackfox.engineering.campaign import run_campaign

    report = run_campaign()
    summary = report['summary']
    assert summary['cases'] == 12
    assert summary['fixed_correct'] == 0
    assert summary['adaptive_correct'] == summary['heldout_pass'] == 12
    assert summary['adaptive_wrong'] == 0
    assert summary['fixed_cost'] == summary['adaptive_cost'] == 12
    assert summary['zero_comparator_correct'] == summary['comparator_cases'] == 48

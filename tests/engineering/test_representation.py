from __future__ import annotations

from copy import deepcopy
from itertools import product

import pytest

from ix_blackfox.authority_crypto.encoding import digest
from ix_blackfox.engineering.design_campaign import campaign
from ix_blackfox.engineering.representation import (
    DesignSpec,
    discover,
    evaluate,
    propose_design,
    verify_design,
)


def model():
    return {'input_types': ['int'] * 3, 'output_types': ['int'], 'tree':
            ['leaf', [['mul', ['arg', 0], ['arg', 2]]]], 'cost': 3,
            'dependencies': [], 'generation': 1}


def promoted():
    m = model()
    return {'promoted': True, 'candidate': m, 'representation_id': digest(m)}


def test_closed_interpreter_rejects_unreachable_unknown_and_undefined():
    m = model()
    assert evaluate(m, (2, 3, 4)) == 8
    m['tree'] = ['if', ['eq', ['arg', 0], ['const', 2]],
                 ['leaf', [['const', 1]]], ['leaf', [['call', 'bad']]]]
    with pytest.raises(ValueError):
        evaluate(m, (2, 3, 4))
    m['tree'][3] = ['leaf', [['floordiv', ['const', 1], ['const', 0]]]]
    assert evaluate(m, (2, 3, 4)) == 1
    with pytest.raises(ValueError):
        evaluate(m, (3, 3, 4))
    with pytest.raises(ValueError):
        evaluate(model(), (True, 3, 4))
    with pytest.raises(ValueError):
        evaluate(model(), (10**9, 3, 4))


def test_robust_design_reference_replay_tampering_and_failed_model():
    spec = DesignSpec((1, 2, 3), (1, 2), (3, 4), 0, 8)
    report = promoted()
    proposal = propose_design(report, spec)
    assert proposal['selected'] == [1, 1] and proposal['authorization'] is False
    assert proposal['pareto'] == [[1, 1]]
    assessment = verify_design(report, spec, proposal, lambda p: p[0] * p[2])
    assert assessment['accepted'] and assessment['reference_calls'] == 12
    assert assessment['authorization'] is False
    false_assessment = verify_design(report, spec, proposal, lambda p: p[0] * p[2] + 1)
    assert not false_assessment['accepted'] and false_assessment['selected'] is None
    altered = deepcopy(proposal)
    altered['selected'] = [2, 1]
    with pytest.raises(ValueError, match='replay'):
        verify_design(report, spec, altered, lambda p: p[0] * p[2])
    with pytest.raises(ValueError):
        propose_design({'promoted': False, 'candidate': model()}, spec)


def test_infeasible_and_invalid_requirements():
    spec = DesignSpec((1, 2), (1,), (3, 4), -2, 2)
    p = propose_design(promoted(), spec)
    assert p['selected'] is None and p['status'] == 'withheld_infeasible'
    assert all(not row['feasible'] for row in p['rows'])
    with pytest.raises(ValueError):
        DesignSpec((1, 1), (2,), (3,), 0, 8)
    with pytest.raises(ValueError):
        DesignSpec((1,), (2,), (3,), 8, 0)


def test_numeric_design_campaign():
    result = campaign()
    s = result['summary']
    assert s['smaller_budget_promoted'] == 1
    assert s['larger_budget_promoted'] == s['verified_designs'] == 3
    assert s['regime_changes_rejected'] == 3
    assert s['zero_heldout_correct'] == s['heldout_points'] == 813
    assert s['control_heldout_correct'] == 813
    assert s['control_design_correct'] == s['design_scenarios'] == 144
    for r in result['results']:
        assert r['proposal']['selected'] == r['oracle']['selected']
        assert r['proposal']['selected'] is not None
        assert r['proposal']['selected'] != [2, 2]
        assert r['assessment']['accepted'] and r['assessment']['authorization'] is False
        assert not r['regime_change_control']['accepted']
        assert len(r['regime_change_control']['errors']) == 48
        assert r['regime_change_control']['selected'] is None
        assert r['costs']['source_labels'] == 40 and r['costs']['query_labels'] == 2
        spec = r['proposal']['requirements']
        expected = set(product(spec['first'], spec['second']))
        assert {tuple(row['design']) for row in r['proposal']['rows']} == expected
        assert all(s >= 8 for s in spec['scenarios'])


def test_discovery_rejects_conflicting_audits_and_overlapping_inputs():
    train = [((i, i + 1, 2), (i,)) for i in range(1, 5)]
    good = [((i, i + 1, 2), (i,)) for i in range(5, 8)]
    bad = [(p, (y[0] + 1,)) for p, y in good]
    roots = {'first': ['a'], 'second': ['b']}
    report = discover(train, [], {'first': good, 'second': bad}, roots, budget=128)
    assert report['promoted'] is False
    with pytest.raises(ValueError, match='overlapping'):
        discover(train, [], {'first': train, 'second': train}, roots, budget=128)
    invalid = promoted()
    invalid['candidate']['tree'] = ['leaf', [['const', 0]]]
    with pytest.raises(ValueError):
        propose_design(invalid, DesignSpec((1,), (2,), (3,), 0, 8))

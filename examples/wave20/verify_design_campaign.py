"""Replay the saved numeric campaign against separate authored reference code.

No learner training is executed. This verifies numerical claims, not search
history, externally collected truth, source independence or physical validity.
"""

from __future__ import annotations

import argparse
import json
from itertools import product
from pathlib import Path
from typing import Any

from ix_blackfox.authority_crypto.encoding import digest, read_document
from ix_blackfox.engineering.design_campaign import _control, _domains
from ix_blackfox.engineering.representation import (
    Point,
    Rows,
    evaluate,
    propose_design,
    reference_study,
    verify_design,
)


def _point(value: Any) -> Point:
    if (not isinstance(value, list) or len(value) != 3
            or any(type(x) is not int for x in value)):
        raise ValueError('invalid campaign point')
    return (value[0], value[1], value[2])


def _rows(value: Any) -> Rows:
    rows: Rows = []
    for p, y in value:
        if not isinstance(y, list) or len(y) != 1 or type(y[0]) is not int:
            raise ValueError('invalid campaign label')
        rows.append((_point(p), (y[0],)))
    return rows


def verify(report: dict[str, Any]) -> dict[str, int]:
    domains = {name: (reference, spec) for name, _, reference, spec in _domains()}
    if (report['schema'] != 'wave20.numeric-design-campaign.v1'
            or report['authorization'] is not False
            or [r['domain'] for r in report['results']] != list(domains)):
        raise ValueError('invalid numeric campaign envelope')
    summary = dict.fromkeys(('domains', 'smaller_budget_promoted', 'larger_budget_promoted',
                             'verified_designs', 'regime_changes_rejected', 'heldout_points',
                             'zero_heldout_correct', 'control_heldout_correct',
                             'design_scenarios', 'control_design_correct'), 0)
    for run in report['results']:
        reference, spec = domains[run['domain']]
        source = _rows(run['source'])
        pool = _rows(run['query_pool'])
        audits = {name: _rows(rows) for name, rows in run['audit_cohorts'].items()}
        held = [(_point(p), y) for p, y in run['heldout']['references']]
        seen = [p for p, _ in source + pool + audits['formula']] + [p for p, _ in held]
        if (len(source) != 40 or len(pool) != 16 or set(audits) != {'formula', 'separate_code'}
                or len(audits['formula']) != 16 or audits['formula'] != audits['separate_code']
                or len(held) != 271 or len(seen) != 343 or set(seen) != set(product(range(1, 8), repeat=3))):
            raise ValueError('unexpected reference coverage')
        if any(y[0] != reference(p) for p, y in source + pool + audits['formula']):
            raise ValueError('source or audit label mismatch')
        if any(type(y) is not int or y != reference(p) for p, y in held):
            raise ValueError('held-out reference mismatch')
        discovery = run['discovery']
        model = discovery['candidate']
        if (discovery['promoted'] is not True or discovery['representation_id'] != digest(model)
                or any(evaluate(model, p) != y[0] for p, y in audits['formula'])):
            raise ValueError('representation failed replay')
        proposal = propose_design(discovery, spec)
        assessment = verify_design(discovery, spec, proposal, reference)
        shifted = verify_design(discovery, spec, proposal, lambda p, ref=reference: ref(p) + 1)
        if (proposal != run['proposal'] or assessment != run['assessment']
                or shifted != run['regime_change_control'] or not assessment['accepted']
                or shifted['accepted'] or run['oracle'] != reference_study(spec, reference)):
            raise ValueError('design or regime-change evidence mismatch')
        queries: Rows = _rows([(q['input'], q['label']) for q in discovery['queries']])
        if len(queries) > 2 or len(set(p for p, _ in queries)) != len(queries) or any(q not in pool for q in queries):
            raise ValueError('query evidence mismatch')
        predict, work = _control(source + queries)
        held_correct = sum(evaluate(model, p) == y for p, y in held)
        conventional = sum(predict(p) == y for p, y in held)
        grid = list(product(spec.first, spec.second, spec.scenarios))
        design_correct = sum(predict(p) == reference(p) for p in grid)
        if (run['heldout']['cases'] != len(held) or run['heldout']['zero_correct'] != held_correct
                or run['heldout']['control_correct'] != conventional
                or run['control'] != {**work, 'audit_pass': all(predict(p) == y[0] for p, y in audits['formula']),
                                      'design_cases': len(grid), 'design_correct': design_correct}):
            raise ValueError('prediction or conventional-control evidence mismatch')
        small = run['smaller_budget']
        if small['promoted'] is True:
            if (small['representation_id'] != digest(small['candidate'])
                    or any(evaluate(small['candidate'], p) != y[0] for p, y in audits['formula'])):
                raise ValueError('small-budget promoted model mismatch')
        elif small['promoted'] is not False:
            raise ValueError('invalid small-budget promotion flag')
        summary['domains'] += 1
        summary['smaller_budget_promoted'] += int(small['promoted'])
        summary['larger_budget_promoted'] += 1
        summary['verified_designs'] += 1
        summary['regime_changes_rejected'] += 1
        summary['heldout_points'] += len(held)
        summary['zero_heldout_correct'] += held_correct
        summary['control_heldout_correct'] += conventional
        summary['design_scenarios'] += len(grid)
        summary['control_design_correct'] += design_correct
    if summary != report['summary']:
        raise ValueError('numeric campaign summary mismatch')
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('report', type=Path)
    args = parser.parse_args()
    print(json.dumps(verify(read_document(args.report)), indent=2, sort_keys=True))


if __name__ == '__main__':
    main()

"""Authored numeric engineering diagnostics with a strong conventional control.

Integer units deliberately simplify the simulator. The target laws are never
passed to the Zero learner, only labeled rows and unlabelled audit coordinates.
The full design grid lies outside the observed scenario range. Neither the
source roots nor the design evaluations are externally independent experiments.
"""
from __future__ import annotations

import random
from collections.abc import Callable
from fractions import Fraction
from itertools import combinations_with_replacement, permutations, product
from typing import Any

from ix_blackfox.engineering.contracts import detached
from ix_blackfox.engineering.representation import (
    DesignSpec,
    Point,
    Reference,
    Rows,
    discover,
    evaluate,
    propose_design,
    reference_study,
    verify_design,
)


def thermal(p: Point) -> int:
    # Remaining thermal energy, integer W*s (surplus heat only).
    cooling, duration, load = p
    return max(0, load - cooling) * duration


def thermal_reference(p: Point) -> int:
    cooling, duration, load = p
    return sum(load - cooling for _ in range(duration)) if load > cooling else 0


def electrical(p: Point) -> int:
    # Ideal series-resistor voltage drop, integer A*ohm.
    first, second, current = p
    return current * (first + second)


def electrical_reference(p: Point) -> int:
    first, second, current = p
    return sum(first for _ in range(current)) + sum(second for _ in range(current))


def mechanical(p: Point) -> int:
    # Signed net moment about pivot, opposing fixed-arm counterweight.
    arm, counter_moment, load = p
    return load * arm - counter_moment


def mechanical_reference(p: Point) -> int:
    arm, counter_moment, load = p
    return sum(arm for _ in range(load)) - counter_moment


def _features(p: Point) -> list[int]:
    # Strong conventional degree-two regression with all directed hinge
    # interactions, not a deliberately weak linear-only comparison.
    return [1, *p, *(p[i] * p[j] for i, j in combinations_with_replacement(range(3), 2)),
            *(max(0, p[i] - p[j]) * p[k] for i, j, k in permutations(range(3)))]


def _control(rows: Rows) -> tuple[Callable[[Point], int | None], dict[str, Any]]:
    """Exact rational linear fit; free coefficients set to zero deterministically."""
    matrix = [[Fraction(v) for v in [*_features(p), y[0]]] for p, y in rows]
    n = len(matrix[0]) - 1
    rank = 0
    pivots = []
    operations = 0
    for col in range(n):
        pivot = next((i for i in range(rank, len(matrix)) if matrix[i][col]), None)
        if pivot is None:
            continue
        matrix[rank], matrix[pivot] = matrix[pivot], matrix[rank]
        divisor = matrix[rank][col]
        matrix[rank] = [v / divisor for v in matrix[rank]]
        operations += n + 1
        for i in range(len(matrix)):
            if i != rank and matrix[i][col]:
                scale = matrix[i][col]
                matrix[i] = [v - scale * w for v, w in zip(matrix[i], matrix[rank], strict=True)]
                operations += 2 * (n + 1)
        pivots.append(col)
        rank += 1
    consistent = not any(not any(row[:-1]) and row[-1] for row in matrix)
    coefficients = [Fraction(0)] * n
    for i, col in enumerate(pivots):
        coefficients[col] = matrix[i][-1]

    def predict(p: Point) -> int | None:
        if not consistent:
            return None
        value = sum((c * v for c, v in zip(coefficients, _features(p), strict=True)), Fraction(0))
        return int(value) if value.denominator == 1 else None

    return predict, {'basis_features': n, 'rank': rank, 'consistent': consistent,
                     'coefficients': [str(c) for c in coefficients], 'rational_operations': operations}


def _domains() -> list[tuple[str, Reference, Reference, DesignSpec]]:
    axes = tuple(range(2, 6))
    scenarios = tuple(range(8, 11))
    return [
        ('thermal_energy', thermal, thermal_reference, DesignSpec(axes, axes, scenarios, 0, 12, (2, 1))),
        ('electrical_drop', electrical, electrical_reference, DesignSpec(axes, axes, scenarios, 45, 80)),
        ('mechanical_moment', mechanical, mechanical_reference, DesignSpec(axes, axes, scenarios, 20, 30, (1, 2))),
    ]


def campaign() -> dict[str, Any]:
    results: list[dict[str, Any]] = []
    for domain, simulator, reference_fn, spec in _domains():
        reference_calls = 0

        def reference(p: Point, fn: Reference = reference_fn) -> int:
            nonlocal reference_calls
            reference_calls += 1
            return fn(p)

        points: list[Point] = list(product(range(1, 8), range(1, 8), range(1, 8)))
        random.Random(19).shuffle(points)
        rows: Rows = [(p, (simulator(p),)) for p in points]
        source, pool = rows[:40], rows[40:56]
        audits = {'formula': rows[56:72], 'separate_code': [(p, (reference(p),)) for p in points[56:72]]}
        roots = {'formula': ['authored-formula'], 'separate_code': ['authored-loop']}
        # Separate runs from empty memory; small-budget failures preserved.
        smaller = discover(source, pool, audits, roots, budget=6000)
        report = discover(source, pool, audits, roots)
        hold = points[72:]
        model = report['candidate']
        proposal: dict[str, Any] | None
        assessment: dict[str, Any] | None
        shifted: dict[str, Any] | None
        if report['promoted']:
            proposal = propose_design(report, spec)
            assessment = verify_design(report, spec, proposal, reference)
            held_correct = sum(evaluate(model, p) == reference(p) for p in hold)
            # Adversarial regime change only at the extrapolated design points.
            # A good training audit must not become permanent source trust.
            shifted = verify_design(report, spec, proposal, lambda p: reference(p) + 1)
        else:
            proposal = assessment = shifted = None
            held_correct = 0
        # Give conventional control exactly the source and the same two query
        # outcomes selected by Zero. Same labels, not equal computation.
        queried: Rows = [((q['input'][0], q['input'][1], q['input'][2]), (q['label'][0],))
                         for q in report['queries']]
        control, control_work = _control(source + queried)
        audit_ok = all(control(p) == y[0] for cohort in audits.values() for p, y in cohort)
        held_control = sum(control(p) == reference(p) for p in hold) if audit_ok else 0
        design_points = list(product(spec.first, spec.second, spec.scenarios))
        design_control = sum(control(p) == reference(p) for p in design_points) if audit_ok else 0
        # The direct oracle is the strongest exact finite-grid design baseline.
        oracle = reference_study(spec, reference)
        results.append({'domain': domain, 'source': source, 'query_pool': pool, 'audit_cohorts': audits,
                        'declared_roots': roots, 'smaller_budget': smaller, 'discovery': report,
                        'heldout': {'cases': len(hold), 'zero_correct': held_correct,
                                    'control_correct': held_control,
                                    'references': [(p, reference(p)) for p in hold]},
                        'proposal': proposal, 'assessment': assessment, 'regime_change_control': shifted, 'oracle': oracle,
                        'control': {**control_work, 'audit_pass': audit_ok,
                                    'design_cases': len(design_points), 'design_correct': design_control},
                        'costs': {'source_labels': len(source), 'query_labels': len(queried),
                                  'available_pool_labels': len(pool), 'audit_labels': sum(map(len, audits.values())),
                                  'design_reference_calls_per_full_pass': len(design_points),
                                  'heldout_reference_points': len(hold),
                                  'host_formula_labels_generated': len(rows),
                                  'total_separate_reference_evaluations': reference_calls}})
    result: dict[str, Any] = detached({'schema': 'wave20.numeric-design-campaign.v1', 'authorization': False,
            'scope': 'authored integer idealizations; limits revised after initial run to exclude cheapest design; '
                     'separate code, not external source independence; '
                     'no physical validation, unrestricted representation invention, or equal compute claim',
            'summary': {'domains': len(results),
                        'smaller_budget_promoted': sum(r['smaller_budget']['promoted'] for r in results),
                        'larger_budget_promoted': sum(r['discovery']['promoted'] for r in results),
                        'verified_designs': sum(bool(r['assessment'] and r['assessment']['accepted']) for r in results),
                        'regime_changes_rejected': sum(bool(r['regime_change_control'] and not r['regime_change_control']['accepted']) for r in results),
                        'heldout_points': sum(r['heldout']['cases'] for r in results),
                        'zero_heldout_correct': sum(r['heldout']['zero_correct'] for r in results),
                        'control_heldout_correct': sum(r['heldout']['control_correct'] for r in results),
                        'design_scenarios': sum(r['control']['design_cases'] for r in results),
                        'control_design_correct': sum(r['control']['design_correct'] for r in results)},
            'results': results})
    return result

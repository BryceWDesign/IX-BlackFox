"""Reproducible, authored multi-domain synthetic engineering campaign.

This is a bounded model-identification benchmark, not external or physical
validation. The conventional adaptive policy is separate from Zero. Zero's
verified learned detector transfers between domain-specific model checks.
"""
from __future__ import annotations

import math
from collections.abc import Callable
from itertools import product
from typing import Any

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from ix_blackfox.engineering.advisory import recommend
from ix_blackfox.engineering.cognition import CognitiveLab
from ix_blackfox.engineering.contracts import Observation
from ix_blackfox.engineering.investigation import Probe, investigate, verify_evidence
from ix_blackfox.engineering.verification import assess


# Prediction equations: thermal transient (K above ambient), voltage divider
# (volts), cantilever tip deflection (millimetres). The hidden reference host
# uses separately written numerical calculations of the same ideal models.
def thermal_model(p: float, x: float) -> float:
    return 100 / p * -math.expm1(-p * x / 200)


def thermal_reference(p: float, x: float) -> float:
    steps = 4000
    dt = x / steps
    temperature = 0.0
    for _ in range(steps):
        temperature += dt * (100 - p * temperature) / 200
    return temperature


def electrical_model(p: float, x: float) -> float:
    return 12 * x / (p + x)


def electrical_reference(p: float, x: float) -> float:
    # Bisection of Kirchhoff current residual, independent of divider formula.
    if x == 0:
        return 0.
    lo, hi = 0., 12.
    for _ in range(64):
        middle = (lo + hi) / 2
        if (12 - middle) / p > middle / x:
            lo = middle
        else:
            hi = middle
    return (lo + hi) / 2


def mechanical_model(p: float, x: float) -> float:
    return 1000 * x / (3 * p)


def mechanical_reference(p: float, x: float) -> float:
    # Integrate curvature times virtual unit-load moment for a 1 m beam.
    n = 2000
    return 1000 * sum(x * (1 - (i + 0.5) / n) ** 2 / p / n for i in range(n))


def _domains() -> list[tuple[str, Callable[[float, float], float], Callable[[float, float], float], tuple[float, ...], tuple[float, ...], float]]:
    return [
        ('thermal', thermal_model, thermal_reference, (1., 2., 4., 8.), (0., 10., 600., 180.), .15),
        ('electrical', electrical_model, electrical_reference, (100., 220., 470., 1000.), (0., 1., 330., 150.), .03),
        ('mechanical', mechanical_model, mechanical_reference, (1000., 2000., 4000., 8000.), (0., 1., 200., 75.), .05),
    ]


def run_campaign() -> dict[str, Any]:
    lab = CognitiveLab()
    def examples(prefix: str) -> list[Observation]:
        return [Observation(f'{prefix}-{i}', x, x[0] ^ x[1]) for i, x in enumerate(product((0, 1), repeat=3))]
    acquisition = lab.acquire('disagreement', examples('training'), examples('calibration'))
    candidate = lab.candidate()
    verifier = Ed25519PrivateKey.generate()
    assessment = assess(candidate, {'disagreement': examples('validation')}, verifier)
    results: list[dict[str, Any]] = []
    for domain, predict, reference, parameters, inputs, tolerance in _domains():
        probes = tuple(Probe(f'p{i}', 1, tolerance) for i in range(3))
        models = {f'm{i}': {p.name: predict(parameter, x) for p, x in zip(probes, inputs, strict=False)}
                  for i, parameter in enumerate(parameters)}
        for true_index, hidden_parameter in enumerate(parameters):
            def measure(name: str, reference: Callable[[float, float], float] = reference,
                        hidden_parameter: float = hidden_parameter, inputs: tuple[float, ...] = inputs) -> float:
                return reference(hidden_parameter, inputs[int(name[1:])])
            fixed = investigate(probes, models, measure, budget=1, adaptive=False)
            adaptive = investigate(probes, models, measure, budget=1)
            if not verify_evidence(probes, models, fixed) or not verify_evidence(probes, models, adaptive):
                raise ValueError('investigation replay failed')
            expected = f'm{true_index}'
            selected = adaptive['proposed_model']
            validation_value = reference(hidden_parameter, inputs[3])
            heldout_error = None if selected is None else abs(predict(parameters[int(selected[1:])], inputs[3]) - validation_value)
            comparisons = []
            # Transfer without retraining: independently computed model vs
            # actual hidden-reference feasibility of each candidate. The same
            # XOR detector must agree with the conventional direct comparator.
            threshold = predict(parameters[1], inputs[3]) + tolerance
            for j, parameter in enumerate(parameters):
                bits = (int(predict(parameter, inputs[3]) <= threshold), int(validation_value <= threshold), 0)
                row = Observation(f'{domain}-{true_index}-{j}', bits)
                advice = recommend(candidate, assessment, verifier.public_key(), 'disagreement', row)
                comparisons.append({'model': f'm{j}', 'ports': list(bits), 'zero': advice['value'],
                                    'conventional': int(bits[0] != bits[1])})
            results.append({'domain': domain, 'hidden_model': expected, 'fixed': fixed, 'adaptive': adaptive,
                            'heldout_error': heldout_error, 'heldout_tolerance': tolerance,
                            'comparisons': comparisons})
    summary = {'cases': len(results), 'fixed_correct': sum(r['fixed']['proposed_model'] == r['hidden_model'] for r in results),
               'adaptive_correct': sum(r['adaptive']['proposed_model'] == r['hidden_model'] for r in results),
               'adaptive_wrong': sum(r['adaptive']['proposed_model'] not in (None, r['hidden_model']) for r in results),
               'heldout_pass': sum(r['heldout_error'] is not None and r['heldout_error'] <= r['heldout_tolerance'] for r in results),
               'zero_comparator_correct': sum(c['zero'] == c['conventional'] for r in results for c in r['comparisons']),
               'comparator_cases': sum(len(r['comparisons']) for r in results),
               'fixed_cost': sum(r['fixed']['spent'] for r in results), 'adaptive_cost': sum(r['adaptive']['spent'] for r in results)}
    return {'schema': 'wave20.synthetic-campaign.v1', 'summary': summary, 'results': results,
            'acquisition_work': acquisition.get('work'), 'source_and_calibration_rows': 16,
            'verification_rows': 8, 'scope': 'authored ideal-model simulation; conventional adaptive search; verified predicate reuse only',
            'authorization': False}

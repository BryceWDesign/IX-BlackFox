"""Budgeted finite-model investigation, independent of operational authority.

Models, probes, tolerances and measurements are host-granted. A surviving
model is a conditional explanation within the enumerated model language,
not a claim of physical identification or unrestricted discovery.
"""
from __future__ import annotations

import math
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from ix_blackfox.autonomy.contracts import identifier


@dataclass(frozen=True, slots=True)
class Probe:
    name: str
    cost: int
    tolerance: float

    def __post_init__(self) -> None:
        identifier(self.name)
        if type(self.cost) is not int or not 1 <= self.cost <= 1000:
            raise ValueError('invalid probe cost')
        if not math.isfinite(self.tolerance) or not 0 < self.tolerance <= 1e9:
            raise ValueError('invalid measurement tolerance')


def _finite(value: Any) -> bool:
    return bool(type(value) in (int, float) and math.isfinite(value) and abs(value) <= 1e12)


def validate(probes: tuple[Probe, ...], models: dict[str, dict[str, float]], budget: int) -> None:
    if not 1 <= len(probes) <= 32 or len({p.name for p in probes}) != len(probes):
        raise ValueError('invalid probe inventory')
    if type(budget) is not int or not 0 <= budget <= 32000 or not 1 <= len(models) <= 128:
        raise ValueError('investigation budget or model bounds')
    for name, predictions in models.items():
        identifier(name)
        if set(predictions) != {p.name for p in probes} or not all(_finite(v) for v in predictions.values()):
            raise ValueError('invalid model predictions')


def worst_survivors(probe: Probe, predictions: list[float]) -> int:
    """Exact maximum overlap of closed model-consistency intervals."""
    intervals = [(v - probe.tolerance, v + probe.tolerance) for v in predictions]
    return max((sum(lo <= point <= hi for lo, hi in intervals) for point, _ in intervals), default=0)


def investigate(probes: tuple[Probe, ...], models: dict[str, dict[str, float]],
                measure: Callable[[str], float], *, budget: int, adaptive: bool = True) -> dict[str, Any]:
    validate(probes, models, budget)
    remaining = list(probes)
    viable = sorted(models)
    spent = 0
    records: list[dict[str, Any]] = []
    while len(viable) > 1:
        affordable = [p for p in remaining if p.cost <= budget - spent]
        if not affordable:
            break
        scores = {p.name: worst_survivors(p, [models[m][p.name] for m in viable]) for p in affordable}
        if adaptive:
            # Maximize guaranteed elimination per unit of cost. Ties prefer
            # lower cost and a stable identifier; no target measurement used.
            chosen = min(affordable, key=lambda p: (-(len(viable) - scores[p.name]) / p.cost, p.cost, p.name))
            if scores[chosen.name] == len(viable):
                break
        else:
            chosen = affordable[0]
        remaining.remove(chosen)
        spent += chosen.cost
        before = list(viable)
        try:
            observation = measure(chosen.name)
        except (ValueError, OSError, TimeoutError):
            records.append({'probe': chosen.name, 'cost': chosen.cost, 'value': None,
                            'before': before, 'after': before, 'scores': scores, 'status': 'measurement_failed'})
            break
        if not _finite(observation):
            records.append({'probe': chosen.name, 'cost': chosen.cost, 'value': None,
                            'before': before, 'after': before, 'scores': scores, 'status': 'measurement_failed'})
            break
        viable = [m for m in before if models[m][chosen.name] - chosen.tolerance <= observation <= models[m][chosen.name] + chosen.tolerance]
        records.append({'probe': chosen.name, 'cost': chosen.cost, 'value': observation,
                        'before': before, 'after': viable, 'scores': scores, 'status': 'observed'})
    status = ('measurement_failed' if records and records[-1]['status'] == 'measurement_failed'
              else 'contradiction' if not viable else 'conditional_identification' if len(viable) == 1 and records else 'withheld_ambiguity')
    return {'schema': 'wave20.investigation.v1', 'status': status, 'models': viable,
            'proposed_model': viable[0] if status == 'conditional_identification' else None,
            'spent': spent, 'budget': budget, 'adaptive': adaptive, 'records': records, 'authorization': False}


def verify_evidence(probes: tuple[Probe, ...], models: dict[str, dict[str, float]],
                    report: dict[str, Any]) -> bool:
    """Replay finite constraints and budget independently of the search policy.

    This proves internal consistency with supplied observations, not their
    authenticity or the optimality of the search strategy.
    """
    try:
        validate(probes, models, report['budget'])
        if report['schema'] != 'wave20.investigation.v1' or report['authorization'] is not False:
            return False
        inventory = {p.name: p for p in probes}
        used: set[str] = set()
        candidates = sorted(models)
        spent = 0
        failed = False
        for record in report['records']:
            name = record['probe']
            p = inventory[name]
            if failed or len(candidates) <= 1 or name in used or record['cost'] != p.cost or record['before'] != candidates:
                return False
            used.add(name)
            spent += p.cost
            if record['status'] == 'measurement_failed' and record['value'] is None:
                failed = True
            elif record['status'] == 'observed' and _finite(record['value']):
                value = record['value']
                candidates = [m for m in candidates if models[m][name] - p.tolerance <= value <= models[m][name] + p.tolerance]
            else:
                return False
            if candidates != record['after']:
                return False
        status = ('measurement_failed' if failed else 'contradiction' if not candidates else
                  'conditional_identification' if len(candidates) == 1 and used else 'withheld_ambiguity')
        return bool(spent <= report['budget'] and report['spent'] == spent and report['models'] == candidates
                    and report['status'] == status and report['proposed_model'] == (candidates[0] if status == 'conditional_identification' else None))
    except (KeyError, TypeError, ValueError, OverflowError):
        return False

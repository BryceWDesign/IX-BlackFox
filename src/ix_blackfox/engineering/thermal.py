"""Bounded lumped-thermal investigation; simulated, not physical evidence."""
from __future__ import annotations

import math
from dataclasses import asdict, dataclass
from typing import Any


@dataclass(frozen=True, slots=True)
class ThermalCase:
    ambient_k: float
    initial_k: float
    load_w: float
    capacity_j_k: float
    duration_s: float
    limit_k: float
    tolerance_k: float = 0.25

    def __post_init__(self) -> None:
        values = (self.ambient_k, self.initial_k, self.load_w, self.capacity_j_k,
                  self.duration_s, self.limit_k, self.tolerance_k)
        if not all(type(v) in (int, float) and math.isfinite(v) for v in values):
            raise ValueError("finite thermal inputs required")
        if not (0 < self.ambient_k <= 2000 and 0 < self.initial_k <= 2000 and
                0 <= self.load_w <= 1e6 and 0 < self.capacity_j_k <= 1e8 and
                0 < self.duration_s <= 1e5 and 0 < self.limit_k <= 2000 and
                0 < self.tolerance_k <= 10):
            raise ValueError("thermal scope")


def closed_form(case: ThermalCase, conductance: float) -> float:
    equilibrium = case.ambient_k + case.load_w / conductance
    return equilibrium + (case.initial_k - equilibrium) * math.exp(-conductance * case.duration_s / case.capacity_j_k)


def numerical(case: ThermalCase, conductance: float, steps: int) -> float:
    """Backward Euler from energy balance, independent of the analytic solution."""
    if type(steps) is not int or not 1 <= steps <= 20000:
        raise ValueError("numerical work limit")
    dt = case.duration_s / steps
    coefficient = dt / case.capacity_j_k
    temperature = case.initial_k
    for _ in range(steps):
        temperature = (temperature + coefficient * (case.load_w + conductance * case.ambient_k)) / (1 + coefficient * conductance)
    return temperature


def investigate(case: ThermalCase, candidates: list[float], *, steps: int = 2000) -> dict[str, Any]:
    """Enumerate actual numerical evidence; withhold ambiguous boundary cases."""
    if not 1 <= len(candidates) <= 128 or any(type(x) not in (float, int) or not math.isfinite(x) or not 0.01 <= x <= 10000 for x in candidates) or len(set(candidates)) != len(candidates):
        raise ValueError("invalid finite design inventory")
    rows: list[dict[str, Any]] = []
    for conductance in sorted(candidates):
        exact = closed_form(case, conductance)
        computed = numerical(case, conductance, steps)
        # Constant-source first-order model is monotonic, so peak is an endpoint.
        exact_peak = max(case.initial_k, exact)
        numeric_peak = max(case.initial_k, computed)
        discrepancy = abs(exact_peak - numeric_peak)
        # A tolerance guard band avoids claiming robust feasibility near a limit.
        if discrepancy > case.tolerance_k:
            status = 'model_disagreement'
        elif max(exact_peak, numeric_peak) + case.tolerance_k <= case.limit_k:
            status = 'simulated_feasible'
        elif min(exact_peak, numeric_peak) - case.tolerance_k > case.limit_k:
            status = 'simulated_infeasible'
        else:
            status = 'withheld_boundary'
        rows.append({'conductance_w_k': conductance, 'analytic_peak_k': exact_peak,
                     'numerical_peak_k': numeric_peak, 'discrepancy_k': discrepancy,
                     'status': status})
    feasible: list[float] = [r['conductance_w_k'] for r in rows if r['status'] == 'simulated_feasible']
    return {'schema': 'wave20.thermal-study.v1', 'case': asdict(case), 'rows': rows,
            'steps_per_candidate': steps, 'selected_conductance_w_k': min(feasible) if feasible else None,
            'objective': 'minimize conductance among enumerated simulated-feasible values',
            'scope': 'constant load; lumped capacitance; no experimental calibration', 'authorization': False}

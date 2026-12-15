"""Advisory integer representation discovery using the retained Zero learner.

The verifier accepts a deliberately restricted, closed numeric language. No
calls, arbitrary Python, IO, permissions, or claims of physical validation.
"""
from __future__ import annotations

from collections.abc import Callable
from dataclasses import asdict, dataclass
from itertools import product
from typing import Any

from ix_blackfox.authority_crypto.encoding import digest
from ix_blackfox.engineering.contracts import detached
from ix_zero.representation_growth import RepresentationMemory

Point = tuple[int, int, int]
Reference = Callable[[Point], int]
Rows = list[tuple[Point, tuple[int]]]
LIMIT = 10**9


def _integer(value: Any) -> int:
    if type(value) is not int or abs(value) > LIMIT:
        raise ValueError('invalid bounded integer')
    return value


def _point(value: Point) -> Point:
    if type(value) is not tuple or len(value) != 3:
        raise ValueError('three integer inputs required')
    return (_integer(value[0]), _integer(value[1]), _integer(value[2]))


def discover(source: Rows, pool: Rows, audits: dict[str, Rows], roots: dict[str, list[str]],
             *, budget: int = 16000) -> dict[str, Any]:
    """Fit using only source, bounded queries and declared audit cohorts.

    Audit input coordinates (not labels) are visible to Zero's search. The
    final design scenarios are never passed here. Declared roots are not
    independently established provenance.
    """
    for cohort in (source, pool, *audits.values()):
        for point, output in cohort:
            _point(point)
            if type(output) is not tuple or len(output) != 1:
                raise ValueError('single integer output required')
            _integer(output[0])
    learner = RepresentationMemory()
    report = learner.learn('engineering_metric', source, pool, audits, provenance=roots,
                           budget=budget, depth=1, beam=12, max_nodes=7, query_budget=2)
    result: dict[str, Any] = detached(report)
    return result


def evaluate(model: dict[str, Any], point: Point) -> int:
    """Validate and interpret both branches, independently of Zero.

    Structural checks cover even the unselected branch. Evaluation is lazy,
    so valid conditional guards may avoid undefined operations. Call-bearing
    models are deliberately not admitted to this numeric advisory interface.
    """
    point = _point(point)
    if (set(model) != {'input_types', 'output_types', 'tree', 'cost', 'dependencies', 'generation'}
            or model['input_types'] != ['int'] * 3 or model['output_types'] != ['int']
            or model['dependencies'] != [] or type(model['generation']) is not int
            or model['generation'] != 1 or type(model['cost']) is not int
            or not 1 <= model['cost'] <= 64):
        raise ValueError('unsupported representation contract')
    numeric = {'add', 'sub', 'mul', 'min', 'max', 'mod', 'floordiv', 'xor'}
    comparisons = {'eq', 'lt', 'le'}
    nodes = 0

    def check_expression(expr: Any, depth: int, *, predicate: bool = False) -> None:
        nonlocal nodes
        nodes += 1
        if nodes > 64 or depth > 8 or type(expr) is not list or not expr or type(expr[0]) is not str:
            raise ValueError('expression bounds')
        op = expr[0]
        if predicate:
            if len(expr) != 3 or op not in comparisons:
                raise ValueError('invalid predicate')
        elif op in {'arg', 'const'}:
            if len(expr) != 2:
                raise ValueError('invalid atom')
            val = _integer(expr[1])
            if op == 'arg' and not 0 <= val < 3:
                raise ValueError('invalid argument index')
            return
        elif len(expr) != 3 or op not in numeric:
            raise ValueError('unsupported operator')
        check_expression(expr[1], depth + 1)
        check_expression(expr[2], depth + 1)

    def check_tree(tree: Any, depth: int) -> None:
        nonlocal nodes
        nodes += 1
        if nodes > 64 or depth > 2 or type(tree) is not list or not tree:
            raise ValueError('tree bounds')
        if len(tree) == 2 and tree[0] == 'leaf' and type(tree[1]) is list and len(tree[1]) == 1:
            check_expression(tree[1][0], 0)
        elif len(tree) == 4 and tree[0] == 'if':
            check_expression(tree[1], 0, predicate=True)
            check_tree(tree[2], depth + 1)
            check_tree(tree[3], depth + 1)
        else:
            raise ValueError('invalid tree')

    def calculate(expr: Any) -> int:
        op = expr[0]
        if op == 'arg':
            return point[expr[1]]
        if op == 'const':
            return _integer(expr[1])
        a, b = calculate(expr[1]), calculate(expr[2])
        if op == 'add':
            value = a + b
        elif op == 'sub':
            value = a - b
        elif op == 'mul':
            value = a * b
        elif op == 'min':
            value = min(a, b)
        elif op == 'max':
            value = max(a, b)
        elif op == 'xor':
            value = a ^ b
        elif op == 'mod' and b > 0:
            value = a % b
        elif op == 'floordiv' and b != 0:
            value = a // b
        elif op == 'eq':
            value = int(a == b)
        elif op == 'lt':
            value = int(a < b)
        elif op == 'le':
            value = int(a <= b)
        else:
            raise ValueError('undefined arithmetic')
        return _integer(value)

    tree = model['tree']
    check_tree(tree, 0)
    while tree[0] == 'if':
        tree = tree[2] if calculate(tree[1]) else tree[3]
    return calculate(tree[1][0])


@dataclass(frozen=True, slots=True)
class DesignSpec:
    """Host-approved finite axes, scenarios, limits and positive cost weights."""

    first: tuple[int, ...]
    second: tuple[int, ...]
    scenarios: tuple[int, ...]
    lower: int
    upper: int
    cost_weights: tuple[int, int] = (1, 1)

    def __post_init__(self) -> None:
        for axis in (self.first, self.second, self.scenarios):
            if type(axis) is not tuple or not 1 <= len(axis) <= 32:
                raise ValueError('axis bounds')
            if any(not 0 <= _integer(v) <= 10000 for v in axis) or len(set(axis)) != len(axis):
                raise ValueError('invalid or duplicate axis values')
        if len(self.first) * len(self.second) * len(self.scenarios) > 4096:
            raise ValueError('scenario budget')
        if _integer(self.lower) > _integer(self.upper):
            raise ValueError('invalid limits')
        if (type(self.cost_weights) is not tuple or len(self.cost_weights) != 2
                or any(not 1 <= _integer(v) <= 10000 for v in self.cost_weights)):
            raise ValueError('invalid cost weights')


def _study(spec: DesignSpec, predict: Reference) -> dict[str, Any]:
    rows: list[dict[str, Any]] = []
    for a, b in product(sorted(spec.first), sorted(spec.second)):
        checks = [{'scenario': s, 'value': _integer(predict((a, b, s)))} for s in sorted(spec.scenarios)]
        failures = [{'scenario': c['scenario'], 'mode': 'below_minimum' if c['value'] < spec.lower else 'above_maximum'}
                    for c in checks if not spec.lower <= c['value'] <= spec.upper]
        rows.append({'design': [a, b], 'checks': checks, 'failures': failures,
                     'cost': a * spec.cost_weights[0] + b * spec.cost_weights[1],
                     'worst_magnitude': max(abs(c['value']) for c in checks), 'feasible': not failures})
    feasible = [r for r in rows if r['feasible']]
    front = [r['design'] for r in feasible if not any(
        s['cost'] <= r['cost'] and s['worst_magnitude'] <= r['worst_magnitude'] and
        (s['cost'], s['worst_magnitude']) != (r['cost'], r['worst_magnitude']) for s in feasible)]
    selected = min(feasible, key=lambda r: (r['cost'], r['worst_magnitude'], r['design']))['design'] if feasible else None
    return {'requirements': detached(asdict(spec)), 'rows': rows, 'pareto': front, 'selected': selected,
            'status': 'conditional_proposal' if selected is not None else 'withheld_infeasible',
            'authorization': False}


def propose_design(report: dict[str, Any], spec: DesignSpec) -> dict[str, Any]:
    """Generate configurations and optimize two objectives, before truth access."""
    model = report.get('candidate')
    if (report.get('promoted') is not True or not isinstance(model, dict)
            or report.get('representation_id') != digest(model)):
        raise ValueError('representation not promoted by experimental learner')
    study = _study(spec, lambda point: evaluate(model, point))
    return {'schema': 'wave20.numeric-design.v1', 'model_digest': digest(model), **study}


def reference_study(spec: DesignSpec, reference: Reference) -> dict[str, Any]:
    """Conventional exhaustive design oracle; actual reference cost is charged."""
    rows: list[dict[str, Any]] = []
    # Separate enumeration and front construction from the proposal path.
    for a in sorted(spec.first):
        for b in sorted(spec.second):
            values = {scenario: _integer(reference((a, b, scenario))) for scenario in sorted(spec.scenarios)}
            failures: list[dict[str, Any]] = []
            for scenario, value in values.items():
                if value < spec.lower:
                    failures.append({'scenario': scenario, 'mode': 'below_minimum'})
                elif value > spec.upper:
                    failures.append({'scenario': scenario, 'mode': 'above_maximum'})
            rows.append({'design': [a, b], 'checks': [{'scenario': k, 'value': v} for k, v in values.items()],
                         'failures': failures, 'feasible': not failures,
                         'cost': sum(x * w for x, w in zip((a, b), spec.cost_weights, strict=True)),
                         'worst_magnitude': max(map(abs, values.values()))})
    ranked = sorted((r for r in rows if r['feasible']),
                    key=lambda r: (r['cost'], r['worst_magnitude'], r['design']))
    # A lower-cost row dominates when its risk is <= current risk. At
    # equal cost, retain ties in the minimum risk (distinct configurations).
    best_risk: int | None = None
    best_cost: int | None = None
    front = []
    for row in ranked:
        risk, cost = int(row['worst_magnitude']), int(row['cost'])
        if best_risk is None or risk < best_risk:
            best_risk, best_cost = risk, cost
            front.append(row['design'])
        elif risk == best_risk and cost == best_cost:
            front.append(row['design'])
    selected = ranked[0]['design'] if ranked else None
    return {'requirements': detached(asdict(spec)), 'rows': rows, 'pareto': sorted(front),
            'selected': selected, 'status': 'conditional_proposal' if selected is not None else 'withheld_infeasible',
            'authorization': False}


def verify_design(report: dict[str, Any], spec: DesignSpec, proposal: dict[str, Any],
                  reference: Reference) -> dict[str, Any]:
    """Replay against verifier-owned outcomes, not candidate-selected truth.

    Full finite-grid verification is expensive; no observation saving claim.
    This assessment cannot grant operational admission or execute actions.
    """
    expected = propose_design(report, spec)
    if proposal != expected or digest(proposal) != digest(expected):
        raise ValueError('proposal replay mismatch')
    truth = reference_study(spec, reference)
    errors = []
    for predicted, actual in zip(expected['rows'], truth['rows'], strict=True):
        for p, a in zip(predicted['checks'], actual['checks'], strict=True):
            if p['value'] != a['value']:
                errors.append({'design': actual['design'], 'scenario': a['scenario'],
                               'predicted': p['value'], 'reference': a['value']})
    accepted = not errors and {k: v for k, v in expected.items() if k not in {'schema', 'model_digest'}} == truth
    return {'schema': 'wave20.numeric-design-assessment.v1', 'proposal_digest': digest(proposal),
            'accepted': accepted, 'errors': errors, 'reference': truth,
            'reference_calls': len(spec.first) * len(spec.second) * len(spec.scenarios),
            'selected': truth['selected'] if accepted else None, 'authorization': False}

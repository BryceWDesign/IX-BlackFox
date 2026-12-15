"""Host-bounded Zero lifecycle adapter; no dispatch or gateway credentials."""
from __future__ import annotations

from dataclasses import dataclass
from itertools import product
from typing import Any

from ix_blackfox.authority_crypto.encoding import digest
from ix_blackfox.engineering.contracts import Observation, detached
from ix_zero.lifecycle_v10 import Grant, Lifecycle


def grant(row: Observation, *, labeled: bool, budget: int | None = None) -> Any:
    if labeled != (row.reference is not None):
        raise ValueError("reference boundary")
    return Grant(row.episode, len(row.ports) // 3,
                 lambda slot, port: row.ports[3 * slot + port],
                 (lambda: row.reference) if labeled else None, budget=budget)


@dataclass(frozen=True, slots=True)
class AcquisitionJob:
    """Host-granted immutable static training and calibration inventories."""

    source: tuple[Observation, ...]
    calibration: tuple[Observation, ...]
    budget: int | None = None

    def __post_init__(self) -> None:
        if (type(self.source) is not tuple or type(self.calibration) is not tuple
                or not 1 <= len(self.source) <= 512 or not 1 <= len(self.calibration) <= 512):
            raise ValueError("cohort bounds")
        if any(not isinstance(row, Observation) for row in self.source + self.calibration):
            raise ValueError("invalid observation")
        if any(len(row.ports) != 3 * self.arity or row.reference is None
               for row in self.source + self.calibration):
            raise ValueError("inconsistent labeled cohort")
        if self.budget is not None and (type(self.budget) is not int or not 0 <= self.budget <= 3 * self.arity):
            raise ValueError("invalid probe budget")

    @property
    def arity(self) -> int:
        return len(self.source[0].ports) // 3


class CognitiveLab:
    """Experimental state, never an operational permission store."""

    def __init__(self, *, raw_only: bool = False) -> None:
        self._learner = Lifecycle(raw_only=raw_only)

    def acquire(self, name: str, source: list[Observation], calibration: list[Observation],
                *, budget: int | None = None) -> dict[str, Any]:
        result: dict[str, Any] = self.acquire_round({name: AcquisitionJob(tuple(source), tuple(calibration), budget)})[name]
        return result

    def acquire_round(self, jobs: dict[str, AcquisitionJob]) -> dict[str, Any]:
        """Experimentally acquire several tasks against one frozen prior bank."""
        if not 1 <= len(jobs) <= 12:
            raise ValueError("job inventory")
        episodes: set[str] = set()
        grants: dict[str, Any] = {}
        for name, job in jobs.items():
            if not name.isascii() or not name.isidentifier() or len(name) > 48:
                raise ValueError("invalid capability name")
            if not isinstance(job, AcquisitionJob):
                raise ValueError("invalid acquisition job")
            for row in job.source + job.calibration:
                if row.episode in episodes:
                    raise ValueError("duplicate episode in acquisition round")
                episodes.add(row.episode)
            grants[name] = (job.arity, [grant(row, labeled=True, budget=job.budget) for row in job.source],
                            [grant(row, labeled=True, budget=job.budget) for row in job.calibration])
        result: dict[str, Any] = detached(self._learner.acquire_round(grants))
        return result

    def candidate(self) -> dict[str, Any]:
        state = self._learner.state()
        usable = {name: key for name, key in state['aliases'].items() if key not in state['blocked']}
        bank = {key: value for key, value in state['bank'].items() if key not in state['blocked']}
        payload: dict[str, Any] = detached({'schema': 'wave20.candidate.v1', 'bank': bank,
            'aliases': usable, 'events': state['events'], 'authorization': False})
        return {'payload': payload, 'digest': digest(payload)}

    def predict(self, name: str, row: Observation, *, budget: int | None = None) -> dict[str, Any]:
        result: dict[str, Any] = detached(self._learner.predict(name, grant(row, labeled=False, budget=budget)))
        return result

    def monitor(self, name: str, row: Observation) -> dict[str, Any]:
        result: dict[str, Any] = detached(self._learner.monitor(name, grant(row, labeled=True)))
        return result

    def repair(self, name: str, relation: str, sparse: list[Observation],
               direct: list[Observation], descendants: dict[str, list[Observation]]) -> dict[str, Any]:
        """Run Zero's reciprocal repair using explicit, fresh host references."""
        from ix_zero.reciprocal_v10 import measure

        def measurements(rows: list[Observation]) -> list[Any]:
            if not 1 <= len(rows) <= 128 or any(r.reference is None for r in rows):
                raise ValueError('repair requires bounded labeled measurements')
            return [measure(r.episode, len(r.ports) // 3,
                            lambda i, j, r=r: r.ports[3 * i + j],
                            lambda r=r: r.reference) for r in rows]

        result: dict[str, Any] = detached(self._learner.repair_instrument(
            name, relation, measurements(sparse), measurements(direct),
            {n: [grant(r, labeled=True) for r in cohort] for n, cohort in descendants.items()}))
        return result

    def retained(self, index: int, name: str, row: Observation, *, prior_context: bool) -> dict[str, Any]:
        result: dict[str, Any] = detached(self._learner.predict_retained(
            index, name, grant(row, labeled=False), prior_context=prior_context))
        return result

    def acquire_instrument(self, name: str, source: list[Observation], calibration: list[Observation],
                           *, depth: int = 2) -> dict[str, Any]:
        """Learn conditional observation sequences from static matched-start rows.

        Source paths are replayed from host-supplied static observations, not
        represented as real physical interventions or an independent cohort.
        """
        from ix_zero.instrument_v10 import Corpus, Recorder, learn

        if not name.isascii() or not name.isidentifier() or len(name) > 48:
            raise ValueError('invalid capability name')
        rows = source + calibration
        if (type(depth) is not int or not 1 <= depth <= 3 or not 1 <= len(source) <= 128
                or not 1 <= len(calibration) <= 128 or any(len(r.ports) != 3 or r.reference is None for r in rows)
                or len({r.episode for r in rows}) != len(rows)):
            raise ValueError('invalid static instrument observations')
        actions = ('port0', 'port1', 'port2')
        groups: list[Any] = []
        for row in source:
            group = []
            for i, path in enumerate(product(actions, repeat=depth)):
                recorder = Recorder(f'{row.episode}:path:{i}', actions, depth,
                                    lambda action, row=row: row.ports[actions.index(action)],
                                    reference=lambda row=row: row.reference)
                for action in path:
                    recorder.probe(action)
                recorder.reference()
                group.append(recorder.receipts)
            groups.append(group)
        corpus = Corpus(actions, depth, groups)
        result: dict[str, Any] = detached(self._learner.acquire_instrument(
            name, corpus, [grant(r, labeled=True) for r in calibration]))
        # The original Zero fixed control optimizes all legal schedules with
        # early stopping. Retain its work and failures rather than use a weak
        # hand-selected schedule. This is not a claim against adaptive trees.
        result['fixed_control'] = detached(learn(corpus, mode='fixed'))
        return result

"""Host-scoped cumulative development, never an operational admission mechanism."""
from __future__ import annotations

from collections.abc import Callable
from typing import Any

from ix_blackfox.engineering.cognition import AcquisitionJob, CognitiveLab


def develop(lab: CognitiveLab, tasks: dict[str, Callable[[int], AcquisitionJob]],
            *, max_rounds: int = 3) -> dict[str, Any]:
    """Offer all remaining tasks in each epoch and retry only after progress.

    The trusted host supplies fresh labeled cohorts per epoch. All tasks in an
    epoch see the same frozen bank; tasks accepted internally are experimental,
    not independently assessed or authorized. The scheduler never invents new
    tasks, references, permissions, or additional budget. Stop at a plateau.
    """
    if type(max_rounds) is not int or not 1 <= max_rounds <= 6 or not 1 <= len(tasks) <= 12:
        raise ValueError('development bounds')
    initial = lab.candidate()['payload']['aliases']
    if set(tasks) & set(initial) or len(tasks) + len(initial) > 12:
        raise ValueError('development inventory')
    pending = dict(tasks)
    rounds: list[dict[str, Any]] = []
    status = 'round_limit'
    for epoch in range(max_rounds):
        before = lab.candidate()
        jobs = {name: factory(epoch) for name, factory in pending.items()}
        attempts = lab.acquire_round(jobs)
        admitted = sorted(name for name, record in attempts.items() if record['tool'] is not None)
        after = lab.candidate()
        rounds.append({'epoch': epoch, 'before': before['digest'], 'after': after['digest'],
                       'prior_aliases': before['payload']['aliases'], 'admitted': admitted,
                       'attempts': attempts})
        for name in admitted:
            del pending[name]
        if not pending:
            status = 'complete_declared_inventory'
            break
        if not admitted:
            status = 'plateau'
            break
    return {'schema': 'wave20.development.v1', 'rounds': rounds, 'pending': sorted(pending),
            'status': status, 'authorization': False}

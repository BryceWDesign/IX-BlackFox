"""Optional local neural comparison; proposal scores never grant admission."""
from __future__ import annotations

from importlib import import_module
from typing import Any


def compare_backends(*, seed: int = 20, steps: int = 100) -> dict[str, Any]:
    """Run the same Zero MLP initialization and training data in both backends.

    A finite demonstration of interoperability, not generalization: source and
    assessment cover the same Boolean input domain under different episodes.
    """
    if type(seed) is not int or not 0 <= seed < 2**32 or type(steps) is not int or not 1 <= steps <= 500:
        raise ValueError("neural experiment bounds")
    np = import_module("numpy")

    from ix_zero.neural_v10 import CustomMLP, torch_train

    x = np.asarray([[a, b] for a in (0, 1) for b in (0, 1)], dtype=np.float64)
    y = np.asarray([int(a != b) for a, b in x], dtype=np.float64)
    custom = CustomMLP(2, hidden=8, seed=seed)
    torch_model = CustomMLP(2, hidden=8, seed=seed)
    custom.train(x, y, steps=steps)
    torch_train(torch_model, x, y, steps=steps)
    a = custom.logits(x)
    b = torch_model.logits(x)
    return {'schema': 'wave20.neural-comparison.v1', 'steps_per_backend': steps,
            'training_rows_per_backend': custom.rows, 'seed': seed,
            'custom_correct': int(np.sum((a >= 0) == y)), 'torch_correct': int(np.sum((b >= 0) == y)),
            'max_logit_difference': float(np.max(np.abs(a - b))),
            'conventional_truth_table_correct': 4, 'authorization': False,
            'scope': 'finite XOR interoperability; not independent generalization'}

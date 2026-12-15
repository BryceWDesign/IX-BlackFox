from __future__ import annotations

import pytest

from ix_blackfox.engineering.neural import compare_backends


def test_optional_zero_custom_and_torch_backends():
    pytest.importorskip('numpy')
    pytest.importorskip('torch')
    result = compare_backends(steps=20)
    assert result['max_logit_difference'] < 1e-8
    assert result['custom_correct'] == result['torch_correct']
    assert result['training_rows_per_backend'] == 80
    assert result['authorization'] is False

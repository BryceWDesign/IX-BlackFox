from __future__ import annotations

import pytest

from ix_blackfox.engineering.thermal import ThermalCase, investigate


def test_thermal_model_comparison_and_selection():
    result = investigate(ThermalCase(300, 300, 100, 200, 600, 330), [1, 2, 3, 4, 5, 6])
    assert result['selected_conductance_w_k'] == 4
    assert [row['status'] for row in result['rows']] == ['simulated_infeasible'] * 3 + ['simulated_feasible'] * 3
    assert result['authorization'] is False


def test_disagreement_and_boundary_withheld():
    result = investigate(ThermalCase(300, 300, 100, 200, 600, 330), [1, 2], steps=1)
    assert result['selected_conductance_w_k'] is None
    assert any(row['status'] == 'model_disagreement' for row in result['rows'])
    result = investigate(ThermalCase(300, 300, 100, 200, 600, 325), [4])
    assert result['rows'][0]['status'] == 'withheld_boundary'
    assert result['selected_conductance_w_k'] is None


def test_invalid_input_rejected():
    with pytest.raises(ValueError):
        ThermalCase(300, 300, float('nan'), 200, 600, 330)
    with pytest.raises(ValueError):
        investigate(ThermalCase(300, 300, 100, 200, 600, 330), [0])

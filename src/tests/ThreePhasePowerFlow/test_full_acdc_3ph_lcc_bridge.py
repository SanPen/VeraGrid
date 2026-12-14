"""LCC bridge model and derivatives for the coupled unbalanced formulation."""

import numpy as np
import pytest
from VeraGridEngine.Simulations.PowerFlow.Formulations.pf_full_acdc_with_negative_poles import calculate_lcc_residuals
from VeraGridEngine.Simulations.PowerFlow3ph.Formulations.pf_full_acdc_3ph import lcc_bridge_equations


def evaluate_bridge(data: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Evaluate two LCC stations with a shared set of physical data."""
    return lcc_bridge_equations(
        data[:, 0], data[:, 1], data[:, 2], np.array([320.0, 320.0]), np.array([160.0, 0.0]),
        np.array([230.0, 110.0]), data[:, 3], data[:, 4], data[:, 5], data[:, 6], np.array([1.0, -1.0]),
        np.array([0.85, 1.15]), np.array([1.05, 0.95]), np.array([8.0, 5.0]), np.array([0.2, 0.1]),
        np.array([2.0, 1.0]), 100.0)


def test_bridge_matches_existing_model_and_finite_differences() -> None:
    """Check both pole directions, an explicit return and unequal voltage bases."""
    values: np.ndarray = np.array([[1.03, 0.96, -0.02, -0.4, 0.15, 0.25, 0.10],
                                   [0.98, -0.95, 0.0, -0.3, 0.12, 2.7, 0.08]])
    pbase: np.ndarray = np.array([320.0, 320.0])
    rbase: np.ndarray = np.array([160.0, 0.0])
    acbase: np.ndarray = np.array([230.0, 110.0])
    direction: np.ndarray = np.array([1.0, -1.0])
    ratio: np.ndarray = np.array([0.85, 1.15])
    tap: np.ndarray = np.array([1.05, 0.95])
    reactance: np.ndarray = np.array([8.0, 5.0])
    resistance: np.ndarray = np.array([0.2, 0.1])
    bridges: np.ndarray = np.array([2.0, 1.0])
    actual, derivative = evaluate_bridge(values)
    # Balanced solver receives voltage magnitudes and angles for all buses.
    vbase: np.ndarray = np.array([320.0, 320.0, 160.0, 230.0, 110.0])
    v: np.ndarray = np.array([values[0, 1], values[1, 1], values[0, 2], values[0, 0], values[1, 0]])
    idx: np.ndarray = np.array([0, 1])
    empty: np.ndarray = np.array([], dtype=int)
    existing = calculate_lcc_residuals(
        indices=idx, positive_bus=np.array([0, 1]), negative_bus=np.array([2, -1]),
        ac_bus=np.array([3, 4]), voltage_base=vbase, modes=np.array([1, -1]), poles=np.array([1, 1]),
        setpoints=np.zeros(2), ratios=ratio, taps=tap, reactance=reactance, resistance=resistance,
        bridges=bridges, sbase=100.0, vm=np.abs(v), va=np.where(v < 0, np.pi, 0.0),
        current=values[:, 3], reactive=values[:, 4], alpha=values[:, 5], overlap=values[:, 6],
        original_order=np.zeros(2), margins=np.zeros(2), voltage_rows=idx, current_rows=empty,
        power_rows=empty, firing_rows=empty, extinction_rows=empty, margin_current_rows=empty,
        margin_power_rows=empty, control_source=idx, return_rows=np.array([0]), source_return_rows=np.array([0]))
    np.testing.assert_allclose(actual, np.column_stack(existing[:3]), atol=1e-14)
    step: float = 1e-6
    finite: np.ndarray = np.empty_like(derivative)
    for column in range(values.shape[1]):
        offset: np.ndarray = np.zeros_like(values)
        offset[:, column] = step
        finite[:, :, column] = (evaluate_bridge(values + offset)[0] - evaluate_bridge(values - offset)[0]) / (2 * step)
    np.testing.assert_allclose(derivative, finite, atol=2e-9)


def test_bridge_rejects_zero_commutation_reactance() -> None:
    """A degenerate commutation circuit must not produce silent divisions by zero."""
    one: np.ndarray = np.ones(1)
    zero: np.ndarray = np.zeros(1)
    with pytest.raises(ValueError, match="LCC electrical"):
        lcc_bridge_equations(one, one, zero, one, zero, one, one, one, one, one,
                             one, one, one, zero, zero, one, 100.0)

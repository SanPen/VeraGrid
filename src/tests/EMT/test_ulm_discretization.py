"""Independent checks of the ULM delayed-pole coefficients."""

import numpy as np
import pytest

from VeraGridEngine.Simulations.EMT.ULM_Sim.ulm_discretization import build_ulm_delayed_pole_step


@pytest.mark.parametrize('delay_steps', (0.0, 3.0, 3.125, 3.5, 3.875))
def test_ulm_delayed_pole_step_integrates_piecewise_linear_history(delay_steps: float) -> None:
    """Compare a complete pole step with independent integration of delayed samples.

    :param delay_steps: Transport delay in multiples of the integration step.
    :return: None.
    """
    step_s: float = 0.125
    poles: np.ndarray = np.array([-0.25 + 2.0j, -0.25 - 2.0j, -3.0, -1.0e-8], dtype=complex)
    interpolation_variables: np.ndarray = np.array([1.0, 0.73 - 0.22j])
    previous_state: np.ndarray = np.array([0.3 + 0.1j, 0.0])
    nodes: np.ndarray
    weights: np.ndarray
    nodes, weights = np.polynomial.legendre.leggauss(16)
    # Shifted interpolation changes slope at the fractional part of the transport delay.
    fraction: float = delay_steps % 1.0
    expected: np.ndarray = previous_state[:, None] * np.exp(poles * step_s)
    for left, right in ((0.0, fraction), (fraction, 1.0)):
        time: np.ndarray = 0.5 * (right + left + (right - left) * nodes)
        offsets: np.ndarray = 1.0 + delay_steps - time
        index: np.ndarray = np.floor(offsets)
        alpha: np.ndarray = offsets - index
        q: np.ndarray = interpolation_variables[:, None]
        history: np.ndarray = q ** index * (1.0 - alpha + alpha * q)
        exponential: np.ndarray = np.exp(step_s * (1.0 - time[:, None]) * poles)
        expected += 0.5 * step_s * (right - left) * ((history * weights) @ exponential)
    # Drive the actual recurrence coefficients with the same history sequences.
    discrete = build_ulm_delayed_pole_step(poles_s=poles, time_step_s=step_s, delay_s=delay_steps * step_s)
    tap_offsets: np.ndarray = discrete.delay_steps + np.arange(3)
    actual: np.ndarray = previous_state[:, None] * discrete.pole_multipliers
    actual += (interpolation_variables[:, None] ** tap_offsets) @ discrete.input_weights
    assert discrete.delay_steps == int(delay_steps)
    np.testing.assert_allclose(actual, expected, rtol=2e-14, atol=2e-15)
    # DC gain must not depend on the fractional part of the delay.
    np.testing.assert_allclose(np.sum(discrete.input_weights, axis=0) / -np.expm1(poles * step_s),
                               -1.0 / poles, rtol=2e-14, atol=2e-15)

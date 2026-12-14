"""Fraction-to-boundary steps must not depend on variable units or scale."""
import numpy as np
import pytest

from VeraGridEngine.Simulations.OPF.NumericalMethods.newton_raphson_ips_fx import step_calculation


@pytest.mark.parametrize("scale", (1.0, 1e-10, 1e-20, 1e20))
@pytest.mark.parametrize("direction", (-0.5, -2.0))
def test_ips_positivity_step_is_scale_invariant(scale: float, direction: float) -> None:
    """Keep a safe full step, or approach the true boundary with the requested margin.

    :param scale: Common scaling of the positive variable and its direction.
    :param direction: Relative negative direction.
    :return: None.
    """
    value: np.ndarray = np.array([scale, 2.0 * scale])
    delta: np.ndarray = np.array([direction * scale, scale])
    margin: float = .99995
    expected: float = 1.0 if direction == -.5 else margin / 2.0
    alpha: float = step_calculation(value, delta, tau=margin)
    np.testing.assert_allclose(alpha, expected, rtol=1e-14, atol=0.)
    assert np.all(value + alpha * delta > 0.)

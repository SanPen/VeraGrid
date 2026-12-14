"""VSC power and loss consistency with the balanced AC/DC equations."""

import numpy as np
from VeraGridEngine.Simulations.PowerFlow3ph.Formulations.pf_full_acdc_3ph import vsc_power_balance


def test_vsc_balance_sign_and_derivatives() -> None:
    """Check both power directions and each local analytical derivative."""
    values: np.ndarray = np.array([[1.0, 0.96, -0.02, 0.5, -0.47, 0.12],
                                   [0.94, -0.95, 0.01, -0.4, -0.36, -0.08]])
    coefficients: np.ndarray = np.array([[0.01, 0.02, 0.03], [0.02, 0.01, 0.04]])
    residual, derivative = vsc_power_balance(*values.T, *coefficients.T)
    current: np.ndarray = np.hypot(values[:, 4], values[:, 5]) / values[:, 0]
    expected: np.ndarray = (coefficients[:, 0] + coefficients[:, 1] * current
                            + coefficients[:, 2] * current ** 2 - values[:, 4]
                            - (values[:, 1] - values[:, 2]) * values[:, 3])
    np.testing.assert_allclose(residual, expected)
    step: float = 1e-6
    finite: np.ndarray = np.zeros_like(values)
    for column in range(values.shape[1]):
        offset: np.ndarray = np.zeros_like(values)
        offset[:, column] = step
        plus: np.ndarray = vsc_power_balance(*(values + offset).T, *coefficients.T)[0]
        minus: np.ndarray = vsc_power_balance(*(values - offset).T, *coefficients.T)[0]
        finite[:, column] = (plus - minus) / (2 * step)
    np.testing.assert_allclose(derivative, finite, atol=1e-10)


def test_vsc_linear_loss_at_zero_current_uses_zero_generalized_derivative() -> None:
    """The physically valid zero-current state retains a finite Newton derivative."""
    residual, derivative = vsc_power_balance(np.ones(1), np.ones(1), np.zeros(1), np.zeros(1),
                                              np.zeros(1), np.zeros(1), np.zeros(1), np.ones(1), np.zeros(1))
    np.testing.assert_array_equal(residual, np.zeros(1))
    np.testing.assert_allclose(derivative, np.array([[0.0, 0.0, 0.0, -1.0, -1.0, 0.0]]))

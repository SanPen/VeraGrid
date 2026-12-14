import numpy as np
from scipy.sparse import csc_matrix

from VeraGridEngine.enumerations import DynamicIntegrationMethod
from VeraGridEngine.Simulations.SmallSignalStabilityEmt.emt_floquet_operator import EmtFloquetOperator


class OneStateProblem:
    def get_states_number(self):
        return 1

    def get_algebraic_var_number(self):
        return 0


def test_trapezoidal_ode_floquet_uses_consistent_initial_derivative():
    h = 0.01
    a = -2.0

    def residual_jacobian(**kwargs):
        return csc_matrix([[2.0 / h - a]])

    op = EmtFloquetOperator(
        problem=OneStateProblem(),
        trajectory=np.array([[1.0], [0.98]]),
        h=h,
        n_states=1,
        method=DynamicIntegrationMethod.DaeTrapezoidal,
        jac_evaluator=residual_jacobian,
        static_params=np.empty(0),
        t_trajectory=np.array([0.0, h]),
    )
    expected = (1.0 + h * a / 2.0) / (1.0 - h * a / 2.0)
    np.testing.assert_allclose(op.matvec(np.array([1.0])), [expected], rtol=1e-13)

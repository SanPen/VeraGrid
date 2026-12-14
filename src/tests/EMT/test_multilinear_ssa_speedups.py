# SPDX-License-Identifier: MPL-2.0
"""Numerical regression checks for compiled multilinear Floquet assembly."""
from __future__ import annotations

import numpy as np
import pytest
from scipy import sparse

from VeraGridEngine.Simulations.EMT.emt_options import EmtOptions
from VeraGridEngine.Simulations.EMT.problems.emt_problem_multilinear import EmtProblemMultilinear
from VeraGridEngine.Simulations.Rms.problems.rms_problem_multilinear import RmsProblemMultilinear
from VeraGridEngine.Utils.Symbolic.symbolic import Var
from VeraGridEngine.enumerations import DynamicIntegrationMethod, EmtProblemTypes, EmtInitializationMethod
from VeraGridEngine.Simulations.SmallSignalStabilityEmt.small_signal_stability_emt_driver import SmallSignalStabilityEmtDriver
from VeraGridEngine.Simulations.SmallSignalStabilityEmt.small_signal_stability_emt_options import SmallSignalStabilityEmtOptions
from tests.EMT.test_real_emt_backend_snapshot import build_two_bus_real_emt_case


class PreparedPolynomialProblem(EmtProblemMultilinear):
    """Prepared monomials for xdot=-2*x+x*z with constraint z=3*x."""
    __slots__ = ()

    def __init__(self, method: DynamicIntegrationMethod) -> None:
        """Prepare a small exact polynomial DAE without a grid initializer.

        :param method: Discrete integration method under test.
        """
        x: Var = Var('x')
        z: Var = Var('z')
        dx: Var = Var('dx', base_var=x)
        self._state_vars = list((x,))
        self._algebraic_vars = list((z,))
        self._diff_vars = list((dx,))
        self._ml_all_vars_sa = list((x, z))
        self.options = EmtOptions(integration_method=method, time_step=.01)
        self.S = sparse.csc_matrix(np.array([[1., 0., 1.], [0., 1., 1.], [0., 0., 0.]]))
        self.Phi = sparse.csr_matrix(np.array([[-2., 0., 1.], [-3., 1., 0.]]))

    def build_multilinear_matrices(self) -> tuple[sparse.csc_matrix, sparse.csr_matrix]:
        """Provide the exact prepared monomials and equation coefficients.

        :return: Monomial structure and equation coefficient matrices.
        """
        assert self.S is not None and self.Phi is not None
        return self.S, self.Phi


def polynomial_residual(values: np.ndarray, alpha: float) -> np.ndarray:
    """Evaluate the independent discrete DAE residual.

    :param values: Current state and algebraic variable.
    :param alpha: Coefficient of the current state in its derivative.
    :return: Differential and algebraic residuals.
    """
    x: float = float(values[0])
    z: float = float(values[1])
    return np.array([alpha*x - (-2*x + x*z), z - 3*x])


@pytest.mark.parametrize('method,coefficient', list((
    (DynamicIntegrationMethod.DaeBackEuler, 1.),
    (DynamicIntegrationMethod.DaeTrapezoidal, 2.),
    (DynamicIntegrationMethod.DaeBDF2, 1.5),
)))
@pytest.mark.parametrize('point', list(((.8, .7), (0., 0.))))
def test_floquet_adapter_matches_discrete_residual(method: DynamicIntegrationMethod,
                                                 coefficient: float,
                                                 point: tuple[float, float]) -> None:
    """Check all integration coefficients by independent finite differences.

    :param method: Integration method.
    :param coefficient: Its numerator in the state derivative coefficient.
    :param point: State and algebraic values, including exact zero factors.
    """
    problem: PreparedPolynomialProblem = PreparedPolynomialProblem(method)
    step: float = .03
    epsilon: float = 1e-6
    alpha: float = coefficient / step
    values: np.ndarray = np.asarray(point)
    directions: np.ndarray = np.eye(2)
    expected: np.ndarray = np.empty((2, 2))
    column: int
    for column in range(2):
        expected[:, column] = (polynomial_residual(values + epsilon*directions[column], alpha)
                               - polynomial_residual(values - epsilon*directions[column], alpha))/(2*epsilon)
    actual: sparse.csc_matrix = problem.get_floquet_jacobian_evaluator()(states=values, h=step)
    np.testing.assert_allclose(actual.toarray(), expected, atol=1e-8)


@pytest.mark.parametrize('zero_fraction', list((0., .2, 1.)))
@pytest.mark.parametrize('index_dtype', list((np.int32, np.int64)))
def test_compiled_monomial_derivatives(zero_fraction: float, index_dtype: type) -> None:
    """Compare signed sparse monomials to independent product differentiation.

    :param zero_fraction: Probability of an exactly zero variable value.
    :param index_dtype: Sparse index width.
    """
    rng: np.random.Generator = np.random.default_rng(8)
    coefficients: np.ndarray = rng.choice(np.array([-1., 0., 0., 0., 1.]), size=(20, 30))
    coefficients[:, 0] = 0.
    matrix: sparse.csc_matrix = sparse.csc_matrix(coefficients)
    matrix.indices = matrix.indices.astype(index_dtype)
    matrix.indptr = matrix.indptr.astype(index_dtype)
    values: np.ndarray = rng.normal(size=20)
    values[rng.random(20) < zero_fraction] = 0.
    expected: np.ndarray = np.zeros((20, 30))
    column: int
    row: int
    other: int
    active: np.ndarray
    product: float
    coefficient: float
    for column in range(30):
        active = np.flatnonzero(coefficients[:, column])
        for row in active:
            product = coefficients[row, column]
            for other in active:
                if other != row:
                    coefficient = coefficients[other, column]
                    product *= coefficient*values[other] + (1 - abs(coefficient))
                else:
                    pass
            expected[row, column] = product
    actual: sparse.csc_matrix = RmsProblemMultilinear._compute_jacobian_sparse_from_S(matrix, values)
    np.testing.assert_allclose(actual.toarray(), expected, atol=1e-14)


@pytest.mark.parametrize('values,expected', list((
    ((5e-13, 2.), (2., 5e-13)),
    ((5e-13, 3e-13), (0., 0.)),
)))
def test_existing_near_zero_rule(values: tuple[float, float], expected: tuple[float, float]) -> None:
    """Preserve the previous threshold behavior at very small factors.

    :param values: Factors straddling the existing zero threshold.
    :param expected: Previous derivative values under that rule.
    """
    matrix: sparse.csc_matrix = sparse.csc_matrix(np.ones((2, 1)))
    actual: sparse.csc_matrix = RmsProblemMultilinear._compute_jacobian_sparse_from_S(matrix, np.asarray(values))
    np.testing.assert_array_equal(actual.toarray().ravel(), np.asarray(expected))


@pytest.mark.parametrize('problem_type', list((EmtProblemTypes.CurrentBalance, EmtProblemTypes.Multilinear)))
def test_public_ssa_constructor_uses_selected_problem(problem_type: EmtProblemTypes) -> None:
    """Exercise public SSA construction on real PF-initialized device models.

    :param problem_type: Native DAE or multilinear backend selected by the caller.
    """
    original: object
    metadata: dict
    original, metadata = build_two_bus_real_emt_case(initialization_method=EmtInitializationMethod.Explicit)
    options: EmtOptions = EmtOptions(problem_type=problem_type,
                                    initialization_method=EmtInitializationMethod.Explicit)
    driver: SmallSignalStabilityEmtDriver = SmallSignalStabilityEmtDriver(
        grid=metadata['grid'], emt_options=options,
        sss_options=SmallSignalStabilityEmtOptions(), pf_results=metadata['pf_results'])
    assert isinstance(driver.problem, EmtProblemMultilinear) == (problem_type == EmtProblemTypes.Multilinear)
    assert np.all(np.isfinite(driver.problem.get_x0()))

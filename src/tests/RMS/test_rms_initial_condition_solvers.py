"""Exercise initial-condition identity through every RMS nonlinear integrator."""

import numpy as np
import pytest
from scipy.sparse import csc_matrix

from VeraGridEngine.basic_structures import Vec, Mat
from VeraGridEngine.Simulations.Rms.numerical.back_euler_fx import BackEulerImplicitIntegration
from VeraGridEngine.Simulations.Rms.numerical.back_euler_ts import BackEulerImplicitTensygrid
from VeraGridEngine.enumerations import ImplicitDiscretization
from VeraGridEngine.Utils.NumericalMethods.emt_sparse_superlu_backend import SuperLUSparseBackendProvider
from tests.RMS.test_adaptive_bdf15 import DecayDae
from tests.RMS.test_rms_sparse_lu_selection import CountingProvider


class InitialConditionDae(DecayDae):
    """Use x'=-x+1+rate+input(t), z=x², with initial algebraic noise."""

    __slots__ = ('initial_rate', 'event_time', 'event_rate')

    def __init__(self, initial_rate: float, event_time: float | None = None) -> None:
        """Prepare a stationary condition, initial decay, or delayed disturbance.

        :param initial_rate: Initial rate at x=1; -1 selects pure decay.
        :param event_time: Optional time of a small input step.
        :return: None.
        """
        super().__init__()
        self.initial_rate: float = initial_rate
        self.event_time: float | None = event_time
        self.event_rate: float = 1e-4
        self._variable_parameters_values = np.zeros(1)
        self._constant_params: Vec = np.empty(0)

    @property
    def constant_params(self) -> Vec:
        return self._constant_params

    def has_fixed_equation_jacobian_pattern(self) -> bool:
        """Use ordinary Jacobian assembly for this small equation block.

        :return: False; the model does not expose a cached raw CSC pattern.
        """
        return False

    def evaluate_equation_jacobian(self, y: Vec, dx: Vec) -> csc_matrix:
        """Assemble raw derivatives in the canonical state/algebraic order.

        :param y: Candidate unknowns.
        :param dx: Unused derivative inputs.
        :return: Exact raw equation Jacobian.
        """
        matrix: csc_matrix = csc_matrix(np.array(((-1.0, 0.0), (-2.0 * y[0], 1.0))))
        return matrix

    def update_with_current_parameters(self, t: float, y: Vec) -> None:
        """Keep the shared Backward Euler boundary update explicit.

        :param t: Target time.
        :param y: Current unknowns.
        :return: None; this model has no procedural state.
        """
        pass

    def resolve_manufacturer_native_boundary(self, t: float, x: Vec) -> None:
        """Declare that this native equation model has no retained assignments.

        :param t: Accepted time.
        :param x: Accepted state vector.
        :return: None.
        """
        pass

    def rhs_state(self, y: Vec, dx: Vec) -> Vec:
        """Evaluate the same physical rate for all discretizations.

        :param y: State and algebraic candidate.
        :param dx: Unused derivative inputs.
        :return: One differential rate.
        """
        result: Vec = -y[:1] + 1.0 + self.initial_rate + self._variable_parameters_values[0]
        return result

    def rhs_algebraic(self, y: Vec, dx: Vec) -> Vec:
        """Keep a nonzero initialization mismatch below the absolute tolerance.

        :param y: Candidate unknowns.
        :param dx: Unused derivative inputs.
        :return: The nonlinear constraint with fixed initialization noise.
        """
        result: Vec = y[1:] - y[:1] * y[:1] + 1e-9
        return result

    def get_dx(self, y: Vec, previous: Vec, derivatives: Vec, h: float) -> Vec:
        """Declare that this derivative-free model needs no history inputs.

        :param y: Candidate unknowns.
        :param previous: Accepted predecessor.
        :param derivatives: Previous derivative vector.
        :param h: Local step size.
        :return: Empty derivative vector.
        """
        result: Vec = np.empty(0)
        return result

    def get_jacobian(self, y: Vec, dx: Vec, h: float) -> csc_matrix:
        """Provide the legacy Backward Euler interface from the same equations.

        :param y: Candidate unknowns.
        :param dx: Unused derivative inputs.
        :param h: Local interval.
        :return: Exact Backward Euler Jacobian.
        """
        matrix: csc_matrix = csc_matrix(np.array(((1.0 + h, 0.0), (-2.0 * y[0], 1.0))))
        return matrix

    def update_variable_params(self, t: float, x_snapshot: Vec | None = None,
                               scheduled_t: float | None = None) -> None:
        """Apply a time-driven input even when no event scheduler is supplied.

        :param t: Equation evaluation time.
        :param x_snapshot: Current candidate, unchanged here.
        :param scheduled_t: Prior scheduling boundary, unused here.
        :return: None.
        """
        if self.event_time is not None and t >= self.event_time:
            self._variable_parameters_values[0] = self.event_rate
        else:
            self._variable_parameters_values[0] = 0.0


def make_initial_condition_solver(solver_class: type, discretization: ImplicitDiscretization | None,
                                  problem: InitialConditionDae, provider: CountingProvider, step: float) -> (
        BackEulerImplicitIntegration | BackEulerImplicitTensygrid):
    """Build actual solvers with comparable loose nonlinear tolerances.

    :param solver_class: Production integrator implementation.
    :param discretization: Discretization of the fixed-step solver, None for the legacy class.
    :param problem: Shared differential-algebraic model.
    :param provider: Actual SuperLU provider with work counters.
    :param step: Output interval in seconds.
    :return: Production solver configured for twenty output steps.
    """
    if solver_class is BackEulerImplicitTensygrid:
        # The legacy implementation has a fixed absolute tolerance of 1e-7.
        return solver_class(problem, 0.0, 20.0 * step, step, 20,
                            sparse_solver_backend_provider=provider)
    else:
        return BackEulerImplicitIntegration(problem, 0.0, 20.0 * step, step, 20, tolerance=1e-3,
                                            sparse_solver_backend_provider=provider,
                                            discretization=discretization)


@pytest.mark.parametrize(('solver_class', 'discretization'), (
    (BackEulerImplicitIntegration, ImplicitDiscretization.BackwardEuler),
    (BackEulerImplicitTensygrid, None),
    (BackEulerImplicitIntegration, ImplicitDiscretization.Midpoint),
    (BackEulerImplicitIntegration, ImplicitDiscretization.Trapezoidal)))
@pytest.mark.parametrize('initial_rate', (0.0, 1e-9, -1.0))
def test_all_integrators_preserve_equilibrium_and_advance_small_steps(
        solver_class: type, discretization: ImplicitDiscretization | None, initial_rate: float) -> None:
    """Require no equilibrium solves and a correct response below timestep tolerance.

    :param solver_class: Production integrator under test.
    :param discretization: Discretization of the fixed-step solver, None for the legacy class.
    :param initial_rate: Exact/noisy equilibrium or nonzero initial decay.
    :return: None; assert the complete saved trajectory and observed solve work.
    """
    problem: InitialConditionDae = InitialConditionDae(initial_rate)
    provider: CountingProvider = CountingProvider(SuperLUSparseBackendProvider())
    step: float = 1e-5 if solver_class is not BackEulerImplicitTensygrid else 1e-8
    solver: BackEulerImplicitIntegration | BackEulerImplicitTensygrid = make_initial_condition_solver(
        solver_class, discretization, problem, provider, step)
    times: Vec
    values: Mat
    initialized: bool
    converged: bool
    times, values, initialized, converged = solver.simulate()
    assert initialized and converged
    assert times.size == 21
    if initial_rate >= 0.0:
        np.testing.assert_array_equal(values, np.broadcast_to(values[0], values.shape))
        assert provider.solves == 0
        assert provider.factorizations == 0
    else:
        np.testing.assert_allclose(values[:, 0], np.exp(-times), rtol=0.0, atol=3e-9)
        assert provider.solves > 0


@pytest.mark.parametrize(('solver_class', 'discretization'), (
    (BackEulerImplicitIntegration, ImplicitDiscretization.BackwardEuler),
    (BackEulerImplicitTensygrid, None),
    (BackEulerImplicitIntegration, ImplicitDiscretization.Midpoint),
    (BackEulerImplicitIntegration, ImplicitDiscretization.Trapezoidal)))
def test_all_integrators_detect_later_inputs(solver_class: type,
                                             discretization: ImplicitDiscretization | None) -> None:
    """A sub-tolerance input must end the unchanged-initial-condition shortcut.

    :param solver_class: Production integrator under test.
    :param discretization: Discretization of the fixed-step solver, None for the legacy class.
    :return: None; assert initial equilibrium and later physical advancement.
    """
    problem: InitialConditionDae = InitialConditionDae(0.0, event_time=5e-4)
    provider: CountingProvider = CountingProvider(SuperLUSparseBackendProvider())
    solver: BackEulerImplicitIntegration | BackEulerImplicitTensygrid = make_initial_condition_solver(
        solver_class, discretization, problem, provider, 1e-4)
    times: Vec
    values: Mat
    initialized: bool
    converged: bool
    times, values, initialized, converged = solver.simulate()
    assert initialized and converged
    np.testing.assert_array_equal(values[:4, 0], np.ones(4))
    assert values[-1, 0] > 1.0 + 1e-8
    assert provider.solves > 0

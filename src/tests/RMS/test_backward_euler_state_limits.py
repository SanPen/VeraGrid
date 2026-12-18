# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Projected implicit state constraints and sparse Jacobian rows."""

import numpy as np
import pytest
from scipy import sparse

from VeraGridEngine.Simulations.Rms.numerical.adaptive_bdf12 import AdaptiveBdf12Integration
from VeraGridEngine.Simulations.Rms.numerical.adaptive_bdf15 import AdaptiveBdf15Integration
from VeraGridEngine.Simulations.Rms.numerical.state_limit_residual import StateLimitResidual, StateLimitRow
from VeraGridEngine.Simulations.Rms.numerical.back_euler_fx import BackEulerImplicitIntegration
from VeraGridEngine.Devices.Events.rms_event import RmsEvent
from VeraGridEngine.Devices.Events.rms_events_group import RmsEventsGroup
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Simulations.Rms.problems.rms_problem_dae import RmsProblemDae
from VeraGridEngine.Simulations.Rms.rms_options import RmsOptions
from VeraGridEngine.Templates.Rms.common.control_realization import ControlRealization
from VeraGridEngine.Utils.Sparse.csc_numba import Csc, csc_from_coo
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Var
from tests.RMS.test_adaptive_bdf15 import DecayDae
from tests.RMS.test_rms_problem_block_hierarchy_diffvars import _build_minimal_pf_grid_with_generator
import VeraGridEngine.api as gce


def test_nonvectorized_solver_projects_moving_state_bound() -> None:
    """An event moving a limiter projects the state and permits subsequent recovery.

    :return: None.
    """
    vf: VarFactory = VarFactory()
    vm: Var = vf.add_var('Vm')
    va: Var = vf.add_var('Va')
    p: Var = vf.add_var('P')
    q: Var = vf.add_var('Q')
    reference: Var = vf.add_var('reference')
    control: ControlRealization = ControlRealization(vf, 'moving')
    state: Var = vf.add_var('limited')
    control.differential(state, -state, Const(0.), reference - Const(.2), reference + Const(.2))
    model: Block = Block(children=[control.block], in_vars=[vm, va], out_vars=[p, q],
                         algebraic_vars=[p, q], algebraic_eqs=[p, q],
                         event_dict={reference: Const(0.)})
    grid: gce.MultiCircuit
    pf_results: object
    grid, pf_results = _build_minimal_pf_grid_with_generator(model)
    group: RmsEventsGroup = RmsEventsGroup(name='moving limit')
    grid.add_rms_events_group(group)
    grid.add_rms_event(RmsEvent(device=grid.generators[0], parameter=reference, time=.02, value=1., group=group))
    grid.add_rms_event(RmsEvent(device=grid.generators[0], parameter=reference, time=.06, value=0., group=group))
    problem: RmsProblemDae = RmsProblemDae(grid, RmsOptions(simulation_time=.1, time_step=.01, verbose=0), pf_results)
    problem.set_events_group(group)
    problem.reset_boundary_update_state(0.)
    solver: BackEulerImplicitIntegration = BackEulerImplicitIntegration(
        problem=problem, t0=0., t_end=.1, h=.01, max_iter=100, tolerance=1e-9)
    times, values, initialized, converged = solver.simulate()
    assert initialized and converged
    samples: np.ndarray = np.asarray(values)
    sample_times: np.ndarray = np.asarray(times)
    state_index: int = problem.uid2idx_vars[state.uid]
    assert samples[np.argmin(np.abs(sample_times - .03)), state_index] == pytest.approx(.8, abs=1e-7)
    assert samples[np.argmin(np.abs(sample_times - .07)), state_index] == pytest.approx(.2, abs=1e-7)
    assert samples[np.argmin(np.abs(sample_times - .08)), state_index] < .2


class LimitProblem:
    """Provide runtime parameters to the compiled limit callbacks."""

    variable_parameters_values: np.ndarray = np.zeros(1)


class CompiledLimitProblem:
    """Supply a coupled limit to the production symbolic compiler."""

    def __init__(self) -> None:
        """Build a state whose lower bound and derivative depend on another variable.

        :return: None.
        """
        state: Var = Var('limited')
        other: Var = Var('other')
        self.sys_block: Block = Block(state_vars=[state], algebraic_vars=[other],
                                      state_limits={state: (other, Const(.25) * other, Const(1.))})
        self._uid2idx_vars: dict[int, int] = {state.uid: 0, other.uid: 1}
        self._uid2idx_event_params: dict[int, int] = dict()
        self._uid2idx_params: dict[int, int] = dict()
        self._parameters_values: list[Const] = list()
        self._glob_time: Var = Var('time')
        self._model_state_eq_start_idx: dict[int, int] = {self.sys_block.uid: 0}
        self.variable_parameters_values: np.ndarray = np.zeros(0)


def slope(x: np.ndarray, runtime: np.ndarray, fixed: np.ndarray, sample: float, target: float) -> float:
    """Return the unconstrained derivative driven by the second state."""
    return float(x[1])


def lower(x: np.ndarray, runtime: np.ndarray, fixed: np.ndarray, sample: float, target: float) -> float:
    """Return a lower bound coupled to the second state."""
    return float(.25 * x[1])


def upper(x: np.ndarray, runtime: np.ndarray, fixed: np.ndarray, sample: float, target: float) -> float:
    """Return a fixed upper bound."""
    return 1.


def zero_partial(x: np.ndarray, runtime: np.ndarray, fixed: np.ndarray, sample: float, target: float) -> float:
    """Return the derivative of a constant expression.

    :return: Zero.
    """
    return 0.


def one_partial(x: np.ndarray, runtime: np.ndarray, fixed: np.ndarray, sample: float, target: float) -> float:
    """Return the derivative of the second state.

    :return: One.
    """
    return 1.


def quarter_partial(x: np.ndarray, runtime: np.ndarray, fixed: np.ndarray, sample: float, target: float) -> float:
    """Return the derivative of the moving lower limit.

    :return: One quarter.
    """
    return .25


@pytest.mark.parametrize('previous,velocity,candidate,expected', (
    (.3, -.4, .1, 0.),
    (.3, .4, .5, 0.),
    (.9, .8, 1., 0.),
    (0., .4, .2, 0.),
))
def test_state_constraint_projection_and_release(previous: float, velocity: float,
                                                 candidate: float, expected: float) -> None:
    """Project crossing steps and let an inward derivative leave the boundary."""
    binding: StateLimitResidual = StateLimitResidual.__new__(StateLimitResidual)
    binding.problem = LimitProblem()
    binding.fixed_values = np.zeros(0)
    row: StateLimitRow = StateLimitRow(0, 0, (0, 1), slope, lower, upper,
        ((zero_partial, zero_partial, zero_partial), (one_partial, quarter_partial, zero_partial)))
    binding.rows = [row]
    result: float = binding.residual(row, np.array([candidate, velocity]), np.array([previous, velocity]), .5, .5)
    assert result == pytest.approx(expected)


def test_dynamic_bound_jacobian_preserves_other_rows() -> None:
    """A coupled active bound contributes its derivative to the sparse row."""
    binding: StateLimitResidual = StateLimitResidual.__new__(StateLimitResidual)
    binding.problem = LimitProblem()
    binding.fixed_values = np.zeros(0)
    binding.rows = [StateLimitRow(0, 0, (0, 1), slope, lower, upper,
        ((zero_partial, zero_partial, zero_partial), (one_partial, quarter_partial, zero_partial)))]
    original: Csc = csc_from_coo(2, 2, np.array([0, 1], dtype=np.int32),
                                 np.array([0, 1], dtype=np.int32), np.array([9., 7.]))
    matrix: Csc = binding.apply_jacobian(original, np.array([-.1, -.4]), np.array([.01, -.4]), .5, .5)
    entries: dict[tuple[int, int], float] = {}
    column: int
    for column in range(2):
        entry: int
        for entry in range(matrix.indptr[column], matrix.indptr[column + 1]):
            entries[(int(matrix.indices[entry]), column)] = float(matrix.data[entry])
    assert entries[(0, 0)] == pytest.approx(1., abs=1e-7)
    assert entries[(0, 1)] == pytest.approx(-.25, abs=1e-7)
    assert entries[(1, 1)] == 7.


@pytest.mark.parametrize('previous,other,expected', ((.01, -.4, -.25), (.1, -.4, -.25),
                                                   (.3, .3, -.5), (.6, .8, 0.), (.9, .8, 0.)))
def test_compiled_limit_partials(previous: float, other: float, expected: float) -> None:
    """Compile derivatives for lower, interior and upper projection branches.

    :param previous: Previous limited state.
    :param other: Coupled state value.
    :param expected: Expected Jacobian entry for the coupled state.
    :return: None.
    """
    problem: CompiledLimitProblem = CompiledLimitProblem()
    binding: StateLimitResidual = StateLimitResidual(problem)
    matrix: Csc = csc_from_coo(2, 2, np.array([0, 1], dtype=np.int32),
                               np.array([0, 1], dtype=np.int32), np.array([9., 7.]))
    result: Csc = binding.apply_jacobian(matrix, np.array([.2, other]), np.array([previous, other]), .5, .5)
    assert result.toarray()[0, 0] == pytest.approx(1.)
    assert result.toarray()[0, 1] == pytest.approx(expected)
    assert result.toarray()[1, 1] == pytest.approx(7.)


def test_variable_order_bdf_history_and_scaled_jacobian() -> None:
    """Use the BDF history term and leading coefficient in the projected defect."""
    binding: StateLimitResidual = StateLimitResidual.__new__(StateLimitResidual)
    binding.problem = LimitProblem()
    binding.fixed_values = np.zeros(0)
    binding.rows = [StateLimitRow(0, 0, (0, 1), slope, lower, upper,
        ((zero_partial, zero_partial, zero_partial), (one_partial, quarter_partial, zero_partial)))]
    alpha: float = 3.
    history: np.ndarray = np.array([-.9, 0.])
    candidate: np.ndarray = np.array([.4, .3])
    residual: np.ndarray = np.zeros(2)
    binding.apply_residual(residual, candidate, -history / alpha, 1. / alpha, 1., alpha)
    assert residual[0] == pytest.approx(0.)
    matrix: Csc = csc_from_coo(2, 2, np.array([0, 1], dtype=np.int32),
                               np.array([0, 1], dtype=np.int32), np.array([9., 7.]))
    projected: Csc = binding.apply_jacobian(matrix, candidate, -history / alpha, 1. / alpha, 1., alpha)
    dense: np.ndarray = projected.toarray()
    assert dense[0, 0] == pytest.approx(3., abs=1e-7)
    assert dense[0, 1] == pytest.approx(-1., abs=1e-7)
    assert dense[1, 1] == 7.


def test_reversed_dynamic_bounds_are_rejected() -> None:
    """Reject an invalid moving interval instead of silently choosing a side."""
    binding: StateLimitResidual = StateLimitResidual.__new__(StateLimitResidual)
    binding.problem = LimitProblem()
    binding.fixed_values = np.zeros(0)
    row: StateLimitRow = StateLimitRow(0, 0, (0, 1), slope, lower, upper,
        ((zero_partial, zero_partial, zero_partial), (one_partial, quarter_partial, zero_partial)))
    with pytest.raises(ValueError, match='lower limit exceeds upper limit'):
        binding.residual(row, np.array([0., 8.]), np.array([0., 8.]), .5, .5)


def test_nonfinite_derivative_is_not_hidden_by_projection() -> None:
    """Propagate a nonfinite slope to the solver's nonfinite-residual check."""
    binding: StateLimitResidual = StateLimitResidual.__new__(StateLimitResidual)
    binding.problem = LimitProblem()
    binding.fixed_values = np.zeros(0)
    row: StateLimitRow = StateLimitRow(0, 0, (0, 1), slope, lower, upper,
        ((zero_partial, zero_partial, zero_partial), (one_partial, quarter_partial, zero_partial)))
    assert np.isnan(binding.residual(row, np.array([0., np.nan]), np.array([0., 0.]), .5, .5))


def negative_one(x: np.ndarray, runtime: np.ndarray, fixed: np.ndarray, sample: float, target: float) -> float:
    """Return a constant closing derivative."""
    return -1.


def half_bound(x: np.ndarray, runtime: np.ndarray, fixed: np.ndarray, sample: float, target: float) -> float:
    """Return a fixed lower bound."""
    return .5


def high_bound(x: np.ndarray, runtime: np.ndarray, fixed: np.ndarray, sample: float, target: float) -> float:
    """Return a fixed upper bound."""
    return 2.


class BoundedLinearDae(DecayDae):
    """Linear decay with one algebraic equation and an absorbing lower stop."""

    def evaluate_equations(self, y: np.ndarray, dx: np.ndarray) -> np.ndarray:
        """Evaluate the gated differential equation and the algebraic relation."""
        derivative: float = -1. if y[0] > .5 else 0.
        return np.array([derivative, y[1] - y[0]])

    def evaluate_jacobian_blocks(self, y: np.ndarray, dx: np.ndarray, h: float) -> tuple:
        """Return continuous equation Jacobian blocks away from the stop."""
        return (sparse.csc_matrix([[0.]]), sparse.csc_matrix([[0.]]),
                sparse.csc_matrix([[-1.]]), sparse.csc_matrix([[1.]]))

    def rhs_algebraic(self, y: np.ndarray, dx: np.ndarray) -> np.ndarray:
        """Return the same algebraic constraint during zero-time projection."""
        return np.array([y[1] - y[0]])


class RejectFirstBdf(AdaptiveBdf12Integration):
    """Force one rejected candidate after evaluating the normal trial."""

    def __init__(self, problem: BoundedLinearDae) -> None:
        """Construct the adaptive solver and arm its one-time rejection."""
        super().__init__(problem, 0., .8, .2, 20, tolerance=1e-8,
                         absolute_tolerance=1e-8, relative_tolerance=1e-6)
        self.reject_once: bool = True

    def _candidate(self, current: np.ndarray, previous: np.ndarray | None,
                   previous_h: float | None, step: float, now: float,
                   target_time: float) -> tuple[np.ndarray | None, float, int]:
        """Reject the first otherwise computed candidate without committing it."""
        candidate, error, order = super()._candidate(current, previous, previous_h, step, now, target_time)
        if self.reject_once:
            self.reject_once = False
            return None, np.inf, order
        else:
            return candidate, error, order


def test_adaptive_bdf_retains_limits_through_rejected_trials() -> None:
    """Resolve the crossing despite adaptive rejection and preserve the DAE relation."""
    problem: BoundedLinearDae = BoundedLinearDae()
    solver: RejectFirstBdf = RejectFirstBdf(problem)
    binding: StateLimitResidual = StateLimitResidual.__new__(StateLimitResidual)
    binding.problem = problem
    binding.fixed_values = np.zeros(0)
    binding.rows = [StateLimitRow(0, 0, (0,), negative_one, half_bound, high_bound,
        ((zero_partial, zero_partial, zero_partial),))]
    solver._state_limit_residual = binding
    times, values, initialized, converged = solver.simulate()
    assert initialized and converged
    assert np.min(values[:, 0]) >= .5 - 1e-7
    assert values[-1, 0] == pytest.approx(.5, abs=1e-7)
    np.testing.assert_allclose(values[:, 0], np.maximum(1. - times, .5), atol=1e-7)
    np.testing.assert_allclose(values[:, 1], values[:, 0], atol=1e-7)
    assert times[-1] == pytest.approx(.8)
    assert solver.rejected_steps > 0


class RejectFirstBdf15(AdaptiveBdf15Integration):
    """Inject an error-test rejection before accepting any state changes."""

    def __init__(self, problem: BoundedLinearDae) -> None:
        super().__init__(problem, 0., .8, .2, 20, tolerance=1e-8,
                         absolute_tolerance=1e-8, relative_tolerance=1e-6)
        self.reject_once: bool = True

    def _test_error(self, correction: np.ndarray, ck: float) -> tuple[float, float, float, int]:
        tested, error, lower, order = super()._test_error(correction, ck)
        if self.reject_once:
            self.reject_once = False
            return 2., max(error, 2.), lower, order
        else:
            return tested, error, lower, order


@pytest.mark.parametrize('reject_first', (False, True))
def test_variable_order_bdf_localizes_state_stop(reject_first: bool) -> None:
    """Reach a lower stop and preserve the DAE relation through retries.

    :param reject_first: Reject one trial before the limit crossing.
    :return: None.
    """
    problem: BoundedLinearDae = BoundedLinearDae()
    solver: AdaptiveBdf15Integration
    if reject_first:
        solver = RejectFirstBdf15(problem)
    else:
        solver = AdaptiveBdf15Integration(problem, 0., .8, .2, 20, tolerance=1e-8,
                                          absolute_tolerance=1e-8, relative_tolerance=1e-6)
    binding: StateLimitResidual = StateLimitResidual.__new__(StateLimitResidual)
    binding.problem = problem
    binding.fixed_values = np.zeros(0)
    binding.rows = [StateLimitRow(0, 0, (0,), negative_one, half_bound, high_bound,
        ((zero_partial, zero_partial, zero_partial),))]
    solver._state_limit_residual = binding
    times, values, initialized, converged = solver.simulate()
    assert initialized and converged, solver.stop_reason
    assert np.min(values[:, 0]) >= .5 - 1e-7
    np.testing.assert_allclose(values[:, 0], np.maximum(1. - times, .5), atol=1e-7)
    np.testing.assert_allclose(values[:, 1], values[:, 0], atol=1e-7)
    assert solver.rejected_steps > 0


def switched_slope(x: np.ndarray, runtime: np.ndarray, fixed: np.ndarray,
                   sample: float, target: float) -> float:
    """Return the externally scheduled closing or opening derivative."""
    return float(runtime[0])


class ReleasingLinearDae(BoundedLinearDae):
    """A limited state that reverses direction at a scheduled event."""

    def __init__(self) -> None:
        super().__init__()
        self._variable_parameters_values = np.array([-1.])

    def get_forced_event_times(self) -> list[float]:
        return [.6]

    def update_variable_params(self, time: float, x_snapshot: np.ndarray | None = None,
                               scheduled_t: float | None = None) -> None:
        self._variable_parameters_values[0] = 1. if time >= .6 else -1.

    def evaluate_equations(self, y: np.ndarray, dx: np.ndarray) -> np.ndarray:
        velocity: float = float(self._variable_parameters_values[0])
        return np.array([velocity if y[0] > .5 or velocity > 0. else 0., y[1] - y[0]])


def test_variable_order_bdf_releases_stop_after_scheduled_reversal() -> None:
    """The state holds its stop then immediately follows an inward command.

    :return: None.
    """
    problem: ReleasingLinearDae = ReleasingLinearDae()
    solver: AdaptiveBdf15Integration = AdaptiveBdf15Integration(
        problem, 0., .9, .1, 20, tolerance=1e-8, absolute_tolerance=1e-8,
        relative_tolerance=1e-6)
    binding: StateLimitResidual = StateLimitResidual.__new__(StateLimitResidual)
    binding.problem = problem
    binding.fixed_values = np.zeros(0)
    binding.rows = [StateLimitRow(0, 0, (0,), switched_slope, half_bound, high_bound,
        ((zero_partial, zero_partial, zero_partial),))]
    solver._state_limit_residual = binding
    times, values, initialized, converged = solver.simulate()
    assert initialized and converged, solver.stop_reason
    expected: np.ndarray = np.where(times <= .6, np.maximum(1. - times, .5), .5 + times - .6)
    np.testing.assert_allclose(values[:, 0], expected, atol=1e-7)
    np.testing.assert_allclose(values[:, 1], values[:, 0], atol=1e-7)

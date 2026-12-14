# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
import numpy as np
import time
from enum import Enum
from typing import Dict
from numba import njit
from collections.abc import Callable

from VeraGridEngine.Utils.Sparse.csc_numba import (
    Csc,
    as_csc,
    csc_diags_numba,
    csc_from_coo,
    csc_lsqr,
    dense_to_csc_numba,
)

from VeraGridEngine.Utils.Sparse.sparse_solve import (
    CluNumbaSparseBackendProvider,
    SparseProviderLinearSolver,
    solve_sparse_system_once,
)
from VeraGridEngine.Utils.NumericalMethods.newton_factor_reuse import (
    get_adaptive_recompute_threshold,
    needs_confirming_correction,
    confirms_with_fresh_factors,
    factorization_inputs_changed,
    needs_factor_refresh,
)
from VeraGridEngine.Simulations.Rms.problems.rms_problem_template import RmsProblemTemplate
from VeraGridEngine.Simulations.Rms.initialization_rms import (
    project_initial_algebraic_state,
    solve_rms_newton_correction,
)
from VeraGridEngine.Utils.NumericalMethods.external_sparse_solver_interface import SparseLinearSolverBackendProvider
from VeraGridEngine.basic_structures import Vec, Mat
from VeraGridEngine.enumerations import ImplicitDiscretization
from VeraGridEngine.Simulations.Rms.jacobian_assembler import JacobianAssembler
from VeraGridEngine.Simulations.Rms.numerical.rms_initial_condition import matches_initial_residual
from VeraGridEngine.Simulations.Rms.numerical.fmu_step_coordinator import FmuStepCoordinator
from VeraGridEngine.Simulations.Rms.numerical.state_limit_residual import StateLimitResidual


@njit(cache=True, fastmath=False, error_model="numpy")
def discretize_residual(values: np.ndarray, previous: np.ndarray, h: float,
                        state_count: int, output: np.ndarray) -> None:
    """Replace raw differential equation rows with Backward Euler residuals."""
    for row in range(state_count):
        output[row] = values[row] - previous[row] - h * output[row]


@njit(cache=True, fastmath=False, error_model="numpy")
def discretize_theta_residual(values: np.ndarray, previous: np.ndarray, h: float, theta: float,
                              previous_slope: np.ndarray, state_count: int, output: np.ndarray) -> None:
    """Replace raw differential equation rows with theta-method residuals.

    x - x_prev - h * (theta * f(x) + (1 - theta) * f(x_prev)); theta = 1/2 is
    the trapezoidal rule.

    :param values: Candidate variables (states first).
    :param previous: Accepted variables of the previous point.
    :param h: Step size (s).
    :param theta: Implicit weight of the new slope.
    :param previous_slope: State slopes at the accepted point, with its parameters.
    :param state_count: Number of differential rows.
    :param output: Raw equations on entry, discretized residual on exit.
    :return: None.
    """
    for row in range(state_count):
        output[row] = (values[row] - previous[row]
                       - h * (theta * output[row] + (1.0 - theta) * previous_slope[row]))


@njit(cache=True, fastmath=False, error_model="numpy")
def discretize_jacobian(raw: np.ndarray, rows: np.ndarray, diagonal: np.ndarray,
                        h: float, state_count: int, output: np.ndarray) -> None:
    """Fill a fixed CSC Newton matrix from raw equation derivatives."""
    for entry in range(raw.size):
        if rows[entry] < state_count:
            output[entry] = -h * raw[entry]
        else:
            output[entry] = raw[entry]
    for entry in range(diagonal.size):
        output[diagonal[entry]] += 1.0


@njit(cache=True, fastmath=False, error_model="numpy")
def project_derivative_columns(raw: np.ndarray, destinations: np.ndarray,
                               orders: np.ndarray, h: float,
                               projected: np.ndarray) -> None:
    """Apply the Backward Euler derivative chain to independent AD columns."""
    projected[:] = 0.0
    for entry in range(raw.size):
        order = orders[entry]
        if order == 0:
            projected[destinations[entry]] += raw[entry]
        elif h != 0.0:
            projected[destinations[entry]] += raw[entry] / (h ** order)


class NewtonIterationOutcome(Enum):
    """What one phase of a Newton iteration decided for the current attempt."""
    Continue = 0
    Converged = 1
    Failed = 2


class StepRestartReason(Enum):
    """Why a converged local step is discarded and solved again from its accepted point."""
    NoRestart = 0
    # An FMI Model Exchange state event lies inside the step: the next step ends at the event.
    FmuStateEvent = 1
    # A procedural logic condition changed inside the step: the next step ends just past the change.
    LogicCrossing = 2


class RetainedNewtonFactors:
    """
    Newton matrix kept between corrections and steps (chord Newton), with the inputs it was built from.

    The sparse LU of the matrix lives in the linear solver, so dropping the matrix also invalidates it.
    """

    __slots__ = ("_jacobian", "_parameters", "_step", "_reference", "_linear_solver")

    def __init__(self, parameter_count: int, linear_solver: SparseProviderLinearSolver) -> None:
        """
        Start without retained factors.

        :param parameter_count: Length of the full (runtime and constant) parameter vector.
        :param linear_solver: Linear solver owning the LU factors of the retained matrix.
        :return: None.
        """
        self._jacobian: Csc | None = None
        self._parameters: Vec = np.empty(parameter_count, dtype=np.float64)
        self._step: float = 0.0
        self._reference: tuple[int, int] | None = None
        self._linear_solver: SparseProviderLinearSolver = linear_solver

    def get_jacobian(self) -> Csc | None:
        """
        Return the retained Newton matrix.

        :return: Retained matrix, or ``None`` when no factors are retained.
        """
        return self._jacobian

    def keep(self, jacobian: Csc) -> None:
        """
        Retain a freshly built Newton matrix owned by this object.

        :param jacobian: Newton matrix to retain.
        :return: None.
        """
        self._jacobian = jacobian

    def record_inputs(self, parameters: Vec, step: float, reference: tuple[int, int] | None) -> None:
        """
        Record the inputs of the last built Newton matrix.

        :param parameters: Full parameter vector the matrix was built with.
        :param step: Step size the matrix was built with.
        :param reference: Angle-gauge reference the matrix was built with.
        :return: None.
        """
        self._parameters[:] = parameters
        self._step = step
        self._reference = reference

    def inputs_changed(self, aligned_step: bool, parameters: Vec, step: float,
                       reference: tuple[int, int] | None) -> bool:
        """
        Tell whether the retained factors no longer fit the coming step.

        :param aligned_step: Whether the step ends on a forced event, where parameters are compared too.
        :param parameters: Full parameter vector of the coming step.
        :param step: Size of the coming step.
        :param reference: Angle-gauge reference of the coming step.
        :return: True when the retained factors must be dropped.
        """
        inputs_moved: bool = factorization_inputs_changed(
            True, aligned_step, parameters, self._parameters, step, self._step)
        return inputs_moved or reference != self._reference

    def drop(self) -> None:
        """
        Forget the retained matrix and its LU factors.

        :return: None.
        """
        self._jacobian = None
        self._linear_solver.invalidate()


class BackEulerRunState:
    """Values carried across the steps of one ``simulate`` call."""

    __slots__ = ("fmu", "reuse_enabled", "state_count", "initial_equations",
                 "initial_condition_unchanged", "last_macro_iterations", "dx0", "dx", "residual",
                 "runtime_count", "constant_count", "full_parameters", "attempt_seed",
                 "confirming_state", "confirming_derivatives", "completed_samples", "converged")

    def __init__(self, fmu: FmuStepCoordinator, x0: Vec, dx0: Vec, reuse_enabled: bool, state_count: int,
                 initial_equations: Vec, initial_condition_unchanged: bool, runtime_count: int,
                 constant_count: int) -> None:
        """
        Allocate the run buffers.

        :param fmu: FMI devices of the problem.
        :param x0: Projected initial solution.
        :param dx0: Initial differential values.
        :param reuse_enabled: Whether Newton factors may be retained (no external FMI adapters).
        :param state_count: Number of differential states.
        :param initial_equations: Raw equations at the initial point, used to track an unchanged equilibrium.
        :param initial_condition_unchanged: Whether the run still sits on its initial equilibrium.
        :param runtime_count: Number of runtime parameters.
        :param constant_count: Number of constant parameters.
        :return: None.
        """
        self.fmu: FmuStepCoordinator = fmu
        self.reuse_enabled: bool = reuse_enabled
        self.state_count: int = state_count
        self.initial_equations: Vec = initial_equations
        self.initial_condition_unchanged: bool = initial_condition_unchanged
        # Newton corrections of the last accepted step, which set the factor refresh threshold.
        self.last_macro_iterations: int = 0
        self.dx0: Vec = dx0
        # Differential values of the current candidate.
        self.dx: Vec = dx0.copy()
        # Residual norm of the last evaluated candidate, reported when a step fails.
        self.residual: float = 0.0
        self.runtime_count: int = runtime_count
        self.constant_count: int = constant_count
        self.full_parameters: Vec = np.empty(runtime_count + constant_count, dtype=np.float64)
        self.attempt_seed: Vec = np.empty_like(x0)
        self.confirming_state: Vec = np.empty_like(x0)
        self.confirming_derivatives: Vec = np.empty_like(dx0)
        self.completed_samples: int = 1
        self.converged: bool = False


class BackEulerLocalStep:
    """One local step between accepted points, possibly shorter than the macro step at forced events."""

    __slots__ = ("step_idx", "t_prev", "t_curr", "h", "aligned", "x_prev", "x_new", "dx_last",
                 "is_first", "reference", "state_event_retry_time")

    def __init__(self, step_idx: int, t_prev: float, x_prev: Vec, dx_last: Vec) -> None:
        """
        Start the local steps of one macro step at its accepted point.

        :param step_idx: Macro step index.
        :param t_prev: Time of the accepted point.
        :param x_prev: Accepted solution.
        :param dx_last: Differential values at the accepted point.
        :return: None.
        """
        self.step_idx: int = step_idx
        self.t_prev: float = t_prev
        self.t_curr: float = t_prev
        self.h: float = 0.0
        # Whether the local step ends on a forced event time.
        self.aligned: bool = False
        self.x_prev: Vec = x_prev
        self.x_new: Vec = x_prev.copy()
        self.dx_last: Vec = dx_last
        self.is_first: bool = True
        self.reference: tuple[int, int] | None = None
        self.state_event_retry_time: float | None = None


class NewtonAttemptState:
    """Progress of one Newton attempt on a local step."""

    __slots__ = ("index", "discretization", "limited", "iterations", "residual", "last_residual", "rhs", "reused_factors",
                 "confirming_done", "confirming_pending", "confirming_fresh", "converged")

    def __init__(self, index: int, discretization: ImplicitDiscretization, limited: bool,
                 converged: bool) -> None:
        """
        Start an attempt.

        :param index: Attempt number (0: may reuse factors, later attempts use fresh factors).
        :param discretization: Discretization of the attempt (Backward Euler on a retry).
        :param limited: Whether each Newton correction is scaled so no entry exceeds 1.
        :param converged: Whether the step is already settled (an FMI state event retry).
        :return: None.
        """
        self.index: int = index
        self.discretization: ImplicitDiscretization = discretization
        self.limited: bool = limited
        self.iterations: int = 0
        self.residual: float = 0.0
        self.last_residual: float = 1.0
        self.rhs: Vec = np.empty(0, dtype=np.float64)
        self.reused_factors: bool = False
        self.confirming_done: bool = False
        self.confirming_pending: bool = False
        self.confirming_fresh: bool = False
        self.converged: bool = converged

    def is_final(self) -> bool:
        """
        Tell whether a failure of this attempt ends the step.

        A fresh-factor retry follows a failure on reused factors, a Backward
        Euler retry follows a failure of a trapezoidal or midpoint attempt, and a
        retry with limited corrections follows a failure of an unlimited Backward
        Euler attempt.

        :return: True when the failure must be reported.
        """
        return ((not self.reused_factors or self.index > 0)
                and self.discretization == ImplicitDiscretization.BackwardEuler and self.limited)


class BackEulerImplicitIntegration:
    """
    Fixed-step implicit RMS solver: Backward Euler, trapezoidal or midpoint discretization.

    The discretization only changes the residual of the differential rows and the
    Newton matrix; Jacobian reuse, the retry policy, FMI devices and the procedural
    logic boundaries are shared by all three.
    """
    __slots__ = (
        "problem",
        "t0",
        "h",
        "max_iter_0",
        "steps",
        "t",
        "y",
        "tol",
        "_cancel_checker",
        "_sparse_solver_backend_provider",
        "_sparse_linear_solver",
        "_regularized_linear_solver",
        "_last_jacobian_evaluations",
        "_last_factorization_reuse_hits",
        "_last_forced_factorization_invalidations",
        "_last_inherited_factor_retries",
        "_last_confirming_corrections",
        "_timings",
        "_jacobian_assembler",
        "_derivative_base_indices",
        "_derivative_orders",
        "_residual",
        "_fixed_jacobian_pattern",
        "_discretization",
        "_step_discretization",
        "_previous_slope",
        "_discrete_event_time_tolerance",
        "_limit_newton_correction",
        "_state_limit_residual",
    )

    def __init__(self,
                 problem: RmsProblemTemplate,
                 t0: float,
                 t_end: float,
                 h: float,
                 max_iter: int,
                 tolerance: float = 1e-7,
                 cancel_checker: Callable[[], bool] | None = None,
                 sparse_solver_backend_provider: SparseLinearSolverBackendProvider | None = None,
                 discretization: ImplicitDiscretization = ImplicitDiscretization.BackwardEuler,
                 discrete_event_time_tolerance: float | None = None,
                 limit_newton_correction: bool = True) -> None:
        """
        Initializes an object to solve a given DAE (Differential-Algebraic Equation) problem using numerical
        methods. This constructor sets up the time grid and prepares storage for results.

        :param problem: The DAE solver problem instance containing the system equations and other solver
            configurations.
        :type problem: RmsProblemTemplate
        :param t0: The initial time of the simulation.
        :type t0: float
        :param t_end: The final time of the simulation.
        :type t_end: float
        :param h: The time step size to be used for the simulation.
        :type h: float
        :param max_iter: Maximum local Newton corrections; also the iteration
            limit passed to the existing initial projection.
        :type max_iter: int
        :param tolerance: Non-linear residual tolerance used by the Newton loop.
        :type tolerance: float
        :param cancel_checker: Optional cancellation callback checked at each macro time step.
        :type cancel_checker: Callable[[], bool] | None
        :param sparse_solver_backend_provider: Sparse LU provider; None inherits the problem selection or uses CLU (numba).
        :type sparse_solver_backend_provider: SparseLinearSolverBackendProvider | None
        :param discretization: Backward Euler, trapezoidal (as PowerFactory's RMS
            integration) or midpoint discretization of the differential equations.
        :type discretization: ImplicitDiscretization
        :param discrete_event_time_tolerance: When given, a threshold comparison read by the
            procedural logic that changes inside a step places a step boundary this time (s)
            past the crossing; the step is solved again up to there and the logic is refreshed
            right after the change. ``None`` refreshes the logic on the step grid only. The
            problem must provide ``locate_condition_change``.
        :type discrete_event_time_tolerance: float | None
        :param limit_newton_correction: Scale each Newton correction so no entry exceeds 1,
            which keeps faulted networks away from the zero-voltage root at the cost of one
            iteration per unit moved by large controller corrections.
        :type limit_newton_correction: bool
        :return: None
        :rtype: None
        """

        # if not problem.is_initialized():
        #     raise Exception('Problem is not initialized')

        self._timings: Dict[str, float] = {
            "jacobian_time": 0.0,
            "rhs_time": 0.0,
            "lag_update_time": 0.0,
            "linear_solver_time": 0.0,
            "initial_step_time": 0.0,
            "rhs_algeb_time": 0.0,
            "rhs_state_time": 0.0,
            "rhs_evaluation_time": 0.0,
            "jacobian_blocks_time": 0.0,
            "jac_j11_time": 0.0,
            "jac_j12_time": 0.0,
            "jac_j21_time": 0.0,
            "jac_j22_time": 0.0,
        }
        self.problem: RmsProblemTemplate = problem
        self.t0: float = t0
        self.h: float = h
        self.max_iter_0: int = max_iter
        self.steps: int = int(np.ceil((t_end - t0) / h))
        self.t: Vec = np.empty(self.steps + 1)
        self.y: Mat = np.empty((self.steps + 1, self.problem.get_all_vars_number()))
        self.tol: float = tolerance
        self._cancel_checker: Callable[[], bool] | None = cancel_checker
        self._sparse_solver_backend_provider: SparseLinearSolverBackendProvider | None = sparse_solver_backend_provider
        self._jacobian_assembler: JacobianAssembler = JacobianAssembler()
        self._residual = np.empty(0, dtype=float)
        self._discretization: ImplicitDiscretization = discretization
        # Discretization of the current Newton attempt: the configured one, or Backward Euler on a retry.
        self._step_discretization: ImplicitDiscretization = discretization
        # State slopes at the accepted point of the current local step (trapezoidal only).
        self._previous_slope: Vec = np.zeros(problem.get_states_number(), dtype=float)
        self._discrete_event_time_tolerance: float | None = discrete_event_time_tolerance
        self._limit_newton_correction: bool = limit_newton_correction
        self._state_limit_residual: StateLimitResidual | None = None
        if (discretization == ImplicitDiscretization.BackwardEuler
                and isinstance(problem, RmsProblemTemplate)
                and problem.supports_state_limit_projection
                and any(block.state_limits for block in problem.sys_block.get_all_blocks())):
            self._state_limit_residual = StateLimitResidual(problem)
        else:
            pass
        self._fixed_jacobian_pattern = problem.has_fixed_equation_jacobian_pattern()
        self._derivative_base_indices = None
        self._derivative_orders = None
        if self.problem.get_diff_var_number() and self.problem.supports_derivative_jacobian_partials():
            self._derivative_base_indices = self.problem.get_diff_var_base_indices()
            self._derivative_orders = self.problem.get_diff_var_orders()

        # A direct constructor inherits the problem's already-resolved selection.
        if self._sparse_solver_backend_provider is None:
            self._sparse_solver_backend_provider = problem.get_sparse_solver_backend_provider()
        else:
            pass

        resolved_provider: SparseLinearSolverBackendProvider = (
            CluNumbaSparseBackendProvider()
            if self._sparse_solver_backend_provider is None
            else self._sparse_solver_backend_provider
        )

        # Each temporal integrator owns its own factors; projections own another phase.
        self._sparse_linear_solver: SparseProviderLinearSolver = SparseProviderLinearSolver(resolved_provider)
        self._regularized_linear_solver: SparseProviderLinearSolver = SparseProviderLinearSolver(resolved_provider)

        # Work counters of the last simulate call (chord Newton reuse).
        self._last_jacobian_evaluations: int = 0
        self._last_factorization_reuse_hits: int = 0
        self._last_forced_factorization_invalidations: int = 0
        self._last_inherited_factor_retries: int = 0
        self._last_confirming_corrections: int = 0

    def get_timings(self) -> Dict[str, float]:
        return self._timings

    def _rhs_implicit(self,
                      x: Vec,
                      dx: Vec,
                      xn: Vec,
                      h: float) -> Vec:
        """
        Evaluate the discretized residual of a candidate.

        Backward Euler and trapezoidal evaluate the equations at the candidate, midpoint at the average of
        the candidate and the accepted point. The buffer is owned by the solver and overwritten on the
        next call.

        :param x: Candidate solution.
        :param dx: Differential values of the candidate.
        :param xn: Accepted solution of the previous point.
        :param h: Step size (s).
        :return: Residual vector.
        """
        _t0 = time.time()
        equations: Vec
        if self._step_discretization == ImplicitDiscretization.Midpoint:
            equations = self.problem.evaluate_equations(0.5 * (x + xn), dx)
        else:
            equations = self.problem.evaluate_equations(x, dx)
        if self._residual.shape != equations.shape:
            self._residual = np.empty_like(equations)
        else:
            pass
        residual: Vec = self._residual
        residual[:] = equations
        # The differential rows become x - xn - h * slope, with the slope of each discretization.
        if self._step_discretization == ImplicitDiscretization.Trapezoidal:
            discretize_theta_residual(x, xn, h, 0.5, self._previous_slope,
                                      self.problem.get_states_number(), residual)
        else:
            discretize_residual(x, xn, h, self.problem.get_states_number(), residual)
        self._timings["rhs_evaluation_time"] += time.time() - _t0
        return residual

    def _jacobian_implicit(self,
                           x: Vec,
                           dx: Vec,
                           h: float) -> Csc:
        """
        Form the Newton matrix of the current discretization from raw problem derivatives.

        :param x: Evaluation point of the equations: the candidate, or for midpoint the average of the
            candidate and the accepted point.
        :param dx: Differential values of the candidate.
        :param h: Step size (s).
        :return: Newton matrix.
        """
        if self._step_discretization == ImplicitDiscretization.Midpoint:
            return self._jacobian_midpoint(x, dx, h)
        else:
            pass
        # The trapezoidal differential rows weigh the new slope by 1/2.
        h_slope: float
        if self._step_discretization == ImplicitDiscretization.Trapezoidal:
            h_slope = 0.5 * h
        else:
            h_slope = h
        t0 = time.time()
        derivative_bases = self._derivative_base_indices
        assembler = self._jacobian_assembler
        if self.problem.get_diff_var_number() == 0:
            raw = self.problem.evaluate_equation_jacobian(x, dx)
            matrix = assembler.assemble_jacobian_implicit_raw(
                self.problem.get_states_number(), h_slope, raw,
                fixed_pattern=self._fixed_jacobian_pattern)
        elif derivative_bases is not None:
            j11, j12, j13, j21, j22, j23 = self.problem.evaluate_jacobian_partials(x, dx)
            positions = np.arange(derivative_bases.size, dtype=np.int32)
            chain = csc_from_coo(
                positions.size,
                self.problem.get_all_vars_number(),
                positions,
                np.asarray(derivative_bases, dtype=np.int32),
                np.asarray(h ** (-self._derivative_orders.astype(float)), dtype=np.float64),
                dtype=np.float64,
            )
            matrix = assembler.assemble_jacobian_implicit_partials(
                self.problem.get_states_number(), h_slope,
                j11, j12, j13, j21, j22, j23, chain
            )
        else:
            j11, j12, j21, j22 = self.problem.evaluate_jacobian_blocks(x, dx, h)
            n_states = self.problem.get_states_number()
            matrix = (as_csc(j22) if n_states == 0 else
                      assembler.assemble_jacobian_implicit(n_states, h_slope, j11, j12, j21, j22))
        self._timings["jacobian_blocks_time"] += time.time() - t0
        return as_csc(matrix)

    def _build_newton_matrix(self, step: BackEulerLocalStep, run: BackEulerRunState) -> Csc:
        """
        Build the Newton matrix of the candidate for the discretization of the current attempt.

        Midpoint needs derivative-variable columns separate from the Backward Euler chain; a problem that
        cannot provide them gets a finite-difference matrix of the midpoint residual instead.

        :param step: Local step holding the candidate and the accepted point.
        :param run: Values carried across the run (differential values of the candidate).
        :return: Newton matrix.
        """
        if (self._step_discretization == ImplicitDiscretization.Midpoint and self.problem.get_diff_var_number()
                and not self.problem.supports_derivative_jacobian_partials()):
            return self._jacobian_finite_difference(step)
        else:
            matrix: Csc = self._jacobian_implicit(self._evaluation_point(step), run.dx, step.h)
            if self._state_limit_residual is not None:
                return self._state_limit_residual.apply_jacobian(matrix, step.x_new, step.x_prev,
                                                                  step.h, step.t_curr)
            else:
                return matrix

    def _jacobian_finite_difference(self, step: BackEulerLocalStep) -> Csc:
        """
        Differentiate the discretized residual column by column with forward differences.

        :param step: Local step holding the candidate and the accepted point.
        :return: Newton matrix.
        """
        x_new: Vec = step.x_new
        dx_base: Vec = self.problem.get_dx(x_new, step.x_prev, step.dx_last, step.h)
        base: Vec = self._rhs_implicit(x_new, dx_base, step.x_prev, step.h).copy()
        matrix: Mat = np.zeros((base.size, x_new.size), dtype=float)
        column: int
        for column in range(x_new.size):
            # Relative perturbation keeps the difference above round-off for large entries.
            perturbation: float = 1e-7 * (1.0 + abs(float(x_new[column])))
            perturbed: Vec = x_new.copy()
            perturbed[column] += perturbation
            dx_perturbed: Vec = self.problem.get_dx(perturbed, step.x_prev, step.dx_last, step.h)
            matrix[:, column] = (self._rhs_implicit(perturbed, dx_perturbed, step.x_prev, step.h) - base) / perturbation
        data, indices, indptr = dense_to_csc_numba(matrix, 0.0)
        return Csc(base.size, x_new.size, indptr, indices, data)

    def _evaluation_point(self, step: BackEulerLocalStep) -> Vec:
        """
        Point where the equations of the current attempt are evaluated.

        :param step: Local step holding the candidate and the accepted point.
        :return: The candidate, or for midpoint the average of the candidate and the accepted point.
        """
        if self._step_discretization == ImplicitDiscretization.Midpoint:
            return 0.5 * (step.x_new + step.x_prev)
        else:
            return step.x_new

    def _jacobian_midpoint(self, x_mid: Vec, dx: Vec, h: float) -> Csc:
        """
        Form the midpoint Newton matrix, whose equations are evaluated at the average point.

        Every derivative with respect to the candidate carries the factor 1/2 of the average.

        :param x_mid: Average of the candidate and the accepted point.
        :param dx: Differential values of the candidate.
        :param h: Step size (s).
        :return: Newton matrix.
        """
        t0: float = time.time()
        n_states: int = self.problem.get_states_number()
        assembler: JacobianAssembler = self._jacobian_assembler
        matrix: Csc
        if self.problem.get_diff_var_number():
            if not self.problem.supports_derivative_jacobian_partials():
                raise ValueError("Midpoint requires separate derivative-variable Jacobian blocks")
            else:
                pass
            bases: np.ndarray = self._derivative_base_indices
            chain: Csc = csc_from_coo(
                bases.size,
                self.problem.get_all_vars_number(),
                np.arange(bases.size, dtype=np.int32),
                np.asarray(bases, dtype=np.int32),
                np.asarray(h ** (-self._derivative_orders.astype(float)), dtype=np.float64),
                dtype=np.float64,
            )
            j11, j12, j13, j21, j22, j23 = self.problem.evaluate_jacobian_partials(x_mid, dx)
            matrix = assembler.assemble_jacobian_midpoint_partials(n_states, h, j11, j12, j13, j21, j22, j23,
                                                                   chain)
        else:
            j11, j12, j21, j22 = self.problem.evaluate_jacobian_blocks(x_mid, dx, h)
            if n_states == 0:
                matrix = 0.5 * as_csc(j22)
            else:
                matrix = assembler.assemble_jacobian_midpoint_blocks(n_states, h, j11, j12, j21, j22)
        self._timings["jacobian_blocks_time"] += time.time() - t0
        return as_csc(matrix)

    def _solve_linear_correction(self, jacobian: Csc, residual: Vec,
                                 reference_column: int | None, direct_failed: bool = False) -> Vec:
        """Try the direct solve (unless the caller has just seen it fail), regularization, then least squares."""
        delta = np.full(jacobian.shape[1], np.nan)
        if direct_failed:
            pass
        else:
            try:
                delta = solve_rms_newton_correction(
                    jacobian=jacobian,
                    residual=residual,
                    reference_column=reference_column,
                    sparse_solver_backend_provider=self._sparse_solver_backend_provider,
                    linear_solver=self._sparse_linear_solver,
                )
            except (RuntimeError, ValueError, np.linalg.LinAlgError):
                pass
        if np.all(np.isfinite(delta)):
            return delta

        if jacobian.shape[0] == jacobian.shape[1]:
            jac_csc: Csc = as_csc(jacobian)
            lam = 1e-4
            while lam <= 1e-1:
                try:
                    reg_diag: Csc = csc_diags_numba(np.full(jacobian.shape[0], lam, dtype=np.float64))
                    delta = solve_sparse_system_once(
                        jac_csc + reg_diag,
                        -residual,
                        self._sparse_solver_backend_provider,
                        self._regularized_linear_solver,
                    )
                except (RuntimeError, ValueError, np.linalg.LinAlgError):
                    pass
                if np.all(np.isfinite(delta)):
                    return delta
                lam *= 1000.0

        try:
            delta = csc_lsqr(jacobian, -residual)
        except (RuntimeError, ValueError, np.linalg.LinAlgError):
            pass
        return delta

    def simulate(self) -> tuple[Vec, Mat, bool, bool]:
        """Integrate accepted local steps with a bounded Newton correction count.

        The final allowed correction is checked against the configured strict
        tolerance. Failed steps expose only initial and completed macro samples.

        :return: Matching time/state prefixes, initial projection status and
            convergence status of the requested trajectory.
        """
        x0: Vec = self.problem.get_x0()

        # we assume steady state
        dx0: Vec = np.zeros(self.problem.get_diff_var_number(), dtype=float)
        self.problem.update_variable_params(
            t=self.t0,
            x_snapshot=x0,
            scheduled_t=self.t0,
        )
        self.problem.update_with_current_parameters(self.t0, x0)
        initial_residual: float
        x0, well_initialized, initial_residual = project_initial_algebraic_state(
            problem=self.problem,
            initial_values=x0,
            differential_values=dx0,
            tolerance=self.tol,
            max_iter=self.max_iter_0,
            sparse_solver_backend_provider=self._sparse_solver_backend_provider,
        )
        if well_initialized:
            pass
        else:
            if self.problem.logger is not None:
                self.problem.logger.add_error(
                    msg="RMS algebraic initial projection did not converge",
                    device=type(self).__name__,
                    value=initial_residual,
                    expected_value=self.tol,
                )
            else:
                pass
            self.t[0] = self.t0
            self.y[0, :] = x0
            return self.t[:1].copy(), self.y[:1, :].copy(), False, False

        # External adapters carry state beyond the numerical snapshot. Avoid
        # evaluating their equations before the finite-candidate guards and
        # preserve their fresh-Jacobian convergence path.
        fmu: FmuStepCoordinator = FmuStepCoordinator(self.problem)
        reuse_enabled: bool = not fmu.has_external_devices()
        state_count: int = self.problem.get_states_number()
        initial_equations: Vec
        initial_condition_unchanged: bool
        if reuse_enabled and state_count > 0:
            # Native differential equilibrium tracking requires unscaled rates.
            initial_equations = self.problem.evaluate_equations(x0, dx0).copy()
            initial_condition_unchanged = bool(np.all(np.abs(initial_equations) < self.tol))
        else:
            initial_equations = np.empty(0, dtype=np.float64)
            initial_condition_unchanged = False

        # timing accumulators
        self._timings = {
            "jacobian_time": 0.0,
            "rhs_time": 0.0,
            "lag_update_time": 0.0,
            "linear_solver_time": 0.0,
            "initial_step_time": 0.0,
            "rhs_algeb_time": 0.0,
            "rhs_state_time": 0.0,
            "rhs_evaluation_time": 0.0,
            "jacobian_blocks_time": 0.0,
            "jac_j11_time": 0.0,
            "jac_j12_time": 0.0,
            "jac_j21_time": 0.0,
            "jac_j22_time": 0.0,
        }

        self.t[0] = self.t0
        self.y[0, :] = x0.copy()

        # This numerical phase owns eligibility; prior simulate calls cannot lend it.
        self._sparse_linear_solver.invalidate()
        self._regularized_linear_solver.invalidate()
        self._last_jacobian_evaluations = 0
        self._last_factorization_reuse_hits = 0
        self._last_forced_factorization_invalidations = 0
        self._last_inherited_factor_retries = 0
        self._last_confirming_corrections = 0
        runtime_count: int = self.problem.variable_parameters_values.shape[0]
        constant_count: int
        if self.problem.constant_params is None:
            constant_count = 0
        else:
            constant_count = self.problem.constant_params.shape[0]
        run: BackEulerRunState = BackEulerRunState(
            fmu=fmu, x0=x0, dx0=dx0, reuse_enabled=reuse_enabled, state_count=state_count,
            initial_equations=initial_equations, initial_condition_unchanged=initial_condition_unchanged,
            runtime_count=runtime_count, constant_count=constant_count)
        factors: RetainedNewtonFactors = RetainedNewtonFactors(runtime_count + constant_count,
                                                               self._sparse_linear_solver)

        fmu.initialize(x0, self.t0)

        try:
            step_idx: int
            for step_idx in range(self.steps):
                if self._cancel_checker is not None and self._cancel_checker():
                    self._sparse_linear_solver.invalidate()
                    self._regularized_linear_solver.invalidate()
                    return (self.t[:step_idx + 1].copy(), self.y[:step_idx + 1, :].copy(),
                            well_initialized, run.converged)
                else:
                    pass

                self.problem.report_progress2(step_idx, self.steps)

                if self._advance_macro_step(step_idx, run, factors):
                    pass
                else:
                    break
        finally:
            fmu.close()

        return (self.t[:run.completed_samples],
                self.y[:run.completed_samples, :],
                well_initialized, run.converged)

    def _advance_macro_step(self, step_idx: int, run: BackEulerRunState, factors: RetainedNewtonFactors) -> bool:
        """
        Advance one macro step through its local steps and store the accepted sample.

        Forced event times inside the macro step split it into local steps, each
        solved from the previous accepted point.

        :param step_idx: Macro step index.
        :param run: Values carried across the run.
        :param factors: Retained Newton factors.
        :return: True when the macro step was completed.
        """
        # Derive every macro boundary from the integer step index so
        # floating-point accumulation cannot activate an event early.
        t_macro_target: float = self.t0 + float(step_idx + 1) * self.h
        step: BackEulerLocalStep = BackEulerLocalStep(
            step_idx=step_idx, t_prev=float(self.t[step_idx]),
            x_prev=self.y[step_idx, :].copy(), dx_last=run.dx)

        local_converged: bool = True
        while local_converged and step.t_prev < (t_macro_target - 1e-15):
            local_converged = self._advance_local_step(step, t_macro_target, run, factors)

        if local_converged:
            lag_update_start: float = time.time()
            self.y[step_idx + 1, :] = step.x_prev
            self.t[step_idx + 1] = t_macro_target
            self._timings["lag_update_time"] += time.time() - lag_update_start
            run.converged = True
            run.completed_samples = step_idx + 2
        else:
            pass
        return local_converged

    def _advance_local_step(self, step: BackEulerLocalStep, t_macro_target: float,
                            run: BackEulerRunState, factors: RetainedNewtonFactors) -> bool:
        """
        Solve the next local step and accept it, or discard it when a discrete change inside it
        requires a shorter step (see StepRestartReason).

        :param step: Local step state, advanced in place when the step is accepted.
        :param t_macro_target: End of the macro step.
        :param run: Values carried across the run.
        :param factors: Retained Newton factors.
        :return: False when the step failed and the run must stop.
        """
        forced_event_time: float | None = self.problem.get_next_forced_event_time(step.t_prev, t_macro_target)
        if forced_event_time is None:
            step.t_curr = t_macro_target
        else:
            step.t_curr = forced_event_time
        step.aligned = forced_event_time is not None
        step.h = step.t_curr - step.t_prev

        if step.h <= 0.0:
            if self.problem.logger is not None:
                self.problem.logger.add_error(
                    msg=(f"Invalid RMS local step size {step.h:g} s at "
                         f"time {step.t_prev:g} s (macro step {step.step_idx + 1}). "
                         f"Completed results through "
                         f"{self.t[run.completed_samples - 1]:g} s are retained; "
                         f"the failed step is omitted."),
                    device=type(self).__name__,
                )
            else:
                pass
            run.converged = False
            return False
        else:
            pass

        # The trapezoidal rule needs the slopes at the accepted point with
        # its own parameters, before the target-time update below.
        if (self._discretization == ImplicitDiscretization.Trapezoidal
                and self.problem.get_states_number() > 0):
            self._previous_slope = np.array(self.problem.rhs_state(step.x_prev, step.dx_last), dtype=float)
        else:
            pass
        # Continuous controls use the local target so a step at an
        # accepted boundary drives the immediately following
        # interval. Scheduled modes retain the previous time view
        # because their latches own separate boundary semantics.
        self.problem.update_variable_params(t=step.t_curr, x_snapshot=step.x_new, scheduled_t=step.t_prev)
        self.problem.update_with_current_parameters(step.t_curr, step.x_new)
        step.state_event_retry_time = run.fmu.begin_step(t_prev=step.t_prev, x_prev=step.x_prev, h=step.h)
        self._check_retained_factors(step, run, factors)

        run.attempt_seed[:] = step.x_new
        attempt: NewtonAttemptState = self._solve_local_step(step, run, factors)

        restart: StepRestartReason = self._get_restart_reason(step, run, attempt)
        if attempt.converged and restart == StepRestartReason.NoRestart:
            run.last_macro_iterations = attempt.iterations
            run.fmu.resolve(accepted=True)
            self.problem.resolve_manufacturer_native_boundary(t=float(step.t_curr), x=step.x_new)
            step.dx_last = run.dx.copy()
            step.x_prev = step.x_new.copy()
            step.t_prev = step.t_curr
            step.is_first = False
            return True
        elif restart == StepRestartReason.LogicCrossing:
            # The network did not change: the factors stay valid for the shorter step.
            run.last_macro_iterations = attempt.iterations
            step.x_new = step.x_prev.copy()
            return True
        elif restart == StepRestartReason.FmuStateEvent:
            # The FMI devices will be re-advanced to the event, so nothing is retained.
            factors.drop()
            step.x_new = step.x_prev.copy()
            return True
        else:
            factors.drop()
            run.fmu.resolve(accepted=False)
            print(f"Failed to converge at step {step.step_idx} and n_iter is {attempt.iterations}")
            print(f"Residual is {run.residual}")
            run.converged = False
            return False

    def _get_restart_reason(self, step: BackEulerLocalStep, run: BackEulerRunState,
                            attempt: NewtonAttemptState) -> StepRestartReason:
        """
        Decide whether a converged local step must be solved again over a shorter interval.

        An FMI state event found while solving takes precedence. Otherwise a procedural logic
        condition that changed inside the step registers a step boundary just past the change.
        That location is only used without external FMI devices, which have already advanced
        and cannot repeat the step.

        :param step: Local step holding the converged candidate.
        :param run: Values carried across the run.
        :param attempt: Last Newton attempt of the step.
        :return: The restart reason, NoRestart when the step can be accepted.
        """
        if not attempt.converged:
            return StepRestartReason.NoRestart
        elif step.state_event_retry_time is not None:
            return StepRestartReason.FmuStateEvent
        elif (self._discrete_event_time_tolerance is not None and run.reuse_enabled
              and self.problem.locate_condition_change(
                  t_prev=float(step.t_prev), t_curr=float(step.t_curr), x_prev=step.x_prev, x_new=step.x_new,
                  time_tolerance=self._discrete_event_time_tolerance)):
            return StepRestartReason.LogicCrossing
        else:
            return StepRestartReason.NoRestart

    def _check_retained_factors(self, step: BackEulerLocalStep, run: BackEulerRunState,
                                factors: RetainedNewtonFactors) -> None:
        """
        Drop the retained factors when they do not fit the coming local step.

        Retained factors are valid only for the same step, parameters and gauge.

        :param step: Local step about to be solved.
        :param run: Values carried across the run, whose parameter buffer is refreshed.
        :param factors: Retained Newton factors.
        :return: None.
        """
        step.reference = self.problem.get_small_signal_reference_indices()
        run.full_parameters[:run.runtime_count] = self.problem.variable_parameters_values
        if run.constant_count > 0:
            run.full_parameters[run.runtime_count:] = self.problem.constant_params
        else:
            pass
        if factors.get_jacobian() is not None:
            inputs_changed: bool = factors.inputs_changed(step.aligned, run.full_parameters, step.h, step.reference)
            if not run.reuse_enabled or inputs_changed:
                factors.drop()
                self._last_forced_factorization_invalidations += 1
            else:
                pass
        else:
            pass

    def _solve_local_step(self, step: BackEulerLocalStep, run: BackEulerRunState,
                          factors: RetainedNewtonFactors) -> NewtonAttemptState:
        """
        Solve the local step with Newton, retrying when the attempt failed.

        A failure on reused factors retries once with fresh Jacobians. A failed
        trapezoidal or midpoint attempt then retries once with Backward Euler: those
        rules do not damp the fast modes excited by a discontinuity, Backward
        Euler does (as EMT programs do at discontinuities). A failed unlimited
        Backward Euler attempt finally retries once with each correction scaled
        so no entry exceeds 1: a full Newton step at a switch can overshoot far
        enough to diverge, while small steps walk to the solution.

        :param step: Local step state; its candidate holds the solution on return.
        :param run: Values carried across the run.
        :param factors: Retained Newton factors.
        :return: The last Newton attempt.
        """
        discretization: ImplicitDiscretization = self._discretization
        # Unlimited corrections first: they converge fastest when the step is benign.
        limited: bool = self._limit_newton_correction
        attempt: NewtonAttemptState = NewtonAttemptState(0, discretization, limited,
                                                         step.state_event_retry_time is not None)
        attempt_index: int
        for attempt_index in range(4):
            attempt = NewtonAttemptState(attempt_index, discretization, limited,
                                         step.state_event_retry_time is not None)
            self._step_discretization = discretization
            self._run_newton_attempt(step, attempt, run, factors)
            if attempt.converged or step.state_event_retry_time is not None:
                break
            elif attempt.reused_factors and attempt_index == 0:
                # Retained factors failed: retry from the seed with fresh Jacobians.
                step.x_new[:] = run.attempt_seed
                factors.drop()
                self._regularized_linear_solver.invalidate()
                self._last_inherited_factor_retries += 1
            elif discretization != ImplicitDiscretization.BackwardEuler:
                # The trapezoidal or midpoint attempt failed: retry from the seed with Backward Euler.
                discretization = ImplicitDiscretization.BackwardEuler
                step.x_new[:] = run.attempt_seed
                factors.drop()
                self._regularized_linear_solver.invalidate()
            elif not limited:
                # Unlimited Backward Euler diverged: retry from the seed with limited corrections.
                limited = True
                step.x_new[:] = run.attempt_seed
                factors.drop()
                self._regularized_linear_solver.invalidate()
            else:
                break
        return attempt

    def _run_newton_attempt(self, step: BackEulerLocalStep, attempt: NewtonAttemptState,
                            run: BackEulerRunState, factors: RetainedNewtonFactors) -> None:
        """
        Iterate Newton until the candidate converges or the attempt fails.

        Each iteration first validates the candidate (and evaluates its residual),
        then corrects it. The last corrected point is validated even when no
        further correction is permitted, before resolving the FMI boundary.

        :param step: Local step state holding the candidate.
        :param attempt: Attempt state, updated with the outcome.
        :param run: Values carried across the run.
        :param factors: Retained Newton factors.
        :return: None.
        """
        outcome: NewtonIterationOutcome
        if attempt.converged:
            outcome = NewtonIterationOutcome.Converged
        else:
            outcome = NewtonIterationOutcome.Continue
        while outcome == NewtonIterationOutcome.Continue:
            outcome = self._check_candidate(step, attempt, run, factors)
            if outcome == NewtonIterationOutcome.Continue:
                outcome = self._correct_candidate(step, attempt, run, factors)
            else:
                pass
        attempt.converged = outcome == NewtonIterationOutcome.Converged

    def _restore_confirmed_candidate(self, step: BackEulerLocalStep, run: BackEulerRunState) -> None:
        """
        Return to the candidate that passed before its confirming correction.

        :param step: Local step state holding the candidate.
        :param run: Values carried across the run.
        :return: None.
        """
        step.x_new[:] = run.confirming_state
        run.dx[:] = run.confirming_derivatives

    def _report_failure(self, attempt: NewtonAttemptState, message: str) -> None:
        """
        Log a step failure unless a fresh-factor retry follows.

        :param attempt: Failing attempt.
        :param message: Failure description.
        :return: None.
        """
        if attempt.is_final() and self.problem.logger is not None:
            self.problem.logger.add_error(msg=message, device=type(self).__name__)
        else:
            pass

    def _check_candidate(self, step: BackEulerLocalStep, attempt: NewtonAttemptState,
                         run: BackEulerRunState, factors: RetainedNewtonFactors) -> NewtonIterationOutcome:
        """
        Validate the candidate and decide whether it converged.

        :param step: Local step state holding the candidate.
        :param attempt: Attempt state receiving the residual.
        :param run: Values carried across the run.
        :param factors: Retained Newton factors.
        :return: Converged, Failed, or Continue when a correction is needed.
        """
        # A confirming trial may be discarded without publishing it.
        if attempt.confirming_pending and not np.all(np.isfinite(step.x_new)):
            self._restore_confirmed_candidate(step, run)
            factors.drop()
            return NewtonIterationOutcome.Converged
        elif not np.all(np.isfinite(step.x_new)):
            self._report_failure(attempt, f"Non-finite RMS candidate at {step.t_curr:g} s "
                                          f"(macro step {step.step_idx + 1}); the failed step is omitted.")
            return NewtonIterationOutcome.Failed
        else:
            pass

        if step.step_idx == 0 and step.is_first:
            run.dx = run.dx0.copy()
        else:
            run.dx = self.problem.get_dx(step.x_new, step.x_prev, step.dx_last, step.h)

        rhs_start: float = time.time()
        attempt.rhs = self._rhs_implicit(step.x_new, run.dx, step.x_prev, step.h)
        if self._state_limit_residual is not None:
            self._state_limit_residual.apply_residual(attempt.rhs, step.x_new, step.x_prev,
                                                       step.h, step.t_curr)
        else:
            pass
        self._timings["rhs_time"] += time.time() - rhs_start

        # A full finite residual is required before either
        # acceptance or a Jacobian evaluation can be safe.
        if attempt.confirming_pending and not np.all(np.isfinite(attempt.rhs)):
            self._restore_confirmed_candidate(step, run)
            factors.drop()
            return NewtonIterationOutcome.Converged
        elif not np.all(np.isfinite(attempt.rhs)):
            self._report_failure(attempt, f"Non-finite RMS residual at {step.t_curr:g} s "
                                          f"(macro step {step.step_idx + 1}); the failed step is omitted.")
            return NewtonIterationOutcome.Failed
        else:
            pass

        attempt.residual = float(np.linalg.norm(attempt.rhs, np.inf))
        run.residual = attempt.residual
        if run.initial_condition_unchanged:
            # Reuse the defect already evaluated for convergence;
            # no state/derivative scans or extra RHS call are needed.
            run.initial_condition_unchanged = matches_initial_residual(
                attempt.rhs, run.initial_equations, step.h, run.state_count)
        else:
            pass
        candidate_converged: bool = bool(
            attempt.residual < self.tol
            # External FMI transactions retain their caller-selected
            # residual tolerance; native equilibrium tracking cannot
            # establish whether their hidden state has changed.
            and (run.state_count == 0 or not run.reuse_enabled or run.initial_condition_unchanged
                 or attempt.iterations > 0 or attempt.residual == 0.0))

        if (candidate_converged and run.reuse_enabled and attempt.index == 0
                and needs_confirming_correction(False, attempt.confirming_done, attempt.iterations, self.max_iter_0)):
            # Chord acceptance on weakly scaled rows: take one confirming correction.
            attempt.confirming_done = True
            attempt.confirming_pending = True
            attempt.confirming_fresh = confirms_with_fresh_factors(attempt.residual, attempt.last_residual)
            run.confirming_state[:] = step.x_new
            run.confirming_derivatives[:] = run.dx
            self._last_confirming_corrections += 1
            return NewtonIterationOutcome.Continue
        elif not candidate_converged and attempt.confirming_pending:
            # The confirming correction broke the residual: restore the passing iterate.
            self._restore_confirmed_candidate(step, run)
            factors.drop()
            return NewtonIterationOutcome.Converged
        elif candidate_converged:
            return NewtonIterationOutcome.Converged
        else:
            return NewtonIterationOutcome.Continue

    def _correct_candidate(self, step: BackEulerLocalStep, attempt: NewtonAttemptState,
                           run: BackEulerRunState, factors: RetainedNewtonFactors) -> NewtonIterationOutcome:
        """
        Apply one Newton correction to the candidate.

        :param step: Local step state holding the candidate, corrected in place.
        :param attempt: Attempt state holding the residual of the candidate.
        :param run: Values carried across the run.
        :param factors: Retained Newton factors.
        :return: Continue after a correction, Converged or Failed when the attempt ends.
        """
        # The residual check consumes no correction budget;
        # never assemble a Jacobian after that budget is spent.
        if attempt.iterations >= self.max_iter_0:
            if attempt.is_final() and self.problem.logger is not None:
                self.problem.logger.add_error(
                    msg=(f"RMS Newton correction budget exhausted at {step.t_curr:g} s "
                         f"(macro step {step.step_idx + 1}); the failed step is omitted."),
                    device=type(self).__name__,
                    value=attempt.residual,
                    expected_value=self.tol,
                )
            else:
                pass
            return NewtonIterationOutcome.Failed
        else:
            pass

        jacobian: Csc
        refresh_factors: bool = (
                self._state_limit_residual is not None or attempt.index > 0 or not run.reuse_enabled or factors.get_jacobian() is None
                or needs_factor_refresh(attempt.iterations, attempt.residual, attempt.last_residual,
                                        get_adaptive_recompute_threshold(run.last_macro_iterations),
                                        self.tol, self.max_iter_0 - attempt.iterations)
                or (attempt.confirming_pending and attempt.confirming_fresh))
        retained_jacobian: Csc | None = factors.get_jacobian()
        if refresh_factors:
            jac_start: float = time.time()
            if run.reuse_enabled:
                # Own the retained matrix; the assembler may hand back a reused buffer.
                jacobian = self._build_newton_matrix(step, run).copy()
                factors.keep(jacobian)
            else:
                # Reuse disabled (active FMI adapters): nothing is retained.
                jacobian = self._build_newton_matrix(step, run)
            self._timings["jacobian_time"] += time.time() - jac_start
            self._last_jacobian_evaluations += 1
            factors.record_inputs(run.full_parameters, step.h, step.reference)
            if attempt.confirming_pending and attempt.confirming_fresh:
                self._sparse_linear_solver.invalidate()
            else:
                pass
        elif retained_jacobian is not None:
            jacobian = retained_jacobian
            attempt.reused_factors = True
            self._last_factorization_reuse_hits += 1
        else:
            raise RuntimeError("RMS chord Newton has no retained Jacobian to reuse")

        reference_indices: tuple[int, int] | None = self.problem.get_small_signal_reference_indices()
        reference_column: int | None
        if reference_indices is not None:
            reference_column = reference_indices[1]
        else:
            reference_column = None

        if not np.all(np.isfinite(jacobian.data)):
            factors.drop()
            if attempt.confirming_pending:
                self._restore_confirmed_candidate(step, run)
                return NewtonIterationOutcome.Converged
            else:
                return NewtonIterationOutcome.Failed
        else:
            pass

        delta: Vec = self._solve_correction(step, attempt, factors, jacobian, refresh_factors, reference_column)

        if not np.all(np.isfinite(delta)):
            factors.drop()
            if attempt.confirming_pending:
                self._restore_confirmed_candidate(step, run)
                return NewtonIterationOutcome.Converged
            elif not attempt.is_final():
                # Retry with fresh Jacobians or with Backward Euler before reporting a failure.
                return NewtonIterationOutcome.Failed
            else:
                nonfinite_rhs: list[int] = np.flatnonzero(~np.isfinite(attempt.rhs)).tolist()
                if self.problem.logger is not None:
                    self.problem.logger.add_error(
                        msg=(f"RMS linear solve returned non-finite values at "
                             f"time {step.t_curr:g} s (macro step {step.step_idx + 1}); "
                             f"Jacobian shape={jacobian.shape}, "
                             f"non-finite RHS indices={nonfinite_rhs}. "
                             f"Completed results through "
                             f"{self.t[run.completed_samples - 1]:g} s are retained; "
                             f"the failed step is omitted."),
                        device=type(self).__name__,
                    )
                else:
                    pass
                return NewtonIterationOutcome.Failed
        else:
            pass

        # Bound large Newton corrections when the attempt asks for it: always with
        # limit_newton_correction (in a faulted network a full step can jump to the
        # zero-voltage power-balance root), otherwise only on the last retry of a
        # step whose unlimited attempts diverged. Unlimited by default because the
        # bound slows large legitimate moves (high-gain controllers at a switch)
        # to one iteration per unit, which exhausts max_iter at small steps.
        if attempt.limited:
            correction_max: float = float(np.max(np.abs(delta)))
            if correction_max > 1.0:
                delta = delta / correction_max
            else:
                pass
        else:
            pass
        previous_candidate: Vec = step.x_new.copy()
        step.x_new += delta
        # A finite correction below the current floating-point resolution cannot improve the residual.
        if np.array_equal(step.x_new, previous_candidate):
            if attempt.confirming_pending:
                return NewtonIterationOutcome.Converged
            else:
                self._report_failure(attempt, f"RMS Newton correction did not change the candidate at "
                                              f"{step.t_curr:g} s (macro step {step.step_idx + 1}); "
                                              f"the failed step is omitted.")
                return NewtonIterationOutcome.Failed
        else:
            pass
        # Finite operands can overflow during the correction;
        # reject before presenting this point to FMI ME inputs.
        if not attempt.confirming_pending and not np.all(np.isfinite(step.x_new)):
            self._report_failure(attempt, f"Non-finite corrected RMS candidate at {step.t_curr:g} s "
                                          f"(macro step {step.step_idx + 1}); the failed step is omitted.")
            return NewtonIterationOutcome.Failed
        else:
            pass

        # ME outputs follow the corrected network iterate before the next residual is formed;
        # a state event found there ends the attempt so the step is retried shortened.
        step.state_event_retry_time = run.fmu.refresh_candidate(t_prev=step.t_prev, x_candidate=step.x_new,
                                                                h=step.h, t_curr=step.t_curr)
        outcome: NewtonIterationOutcome
        if step.state_event_retry_time is not None:
            outcome = NewtonIterationOutcome.Converged
        else:
            outcome = NewtonIterationOutcome.Continue
        attempt.last_residual = attempt.residual
        attempt.iterations += 1
        return outcome

    def _solve_direct(self, jacobian: Csc, rhs: Vec, refresh_factors: bool, direct_eligible: bool,
                      reference_column: int | None) -> Vec:
        """
        Solve the Newton correction with the direct sparse LU.

        With retained factors the stored LU is reused without refactorizing; a gauged (one column wider)
        system reuses the row and column scaling of its last factorization.

        :param jacobian: Newton matrix of the correction.
        :param rhs: Residual of the candidate.
        :param refresh_factors: Whether the matrix was freshly built for this correction.
        :param direct_eligible: Whether the system is square or gauged by one reference column.
        :param reference_column: Angle-gauge column, or ``None``.
        :return: Correction.
        """
        manager = self._sparse_linear_solver._factorization_manager
        has_retained_lu: bool = (not refresh_factors and direct_eligible and manager is not None
                                 and manager.has_factorization())
        if has_retained_lu and jacobian.shape[0] == jacobian.shape[1]:
            return self._sparse_linear_solver.solve_retained(-rhs)
        elif has_retained_lu and self._sparse_linear_solver._last_gauge_scales is not None:
            row_scaling, column_scaling = self._sparse_linear_solver._last_gauge_scales
            augmented_rhs: Vec = np.empty(rhs.size + 1, dtype=np.float64)
            augmented_rhs[:rhs.size] = -rhs * row_scaling[:rhs.size]
            augmented_rhs[rhs.size] = 0.0
            return column_scaling * self._sparse_linear_solver.solve_retained(augmented_rhs)
        else:
            return solve_rms_newton_correction(
                jacobian=jacobian,
                residual=rhs,
                reference_column=reference_column,
                sparse_solver_backend_provider=self._sparse_solver_backend_provider,
                linear_solver=self._sparse_linear_solver,
            )

    def _solve_correction(self, step: BackEulerLocalStep, attempt: NewtonAttemptState,
                          factors: RetainedNewtonFactors, jacobian: Csc, refresh_factors: bool,
                          reference_column: int | None) -> Vec:
        """
        Solve the Newton correction, falling back to regularized and least-squares solves.

        :param step: Local step state (angle-gauge reference).
        :param attempt: Attempt state holding the residual.
        :param factors: Retained Newton factors, dropped when they cannot serve later corrections.
        :param jacobian: Newton matrix of the correction.
        :param refresh_factors: Whether the matrix was freshly built for this correction.
        :param reference_column: Angle-gauge column, or ``None``.
        :return: Correction, non-finite when every solve failed.
        """
        direct_eligible: bool = (jacobian.shape[0] == jacobian.shape[1]
                                 or (jacobian.shape[0] + 1 == jacobian.shape[1] and step.reference is not None
                                     and 0 <= step.reference[1] < jacobian.shape[1]))
        linear_start: float = time.time()
        delta: Vec
        # TODO: Benchmark GMRES on the current Jacobian with the retained LU
        # as a preconditioner. Refresh the factors if the linear residual
        # misses tolerance. Compare with direct LU reuse on a disturbed grid.
        # The direct solve owns the retained factors; try it first in both cases.
        try:
            delta = self._solve_direct(jacobian, attempt.rhs, refresh_factors, direct_eligible, reference_column)
        except (RuntimeError, ValueError, np.linalg.LinAlgError):
            delta = np.full(jacobian.shape[1], np.nan)
        if refresh_factors and not np.all(np.isfinite(delta)):
            # A fresh Jacobian whose direct solve failed: drop it and use the regularized
            # and least-squares fallbacks, so no later correction reuses these factors.
            factors.drop()
            delta = self._solve_linear_correction(jacobian, attempt.rhs, reference_column, direct_failed=True)
        else:
            pass
        self._timings["linear_solver_time"] += time.time() - linear_start
        if not direct_eligible:
            # The rectangular least-squares branch creates no LU to retain.
            factors.drop()
        else:
            pass
        return delta

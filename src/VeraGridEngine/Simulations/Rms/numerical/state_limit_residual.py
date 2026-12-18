# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Backward Euler residuals for explicitly declared nonwindup state limits."""

from typing import Callable

import numpy as np

from VeraGridEngine.Simulations.Rms.problems.rms_problem_template import RmsProblemTemplate
from VeraGridEngine.Utils.Sparse.csc_numba import Csc, csc_from_coo
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.jit_compiler import ProceduralExpressionCompiler
from VeraGridEngine.Utils.Symbolic.symbolic import Expr, Var


class StateLimitRow:
    """One state constraint and its compiled raw derivative and bounds."""

    __slots__ = ('row', 'state', 'columns', 'derivative', 'lower', 'upper', 'partials')

    def __init__(self, row: int, state: int, columns: tuple[int, ...],
                 derivative: Callable, lower: Callable, upper: Callable,
                 partials: tuple[tuple[Callable, Callable, Callable], ...]) -> None:
        """Store the state row and candidate evaluators.

        :param row: Differential residual row.
        :param state: State vector index.
        :param columns: State vector columns affecting this constraint.
        :param derivative: Raw derivative evaluator.
        :param lower: Lower-bound evaluator.
        :param upper: Upper-bound evaluator.
        :param partials: Derivative, lower and upper partial evaluators for each column.
        :return: None.
        """
        self.row: int = row
        self.state: int = state
        self.columns: tuple[int, ...] = columns
        self.derivative: Callable = derivative
        self.lower: Callable = lower
        self.upper: Callable = upper
        self.partials: tuple[tuple[Callable, Callable, Callable], ...] = partials


class StateLimitResidual:
    """Compile and enforce declared state limits in a backward Euler defect."""

    __slots__ = ('problem', 'rows', 'fixed_values')

    def __init__(self, problem: RmsProblemTemplate) -> None:
        """Build numerical bindings after RMS problem compilation.

        :param problem: Compiled vectorized power-balance problem.
        :return: None.
        """
        self.problem: RmsProblemTemplate = problem
        self.rows: list[StateLimitRow] = []
        compiler: ProceduralExpressionCompiler = ProceduralExpressionCompiler(
            state_map=problem._uid2idx_vars, runtime_map=problem._uid2idx_event_params,
            constant_map=problem._uid2idx_params, constant_values=problem._parameters_values,
            global_time_uid=problem._glob_time.uid)
        self.fixed_values: np.ndarray = compiler.fixed_values
        block: Block
        state: Var
        parts: tuple[Expr, Expr, Expr]
        for block in problem.sys_block.get_all_blocks():
            for state, parts in block.state_limits.items():
                row: int = problem._model_state_eq_start_idx[block.uid] + block.state_vars.index(state)
                state_index: int = problem._uid2idx_vars[state.uid]
                if row != state_index:
                    raise ValueError('State limit row does not match the state-vector ordering')
                else:
                    pass
                columns: dict[int, Var] = {state_index: state}
                expression: Expr
                variable: Var
                for expression in parts:
                    for variable in expression.get_vars():
                        if variable.uid in problem._uid2idx_vars:
                            columns[problem._uid2idx_vars[variable.uid]] = variable
                        else:
                            pass
                ordered_columns: tuple[int, ...] = tuple(sorted(columns))
                partials: list[tuple[Callable, Callable, Callable]] = list()
                for column in ordered_columns:
                    variable = columns[column]
                    partials.append((compiler.compile(parts[0].diff(variable)),
                                     compiler.compile(parts[1].diff(variable)),
                                     compiler.compile(parts[2].diff(variable))))
                self.rows.append(StateLimitRow(row, state_index, ordered_columns,
                                               compiler.compile(parts[0]), compiler.compile(parts[1]),
                                               compiler.compile(parts[2]), tuple(partials)))

    def residual(self, limit: StateLimitRow, x: np.ndarray, previous: np.ndarray,
                 h: float, time: float) -> float:
        """Evaluate one projected backward Euler defect.

        :param limit: Compiled limit declaration.
        :param x: Candidate state vector.
        :param previous: Accepted preceding state vector.
        :param h: Step length.
        :param time: Candidate time.
        :return: Constrained differential residual.
        """
        runtime: np.ndarray = self.problem.variable_parameters_values
        derivative: float = limit.derivative(x, runtime, self.fixed_values, time, time)
        lower: float = limit.lower(x, runtime, self.fixed_values, time, time)
        upper: float = limit.upper(x, runtime, self.fixed_values, time, time)
        if not (np.isfinite(derivative) and np.isfinite(lower) and np.isfinite(upper)):
            return float('nan')
        elif lower > upper:
            raise ValueError('Differential state lower limit exceeds upper limit')
        else:
            target: float = min(upper, max(lower, float(previous[limit.state]) + h * derivative))
        return float(x[limit.state]) - target

    def apply_residual(self, residual: np.ndarray, x: np.ndarray, previous: np.ndarray,
                       h: float, time: float, scale: float = 1.) -> None:
        """Replace declared state rows by their projected implicit defects.

        :param residual: Residual buffer modified in place.
        :param x: Candidate state vector.
        :param previous: Accepted preceding state vector.
        :param h: Step length.
        :param time: Candidate time.
        :param scale: Scale applied to the projected defect.
        :return: None.
        """
        limit: StateLimitRow
        for limit in self.rows:
            residual[limit.row] = scale * self.residual(limit, x, previous, h, time)

    def active_bounds(self, x: np.ndarray, time: float) -> tuple[int, ...]:
        """Identify constrained endpoints at an accepted state.

        :param x: State vector at the accepted point.
        :param time: Time of the state vector.
        :return: Negative, zero or positive indicator for each lower, interior or upper state.
        """
        result: list[int] = []
        runtime: np.ndarray = self.problem.variable_parameters_values
        limit: StateLimitRow
        for limit in self.rows:
            lower: float = limit.lower(x, runtime, self.fixed_values, time, time)
            upper: float = limit.upper(x, runtime, self.fixed_values, time, time)
            value: float = float(x[limit.state])
            tolerance: float = 1e-10 * max(1., abs(value), abs(lower), abs(upper))
            if value <= lower + tolerance:
                result.append(-1)
            elif value >= upper - tolerance:
                result.append(1)
            else:
                result.append(0)
        return tuple(result)

    def snap_active_bounds(self, x: np.ndarray, time: float, active: tuple[int, ...]) -> None:
        """Place numerically active states exactly on their evaluated limits.

        :param x: Candidate state vector modified in place.
        :param time: Candidate time.
        :param active: Bound indicators returned by :meth:`active_bounds`.
        :return: None.
        """
        runtime: np.ndarray = self.problem.variable_parameters_values
        limit: StateLimitRow
        side: int
        for limit, side in zip(self.rows, active):
            if side < 0:
                x[limit.state] = limit.lower(x, runtime, self.fixed_values, time, time)
            elif side > 0:
                x[limit.state] = limit.upper(x, runtime, self.fixed_values, time, time)
            else:
                pass

    def project_outside_bounds(self, x: np.ndarray, time: float) -> None:
        """Project states made inadmissible by an instantaneous bound change.

        :param x: State vector modified in place.
        :param time: Time at which the updated bounds are evaluated.
        :return: None.
        """
        runtime: np.ndarray = self.problem.variable_parameters_values
        limit: StateLimitRow
        for limit in self.rows:
            lower: float = limit.lower(x, runtime, self.fixed_values, time, time)
            upper: float = limit.upper(x, runtime, self.fixed_values, time, time)
            if not (np.isfinite(lower) and np.isfinite(upper)) or lower > upper:
                raise ValueError('Invalid differential state limits')
            else:
                x[limit.state] = min(upper, max(lower, float(x[limit.state])))

    def apply_jacobian(self, matrix: Csc, x: np.ndarray, previous: np.ndarray,
                       h: float, time: float, scale: float = 1.) -> Csc:
        """Replace constrained rows with analytic sparse derivatives of the defect.

        Only columns mentioned in a declaration are evaluated; other rows retain
        the existing compiled Jacobian. Every declared column is kept in the
        sparse pattern even when its current derivative is zero.

        :param matrix: Unconstrained implicit Jacobian.
        :param x: Candidate state vector.
        :param previous: Accepted preceding state vector.
        :param h: Step length.
        :param time: Candidate time.
        :param scale: Scale applied to the projected defect.
        :return: Jacobian with constrained rows replaced.
        """
        removed_rows: np.ndarray = np.asarray([limit.row for limit in self.rows], dtype=np.int32)
        old_columns: np.ndarray = np.repeat(np.arange(matrix.shape[1], dtype=np.int32), np.diff(matrix.indptr))
        keep: np.ndarray = ~np.isin(matrix.indices, removed_rows)
        rows: list[int] = []
        columns: list[int] = []
        values: list[float] = []
        runtime: np.ndarray = self.problem.variable_parameters_values
        limit: StateLimitRow
        column: int
        for limit in self.rows:
            derivative: float = limit.derivative(x, runtime, self.fixed_values, time, time)
            lower: float = limit.lower(x, runtime, self.fixed_values, time, time)
            upper: float = limit.upper(x, runtime, self.fixed_values, time, time)
            if not (np.isfinite(derivative) and np.isfinite(lower) and np.isfinite(upper)):
                raise ValueError('Nonfinite differential state limit')
            elif lower > upper:
                raise ValueError('Differential state lower limit exceeds upper limit')
            else:
                target: float = float(previous[limit.state]) + h * derivative
            for column, partial in zip(limit.columns, limit.partials):
                if target <= lower:
                    slope: float = partial[1](x, runtime, self.fixed_values, time, time)
                elif target >= upper:
                    slope = partial[2](x, runtime, self.fixed_values, time, time)
                else:
                    slope = h * partial[0](x, runtime, self.fixed_values, time, time)
                rows.append(limit.row)
                columns.append(column)
                values.append(scale * ((1. if column == limit.state else 0.) - slope))
        return csc_from_coo(matrix.shape[0], matrix.shape[1],
                            np.concatenate((matrix.indices[keep], np.asarray(rows, dtype=np.int32))),
                            np.concatenate((old_columns[keep], np.asarray(columns, dtype=np.int32))),
                            np.concatenate((matrix.data[keep], np.asarray(values, dtype=np.float64))))

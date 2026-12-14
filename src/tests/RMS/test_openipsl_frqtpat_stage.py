# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Functional checks for OpenIPSL FRQTPATStage template."""
from __future__ import annotations

import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Simulations.EMT.problems.emt_problem_template import EmtProblemTemplate
from VeraGridEngine.Templates.Rms.protection_relays.frqtpat_stage import (
    ZeroDelayTrip,
    build_frqtpat_stage_template,
)
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import BinOp, Const, Var
from VeraGridEngine.Utils.procedural_logic import BlockProceduralLogicUpdater, build_boundary_updater_from_block
from tests.RMS.test_native_turbine_governors import initialized_values


class _StageProblem(EmtProblemTemplate):
    """Minimal DAE host for relay stage procedural logic tests."""

    __slots__ = ()


def _build_stage_runtime(
    vf: VarFactory,
    block: Block,
) -> tuple[_StageProblem, BlockProceduralLogicUpdater]:
    """Bind a relay stage block to a procedural runtime."""
    f_in: Var = block.in_vars[0]
    u_pre: Var = block.in_vars[1]
    runtime_block: Block = Block(
        name="StageRuntime",
        state_vars=list((f_in, u_pre)),
        diff_vars=list((
            vf.add_diff_var("d_f_in_rt", base_var=f_in),
            vf.add_diff_var("d_u_pre_rt", base_var=u_pre),
        )),
        state_eqs=list((Const(0.0), Const(0.0))),
        algebraic_vars=block.algebraic_vars,
        algebraic_eqs=block.algebraic_eqs,
        init_eqs=block.init_eqs,
        event_dict=block.event_dict,
        mode_dict=block.mode_dict,
        procedural_logic=block.procedural_logic,
    )
    problem: _StageProblem = _StageProblem(
        sys_block=runtime_block,
        glob_time=vf.add_var("StageTime"),
        static_parameter_values_mapping=dict(),
    )
    updater: BlockProceduralLogicUpdater | None = build_boundary_updater_from_block(problem)
    assert updater is not None
    return problem, updater


def _eval_trip(block: Block, problem: _StageProblem, state: np.ndarray, parameters: np.ndarray) -> float:
    """Evaluate algebraic equations and return trip output."""
    bindings: dict[int, float] = dict()
    for var in problem.sys_block.state_vars:
        bindings[var.uid] = float(state[problem.get_var_idx(var)])
    for var in problem.sys_block.event_dict:
        bindings[var.uid] = float(parameters[problem.uid2idx_event_params[var.uid]])
    for var in problem.sys_block.mode_dict:
        bindings[var.uid] = float(parameters[problem.uid2idx_event_params[var.uid]])
    for eq in block.algebraic_eqs:
        assert isinstance(eq, BinOp) and isinstance(eq.left, Var)
        bindings[eq.left.uid] = eq.right.eval_uid(bindings)
    return bindings[block.out_vars[0].uid]


def test_frqtpat_stage_equilibrium() -> None:
    """Default FRQTPATStage initializes at equilibrium with trip = 0."""
    block: Block = build_frqtpat_stage_template(VarFactory()).block
    values: dict[int, float] = initialized_values(block)
    for var, expr in block.mode_dict.items():
        values[var.uid] = float(expr.eval_uid(values))
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.algebraic_eqs], 0.0, atol=1e-12)
    assert values[block.out_vars[0].uid] == pytest.approx(0.0)


def test_frqtpat_stage_timed_pickup_and_breaker_latches() -> None:
    """Once TP expires, TB completes and latches trip even if frequency recovers."""
    vf: VarFactory = VarFactory()
    block: Block = build_frqtpat_stage_template(vf, FL=49.0, FU=51.0, TP=0.1, TB=0.05).block
    problem, updater = _build_stage_runtime(vf, block)
    state: np.ndarray = problem.get_x0().copy()
    parameters: np.ndarray = problem.event_params_values.copy()
    f_idx: int = problem.get_var_idx(block.in_vars[0])
    u_pre_idx: int = problem.get_var_idx(block.in_vars[1])

    state[f_idx] = 50.0
    state[u_pre_idx] = 50.0
    updater.update(0.0, state, parameters)
    assert _eval_trip(block, problem, state, parameters) == pytest.approx(0.0)

    # Frequency drops below FL at t = 0.05 -> pickup expires at t = 0.15.
    state[f_idx] = 48.5
    updater.update(0.05, state, parameters)
    assert _eval_trip(block, problem, state, parameters) == pytest.approx(0.0)
    updater.update(0.15, state, parameters)
    assert _eval_trip(block, problem, state, parameters) == pytest.approx(0.0)

    # Frequency recovers during breaker opening time TB = 0.05 -> still trips at t = 0.20.
    state[f_idx] = 50.0
    updater.update(0.16, state, parameters)
    assert _eval_trip(block, problem, state, parameters) == pytest.approx(0.0)
    updater.update(0.20, state, parameters)
    assert _eval_trip(block, problem, state, parameters) == pytest.approx(1.0)


def test_frqtpat_stage_zero_delay_psse_event_step_lockout() -> None:
    """With TP=TB=0 and PSSE mode, an event step inside duStep locks out tripping."""
    vf: VarFactory = VarFactory()
    block: Block = build_frqtpat_stage_template(
        vf, FL=49.0, FU=51.0, TP=0.0, TB=0.0, zeroDelayTrip=ZeroDelayTrip.PSSE, duStep=0.005,
    ).block
    problem, updater = _build_stage_runtime(vf, block)
    state: np.ndarray = problem.get_x0().copy()
    parameters: np.ndarray = problem.event_params_values.copy()
    f_idx: int = problem.get_var_idx(block.in_vars[0])
    u_pre_idx: int = problem.get_var_idx(block.in_vars[1])

    state[f_idx] = 50.0
    state[u_pre_idx] = 50.0
    updater.update(0.0, state, parameters)

    # Event step: f_in jumps to 48.0 while uPre is still 50.0 (inside [49.005, 50.995]).
    state[f_idx] = 48.0
    updater.update(0.05, state, parameters)
    assert _eval_trip(block, problem, state, parameters) == pytest.approx(0.0)

# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Functional checks for OpenIPSL BusFrequency template."""
from __future__ import annotations

import math
import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Simulations.EMT.problems.emt_problem_template import EmtProblemTemplate
from VeraGridEngine.Templates.Rms.protection_relays.bus_frequency import build_bus_frequency_template
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import BinOp, Const, Var
from VeraGridEngine.Utils.procedural_logic import BlockProceduralLogicUpdater, build_boundary_updater_from_block
from VeraGridEngine.enumerations import VarPowerFlowReferenceType
from tests.RMS.test_native_turbine_governors import initialized_values


class _BusFrequencyProblem(EmtProblemTemplate):
    """Minimal DAE host binding BusFrequency for procedural reinit tests."""

    __slots__ = ()


def test_bus_frequency_equilibrium_and_small_deviation() -> None:
    """BusFrequency initializes at fn and measures small continuous angle offsets."""
    tf: float = 0.04
    fn: float = 50.0
    block: Block = build_bus_frequency_template(VarFactory(), fn=fn, Tf=tf).block
    values: dict[int, float] = initialized_values(block)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.state_eqs], 0.0, atol=1e-12)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.algebraic_eqs], 0.0, atol=1e-12)
    assert values[block.out_vars[0].uid] == pytest.approx(fn)
    assert VarPowerFlowReferenceType.Vr in block.external_mapping
    assert VarPowerFlowReferenceType.Vi in block.external_mapping

    # Small angle offset below dthJump produces df = theta / (2 * pi * Tf).
    theta: float = 0.002
    bindings: dict[int, float] = dict(values)
    bindings[block.in_vars[0].uid] = math.cos(theta)
    bindings[block.in_vars[1].uid] = math.sin(theta)
    for eq in block.algebraic_eqs:
        assert isinstance(eq, BinOp) and isinstance(eq.left, Var)
        bindings[eq.left.uid] = eq.right.eval_uid(bindings)
    expected_f: float = fn + theta / (2.0 * math.pi * tf)
    assert bindings[block.out_vars[0].uid] == pytest.approx(expected_f, rel=1e-9)


def test_bus_frequency_rejects_large_phase_jump_and_reinitializes() -> None:
    """Angle jumps above dthJump are excluded from df and reinitialize phi and psi."""
    vf: VarFactory = VarFactory()
    block: Block = build_bus_frequency_template(vf, fn=60.0, Tf=0.04, dthJump=0.005).block
    vr: Var = block.in_vars[0]
    vi: Var = block.in_vars[1]
    runtime_block: Block = Block(
        name="BusFrequencyRuntime",
        state_vars=list((vr, vi, *block.state_vars)),
        diff_vars=list((
            vf.add_diff_var("d_vr_rt", base_var=vr),
            vf.add_diff_var("d_vi_rt", base_var=vi),
            *block.diff_vars,
        )),
        state_eqs=list((Const(0.0), Const(0.0), *block.state_eqs)),
        algebraic_vars=block.algebraic_vars,
        algebraic_eqs=block.algebraic_eqs,
        init_eqs=block.init_eqs,
        event_dict=block.event_dict,
        procedural_logic=block.procedural_logic,
    )
    problem: _BusFrequencyProblem = _BusFrequencyProblem(
        sys_block=runtime_block,
        glob_time=vf.add_var("BusFreqTime"),
        static_parameter_values_mapping=dict(),
    )
    updater: BlockProceduralLogicUpdater | None = build_boundary_updater_from_block(problem)
    assert updater is not None

    state: np.ndarray = problem.get_x0().copy()
    parameters: np.ndarray = problem.event_params_values.copy()
    updater.update(0.0, state, parameters)

    # Apply a 0.05 rad phase jump (> dthJump = 0.005).
    jump_rad: float = 0.05
    state[problem.get_var_idx(vr)] = math.cos(jump_rad)
    state[problem.get_var_idx(vi)] = math.sin(jump_rad)

    # Even before reinit, df = (e - ej) / (2*pi*Tf) = 0 so f stays 60.0 Hz.
    bindings: dict[int, float] = dict()
    for var in runtime_block.state_vars:
        bindings[var.uid] = float(state[problem.get_var_idx(var)])
    for var in runtime_block.event_dict:
        bindings[var.uid] = float(parameters[problem.uid2idx_event_params[var.uid]])
    for eq in runtime_block.algebraic_eqs:
        assert isinstance(eq, BinOp) and isinstance(eq.left, Var)
        bindings[eq.left.uid] = eq.right.eval_uid(bindings)
    assert bindings[block.out_vars[0].uid] == pytest.approx(60.0, abs=1e-12)

    # Procedural reinit moves both phi and psi by the jump.
    updater.update(0.01, state, parameters)
    phi_idx: int = problem.get_var_idx(block.state_vars[0])
    psi_idx: int = problem.get_var_idx(block.state_vars[1])
    assert state[phi_idx] == pytest.approx(jump_rad, abs=1e-12)
    assert state[psi_idx] == pytest.approx(jump_rad, abs=1e-12)

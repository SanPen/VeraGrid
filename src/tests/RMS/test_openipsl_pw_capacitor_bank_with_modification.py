# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Unit tests for the OpenIPSL PwCapacitorBankWithModification RMS template."""
from __future__ import annotations

import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Simulations.EMT.problems.emt_problem_template import EmtProblemTemplate
from VeraGridEngine.Templates.Rms.voltage_compensators.pw_capacitor_bank_with_modification import (
    build_pw_capacitor_bank_with_modification_template,
)
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import BinOp, Var
from VeraGridEngine.Utils.procedural_logic import BlockProceduralLogicUpdater, build_boundary_updater_from_block
from VeraGridEngine.enumerations import DeviceType, VarPowerFlowReferenceType
from tests.RMS.test_native_turbine_governors import initialized_values


class _CapacitorModProblem(EmtProblemTemplate):
    """Use DAE runtime mappings to exercise procedural bank modification."""

    __slots__ = ()


def _evaluate_algebraics(block: Block, bindings: dict[int, float]) -> None:
    """Solve explicit algebraic equations in dependency order.

    :param block: Symbolic block under test.
    :param bindings: Mutable variable-value mapping indexed by UID.
    :return: None.
    """
    for _ in range(len(block.algebraic_eqs) + 1):
        for eq in block.algebraic_eqs:
            assert isinstance(eq, BinOp) and eq.op == "-" and isinstance(eq.left, Var)
            bindings[eq.left.uid] = eq.right.eval_uid(bindings)


def test_pw_capacitor_bank_with_modification_defaults_and_equilibrium() -> None:
    """Default build initializes cleanly at zero residual."""
    template: RmsModelTemplate = build_pw_capacitor_bank_with_modification_template(VarFactory())
    assert template.tpe == DeviceType.ShuntDevice
    block: Block = template.block
    values: dict[int, float] = initialized_values(block)
    for mode_var, mode_expr in block.mode_dict.items():
        values[mode_var.uid] = mode_expr.eval_uid(values)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.algebraic_eqs], 0.0, atol=1e-12)


def test_pw_capacitor_bank_step_modification_at_t1() -> None:
    """Step count and susceptance switch from nsteps to nsteps + nmod after t1."""
    vf: VarFactory = VarFactory()
    template: RmsModelTemplate = build_pw_capacitor_bank_with_modification_template(
        vf, nsteps=2, Go=0.01, Bo=0.1, t1=0.5, nmod=3
    )
    block: Block = template.block

    # Check pre-modification steady state.
    values: dict[int, float] = initialized_values(block)
    for mode_var, mode_expr in block.mode_dict.items():
        values[mode_var.uid] = mode_expr.eval_uid(values)
    _evaluate_algebraics(block, values)
    ir_var: Var = block.external_mapping[VarPowerFlowReferenceType.Ir]
    ii_var: Var = block.external_mapping[VarPowerFlowReferenceType.Ii]
    assert ir_var.uid in values and ii_var.uid in values
    assert values[ir_var.uid] == pytest.approx(-0.02, abs=1e-12)
    assert values[ii_var.uid] == pytest.approx(-0.2, abs=1e-12)

    # Check procedural mode switch across t1 = 0.5 s.
    problem: _CapacitorModProblem = _CapacitorModProblem(
        sys_block=block,
        glob_time=vf.add_var("BankGlobalTime"),
        static_parameter_values_mapping=dict(),
    )
    updater: BlockProceduralLogicUpdater | None = build_boundary_updater_from_block(problem)
    assert updater is not None
    state: np.ndarray = problem.get_x0().copy()
    params: np.ndarray = problem.event_params_values.copy()
    mode_var: Var = next(iter(block.mode_dict.keys()))
    mode_idx: int = problem.uid2idx_event_params[mode_var.uid]

    updater.update(0.0, state, params)
    assert params[mode_idx] == pytest.approx(0.0)
    updater.update(0.5, state, params)
    assert params[mode_idx] == pytest.approx(0.0)
    updater.update(0.51, state, params)
    assert params[mode_idx] == pytest.approx(1.0)

    values[mode_var.uid] = float(params[mode_idx])
    _evaluate_algebraics(block, values)
    assert values[ir_var.uid] == pytest.approx(-0.05, abs=1e-12)
    assert values[ii_var.uid] == pytest.approx(-0.5, abs=1e-12)

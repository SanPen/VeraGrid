# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Functional checks for the CIGRE GFM SmoothShortFault model."""
from __future__ import annotations

import math
import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.converters.cigre_gfm_smooth_short_fault import (
    build_cigre_gfm_smooth_short_fault_template,
)
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Var
from VeraGridEngine.Utils.procedural_logic import ProceduralExpressionMode
from VeraGridEngine.enumerations import DeviceType, VarPowerFlowReferenceType
from tests.RMS.test_openipsl_cigre_gfm_short_fault import _MockProblem, _full_bindings


def test_smooth_short_fault_equilibrium() -> None:
    """The SmoothShortFault template builds with 6 LPF states and starts at equilibrium.

    :return: None.
    """
    template: RmsModelTemplate = build_cigre_gfm_smooth_short_fault_template(VarFactory())
    assert template.tpe == DeviceType.LineDevice
    block: Block = template.block
    assert len(block.in_vars) == 6
    assert len(block.out_vars) == 6
    assert len(block.state_vars) == 6
    assert len(block.algebraic_vars) == 6
    assert len(block.procedural_logic) == 6
    assert VarPowerFlowReferenceType.vf_A in block.external_mapping
    assert VarPowerFlowReferenceType.vt_C in block.external_mapping

    values: dict[int, float] = _full_bindings(block)
    np.testing.assert_allclose([float(eq.eval_uid(values)) for eq in block.state_eqs], 0.0, atol=1e-12)
    np.testing.assert_allclose([float(eq.eval_uid(values)) for eq in block.algebraic_eqs], 0.0, atol=1e-12)


def test_smooth_short_fault_filter_step_and_zero_crossing() -> None:
    """Closing the switch drives the LPF toward Ron, and clearing waits for zero crossing.

    :return: None.
    """
    r_on: float = 1e-5
    g_off: float = 0.0006
    f_cut: float = 1000.0
    block: Block = build_cigre_gfm_smooth_short_fault_template(
        VarFactory(), Ron=r_on, Goff=g_off, f_cut=f_cut
    ).block
    values: dict[int, float] = _full_bindings(block)

    # Set switch_cmd_A = 1.0 and check dx1_A/dt = (Ron - 1/Goff) / tau.
    switch_cmd_a: Var = next(v for v in block.mode_dict if v.name.startswith("switch_cmd_A"))
    values[switch_cmd_a.uid] = 1.0
    tau: float = math.sqrt(math.sqrt(2.0) - 1.0) / (2.0 * math.pi * f_cut)
    assert float(block.state_eqs[0].eval_uid(values)) == pytest.approx((r_on - 1.0 / g_off) / tau, rel=1e-9)

    # Verify zero-crossing clearing logic.
    vars_list: list[Var] = list(block.state_vars) + list(block.algebraic_vars)
    params_list: list[Var] = list(block.event_dict.keys()) + list(block.mode_dict.keys())
    problem: _MockProblem = _MockProblem(sys_block=block, vars_list=vars_list, params_list=params_list)
    x_vec: np.ndarray = np.array([values.get(v.uid, 0.0) for v in vars_list], dtype=float)
    p_vec: np.ndarray = np.array([values.get(v.uid, 0.0) for v in params_list], dtype=float)

    for logic in block.procedural_logic:
        logic.bind(problem, ProceduralExpressionMode.Interpreted)

    idx_it_a: int = problem.uid2idx_vars[block.out_vars[1].uid]
    idx_cmd_a: int = problem.uid2idx_event_params[switch_cmd_a.uid]

    x_vec[idx_it_a] = -5.0
    for logic in block.procedural_logic:
        logic.update(5.05, x_vec, p_vec)
    assert p_vec[idx_cmd_a] == pytest.approx(1.0)

    x_vec[idx_it_a] = -4.0
    for logic in block.procedural_logic:
        logic.update(5.11, x_vec, p_vec)
    assert p_vec[idx_cmd_a] == pytest.approx(1.0)

    x_vec[idx_it_a] = 0.05
    for logic in block.procedural_logic:
        logic.update(5.12, x_vec, p_vec)
    assert p_vec[idx_cmd_a] == pytest.approx(0.0)

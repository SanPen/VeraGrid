# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Functional and equilibrium checks for OpenIPSL WEHGOV Turbine."""
from __future__ import annotations

import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.governors.wehgov_turbine import build_wehgov_turbine_template
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Var
from tests.RMS.test_native_turbine_governors import evaluate_controller, initialized_values


def test_wehgov_turbine_equilibrium() -> None:
    """WEHGOV Turbine initializes at zero state derivative and PMECH == PMECH0."""
    block: Block = build_wehgov_turbine_template(VarFactory()).block
    values: dict[int, float] = initialized_values(block)
    assert len(block.state_vars) == 1
    assert len(block.diff_vars) == 1
    assert len(block.algebraic_vars) == len(block.algebraic_eqs)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.state_eqs], 0.0, atol=1e-12)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.algebraic_eqs], 0.0, atol=1e-12)
    assert values[block.out_vars[0].uid] == pytest.approx(0.5)


def test_wehgov_turbine_gate_step_and_damping() -> None:
    """Gate step increases head/flow derivative while speed damping reduces PMECH."""
    tw: float = 0.4
    d_turb: float = 2.0
    block: Block = build_wehgov_turbine_template(VarFactory(), TW=tw, D_TURB=d_turb).block
    values: dict[int, float] = initialized_values(block)
    states: np.ndarray = np.asarray([values[v.uid] for v in block.state_vars], dtype=float)
    f0: float = float(states[0])
    # Gate_Position is in_vars[2]; double the gate opening so head = 0.25.
    sg: float = values[block.in_vars[2].uid]
    values[block.in_vars[2].uid] = 2.0 * sg
    # evaluate_controller sets in_vars[0] (PMECH0); set SPEED (in_vars[1]) explicitly.
    values[block.in_vars[1].uid] = 0.05
    deriv, pmech = evaluate_controller(block, values, states, 0.5)
    # q / q_gate = 0.5 -> head = 0.25 -> der(q) = (1 - 0.25) / TW.
    assert deriv[0] == pytest.approx((1.0 - 0.25) / tw)
    # PMECH = 0.5 * 0.25 - D_TURB * 0.05 * (2 * sG).
    expected_pmech: float = 0.5 * 0.25 - d_turb * 0.05 * (2.0 * sg)
    assert pmech == pytest.approx(expected_pmech)


def test_wehgov_turbine_source_initialization_above_last_power_point() -> None:
    """The source uses its second power segment above the sixth point.

    :return: None.
    """
    block: Block = build_wehgov_turbine_template(VarFactory()).block
    values: dict[int, float] = initialized_values(block)
    values[block.in_vars[0].uid] = .9
    flow: Var = block.state_vars[0]
    assert block.init_eqs[flow].eval_uid(values) == pytest.approx(.74)
    values[flow.uid] = .74
    flow_power: Var = next(variable for variable in block.algebraic_vars if variable.name.startswith('FlowPower_'))
    assert block.init_eqs[flow_power].eval_uid(values) == pytest.approx(.772)

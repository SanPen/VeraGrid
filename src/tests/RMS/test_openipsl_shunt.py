# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Unit tests for the OpenIPSL PSS/E fixed shunt RMS template."""
from __future__ import annotations

import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.voltage_compensators.shunt import build_shunt_template
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import BinOp, Var
from VeraGridEngine.enumerations import DeviceType, VarPowerFlowReferenceType
from tests.RMS.test_native_turbine_governors import initialized_values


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


def test_shunt_defaults_and_equilibrium() -> None:
    """Default build initializes cleanly at zero residual."""
    template: RmsModelTemplate = build_shunt_template(VarFactory())
    assert template.tpe == DeviceType.ShuntDevice
    block: Block = template.block
    values: dict[int, float] = initialized_values(block)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.algebraic_eqs], 0.0, atol=1e-12)


def test_shunt_admittance_power_consistency() -> None:
    """Injected currents match I_inj = -(G + jB) * V at an off-nominal phasor."""
    g_val: float = 0.05
    b_val: float = 0.25
    template: RmsModelTemplate = build_shunt_template(VarFactory(), G=g_val, B=b_val)
    block: Block = template.block
    values: dict[int, float] = initialized_values(block)
    vr_val: float = 0.96
    vi_val: float = -0.28
    values[block.external_mapping[VarPowerFlowReferenceType.Vr].uid] = vr_val
    values[block.external_mapping[VarPowerFlowReferenceType.Vi].uid] = vi_val
    _evaluate_algebraics(block, values)

    ir_val: float = values[block.external_mapping[VarPowerFlowReferenceType.Ir].uid]
    ii_val: float = values[block.external_mapping[VarPowerFlowReferenceType.Ii].uid]
    assert ir_val == pytest.approx(-g_val * vr_val + b_val * vi_val, abs=1e-12)
    assert ii_val == pytest.approx(-g_val * vi_val - b_val * vr_val, abs=1e-12)

    v_sq: float = vr_val ** 2 + vi_val ** 2
    p_inj: float = vr_val * ir_val + vi_val * ii_val
    q_inj: float = vi_val * ir_val - vr_val * ii_val
    assert p_inj == pytest.approx(-g_val * v_sq, abs=1e-12)
    assert q_inj == pytest.approx(b_val * v_sq, abs=1e-12)

# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Unit tests for the OpenIPSL PwCapacitorBank RMS template."""
from __future__ import annotations

import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.voltage_compensators.pw_capacitor_bank import build_pw_capacitor_bank_template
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


def test_pw_capacitor_bank_defaults_and_equilibrium() -> None:
    """Default build initializes at zero current with zero algebraic residual."""
    template: RmsModelTemplate = build_pw_capacitor_bank_template(VarFactory())
    assert template.tpe == DeviceType.ShuntDevice
    block: Block = template.block
    values: dict[int, float] = initialized_values(block)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.algebraic_eqs], 0.0, atol=1e-12)
    assert values[block.external_mapping[VarPowerFlowReferenceType.Ir].uid] == pytest.approx(0.0, abs=1e-12)
    assert values[block.external_mapping[VarPowerFlowReferenceType.Ii].uid] == pytest.approx(0.0, abs=1e-12)


def test_pw_capacitor_bank_terminal_relation() -> None:
    """Injected currents invert OpenIPSL V = (G - jB)/(G^2 + B^2) * I_dev."""
    g_val: float = 0.02
    b_val: float = 0.35
    template: RmsModelTemplate = build_pw_capacitor_bank_template(VarFactory(), nsteps=3, G=g_val, B=b_val)
    block: Block = template.block
    values: dict[int, float] = initialized_values(block)
    vr_val: float = 1.02
    vi_val: float = -0.15
    values[block.external_mapping[VarPowerFlowReferenceType.Vr].uid] = vr_val
    values[block.external_mapping[VarPowerFlowReferenceType.Vi].uid] = vi_val
    _evaluate_algebraics(block, values)

    ir_inj: float = values[block.external_mapping[VarPowerFlowReferenceType.Ir].uid]
    ii_inj: float = values[block.external_mapping[VarPowerFlowReferenceType.Ii].uid]
    ir_dev: float = -ir_inj
    ii_dev: float = -ii_inj
    denom: float = g_val ** 2 + b_val ** 2
    assert (ir_dev * g_val + ii_dev * b_val) / denom == pytest.approx(vr_val, abs=1e-12)
    assert (-ir_dev * b_val + ii_dev * g_val) / denom == pytest.approx(vi_val, abs=1e-12)

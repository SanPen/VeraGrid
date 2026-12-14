# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Functional checks for the OpenIPSL CapacitorBank_1Ph RMS template."""
from __future__ import annotations

import math
import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.three_phase.capacitor_bank_1ph import build_capacitor_bank_1ph_template
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import BinOp, Var
from VeraGridEngine.enumerations import DeviceType, VarPowerFlowReferenceType
from tests.RMS.test_native_turbine_governors import initialized_values


def test_capacitor_bank_1ph_defaults_and_equilibrium() -> None:
    """Default template builds as a shunt device and initializes at equilibrium.

    :return: None.
    """
    template: RmsModelTemplate = build_capacitor_bank_1ph_template(VarFactory())
    block: Block = template.block
    values: dict[int, float] = initialized_values(block)

    assert template.tpe == DeviceType.ShuntDevice
    assert VarPowerFlowReferenceType.Vr in block.external_mapping
    assert VarPowerFlowReferenceType.Vi in block.external_mapping
    assert VarPowerFlowReferenceType.Ir in block.external_mapping
    assert VarPowerFlowReferenceType.Ii in block.external_mapping
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.state_eqs], 0.0, atol=1e-12)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.algebraic_eqs], 0.0, atol=1e-12)


def test_capacitor_bank_1ph_reactive_power_and_voltage_scaling() -> None:
    """Injected current reproduces constant-susceptance reactive power and zero active power.

    :return: None.
    """
    s_b: float = 100e6
    q_a: float = 10e6
    v_mag: float = 1.1
    v_ang: float = 0.25
    template: RmsModelTemplate = build_capacitor_bank_1ph_template(
        VarFactory(), S_b=s_b, VA=v_mag, AngA=v_ang, Q_a=q_a
    )
    block: Block = template.block
    values: dict[int, float] = initialized_values(block)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.algebraic_eqs], 0.0, atol=1e-12)

    vr_var: Var = block.external_mapping[VarPowerFlowReferenceType.Vr]
    vi_var: Var = block.external_mapping[VarPowerFlowReferenceType.Vi]
    ir_var: Var = block.external_mapping[VarPowerFlowReferenceType.Ir]
    ii_var: Var = block.external_mapping[VarPowerFlowReferenceType.Ii]

    vr_val: float = values[vr_var.uid]
    vi_val: float = values[vi_var.uid]
    ir_val: float = values[ir_var.uid]
    ii_val: float = values[ii_var.uid]

    expected_qa: float = q_a / (s_b / 3.0)
    assert vr_val == pytest.approx(v_mag * math.cos(v_ang), rel=1e-12, abs=1e-12)
    assert vi_val == pytest.approx(v_mag * math.sin(v_ang), rel=1e-12, abs=1e-12)
    assert vr_val * ir_val + vi_val * ii_val == pytest.approx(0.0, abs=1e-12)
    assert vi_val * ir_val - vr_val * ii_val == pytest.approx(expected_qa * (v_mag ** 2), rel=1e-12)

    # Re-evaluate algebraic equations at a perturbed terminal voltage to verify V^2 scaling.
    perturbed: dict[int, float] = dict(values)
    perturbed[vr_var.uid] = 1.2
    perturbed[vi_var.uid] = 0.0
    for equation in block.algebraic_eqs:
        if isinstance(equation, BinOp) and equation.op == "-" and isinstance(equation.left, Var):
            perturbed[equation.left.uid] = equation.right.eval_uid(perturbed)
        else:
            pass
    np.testing.assert_allclose([eq.eval_uid(perturbed) for eq in block.algebraic_eqs], 0.0, atol=1e-12)
    q_perturbed: float = (
        perturbed[vi_var.uid] * perturbed[ir_var.uid] - perturbed[vr_var.uid] * perturbed[ii_var.uid]
    )
    assert q_perturbed == pytest.approx(expected_qa * (1.2 ** 2), rel=1e-12)

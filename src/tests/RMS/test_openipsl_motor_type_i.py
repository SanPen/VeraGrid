# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Tests for OpenIPSL PSAT MotorTypeI induction motor template."""
from __future__ import annotations

import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.induction_machines.motor_type_i import build_motor_type_i_template
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import BinOp, Var
from VeraGridEngine.enumerations import DeviceType, VarPowerFlowReferenceType
from tests.RMS.test_native_turbine_governors import initialized_values


def _eval_motor_step(
    block: Block,
    values: dict[int, float],
    states: np.ndarray,
    vm_val: float,
    va_val: float,
) -> tuple[np.ndarray, float, float]:
    """Evaluate algebraic variables and state derivatives at a given terminal voltage."""
    bindings: dict[int, float] = dict(values)
    bindings[block.in_vars[0].uid] = vm_val
    bindings[block.in_vars[1].uid] = va_val
    for variable, value in zip(block.state_vars, states):
        bindings[variable.uid] = float(value)
    for _ in range(len(block.algebraic_eqs) + 1):
        for equation in block.algebraic_eqs:
            assert isinstance(equation, BinOp) and equation.op == '-' and isinstance(equation.left, Var)
            bindings[equation.left.uid] = equation.right.eval_uid(bindings)
    derivatives: np.ndarray = np.asarray([equation.eval_uid(bindings) for equation in block.state_eqs])
    return derivatives, bindings[block.out_vars[0].uid], bindings[block.out_vars[1].uid]


def test_motor_type_i_build_and_equilibrium() -> None:
    """Default MotorTypeI builds as a LoadDevice and initializes at equilibrium."""
    template: RmsModelTemplate = build_motor_type_i_template(VarFactory())
    assert template.tpe == DeviceType.LoadDevice
    child: Block = template.block.children[0]
    assert len(child.state_vars) == 1
    assert len(child.state_eqs) == 1
    assert len(child.algebraic_vars) == len(child.algebraic_eqs)
    assert VarPowerFlowReferenceType.Vm in template.block.external_mapping
    assert VarPowerFlowReferenceType.Va in template.block.external_mapping
    assert VarPowerFlowReferenceType.P in template.block.external_mapping
    assert VarPowerFlowReferenceType.Q in template.block.external_mapping

    values: dict[int, float] = initialized_values(child)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in child.state_eqs], 0.0, atol=1e-10)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in child.algebraic_eqs], 0.0, atol=1e-10)


def test_motor_type_i_voltage_dip_behaviour() -> None:
    """Active/reactive power and slip derivative match the analytical circuit at Vm=0.9."""
    rs: float = 0.01
    xs: float = 0.15
    rr1: float = 0.05
    xr1: float = 0.15
    xm: float = 5.0
    hm: float = 3.0
    a: float = 0.5
    b: float = 0.1
    c: float = 0.05
    child: Block = build_motor_type_i_template(
        VarFactory(), rs=rs, xs=xs, rr1=rr1, xr1=xr1, xm=xm, hm=hm, a=a, b=b, c=c,
    ).block.children[0]
    values: dict[int, float] = initialized_values(child)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in child.state_eqs], 0.0, atol=1e-10)

    s0: float = values[child.state_vars[0].uid]
    states: np.ndarray = np.asarray([s0])
    vm_val: float = 0.9
    va_val: float = 0.2
    derivatives, p_val, q_val = _eval_motor_step(child, values, states, vm_val, va_val)

    re_val: float = rs + rr1 / s0
    xe: float = xs + xr1
    z2: float = re_val * re_val + xe * xe
    expected_p: float = vm_val * vm_val * re_val / z2
    expected_q: float = vm_val * vm_val * (1.0 / xm + xe / z2)
    tm_val: float = (a + b + c) + (-b - 2.0 * c) * s0 + c * s0 * s0
    expected_ds: float = (tm_val - expected_p) / (2.0 * hm)

    assert p_val == pytest.approx(expected_p, rel=1e-10)
    assert q_val == pytest.approx(expected_q, rel=1e-10)
    assert derivatives[0] == pytest.approx(expected_ds, rel=1e-10)

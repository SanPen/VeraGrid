# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Tests for OpenIPSL PSAT MotorTypeV double-cage induction motor template."""
from __future__ import annotations

import math
import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.induction_machines.motor_type_v import build_motor_type_v_template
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


def test_motor_type_v_build_and_equilibrium() -> None:
    """Default MotorTypeV builds as a LoadDevice and initializes at equilibrium."""
    template: RmsModelTemplate = build_motor_type_v_template(VarFactory())
    assert template.tpe == DeviceType.LoadDevice
    child: Block = template.block.children[0]
    assert len(child.state_vars) == 5
    assert len(child.state_eqs) == 5
    assert len(child.algebraic_vars) == len(child.algebraic_eqs)
    assert VarPowerFlowReferenceType.Vm in template.block.external_mapping
    assert VarPowerFlowReferenceType.Va in template.block.external_mapping
    assert VarPowerFlowReferenceType.P in template.block.external_mapping
    assert VarPowerFlowReferenceType.Q in template.block.external_mapping

    values: dict[int, float] = initialized_values(child)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in child.state_eqs], 0.0, atol=1e-10)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in child.algebraic_eqs], 0.0, atol=1e-10)


def test_motor_type_v_voltage_dip_behaviour() -> None:
    """Power and state derivatives match OpenIPSL MotorTypeV equations at Vm=0.85."""
    rs: float = 0.01
    xs: float = 0.15
    rr1: float = 0.05
    xr1: float = 0.15
    rr2: float = 0.001
    xr2: float = 0.04
    xm: float = 5.0
    hm: float = 3.0
    a: float = 0.13
    b: float = 0.02
    c: float = 0.024
    fn: float = 50.0
    child: Block = build_motor_type_v_template(
        VarFactory(), rs=rs, xs=xs, rr1=rr1, xr1=xr1, rr2=rr2, xr2=xr2,
        xm=xm, hm=hm, a=a, b=b, c=c, fn=fn,
    ).block.children[0]
    values: dict[int, float] = initialized_values(child)
    states: np.ndarray = np.asarray([values[v.uid] for v in child.state_vars])
    s0, e1r0, e1m0, e2r0, e2m0 = [float(x) for x in states]

    vm_val: float = 0.85
    va_val: float = -0.1
    derivatives, p_val, q_val = _eval_motor_step(child, values, states, vm_val, va_val)

    omegab: float = 2.0 * math.pi * fn
    x0: float = xs + xm
    x1: float = xs + xr1 * xm / (xr1 + xm)
    t10: float = (xr1 + xm) / (omegab * rr1)
    x2: float = xs + xr1 * xm * xr2 / (xr1 * xr2 + xr1 * xm + xr2 * xm)
    t20: float = (xr2 + xr1 * xm / (xr1 + xm)) / (omegab * rr2)
    a05: float = rs * rs + x2 * x2
    a15: float = rs / a05
    a25: float = x2 / a05
    a35: float = x0 - x1
    a45: float = x1 - x2

    v_re: float = vm_val * math.cos(va_val)
    v_im: float = vm_val * math.sin(va_val)
    i_r: float = a15 * (-v_im - e2r0) + a25 * (v_re - e2m0)
    i_m: float = -a25 * (-v_im - e2r0) + a15 * (v_re - e2m0)
    expected_p: float = v_re * i_m - v_im * i_r
    expected_q: float = v_re * i_r + v_im * i_m
    te_val: float = e2r0 * i_r + e2m0 * i_m
    tm_val: float = (a + b + c) + (-b - 2.0 * c) * s0 + c * s0 * s0

    expected_ds: float = (tm_val - te_val) / (2.0 * hm)
    expected_de1r: float = omegab * s0 * e1m0 - (e1r0 + a35 * i_m) / t10
    expected_de1m: float = -omegab * s0 * e1r0 - (e1m0 - a35 * i_r) / t10
    expected_de2r: float = -omegab * s0 * (e1m0 - e2m0) + expected_de1r + (e1r0 - e2r0 - a45 * i_m) / t20
    expected_de2m: float = omegab * s0 * (e1r0 - e2r0) + expected_de1m + (e1m0 - e2m0 + a45 * i_r) / t20

    assert p_val == pytest.approx(expected_p, rel=1e-10)
    assert q_val == pytest.approx(expected_q, rel=1e-10)
    np.testing.assert_allclose(
        derivatives,
        [expected_ds, expected_de1r, expected_de1m, expected_de2r, expected_de2m],
        atol=1e-10,
    )

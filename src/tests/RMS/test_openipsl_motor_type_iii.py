# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Tests for OpenIPSL PSAT MotorTypeIII induction motor template."""
from __future__ import annotations

import math
import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.induction_machines.motor_type_iii import build_motor_type_iii_template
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


def test_motor_type_iii_build_and_equilibrium() -> None:
    """Default MotorTypeIII builds as a LoadDevice and initializes at equilibrium."""
    template: RmsModelTemplate = build_motor_type_iii_template(VarFactory())
    assert template.tpe == DeviceType.LoadDevice
    child: Block = template.block.children[0]
    assert len(child.state_vars) == 3
    assert len(child.state_eqs) == 3
    assert len(child.algebraic_vars) == len(child.algebraic_eqs)
    assert VarPowerFlowReferenceType.Vm in template.block.external_mapping
    assert VarPowerFlowReferenceType.Va in template.block.external_mapping
    assert VarPowerFlowReferenceType.P in template.block.external_mapping
    assert VarPowerFlowReferenceType.Q in template.block.external_mapping

    values: dict[int, float] = initialized_values(child)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in child.state_eqs], 0.0, atol=1e-10)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in child.algebraic_eqs], 0.0, atol=1e-10)


def test_motor_type_iii_voltage_dip_behaviour() -> None:
    """Power and state derivatives match OpenIPSL MotorTypeIII equations at Vm=0.85."""
    rs: float = 0.01
    xs: float = 0.15
    rr1: float = 0.05
    xr1: float = 0.15
    xm: float = 5.0
    hm: float = 3.0
    a: float = 0.25
    fn: float = 50.0
    child: Block = build_motor_type_iii_template(
        VarFactory(), rs=rs, xs=xs, rr1=rr1, xr1=xr1, xm=xm, hm=hm, a=a, fn=fn,
    ).block.children[0]
    values: dict[int, float] = initialized_values(child)
    states: np.ndarray = np.asarray([values[v.uid] for v in child.state_vars])
    s0, epr0, epm0 = float(states[0]), float(states[1]), float(states[2])

    vm_val: float = 0.85
    va_val: float = 0.15
    derivatives, p_val, q_val = _eval_motor_step(child, values, states, vm_val, va_val)

    omegab: float = 2.0 * math.pi * fn
    x0: float = xs + xm
    xp: float = xs + xr1 * xm / (xr1 + xm)
    tp0: float = (xr1 + xm) / (omegab * rr1)
    a03: float = rs * rs + xp * xp
    a13: float = rs / a03
    a23: float = xp / a03

    v_re: float = vm_val * math.cos(va_val)
    v_im: float = vm_val * math.sin(va_val)
    i_m: float = -a23 * (-v_im - epr0) + a13 * (v_re - epm0)
    i_r: float = a13 * (-v_im - epr0) + a23 * (v_re - epm0)
    expected_p: float = v_re * i_m - v_im * i_r
    expected_q: float = v_re * i_r + v_im * i_m
    te_val: float = epr0 * i_r + epm0 * i_m
    expected_ds: float = (a - te_val) / (2.0 * hm)
    expected_depr: float = omegab * s0 * epm0 - (epr0 + (x0 - xp) * i_m) / tp0
    expected_depm: float = -omegab * s0 * epr0 - (epm0 - (x0 - xp) * i_r) / tp0

    assert p_val == pytest.approx(expected_p, rel=1e-10)
    assert q_val == pytest.approx(expected_q, rel=1e-10)
    np.testing.assert_allclose(derivatives, [expected_ds, expected_depr, expected_depm], atol=1e-10)

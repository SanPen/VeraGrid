# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Tests for OpenIPSL PSAT Order5_Type1 synchronous machine template."""
from __future__ import annotations

import math
import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.synchronous_machines.order5_type1 import build_order5_type1_template
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import BinOp, Var
from VeraGridEngine.enumerations import DeviceType, VarPowerFlowReferenceType
from tests.RMS.test_native_turbine_governors import initialized_values


def _eval_sync_step(
    block: Block,
    values: dict[int, float],
    states: np.ndarray,
    vm_val: float,
    va_val: float,
    pm_val: float,
    vf_val: float,
) -> tuple[np.ndarray, float, float]:
    """Evaluate algebraic variables and state derivatives at given inputs and states.

    :param block: Machine symbolic block.
    :param values: Initialized variable bindings keyed by variable UID.
    :param states: State vector ``[delta, w, e1q, e1d, e2d]``.
    :param vm_val: Terminal voltage magnitude in pu.
    :param va_val: Terminal voltage angle in rad.
    :param pm_val: Mechanical power input in pu (system base).
    :param vf_val: Field voltage input in pu (system base).
    :return: Tuple of ``(state_derivatives, P, Q)``.
    """
    bindings: dict[int, float] = dict(values)
    bindings[block.in_vars[0].uid] = vm_val
    bindings[block.in_vars[1].uid] = va_val
    bindings[block.in_vars[2].uid] = pm_val
    bindings[block.in_vars[3].uid] = vf_val
    for variable, value in zip(block.state_vars, states):
        bindings[variable.uid] = float(value)
    for _ in range(len(block.algebraic_eqs) + 1):
        for equation in block.algebraic_eqs:
            assert isinstance(equation, BinOp) and equation.op == '-' and isinstance(equation.left, Var)
            bindings[equation.left.uid] = equation.right.eval_uid(bindings)
    derivatives: np.ndarray = np.asarray([equation.eval_uid(bindings) for equation in block.state_eqs])
    return derivatives, bindings[block.out_vars[0].uid], bindings[block.out_vars[1].uid]


@pytest.mark.parametrize('sn,vn', ((100e6, 400e3), (50e6, 20e3)))
def test_order5_type1_build_and_equilibrium(sn: float, vn: float) -> None:
    """Order5_Type1 builds as GeneratorDevice and initializes at exact equilibrium across bases.

    :param sn: Machine apparent power rating in VA.
    :param vn: Machine rated voltage in V.
    :return: None.
    """
    template: RmsModelTemplate = build_order5_type1_template(
        VarFactory(), sn=sn, vn=vn, ra=0.005, x1d=0.25, d=1.5,
    )
    assert template.tpe == DeviceType.GeneratorDevice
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
    assert values[child.out_vars[0].uid] == pytest.approx(0.8, abs=1e-10)
    assert values[child.out_vars[1].uid] == pytest.approx(0.2, abs=1e-10)


def test_order5_type1_equations() -> None:
    """Order5_Type1 reproduces analytical stator currents, power and flux/swing derivatives.

    :return: None.
    """
    ra: float = 0.01
    x1d: float = 0.3
    xd: float = 1.9
    xq: float = 1.7
    x1q: float = 0.5
    t1d0: float = 8.0
    t1q0: float = 0.8
    t2q0: float = 0.02
    m: float = 6.0
    d: float = 2.0
    fn: float = 50.0
    child: Block = build_order5_type1_template(
        VarFactory(), ra=ra, x1d=x1d, xd=xd, xq=xq, x1q=x1q,
        t1d0=t1d0, t1q0=t1q0, t2q0=t2q0, m=m, d=d, fn=fn,
    ).block.children[0]
    values: dict[int, float] = initialized_values(child)

    delta: float = 0.45
    w: float = 1.005
    e1q: float = 1.05
    e1d: float = 0.35
    e2d: float = 0.42
    vm_val: float = 0.95
    va_val: float = 0.05
    pm_val: float = 0.9
    vf_val: float = 1.8
    derivatives, p_val, q_val = _eval_sync_step(
        child, values, np.asarray([delta, w, e1q, e1d, e2d]), vm_val, va_val, pm_val, vf_val,
    )

    vd: float = vm_val * math.sin(delta - va_val)
    vq: float = vm_val * math.cos(delta - va_val)
    denom: float = ra * ra + x1d * x1d
    id_val: float = (ra * (e2d - vd) + x1d * (e1q - vq)) / denom
    iq_val: float = (ra * (e1q - vq) - x1d * (e2d - vd)) / denom
    pe_val: float = (vq + ra * iq_val) * iq_val + (vd + ra * id_val) * id_val
    q_coupling: float = (t2q0 / t1q0) * (x1d / x1q) * (xq - x1q)
    expected_p: float = vd * id_val + vq * iq_val
    expected_q: float = vq * id_val - vd * iq_val
    expected_ddelta: float = 2.0 * math.pi * fn * (w - 1.0)
    expected_dw: float = (pm_val - pe_val - d * (w - 1.0)) / m
    expected_de1q: float = (-e1q - (xd - x1d) * id_val + vf_val) / t1d0
    expected_de1d: float = (-e1d + (xq - x1q - q_coupling) * iq_val) / t1q0
    expected_de2d: float = (-e2d + e1d + (x1q - x1d + q_coupling) * iq_val) / t2q0

    assert p_val == pytest.approx(expected_p, rel=1e-10)
    assert q_val == pytest.approx(expected_q, rel=1e-10)
    np.testing.assert_allclose(
        derivatives, [expected_ddelta, expected_dw, expected_de1q, expected_de1d, expected_de2d], atol=1e-10,
    )

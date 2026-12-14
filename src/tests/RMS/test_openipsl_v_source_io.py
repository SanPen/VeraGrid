# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Tests for the OpenIPSL VSourceIO RMS template."""
from __future__ import annotations

import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.common.v_source_io import build_v_source_io_template
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Expr, Var
from VeraGridEngine.enumerations import DeviceType, VarPowerFlowReferenceType


def _resolve_v_source_io_equilibrium(
    block: Block,
    vm_val: float,
    va_val: float,
    p_val: float,
    q_val: float,
) -> dict[int, float]:
    """Resolve VSourceIO initialization values from a bus power-flow operating point.

    :param block: VSourceIO symbolic DAE block.
    :param vm_val: Bus voltage magnitude in p.u.
    :param va_val: Bus voltage angle in rad.
    :param p_val: Injected active power in p.u.
    :param q_val: Injected reactive power in p.u.
    :return: Variable bindings indexed by UID.
    """
    vm_var: Var = block.external_mapping[VarPowerFlowReferenceType.Vm]
    va_var: Var = block.external_mapping[VarPowerFlowReferenceType.Va]
    p_var: Var = block.external_mapping[VarPowerFlowReferenceType.P]
    q_var: Var = block.external_mapping[VarPowerFlowReferenceType.Q]
    ir_var: Var = block.external_mapping[VarPowerFlowReferenceType.Ir]
    ii_var: Var = block.external_mapping[VarPowerFlowReferenceType.Ii]

    vr: float = vm_val * float(np.cos(va_val))
    vi: float = vm_val * float(np.sin(va_val))
    v2: float = vr * vr + vi * vi
    ir_val: float = (p_val * vr + q_val * vi) / v2
    ii_val: float = (p_val * vi - q_val * vr) / v2

    values: dict[int, float] = dict((
        (vm_var.uid, vm_val),
        (va_var.uid, va_val),
        (p_var.uid, p_val),
        (q_var.uid, q_val),
        (ir_var.uid, ir_val),
        (ii_var.uid, ii_val),
    ))
    expressions: dict[Var, Expr] = dict(block.parameters)
    expressions.update(block.event_dict)
    expressions.update(block.init_eqs)
    for _iteration in range(len(expressions) + 1):
        for variable, expression in expressions.items():
            if variable.uid not in values and all(item.uid in values for item in expression.get_vars()):
                values[variable.uid] = expression.eval_uid(values)
            else:
                pass
    assert all(variable.uid in values for variable in expressions)
    return values


@pytest.mark.parametrize("use_deviation", (True, False))
def test_v_source_io_equilibrium_and_input_response(use_deviation: bool) -> None:
    """VSourceIO initializes at equilibrium and responds to PolarToRectangular inputs."""
    r_a: float = 0.01
    x_d: float = 0.25
    template: RmsModelTemplate = build_v_source_io_template(
        VarFactory(),
        S_b=100e6,
        M_b=100e6,
        R_a=r_a,
        X_d=x_d,
        useEphasorInternalAsInput=use_deviation,
    )
    assert template.tpe == DeviceType.GeneratorDevice
    block: Block = template.block
    assert len(block.algebraic_vars) == len(block.algebraic_eqs)
    assert len(block.state_vars) == 0

    vm_val: float = 1.0
    va_val: float = 0.05
    values: dict[int, float] = _resolve_v_source_io_equilibrium(block, vm_val, va_val, 0.5, 0.1)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.algebraic_eqs], 0.0, atol=1e-12)

    u_mag_var: Var = block.in_vars[2]
    u_ang_var: Var = block.in_vars[3]
    if use_deviation:
        assert values[u_mag_var.uid] == pytest.approx(0.0)
        assert values[u_ang_var.uid] == pytest.approx(0.0)
    else:
        assert values[u_mag_var.uid] == pytest.approx(values[block.out_vars[6].uid])
        assert values[u_ang_var.uid] == pytest.approx(values[block.out_vars[7].uid])

    # Apply a step on (uDEmag, uDEang) and verify the resulting injected current.
    u_mag_step: float = 0.05 if use_deviation else 1.1
    u_ang_step: float = 0.2 if use_deviation else 0.3
    test_vals: dict[int, float] = dict(values)
    test_vals[u_mag_var.uid] = u_mag_step
    test_vals[u_ang_var.uid] = u_ang_step

    emag0: float = values[block.out_vars[6].uid]
    eang0: float = values[block.out_vars[7].uid]
    er0: float = emag0 * float(np.cos(eang0))
    ei0: float = emag0 * float(np.sin(eang0))
    if use_deviation:
        er_target: float = er0 + u_mag_step * float(np.cos(u_ang_step))
        ei_target: float = ei0 + u_mag_step * float(np.sin(u_ang_step))
    else:
        er_target = u_mag_step * float(np.cos(u_ang_step))
        ei_target = u_mag_step * float(np.sin(u_ang_step))

    v_term: complex = vm_val * np.exp(1j * va_val)
    i_expected: complex = (complex(er_target, ei_target) - v_term) / complex(r_a, x_d)
    p_expected: float = float(np.real(v_term * np.conj(i_expected)))
    q_expected: float = float(np.imag(v_term * np.conj(i_expected)))

    test_vals[block.external_mapping[VarPowerFlowReferenceType.Ir].uid] = float(np.real(i_expected))
    test_vals[block.external_mapping[VarPowerFlowReferenceType.Ii].uid] = float(np.imag(i_expected))
    test_vals[block.external_mapping[VarPowerFlowReferenceType.P].uid] = p_expected
    test_vals[block.external_mapping[VarPowerFlowReferenceType.Q].uid] = q_expected
    test_vals[block.out_vars[4].uid] = abs(complex(er_target, ei_target))
    test_vals[block.out_vars[5].uid] = float(np.angle(complex(er_target, ei_target)))

    np.testing.assert_allclose([eq.eval_uid(test_vals) for eq in block.algebraic_eqs], 0.0, atol=1e-12)

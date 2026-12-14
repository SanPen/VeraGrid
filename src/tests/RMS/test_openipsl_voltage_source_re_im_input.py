# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Tests for the OpenIPSL VoltageSourceReImInput RMS template."""
from __future__ import annotations

import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.common.voltage_source_re_im_input import build_voltage_source_re_im_input_template
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Expr, Var
from VeraGridEngine.enumerations import DeviceType, VarPowerFlowReferenceType


def test_voltage_source_re_im_input_equilibrium_and_phasor() -> None:
    """VoltageSourceReImInput enforces terminal voltage (vRe, vIm) and power balance."""
    template: RmsModelTemplate = build_voltage_source_re_im_input_template(VarFactory(), S_b=100e6)
    assert template.tpe == DeviceType.GeneratorDevice
    block: Block = template.block
    assert len(block.algebraic_vars) == len(block.algebraic_eqs)
    assert len(block.state_vars) == 0

    vm_var: Var = block.external_mapping[VarPowerFlowReferenceType.Vm]
    va_var: Var = block.external_mapping[VarPowerFlowReferenceType.Va]
    p_var: Var = block.external_mapping[VarPowerFlowReferenceType.P]
    q_var: Var = block.external_mapping[VarPowerFlowReferenceType.Q]
    ir_var: Var = block.external_mapping[VarPowerFlowReferenceType.Ir]
    ii_var: Var = block.external_mapping[VarPowerFlowReferenceType.Ii]

    # Equilibrium at nominal flat voltage with zero current.
    values: dict[int, float] = dict((
        (vm_var.uid, 1.0),
        (va_var.uid, 0.0),
        (p_var.uid, 0.0),
        (q_var.uid, 0.0),
        (ir_var.uid, 0.0),
        (ii_var.uid, 0.0),
    ))
    expressions: dict[Var, Expr] = dict(block.parameters)
    expressions.update(block.init_eqs)
    for _iteration in range(len(expressions) + 1):
        for variable, expression in expressions.items():
            if variable.uid not in values and all(item.uid in values for item in expression.get_vars()):
                values[variable.uid] = expression.eval_uid(values)
            else:
                pass
    assert all(variable.uid in values for variable in expressions)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.algebraic_eqs], 0.0, atol=1e-12)

    # Non-nominal voltage phasor input (vRe, vIm) and injected current (Ir, Ii).
    vm_val: float = 1.02
    va_val: float = 0.15
    v_re_val: float = vm_val * float(np.cos(va_val))
    v_im_val: float = vm_val * float(np.sin(va_val))
    ir_val: float = 0.6
    ii_val: float = -0.2
    v_term: complex = complex(v_re_val, v_im_val)
    s_expected: complex = v_term * np.conj(complex(ir_val, ii_val))

    test_vals: dict[int, float] = dict(values)
    test_vals[vm_var.uid] = vm_val
    test_vals[va_var.uid] = va_val
    test_vals[block.in_vars[2].uid] = v_re_val
    test_vals[block.in_vars[3].uid] = v_im_val
    test_vals[ir_var.uid] = ir_val
    test_vals[ii_var.uid] = ii_val
    test_vals[p_var.uid] = float(np.real(s_expected))
    test_vals[q_var.uid] = float(np.imag(s_expected))
    test_vals[block.out_vars[4].uid] = vm_val
    test_vals[block.out_vars[5].uid] = va_val

    np.testing.assert_allclose([eq.eval_uid(test_vals) for eq in block.algebraic_eqs], 0.0, atol=1e-12)
    assert test_vals[block.out_vars[4].uid] == pytest.approx(vm_val)
    assert test_vals[block.out_vars[5].uid] == pytest.approx(va_val)

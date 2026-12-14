# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Functional checks for the OpenIPSL PwFault RMS template."""
from __future__ import annotations

import numpy as np

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.buses.pw_fault import build_pw_fault_template
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Var
from VeraGridEngine.enumerations import DeviceType, VarPowerFlowReferenceType


def _base_bindings(block: Block, time_val: float, vm_val: float, va_val: float) -> dict[int, float]:
    """Build parameter, voltage, and time bindings for fault evaluation.

    :param block: PwFault symbolic block.
    :param time_val: Simulation time in seconds.
    :param vm_val: Bus voltage magnitude in pu.
    :param va_val: Bus voltage angle in rad.
    :return: Bindings dictionary keyed by variable UID.
    """
    bindings: dict[int, float] = dict()
    for var, expr in block.event_dict.items():
        bindings[var.uid] = expr.eval_uid(bindings)
    mapping: dict[VarPowerFlowReferenceType, Var] = block.external_mapping
    bindings[mapping[VarPowerFlowReferenceType.Vm].uid] = vm_val
    bindings[mapping[VarPowerFlowReferenceType.Va].uid] = va_val
    for eq in block.algebraic_eqs + block.state_eqs:
        for var in eq.get_vars():
            if var.name == "glob_time":
                bindings[var.uid] = time_val
            else:
                pass
    return bindings


def test_pw_fault_default_equilibrium() -> None:
    """Default bolted PwFault initializes with zero power injection at t = 0."""
    template: RmsModelTemplate = build_pw_fault_template(VarFactory())
    block: Block = template.block
    assert template.tpe == DeviceType.ShuntDevice
    mapping: dict[VarPowerFlowReferenceType, Var] = block.external_mapping
    bindings: dict[int, float] = _base_bindings(block, time_val=0.0, vm_val=1.0, va_val=0.0)
    bindings[mapping[VarPowerFlowReferenceType.P].uid] = 0.0
    bindings[mapping[VarPowerFlowReferenceType.Q].uid] = 0.0
    residuals: np.ndarray = np.asarray([eq.eval_uid(bindings) for eq in block.algebraic_eqs], dtype=float)
    np.testing.assert_allclose(residuals, 0.0, atol=1e-12)


def test_pw_fault_impedance_interval() -> None:
    """Impedance fault consumes Vm^2 / (R - jX) only during (t1, t2]."""
    r_val: float = 0.1
    x_val: float = 0.2
    vm_val: float = 0.8
    template: RmsModelTemplate = build_pw_fault_template(
        VarFactory(), R=r_val, X=x_val, t1=1.0, t2=1.5
    )
    block: Block = template.block
    mapping: dict[VarPowerFlowReferenceType, Var] = block.external_mapping

    # Pre-fault (t = 0.5 s): zero injection.
    b_pre: dict[int, float] = _base_bindings(block, time_val=0.5, vm_val=vm_val, va_val=0.1)
    b_pre[mapping[VarPowerFlowReferenceType.P].uid] = 0.0
    b_pre[mapping[VarPowerFlowReferenceType.Q].uid] = 0.0
    np.testing.assert_allclose([eq.eval_uid(b_pre) for eq in block.algebraic_eqs], 0.0, atol=1e-12)

    # During fault (t = 1.2 s): P = -Vm^2 * R/(R^2+X^2), Q = -Vm^2 * X/(R^2+X^2).
    z_sq: float = r_val * r_val + x_val * x_val
    p_expected: float = -(vm_val ** 2) * r_val / z_sq
    q_expected: float = -(vm_val ** 2) * x_val / z_sq
    b_fault: dict[int, float] = _base_bindings(block, time_val=1.2, vm_val=vm_val, va_val=0.1)
    b_fault[mapping[VarPowerFlowReferenceType.P].uid] = p_expected
    b_fault[mapping[VarPowerFlowReferenceType.Q].uid] = q_expected
    np.testing.assert_allclose([eq.eval_uid(b_fault) for eq in block.algebraic_eqs], 0.0, atol=1e-12)

    # Post-fault (t = 2.0 s): zero injection.
    b_post: dict[int, float] = _base_bindings(block, time_val=2.0, vm_val=vm_val, va_val=0.1)
    b_post[mapping[VarPowerFlowReferenceType.P].uid] = 0.0
    b_post[mapping[VarPowerFlowReferenceType.Q].uid] = 0.0
    np.testing.assert_allclose([eq.eval_uid(b_post) for eq in block.algebraic_eqs], 0.0, atol=1e-12)


def test_pw_fault_bolted_clamps_voltage() -> None:
    """Bolted fault (R=0, X=0) clamps bus voltage to (1e-10, 0) while active."""
    template: RmsModelTemplate = build_pw_fault_template(
        VarFactory(), R=0.0, X=0.0, t1=1.0, t2=1.5
    )
    block: Block = template.block
    mapping: dict[VarPowerFlowReferenceType, Var] = block.external_mapping

    b_fault: dict[int, float] = _base_bindings(block, time_val=1.2, vm_val=1.0e-10, va_val=0.0)
    b_fault[mapping[VarPowerFlowReferenceType.P].uid] = -5.0
    b_fault[mapping[VarPowerFlowReferenceType.Q].uid] = -10.0
    np.testing.assert_allclose([eq.eval_uid(b_fault) for eq in block.algebraic_eqs], 0.0, atol=1e-12)

# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Functional checks for the OpenIPSL PwFaultSmooth RMS template."""
from __future__ import annotations

import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.buses.pw_fault_smooth import build_pw_fault_smooth_template
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Var
from VeraGridEngine.enumerations import DeviceType, VarPowerFlowReferenceType


def _base_bindings(block: Block, time_val: float, k_val: float, vm_val: float) -> dict[int, float]:
    """Build parameter, state, voltage, and time bindings for PwFaultSmooth.

    :param block: PwFaultSmooth symbolic block.
    :param time_val: Simulation time in seconds.
    :param k_val: Connected fault admittance fraction state.
    :param vm_val: Bus voltage magnitude in pu.
    :return: Bindings dictionary keyed by variable UID.
    """
    bindings: dict[int, float] = dict()
    for var, expr in block.event_dict.items():
        bindings[var.uid] = expr.eval_uid(bindings)
    mapping: dict[VarPowerFlowReferenceType, Var] = block.external_mapping
    bindings[mapping[VarPowerFlowReferenceType.Vm].uid] = vm_val
    bindings[mapping[VarPowerFlowReferenceType.Va].uid] = 0.0
    bindings[block.state_vars[0].uid] = k_val
    for eq in block.algebraic_eqs + block.state_eqs:
        for var in eq.get_vars():
            if var.name == "glob_time":
                bindings[var.uid] = time_val
            else:
                pass
    return bindings


def test_pw_fault_smooth_default_equilibrium() -> None:
    """Default PwFaultSmooth starts at k=0 with zero state derivative and power."""
    template: RmsModelTemplate = build_pw_fault_smooth_template(VarFactory())
    block: Block = template.block
    assert template.tpe == DeviceType.ShuntDevice
    assert len(block.state_vars) == 1
    assert len(block.procedural_logic) == 1

    mapping: dict[VarPowerFlowReferenceType, Var] = block.external_mapping
    bindings: dict[int, float] = _base_bindings(block, time_val=0.0, k_val=0.0, vm_val=1.0)
    bindings[mapping[VarPowerFlowReferenceType.P].uid] = 0.0
    bindings[mapping[VarPowerFlowReferenceType.Q].uid] = 0.0

    state_res: np.ndarray = np.asarray([eq.eval_uid(bindings) for eq in block.state_eqs], dtype=float)
    alg_res: np.ndarray = np.asarray([eq.eval_uid(bindings) for eq in block.algebraic_eqs], dtype=float)
    np.testing.assert_allclose(state_res, 0.0, atol=1e-12)
    np.testing.assert_allclose(alg_res, 0.0, atol=1e-12)


def test_pw_fault_smooth_decay_and_admittance() -> None:
    """State derivative is zero before t2 and -k/Tc after t2, scaling P/Q by k."""
    r_val: float = 0.01
    x_val: float = 0.1
    tc_val: float = 0.02
    vm_val: float = 0.75
    template: RmsModelTemplate = build_pw_fault_smooth_template(
        VarFactory(), R=r_val, X=x_val, t1=1.0, t2=1.5, Tc=tc_val
    )
    block: Block = template.block
    mapping: dict[VarPowerFlowReferenceType, Var] = block.external_mapping

    # During fault (t = 1.2 < t2): k = 1, der(k) = 0.
    b_on: dict[int, float] = _base_bindings(block, time_val=1.2, k_val=1.0, vm_val=vm_val)
    z_sq: float = r_val * r_val + x_val * x_val
    b_on[mapping[VarPowerFlowReferenceType.P].uid] = -(vm_val ** 2) * r_val / z_sq
    b_on[mapping[VarPowerFlowReferenceType.Q].uid] = -(vm_val ** 2) * x_val / z_sq
    assert block.state_eqs[0].eval_uid(b_on) == pytest.approx(0.0, abs=1e-12)
    np.testing.assert_allclose([eq.eval_uid(b_on) for eq in block.algebraic_eqs], 0.0, atol=1e-12)

    # Clearing (t = 1.6 > t2): k = 0.4, der(k) = -0.4 / Tc.
    k_clear: float = 0.4
    b_clear: dict[int, float] = _base_bindings(block, time_val=1.6, k_val=k_clear, vm_val=vm_val)
    b_clear[mapping[VarPowerFlowReferenceType.P].uid] = -k_clear * (vm_val ** 2) * r_val / z_sq
    b_clear[mapping[VarPowerFlowReferenceType.Q].uid] = -k_clear * (vm_val ** 2) * x_val / z_sq
    assert block.state_eqs[0].eval_uid(b_clear) == pytest.approx(-k_clear / tc_val, rel=1e-12)
    np.testing.assert_allclose([eq.eval_uid(b_clear) for eq in block.algebraic_eqs], 0.0, atol=1e-12)

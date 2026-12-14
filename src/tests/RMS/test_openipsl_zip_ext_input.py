# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Functional and equilibrium tests for OpenIPSL ZIP_ExtInput load."""
from __future__ import annotations

import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.load_characteristics.zip_ext_input import (
    build_zip_ext_input_template,
)
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.enumerations import DeviceType, VarPowerFlowReferenceType
from tests.RMS.test_native_turbine_governors import (
    evaluate_controller,
    initialized_values,
)


def test_zip_ext_input_equilibrium_and_ports() -> None:
    """Default ZIP_ExtInput load initializes at equilibrium with LoadDevice ports and input u."""
    template = build_zip_ext_input_template(VarFactory(), P_0=55e6, Q_0=18e6, S_b=100e6)
    block: Block = template.block
    values: dict[int, float] = initialized_values(block)

    assert template.tpe == DeviceType.LoadDevice
    assert VarPowerFlowReferenceType.Vm in block.external_mapping
    assert VarPowerFlowReferenceType.Va in block.external_mapping
    assert VarPowerFlowReferenceType.P in block.external_mapping
    assert VarPowerFlowReferenceType.Q in block.external_mapping
    assert len(block.in_vars) == 3

    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.algebraic_eqs], 0.0, atol=1e-12)
    assert values[block.out_vars[0].uid] == pytest.approx(0.55)
    assert values[block.out_vars[1].uid] == pytest.approx(0.18)


def test_zip_ext_input_modulation_and_voltage_response() -> None:
    """External input u adds directly to active power P while leaving Q unchanged."""
    v0: float = 1.0
    pz: float = 0.4
    pi: float = 0.3
    qz: float = 0.2
    qi: float = 0.5
    p0: float = 60e6
    q0: float = 24e6
    s_b: float = 100e6

    block: Block = build_zip_ext_input_template(
        VarFactory(),
        Pz=pz,
        Pi=pi,
        Qz=qz,
        Qi=qi,
        P_0=p0,
        Q_0=q0,
        v_0=v0,
        S_b=s_b,
    ).block
    values: dict[int, float] = initialized_values(block)

    # With u = 0, voltage change scales P and Q according to ZIP.
    vm_val: float = 0.9
    _, p_no_u = evaluate_controller(block, values, np.zeros(0), vm_val)
    assert p_no_u == pytest.approx((p0 / s_b) * (pz * 0.81 + pi * 0.9 + (1.0 - pz - pi)))

    # With u = 0.12 pu at nominal voltage, P increases by 0.12 pu and Q stays at Q_0 / S_b.
    values_u: dict[int, float] = dict(values)
    u_var = block.in_vars[2]
    values_u[u_var.uid] = 0.12
    _, p_with_u = evaluate_controller(block, values_u, np.zeros(0), 1.0)
    assert p_with_u == pytest.approx(p0 / s_b + 0.12)

    block.out_vars.reverse()
    _, q_with_u = evaluate_controller(block, values_u, np.zeros(0), 1.0)
    assert q_with_u == pytest.approx(q0 / s_b)

# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Functional and equilibrium tests for OpenIPSL ZIP load."""
from __future__ import annotations

import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.load_characteristics.zip import build_zip_template
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.enumerations import DeviceType, VarPowerFlowReferenceType
from tests.RMS.test_native_turbine_governors import (
    evaluate_controller,
    initialized_values,
)


def test_zip_equilibrium_and_ports() -> None:
    """Default ZIP load initializes at equilibrium with LoadDevice ports."""
    template = build_zip_template(VarFactory(), P_0=45e6, Q_0=15e6, S_b=100e6)
    block: Block = template.block
    values: dict[int, float] = initialized_values(block)

    assert template.tpe == DeviceType.LoadDevice
    assert VarPowerFlowReferenceType.Vm in block.external_mapping
    assert VarPowerFlowReferenceType.Va in block.external_mapping
    assert VarPowerFlowReferenceType.P in block.external_mapping
    assert VarPowerFlowReferenceType.Q in block.external_mapping

    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.algebraic_eqs], 0.0, atol=1e-12)
    assert values[block.out_vars[0].uid] == pytest.approx(0.45)
    assert values[block.out_vars[1].uid] == pytest.approx(0.15)


@pytest.mark.parametrize('vm_val', (0.8, 1.0, 1.15))
def test_zip_polynomial_characteristic(vm_val: float) -> None:
    """Active and reactive power follow the normalized ZIP quadratic polynomial."""
    v0: float = 1.05
    pz: float = 0.25
    pi: float = 0.35
    qz: float = 0.50
    qi: float = 0.20
    p0: float = 70e6
    q0: float = 20e6
    s_b: float = 100e6

    block: Block = build_zip_template(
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
    a: float = vm_val / v0
    expected_p: float = (p0 / s_b) * (pz * (a ** 2) + pi * a + (1.0 - pz - pi))
    expected_q: float = (q0 / s_b) * (qz * (a ** 2) + qi * a + (1.0 - qz - qi))

    _, p_out = evaluate_controller(block, values, np.zeros(0), vm_val)
    assert p_out == pytest.approx(expected_p)

    block.out_vars.reverse()
    _, q_out = evaluate_controller(block, values, np.zeros(0), vm_val)
    assert q_out == pytest.approx(expected_q)

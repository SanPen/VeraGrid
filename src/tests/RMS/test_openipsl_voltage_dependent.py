# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Functional and equilibrium tests for OpenIPSL VoltageDependent load."""
from __future__ import annotations

import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.load_characteristics.voltage_dependent import (
    build_voltage_dependent_template,
)
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.enumerations import DeviceType, VarPowerFlowReferenceType
from tests.RMS.test_native_turbine_governors import (
    evaluate_controller,
    initialized_values,
)


def test_voltage_dependent_equilibrium_and_ports() -> None:
    """Default VoltageDependent load initializes at equilibrium with LoadDevice ports."""
    template = build_voltage_dependent_template(VarFactory(), P_0=60e6, Q_0=25e6, S_b=100e6)
    block: Block = template.block
    values: dict[int, float] = initialized_values(block)

    assert template.tpe == DeviceType.LoadDevice
    assert VarPowerFlowReferenceType.Vm in block.external_mapping
    assert VarPowerFlowReferenceType.Va in block.external_mapping
    assert VarPowerFlowReferenceType.P in block.external_mapping
    assert VarPowerFlowReferenceType.Q in block.external_mapping

    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.algebraic_eqs], 0.0, atol=1e-12)
    assert values[block.out_vars[0].uid] == pytest.approx(0.60)
    assert values[block.out_vars[1].uid] == pytest.approx(0.25)


@pytest.mark.parametrize('vm_val', (0.85, 1.0, 1.15))
def test_voltage_dependent_static_characteristic(vm_val: float) -> None:
    """Active and reactive power scale as (v / v_0)^alphap and (v / v_0)^alphaq."""
    v0: float = 1.02
    alphap: float = 1.6
    alphaq: float = 2.4
    p0: float = 80e6
    q0: float = 30e6
    s_b: float = 100e6

    block: Block = build_voltage_dependent_template(
        VarFactory(),
        alphap=alphap,
        alphaq=alphaq,
        P_0=p0,
        Q_0=q0,
        v_0=v0,
        S_b=s_b,
    ).block
    values: dict[int, float] = initialized_values(block)

    _, p_out = evaluate_controller(block, values, np.zeros(0), vm_val)
    assert p_out == pytest.approx((p0 / s_b) * ((vm_val / v0) ** alphap))

    # Evaluate Q by swapping out_vars so evaluate_controller returns Q.
    block.out_vars.reverse()
    _, q_out = evaluate_controller(block, values, np.zeros(0), vm_val)
    assert q_out == pytest.approx((q0 / s_b) * ((vm_val / v0) ** alphaq))

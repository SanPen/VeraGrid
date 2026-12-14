# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Unit tests for the OpenIPSL PSS/E SVC static var compensator RMS template."""
from __future__ import annotations

import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.voltage_compensators.svc import build_svc_template
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.enumerations import DeviceType
from tests.RMS.test_native_turbine_governors import evaluate_controller, initialized_values, linearized_response


def test_svc_defaults_and_equilibrium() -> None:
    """Default build initializes cleanly at zero residual."""
    template: RmsModelTemplate = build_svc_template(VarFactory())
    assert template.tpe == DeviceType.ShuntDevice
    block: Block = template.block
    values: dict[int, float] = initialized_values(block)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.state_eqs], 0.0, atol=1e-12)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.algebraic_eqs], 0.0, atol=1e-12)


@pytest.mark.parametrize("frequency", (0.1, 1.0, 5.0))
def test_svc_linearized_transfer_response(frequency: float) -> None:
    """Small-signal Vr -> Q response matches the lead-lag and thyristor lag chain."""
    sbase: float = 1.0
    template: RmsModelTemplate = build_svc_template(
        VarFactory(),
        K=150.0,
        T1=0.2,
        T2=0.1,
        T3=0.4,
        T4=0.5,
        T5=0.03,
        Vmax=10.0,
        Vmin=-10.0,
        Sbase=sbase,
        var_C=10.0,
        var_R=-10.0,
    )
    block: Block = template.block
    values: dict[int, float] = initialized_values(block)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.state_eqs], 0.0, atol=1e-12)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.algebraic_eqs], 0.0, atol=1e-12)

    s: complex = 2j * np.pi * frequency
    expected: complex = (
        -150.0
        * (1.0 + 0.2 * s) / (1.0 + 0.4 * s)
        * (1.0 + 0.1 * s) / (1.0 + 0.5 * s)
        / (1.0 + 0.03 * s)
        / sbase
    )
    assert linearized_response(block, values, 1.0, frequency) == pytest.approx(expected, rel=1e-5, abs=1e-7)


def test_svc_relay_override_and_limiter() -> None:
    """Relay3 overrides to var_C/var_R outside +-Vov and respects Vmin/Vmax inside."""
    sbase: float = 100.0
    template: RmsModelTemplate = build_svc_template(
        VarFactory(),
        Vref=1.0,
        K=150.0,
        T1=0.0,
        T2=0.0,
        T3=0.0,
        T4=0.0,
        T5=0.0,
        Vmax=20.0,
        Vmin=-15.0,
        Vov=0.3,
        Sbase=sbase,
        var_C=100.0,
        var_R=-50.0,
    )
    block: Block = template.block
    values: dict[int, float] = initialized_values(block)
    states: np.ndarray = np.asarray([values[v.uid] for v in block.state_vars])

    # Inside override band (+-0.3 pu): clipped by Vmax/Vmin.
    assert evaluate_controller(block, values, states, 0.8)[1] == pytest.approx(0.20)
    assert evaluate_controller(block, values, states, 1.2)[1] == pytest.approx(-0.15)
    # Outside override band: Relay3 selects var_C (Verr > Vov) or var_R (Verr < -Vov).
    assert evaluate_controller(block, values, states, 0.5)[1] == pytest.approx(1.00)
    assert evaluate_controller(block, values, states, 1.5)[1] == pytest.approx(-0.50)

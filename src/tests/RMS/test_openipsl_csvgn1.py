# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Unit tests for the OpenIPSL PSS/E CSVGN1 static shunt compensator template."""
from __future__ import annotations

import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.voltage_compensators.csvgn1 import build_csvgn1_template
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.enumerations import DeviceType
from tests.RMS.test_native_turbine_governors import evaluate_controller, initialized_values, linearized_response


def test_csvgn1_defaults_and_equilibrium() -> None:
    """Default build succeeds, and a feasible operating point initializes at zero residual."""
    default_template: RmsModelTemplate = build_csvgn1_template(VarFactory())
    assert default_template.tpe == DeviceType.ShuntDevice
    template: RmsModelTemplate = build_csvgn1_template(VarFactory(), Q_0=75.0e6)
    block: Block = template.block
    values: dict[int, float] = initialized_values(block)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.state_eqs], 0.0, atol=1e-12)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.algebraic_eqs], 0.0, atol=1e-12)


@pytest.mark.parametrize("frequency", (0.05, 0.5, 2.0))
def test_csvgn1_linearized_transfer_response(frequency: float) -> None:
    """Small-signal V -> Y response matches the cascaded lead-lag and thyristor lag."""
    template: RmsModelTemplate = build_csvgn1_template(
        VarFactory(),
        S_b=100.0e6,
        Q_0=75.0e6,
        K=2.0,
        T1=0.2,
        T2=0.1,
        T3=0.4,
        T4=0.5,
        T5=0.05,
        VMAX=0.8,
        VMIN=0.0,
        CBASE=100.0e6,
        MBASE=100.0e6,
    )
    block: Block = template.block
    # Put V at index 0 of in_vars so linearized_response perturbs V.
    v_idx: int = next(i for i, var in enumerate(block.in_vars) if var.name.startswith("V_"))
    block.in_vars[0], block.in_vars[v_idx] = block.in_vars[v_idx], block.in_vars[0]

    values: dict[int, float] = initialized_values(block)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.state_eqs], 0.0, atol=1e-12)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.algebraic_eqs], 0.0, atol=1e-12)

    s: complex = 2j * np.pi * frequency
    expected: complex = (
        -2.0
        * (1.0 + 0.2 * s) / (1.0 + 0.4 * s)
        * (1.0 + 0.1 * s) / (1.0 + 0.5 * s)
        / (1.0 + 0.05 * s)
    )
    assert linearized_response(block, values, 1.0, frequency) == pytest.approx(expected, rel=1e-5, abs=1e-7)


def test_csvgn1_static_limits() -> None:
    """Zero-time-constant path clips Y between CBASE - MBASE and CBASE - RMIN."""
    template: RmsModelTemplate = build_csvgn1_template(
        VarFactory(),
        S_b=100.0e6,
        Q_0=50.0e6,
        K=10.0,
        T1=0.0,
        T2=0.0,
        T3=0.0,
        T4=0.0,
        T5=0.0,
        RMIN=10.0e6,
        VMAX=0.8,
        VMIN=0.2,
        CBASE=100.0e6,
        MBASE=100.0e6,
    )
    block: Block = template.block
    v_idx: int = next(i for i, var in enumerate(block.in_vars) if var.name.startswith("V_"))
    block.in_vars[0], block.in_vars[v_idx] = block.in_vars[v_idx], block.in_vars[0]
    values: dict[int, float] = initialized_values(block)
    states: np.ndarray = np.asarray([values[v.uid] for v in block.state_vars])

    assert evaluate_controller(block, values, states, 5.0)[1] == pytest.approx(1.0 - 0.8)
    assert evaluate_controller(block, values, states, 0.1)[1] == pytest.approx(1.0 - 0.2)

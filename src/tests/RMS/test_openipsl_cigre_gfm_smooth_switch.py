# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Functional checks for the CIGRE GFM SmoothSwitch."""
from __future__ import annotations

import math
import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.converters.cigre_gfm_smooth_switch import (
    build_cigre_gfm_smooth_switch_template,
)
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.enumerations import DeviceType
from tests.RMS.test_native_turbine_governors import initialized_values


def test_smooth_switch_equilibrium() -> None:
    """The smooth switch initializes open (R = 1/Goff) at equilibrium.

    :return: None.
    """
    g_off: float = 1e-5
    template: RmsModelTemplate = build_cigre_gfm_smooth_switch_template(
        VarFactory(), Goff=g_off
    )
    assert template.tpe == DeviceType.BranchDevice
    block: Block = template.block
    assert len(block.in_vars) == 3
    assert len(block.out_vars) == 3
    assert len(block.state_vars) == 2
    assert len(block.algebraic_vars) == 2

    values: dict[int, float] = initialized_values(block)
    assert values[block.state_vars[1].uid] == pytest.approx(1.0 / g_off, rel=1e-12)
    np.testing.assert_allclose([float(eq.eval_uid(values)) for eq in block.state_eqs], 0.0, atol=1e-12)
    np.testing.assert_allclose([float(eq.eval_uid(values)) for eq in block.algebraic_eqs], 0.0, atol=1e-12)


def test_smooth_switch_close_command_and_ohms_law() -> None:
    """Closing u=1 drives the filter toward Ron and terminal currents obey Ohm's law.

    :return: None.
    """
    r_on: float = 1e-4
    g_off: float = 1e-3
    f_cut: float = 500.0
    block: Block = build_cigre_gfm_smooth_switch_template(
        VarFactory(), Ron=r_on, Goff=g_off, f_cut=f_cut
    ).block
    values: dict[int, float] = initialized_values(block)

    # Step command u -> 1.0: dx1/dt = (Ron - 1/Goff) / tau.
    values[block.in_vars[0].uid] = 1.0
    tau: float = math.sqrt(math.sqrt(2.0) - 1.0) / (2.0 * math.pi * f_cut)
    expected_dx1_dt: float = (r_on - 1.0 / g_off) / tau
    assert float(block.state_eqs[0].eval_uid(values)) == pytest.approx(expected_dx1_dt, rel=1e-9)

    # Apply terminal voltage difference v_pin - v_pin1 = 200 V with R = 1/Goff = 1000 Ohm.
    values[block.in_vars[1].uid] = 200.0
    values[block.in_vars[2].uid] = 0.0
    values[block.out_vars[0].uid] = 0.2
    values[block.out_vars[1].uid] = -0.2
    np.testing.assert_allclose([float(eq.eval_uid(values)) for eq in block.algebraic_eqs], 0.0, atol=1e-12)

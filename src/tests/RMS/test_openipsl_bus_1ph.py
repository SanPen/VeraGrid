# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Tests for the OpenIPSL Bus_1Ph RMS template."""
from __future__ import annotations

import math
import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.three_phase.bus_1ph import build_bus_1ph_template
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.enumerations import DeviceType
from tests.RMS.test_native_turbine_governors import initialized_values


def test_bus_1ph_defaults_and_equilibrium() -> None:
    """Default build initializes cleanly with zero algebraic residuals.

    :return: None.
    """
    template: RmsModelTemplate = build_bus_1ph_template(VarFactory())
    assert template.tpe is DeviceType.BusDevice
    block: Block = template.block
    values: dict[int, float] = initialized_values(block)
    residuals: list[float] = [eq.eval_uid(values) for eq in block.algebraic_eqs]
    np.testing.assert_allclose(residuals, 0.0, atol=1e-12)


def test_bus_1ph_polar_conversion() -> None:
    """Polar magnitude and angle match rectangular phasor components.

    :return: None.
    """
    v_mag: float = 1.05
    v_ang: float = math.pi / 6.0
    block: Block = build_bus_1ph_template(VarFactory(), V_1=v_mag, angle_1=v_ang).block
    values: dict[int, float] = initialized_values(block)

    vr1_var, vi1_var, v1_var, ang1_var = block.algebraic_vars
    assert values[vr1_var.uid] == pytest.approx(v_mag * math.cos(v_ang), rel=1e-12)
    assert values[vi1_var.uid] == pytest.approx(v_mag * math.sin(v_ang), rel=1e-12)
    assert values[v1_var.uid] == pytest.approx(v_mag, rel=1e-12)
    assert values[ang1_var.uid] == pytest.approx(v_ang, rel=1e-12)

    # Perturb rectangular phasor to (-0.6, 0.8) and verify polar equations.
    bindings: dict[int, float] = dict(values)
    bindings[vr1_var.uid] = -0.6
    bindings[vi1_var.uid] = 0.8
    bindings[v1_var.uid] = 1.0
    bindings[ang1_var.uid] = math.atan2(0.8, -0.6)
    residuals: list[float] = [eq.eval_uid(bindings) for eq in block.algebraic_eqs]
    np.testing.assert_allclose(residuals, 0.0, atol=1e-12)

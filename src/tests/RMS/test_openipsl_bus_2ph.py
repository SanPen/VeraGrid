# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Tests for the OpenIPSL Bus_2Ph RMS template."""
from __future__ import annotations

import math
import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.three_phase.bus_2ph import build_bus_2ph_template
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.enumerations import DeviceType
from tests.RMS.test_native_turbine_governors import initialized_values


def test_bus_2ph_defaults_and_equilibrium() -> None:
    """Default build initializes cleanly with zero algebraic residuals.

    :return: None.
    """
    template: RmsModelTemplate = build_bus_2ph_template(VarFactory())
    assert template.tpe is DeviceType.BusDevice
    block: Block = template.block
    values: dict[int, float] = initialized_values(block)
    residuals: list[float] = [eq.eval_uid(values) for eq in block.algebraic_eqs]
    np.testing.assert_allclose(residuals, 0.0, atol=1e-12)


def test_bus_2ph_polar_conversion() -> None:
    """Both phases resolve rectangular phasors and polar outputs consistently.

    :return: None.
    """
    v1_mag: float = 1.02
    v2_mag: float = 0.98
    a1: float = 0.25
    a2: float = -2.0 * math.pi / 3.0 + 0.1
    block: Block = build_bus_2ph_template(
        VarFactory(),
        V_1=v1_mag,
        V_2=v2_mag,
        angle_1=a1,
        angle_2=a2,
    ).block
    values: dict[int, float] = initialized_values(block)
    residuals: list[float] = [eq.eval_uid(values) for eq in block.algebraic_eqs]
    np.testing.assert_allclose(residuals, 0.0, atol=1e-12)

    vr1, vi1, v1, ang1, vr2, vi2, v2, ang2 = block.algebraic_vars
    assert values[vr1.uid] == pytest.approx(v1_mag * math.cos(a1), rel=1e-12)
    assert values[vi1.uid] == pytest.approx(v1_mag * math.sin(a1), rel=1e-12)
    assert values[v1.uid] == pytest.approx(v1_mag, rel=1e-12)
    assert values[ang1.uid] == pytest.approx(a1, rel=1e-12)
    assert values[vr2.uid] == pytest.approx(v2_mag * math.cos(a2), rel=1e-12)
    assert values[vi2.uid] == pytest.approx(v2_mag * math.sin(a2), rel=1e-12)
    assert values[v2.uid] == pytest.approx(v2_mag, rel=1e-12)
    assert values[ang2.uid] == pytest.approx(a2, rel=1e-12)

# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Tests for the OpenIPSL Bus_3Ph RMS template."""
from __future__ import annotations

import math
import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.three_phase.bus_3ph import build_bus_3ph_template
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.enumerations import DeviceType
from tests.RMS.test_native_turbine_governors import initialized_values


def test_bus_3ph_defaults_and_equilibrium() -> None:
    """Default build initializes cleanly with zero algebraic residuals.

    :return: None.
    """
    template: RmsModelTemplate = build_bus_3ph_template(VarFactory())
    assert template.tpe is DeviceType.BusDevice
    block: Block = template.block
    values: dict[int, float] = initialized_values(block)
    residuals: list[float] = [eq.eval_uid(values) for eq in block.algebraic_eqs]
    np.testing.assert_allclose(residuals, 0.0, atol=1e-12)


def test_bus_3ph_unbalanced_polar_conversion() -> None:
    """Unbalanced three-phase voltages resolve to exact polar magnitudes and angles.

    :return: None.
    """
    v_a, v_b, v_c = 1.03, 0.97, 1.01
    ang_a, ang_b, ang_c = 0.1, -2.0 * math.pi / 3.0 - 0.05, 2.0 * math.pi / 3.0 + 0.08
    block: Block = build_bus_3ph_template(
        VarFactory(),
        V_A=v_a,
        V_B=v_b,
        V_C=v_c,
        angle_A=ang_a,
        angle_B=ang_b,
        angle_C=ang_c,
    ).block
    values: dict[int, float] = initialized_values(block)
    residuals: list[float] = [eq.eval_uid(values) for eq in block.algebraic_eqs]
    np.testing.assert_allclose(residuals, 0.0, atol=1e-12)

    vr1, vi1, va, a_a, vr2, vi2, vb, a_b, vr3, vi3, vc, a_c = block.algebraic_vars
    assert values[va.uid] == pytest.approx(v_a, rel=1e-12)
    assert values[a_a.uid] == pytest.approx(ang_a, rel=1e-12)
    assert values[vb.uid] == pytest.approx(v_b, rel=1e-12)
    assert values[a_b.uid] == pytest.approx(ang_b, rel=1e-12)
    assert values[vc.uid] == pytest.approx(v_c, rel=1e-12)
    assert values[a_c.uid] == pytest.approx(ang_c, rel=1e-12)
    assert values[vr1.uid] == pytest.approx(v_a * math.cos(ang_a), rel=1e-12)
    assert values[vi1.uid] == pytest.approx(v_a * math.sin(ang_a), rel=1e-12)

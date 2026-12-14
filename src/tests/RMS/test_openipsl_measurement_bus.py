# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Tests for the OpenIPSL MeasurementBus RMS template."""
from __future__ import annotations

import math
import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.three_phase.measurement_bus import build_measurement_bus_template
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.enumerations import DeviceType
from tests.RMS.test_native_turbine_governors import initialized_values


def test_measurement_bus_defaults_and_equilibrium() -> None:
    """Default build initializes cleanly with zero algebraic residuals.

    :return: None.
    """
    template: RmsModelTemplate = build_measurement_bus_template(VarFactory())
    assert template.tpe is DeviceType.BusDevice
    block: Block = template.block
    values: dict[int, float] = initialized_values(block)
    residuals: list[float] = [eq.eval_uid(values) for eq in block.algebraic_eqs]
    np.testing.assert_allclose(residuals, 0.0, atol=1e-12)


def test_measurement_bus_power_and_pin_conservation() -> None:
    """Measurement bus passes voltages/currents unchanged and computes p.u. powers.

    :return: None.
    """
    s_b: float = 100e6
    s_p: float = s_b / 3.0
    block: Block = build_measurement_bus_template(VarFactory(), S_b=s_b).block
    values: dict[int, float] = initialized_values(block)

    vr1, vi1, ir1, ii1, vr2, vi2, ir2, ii2, vr3, vi3, ir3, ii3 = block.in_vars
    (
        vr4, vi4, ir4, ii4, p_a, q_a, pa, qa,
        vr5, vi5, ir5, ii5, p_b, q_b, pb, qb,
        vr6, vi6, ir6, ii6, p_c, q_c, pc, qc,
    ) = block.algebraic_vars

    # Balanced 1.0 p.u. voltages and 1.0 p.u. current flowing from input to output pins.
    bindings: dict[int, float] = dict(values)
    ang_b: float = -2.0 * math.pi / 3.0
    ang_c: float = 2.0 * math.pi / 3.0
    bindings[ir1.uid] = -1.0
    bindings[ii1.uid] = 0.0
    bindings[ir2.uid] = -math.cos(ang_b)
    bindings[ii2.uid] = -math.sin(ang_b)
    bindings[ir3.uid] = -math.cos(ang_c)
    bindings[ii3.uid] = -math.sin(ang_c)

    # Propagate input-side pin variables and powers.
    bindings[vr4.uid] = bindings[vr1.uid]
    bindings[vi4.uid] = bindings[vi1.uid]
    bindings[ir4.uid] = -bindings[ir1.uid]
    bindings[ii4.uid] = -bindings[ii1.uid]
    bindings[vr5.uid] = bindings[vr2.uid]
    bindings[vi5.uid] = bindings[vi2.uid]
    bindings[ir5.uid] = -bindings[ir2.uid]
    bindings[ii5.uid] = -bindings[ii2.uid]
    bindings[vr6.uid] = bindings[vr3.uid]
    bindings[vi6.uid] = bindings[vi3.uid]
    bindings[ir6.uid] = -bindings[ir3.uid]
    bindings[ii6.uid] = -bindings[ii3.uid]

    for p_var, q_var, pu_p, pu_q in (
        (p_a, q_a, pa, qa),
        (p_b, q_b, pb, qb),
        (p_c, q_c, pc, qc),
    ):
        bindings[p_var.uid] = s_p
        bindings[q_var.uid] = 0.0
        bindings[pu_p.uid] = 1.0 / 3.0
        bindings[pu_q.uid] = 0.0

    residuals: list[float] = [eq.eval_uid(bindings) for eq in block.algebraic_eqs]
    np.testing.assert_allclose(residuals, 0.0, atol=1e-8)
    assert bindings[pa.uid] + bindings[pb.uid] + bindings[pc.uid] == pytest.approx(1.0, rel=1e-12)
    assert bindings[qa.uid] + bindings[qb.uid] + bindings[qc.uid] == pytest.approx(0.0, abs=1e-12)

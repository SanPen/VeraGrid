# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Functional checks for the OpenIPSL LTC RMS template."""
from __future__ import annotations

import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.transformers.ltc import build_ltc_template
from VeraGridEngine.Utils.Symbolic.block import Block
from tests.RMS.test_native_turbine_governors import evaluate_controller, initialized_values


def test_ltc_equilibrium() -> None:
    """The LTC template initializes at equilibrium with nominal tap ratio 1.0."""
    block: Block = build_ltc_template(VarFactory(), delay1=2.0, delay2=1.0).block
    values: dict[int, float] = initialized_values(block)
    assert len(block.state_vars) == 2
    assert len(block.diff_vars) == 2
    assert len(block.algebraic_vars) == len(block.algebraic_eqs)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.state_eqs], 0.0, atol=1e-12)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.algebraic_eqs], 0.0, atol=1e-12)
    assert values[block.out_vars[0].uid] == pytest.approx(1.0)


def test_ltc_delay_ramp_and_anti_windup() -> None:
    """Verifies initial delay gating, directional tap ramp, and anti-windup limits."""
    ymin: float = 0.88
    ymax: float = 1.2
    delay1: float = 2.0
    delay2: float = 1.0
    position_no: float = 33.0
    expected_rate: float = (ymax - ymin) / (position_no * delay2)

    block: Block = build_ltc_template(
        VarFactory(),
        uplim=0.01,
        downlim=-0.01,
        ymin=ymin,
        ymax=ymax,
        delay1=delay1,
        delay2=delay2,
        position_no=position_no,
        r0=1.0,
    ).block
    values: dict[int, float] = initialized_values(block)

    # Inside deadband: timer stays clamped at -delay1 and tap rate is zero.
    deriv, r_out = evaluate_controller(block, values, np.asarray([-delay1, 1.0]), 1.005)
    np.testing.assert_allclose(deriv, [0.0, 0.0], atol=1e-12)
    assert r_out == pytest.approx(1.0)

    # Outside deadband while timer <= 0: timer ramps at +1/s, tap remains frozen.
    deriv, r_out = evaluate_controller(block, values, np.asarray([-delay1, 1.0]), 1.02)
    np.testing.assert_allclose(deriv, [1.0, 0.0], atol=1e-12)
    assert r_out == pytest.approx(1.0)

    # Once timer > 0 and voltage is high: tap ramps up and quantizer tracks step.
    deriv, r_out = evaluate_controller(block, values, np.asarray([0.5, 1.015]), 1.02)
    np.testing.assert_allclose(deriv, [1.0, expected_rate], atol=1e-12)
    assert r_out == pytest.approx(1.01)

    # Upper anti-windup blocks further increase at ymax, but allows downward recovery.
    deriv_up, r_max = evaluate_controller(block, values, np.asarray([1.0, ymax]), 1.02)
    np.testing.assert_allclose(deriv_up, [0.0, 0.0], atol=1e-12)
    assert r_max == pytest.approx(ymax)

    deriv_down, _ = evaluate_controller(block, values, np.asarray([1.0, ymax]), 0.98)
    np.testing.assert_allclose(deriv_down, [0.0, -expected_rate], atol=1e-12)

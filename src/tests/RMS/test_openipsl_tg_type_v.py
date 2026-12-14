# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Functional checks for OpenIPSL TGTypeV nonlinear hydro turbine governor."""
from __future__ import annotations

import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.governors.tg_type_v import build_tg_type_v_template
from VeraGridEngine.Utils.Symbolic.block import Block
from tests.RMS.test_native_turbine_governors import (
    evaluate_controller,
    initialized_values,
    linearized_response,
)


def test_tg_type_v_equilibrium() -> None:
    """Default TGTypeV builds a square graph at exact equilibrium."""
    block: Block = build_tg_type_v_template(VarFactory()).block
    values: dict[int, float] = initialized_values(block)
    assert len(block.state_vars) == 4
    assert len(block.diff_vars) == 4
    assert len(block.algebraic_vars) == len(block.algebraic_eqs)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.state_eqs], 0.0, atol=1e-12)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.algebraic_eqs], 0.0, atol=1e-12)
    assert values[block.out_vars[0].uid] == pytest.approx(0.5)


@pytest.mark.parametrize("frequency", (0.02, 0.2, 1.5))
def test_tg_type_v_frequency_response(frequency: float) -> None:
    """Linearized equations match the PI governor and nonlinear hydro turbine."""
    tg: float = 0.05
    tp: float = 0.05
    tw: float = 1.0
    kp: float = 1.0
    ki: float = 0.1
    sigma: float = 0.04
    pref: float = 0.5
    block: Block = build_tg_type_v_template(
        VarFactory(), Tg=tg, Tp=tp, Tw=tw, Kp=kp, Ki=ki, sigma=sigma, Pref=pref
    ).block
    values: dict[int, float] = initialized_values(block)
    s: complex = 2j * np.pi * frequency
    c_pi: complex = kp + ki / s
    g_pi_loop: complex = -c_pi / (1.0 + s * tp + sigma * c_pi)
    g_servo: complex = 1.0 / (1.0 + s * tg)
    g_turb: complex = (1.0 - pref * tw * s) / (1.0 + 0.5 * pref * tw * s)
    expected: complex = g_pi_loop * g_servo * g_turb
    assert linearized_response(block, values, 1.0, frequency) == pytest.approx(expected, rel=2e-5, abs=1e-8)


def test_tg_type_v_zero_tp_and_limits() -> None:
    """Zero Tp reduces to 3 states and gate rate saturates at vmax/vmin."""
    block: Block = build_tg_type_v_template(VarFactory(), Tp=0.0, vmax=0.1, vmin=-0.1).block
    values: dict[int, float] = initialized_values(block)
    assert len(block.state_vars) == 3
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.state_eqs], 0.0, atol=1e-12)
    states: np.ndarray = np.asarray([values[var.uid] for var in block.state_vars])
    x0_idx: int = next(i for i, v in enumerate(block.state_vars) if v.name.startswith("x0_"))
    deriv, _ = evaluate_controller(block, values, states, 0.5)
    assert deriv[x0_idx] == pytest.approx(0.1)
    deriv, _ = evaluate_controller(block, values, states, 1.5)
    assert deriv[x0_idx] == pytest.approx(-0.1)

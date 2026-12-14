# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Functional checks for OpenIPSL TGTypeIV PI hydro turbine governor."""
from __future__ import annotations

import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.governors.tg_type_iv import build_tg_type_iv_template
from VeraGridEngine.Utils.Symbolic.block import Block
from tests.RMS.test_native_turbine_governors import (
    evaluate_controller,
    initialized_values,
    linearized_response,
)


def test_tg_type_iv_equilibrium() -> None:
    """Default TGTypeIV builds a square graph at exact equilibrium."""
    block: Block = build_tg_type_iv_template(VarFactory()).block
    values: dict[int, float] = initialized_values(block)
    assert len(block.state_vars) == 5
    assert len(block.diff_vars) == 5
    assert len(block.algebraic_vars) == len(block.algebraic_eqs)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.state_eqs], 0.0, atol=1e-12)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.algebraic_eqs], 0.0, atol=1e-12)
    assert values[block.out_vars[0].uid] == pytest.approx(0.5)


@pytest.mark.parametrize("frequency", (0.02, 0.2, 1.5))
def test_tg_type_iv_frequency_response(frequency: float) -> None:
    """Linearized equations match the PI + dashpot governor and linear hydro turbine."""
    tg: float = 0.05
    tp: float = 0.05
    tr: float = 5.0
    delta: float = 0.3
    sigma: float = 0.04
    tw: float = 1.0
    a11: float = 0.5
    a13: float = 1.0
    a21: float = 1.5
    a23: float = 1.0
    kp: float = 1.0
    ki: float = 0.1
    block: Block = build_tg_type_iv_template(
        VarFactory(),
        Tg=tg, Tp=tp, Tr=tr, delta=delta, sigma=sigma, Tw=tw,
        a11=a11, a13=a13, a21=a21, a23=a23, Kp=kp, Ki=ki,
    ).block
    values: dict[int, float] = initialized_values(block)
    s: complex = 2j * np.pi * frequency
    c_pi: complex = kp + ki / s
    g_fwd: complex = 1.0 / (s * tg * (1.0 + s * tp))
    g_dashpot: complex = sigma + delta * (s * tr) / (1.0 + s * tr)
    g_gate: complex = -c_pi * g_fwd / (1.0 + g_fwd * g_dashpot)
    g_turb: complex = a23 - (a13 * a21 * tw * s) / (1.0 + a11 * tw * s)
    expected: complex = g_gate * g_turb
    assert linearized_response(block, values, 1.0, frequency) == pytest.approx(expected, rel=2e-5, abs=1e-8)


def test_tg_type_iv_rate_limit() -> None:
    """Gate opening rate saturates at vmax and vmin."""
    block: Block = build_tg_type_iv_template(VarFactory(), vmax=0.1, vmin=-0.1).block
    values: dict[int, float] = initialized_values(block)
    states: np.ndarray = np.asarray([values[var.uid] for var in block.state_vars])
    x2_idx: int = next(i for i, v in enumerate(block.state_vars) if v.name.startswith("x2_"))
    x3_idx: int = next(i for i, v in enumerate(block.state_vars) if v.name.startswith("x3_"))
    test_states: np.ndarray = states.copy()
    test_states[x2_idx] = 2.0
    deriv, _ = evaluate_controller(block, values, test_states, 1.0)
    assert deriv[x3_idx] == pytest.approx(0.1)
    test_states[x2_idx] = -2.0
    deriv, _ = evaluate_controller(block, values, test_states, 1.0)
    assert deriv[x3_idx] == pytest.approx(-0.1)

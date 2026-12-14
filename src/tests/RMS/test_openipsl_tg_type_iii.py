# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Functional checks for OpenIPSL TGTypeIII hydro turbine governor."""
from __future__ import annotations

import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.governors.tg_type_iii import build_tg_type_iii_template
from VeraGridEngine.Utils.Symbolic.block import Block
from tests.RMS.test_native_turbine_governors import (
    evaluate_controller,
    initialized_values,
    linearized_response,
)


def test_tg_type_iii_equilibrium() -> None:
    """Default TGTypeIII builds a square graph at exact equilibrium."""
    block: Block = build_tg_type_iii_template(VarFactory()).block
    values: dict[int, float] = initialized_values(block)
    assert len(block.state_vars) == 4
    assert len(block.diff_vars) == 4
    assert len(block.algebraic_vars) == len(block.algebraic_eqs)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.state_eqs], 0.0, atol=1e-12)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.algebraic_eqs], 0.0, atol=1e-12)
    assert values[block.out_vars[0].uid] == pytest.approx(0.5)


@pytest.mark.parametrize("frequency", (0.02, 0.2, 1.5))
def test_tg_type_iii_frequency_response(frequency: float) -> None:
    """Linearized equations match the dashpot governor and linear hydro turbine."""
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
    block: Block = build_tg_type_iii_template(
        VarFactory(), Tg=tg, Tp=tp, Tr=tr, delta=delta, sigma=sigma, Tw=tw, a11=a11, a13=a13, a21=a21, a23=a23
    ).block
    values: dict[int, float] = initialized_values(block)
    s: complex = 2j * np.pi * frequency
    g_fwd: complex = 1.0 / (s * tg * (1.0 + s * tp))
    g_dashpot: complex = sigma + delta * (s * tr) / (1.0 + s * tr)
    g_gate: complex = -g_fwd / (1.0 + g_fwd * g_dashpot)
    g_turb: complex = a23 - (a13 * a21 * tw * s) / (1.0 + a11 * tw * s)
    expected: complex = g_gate * g_turb
    assert linearized_response(block, values, 1.0, frequency) == pytest.approx(expected, rel=2e-5, abs=1e-8)


def test_tg_type_iii_rate_and_gate_limits() -> None:
    """Gate rate and position limits clamp derivatives and gate opening."""
    block: Block = build_tg_type_iii_template(VarFactory(), P_0=0.5, gmax=0.6, gmin=0.4, vmax=0.1, vmin=-0.1).block
    values: dict[int, float] = initialized_values(block)
    states: np.ndarray = np.asarray([values[var.uid] for var in block.state_vars])
    # Large pilot-valve state x1=5.0 should saturate gate rate at vmax=0.1.
    x1_idx: int = next(i for i, v in enumerate(block.state_vars) if v.name.startswith("x1_"))
    x0_idx: int = next(i for i, v in enumerate(block.state_vars) if v.name.startswith("x0_"))
    test_states: np.ndarray = states.copy()
    test_states[x1_idx] = 5.0
    deriv, _ = evaluate_controller(block, values, test_states, 1.0)
    assert deriv[x0_idx] == pytest.approx(0.1)
    # Large x0=1.0 should clamp gate opening G at gmax=0.6 (deltaG=0.1).
    test_states = states.copy()
    test_states[x0_idx] = 1.0
    _, pm = evaluate_controller(block, values, test_states, 1.0)
    assert pm != pytest.approx(0.5)

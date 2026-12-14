# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Functional checks for OpenIPSL TGTypeVI nonlinear hydro turbine governor."""
from __future__ import annotations

import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.governors.tg_type_vi import build_tg_type_vi_template
from VeraGridEngine.Utils.Symbolic.block import Block
from tests.RMS.test_native_turbine_governors import (
    evaluate_controller,
    initialized_values,
    linearized_response,
)


@pytest.mark.parametrize("dref", (0.0, 1.0))
def test_tg_type_vi_equilibrium(dref: float) -> None:
    """Default TGTypeVI builds a square graph at exact equilibrium in both feedback modes."""
    block: Block = build_tg_type_vi_template(VarFactory(), dref=dref).block
    values: dict[int, float] = initialized_values(block)
    assert len(block.state_vars) == 5
    assert len(block.diff_vars) == 5
    assert len(block.algebraic_vars) == len(block.algebraic_eqs)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.state_eqs], 0.0, atol=1e-12)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.algebraic_eqs], 0.0, atol=1e-12)
    assert values[block.out_vars[0].uid] == pytest.approx(0.5)


@pytest.mark.parametrize("frequency", (0.02, 0.2, 1.5))
def test_tg_type_vi_frequency_response(frequency: float) -> None:
    """Linearized equations match the PID governor, servomotor, and nonlinear hydro turbine."""
    gmax: float = 0.97518
    gmin: float = 0.01
    ta: float = 0.07
    tw: float = 2.67
    beta: float = 0.1
    kp: float = 1.163
    ki: float = 0.105
    kd: float = 0.2
    td: float = 0.05
    ka: float = 3.33333
    po: float = 0.5
    block: Block = build_tg_type_vi_template(
        VarFactory(),
        gmax=gmax,
        gmin=gmin,
        Ta=ta,
        Tw=tw,
        beta=beta,
        Kp=kp,
        Ki=ki,
        Kd=kd,
        Td=td,
        Ka=ka,
        dref=0.0,
        po=po,
    ).block
    values: dict[int, float] = initialized_values(block)
    s: complex = 2j * np.pi * frequency
    c_pid: complex = kp + ki / s + (kd * s) / (1.0 + td * s)
    g_servo: complex = ka / (s * (1.0 + ta * s) + ka)
    g_gate: complex = -c_pid * g_servo / (gmax - gmin)
    g_turb: complex = (1.0 - po * tw * s) / (1.0 + 0.5 * po * tw * s)
    expected: complex = g_turb * (g_gate + 0.5 * po * beta)
    assert linearized_response(block, values, 1.0, frequency) == pytest.approx(expected, rel=2e-5, abs=1e-8)


def test_tg_type_vi_zero_times_and_limits() -> None:
    """Zero Ta and Td reduce to 3 states and gate rate saturates at vmax/vmin."""
    block: Block = build_tg_type_vi_template(
        VarFactory(), Ta=0.0, Td=0.0, Kd=0.0, vmax=0.1, vmin=-0.1
    ).block
    values: dict[int, float] = initialized_values(block)
    assert len(block.state_vars) == 3
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.state_eqs], 0.0, atol=1e-12)
    states: np.ndarray = np.asarray([values[var.uid] for var in block.state_vars])
    gate_idx: int = next(i for i, v in enumerate(block.state_vars) if v.name.startswith("x_gate_"))
    deriv, _ = evaluate_controller(block, values, states, 0.5)
    assert deriv[gate_idx] == pytest.approx(0.1)
    deriv, _ = evaluate_controller(block, values, states, 1.5)
    assert deriv[gate_idx] == pytest.approx(-0.1)

# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Functional checks for OpenIPSL TGTypeI turbine governor."""
from __future__ import annotations

import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.governors.tg_type_i import build_tg_type_i_template
from VeraGridEngine.Utils.Symbolic.block import Block
from tests.RMS.test_native_turbine_governors import (
    evaluate_controller,
    initialized_values,
    linearized_response,
)


def test_tg_type_i_equilibrium() -> None:
    """Default TGTypeI builds a square graph at exact equilibrium."""
    block: Block = build_tg_type_i_template(VarFactory()).block
    values: dict[int, float] = initialized_values(block)
    assert len(block.state_vars) == 3
    assert len(block.diff_vars) == 3
    assert len(block.algebraic_vars) == len(block.algebraic_eqs)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.state_eqs], 0.0, atol=1e-12)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.algebraic_eqs], 0.0, atol=1e-12)
    assert values[block.out_vars[0].uid] == pytest.approx(0.5)


@pytest.mark.parametrize("frequency", (0.05, 0.4, 2.0))
def test_tg_type_i_frequency_response(frequency: float) -> None:
    """Linearized equations match the droop, governor, servo and reheat transfer."""
    r_val: float = 0.05
    ts_val: float = 0.2
    tc_val: float = 0.3
    t3_val: float = 0.1
    t4_val: float = 0.2
    t5_val: float = 5.0
    block: Block = build_tg_type_i_template(
        VarFactory(), R=r_val, Ts=ts_val, Tc=tc_val, T3=t3_val, T4=t4_val, T5=t5_val
    ).block
    values: dict[int, float] = initialized_values(block)
    s: complex = 2j * np.pi * frequency
    expected: complex = (
        (-1.0 / r_val)
        * (1.0 / (1.0 + s * ts_val))
        * ((1.0 + s * t3_val) / (1.0 + s * tc_val))
        * ((1.0 + s * t4_val) / (1.0 + s * t5_val))
    )
    assert linearized_response(block, values, 1.0, frequency) == pytest.approx(expected, rel=2e-5, abs=1e-8)


def test_tg_type_i_limits_and_zero_time_constants() -> None:
    """Zero time constants reduce to algebraic clamping at pmin and pmax."""
    block: Block = build_tg_type_i_template(
        VarFactory(), pref=0.5, R=0.05, pmax=0.9, pmin=0.1, Ts=0.0, Tc=0.0, T3=0.0, T4=0.0, T5=0.0
    ).block
    values: dict[int, float] = initialized_values(block)
    assert len(block.state_vars) == 0
    states: np.ndarray = np.zeros(0)
    assert evaluate_controller(block, values, states, 0.5)[1] == pytest.approx(0.9)
    assert evaluate_controller(block, values, states, 1.5)[1] == pytest.approx(0.1)

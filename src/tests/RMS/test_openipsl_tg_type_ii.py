# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Functional checks for OpenIPSL TGTypeII turbine governor."""
from __future__ import annotations

import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.governors.tg_type_ii import build_tg_type_ii_template
from VeraGridEngine.Utils.Symbolic.block import Block
from tests.RMS.test_native_turbine_governors import (
    evaluate_controller,
    initialized_values,
    linearized_response,
)


def test_tg_type_ii_equilibrium() -> None:
    """Default TGTypeII builds a square graph at exact equilibrium."""
    block: Block = build_tg_type_ii_template(VarFactory()).block
    values: dict[int, float] = initialized_values(block)
    assert len(block.state_vars) == 1
    assert len(block.diff_vars) == 1
    assert len(block.algebraic_vars) == len(block.algebraic_eqs)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.state_eqs], 0.0, atol=1e-12)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.algebraic_eqs], 0.0, atol=1e-12)
    assert values[block.out_vars[0].uid] == pytest.approx(0.1)


@pytest.mark.parametrize("frequency", (0.05, 0.5, 3.0))
def test_tg_type_ii_frequency_response(frequency: float) -> None:
    """Linearized equations match the scaled droop and lead-lag transfer."""
    r_val: float = 0.2
    ts_val: float = 0.1
    t3_val: float = -0.1
    sb_val: float = 100e6
    sn_val: float = 20e6
    block: Block = build_tg_type_ii_template(
        VarFactory(), R=r_val, Ts=ts_val, T3=t3_val, S_b=sb_val, Sn=sn_val
    ).block
    values: dict[int, float] = initialized_values(block)
    ro: float = r_val * sb_val / sn_val
    s: complex = 2j * np.pi * frequency
    expected: complex = (-1.0 / ro) * (1.0 + s * t3_val) / (1.0 + s * ts_val)
    assert linearized_response(block, values, 1.0, frequency) == pytest.approx(expected, rel=2e-5, abs=1e-8)


def test_tg_type_ii_base_scaled_limits() -> None:
    """Output limits pmax0 and pmin0 are scaled by Sn / S_b."""
    block: Block = build_tg_type_ii_template(
        VarFactory(), pmax0=1.0, pmin0=0.0, Ts=0.0, T3=0.0, S_b=100e6, Sn=20e6
    ).block
    values: dict[int, float] = initialized_values(block)
    states: np.ndarray = np.zeros(0)
    assert evaluate_controller(block, values, states, 0.0)[1] == pytest.approx(0.2)
    assert evaluate_controller(block, values, states, 2.0)[1] == pytest.approx(0.0)

# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Functional checks for the OpenIPSL LTC_switch RMS template."""
from __future__ import annotations

import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.transformers.ltc_switch import build_ltc_switch_template
from VeraGridEngine.Utils.Symbolic.block import Block
from tests.RMS.test_native_turbine_governors import evaluate_controller, initialized_values


def test_ltc_switch_equilibrium() -> None:
    """The LTC_switch template initializes with zero algebraic residual."""
    block: Block = build_ltc_switch_template(VarFactory()).block
    values: dict[int, float] = initialized_values(block)
    assert len(block.state_vars) == 0
    assert len(block.algebraic_vars) == len(block.algebraic_eqs)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.algebraic_eqs], 0.0, atol=1e-12)
    assert values[block.out_vars[0].uid] == pytest.approx(0.0)


@pytest.mark.parametrize(
    'signal_in,expected',
    ((-1.0, -5.0), (0.0, -5.0), (0.5, 3.0)),
)
def test_ltc_switch_selection(signal_in: float, expected: float) -> None:
    """Selects LTCin when Signalin > 0 and Normalin otherwise."""
    block: Block = build_ltc_switch_template(VarFactory()).block
    values: dict[int, float] = initialized_values(block)
    values[block.in_vars[1].uid] = 3.0
    values[block.in_vars[2].uid] = -5.0
    states: np.ndarray = np.asarray([], dtype=float)
    _, r_value = evaluate_controller(block, values, states, signal_in)
    assert r_value == pytest.approx(expected)

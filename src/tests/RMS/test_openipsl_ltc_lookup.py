# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Functional checks for the OpenIPSL LTC_lookup RMS template."""
from __future__ import annotations

import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.transformers.ltc_lookup import build_ltc_lookup_template
from VeraGridEngine.Utils.Symbolic.block import Block
from tests.RMS.test_native_turbine_governors import evaluate_controller, initialized_values


def test_ltc_lookup_equilibrium() -> None:
    """The LTC_lookup template initializes with zero algebraic residual."""
    block: Block = build_ltc_lookup_template(VarFactory()).block
    values: dict[int, float] = initialized_values(block)
    assert len(block.state_vars) == 0
    assert len(block.algebraic_vars) == len(block.algebraic_eqs)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.algebraic_eqs], 0.0, atol=1e-12)
    assert values[block.out_vars[0].uid] == pytest.approx(0.0)


@pytest.mark.parametrize(
    'u_value,expected',
    ((-0.02, -1.0), (-0.01, 0.0), (0.0, 0.0), (0.01, 0.0), (0.02, 1.0)),
)
def test_ltc_lookup_levels(u_value: float, expected: float) -> None:
    """Outputs +1 above Uplim, -1 below Downlim, and 0 inside [Downlim, Uplim]."""
    block: Block = build_ltc_lookup_template(VarFactory(), uplim=0.01, downlim=-0.01).block
    values: dict[int, float] = initialized_values(block)
    states: np.ndarray = np.asarray([], dtype=float)
    _, out_value = evaluate_controller(block, values, states, u_value)
    assert out_value == pytest.approx(expected)

# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Functional checks for the OpenIPSL LTC_quantizer RMS template."""
from __future__ import annotations

import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.transformers.ltc_quantizer import build_ltc_quantizer_template
from VeraGridEngine.Utils.Symbolic.block import Block
from tests.RMS.test_native_turbine_governors import evaluate_controller, initialized_values


def test_ltc_quantizer_equilibrium() -> None:
    """The LTC_quantizer template initializes with zero algebraic residual."""
    block: Block = build_ltc_quantizer_template(VarFactory()).block
    values: dict[int, float] = initialized_values(block)
    assert len(block.state_vars) == 0
    assert len(block.algebraic_vars) == len(block.algebraic_eqs)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.algebraic_eqs], 0.0, atol=1e-12)
    assert values[block.out_vars[0].uid] == pytest.approx(1.0)


@pytest.mark.parametrize(
    'p_value,expected',
    (
        (0.76, 1.20),
        (0.77, 0.88),
        (0.885, 0.88),
        (0.89, 0.89),
        (1.005, 1.00),
        (1.195, 1.19),
        (1.20, 1.20),
        (1.25, 1.20),
    ),
)
def test_ltc_quantizer_staircase(p_value: float, expected: float) -> None:
    """Quantizes continuous ratio inputs onto the 33-step discrete tap table."""
    block: Block = build_ltc_quantizer_template(VarFactory()).block
    values: dict[int, float] = initialized_values(block)
    states: np.ndarray = np.asarray([], dtype=float)
    _, n_value = evaluate_controller(block, values, states, p_value)
    assert n_value == pytest.approx(expected)

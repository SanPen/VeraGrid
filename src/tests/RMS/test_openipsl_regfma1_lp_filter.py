# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Tests for the REGFMA1 LPFilter template."""
from __future__ import annotations

import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.converters.regfma1_lp_filter import build_regfma1_lp_filter_template
from VeraGridEngine.Utils.Symbolic.block import Block
from tests.RMS.test_native_turbine_governors import initialized_values, linearized_response


def test_lp_filter_equilibrium() -> None:
    """Default template builds and satisfies equilibrium at initialization.

    :return: None.
    """
    block: Block = build_regfma1_lp_filter_template(VarFactory()).block
    values: dict[int, float] = initialized_values(block)
    assert len(block.state_vars) == 1
    assert len(block.diff_vars) == 1
    assert values[block.state_vars[0].uid] == pytest.approx(0.4, abs=1e-12)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.state_eqs], 0.0, atol=1e-12)


@pytest.mark.parametrize('frequency', (0.1, 1.0, 10.0))
def test_lp_filter_frequency_response(frequency: float) -> None:
    """Linearized frequency response matches 1 / (1 + s * Tr).

    :param frequency: Sinusoidal test frequency in hertz.
    :return: None.
    """
    tr: float = 0.05
    y0: float = 0.4
    block: Block = build_regfma1_lp_filter_template(VarFactory(), Tr=tr, y0val=y0).block
    values: dict[int, float] = initialized_values(block)
    s: complex = 2j * np.pi * frequency
    expected: complex = 1.0 / (1.0 + tr * s)
    assert linearized_response(block, values, y0, frequency) == pytest.approx(expected, rel=1e-6, abs=1e-8)


def test_lp_filter_zero_time_constant() -> None:
    """Zero time constant reduces the filter to an algebraic pass-through.

    :return: None.
    """
    block: Block = build_regfma1_lp_filter_template(VarFactory(), Tr=0.0, y0val=0.25).block
    values: dict[int, float] = initialized_values(block)
    assert len(block.state_vars) == 0
    assert len(block.algebraic_vars) == 1
    assert values[block.out_vars[0].uid] == pytest.approx(0.25, abs=1e-12)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.algebraic_eqs], 0.0, atol=1e-12)

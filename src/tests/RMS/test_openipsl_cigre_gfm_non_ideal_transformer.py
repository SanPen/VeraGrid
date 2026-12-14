# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Functional checks for the CIGRE GFM NonIdealTransformer."""
from __future__ import annotations

import math
import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.converters.cigre_gfm_non_ideal_transformer import (
    build_cigre_gfm_non_ideal_transformer_template,
)
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.enumerations import DeviceType
from tests.RMS.test_native_turbine_governors import initialized_values, linearized_response


def test_non_ideal_transformer_equilibrium() -> None:
    """The transformer builds with 2nd-order filter states and starts at equilibrium.

    :return: None.
    """
    template: RmsModelTemplate = build_cigre_gfm_non_ideal_transformer_template(VarFactory())
    assert template.tpe == DeviceType.Transformer2WDevice
    block: Block = template.block
    assert len(block.in_vars) == 2
    assert len(block.out_vars) == 2
    assert len(block.state_vars) == 2
    assert len(block.algebraic_vars) == 2

    values: dict[int, float] = initialized_values(block)
    np.testing.assert_allclose([float(eq.eval_uid(values)) for eq in block.state_eqs], 0.0, atol=1e-12)
    np.testing.assert_allclose([float(eq.eval_uid(values)) for eq in block.algebraic_eqs], 0.0, atol=1e-12)


@pytest.mark.parametrize("frequency", (100.0, 1000.0, 2500.0))
def test_non_ideal_transformer_frequency_response(frequency: float) -> None:
    """The v1 -> v2 transfer matches (1/n) / (1 + j*w*T)^2 including -3 dB at f_cut.

    :param frequency: Sinusoidal test frequency in hertz.
    :return: None.
    """
    turns_ratio: float = 2.5
    f_cut: float = 1000.0
    block: Block = build_cigre_gfm_non_ideal_transformer_template(
        VarFactory(), n=turns_ratio, f_cut=f_cut
    ).block
    values: dict[int, float] = initialized_values(block)

    tau: float = math.sqrt(math.sqrt(2.0) - 1.0) / (2.0 * math.pi * f_cut)
    s: complex = 2j * math.pi * frequency
    expected: complex = (1.0 / turns_ratio) / ((1.0 + tau * s) ** 2)
    measured: complex = linearized_response(block, values, 0.0, frequency)
    assert measured == pytest.approx(expected, rel=1e-6, abs=1e-9)

    if frequency == pytest.approx(f_cut):
        assert abs(measured) == pytest.approx((1.0 / turns_ratio) / math.sqrt(2.0), rel=1e-6)
    else:
        pass


def test_non_ideal_transformer_current_ratio() -> None:
    """Primary and secondary currents satisfy i1 = -i2 / n.

    :return: None.
    """
    turns_ratio: float = 4.0
    block: Block = build_cigre_gfm_non_ideal_transformer_template(
        VarFactory(), n=turns_ratio
    ).block
    values: dict[int, float] = initialized_values(block)
    i2_val: float = 12.0
    values[block.in_vars[1].uid] = i2_val
    values[block.out_vars[1].uid] = -i2_val / turns_ratio
    np.testing.assert_allclose([float(eq.eval_uid(values)) for eq in block.algebraic_eqs], 0.0, atol=1e-12)

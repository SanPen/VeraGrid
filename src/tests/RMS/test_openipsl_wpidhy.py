# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Functional checks for OpenIPSL WPIDHY."""
import math
import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.governors.wpidhy import build_wpidhy_template
from VeraGridEngine.Utils.Symbolic.block import Block
from tests.RMS.test_native_turbine_governors import initialized_values, linearized_response


def test_wpidhy_initializes_at_generator_power() -> None:
    """The gate, PID and water column start at the supplied power equilibrium.

    :return: None.
    """
    block: Block = build_wpidhy_template(VarFactory()).block
    values: dict[int, float] = initialized_values(block)
    np.testing.assert_allclose([equation.eval_uid(values) for equation in block.state_eqs], 0., atol=1e-12)
    np.testing.assert_allclose([equation.eval_uid(values) for equation in block.algebraic_eqs], 0., atol=1e-12)
    assert values[block.out_vars[0].uid] == pytest.approx(.5)


@pytest.mark.parametrize('frequency', (.1, 1.))
def test_wpidhy_speed_to_power_matches_source_transfer(frequency: float) -> None:
    """Linearized speed response includes PID, servo filters, water lag and damping.

    :param frequency: Sinusoidal test frequency in hertz.
    :return: None.
    """
    block: Block = build_wpidhy_template(VarFactory(), K_D=.04).block
    values: dict[int, float] = initialized_values(block)
    s: complex = 2j * math.pi * frequency
    pid: complex = 2. + .5 / s + .04 * s / (1. + .01 * s)
    water: complex = (1. - 2.3 * s) / (1. + 1.15 * s)
    expected: complex = -2. - pid * water * (.5 / .45) / ((1. + .025 * s) ** 2 * (1. + .1 * s))
    assert linearized_response(block, values, 0., frequency) == pytest.approx(expected, rel=1e-5, abs=1e-7)

# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Voltage and frequency measurements against the OpenIPSL equations."""
import math
import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.solar_pv_generation.sta_vmea import StaVmeaReference, build_stavmea_template
from VeraGridEngine.Utils.Symbolic.block import Block
from tests.RMS.test_native_turbine_governors import initialized_values


@pytest.mark.parametrize('angle', (0., math.pi / 2.))
def test_stavmea_frequency_for_both_phasor_denominators(angle: float) -> None:
    """The frequency measurement responds consistently around both axes.

    :param angle: Initial voltage phase.
    :return: None.
    """
    block: Block = build_stavmea_template(VarFactory(), angle_0=angle, tfe=.05, fn=50.).block
    values: dict[int, float] = initialized_values(block)
    np.testing.assert_allclose([equation.eval_uid(values) for equation in block.state_eqs], 0., atol=1e-12)
    delta: float = .05
    values[block.in_vars[0].uid] = math.cos(angle + delta)
    values[block.in_vars[1].uid] = math.sin(angle + delta)
    expected: float = 1. + math.sin(delta) / (.05 * 2. * math.pi * 50.)
    assert block.algebraic_eqs[1].right.eval_uid(values) == pytest.approx(expected)


def test_stavmea_reference_machine_rotation() -> None:
    """A matched input phasor rotation tracks the reference frequency.

    :return: None.
    """
    block: Block = build_stavmea_template(VarFactory(), reference=StaVmeaReference.MACHINE).block
    values: dict[int, float] = initialized_values(block)
    values[block.in_vars[2].uid] = 1.01
    assert block.state_eqs[0].eval_uid(values) == pytest.approx(math.pi)
    assert block.algebraic_eqs[1].right.eval_uid(values) == pytest.approx(1.01)

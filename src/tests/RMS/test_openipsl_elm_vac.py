# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Checks for the OpenIPSL ElmVac controlled ideal voltage source."""
import math
import pytest

from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.solar_pv_generation.elm_vac import build_elm_vac_template
from VeraGridEngine.Utils.Symbolic.block import Block
from tests.RMS.test_native_turbine_governors import initialized_values


def test_elm_vac_frequency_and_pin_power_sign() -> None:
    """The frequency baseline and complex pin power match the source equations.

    :return: None.
    """
    block: Block = build_elm_vac_template(VarFactory(), fn=60., angle_0=math.pi / 2.).block
    values: dict[int, float] = initialized_values(block)
    assert block.state_eqs[0].eval_uid(values) == pytest.approx(0.)
    values[block.in_vars[0].uid] = 1.21
    values[block.in_vars[2].uid] = .3
    values[block.in_vars[3].uid] = -.4
    assert block.state_eqs[0].eval_uid(values) == pytest.approx(1.2 * math.pi)
    assert block.algebraic_eqs[0].right.eval_uid(values) == pytest.approx(0., abs=1e-12)
    assert block.algebraic_eqs[1].right.eval_uid(values) == pytest.approx(1.)
    assert block.algebraic_eqs[2].right.eval_uid(values) == pytest.approx(.4)
    assert block.algebraic_eqs[3].right.eval_uid(values) == pytest.approx(-.3)

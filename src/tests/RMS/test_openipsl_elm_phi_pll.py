# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Checks for the OpenIPSL ElmPhi algebraic phasor measurement."""
import pytest

from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.solar_pv_generation.elm_phi_pll import ElmPhiPllMode, build_elm_phi_pll_template
from VeraGridEngine.Utils.Symbolic.block import Block
from tests.RMS.test_native_turbine_governors import initialized_values


@pytest.mark.parametrize('mode', tuple(ElmPhiPllMode))
def test_elm_phi_normalizes_voltage_and_handles_zero(mode: ElmPhiPllMode) -> None:
    """Both source selector values expose the same algebraic measurement.

    :param mode: OpenIPSL PLL selector.
    :return: None.
    """
    block: Block = build_elm_phi_pll_template(VarFactory(), pll_mode=mode).block
    values: dict[int, float] = initialized_values(block)
    values[block.in_vars[0].uid] = -.3
    values[block.in_vars[1].uid] = .4
    assert block.algebraic_eqs[0].right.eval_uid(values) == pytest.approx(.8)
    assert block.algebraic_eqs[1].right.eval_uid(values) == pytest.approx(-.6)
    values[block.in_vars[0].uid] = 0.
    values[block.in_vars[1].uid] = 0.
    assert block.algebraic_eqs[0].right.eval_uid(values) == pytest.approx(0.)
    assert block.algebraic_eqs[1].right.eval_uid(values) == pytest.approx(0.)

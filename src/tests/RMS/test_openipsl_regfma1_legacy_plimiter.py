# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Checks for the legacy REGFMA1 active-power limiter."""
import pytest

from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.converters.regfma1_legacy_plimiter import build_regfma1_legacy_plimiter_template
from VeraGridEngine.Utils.Symbolic.block import Block
from tests.RMS.test_native_turbine_governors import initialized_values


def test_legacy_initial_values_and_distinct_integral_gains() -> None:
    """The original initial states and the lower branch's unit gain are preserved.

    :return: None.
    """
    block: Block = build_regfma1_legacy_plimiter_template(
        VarFactory(), Pmax=.9, Pmin=-.2, kppmax=.05, kipmax=.2).block
    values: dict[int, float] = initialized_values(block)
    values[block.in_vars[1].uid] = .5
    assert block.init_eqs[block.state_vars[0]].eval_uid(values) == pytest.approx(.4)
    assert block.init_eqs[block.state_vars[1]].eval_uid(values) == pytest.approx(-.7)
    values[block.state_vars[0].uid] = 0.
    values[block.state_vars[1].uid] = 0.
    values[block.in_vars[0].uid] = -.5
    assert block.state_eqs[0].eval_uid(values) == pytest.approx(0.)
    assert block.state_eqs[1].eval_uid(values) == pytest.approx(.3)
    values[block.in_vars[0].uid] = 1.1
    assert block.state_eqs[0].eval_uid(values) == pytest.approx(-.04)
    assert block.state_eqs[1].eval_uid(values) == pytest.approx(0.)

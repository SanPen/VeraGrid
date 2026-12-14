# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Checks for the OpenIPSL WT4E1 electrical controller."""
import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.wind_generation.wt4e1 import build_wt4e1_template
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Var
from tests.RMS.test_native_turbine_governors import initialized_values


@pytest.mark.parametrize('priority', (False, True))
def test_wt4e1_initial_operating_point(priority: bool) -> None:
    """Both priority modes start at the requested active and reactive currents.

    :param priority: Whether active current has priority.
    :return: None.
    """
    block: Block = build_wt4e1_template(VarFactory(), PQFLAG=priority, p0=.5, q0=.1, v0=1.).block
    values: dict[int, float] = initialized_values(block)
    np.testing.assert_allclose([equation.eval_uid(values) for equation in block.state_eqs], 0., atol=1e-10)
    np.testing.assert_allclose([equation.eval_uid(values) for equation in block.algebraic_eqs], 0., atol=1e-10)
    assert values[block.out_vars[0].uid] == pytest.approx(.5)
    assert values[block.out_vars[1].uid] == pytest.approx(.1)


def test_wt4e1_voltage_integrator_stops_and_recovers() -> None:
    """The Q control integrator blocks outward motion at its voltage limit.

    :return: None.
    """
    block: Block = build_wt4e1_template(VarFactory(), p0=.5, q0=.1).block
    values: dict[int, float] = initialized_values(block)
    state: Var = next(variable for variable in block.state_vars if variable.name == 'K6_WT4E1')
    derivative_index: int = block.state_vars.index(state)
    values[state.uid] = 1.1
    values[block.in_vars[1].uid] = -.1
    assert block.state_eqs[derivative_index].eval_uid(values) == pytest.approx(0.)
    values[block.in_vars[1].uid] = .3
    assert block.state_eqs[derivative_index].eval_uid(values) == pytest.approx(-.03)


@pytest.mark.parametrize('match, expected', ((True, 0.), (False, .5)))
def test_wt4e1_windvar_integrator_option(match: bool, expected: float) -> None:
    """The source flag either freezes or enables the WindVar integral path.

    :param match: Source switch for suppressing that integral path.
    :param expected: Expected integrator derivative.
    :return: None.
    """
    block: Block = build_wt4e1_template(VarFactory(), PSSEMATCH=match, KIV=5.).block
    values: dict[int, float] = initialized_values(block)
    filtered_voltage: Var = next(variable for variable in block.state_vars if variable.name == 'K8_extra_WT4E1')
    integral: Var = next(variable for variable in block.state_vars if variable.name == 'K1_WT4E1')
    values[filtered_voltage.uid] = .9
    assert block.state_eqs[block.state_vars.index(integral)].eval_uid(values) == pytest.approx(expected)

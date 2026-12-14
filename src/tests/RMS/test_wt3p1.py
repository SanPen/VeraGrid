# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Functional checks for Type-3 wind pitch-control limits and initialization."""
import numpy as np
import pytest
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.wind_generation.wt3p1 import build_wt3p1_template
from VeraGridEngine.Utils.Symbolic.block import Block
from tests.RMS.test_native_turbine_governors import evaluate_controller, initialized_values


def test_wt3p1_initializes_with_below_setpoint_power() -> None:
    """The two PI paths balance a nonzero initial power error without drifting.

    :return: None.
    """
    block: Block = build_wt3p1_template(VarFactory(), initial_power=.8, initial_pitch=0.).block
    values: dict[int, float] = initialized_values(block)
    np.testing.assert_allclose([equation.eval_uid(values) for equation in block.state_eqs], 0., atol=1e-12)
    np.testing.assert_allclose([equation.eval_uid(values) for equation in block.algebraic_eqs], 0., atol=1e-12)
    assert values[block.out_vars[0].uid] == pytest.approx(0.)


@pytest.mark.parametrize('pitch,speed,power,expected_speed,expected_power', (
    (0., .98, .9, -.5, -3.),
    (27., 1.02, 1.1, .5, 3.),
    (10., 1.02, 1.1, .5, 3.),
    (10., .98, .9, -.5, -3.),
))
def test_wt3p1_integrators_independent_of_blade_stops(pitch: float, speed: float, power: float,
                                              expected_speed: float, expected_power: float) -> None:
    """PI integrators respond independently of the blade actuator stops.

    :param pitch: Prescribed blade angle in degrees.
    :param speed: Turbine speed in per unit.
    :param power: Power order in per unit.
    :param expected_speed: Expected speed-integrator derivative.
    :param expected_power: Expected power-integrator derivative.
    :return: None.
    """
    block: Block = build_wt3p1_template(VarFactory(), initial_pitch=10.).block
    values: dict[int, float] = initialized_values(block)
    values[block.in_vars[2].uid] = power
    states: np.ndarray = np.asarray([values[variable.uid] for variable in block.state_vars])
    states[0] = pitch
    states[2] = 1.
    derivatives, output = evaluate_controller(block, values, states, speed)
    assert derivatives[1] == pytest.approx(expected_speed)
    assert derivatives[2] == pytest.approx(expected_power)
    assert abs(derivatives[0]) <= 10. / .3 + 1e-12


@pytest.mark.parametrize('integral,power,expected', ((0., .9, 0.), (0., 1.1, 3.), (1., .9, -3.)))
def test_wt3p1_power_integral_lower_stop(integral: float, power: float, expected: float) -> None:
    """Power compensation stops at zero and permits recovery into its range.

    :param integral: Prescribed power compensation state.
    :param power: Power order in per unit.
    :param expected: Expected power compensation derivative.
    :return: None.
    """
    block: Block = build_wt3p1_template(VarFactory(), initial_pitch=10.).block
    values: dict[int, float] = initialized_values(block)
    values[block.in_vars[2].uid] = power
    states: np.ndarray = np.asarray([values[variable.uid] for variable in block.state_vars])
    states[2] = integral
    derivatives, output = evaluate_controller(block, values, states, 1.)
    assert derivatives[2] == pytest.approx(expected)


@pytest.mark.parametrize(('speed', 'expected'), ((1.2, 20.), (.8, -20.)))
def test_wt3p1_limits_actuator_input_before_time_constant(speed: float, expected: float) -> None:
    """The actuator input clips before the blade-response time constant.

    :param speed: Turbine speed in per unit.
    :param expected: Expected blade-rate derivative in degrees per second.
    :return: None.
    """
    block: Block = build_wt3p1_template(VarFactory(), tp=.5, rate_max=10., initial_pitch=10.).block
    values: dict[int, float] = initialized_values(block)
    states: np.ndarray = np.asarray([values[variable.uid] for variable in block.state_vars])
    derivatives, output = evaluate_controller(block, values, states, speed)
    assert derivatives[0] == pytest.approx(expected)

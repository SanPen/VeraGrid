# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Functional checks for Type-3 turbine aerodynamic and shaft dynamics."""
import math
import numpy as np
import pytest
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.wind_generation.wt3t1 import build_wt3t1_template
from VeraGridEngine.Utils.Symbolic.block import Block
from tests.RMS.test_native_turbine_governors import evaluate_controller, initialized_values


@pytest.mark.parametrize('fraction', (0., .75))
def test_wt3t1_initializes_mechanical_equilibrium(fraction: float) -> None:
    """Both shaft configurations balance power and damping at the supplied speed.

    :param fraction: Turbine inertia fraction.
    :return: None.
    """
    block: Block = build_wt3t1_template(VarFactory(), turbine_fraction=fraction,
        initial_speed=.1, initial_pitch=5., initial_power=.7, damping=.03).block
    values: dict[int, float] = initialized_values(block)
    np.testing.assert_allclose([equation.eval_uid(values) for equation in block.state_eqs], 0., atol=1e-12)
    np.testing.assert_allclose([equation.eval_uid(values) for equation in block.algebraic_eqs], 0., atol=1e-12)


def test_wt3t1_single_mass_responds_to_electric_power_and_pitch() -> None:
    """Electrical load and blade pitch alter aerodynamic acceleration with the correct signs.

    :return: None.
    """
    block: Block = build_wt3t1_template(VarFactory(), inertia=5., initial_power=.5,
                                       initial_pitch=5., kaero=.007).block
    values: dict[int, float] = initialized_values(block)
    states: np.ndarray = np.asarray([values[variable.uid] for variable in block.state_vars])
    derivative, output = evaluate_controller(block, values, states, .6)
    assert derivative[0] == pytest.approx(-.01)
    values[block.in_vars[1].uid] = 7.
    derivative, output = evaluate_controller(block, values, states, .5)
    assert derivative[0] == pytest.approx(-.007 * 2. * 7. / 10.)


def test_wt3t1_two_mass_resonance_uses_both_inertias() -> None:
    """Relative shaft motion uses the specified torsional frequency and damping.

    :return: None.
    """
    h: float = 4.
    fraction: float = .75
    torsional_frequency: float = 2.
    damping: float = 1.5
    block: Block = build_wt3t1_template(VarFactory(), inertia=h, turbine_fraction=fraction,
        shaft_frequency=torsional_frequency, shaft_damping=damping, initial_power=0., initial_pitch=0.).block
    values: dict[int, float] = initialized_values(block)
    states: np.ndarray = np.asarray([values[variable.uid] for variable in block.state_vars])
    generator_index: int = next(index for index, variable in enumerate(block.state_vars)
                                if variable.name.startswith('GeneratorSpeedDeviationPu_'))
    turbine_index: int = next(index for index, variable in enumerate(block.state_vars)
                              if variable.name.startswith('TurbineSpeedDeviationPu_'))
    torque_index: int = next(index for index, variable in enumerate(block.state_vars)
                             if variable.name.startswith('ShaftTorquePu_'))
    states[turbine_index] = .1
    derivative, output = evaluate_controller(block, values, states, 0.)
    h_t: float = h * fraction
    h_g: float = h * (1. - fraction)
    stiffness: float = 2. * (2. * math.pi * torsional_frequency) ** 2 * h_t * h_g / h
    assert derivative[generator_index] == pytest.approx(damping * .1 / (2. * h_g))
    assert derivative[turbine_index] == pytest.approx(-damping * .1 / (2. * h_t))
    assert derivative[torque_index] == pytest.approx(stiffness * .1)


def test_wt3t1_requires_explicit_initial_pitch() -> None:
    """Wind parameters alone do not select a validated initial operating pitch.

    :return: None.
    """
    with pytest.raises(ValueError, match='explicit initial pitch'):
        build_wt3t1_template(VarFactory(), vw=1.25, theta2=21.98)


def test_wt3t1_negative_minimum_uses_separate_aerodynamic_reference() -> None:
    """Both zero and minimum pitch preserve initial power, with distinct slopes.

    :return: None.
    """
    block: Block = build_wt3t1_template(VarFactory(), inertia=5., initial_power=.5,
                                        initial_pitch=0., aerodynamic_reference_pitch=-1., kaero=.007).block
    values: dict[int, float] = initialized_values(block)
    states: np.ndarray = np.asarray([values[variable.uid] for variable in block.state_vars])
    derivative, output = evaluate_controller(block, values, states, .5)
    assert derivative[0] == pytest.approx(0.)
    values[block.in_vars[1].uid] = -1.
    derivative, output = evaluate_controller(block, values, states, .5)
    assert derivative[0] == pytest.approx(0.)
    values[block.in_vars[1].uid] = .5
    derivative, output = evaluate_controller(block, values, states, .5)
    assert derivative[0] == pytest.approx(-.007 * 1.5 * .5 / 10.)

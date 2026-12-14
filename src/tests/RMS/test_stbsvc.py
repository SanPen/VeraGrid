# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Functional checks for the two-input static var stabilizer."""
import numpy as np
import pytest
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.power_system_stabilizers.stbsvc import build_stbsvc_template
from VeraGridEngine.Utils.Symbolic.block import Block
from tests.RMS.test_native_turbine_governors import initialized_values, linearized_response, evaluate_controller


@pytest.mark.parametrize('frequency', (0.03, 0.3, 2.0))
@pytest.mark.parametrize('second_input', (False, True))
def test_stbsvc_input_response(frequency: float, second_input: bool) -> None:
    """The built graph reproduces the filter, phase and washout transfer.

    :param frequency: Sinusoidal test frequency in hertz.
    :param second_input: Exercise the second signal path.
    :return: None.
    """
    block: Block = build_stbsvc_template(VarFactory(), gains=(2., .5, 3.),
        first_times=(.3, .2, .4), second_times=(.5, .1, .6), washout_times=(.8, 1.2)).block
    values: dict[int, float] = initialized_values(block)
    np.testing.assert_allclose([equation.eval_uid(values) for equation in block.state_eqs], 0., atol=1e-12)
    s: complex = 2j * np.pi * frequency
    if second_input:
        block.in_vars.reverse()
        expected: complex = .5 / (1. + .5*s) * (1. + .1*s) / (1. + .6*s)
    else:
        expected = 2. / (1. + .3*s) * (1. + .2*s) / (1. + .4*s)
    expected *= (.8*s) / (1. + 1.2*s) * 3.
    assert linearized_response(block, values, 0., frequency) == pytest.approx(expected, rel=2e-6, abs=1e-8)


def test_stbsvc_output_limit() -> None:
    """The output clips symmetrically for large instantaneous inputs.

    :return: None.
    """
    block: Block = build_stbsvc_template(VarFactory(), first_times=(0., 1., 1.), output_limit=.2).block
    values: dict[int, float] = initialized_values(block)
    states: np.ndarray = np.asarray([values[variable.uid] for variable in block.state_vars])
    assert evaluate_controller(block, values, states, 10.)[1] == pytest.approx(.2)
    assert evaluate_controller(block, values, states, -10.)[1] == pytest.approx(-.2)

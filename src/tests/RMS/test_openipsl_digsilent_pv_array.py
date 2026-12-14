# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""PV array scaling, filtering, and weather-input behavior."""
import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.solar_pv_generation.digsilent_pv_array import build_pv_array_template
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Expr, Var
from tests.RMS.test_native_turbine_governors import initialized_values


@pytest.mark.parametrize('external_weather', (False, True))
def test_pv_array_mpp_initialization_and_voltage_filter(external_weather: bool) -> None:
    """The series/parallel array starts at MPP and filters changes in terminal voltage.

    :param external_weather: Use explicit STC irradiance and temperature inputs.
    :return: None.
    """
    block: Block = build_pv_array_template(
        VarFactory(), n_series=20, n_parallel=140, tr=.01,
        use_input_e=external_weather, use_input_theta=external_weather).block
    values: dict[int, float] = initialized_values(block)
    np.testing.assert_allclose([equation.eval_uid(values) for equation in block.state_eqs], 0., atol=1e-10)
    np.testing.assert_allclose([equation.eval_uid(values) for equation in block.algebraic_eqs], 0., atol=1e-10)
    assert values[block.out_vars[0].uid] == pytest.approx(140. * 4.58)
    assert values[block.out_vars[1].uid] == pytest.approx(20. * 35.)
    values[block.in_vars[0].uid] += 10.
    assert block.state_eqs[0].eval_uid(values) == pytest.approx(1000.)


def test_pv_array_external_irradiance_changes_current() -> None:
    """The source module characteristic responds to an irradiance reduction.

    :return: None.
    """
    block: Block = build_pv_array_template(VarFactory(), use_input_e=True).block
    values: dict[int, float] = initialized_values(block)
    nominal_current: float = values[block.out_vars[0].uid]
    values[block.in_vars[1].uid] = 500.
    equation: Expr
    for iteration in range(len(block.algebraic_eqs) + 1):
        for equation in block.algebraic_eqs:
            variable: Var = equation.left
            values[variable.uid] = equation.right.eval_uid(values)
    assert 0. < values[block.out_vars[0].uid] < nominal_current


def test_pv_array_zero_filter_time_is_algebraic() -> None:
    """An instantaneous voltage filter does not introduce a singular state.

    :return: None.
    """
    block: Block = build_pv_array_template(VarFactory(), tr=0.).block
    values: dict[int, float] = initialized_values(block)
    assert len(block.state_vars) == 0
    assert values[block.out_vars[0].uid] == pytest.approx(140. * 4.58)

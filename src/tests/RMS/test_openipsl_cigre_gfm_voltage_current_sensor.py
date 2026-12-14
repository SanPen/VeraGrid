# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Network-interface checks for the ideal single-phase sensor."""
import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.converters.cigre_gfm_voltage_current_sensor import build_cigre_gfm_voltage_current_sensor_template
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Expr, Var


@pytest.mark.parametrize('voltage,resistance', ((10., 2.), (-6., 3.)))
def test_sensor_in_series_with_resistive_load(voltage: float, resistance: float) -> None:
    """The sensor reports the signed load current without changing terminal voltage.

    :param voltage: Applied source voltage in volts.
    :param resistance: Grounded load resistance in ohms.
    :return: None.
    """
    block: Block = build_cigre_gfm_voltage_current_sensor_template(VarFactory()).block
    variables: list[Var] = list(block.in_vars)
    variables.extend(block.algebraic_vars)
    # Solve the sensor residuals together with the source and load equations.
    equations: list[Expr] = list(block.algebraic_eqs)
    equations.append(block.in_vars[0] - voltage)
    equations.append(block.out_vars[1] + block.in_vars[1] / resistance)
    zero: dict[int, float] = dict((variable.uid, 0.) for variable in variables)
    offset: np.ndarray = np.asarray([equation.eval_uid(zero) for equation in equations])
    matrix: np.ndarray = np.zeros((len(equations), len(variables)))
    for column, variable in enumerate(variables):
        unit: dict[int, float] = dict(zero)
        unit[variable.uid] = 1.
        matrix[:, column] = np.asarray([equation.eval_uid(unit) for equation in equations]) - offset
    result: np.ndarray = np.linalg.solve(matrix, -offset)
    assert result[4] == pytest.approx(voltage / resistance)
    assert result[5] == pytest.approx(voltage)

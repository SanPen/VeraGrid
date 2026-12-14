# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""REGFMA1 replaceable built-in fault-current limiter modes."""
import cmath
import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.converters.regfma1_regfma1 import Regfma1CurrentLimiter, build_regfma1_regfma1_template
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import BinOp, Var
from tests.RMS.test_openipsl_v_source_io import _resolve_v_source_io_equilibrium


@pytest.mark.parametrize('limiter', tuple(Regfma1CurrentLimiter))
def test_replaceable_limiter_operating_point_and_fault(limiter: Regfma1CurrentLimiter) -> None:
    """All modes initialize and either pass or limit the source current.

    :param limiter: Built-in current-limiter choice.
    :return: None.
    """
    block: Block = build_regfma1_regfma1_template(
        VarFactory(), R_a=.01, X_d=.2, Imax=1.5, P_0=30e6, Q_0=8e6, limiter=limiter).block
    values: dict[int, float] = _resolve_v_source_io_equilibrium(block, 1., 0., .3, .08)
    np.testing.assert_allclose([equation.eval_uid(values) for equation in block.state_eqs], 0., atol=1e-10)
    np.testing.assert_allclose([equation.eval_uid(values) for equation in block.algebraic_eqs], 0., atol=1e-10)
    values[block.in_vars[0].uid] = .85
    voltage: Var = next(variable for variable in block.algebraic_vars if variable.name.startswith('Edroop_'))
    angle: Var = next(variable for variable in block.state_vars if variable.name.startswith('delta_droop_'))
    values[voltage.uid] = 1.4
    values[angle.uid] = .25
    if limiter is Regfma1CurrentLimiter.NO_LIMIT:
        # With no replaceable limiter the applied voltage equals the command.
        assert all(not variable.name.startswith('ElimMag_') for variable in block.algebraic_vars)
        assert abs((cmath.rect(1.4, .25) - .85) / complex(.01, .2)) > 1.5
    else:
        first: int = next(index for index, variable in enumerate(block.algebraic_vars)
                          if 'REGFMA1_currentLimiter' in variable.name)
        for iteration in range(len(block.algebraic_eqs)):
            for equation in block.algebraic_eqs[first:]:
                assert isinstance(equation, BinOp) and isinstance(equation.left, Var)
                values[equation.left.uid] = equation.right.eval_uid(values)
        limited_voltage: Var = next(variable for variable in block.algebraic_vars if variable.name.startswith('ElimMag_'))
        limited_angle: Var = next(variable for variable in block.algebraic_vars if variable.name.startswith('ElimAng_'))
        applied: complex = cmath.rect(values[limited_voltage.uid], values[limited_angle.uid])
        assert abs((applied - .85) / complex(.01, .2)) == pytest.approx(1.5)

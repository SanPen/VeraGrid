# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Grid-forming voltage source with fault-current limiting."""
import cmath
import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.converters.vsi_ofor_gf_mw_fcl import FaultCurrentLimitMode, build_vsi_ofor_gf_mw_fcl_template
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import BinOp, Var
from tests.RMS.test_openipsl_v_source_io import _resolve_v_source_io_equilibrium


@pytest.mark.parametrize('mode', (FaultCurrentLimitMode.CLAMP, FaultCurrentLimitMode.VIRTUAL_RESISTOR))
def test_fault_limited_source_initializes_and_limits(mode: FaultCurrentLimitMode) -> None:
    """Both limiter modes pass the operating point and bound a fault current.

    :param mode: Source limiter strategy.
    :return: None.
    """
    block: Block = build_vsi_ofor_gf_mw_fcl_template(
        VarFactory(), R_a=.01, X_d=.2, Imax=1.5, P_0=30e6, Q_0=8e6, mode=mode).block
    values: dict[int, float] = _resolve_v_source_io_equilibrium(block, 1., 0., .3, .08)
    np.testing.assert_allclose([equation.eval_uid(values) for equation in block.algebraic_eqs], 0., atol=1e-10)
    values[block.in_vars[0].uid] = .85
    values[block.in_vars[1].uid] = 0.
    values[block.in_vars[2].uid] = 1.4
    values[block.in_vars[3].uid] = .25
    for iteration in range(len(block.algebraic_eqs)):
        for equation in block.algebraic_eqs[8:]:
            assert isinstance(equation, BinOp) and isinstance(equation.left, Var)
            values[equation.left.uid] = equation.right.eval_uid(values)
    limiter_mag: Var = next(variable for variable in block.algebraic_vars if variable.name.startswith('ElimMag_'))
    limiter_angle: Var = next(variable for variable in block.algebraic_vars if variable.name.startswith('ElimAng_'))
    output: complex = cmath.rect(values[limiter_mag.uid], values[limiter_angle.uid])
    assert abs((output - .85) / complex(.01, .2)) == pytest.approx(1.5)


def test_fault_limited_source_rejects_an_overloaded_start() -> None:
    """An initial current at the limit is rejected before construction.

    :return: None.
    """
    with pytest.raises(ValueError, match='Initial source current'):
        build_vsi_ofor_gf_mw_fcl_template(VarFactory(), M_b=100e6, P_0=100e6, Q_0=0., Imax=1.)

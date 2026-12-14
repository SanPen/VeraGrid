# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""REGFMA1 source connected to active and reactive power limiters."""
import cmath
import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.converters.regfma1_pq_lims import build_regfma1_pq_lims_template, connect_regfma1_fault_limiter
from VeraGridEngine.Templates.Rms.converters.vsi_ofor_gf_mw_fcl import FaultCurrentLimitMode
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import BinOp, Var
from VeraGridEngine.enumerations import VarPowerFlowReferenceType
from tests.RMS.test_openipsl_v_source_io import _resolve_v_source_io_equilibrium


def test_pq_limited_converter_equilibrium_and_overload_response() -> None:
    """Both overload branches receive powers scaled to the machine base.

    :return: None.
    """
    block: Block = build_regfma1_pq_lims_template(
        VarFactory(), S_b=100e6, M_b=80e6, P_0=30e6, Q_0=8e6, v_0=1.02, Tr=0., qTr=0.).block
    values: dict[int, float] = _resolve_v_source_io_equilibrium(block, 1.02, .15, .3, .08)
    np.testing.assert_allclose([equation.eval_uid(values) for equation in block.state_eqs], 0., atol=1e-10)
    np.testing.assert_allclose([equation.eval_uid(values) for equation in block.algebraic_eqs], 0., atol=1e-10)
    values[block.external_mapping[VarPowerFlowReferenceType.P].uid] = .8
    values[block.external_mapping[VarPowerFlowReferenceType.Q].uid] = .5
    for iteration in range(len(block.algebraic_eqs)):
        for equation in block.algebraic_eqs[8:]:
            assert isinstance(equation, BinOp) and isinstance(equation.left, Var)
            values[equation.left.uid] = equation.right.eval_uid(values)
    active: Var = next(variable for variable in block.state_vars if variable.name.startswith('lim_kipmax_Pmax_'))
    reactive: Var = next(variable for variable in block.state_vars if variable.name.startswith('lim_kiqmax_Qmax_'))
    assert block.state_eqs[block.state_vars.index(active)].eval_uid(values) == pytest.approx(-.01)
    assert block.state_eqs[block.state_vars.index(reactive)].eval_uid(values) == pytest.approx(-3.7)


@pytest.mark.parametrize('mode', (FaultCurrentLimitMode.CLAMP, FaultCurrentLimitMode.VIRTUAL_RESISTOR))
def test_pq_converter_with_fault_limiter(mode: FaultCurrentLimitMode) -> None:
    """The selected fault limiter acts on the source voltage behind impedance.

    :param mode: Clamp or virtual-resistor strategy.
    :return: None.
    """
    vf: VarFactory = VarFactory()
    template = build_regfma1_pq_lims_template(vf, R_a=.01, X_d=.2, P_0=30e6, Q_0=8e6)
    existing_equations: int = len(template.block.algebraic_eqs)
    block: Block = connect_regfma1_fault_limiter(template, vf, .01, .2, 1.5, mode).block
    values: dict[int, float] = _resolve_v_source_io_equilibrium(block, 1., 0., .3, .08)
    np.testing.assert_allclose([equation.eval_uid(values) for equation in block.algebraic_eqs], 0., atol=1e-10)
    values[block.in_vars[0].uid] = .85
    voltage: Var = next(variable for variable in block.algebraic_vars if variable.name.startswith('Edroop_'))
    angle: Var = next(variable for variable in block.state_vars if variable.name.startswith('delta_droop_'))
    values[voltage.uid] = 1.4
    values[angle.uid] = .25
    for iteration in range(len(block.algebraic_eqs)):
        for equation in block.algebraic_eqs[existing_equations:]:
            assert isinstance(equation, BinOp) and isinstance(equation.left, Var)
            values[equation.left.uid] = equation.right.eval_uid(values)
    limited_voltage: Var = next(variable for variable in block.algebraic_vars if variable.name.startswith('ElimMag_'))
    limited_angle: Var = next(variable for variable in block.algebraic_vars if variable.name.startswith('ElimAng_'))
    applied: complex = cmath.rect(values[limited_voltage.uid], values[limited_angle.uid])
    assert abs((applied - .85) / complex(.01, .2)) == pytest.approx(1.5)

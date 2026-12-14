# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Checks for the OpenIPSL WT4G1 converter."""
import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.wind_generation.wt4g1 import build_wt4g1_template
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Var
from VeraGridEngine.enumerations import VarPowerFlowReferenceType
from tests.RMS.test_native_turbine_governors import initialized_values


def test_wt4g1_power_flow_equilibrium() -> None:
    """The converter initializes consistently with a nontrivial power flow.

    :return: None.
    """
    template: RmsModelTemplate = build_wt4g1_template(
        VarFactory(), M_b=80., S_b=100., P_0=50., Q_0=10., v_0=1.05, angle_0=.25)
    block: Block = template.block
    values: dict[int, float] = initialized_values(block)
    np.testing.assert_allclose([equation.eval_uid(values) for equation in block.state_eqs], 0., atol=1e-10)
    np.testing.assert_allclose([equation.eval_uid(values) for equation in block.algebraic_eqs], 0., atol=1e-10)
    assert values[block.external_mapping[VarPowerFlowReferenceType.P].uid] == pytest.approx(.5)
    assert values[block.external_mapping[VarPowerFlowReferenceType.Q].uid] == pytest.approx(.1)


def test_wt4g1_command_lags_and_asymmetric_rate_limit() -> None:
    """Command changes follow converter lags and the one-sided source rate cap.

    :return: None.
    """
    block: Block = build_wt4g1_template(VarFactory(), T_IPCmd=.1, T_IQCmd=.2, RIp_LVPL=.2).block
    values: dict[int, float] = initialized_values(block)
    active: Var = next(variable for variable in block.state_vars if variable.name == 'Ip_int_WT4G1')
    reactive: Var = next(variable for variable in block.state_vars if variable.name == 'Iy_WT4G1')
    values[block.in_vars[2].uid] += .1
    values[block.in_vars[3].uid] += .5
    assert block.state_eqs[block.state_vars.index(reactive)].eval_uid(values) == pytest.approx(.5)
    assert block.state_eqs[block.state_vars.index(active)].eval_uid(values) == pytest.approx(2.)
    values[block.in_vars[3].uid] -= 1.
    assert block.state_eqs[block.state_vars.index(active)].eval_uid(values) == pytest.approx(-5.)

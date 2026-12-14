# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Checks for the connected OpenIPSL WEHGOV governor."""
import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.governors.wehgov import build_wehgov_template
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Var
from tests.RMS.test_native_turbine_governors import initialized_values


@pytest.mark.parametrize('feedback', (0, 1))
@pytest.mark.parametrize('band', (0., .01))
def test_wehgov_connects_governor_turbine_and_reference(feedback: int, band: float) -> None:
    """The parent fixes Pref from electrical power and connects the gate signal.

    :param feedback: Source feedback selection.
    :param band: Speed deadband half-width.
    :return: None.
    """
    block: Block = build_wehgov_template(VarFactory(), M=feedback, R_PERM_PE=.8, SP_Band=band).block
    values: dict[int, float] = initialized_values(block)
    reference: Var = next(variable for variable in block.event_dict if variable.name == 'InitialPowerReference_WEHGOV')
    assert values[reference.uid] == pytest.approx(.4)
    assert len(block.in_vars) == 3
    assert values[block.out_vars[0].uid] == pytest.approx(.5)
    np.testing.assert_allclose([equation.eval_uid(values) for equation in block.algebraic_eqs], 0., atol=1e-10)
    water: Var = next(variable for variable in block.state_vars if variable.name == 'WaterFlow_WEHGOV_turbine')
    assert block.state_eqs[block.state_vars.index(water)].eval_uid(values) == pytest.approx(0.)

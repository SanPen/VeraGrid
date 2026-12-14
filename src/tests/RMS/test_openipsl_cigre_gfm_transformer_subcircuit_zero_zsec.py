# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Electrical checks for the one-phase transformer subcircuit."""
import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.converters.cigre_gfm_transformer_subcircuit_zero_zsec import build_cigre_gfm_transformer_subcircuit_zero_zsec_template
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Var
from tests.RMS.test_native_turbine_governors import initialized_values


@pytest.mark.parametrize('inductance', (0., 1.))
def test_transformer_winding_drop_and_ratio(inductance: float) -> None:
    """The primary drop precedes filtering and the turns ratio maps both ports.

    :param inductance: Primary winding inductance in henries.
    :return: None.
    """
    block: Block = build_cigre_gfm_transformer_subcircuit_zero_zsec_template(
        VarFactory(), n=2., Rp=.5, Lp=inductance).block
    values: dict[int, float] = initialized_values(block)
    values[block.in_vars[0].uid] = 10.
    values[block.in_vars[1].uid] = -.2
    inner: Var = next(variable for variable in block.algebraic_vars if variable.name.startswith('InnerVoltage_'))
    values[inner.uid] = 9.8
    values[block.out_vars[0].uid] = 19.6
    values[block.out_vars[1].uid] = .4
    for variable in block.state_vars:
        if variable.name.startswith('filter_'):
            values[variable.uid] = 9.8
        else:
            values[variable.uid] = .4
    np.testing.assert_allclose([equation.eval_uid(values) for equation in block.algebraic_eqs], 0., atol=1e-12)
    np.testing.assert_allclose([equation.eval_uid(values) for equation in block.state_eqs], 0., atol=1e-12)
    if inductance > 0:
        values[inner.uid] = 9.7
        assert block.state_eqs[-1].eval_uid(values) == pytest.approx(.1)
    else:
        pass

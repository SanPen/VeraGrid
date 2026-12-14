# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Connected REGFMA1 light source and droop controllers."""
import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.converters.regfma1_light import build_regfma1_light_template
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import BinOp, Var
from tests.RMS.test_openipsl_v_source_io import _resolve_v_source_io_equilibrium


def test_regfma1_light_operating_point_and_reference_step() -> None:
    """The assembled droops initialize consistently and respond to active reference.

    :return: None.
    """
    block: Block = build_regfma1_light_template(
        VarFactory(), S_b=100e6, M_b=80e6, P_0=30e6, Q_0=8e6, v_0=1.02, mp=.02).block
    values: dict[int, float] = _resolve_v_source_io_equilibrium(block, 1.02, .15, .3, .08)
    np.testing.assert_allclose([equation.eval_uid(values) for equation in block.state_eqs], 0., atol=1e-10)
    np.testing.assert_allclose([equation.eval_uid(values) for equation in block.algebraic_eqs], 0., atol=1e-10)
    assert values[block.out_vars[6].uid] == pytest.approx(.375)
    assert values[block.out_vars[9].uid] == pytest.approx(0.)
    values[block.in_vars[2].uid] += .1
    for iteration in range(len(block.algebraic_eqs)):
        for equation in block.algebraic_eqs[8:]:
            assert isinstance(equation, BinOp) and isinstance(equation.left, Var)
            values[equation.left.uid] = equation.right.eval_uid(values)
    assert values[block.out_vars[9].uid] == pytest.approx(.002)

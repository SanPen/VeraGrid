# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Grid-forming voltage-source signal and power-flow checks."""
import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.converters.vsi_ofor_gfm import build_vsi_ofor_gfm_template
from VeraGridEngine.Utils.Symbolic.block import Block
from tests.RMS.test_openipsl_v_source_io import _resolve_v_source_io_equilibrium


def test_vsi_for_gfm_operating_point_outputs() -> None:
    """The interface retains the source's power, voltage and initial-value outputs.

    :return: None.
    """
    template: RmsModelTemplate = build_vsi_ofor_gfm_template(
        VarFactory(), S_b=100e6, M_b=80e6, P_0=30e6, Q_0=8e6, v_0=1.02)
    block: Block = template.block
    values: dict[int, float] = _resolve_v_source_io_equilibrium(block, 1.02, .15, .3, .08)
    np.testing.assert_allclose([equation.eval_uid(values) for equation in block.algebraic_eqs], 0., atol=1e-12)
    assert values[block.out_vars[0].uid] == pytest.approx(.3)
    assert values[block.out_vars[1].uid] == pytest.approx(.08)
    assert values[block.out_vars[4].uid] == pytest.approx(1.02)
    assert values[block.out_vars[5].uid] == pytest.approx(.15)
    assert values[block.out_vars[8].uid] == pytest.approx(30e6)
    assert values[block.out_vars[9].uid] == pytest.approx(8e6)
    assert values[block.out_vars[10].uid] == pytest.approx(1.02)

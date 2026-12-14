# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""REGFMA1 power-limited variants with different fault-current limiters."""
import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.converters.regfma1_regfma1 import build_regfma1_regfma1_template
from VeraGridEngine.Templates.Rms.converters.regfma1_pq_lims_and_vr import build_regfma1_pq_lims_and_vr_template
from VeraGridEngine.Templates.Rms.converters.regfma1_pq_lims_and_fcl import build_regfma1_pq_lims_and_fcl_template
from VeraGridEngine.Templates.Rms.converters.vsi_ofor_gf_mw_fcl import FaultCurrentLimitMode
from VeraGridEngine.Utils.Symbolic.block import Block
from tests.RMS.test_openipsl_v_source_io import _resolve_v_source_io_equilibrium


@pytest.mark.parametrize('variant', (0, 1, 2, 3))
def test_power_limited_fault_variants_initialize(variant: int) -> None:
    """All variants balance source and controller equations at the power flow.

    :param variant: Source variant and limiter selection.
    :return: None.
    """
    vf: VarFactory = VarFactory()
    template: RmsModelTemplate
    if variant == 0:
        template = build_regfma1_regfma1_template(vf, P_0=30e6, Q_0=8e6)
    elif variant == 1:
        template = build_regfma1_pq_lims_and_vr_template(vf, P_0=30e6, Q_0=8e6)
    elif variant == 2:
        template = build_regfma1_pq_lims_and_fcl_template(vf, P_0=30e6, Q_0=8e6)
    else:
        template = build_regfma1_pq_lims_and_fcl_template(
            vf, P_0=30e6, Q_0=8e6, mode=FaultCurrentLimitMode.VIRTUAL_RESISTOR)
    block: Block = template.block
    values: dict[int, float] = _resolve_v_source_io_equilibrium(block, 1., 0., .3, .08)
    np.testing.assert_allclose([equation.eval_uid(values) for equation in block.state_eqs], 0., atol=1e-10)
    np.testing.assert_allclose([equation.eval_uid(values) for equation in block.algebraic_eqs], 0., atol=1e-10)


def test_internal_fault_limiter_rejects_overloaded_start() -> None:
    """The internal-limiter variant enforces its initial current assertion.

    :return: None.
    """
    with pytest.raises(ValueError, match='Initial source current'):
        build_regfma1_pq_lims_and_fcl_template(VarFactory(), M_b=100e6, P_0=100e6, Q_0=0., Imax=1.)

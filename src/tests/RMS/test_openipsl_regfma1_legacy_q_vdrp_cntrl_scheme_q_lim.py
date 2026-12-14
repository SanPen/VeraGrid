# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Checks for the legacy REGFMA1 Q-v droop scheme."""
import pytest

from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.converters.regfma1_legacy_q_vdrp_cntrl_scheme_q_lim import build_regfma1_legacy_q_vdrp_cntrl_scheme_q_lim_template
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Var
from tests.RMS.test_native_turbine_governors import initialized_values


def test_legacy_qv_droop_contains_original_limiter() -> None:
    """The composite initializes both limiter integrators from initial Q.

    :return: None.
    """
    block: Block = build_regfma1_legacy_q_vdrp_cntrl_scheme_q_lim_template(
        VarFactory(), Tr=0., kiqmax=2.).block
    values: dict[int, float] = initialized_values(block)
    upper: Var = next(variable for variable in block.state_vars if variable.name.startswith('lim_kiqmax_Qmax_'))
    lower: Var = next(variable for variable in block.state_vars if variable.name.startswith('lim_kiqmax_Qmin_'))
    values[block.in_vars[0].uid] = .2
    assert block.init_eqs[upper].eval_uid(values) == pytest.approx(.24)
    assert block.init_eqs[lower].eval_uid(values) == pytest.approx(-.64)
    values[upper.uid] = 0.
    values[lower.uid] = 0.
    filtered: Var = next(variable for variable in block.algebraic_vars if variable.name.startswith('y_') and '_Qfilt' in variable.name)
    values[filtered.uid] = -.5
    assert block.state_eqs[block.state_vars.index(lower)].eval_uid(values) == pytest.approx(.12)

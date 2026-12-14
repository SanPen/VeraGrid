# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Tests for the REGFMA1 QVdrpCntrlSchemeQLim template."""
from __future__ import annotations

import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.converters.regfma1_q_vdrp_cntrl_scheme_q_lim import (
    build_regfma1_q_vdrp_cntrl_scheme_q_lim_template,
)
from VeraGridEngine.Utils.Symbolic.block import Block
from tests.RMS.test_native_turbine_governors import initialized_values


@pytest.mark.parametrize('qv_flag', (True, False))
@pytest.mark.parametrize('v_flag', (True, False))
def test_q_vdrp_cntrl_scheme_q_lim_equilibrium(qv_flag: bool, v_flag: bool) -> None:
    """Scheme initializes at equilibrium for all flag combinations.

    :param qv_flag: Selects Qref = 0 (True) or Qref = Qout0 (False).
    :param v_flag: Selects PI voltage control (True) or direct droop (False).
    :return: None.
    """
    block: Block = build_regfma1_q_vdrp_cntrl_scheme_q_lim_template(
        VarFactory(),
        QVFlag_val_k=qv_flag,
        VFlag_val_k=v_flag,
    ).block
    values: dict[int, float] = initialized_values(block)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.state_eqs], 0.0, atol=1e-12)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.algebraic_eqs], 0.0, atol=1e-12)
    assert values[block.out_vars[0].uid] == pytest.approx(1.0, abs=1e-12)


def test_q_vdrp_cntrl_scheme_q_lim_overload_action() -> None:
    """Q limiter reduces Vcmd and Edroop when Qmeas exceeds Qmax.

    :return: None.
    """
    mq: float = 0.05
    q_max: float = 0.44
    kpqmax: float = 1.0
    block: Block = build_regfma1_q_vdrp_cntrl_scheme_q_lim_template(
        VarFactory(),
        Tr=0.0,
        Tvf=0.0,
        QVFlag_val_k=True,
        VFlag_val_k=False,
        mq=mq,
        Qmax=q_max,
        Qmin=-0.44,
        kpqmax=kpqmax,
        kiqmax=20.0,
        EMax=1.15,
        EMin=0.0,
    ).block
    vals: dict[int, float] = initialized_values(block)
    # Drive Qmeas above Qmax (0.64 > 0.44) with Vref = 1.0.
    vals[block.in_vars[3].uid] = 0.64  # Qmeas
    vals[block.in_vars[5].uid] = 1.0   # Vref
    for _ in range(len(block.algebraic_eqs) + 1):
        for eq in block.algebraic_eqs:
            vals[eq.left.uid] = float(eq.right.eval_uid(vals))
    expected_qlim: float = kpqmax * (q_max - 0.64)
    expected_edroop: float = 1.0 + mq * (0.0 - 0.64) + expected_qlim
    assert vals[block.out_vars[0].uid] == pytest.approx(expected_edroop, rel=1e-12)

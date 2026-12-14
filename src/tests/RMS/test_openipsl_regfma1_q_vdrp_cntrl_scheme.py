# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Tests for the REGFMA1 QVdrpCntrlScheme template."""
from __future__ import annotations

import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.converters.regfma1_q_vdrp_cntrl_scheme import (
    build_regfma1_q_vdrp_cntrl_scheme_template,
)
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Const
from tests.RMS.test_native_turbine_governors import (
    evaluate_controller,
    initialized_values,
    linearized_response,
)


@pytest.mark.parametrize('qv_flag', (True, False))
@pytest.mark.parametrize('v_flag', (True, False))
def test_q_vdrp_cntrl_scheme_equilibrium_all_modes(qv_flag: bool, v_flag: bool) -> None:
    """All four (QVFlag, VFlag) modes initialize at exact equilibrium.

    :param qv_flag: Selects Qref = 0 (True) or Qref = Qout0 (False).
    :param v_flag: Selects PI voltage control (True) or direct limited droop (False).
    :return: None.
    """
    mq: float = 0.05
    q0: float = 0.2
    e0: float = 1.05
    v0: float = 1.01
    block: Block = build_regfma1_q_vdrp_cntrl_scheme_template(
        VarFactory(),
        QVFlag_val_k=qv_flag,
        VFlag_val_k=v_flag,
        mq=mq,
    ).block
    block.init_eqs[block.in_vars[0]] = Const(q0)  # Qout0
    block.init_eqs[block.in_vars[1]] = Const(e0)  # Emag0
    block.init_eqs[block.in_vars[2]] = Const(v0)  # Vt0

    values: dict[int, float] = initialized_values(block)
    expected_states: int = 3 if v_flag else 2
    assert len(block.state_vars) == expected_states
    assert len(block.diff_vars) == expected_states
    assert len(block.algebraic_vars) == len(block.algebraic_eqs)
    assert values[block.out_vars[0].uid] == pytest.approx(e0, abs=1e-12)
    expected_vref0: float = (v0 if v_flag else e0) + (mq * q0 if qv_flag else 0.0)
    assert values[block.out_vars[1].uid] == pytest.approx(expected_vref0, abs=1e-12)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.state_eqs], 0.0, atol=1e-12)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.algebraic_eqs], 0.0, atol=1e-12)


@pytest.mark.parametrize('frequency', (0.1, 1.0, 5.0))
def test_q_vdrp_cntrl_scheme_pi_frequency_response(frequency: float) -> None:
    """With VFlag=True, Vmeas -> Edroop matches -(kpv + kiv/s) / (1 + s*Tvf).

    :param frequency: Sinusoidal test frequency in hertz.
    :return: None.
    """
    tvf: float = 0.04
    kpv: float = 0.2
    kiv: float = 4.0
    block: Block = build_regfma1_q_vdrp_cntrl_scheme_template(
        VarFactory(),
        Tr=0.01,
        Tvf=tvf,
        VFlag_val_k=True,
        kpv=kpv,
        kiv=kiv,
    ).block
    values: dict[int, float] = initialized_values(block)

    # Move Vmeas (in_vars[4]) to position 0 for linearized_response.
    block.in_vars[0], block.in_vars[4] = block.in_vars[4], block.in_vars[0]
    s: complex = 2j * np.pi * frequency
    expected: complex = -(kpv + kiv / s) / (1.0 + s * tvf)
    assert linearized_response(block, values, 1.0, frequency) == pytest.approx(
        expected,
        rel=1e-5,
        abs=1e-8,
    )


@pytest.mark.parametrize('frequency', (0.1, 1.0, 5.0))
def test_q_vdrp_cntrl_scheme_droop_only_frequency_response(frequency: float) -> None:
    """With VFlag=False, Qmeas -> Edroop matches -mq / (1 + s*Tr).

    :param frequency: Sinusoidal test frequency in hertz.
    :return: None.
    """
    tr: float = 0.03
    mq: float = 0.07
    block: Block = build_regfma1_q_vdrp_cntrl_scheme_template(
        VarFactory(),
        Tr=tr,
        VFlag_val_k=False,
        mq=mq,
    ).block
    values: dict[int, float] = initialized_values(block)

    # Move Qmeas (in_vars[3]) to position 0 for linearized_response.
    block.in_vars[0], block.in_vars[3] = block.in_vars[3], block.in_vars[0]
    s: complex = 2j * np.pi * frequency
    expected: complex = -mq / (1.0 + s * tr)
    assert linearized_response(block, values, 0.0, frequency) == pytest.approx(
        expected,
        rel=1e-5,
        abs=1e-8,
    )


def test_q_vdrp_cntrl_scheme_limits() -> None:
    """Edroop saturates at EMax and EMin in direct droop mode.

    :return: None.
    """
    block: Block = build_regfma1_q_vdrp_cntrl_scheme_template(
        VarFactory(),
        Tr=0.0,
        Tvf=0.0,
        EMax=1.1,
        EMin=0.8,
        VFlag_val_k=False,
    ).block
    values: dict[int, float] = initialized_values(block)
    states: np.ndarray = np.asarray([values[v.uid] for v in block.state_vars])

    # Move Vref (in_vars[5]) to position 0 for evaluate_controller.
    block.in_vars[0], block.in_vars[5] = block.in_vars[5], block.in_vars[0]
    _, out_high = evaluate_controller(block, values, states, 1.5)
    _, out_low = evaluate_controller(block, values, states, 0.5)
    assert out_high == pytest.approx(1.1, abs=1e-12)
    assert out_low == pytest.approx(0.8, abs=1e-12)

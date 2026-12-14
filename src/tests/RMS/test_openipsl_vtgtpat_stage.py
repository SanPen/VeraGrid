# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Functional checks for OpenIPSL VTGTPATStage template."""
from __future__ import annotations

import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.protection_relays.frqtpat_stage import ZeroDelayTrip
from VeraGridEngine.Templates.Rms.protection_relays.vtgtpat_stage import build_vtgtpat_stage_template
from VeraGridEngine.Utils.Symbolic.block import Block
from tests.RMS.test_native_turbine_governors import initialized_values
from tests.RMS.test_openipsl_frqtpat_stage import _build_stage_runtime, _eval_trip


def test_vtgtpat_stage_equilibrium() -> None:
    """Default VTGTPATStage initializes at equilibrium with trip = 0."""
    block: Block = build_vtgtpat_stage_template(VarFactory()).block
    values: dict[int, float] = initialized_values(block)
    for var, expr in block.mode_dict.items():
        values[var.uid] = float(expr.eval_uid(values))
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.algebraic_eqs], 0.0, atol=1e-12)
    assert values[block.out_vars[0].uid] == pytest.approx(0.0)


def test_vtgtpat_stage_immediate_and_next_step_modes() -> None:
    """Immediate trips at once and NextStep trips after tStep when TP=TB=0."""
    vf_imm: VarFactory = VarFactory()
    block_imm: Block = build_vtgtpat_stage_template(
        vf_imm, VL=0.85, VU=1.15, TP=0.0, TB=0.0, zeroDelayTrip=ZeroDelayTrip.Immediate,
    ).block
    prob_imm, upd_imm = _build_stage_runtime(vf_imm, block_imm)
    state_imm: np.ndarray = prob_imm.get_x0().copy()
    params_imm: np.ndarray = prob_imm.event_params_values.copy()
    upd_imm.update(0.0, state_imm, params_imm)
    state_imm[prob_imm.get_var_idx(block_imm.in_vars[0])] = 0.7
    upd_imm.update(0.01, state_imm, params_imm)
    assert _eval_trip(block_imm, prob_imm, state_imm, params_imm) == pytest.approx(1.0)

    vf_next: VarFactory = VarFactory()
    block_next: Block = build_vtgtpat_stage_template(
        vf_next, VL=0.85, VU=1.15, TP=0.0, TB=0.0, zeroDelayTrip=ZeroDelayTrip.NextStep, tStep=0.02,
    ).block
    prob_next, upd_next = _build_stage_runtime(vf_next, block_next)
    state_next: np.ndarray = prob_next.get_x0().copy()
    params_next: np.ndarray = prob_next.event_params_values.copy()
    upd_next.update(0.0, state_next, params_next)
    state_next[prob_next.get_var_idx(block_next.in_vars[0])] = 1.25
    upd_next.update(0.01, state_next, params_next)
    assert _eval_trip(block_next, prob_next, state_next, params_next) == pytest.approx(0.0)
    upd_next.update(0.02, state_next, params_next)
    assert _eval_trip(block_next, prob_next, state_next, params_next) == pytest.approx(1.0)

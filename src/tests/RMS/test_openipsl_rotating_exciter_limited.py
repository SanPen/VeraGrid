# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Functional checks for the OpenIPSL RotatingExciterLimited template."""
from __future__ import annotations

import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.excitation_systems.rotating_exciter_limited import (
    build_rotating_exciter_limited_template,
)
from VeraGridEngine.Utils.Symbolic.block import Block
from tests.RMS.test_native_turbine_governors import (
    evaluate_controller,
    initialized_values,
    linearized_response,
)


def test_rotating_exciter_limited_equilibrium_and_response() -> None:
    """Limited exciter initializes at equilibrium and matches linear transfer in interior."""
    t_e: float = 0.8
    k_e: float = 1.0
    block: Block = build_rotating_exciter_limited_template(
        VarFactory(), T_E=t_e, K_E=k_e, Efd0=1.0,
    ).block
    values: dict[int, float] = initialized_values(block)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.state_eqs], 0.0, atol=1e-12)
    s: complex = 2j * np.pi * 0.5
    expected: complex = 1.0 / (k_e + s * t_e)
    assert linearized_response(block, values, values[block.in_vars[0].uid], 0.5) == pytest.approx(
        expected, rel=1e-6, abs=1e-9,
    )


def test_rotating_exciter_limited_non_windup_zero_stop() -> None:
    """At EFD = 0, negative forcing is blocked while positive forcing recovers immediately."""
    t_e: float = 0.5
    block: Block = build_rotating_exciter_limited_template(
        VarFactory(), T_E=t_e, Efd0=0.0,
    ).block
    values: dict[int, float] = initialized_values(block)
    zero_state: np.ndarray = np.array([0.0])

    deriv_neg: np.ndarray
    out_neg: float
    deriv_neg, out_neg = evaluate_controller(block, values, zero_state, -2.0)
    assert out_neg == pytest.approx(0.0)
    assert deriv_neg[0] == pytest.approx(0.0, abs=1e-12)

    deriv_pos: np.ndarray
    out_pos: float
    deriv_pos, out_pos = evaluate_controller(block, values, zero_state, 2.0)
    assert out_pos == pytest.approx(0.0)
    assert deriv_pos[0] == pytest.approx(2.0 / t_e, rel=1e-9)

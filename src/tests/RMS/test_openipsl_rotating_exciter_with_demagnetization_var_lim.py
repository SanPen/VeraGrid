# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Functional checks for the OpenIPSL RotatingExciterWithDemagnetizationVarLim template."""
from __future__ import annotations

import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.excitation_systems.rotating_exciter_with_demagnetization_var_lim import (
    build_rotating_exciter_with_demagnetization_var_lim_template,
)
from VeraGridEngine.Utils.Symbolic.block import Block
from tests.RMS.test_native_turbine_governors import initialized_values, linearized_response


def test_rotating_exciter_demag_var_lim_equilibrium_and_response() -> None:
    """Variable-limit exciter initializes at equilibrium and matches interior transfer."""
    t_e: float = 0.8
    k_e: float = 1.0
    k_d: float = 0.48
    block: Block = build_rotating_exciter_with_demagnetization_var_lim_template(
        VarFactory(), T_E=t_e, K_E=k_e, K_D=k_d, Efd0=1.0,
    ).block
    values: dict[int, float] = initialized_values(block)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.state_eqs], 0.0, atol=1e-12)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.algebraic_eqs], 0.0, atol=1e-12)
    s: complex = 2j * np.pi * 0.5
    expected: complex = 1.0 / (k_e + s * t_e)
    assert linearized_response(block, values, values[block.in_vars[0].uid], 0.5) == pytest.approx(
        expected, rel=1e-6, abs=1e-9,
    )


def test_rotating_exciter_demag_var_lim_tracks_bounds() -> None:
    """Output clamps to variable bounds and state derivative blocks outward motion."""
    t_e: float = 0.5
    k_e: float = 1.0
    k_d: float = 0.4
    block: Block = build_rotating_exciter_with_demagnetization_var_lim_template(
        VarFactory(), T_E=t_e, K_E=k_e, K_D=k_d, Efd0=2.0,
    ).block
    values: dict[int, float] = initialized_values(block)

    # Tighten outMax to 1.5 while state is at 2.0: output clamps to 1.5,
    # and positive net forcing is blocked by anti-windup.
    bindings_upper: dict[int, float] = dict(values)
    bindings_upper[block.in_vars[3].uid] = 1.5
    bindings_upper[block.in_vars[0].uid] = 5.0
    for eq in block.algebraic_eqs:
        bindings_upper[eq.left.uid] = eq.right.eval_uid(bindings_upper)
    assert bindings_upper[block.out_vars[0].uid] == pytest.approx(1.5)
    assert block.state_eqs[0].eval_uid(bindings_upper) == pytest.approx(0.0, abs=1e-12)

    # Negative net forcing at the upper stop recovers inward.
    bindings_recover: dict[int, float] = dict(bindings_upper)
    bindings_recover[block.in_vars[0].uid] = 0.0
    for eq in block.algebraic_eqs:
        bindings_recover[eq.left.uid] = eq.right.eval_uid(bindings_recover)
    v_fe_val: float = bindings_recover[block.out_vars[1].uid]
    assert block.state_eqs[0].eval_uid(bindings_recover) == pytest.approx(-v_fe_val / t_e, rel=1e-9)

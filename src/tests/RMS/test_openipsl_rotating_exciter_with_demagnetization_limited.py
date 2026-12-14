# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Functional checks for the OpenIPSL RotatingExciterWithDemagnetizationLimited template."""
from __future__ import annotations

import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.excitation_systems.rotating_exciter_with_demagnetization_limited import (
    build_rotating_exciter_with_demagnetization_limited_template,
)
from VeraGridEngine.Utils.Symbolic.block import Block
from tests.RMS.test_native_turbine_governors import initialized_values, linearized_response


def test_rotating_exciter_demag_limited_equilibrium_and_response() -> None:
    """Limited exciter with demagnetization initializes cleanly and matches interior transfer."""
    t_e: float = 0.8
    k_e: float = 1.0
    k_d: float = 0.48
    block: Block = build_rotating_exciter_with_demagnetization_limited_template(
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


def test_rotating_exciter_demag_limited_zero_stop_with_demag() -> None:
    """At EFD = 0 with positive XADIFD, negative net forcing is blocked and positive forcing recovers."""
    t_e: float = 0.5
    k_d: float = 0.4
    xadifd: float = 1.5
    block: Block = build_rotating_exciter_with_demagnetization_limited_template(
        VarFactory(), T_E=t_e, K_D=k_d, Efd0=0.0,
    ).block
    values: dict[int, float] = initialized_values(block)

    bindings_neg: dict[int, float] = dict(values)
    bindings_neg[block.in_vars[0].uid] = 0.0
    bindings_neg[block.in_vars[1].uid] = xadifd
    for eq in block.algebraic_eqs:
        bindings_neg[eq.left.uid] = eq.right.eval_uid(bindings_neg)
    assert bindings_neg[block.out_vars[1].uid] == pytest.approx(k_d * xadifd)
    assert block.state_eqs[0].eval_uid(bindings_neg) == pytest.approx(0.0, abs=1e-12)

    bindings_pos: dict[int, float] = dict(values)
    bindings_pos[block.in_vars[0].uid] = 2.0 * k_d * xadifd
    bindings_pos[block.in_vars[1].uid] = xadifd
    for eq in block.algebraic_eqs:
        bindings_pos[eq.left.uid] = eq.right.eval_uid(bindings_pos)
    assert block.state_eqs[0].eval_uid(bindings_pos) == pytest.approx((k_d * xadifd) / t_e, rel=1e-9)

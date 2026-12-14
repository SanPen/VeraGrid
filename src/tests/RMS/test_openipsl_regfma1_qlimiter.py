# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Tests for the REGFMA1 Qlimiter template."""
from __future__ import annotations

import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.converters.regfma1_qlimiter import build_regfma1_qlimiter_template
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import BinOp, Var
from tests.RMS.test_native_turbine_governors import initialized_values


def test_qlimiter_equilibrium() -> None:
    """Default Qlimiter initializes at equilibrium with zero state derivatives and output.

    :return: None.
    """
    block: Block = build_regfma1_qlimiter_template(VarFactory()).block
    values: dict[int, float] = initialized_values(block)
    assert len(block.state_vars) == 2
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.state_eqs], 0.0, atol=1e-12)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.algebraic_eqs], 0.0, atol=1e-12)
    assert values[block.out_vars[0].uid] == pytest.approx(0.0, abs=1e-12)


def test_qlimiter_deadzone_and_overload_branches() -> None:
    """Qlimiter output is zero inside [Qmin, Qmax] and activates outside the bounds.

    :return: None.
    """
    q_max: float = 0.44
    q_min: float = -0.44
    kp: float = 2.0
    ki: float = 10.0
    block: Block = build_regfma1_qlimiter_template(
        VarFactory(),
        Qmax=q_max,
        Qmin=q_min,
        kpqmax=kp,
        kiqmax=ki,
    ).block
    base: dict[int, float] = initialized_values(block)
    out_eq: BinOp = block.algebraic_eqs[0]
    assert isinstance(out_eq, BinOp) and isinstance(out_eq.left, Var)

    # Inside [Qmin, Qmax]: both integrators freeze at 0 and Qlim_out = 0.
    inside: dict[int, float] = dict(base)
    inside[block.in_vars[0].uid] = 0.2
    assert [float(eq.eval_uid(inside)) for eq in block.state_eqs] == pytest.approx([0.0, 0.0], abs=1e-12)
    assert float(out_eq.right.eval_uid(inside)) == pytest.approx(0.0, abs=1e-12)

    # Above Qmax: upper branch activates.
    over: dict[int, float] = dict(base)
    over[block.in_vars[0].uid] = 0.64
    deriv_over: list[float] = [float(eq.eval_uid(over)) for eq in block.state_eqs]
    assert deriv_over[0] == pytest.approx(ki * (q_max - 0.64), rel=1e-12)
    assert deriv_over[1] == pytest.approx(0.0, abs=1e-12)
    assert float(out_eq.right.eval_uid(over)) == pytest.approx(kp * (q_max - 0.64), rel=1e-12)

    # Below Qmin: lower branch activates.
    under: dict[int, float] = dict(base)
    under[block.in_vars[0].uid] = -0.64
    deriv_under: list[float] = [float(eq.eval_uid(under)) for eq in block.state_eqs]
    assert deriv_under[0] == pytest.approx(0.0, abs=1e-12)
    assert deriv_under[1] == pytest.approx(ki * (q_min - (-0.64)), rel=1e-12)
    assert float(out_eq.right.eval_uid(under)) == pytest.approx(kp * (q_min - (-0.64)), rel=1e-12)

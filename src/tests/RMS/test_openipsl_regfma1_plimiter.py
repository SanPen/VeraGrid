# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Tests for the REGFMA1 Plimiter template."""
from __future__ import annotations

import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.converters.regfma1_plimiter import build_regfma1_plimiter_template
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import BinOp, Var
from tests.RMS.test_native_turbine_governors import initialized_values


def test_plimiter_equilibrium() -> None:
    """Default Plimiter initializes at equilibrium with zero state derivatives and output.

    :return: None.
    """
    block: Block = build_regfma1_plimiter_template(VarFactory()).block
    values: dict[int, float] = initialized_values(block)
    assert len(block.state_vars) == 2
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.state_eqs], 0.0, atol=1e-12)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.algebraic_eqs], 0.0, atol=1e-12)
    assert values[block.out_vars[0].uid] == pytest.approx(0.0, abs=1e-12)


def test_plimiter_deadzone_and_overload_branches() -> None:
    """Plimiter output is zero inside [Pmin, Pmax] and activates outside the bounds.

    :return: None.
    """
    p_max: float = 0.9
    p_min: float = -0.2
    kp: float = 0.05
    ki: float = 0.2
    block: Block = build_regfma1_plimiter_template(
        VarFactory(),
        Pmax=p_max,
        Pmin=p_min,
        kppmax=kp,
        kipmax=ki,
    ).block
    base: dict[int, float] = initialized_values(block)
    out_eq: BinOp = block.algebraic_eqs[0]
    assert isinstance(out_eq, BinOp) and isinstance(out_eq.left, Var)

    # Inside [Pmin, Pmax]: both integrators freeze at 0 and Plim_out = 0.
    inside: dict[int, float] = dict(base)
    inside[block.in_vars[0].uid] = 0.5
    assert [float(eq.eval_uid(inside)) for eq in block.state_eqs] == pytest.approx([0.0, 0.0], abs=1e-12)
    assert float(out_eq.right.eval_uid(inside)) == pytest.approx(0.0, abs=1e-12)

    # Above Pmax: upper branch integrates negatively and produces kp*(Pmax - Pfilt) < 0.
    over: dict[int, float] = dict(base)
    over[block.in_vars[0].uid] = 1.1
    deriv_over: list[float] = [float(eq.eval_uid(over)) for eq in block.state_eqs]
    assert deriv_over[0] == pytest.approx(ki * (p_max - 1.1), rel=1e-12)
    assert deriv_over[1] == pytest.approx(0.0, abs=1e-12)
    assert float(out_eq.right.eval_uid(over)) == pytest.approx(kp * (p_max - 1.1), rel=1e-12)

    # Below Pmin: lower branch integrates positively and produces kp*(Pmin - Pfilt) > 0.
    under: dict[int, float] = dict(base)
    under[block.in_vars[0].uid] = -0.5
    deriv_under: list[float] = [float(eq.eval_uid(under)) for eq in block.state_eqs]
    assert deriv_under[0] == pytest.approx(0.0, abs=1e-12)
    assert deriv_under[1] == pytest.approx(ki * (p_min - (-0.5)), rel=1e-12)
    assert float(out_eq.right.eval_uid(under)) == pytest.approx(kp * (p_min - (-0.5)), rel=1e-12)

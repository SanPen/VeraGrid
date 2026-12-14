# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Functional tests for GE Type 3 exciter limiter (lim_exc_s1)."""
from __future__ import annotations

import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.wind_generation.ge_type3_lim_exc_s1 import (
    LimExcS1Mode,
    build_ge_type3_lim_exc_s1_template,
)
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import BinOp, Var
from tests.RMS.test_native_turbine_governors import initialized_values


def _eval_lim_exc_s1(
        block: Block,
        values: dict[int, float],
        efd: float,
        vt: float,
        vref: float,
) -> float:
    """Evaluate ``lim_exc_s1`` output for given ``(Efd, Vt, Vref)`` inputs.

    :param block: Limiter symbolic block.
    :param values: Initialized parameter bindings.
    :param efd: Excitation voltage input.
    :param vt: Terminal voltage input.
    :param vref: Reference voltage input.
    :return: Output ``y``.
    """
    bindings: dict[int, float] = dict(values)
    bindings[block.in_vars[0].uid] = efd
    bindings[block.in_vars[1].uid] = vt
    bindings[block.in_vars[2].uid] = vref
    for equation in block.algebraic_eqs:
        assert isinstance(equation, BinOp) and equation.op == '-' and isinstance(equation.left, Var)
        bindings[equation.left.uid] = equation.right.eval_uid(bindings)
    return bindings[block.out_vars[0].uid]


def test_lim_exc_s1_default_equilibrium() -> None:
    """Default template builds and satisfies equilibrium residuals."""
    block: Block = build_ge_type3_lim_exc_s1_template(VarFactory()).block
    values: dict[int, float] = initialized_values(block)
    assert len(block.state_vars) == 0
    assert len(block.algebraic_vars) == len(block.algebraic_eqs)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.algebraic_eqs], 0.0, atol=1e-12)
    assert values[block.out_vars[0].uid] == pytest.approx(0.0)


@pytest.mark.parametrize(
    'efd,vt,vref,expected',
    (
        (1.0, 1.0, 0.25, 0.25),      # Inside [-0.5, 1.5] around Vt=1.0 -> pass through
        (1.6, 1.0, 0.25, 0.0),       # Above upper limit with positive Vref -> blocked
        (1.5, 1.0, 0.25, 0.0),       # At upper limit with positive Vref -> blocked
        (1.6, 1.0, -0.25, -0.25),    # Above upper limit with negative Vref -> recovers
        (0.4, 1.0, -0.25, 0.0),      # Below lower limit with negative Vref -> blocked
        (0.5, 1.0, -0.25, 0.0),      # At lower limit with negative Vref -> blocked
        (0.4, 1.0, 0.25, 0.25),      # Below lower limit with positive Vref -> recovers
    ),
)
def test_lim_exc_s1_anti_windup_gate(efd: float, vt: float, vref: float, expected: float) -> None:
    """Mode 1 blocks outward drive at or beyond limits and allows recovery."""
    block: Block = build_ge_type3_lim_exc_s1_template(
        VarFactory(), xiqmin=-0.5, xiqmax=0.5, typpe=LimExcS1Mode.ANTI_WINDUP_GATE,
    ).block
    values: dict[int, float] = initialized_values(block)
    assert _eval_lim_exc_s1(block, values, efd, vt, vref) == pytest.approx(expected)


@pytest.mark.parametrize(
    'vt,vref,expected',
    (
        (1.0, 1.2, 1.2),
        (1.0, 2.0, 1.5),
        (1.0, 0.1, 0.5),
    ),
)
def test_lim_exc_s1_terminal_saturation(vt: float, vref: float, expected: float) -> None:
    """Mode 2 saturates Vref to [Vt + xiqmin, Vt + xiqmax]."""
    block: Block = build_ge_type3_lim_exc_s1_template(
        VarFactory(), xiqmin=-0.5, xiqmax=0.5, typpe=2,
    ).block
    values: dict[int, float] = initialized_values(block)
    assert _eval_lim_exc_s1(block, values, 0.0, vt, vref) == pytest.approx(expected)


def test_lim_exc_s1_disabled_mode() -> None:
    """Mode 0 always outputs zero."""
    block: Block = build_ge_type3_lim_exc_s1_template(VarFactory(), typpe=0).block
    values: dict[int, float] = initialized_values(block)
    assert _eval_lim_exc_s1(block, values, 1.0, 1.0, 3.0) == pytest.approx(0.0)

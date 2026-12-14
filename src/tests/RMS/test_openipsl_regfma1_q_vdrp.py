# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Tests for the REGFMA1 QVdrp template."""
from __future__ import annotations

import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.converters.regfma1_q_vdrp import build_regfma1_q_vdrp_template
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import BinOp, Var
from tests.RMS.test_native_turbine_governors import initialized_values


def test_q_vdrp_equilibrium() -> None:
    """Default template builds and satisfies algebraic equilibrium at initialization.

    :return: None.
    """
    block: Block = build_regfma1_q_vdrp_template(VarFactory()).block
    values: dict[int, float] = initialized_values(block)
    assert len(block.state_vars) == 0
    assert len(block.algebraic_vars) == len(block.algebraic_eqs)
    assert values[block.out_vars[0].uid] == pytest.approx(1.0, abs=1e-12)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.algebraic_eqs], 0.0, atol=1e-12)


def test_q_vdrp_droop_law() -> None:
    """Output equals Vref + k*(Qref - Qfilt) + Qlim.

    :return: None.
    """
    k: float = 0.08
    block: Block = build_regfma1_q_vdrp_template(VarFactory(), k=k).block
    bindings: dict[int, float] = initialized_values(block)
    bindings[block.in_vars[0].uid] = 0.25  # Qref
    bindings[block.in_vars[1].uid] = 0.10  # Qfilt
    bindings[block.in_vars[2].uid] = 1.02  # Vref
    bindings[block.in_vars[3].uid] = -0.01  # Qlim

    for equation in block.algebraic_eqs:
        assert isinstance(equation, BinOp) and equation.op == '-' and isinstance(equation.left, Var)
        bindings[equation.left.uid] = float(equation.right.eval_uid(bindings))

    expected: float = 1.02 + k * (0.25 - 0.10) - 0.01
    assert bindings[block.out_vars[0].uid] == pytest.approx(expected, rel=1e-12, abs=1e-12)

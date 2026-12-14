# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Functional checks for OpenIPSL Dyn_wye_3Ph_balanced three-phase load template."""
from __future__ import annotations

import math
import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.three_phase.dyn_wye_3ph_balanced import (
    build_dyn_wye_3ph_balanced_template,
)
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import BinOp, Var
from VeraGridEngine.enumerations import DeviceType
from tests.RMS.test_native_turbine_governors import initialized_values


def _solve_algebraic(block: Block, bindings: dict[int, float]) -> dict[int, float]:
    """Evaluate explicit ``var - expr`` algebraic equations into ``bindings``.

    :param block: Algebraic block to evaluate.
    :param bindings: Initialized parameter and input bindings.
    :return: Updated variable bindings indexed by UID.
    """
    solved: dict[int, float] = dict(bindings)
    for _ in range(len(block.algebraic_eqs) + 1):
        for eq in block.algebraic_eqs:
            assert isinstance(eq, BinOp) and eq.op == "-" and isinstance(eq.left, Var)
            solved[eq.left.uid] = float(eq.right.eval_uid(solved))
    return solved


def test_dyn_wye_3ph_balanced_equilibrium() -> None:
    """Default template builds cleanly and satisfies algebraic equilibrium."""
    template: RmsModelTemplate = build_dyn_wye_3ph_balanced_template(
        VarFactory(), P0=3.6e6, Q0=1.2e6,
    )
    assert template.tpe == DeviceType.LoadDevice
    block: Block = template.block
    assert len(block.state_vars) == 0
    assert len(block.algebraic_vars) == len(block.algebraic_eqs) == 12
    values: dict[int, float] = initialized_values(block)
    residuals: list[float] = [float(eq.eval_uid(values)) for eq in block.algebraic_eqs]
    np.testing.assert_allclose(residuals, 0.0, atol=1e-12)


def test_dyn_wye_3ph_balanced_equal_phase_split() -> None:
    """Each phase consumes P_in * S_p / 3 and Q_in * S_p / 3 at off-nominal voltages."""
    s_b: float = 100e6
    s_p: float = s_b / 3.0
    block: Block = build_dyn_wye_3ph_balanced_template(
        VarFactory(), P0=3.0e6, Q0=0.9e6, S_b=s_b,
    ).block
    bindings: dict[int, float] = initialized_values(block)

    p_in_pu: float = 0.24
    q_in_pu: float = -0.06
    v_a: complex = 1.02 * complex(math.cos(0.1), math.sin(0.1))
    v_b: complex = 0.96 * complex(math.cos(-2.05), math.sin(-2.05))
    v_c: complex = 0.99 * complex(math.cos(2.15), math.sin(2.15))

    for var, val in zip(
        block.in_vars,
        (p_in_pu, q_in_pu, v_a.real, v_a.imag, v_b.real, v_b.imag, v_c.real, v_c.imag),
    ):
        bindings[var.uid] = val

    solved: dict[int, float] = _solve_algebraic(block, bindings)
    ir_a, ii_a, ir_b, ii_b, ir_c, ii_c = (solved[v.uid] for v in block.out_vars)
    s_a: complex = v_a * complex(ir_a, -ii_a) * s_p
    s_b_calc: complex = v_b * complex(ir_b, -ii_b) * s_p
    s_c: complex = v_c * complex(ir_c, -ii_c) * s_p

    expected_p_phase: float = p_in_pu * s_p / 3.0
    expected_q_phase: float = q_in_pu * s_p / 3.0
    for s_phase in (s_a, s_b_calc, s_c):
        assert s_phase.real == pytest.approx(expected_p_phase, rel=1e-12)
        assert s_phase.imag == pytest.approx(expected_q_phase, rel=1e-12)

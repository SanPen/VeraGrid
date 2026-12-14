# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Functional checks for OpenIPSL Dyn_wye_3Ph_unbalanced three-phase load template."""
from __future__ import annotations

import math
import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.three_phase.dyn_wye_3ph_unbalanced import (
    build_dyn_wye_3ph_unbalanced_template,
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


def test_dyn_wye_3ph_unbalanced_equilibrium() -> None:
    """Default template builds cleanly and satisfies algebraic equilibrium."""
    template: RmsModelTemplate = build_dyn_wye_3ph_unbalanced_template(
        VarFactory(),
        P0_a=1.1e6, Q0_a=0.2e6,
        P0_b=1.8e6, Q0_b=-0.3e6,
        P0_c=2.4e6, Q0_c=0.5e6,
    )
    assert template.tpe == DeviceType.LoadDevice
    block: Block = template.block
    assert len(block.state_vars) == 0
    assert len(block.algebraic_vars) == len(block.algebraic_eqs) == 12
    values: dict[int, float] = initialized_values(block)
    residuals: list[float] = [float(eq.eval_uid(values)) for eq in block.algebraic_eqs]
    np.testing.assert_allclose(residuals, 0.0, atol=1e-12)


def test_dyn_wye_3ph_unbalanced_independent_phases() -> None:
    """Each phase independently tracks P_in[k] * S_p and Q_in[k] * S_p."""
    s_b: float = 100e6
    s_p: float = s_b / 3.0
    block: Block = build_dyn_wye_3ph_unbalanced_template(VarFactory(), S_b=s_b).block
    bindings: dict[int, float] = initialized_values(block)

    p_in_vals: tuple[float, float, float] = (0.09, 0.15, 0.04)
    q_in_vals: tuple[float, float, float] = (0.02, -0.05, 0.01)
    v_a: complex = 0.98 * complex(math.cos(0.05), math.sin(0.05))
    v_b: complex = 1.03 * complex(math.cos(-2.1), math.sin(-2.1))
    v_c: complex = 0.95 * complex(math.cos(2.0), math.sin(2.0))

    in_vals: tuple[float, ...] = (
        p_in_vals[0], p_in_vals[1], p_in_vals[2],
        q_in_vals[0], q_in_vals[1], q_in_vals[2],
        v_a.real, v_a.imag, v_b.real, v_b.imag, v_c.real, v_c.imag,
    )
    for var, val in zip(block.in_vars, in_vals):
        bindings[var.uid] = val

    solved: dict[int, float] = _solve_algebraic(block, bindings)
    ir_a, ii_a, ir_b, ii_b, ir_c, ii_c = (solved[v.uid] for v in block.out_vars)
    s_phases: tuple[complex, complex, complex] = (
        v_a * complex(ir_a, -ii_a) * s_p,
        v_b * complex(ir_b, -ii_b) * s_p,
        v_c * complex(ir_c, -ii_c) * s_p,
    )
    for idx, s_phase in enumerate(s_phases):
        assert s_phase.real == pytest.approx(p_in_vals[idx] * s_p, rel=1e-12)
        assert s_phase.imag == pytest.approx(q_in_vals[idx] * s_p, rel=1e-12)

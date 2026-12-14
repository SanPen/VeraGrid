# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Tests for OpenIPSL WienerProcessInjection native RMS template."""
from __future__ import annotations

import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.load_characteristics.wiener_process_injection import (
    build_wiener_process_injection_template,
)
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import BinOp, Var
from VeraGridEngine.Utils.procedural_logic import PeriodicSampleLogic
from tests.RMS.test_native_turbine_governors import initialized_values


def _find_time_uid(block: Block) -> int | None:
    """Locate the global-time variable UID referenced by algebraic equations.

    :param block: Symbolic block to inspect.
    :return: UID of ``glob_time`` if referenced, else ``None``.
    """
    for eq in block.algebraic_eqs:
        for var in eq.get_vars():
            if var.name == "glob_time":
                return var.uid
            else:
                pass
    return None


def _evaluate_algebraic(block: Block, bindings: dict[int, float]) -> dict[int, float]:
    """Solve explicit algebraic equations in declaration order.

    :param block: Symbolic block with explicit ``var - expr`` algebraic equations.
    :param bindings: Variable UID bindings.
    :return: Updated UID-to-value mapping.
    """
    values: dict[int, float] = dict(bindings)
    for _ in range(len(block.algebraic_eqs) + 1):
        for eq in block.algebraic_eqs:
            assert isinstance(eq, BinOp) and eq.op == "-" and isinstance(eq.left, Var)
            values[eq.left.uid] = float(eq.right.eval_uid(values))
    return values


def test_wiener_process_injection_equilibrium() -> None:
    """Default template initializes y = 0 with zero derivative and zero algebraic residuals."""
    template: RmsModelTemplate = build_wiener_process_injection_template(VarFactory())
    block: Block = template.block
    values: dict[int, float] = initialized_values(block)
    time_uid: int | None = _find_time_uid(block)
    assert time_uid is not None
    values[time_uid] = 0.0

    assert len(block.state_vars) == 1
    assert len(block.diff_vars) == 1
    assert len(block.state_eqs) == 1
    assert len(block.algebraic_vars) == len(block.algebraic_eqs)
    assert len(block.procedural_logic) == 1
    assert isinstance(block.procedural_logic[0], PeriodicSampleLogic)

    assert values[block.out_vars[0].uid] == pytest.approx(0.0)
    np.testing.assert_allclose(
        [float(eq.eval_uid(values)) for eq in block.algebraic_eqs],
        0.0,
        atol=1e-12,
    )
    np.testing.assert_allclose(
        [float(eq.eval_uid(values)) for eq in block.state_eqs],
        0.0,
        atol=1e-12,
    )


def test_wiener_process_injection_integrates_noise() -> None:
    """State derivative equals noise_gen.y and integrates linearly for constant drift."""
    block: Block = build_wiener_process_injection_template(
        VarFactory(), active_mu=1.5, active_sigma=0.0, sample_period=0.02
    ).block
    values: dict[int, float] = initialized_values(block)
    time_uid: int | None = _find_time_uid(block)
    assert time_uid is not None

    sample_var: Var = next(v for v in block.event_dict if v.name.startswith("noise_gen_sample"))
    values[sample_var.uid] = 1.5
    values[time_uid] = 0.0
    solved: dict[int, float] = _evaluate_algebraic(block, values)

    derivative: float = float(block.state_eqs[0].eval_uid(solved))
    assert derivative == pytest.approx(1.5)

    # Integrate over 5 sample intervals of dt = 0.02s -> y(0.1) = 0.15.
    y_val: float = solved[block.state_vars[0].uid]
    dt: float = 0.02
    for step_idx in range(5):
        solved[time_uid] = step_idx * dt
        solved = _evaluate_algebraic(block, solved)
        y_val += dt * float(block.state_eqs[0].eval_uid(solved))
        solved[block.state_vars[0].uid] = y_val
    assert y_val == pytest.approx(0.15)

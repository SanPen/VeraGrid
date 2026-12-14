# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Functional checks for the OpenIPSL PSS/E Load_switch RMS template."""
from __future__ import annotations

import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.load_characteristics.load_switch import (
    build_load_switch_template,
)
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import BinOp, Var
from VeraGridEngine.enumerations import DeviceType
from tests.RMS.test_native_turbine_governors import initialized_values


def _find_glob_time_uid(block: Block) -> int | None:
    """Locate the ``glob_time`` variable UID referenced in algebraic equations."""
    for equation in block.algebraic_eqs:
        for var in equation.get_vars():
            if var.name == "glob_time":
                return var.uid
            else:
                pass
    return None


def _eval_at_time(block: Block, values: dict[int, float], time_sec: float, vm: float) -> tuple[float, float]:
    """Evaluate ``(P, Q)`` at a given simulation time and voltage magnitude."""
    bindings: dict[int, float] = dict(values)
    glob_uid: int | None = _find_glob_time_uid(block)
    if glob_uid is not None:
        bindings[glob_uid] = time_sec
    else:
        pass
    bindings[block.in_vars[0].uid] = vm
    for _iteration in range(len(block.algebraic_eqs) + 1):
        for equation in block.algebraic_eqs:
            assert isinstance(equation, BinOp) and equation.op == "-" and isinstance(equation.left, Var)
            bindings[equation.left.uid] = equation.right.eval_uid(bindings)
    return bindings[block.out_vars[0].uid], bindings[block.out_vars[1].uid]


def test_openipsl_load_switch_defaults_and_equilibrium() -> None:
    """Default Load_switch template initializes at zero algebraic residual."""
    template: RmsModelTemplate = build_load_switch_template(VarFactory())
    assert template.tpe == DeviceType.LoadDevice
    block: Block = template.block
    assert len(block.algebraic_vars) == len(block.algebraic_eqs)
    values: dict[int, float] = initialized_values(block)
    glob_uid: int | None = _find_glob_time_uid(block)
    if glob_uid is not None:
        values[glob_uid] = 0.0
    else:
        pass
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.algebraic_eqs], 0.0, atol=1e-12)
    assert values[block.out_vars[0].uid] == pytest.approx(0.01)


@pytest.mark.parametrize("time_sec,is_on", [
    (0.0, False),
    (0.99, False),
    (1.0, True),
    (1.5, True),
    (2.0, False),
    (3.0, False),
])
def test_openipsl_load_switch_window(time_sec: float, is_on: bool) -> None:
    """Load is energized on [t1, t2) and disconnected (P=0, Q=0) outside."""
    block: Block = build_load_switch_template(
        VarFactory(),
        S_b=100e6,
        P_0=30e6,
        Q_0=15e6,
        v_0=1.0,
        t1=1.0,
        t2=2.0,
    ).block
    values: dict[int, float] = initialized_values(block)
    p_val, q_val = _eval_at_time(block, values, time_sec, vm=1.0)
    if is_on:
        assert p_val == pytest.approx(0.3, rel=1e-12, abs=1e-12)
        assert q_val == pytest.approx(0.15, rel=1e-12, abs=1e-12)
    else:
        assert p_val == pytest.approx(0.0, abs=1e-12)
        assert q_val == pytest.approx(0.0, abs=1e-12)

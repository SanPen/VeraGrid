# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Functional checks for the OpenIPSL PSS/E Load_ExtInput RMS template."""
from __future__ import annotations

import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.load_characteristics.load_ext_input import (
    build_load_ext_input_template,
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


def _eval_at_time(
    block: Block,
    values: dict[int, float],
    time_sec: float,
    vm: float,
    u_val: float,
) -> tuple[float, float]:
    """Evaluate ``(P, Q)`` at a given simulation time, voltage and external input ``u``."""
    bindings: dict[int, float] = dict(values)
    glob_uid: int | None = _find_glob_time_uid(block)
    if glob_uid is not None:
        bindings[glob_uid] = time_sec
    else:
        pass
    bindings[block.in_vars[0].uid] = vm
    bindings[block.in_vars[2].uid] = u_val
    for _iteration in range(len(block.algebraic_eqs) + 1):
        for equation in block.algebraic_eqs:
            assert isinstance(equation, BinOp) and equation.op == "-" and isinstance(equation.left, Var)
            bindings[equation.left.uid] = equation.right.eval_uid(bindings)
    return bindings[block.out_vars[0].uid], bindings[block.out_vars[1].uid]


def test_openipsl_load_ext_input_defaults_and_equilibrium() -> None:
    """Default Load_ExtInput template initializes cleanly at t = 0."""
    template: RmsModelTemplate = build_load_ext_input_template(VarFactory())
    assert template.tpe == DeviceType.LoadDevice
    block: Block = template.block
    assert len(block.in_vars) == 3
    assert len(block.algebraic_vars) == len(block.algebraic_eqs)
    values: dict[int, float] = initialized_values(block)
    glob_uid: int | None = _find_glob_time_uid(block)
    if glob_uid is not None:
        values[glob_uid] = 0.0
    else:
        pass
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.algebraic_eqs], 0.0, atol=1e-12)


@pytest.mark.parametrize("time_sec,u_val,pulse_expected", [
    (0.5, 0.0, 0.0),
    (1.0, 0.05, 1.0),
    (1.25, -0.02, 1.0),
    (1.5, 0.0, 1.0),
    (2.0, 0.03, 0.0),
])
def test_openipsl_load_ext_input_variation_and_u(
    time_sec: float,
    u_val: float,
    pulse_expected: float,
) -> None:
    """Timed variation (t1 <= t <= t1 + d_t) and additive input u match OpenIPSL."""
    d_p: float = 0.2
    block: Block = build_load_ext_input_template(
        VarFactory(),
        S_b=100e6,
        P_0=50e6,
        Q_0=25e6,
        v_0=1.0,
        a=complex(0.0, 0.0),
        b=complex(0.0, 0.0),
        d_P=d_p,
        t1=1.0,
        d_t=0.5,
    ).block
    values: dict[int, float] = initialized_values(block)
    p_val, q_val = _eval_at_time(block, values, time_sec, vm=1.0, u_val=u_val)
    # p0 = 0.5, q0 = 0.25 -> PF = p0 / q0 = 2.0 -> d_Q = (0.5 + 0.2) / 2.0 - 0.25 = 0.1
    expected_p: float = 0.5 + pulse_expected * d_p + u_val
    expected_q: float = 0.25 + pulse_expected * 0.1
    assert p_val == pytest.approx(expected_p, rel=1e-12, abs=1e-12)
    assert q_val == pytest.approx(expected_q, rel=1e-12, abs=1e-12)

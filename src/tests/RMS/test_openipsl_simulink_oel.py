# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Functional checks for the OpenIPSL Simulink-style Over Excitation Limiter."""
from __future__ import annotations

import math
import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.excitation_limiters.simulink_oel import build_simulink_oel_template
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import BinOp, Var
from tests.RMS.test_native_turbine_governors import initialized_values


def evaluate_oel(
    block: Block,
    values: dict[int, float],
    timer_state: float,
    ifd_value: float,
    vol_cont_value: float,
) -> tuple[float, float]:
    """Evaluate the OEL algebraic chain and timer derivative for given inputs.

    :param block: Compiled Simulink OEL block.
    :param values: Initialized parameter bindings.
    :param timer_state: Current value of the Timer integrator state.
    :param ifd_value: Field current input ``ifd``.
    :param vol_cont_value: Voltage control input ``VolContinput``.
    :return: Tuple of ``(d_timer_dt, oel_output)``.
    """
    bindings: dict[int, float] = dict(values)
    bindings[block.in_vars[0].uid] = ifd_value
    bindings[block.in_vars[1].uid] = vol_cont_value
    bindings[block.state_vars[0].uid] = timer_state
    for _ in range(len(block.algebraic_eqs) + 1):
        for equation in block.algebraic_eqs:
            assert isinstance(equation, BinOp) and equation.op == '-' and isinstance(equation.left, Var)
            bindings[equation.left.uid] = float(equation.right.eval_uid(bindings))
    derivative: float = float(block.state_eqs[0].eval_uid(bindings))
    output: float = float(bindings[block.out_vars[0].uid])
    return derivative, output


def test_simulink_oel_equilibrium() -> None:
    """Default OEL initializes as a square graph at exact equilibrium."""
    block: Block = build_simulink_oel_template(VarFactory()).block
    values: dict[int, float] = initialized_values(block)
    assert len(block.state_vars) == 1
    assert len(block.diff_vars) == 1
    assert len(block.algebraic_vars) == len(block.algebraic_eqs)
    assert len(block.in_vars) == 2
    assert len(block.out_vars) == 1
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.state_eqs], 0.0, atol=1e-12)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.algebraic_eqs], 0.0, atol=1e-12)
    assert values[block.out_vars[0].uid] == pytest.approx(1.0)


@pytest.mark.parametrize(
    'ifd_value,timer_state,expected_deriv',
    (
        (1.8, 0.5, -1.0),
        (1.9, 0.5, -1.0),
        (1.9, 0.0, 0.0),
        (1.95, 0.5, 0.0),
        (2.0, 0.5, 0.25),
        (2.4, 0.5, math.tan(0.6) * 0.4 + 0.25),
        (2.4, 10000.0, 0.0),
    ),
)
def test_simulink_oel_saturation_block_tan_and_anti_windup(
    ifd_value: float,
    timer_state: float,
    expected_deriv: float,
) -> None:
    """SaturationBlockTan piecewise law and LimIntegrator anti-windup match Modelica."""
    block: Block = build_simulink_oel_template(
        VarFactory(),
        ifd_lim=2.0,
        r=0.6,
        f=0.25,
        l1=0.0,
    ).block
    values: dict[int, float] = initialized_values(block)
    derivative: float
    _: float
    derivative, _ = evaluate_oel(block, values, timer_state, ifd_value, 1.0)
    assert derivative == pytest.approx(expected_deriv, rel=1e-12, abs=1e-12)


@pytest.mark.parametrize(
    'timer_state,ifd_value,vol_cont_value,expected_output',
    (
        (0.0, 2.5, 0.8, 0.8),
        (-0.5, 2.5, 0.8, 0.8),
        (0.1, 2.5, 0.8, -0.5),
        (0.1, 1.5, 0.2, 0.2),
        (0.1, 1.5, 0.8, 0.5),
    ),
)
def test_simulink_oel_relay_and_min_gate(
    timer_state: float,
    ifd_value: float,
    vol_cont_value: float,
    expected_output: float,
) -> None:
    """Relay switches on Timer > 0 and Min gate clamps VolContinput."""
    block: Block = build_simulink_oel_template(
        VarFactory(),
        ifd_lim=2.0,
        l1=-1.0,
    ).block
    values: dict[int, float] = initialized_values(block)
    _: float
    output: float
    _, output = evaluate_oel(block, values, timer_state, ifd_value, vol_cont_value)
    assert output == pytest.approx(expected_output, rel=1e-12, abs=1e-12)


def test_simulink_oel_parameter_validation() -> None:
    """Invalid parameters raise ValueError."""
    vf: VarFactory = VarFactory()
    with pytest.raises(ValueError):
        build_simulink_oel_template(vf, ifd_lim=float('nan'))
    with pytest.raises(ValueError):
        build_simulink_oel_template(vf, r=math.pi / 2.0)
    with pytest.raises(ValueError):
        build_simulink_oel_template(vf, l1=10000.0)
    with pytest.raises(ValueError):
        build_simulink_oel_template(vf, l1=0.0, init_oel_timer=-0.1)

# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Functional and equilibrium checks for OpenIPSL WEHGOV Governor."""
from __future__ import annotations

import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.governors.governor import WehgovFeedbackMode, build_governor_template
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Var
from tests.RMS.test_native_turbine_governors import initialized_values


def _solve_algebraic_and_eval(
    block: Block,
    values: dict[int, float],
    states: np.ndarray,
    speed: float,
) -> tuple[np.ndarray, float]:
    """Solve algebraic equations via Newton-Raphson and return state derivatives and output."""
    bindings: dict[int, float] = dict(values)
    bindings[block.in_vars[0].uid] = speed
    for var, val in zip(block.state_vars, states):
        bindings[var.uid] = float(val)

    alg_vars: list[Var] = list(block.algebraic_vars)
    n_alg: int = len(alg_vars)
    if n_alg > 0:
        x: np.ndarray = np.asarray([bindings[v.uid] for v in alg_vars], dtype=float)
        step: float = 1e-7
        for _ in range(15):
            for var, val in zip(alg_vars, x):
                bindings[var.uid] = float(val)
            res: np.ndarray = np.asarray([eq.eval_uid(bindings) for eq in block.algebraic_eqs], dtype=float)
            if np.max(np.abs(res)) < 1e-11:
                break
            else:
                pass
            jac: np.ndarray = np.zeros((n_alg, n_alg), dtype=float)
            for col in range(n_alg):
                bindings[alg_vars[col].uid] = float(x[col] + step)
                f_plus: np.ndarray = np.asarray([eq.eval_uid(bindings) for eq in block.algebraic_eqs], dtype=float)
                bindings[alg_vars[col].uid] = float(x[col] - step)
                f_minus: np.ndarray = np.asarray([eq.eval_uid(bindings) for eq in block.algebraic_eqs], dtype=float)
                bindings[alg_vars[col].uid] = float(x[col])
                jac[:, col] = (f_plus - f_minus) / (2.0 * step)
            x = x - np.linalg.solve(jac, res)
        for var, val in zip(alg_vars, x):
            bindings[var.uid] = float(val)
    else:
        pass

    derivative: np.ndarray = np.asarray([eq.eval_uid(bindings) for eq in block.state_eqs], dtype=float)
    return derivative, bindings[block.out_vars[0].uid]


def _linearized_dae_response(
    block: Block,
    values: dict[int, float],
    input_equilibrium: float,
    frequency: float,
) -> complex:
    """Compute small-signal frequency response with algebraic loop solved at each step."""
    states: np.ndarray = np.asarray([values[v.uid] for v in block.state_vars], dtype=float)
    step: float = 1e-6
    a: np.ndarray = np.zeros((states.size, states.size), dtype=float)
    c: np.ndarray = np.zeros(states.size, dtype=float)
    for col in range(states.size):
        pert: np.ndarray = np.zeros(states.size, dtype=float)
        pert[col] = step
        plus, plus_out = _solve_algebraic_and_eval(block, values, states + pert, input_equilibrium)
        minus, minus_out = _solve_algebraic_and_eval(block, values, states - pert, input_equilibrium)
        a[:, col] = (plus - minus) / (2.0 * step)
        c[col] = (plus_out - minus_out) / (2.0 * step)
    plus, plus_out = _solve_algebraic_and_eval(block, values, states, input_equilibrium + step)
    minus, minus_out = _solve_algebraic_and_eval(block, values, states, input_equilibrium - step)
    b: np.ndarray = (plus - minus) / (2.0 * step)
    d: float = (plus_out - minus_out) / (2.0 * step)
    s: complex = 2j * np.pi * frequency
    return complex(c @ np.linalg.solve(s * np.eye(states.size) - a, b) + d)


@pytest.mark.parametrize('mode', (WehgovFeedbackMode.PID_OUTPUT, WehgovFeedbackMode.GATE_AND_POWER))
def test_governor_equilibrium(mode: WehgovFeedbackMode) -> None:
    """WEHGOV Governor initializes cleanly in both M=1 and M=0 feedback modes."""
    block: Block = build_governor_template(VarFactory(), M=mode).block
    values: dict[int, float] = initialized_values(block)
    assert len(block.state_vars) == len(block.diff_vars)
    assert len(block.algebraic_vars) == len(block.algebraic_eqs)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.state_eqs], 0.0, atol=1e-12)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.algebraic_eqs], 0.0, atol=1e-12)
    # At PMECH0 = 0.5, f0 = (0.5 - 0.35) * (0.6 - 0.4) / (0.66 - 0.35) + 0.4.
    expected_sg: float = (0.5 - 0.35) * (0.6 - 0.4) / (0.66 - 0.35) + 0.4
    assert values[block.out_vars[0].uid] == pytest.approx(expected_sg)


def test_governor_upper_power_segment_uses_ninth_flow_point() -> None:
    """The last source curve segment interpolates from FLWP9 to unit flow.

    :return: None.
    """
    block: Block = build_governor_template(VarFactory()).block
    values: dict[int, float] = initialized_values(block)
    values[block.in_vars[2].uid] = .89
    state: Var = next(variable for variable in block.state_vars if variable.name.startswith('limIntegrator1_'))
    expected_flow: float = .95 + (.89 - .88) * (1. - .95) / (.9 - .88)
    assert block.init_eqs[state].eval_uid(values) == pytest.approx(expected_flow)


@pytest.mark.parametrize('frequency', (0.05, 0.4, 2.0))
def test_governor_linearized_speed_response(frequency: float) -> None:
    """Linearized SPEED-to-Gate_Position transfer matches closed-loop hydraulic actuator."""
    kp: float = 3.0
    ki: float = 0.36
    kd: float = 1.5
    td: float = 0.1
    tp: float = 0.2
    tdv: float = 0.2
    tg: float = 0.2
    r_gate: float = 1.0
    block: Block = build_governor_template(
        VarFactory(),
        M=WehgovFeedbackMode.PID_OUTPUT,
        R_PERM_GATE=r_gate,
        KP=kp,
        KI=ki,
        KD=kd,
        TD=td,
        TP=tp,
        TDV=tdv,
        Tg=tg,
    ).block
    values: dict[int, float] = initialized_values(block)
    s: complex = 2j * np.pi * frequency
    pid: complex = kp + ki / s + kd * s / (1.0 + td * s)
    speed_to_pid: complex = -pid / (1.0 + r_gate * pid)
    # Hydraulic actuator: Pilot_Valve / (1 + TP*s), then inner loop with Distribution_Valve and Gate_Position.
    pilot: complex = 1.0 / (1.0 + tp * s)
    # Gate_Position / Pilot_Valve = 1 / (TDV*Tg*s^2 + Tg*s + 1).
    hydraulic: complex = pilot / (tdv * tg * s * s + tg * s + 1.0)
    expected: complex = speed_to_pid * hydraulic
    response: complex = _linearized_dae_response(block, values, 0.0, frequency)
    assert response == pytest.approx(expected, rel=1e-5, abs=1e-7)

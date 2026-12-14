# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Functional and equilibrium tests for OpenIPSL AVRTypeII."""
from __future__ import annotations

import math
import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.excitation_systems.avr_type_ii import build_avr_type_ii_template
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Var
from VeraGridEngine.Utils.procedural_logic import ProceduralExpressionMode, ResetOnRisingEdgeLogic
from tests.RMS.test_native_tracked_fuel_governor import TrialRuntimeProblem
from tests.RMS.test_native_turbine_governors import evaluate_controller, initialized_values, linearized_response


@pytest.mark.parametrize('use_windup_guard', (True, False))
def test_avr_type_ii_equilibrium_and_vref0(use_windup_guard: bool) -> None:
    """Default AVRTypeII initializes at exact equilibrium and computes vref0."""
    block: Block = build_avr_type_ii_template(VarFactory(), useWindupGuard=use_windup_guard).block
    values: dict[int, float] = initialized_values(block)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.state_eqs], 0.0, atol=1e-12)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.algebraic_eqs], 0.0, atol=1e-12)
    vf0_val: float = 1.0
    vr10_val: float = 0.0 * vf0_val + 0.0006 * math.exp(0.9 * abs(vf0_val)) * vf0_val
    expected_vref0: float = 1.0 + vr10_val / 100.0
    assert values[block.out_vars[0].uid] == pytest.approx(vf0_val)
    assert values[block.out_vars[1].uid] == pytest.approx(expected_vref0)


@pytest.mark.parametrize('frequency', (0.05, 0.5, 3.0))
def test_avr_type_ii_linearized_response(frequency: float) -> None:
    """Small-signal vf/v response matches the closed-loop analytical transfer function."""
    ka: float = 80.0
    ta: float = 0.4
    kf: float = 0.12
    tf: float = 0.15
    ke: float = 0.5
    te: float = 0.25
    tr: float = 0.02
    ae: float = 0.0006
    be: float = 0.9
    block: Block = build_avr_type_ii_template(
        VarFactory(),
        Ka=ka,
        Ta=ta,
        Kf=kf,
        Tf=tf,
        Ke=ke,
        Te=te,
        Tr=tr,
        Ae=ae,
        Be=be,
    ).block
    values: dict[int, float] = initialized_values(block)
    s: complex = 2j * np.pi * frequency
    k_sat: float = ae * (1.0 + be * 1.0) * math.exp(be * 1.0)
    g_meas: complex = 1.0 / (1.0 + tr * s)
    g_a: complex = ka / (1.0 + ta * s)
    g_e: complex = 1.0 / (ke + k_sat + te * s)
    h_f: complex = (kf * s) / (1.0 + tf * s)
    # Forward path from -vm is g_a * g_e, feedback loop through h_f.
    expected: complex = -g_meas * (g_a * g_e) / (1.0 + g_a * g_e * h_f)
    assert linearized_response(block, values, 1.0, frequency) == pytest.approx(expected, rel=2e-6, abs=1e-8)


def test_avr_type_ii_non_windup_guard_holds_and_recovers() -> None:
    """With useWindupGuard=True, vr1 stops at vrmax and recovers immediately on reversal."""
    block: Block = build_avr_type_ii_template(
        VarFactory(),
        vrmax=4.0,
        vrmin=-4.0,
        useWindupGuard=True,
        Ka=100.0,
        Ta=0.5,
        Kf=0.0,
        Tf=0.1,
        Tr=0.0,
    ).block
    values: dict[int, float] = initialized_values(block)
    # Find vr1 state index among state_vars.
    vr1_idx: int = [i for i, v in enumerate(block.state_vars) if v.name.startswith('vr1_')][0]
    states: np.ndarray = np.asarray([values[v.uid] for v in block.state_vars])
    states[vr1_idx] = 4.0
    # Lower terminal voltage pushes vr1 outward past vrmax -> derivative blocked at 0.
    deriv_out, _ = evaluate_controller(block, values, states, 0.5)
    assert deriv_out[vr1_idx] == pytest.approx(0.0)
    # Higher terminal voltage pulls vr1 inward -> immediate negative derivative.
    deriv_in, _ = evaluate_controller(block, values, states, 1.5)
    assert deriv_in[vr1_idx] < 0.0


@pytest.mark.parametrize('mode', tuple(ProceduralExpressionMode))
@pytest.mark.parametrize('upper', (False, True))
def test_avr_type_ii_simple_lag_resets_on_reversal(mode: ProceduralExpressionMode, upper: bool) -> None:
    """Wound-up regulator memory resets to the bound when the drive reverses.

    :param mode: Procedural expression evaluator.
    :param upper: Select the upper or lower regulator limit.
    :return: None.
    """
    vf: VarFactory = VarFactory()
    block: Block = build_avr_type_ii_template(
        vf, vrmin=-1.0, vrmax=1.0, useWindupGuard=False,
        Ka=1.0, Ta=0.5, Kf=0.0, Tr=0.0).block
    bindings: dict[int, float] = initialized_values(block)
    state: Var = next(variable for variable in block.state_vars if variable.name == 'vr1_state_AVRTypeII')
    reference: Var = next(variable for variable in block.in_vars if variable.name == 'vref_AVRTypeII')
    logic: ResetOnRisingEdgeLogic = block.procedural_logic[0]
    problem: TrialRuntimeProblem = TrialRuntimeProblem(block, vf.add_var('glob_time'))
    vector: np.ndarray = np.zeros(len(problem.uid2idx_vars))
    parameters: np.ndarray = np.zeros(len(problem.uid2idx_event_params))
    for uid, index in problem.uid2idx_vars.items():
        vector[index] = bindings.get(uid, 0.0)
    for uid, index in problem.uid2idx_event_params.items():
        parameters[index] = bindings.get(uid, 0.0)
    logic.bind(problem, expression_mode=mode)
    vector[problem.uid2idx_vars[block.in_vars[0].uid]] = 1.0
    vector[problem.uid2idx_vars[reference.uid]] = 1.0
    logic.commit_boundary(0.0, vector, parameters)
    vector[problem.uid2idx_vars[state.uid]] = 2.0 if upper else -2.0
    vector[problem.uid2idx_vars[reference.uid]] = 5.0 if upper else -5.0
    logic.commit_boundary(0.01, vector, parameters)
    assert vector[problem.uid2idx_vars[state.uid]] == pytest.approx(2.0 if upper else -2.0)
    vector[problem.uid2idx_vars[reference.uid]] = 1.0
    logic.commit_boundary(0.02, vector, parameters)
    assert vector[problem.uid2idx_vars[state.uid]] == pytest.approx(1.0 if upper else -1.0)

# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Functional checks for the OpenIPSL URST5T (IEEE ST5B) template."""
from __future__ import annotations

import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.excitation_systems.urst5t import build_urst5t_template
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Var
from VeraGridEngine.Utils.procedural_logic import ProceduralExpressionMode, ResetOnRisingEdgeLogic
from tests.RMS.test_native_tracked_fuel_governor import TrialRuntimeProblem
from tests.RMS.test_native_turbine_governors import initialized_values, linearized_response


def test_urst5t_equilibrium_and_linearized_response() -> None:
    """URST5T initializes at equilibrium and matches its analytical linear transfer."""
    t_r: float = 0.025
    t_c1: float = 0.1
    t_b1: float = 0.2
    t_c2: float = 0.3
    t_b2: float = 0.6
    kr: float = 5.0
    t_1: float = 0.58
    block: Block = build_urst5t_template(
        VarFactory(), T_R=t_r, T_C1=t_c1, T_B1=t_b1, T_C2=t_c2, T_B2=t_b2, KR=kr, T_1=t_1,
    ).block
    values: dict[int, float] = initialized_values(block)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.state_eqs], 0.0, atol=1e-12)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.algebraic_eqs], 0.0, atol=1e-12)
    assert values[block.out_vars[0].uid] == pytest.approx(1.0)

    freq: float = 0.5
    s: complex = 2j * np.pi * freq
    expected: complex = (
        -kr
        / (1.0 + s * t_r)
        * (1.0 + s * t_c1) / (1.0 + s * t_b1)
        * (1.0 + s * t_c2) / (1.0 + s * t_b2)
        / (1.0 + s * t_1)
    )
    assert linearized_response(block, values, 1.0, freq) == pytest.approx(expected, rel=1e-5, abs=1e-8)


def test_urst5t_vt_scaled_firing_limits() -> None:
    """Firing lag output clamps to V_RMAX * VT and V_RMIN * VT."""
    k_c: float = 0.3
    xadifd: float = 1.0
    block: Block = build_urst5t_template(
        VarFactory(), T_1=0.0, V_RMAX=2.0, V_RMIN=-1.5, K_C=k_c,
    ).block
    values: dict[int, float] = initialized_values(block)

    # With VT = 0.5, upper firing limit is 2.0 * 0.5 = 1.0.
    bindings: dict[int, float] = dict(values)
    bindings[block.in_vars[0].uid] = 0.0
    bindings[block.in_vars[4].uid] = xadifd
    bindings[block.in_vars[6].uid] = 0.5
    for eq in block.algebraic_eqs:
        bindings[eq.left.uid] = eq.right.eval_uid(bindings)
    assert bindings[block.out_vars[0].uid] == pytest.approx(1.0 - k_c * xadifd)


@pytest.mark.parametrize('mode', tuple(ProceduralExpressionMode))
@pytest.mark.parametrize('upper', (False, True))
def test_urst5t_firing_memory_resets_on_reversal(mode: ProceduralExpressionMode, upper: bool) -> None:
    """A moving terminal limit clips the output and resets wound-up memory on reversal.

    :param mode: Compiled or interpreted procedural evaluator.
    :param upper: Exercise the upper or lower capability limit.
    :return: None.
    """
    vf: VarFactory = VarFactory()
    block: Block = build_urst5t_template(vf, T_1=.5, V_RMAX=2., V_RMIN=-2.).block
    bindings: dict[int, float] = initialized_values(block)
    state: Var = next(variable for variable in block.state_vars if variable.name == 'FiringLagState_URST5T')
    output: Var = next(variable for variable in block.algebraic_vars if variable.name == 'FiringLag_URST5T')
    demand: Var = next(variable for variable in block.algebraic_vars if variable.name == 'VrLimited_URST5T')
    logic: ResetOnRisingEdgeLogic = block.procedural_logic[0]
    problem: TrialRuntimeProblem = TrialRuntimeProblem(block, vf.add_var('glob_time'))
    vector: np.ndarray = np.zeros(len(problem.uid2idx_vars))
    parameters: np.ndarray = np.zeros(len(problem.uid2idx_event_params))
    for uid, index in problem.uid2idx_vars.items():
        vector[index] = bindings.get(uid, 0.)
    for uid, index in problem.uid2idx_event_params.items():
        parameters[index] = bindings.get(uid, 0.)
    logic.bind(problem, expression_mode=mode)
    # Initially the clipped output is inside the capability interval.
    vector[problem.uid2idx_vars[output.uid]] = 0.
    vector[problem.uid2idx_vars[demand.uid]] = 0.
    logic.commit_boundary(0., vector, parameters)
    # Shrink terminal voltage after the lag memory has wound up.
    vector[problem.uid2idx_vars[block.in_vars[6].uid]] = .5
    vector[problem.uid2idx_vars[state.uid]] = 2. if upper else -2.
    vector[problem.uid2idx_vars[output.uid]] = 1. if upper else -1.
    vector[problem.uid2idx_vars[demand.uid]] = .8 if upper else -.8
    logic.commit_boundary(.01, vector, parameters)
    assert vector[problem.uid2idx_vars[state.uid]] == pytest.approx(1. if upper else -1.)


def test_urst5t_firing_derivative_tracks_clipped_output() -> None:
    """The wound-up state follows the source's output-tracking differential equation.

    :return: None.
    """
    block: Block = build_urst5t_template(VarFactory(), T_1=.5, V_RMAX=2., V_RMIN=-2.).block
    bindings: dict[int, float] = initialized_values(block)
    state: Var = next(variable for variable in block.state_vars if variable.name == 'FiringLagState_URST5T')
    output: Var = next(variable for variable in block.algebraic_vars if variable.name == 'FiringLag_URST5T')
    demand: Var = next(variable for variable in block.algebraic_vars if variable.name == 'VrLimited_URST5T')
    bindings[state.uid] = 2.
    bindings[output.uid] = 1.
    bindings[demand.uid] = 1.5
    assert block.state_eqs[block.state_vars.index(state)].eval_uid(bindings) == pytest.approx(1.)

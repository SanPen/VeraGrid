# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Check source-equivalent PSS lag winding and accepted-boundary recovery."""
import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.power_system_stabilizers.pss_type_i import build_pss_type_i_template
from VeraGridEngine.Templates.Rms.power_system_stabilizers.pss_type_iii import build_pss_type_iii_template
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Var
from VeraGridEngine.Utils.procedural_logic import ProceduralExpressionMode, ResetOnRisingEdgeLogic
from tests.RMS.test_native_tracked_fuel_governor import TrialRuntimeProblem
from tests.RMS.test_native_turbine_governors import initialized_values


@pytest.mark.parametrize('model', ('I', 'III'))
@pytest.mark.parametrize('mode', tuple(ProceduralExpressionMode))
@pytest.mark.parametrize('upper', (False, True))
def test_pss_lag_recovers_on_reversal(model: str, mode: ProceduralExpressionMode, upper: bool) -> None:
    """The wound-up state persists outward and resets to the bound on reversal.

    :param model: Stabilizer variant.
    :param mode: Procedural evaluator implementation.
    :param upper: Select upper or lower saturation.
    :return: None.
    """
    vf: VarFactory = VarFactory()
    block: Block = (build_pss_type_i_template(vf, vsmin=-1., vsmax=1., Tc=.5, use_windup_guard=False).block
                    if model == 'I' else build_pss_type_iii_template(
                        vf, vsmin=-1., vsmax=1., Tc=.5, use_windup_guard=False).block)
    state: Var = next(variable for variable in block.state_vars if variable.name.startswith('LimiterLag_'))
    drive_name: str = 'Washout_' if model == 'I' else 'TransferFunction_'
    drive: Var = next(variable for variable in block.algebraic_vars if variable.name.startswith(drive_name))
    values: dict[int, float] = initialized_values(block)
    problem: TrialRuntimeProblem = TrialRuntimeProblem(block, vf.add_var('glob_time'))
    vector: np.ndarray = np.zeros(len(problem.uid2idx_vars))
    parameters: np.ndarray = np.zeros(len(problem.uid2idx_event_params))
    for uid, index in problem.uid2idx_vars.items():
        vector[index] = values.get(uid, 0.)
    for uid, index in problem.uid2idx_event_params.items():
        parameters[index] = values.get(uid, 0.)
    logic: ResetOnRisingEdgeLogic = block.procedural_logic[0]
    assert logic.accepted_boundary_only
    logic.bind(problem, expression_mode=mode)
    logic.commit_boundary(0., vector, parameters)
    vector[problem.uid2idx_vars[state.uid]] = 2. if upper else -2.
    vector[problem.uid2idx_vars[drive.uid]] = 3. if upper else -3.
    values[state.uid] = 2. if upper else -2.
    values[drive.uid] = 3. if upper else -3.
    derivative: float = block.state_eqs[block.state_vars.index(state)].eval_uid(values)
    assert derivative == pytest.approx(2. if upper else -2.)
    logic.commit_boundary(.01, vector, parameters)
    assert vector[problem.uid2idx_vars[state.uid]] == pytest.approx(2. if upper else -2.)
    vector[problem.uid2idx_vars[drive.uid]] = 0.
    logic.commit_boundary(.02, vector, parameters)
    assert vector[problem.uid2idx_vars[state.uid]] == pytest.approx(1. if upper else -1.)


@pytest.mark.parametrize('model', ('I', 'III'))
def test_pss_zero_time_limiter_has_no_reset_state(model: str) -> None:
    """A zero-time limiter remains algebraic and does not create reset logic.

    :param model: Stabilizer variant.
    :return: None.
    """
    vf: VarFactory = VarFactory()
    block: Block = (build_pss_type_i_template(vf, Tc=0., use_windup_guard=False).block
                    if model == 'I' else build_pss_type_iii_template(vf, Tc=0., use_windup_guard=False).block)
    assert not block.procedural_logic
    assert all(not variable.name.startswith('LimiterLag_') for variable in block.state_vars)

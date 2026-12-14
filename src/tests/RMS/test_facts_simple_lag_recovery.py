# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Exercise guarded and reversal-reset FACTS regulator lags."""
import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.voltage_compensators.statcom import build_statcom_template
from VeraGridEngine.Templates.Rms.voltage_compensators.tcsc import TcscControlType, build_tcsc_template
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Var
from VeraGridEngine.Utils.procedural_logic import ProceduralExpressionMode, ResetOnRisingEdgeLogic
from tests.RMS.test_native_tracked_fuel_governor import TrialRuntimeProblem
from tests.RMS.test_native_turbine_governors import initialized_values


@pytest.mark.parametrize('device', ('STATCOM', 'TCSC_ALPHA', 'TCSC_XTCSC'))
@pytest.mark.parametrize('guard', (False, True))
@pytest.mark.parametrize('mode', tuple(ProceduralExpressionMode))
@pytest.mark.parametrize('upper', (False, True))
def test_facts_lag_winding_and_reversal(device: str, guard: bool,
                                       mode: ProceduralExpressionMode, upper: bool) -> None:
    """Guarded states stop at limits; unguarded states wind and reset on reversal.

    :param device: Shunt or series device and control selection.
    :param guard: Select directional anti-windup mode.
    :param mode: Procedural evaluator.
    :param upper: Select upper or lower limit.
    :return: None.
    """
    vf: VarFactory = VarFactory()
    if device == 'STATCOM':
        block: Block = build_statcom_template(vf, Kr=1., Tr=.5, i_Min=-1., i_Max=1., useWindupGuard=guard).block
        state_name: str = 'i_SH_state_'
        lower_name: str = 'i_min_'
        upper_name: str = 'i_max_'
        drive_name: str = 'v_POD_'
    else:
        control: TcscControlType = TcscControlType.ALPHA if device == 'TCSC_ALPHA' else TcscControlType.XTCSC
        block = build_tcsc_template(vf, Kr=1., Tr=.5, ctrl=control, useWindupGuard=guard).block
        state_name = 'x1_state_'
        lower_name = 'x1_min_'
        upper_name = 'x1_max_'
        drive_name = 'Vs_pod_'
    state: Var = next(variable for variable in block.state_vars if variable.name.startswith(state_name))
    drive: Var = next(variable for variable in block.in_vars if variable.name.startswith(drive_name))
    lower: Var = next(variable for variable in block.event_dict if variable.name.startswith(lower_name))
    upper_var: Var = next(variable for variable in block.event_dict if variable.name.startswith(upper_name))
    values: dict[int, float] = initialized_values(block)
    bound: float = values[upper_var.uid] if upper else values[lower.uid]
    direction: float = 1. if upper else -1.
    for variable in block.in_vars:
        if variable.name.startswith('Vm_'):
            values[variable.uid] = 1.
        else:
            pass
    if device == 'STATCOM':
        reference: Var = next(variable for variable in block.event_dict if variable.name.startswith('v_ref_'))
        values[drive.uid] = bound + direction - (values[reference.uid] - 1.)
    else:
        pi: Var = next(variable for variable in block.algebraic_vars if variable.name.startswith('PIOut_'))
        values[pi.uid] = 0.
        values[drive.uid] = bound + direction
    values[state.uid] = bound
    derivative = block.state_eqs[block.state_vars.index(state)]
    assert derivative.eval_uid(values) == pytest.approx(0. if guard else 2. * direction)
    if guard:
        assert not block.procedural_logic
    else:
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
        vector[problem.uid2idx_vars[state.uid]] = bound
        logic.commit_boundary(0., vector, parameters)
        vector[problem.uid2idx_vars[state.uid]] = bound + direction
        vector[problem.uid2idx_vars[drive.uid]] += direction
        logic.commit_boundary(.01, vector, parameters)
        assert vector[problem.uid2idx_vars[state.uid]] == pytest.approx(bound + direction)
        vector[problem.uid2idx_vars[drive.uid]] -= 3. * direction
        logic.commit_boundary(.02, vector, parameters)
        assert vector[problem.uid2idx_vars[state.uid]] == pytest.approx(bound)


@pytest.mark.parametrize('device', ('STATCOM', 'TCSC'))
@pytest.mark.parametrize('guard', (False, True))
def test_facts_zero_lag_stays_algebraic(device: str, guard: bool) -> None:
    """Zero-time regulator retains its algebraic output in both modes.

    :param device: Shunt or series device.
    :param guard: Select directional anti-windup mode.
    :return: None.
    """
    vf: VarFactory = VarFactory()
    block: Block = (build_statcom_template(vf, Tr=0., useWindupGuard=guard).block
                    if device == 'STATCOM' else build_tcsc_template(vf, Tr=0., useWindupGuard=guard).block)
    assert not block.procedural_logic
    assert all(not variable.name.startswith(('i_SH_state_', 'x1_state_')) for variable in block.state_vars)

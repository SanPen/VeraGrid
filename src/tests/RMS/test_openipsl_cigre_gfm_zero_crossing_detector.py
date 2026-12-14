# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Runtime fault-command and current-zero switch checks."""
import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.converters.cigre_gfm_zero_crossing_detector import build_cigre_gfm_zero_crossing_detector_template
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Var
from VeraGridEngine.Utils.procedural_logic import BlockProceduralLogicUpdater, build_boundary_updater_from_block
from tests.RMS.test_reeca1_voltage_support import RecoveryProblem


def test_current_zero_opening_waits_for_crossing_after_command() -> None:
    """The relay closes immediately and ignores a crossing on the clearing edge.

    :return: None.
    """
    vf: VarFactory = VarFactory()
    block: Block = build_cigre_gfm_zero_crossing_detector_template(vf).block
    command: Var = block.in_vars[0]
    current: Var = block.in_vars[1]
    closed: Var = next(variable for variable in block.mode_dict if variable.name.startswith('Closed_'))
    runtime: Block = Block(name='Zero crossing relay', state_vars=list((command, current)),
        diff_vars=list((vf.add_diff_var('dCommand', base_var=command), vf.add_diff_var('dCurrent', base_var=current))),
        state_eqs=list((Const(0.), Const(0.))),
        init_eqs=dict(((command, Const(0.)), (current, Const(.2)))),
        mode_dict=block.mode_dict, procedural_logic=block.procedural_logic)
    problem: RecoveryProblem = RecoveryProblem(sys_block=runtime, glob_time=vf.add_var('RelayTime'),
                                                static_parameter_values_mapping=dict())
    updater: BlockProceduralLogicUpdater | None = build_boundary_updater_from_block(problem)
    assert updater is not None
    state: np.ndarray = problem.get_x0().copy()
    params: np.ndarray = problem.event_params_values.copy()
    command_index: int = problem.get_var_idx(command)
    current_index: int = problem.get_var_idx(current)
    closed_index: int = problem.uid2idx_event_params[closed.uid]
    updater.update(0., state, params)
    state[command_index] = 1.
    updater.update(.1, state, params)
    assert params[closed_index] == pytest.approx(1.)
    state[command_index] = 0.
    state[current_index] = -.2
    updater.update(.2, state, params)
    assert params[closed_index] == pytest.approx(1.)
    state[current_index] = .2
    updater.update(.3, state, params)
    assert params[closed_index] == pytest.approx(0.)

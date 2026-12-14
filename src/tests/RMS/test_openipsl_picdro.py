# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Runtime behavior of the OpenIPSL Picdro protection component."""
import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.solar_pv_generation.picdro import build_picdro_template
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Var
from VeraGridEngine.Utils.procedural_logic import BlockProceduralLogicUpdater, build_boundary_updater_from_block
from tests.RMS.test_reeca1_voltage_support import RecoveryProblem


def test_picdro_pickup_and_dropoff_are_cascaded() -> None:
    """A returning condition must complete pickup before cancelling dropoff.

    :return: None.
    """
    vf: VarFactory = VarFactory()
    block: Block = build_picdro_template(vf, tpick=.1, tdrop=.2).block
    condition: Var = block.in_vars[0]
    trip: Var = next(variable for variable in block.mode_dict if variable.name == 'Trip_Picdro')
    runtime: Block = Block(
        name='Picdro runtime', state_vars=list((condition,)),
        diff_vars=list((vf.add_diff_var('dCondition', base_var=condition),)),
        state_eqs=list((Const(0.),)), init_eqs=dict(((condition, Const(0.)),)),
        event_dict=block.event_dict, mode_dict=block.mode_dict,
        procedural_logic=block.procedural_logic,
    )
    problem: RecoveryProblem = RecoveryProblem(sys_block=runtime, glob_time=vf.add_var('PicdroTime'),
                                                static_parameter_values_mapping=dict())
    updater: BlockProceduralLogicUpdater | None = build_boundary_updater_from_block(problem)
    assert updater is not None
    state: np.ndarray = problem.get_x0().copy()
    params: np.ndarray = problem.event_params_values.copy()
    index: int = problem.get_var_idx(condition)
    trip_index: int = problem.uid2idx_event_params[trip.uid]
    updater.update(0., state, params)
    state[index] = 1.
    updater.update(.1, state, params)
    updater.update(.20000002, state, params)
    assert params[trip_index] == pytest.approx(1.)
    state[index] = 0.
    updater.update(.3, state, params)
    state[index] = 1.
    updater.update(.45, state, params)
    updater.update(.50000002, state, params)
    assert params[trip_index] == pytest.approx(0.)
    updater.update(.55000002, state, params)
    assert params[trip_index] == pytest.approx(1.)

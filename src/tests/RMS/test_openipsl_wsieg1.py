# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Functional checks for OpenIPSL WSIEG1."""
import math
import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.governors.wsieg1 import build_wsieg1_template
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import BinOp, Const, Var
from VeraGridEngine.Utils.procedural_logic import BlockProceduralLogicUpdater, build_boundary_updater_from_block
from tests.RMS.test_native_turbine_governors import initialized_values, linearized_response
from tests.RMS.test_reeca1_voltage_support import RecoveryProblem


@pytest.mark.parametrize('selector', (1, 2, 3))
def test_wsieg1_initial_shaft_power(selector: int) -> None:
    """The selected shaft's source normalization controls its initial output.

    :param selector: Source shaft normalization selector.
    :return: None.
    """
    block: Block = build_wsieg1_template(VarFactory(), HP_LP=selector).block
    values: dict[int, float] = initialized_values(block)
    np.testing.assert_allclose([equation.eval_uid(values) for equation in block.state_eqs], 0., atol=1e-10)
    np.testing.assert_allclose([equation.eval_uid(values) for equation in block.algebraic_eqs], 0., atol=1e-10)
    if selector == 1:
        assert values[block.out_vars[0].uid] == pytest.approx(.5)
    elif selector == 2:
        assert values[block.out_vars[1].uid] == pytest.approx(.5)
    else:
        assert values[block.out_vars[0].uid] == pytest.approx(.5 * (.307 + .2315))


def test_wsieg1_speed_transfer_matches_four_source_stages() -> None:
    """The uncompensated speed path matches the four-stage transfer equation.

    :return: None.
    """
    block: Block = build_wsieg1_template(VarFactory(), db1=0., T_7=.1).block
    values: dict[int, float] = initialized_values(block)
    frequency: float = .15
    s: complex = 2j * math.pi * frequency
    steam: complex = 1. / (1. + .25 * s)
    reheat: complex = steam / (1. + 10. * s)
    low_pressure: complex = reheat / (1. + .588 * s)
    shaft: complex = .307 * steam + .2315 * low_pressure
    expected: complex = -30.32 * (1. + 1e-8 * s) / (1. + .5 * s) * shaft / (1. + .1 * s)
    assert linearized_response(block, values, 0., frequency) == pytest.approx(expected, rel=1e-5, abs=1e-7)


def test_wsieg1_valve_backlash_tracks_reversal() -> None:
    """The retained valve output stays fixed within the band and follows outside it.

    :return: None.
    """
    block: Block = build_wsieg1_template(VarFactory(), db2=.1).block
    values: dict[int, float] = initialized_values(block)
    previous: Var = next(iter(block.mode_dict))
    values[previous.uid] = block.mode_dict[previous].eval_uid(values)
    gate: Var = next(variable for variable in block.state_vars if variable.name.startswith('ValvePosition_'))
    backlash: Var = next(variable for variable in block.algebraic_vars if variable.name.startswith('ValveBacklash_'))
    backlash_eq: BinOp = next(equation for equation in block.algebraic_eqs
                             if isinstance(equation, BinOp) and equation.left == backlash)
    start: float = values[gate.uid]
    values[gate.uid] = start + .15
    output: float = backlash_eq.right.eval_uid(values)
    assert output == pytest.approx(start + .05)
    values[previous.uid] = output
    values[gate.uid] = start + .07
    assert backlash_eq.right.eval_uid(values) == pytest.approx(output)
    values[gate.uid] = start - .2
    assert backlash_eq.right.eval_uid(values) == pytest.approx(start - .1)


def test_wsieg1_backlash_retains_accepted_boundary() -> None:
    """The actual procedural updater retains the solved valve output across reversal.

    :return: None.
    """
    vf: VarFactory = VarFactory()
    block: Block = build_wsieg1_template(vf, db2=.1).block
    gate: Var = next(variable for variable in block.state_vars if variable.name.startswith('ValvePosition_'))
    backlash: Var = next(variable for variable in block.algebraic_vars if variable.name.startswith('ValveBacklash_'))
    previous: Var = next(iter(block.mode_dict))
    equation: BinOp = next(item for item in block.algebraic_eqs
                           if isinstance(item, BinOp) and item.left == backlash)
    runtime: Block = Block(name='WSIEG1 backlash runtime', state_vars=list((gate,)),
                           diff_vars=list((vf.add_diff_var('dGate', base_var=gate),)),
                           state_eqs=list((Const(0.),)), algebraic_vars=list((backlash,)),
                           algebraic_eqs=list((equation,)),
                           init_eqs=dict(((gate, Const(.5)), (backlash, Const(.5)))),
                           mode_dict=dict(((previous, Const(.5)),)),
                           procedural_logic=block.procedural_logic)
    problem: RecoveryProblem = RecoveryProblem(sys_block=runtime, glob_time=vf.add_var('ValveTime'),
                                                static_parameter_values_mapping=dict())
    updater: BlockProceduralLogicUpdater | None = build_boundary_updater_from_block(problem)
    assert updater is not None
    state: np.ndarray = problem.get_x0().copy()
    params: np.ndarray = problem.event_params_values.copy()
    gate_index: int = problem.get_var_idx(gate)
    output_index: int = problem.get_var_idx(backlash)
    previous_index: int = problem.uid2idx_event_params[previous.uid]
    updater.update(0., state, params)
    state[gate_index] = .65
    state[output_index] = .55
    updater.update(.1, state, params)
    assert params[previous_index] == pytest.approx(.55)
    bindings: dict[int, float] = dict(((gate.uid, .57), (previous.uid, params[previous_index])))
    assert equation.right.eval_uid(bindings) == pytest.approx(.55)
    bindings[gate.uid] = .3
    assert equation.right.eval_uid(bindings) == pytest.approx(.4)

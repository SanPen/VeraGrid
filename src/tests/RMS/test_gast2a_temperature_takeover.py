# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Check GAST2A temperature-controller takeover memory."""
import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.governors.gast2a import Gast2aParameters, build_gast2a_template
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Var
from VeraGridEngine.Utils.procedural_logic import ProceduralExpressionMode, ResetOnRisingEdgeLogic
from tests.RMS.test_native_gast2a import initialized_values
from tests.RMS.test_native_tracked_fuel_governor import TrialRuntimeProblem


@pytest.mark.parametrize('mode', tuple(ProceduralExpressionMode))
def test_temperature_takeover_tracks_speed_governor(mode: ProceduralExpressionMode) -> None:
    """The PI output matches the speed branch when temperature error turns negative.

    :param mode: Procedural expression evaluator.
    :return: None.
    """
    vf: VarFactory = VarFactory()
    block: Block = build_gast2a_template(vf, 'gas').block
    values: dict[int, float] = initialized_values(block)
    memory: Var = next(variable for variable in block.state_vars if variable.name == 'GAST2ATemperatureIntegratorPu_gas')
    temperature: Var = next(variable for variable in block.state_vars if variable.name == 'GAST2AThermocoupleTemperature_gas')
    speed_output: Var = next(variable for variable in block.algebraic_vars if variable.name == 'SpeedGovernorPu_gas')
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
    vector[problem.uid2idx_vars[temperature.uid]] = .9
    vector[problem.uid2idx_vars[memory.uid]] = .8
    vector[problem.uid2idx_vars[speed_output.uid]] = .4
    logic.commit_boundary(0., vector, parameters)
    assert vector[problem.uid2idx_vars[memory.uid]] == pytest.approx(.8)
    vector[problem.uid2idx_vars[temperature.uid]] = 1.2
    logic.commit_boundary(.01, vector, parameters)
    assert vector[problem.uid2idx_vars[memory.uid]] == pytest.approx(.5)
    assert vector[problem.uid2idx_vars[memory.uid]] + .5 * (1. - 1.2) == pytest.approx(.4)
    vector[problem.uid2idx_vars[memory.uid]] = .3
    logic.commit_boundary(.02, vector, parameters)
    assert vector[problem.uid2idx_vars[memory.uid]] == pytest.approx(.3)


@pytest.mark.parametrize('shaft_power', (.6, .8))
def test_symbolic_initial_power_controls_governor_equilibrium(shaft_power: float) -> None:
    """The initialized fuel chain follows each supplied solved shaft power.

    :param shaft_power: Initial mechanical power on turbine base.
    :return: None.
    """
    vf: VarFactory = VarFactory()
    shaft: Var = vf.add_var('SolvedShaftPowerPu')
    block: Block = build_gast2a_template(vf, 'gas', initial_power_input=shaft).block
    block.init_eqs[shaft] = Const(shaft_power)
    values: dict[int, float] = initialized_values(block)
    assert values[block.out_vars[0].uid] == pytest.approx(shaft_power)
    assert [equation.eval_uid(values) for equation in block.state_eqs] == pytest.approx(
        [0.] * len(block.state_eqs), abs=1e-10)
    assert [equation.eval_uid(values) for equation in block.algebraic_eqs] == pytest.approx(
        [0.] * len(block.algebraic_eqs), abs=1e-10)


def test_symbolic_initial_power_requires_invertible_turbine() -> None:
    """A constant-output turbine cannot infer fuel from arbitrary shaft power.

    :return: None.
    """
    vf: VarFactory = VarFactory()
    with pytest.raises(ValueError, match='nonzero BF2'):
        build_gast2a_template(vf, 'gas', Gast2aParameters(bf2=0.), initial_power_input=vf.add_var('Shaft'))

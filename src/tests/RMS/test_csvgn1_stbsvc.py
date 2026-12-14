# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Check the CSVGN1 supplementary-control assembly."""
import pytest
import numpy as np
import VeraGridEngine.api as gce

from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.power_system_stabilizers.stbsvc import build_stbsvc_template
from VeraGridEngine.Templates.Rms.voltage_compensators.csvgn1 import build_csvgn1_template
from VeraGridEngine.Templates.Rms.voltage_compensators.csvgn1_stbsvc import (
    StbsvcLocalSignal, build_csvgn1_stbsvc_template,
)
from VeraGridEngine.Utils.Symbolic.block import flatten_block
from VeraGridEngine.Utils.Symbolic.templates_common_functions import set_rms_model
from VeraGridEngine.Utils.Symbolic.symbolic import Const
from VeraGridEngine.Utils.Symbolic.symbolic import Var
from VeraGridEngine.Utils.procedural_logic import ProceduralExpressionMode, ResetOnRisingEdgeLogic
from VeraGridEngine.IO.raw.dyr_to_veragrid import freeze_input
from VeraGridEngine.IO.raw.raw_to_veragrid import psse_to_veragrid
from VeraGridEngine.IO.raw.dyr_parser import parse_dyr
from VeraGridEngine.IO.raw.dyr_to_veragrid import named_parameter
from VeraGridEngine.basic_structures import Logger
from VeraGridEngine.Simulations.Rms.rms_driver import RmsSimulationDriver
from VeraGridEngine.Templates.Rms.buses.bus_rms_template import initialize_bus_rms
from VeraGridEngine.Templates.Rms.common.voltage_source_template import build_thevenin_voltage_source
from VeraGridEngine.Templates.Rms.line.line_rms_template import get_line_rms_template
from VeraGridEngine.Templates.Rms.load_characteristics.load_rms_template import get_load_rms_template
from VeraGridEngine.enumerations import RmsInitializationMethod, RmsProblemTypes
from tests.FileFormats.PSSe.test_psse_auxiliary_conversion import make_raw_case
from tests.RMS.test_native_turbine_governors import initialized_values
from tests.RMS.test_native_tracked_fuel_governor import TrialRuntimeProblem


def test_csvgn1_dyr_parameters_keep_source_order() -> None:
    """The version-33 DYR record names all ten SVC parameters in order.

    :return: None.
    """
    document = parse_dyr("1 'CSVGN1' '01' 2 0 0 0 0 .1 -10 1 -1 100 /", version=33)
    record = document.records[0]
    assert [named_parameter(record, name) for name in
            ('K', 'T1', 'T2', 'T3', 'T4', 'T5', 'RMIN', 'VMAX', 'VMIN', 'CBASE')] == pytest.approx(
                [2., 0., 0., 0., 0., .1, -10., 1., -1., 100.])


@pytest.mark.parametrize('mode', tuple(ProceduralExpressionMode))
@pytest.mark.parametrize('upper', (False, True))
def test_csvgn1_thyristor_winds_and_resets(mode: ProceduralExpressionMode, upper: bool) -> None:
    """The thyristor memory winds outward and resets on the accepted reversal.

    :param mode: Procedural expression evaluator.
    :param upper: Select the upper or lower capability.
    :return: None.
    """
    vf: VarFactory = VarFactory()
    block = build_csvgn1_template(vf, 'svc', T5=.1, RMIN=-50e6).block
    values = initialized_values(block)
    memory: Var = next(variable for variable in block.state_vars if variable.name == 'LagLimMemory_svc')
    drive: Var = next(variable for variable in block.algebraic_vars if variable.name == 'LeadLagLim_svc')
    problem: TrialRuntimeProblem = TrialRuntimeProblem(block, vf.add_var('glob_time'))
    vector: np.ndarray = np.zeros(len(problem.uid2idx_vars))
    parameters: np.ndarray = np.zeros(len(problem.uid2idx_event_params))
    for uid, index in problem.uid2idx_vars.items():
        vector[index] = values.get(uid, 0.)
    for uid, index in problem.uid2idx_event_params.items():
        parameters[index] = values.get(uid, 0.)
    bound: float = 1. if upper else -.5
    direction: float = 1. if upper else -1.
    logic: ResetOnRisingEdgeLogic = block.procedural_logic[0]
    logic.bind(problem, expression_mode=mode)
    vector[problem.uid2idx_vars[memory.uid]] = bound
    vector[problem.uid2idx_vars[drive.uid]] = bound + 2. * direction
    logic.commit_boundary(0., vector, parameters)
    vector[problem.uid2idx_vars[memory.uid]] = bound + direction
    logic.commit_boundary(.01, vector, parameters)
    assert vector[problem.uid2idx_vars[memory.uid]] == pytest.approx(bound + direction)
    vector[problem.uid2idx_vars[drive.uid]] = bound - direction
    logic.commit_boundary(.02, vector, parameters)
    assert vector[problem.uid2idx_vars[memory.uid]] == pytest.approx(bound)


@pytest.mark.parametrize('mode', tuple(ProceduralExpressionMode))
@pytest.mark.parametrize('upper', (False, True))
def test_csvgn1_zero_lead_regulator_winds_and_resets(mode: ProceduralExpressionMode, upper: bool) -> None:
    """The zero-lead regulator uses the source reversal-reset lag as well.

    :param mode: Procedural expression evaluator.
    :param upper: Select the upper or lower capability.
    :return: None.
    """
    vf: VarFactory = VarFactory()
    block = build_csvgn1_template(vf, 'svc', T2=0., T4=.2, T5=0., VMIN=-.5, VMAX=.5).block
    values = initialized_values(block)
    memory: Var = next(variable for variable in block.state_vars if variable.name == 'LeadLagLimMemory_svc')
    drive: Var = next(variable for variable in block.algebraic_vars if variable.name == 'LeadLag_svc')
    problem: TrialRuntimeProblem = TrialRuntimeProblem(block, vf.add_var('glob_time'))
    vector: np.ndarray = np.zeros(len(problem.uid2idx_vars))
    parameters: np.ndarray = np.zeros(len(problem.uid2idx_event_params))
    for uid, index in problem.uid2idx_vars.items():
        vector[index] = values.get(uid, 0.)
    for uid, index in problem.uid2idx_event_params.items():
        parameters[index] = values.get(uid, 0.)
    bound: float = .5 if upper else -.5
    direction: float = 1. if upper else -1.
    logic: ResetOnRisingEdgeLogic = block.procedural_logic[0]
    logic.bind(problem, expression_mode=mode)
    vector[problem.uid2idx_vars[memory.uid]] = bound
    vector[problem.uid2idx_vars[drive.uid]] = bound + 2. * direction
    logic.commit_boundary(0., vector, parameters)
    vector[problem.uid2idx_vars[memory.uid]] = bound + direction
    logic.commit_boundary(.01, vector, parameters)
    assert vector[problem.uid2idx_vars[memory.uid]] == pytest.approx(bound + direction)
    vector[problem.uid2idx_vars[drive.uid]] = bound - direction
    logic.commit_boundary(.02, vector, parameters)
    assert vector[problem.uid2idx_vars[memory.uid]] == pytest.approx(bound)


@pytest.mark.parametrize('selector', tuple(StbsvcLocalSignal))
def test_stbsvc_connected_compensator_equilibrium(selector: StbsvcLocalSignal) -> None:
    """The selected local measurement and SVC power obey the actual equations.

    :param selector: Local second-input selection.
    :return: None.
    """
    vf: VarFactory = VarFactory()
    svc = build_csvgn1_template(vf, 'svc', Q_0=20e6, K=2., T5=.1, VMIN=-1., VMAX=1.)
    stabilizer = build_stbsvc_template(vf, 'pss')
    template = build_csvgn1_stbsvc_template(vf, 'assembled', svc, stabilizer, selector)
    block = flatten_block(template.block)
    values = initialized_values(block)
    assert values[template.block.out_vars[0].uid] == pytest.approx(0.)
    assert values[template.block.out_vars[1].uid] == pytest.approx(.2)
    assert [equation.eval_uid(values) for equation in block.state_eqs] == pytest.approx(
        [0.] * len(block.state_eqs), abs=1e-10)
    assert [equation.eval_uid(values) for equation in block.algebraic_eqs] == pytest.approx(
        [0.] * len(block.algebraic_eqs), abs=1e-10)


def test_stbsvc_compensator_runs_in_connected_network() -> None:
    """The composite initializes and runs alongside a separate voltage source.

    :return: None.
    """
    case = make_raw_case()
    case.generators[0].PG = 0.
    case.generators[0].QG = 0.
    grid = psse_to_veragrid(case, logger=Logger())
    grid.add_load(grid.buses[1], gce.Load(name='load', P=20., Q=5.))
    reference = gce.Generator(name='reference', P=0., r1=.01, x1=.1)
    grid.add_generator(grid.buses[0], reference)
    for bus in grid.buses:
        if bus.rms_model.empty():
            initialize_bus_rms(bus, vf=grid.var_factory)
        else:
            pass
    set_rms_model(reference, build_thevenin_voltage_source(grid.var_factory, .01, .1).block, grid.var_factory)
    set_rms_model(grid.lines[0], get_line_rms_template(grid.var_factory).block, grid.var_factory)
    set_rms_model(grid.loads[0], get_load_rms_template(grid.var_factory).block, grid.var_factory)
    svc = build_csvgn1_template(grid.var_factory, 'svc', K=2., T5=.1, VMIN=-1., VMAX=2.)
    stabilizer = build_stbsvc_template(grid.var_factory, 'pss')
    template = build_csvgn1_stbsvc_template(grid.var_factory, 'assembly', svc, stabilizer,
                                           StbsvcLocalSignal.VOLTAGE)
    freeze_input(template.block, template.block.in_vars[2], grid.var_factory, Const(0.))
    set_rms_model(grid.generators[0], template.block, grid.var_factory)
    grid.add_rms_events_group(gce.RmsEventsGroup(name='baseline'))
    power_flow = gce.power_flow(grid, gce.PowerFlowOptions(), scn_idx=0)
    assert power_flow.converged
    driver = RmsSimulationDriver(grid, gce.RmsOptions(
        time_step=.005, simulation_time=.02, initialization_method=RmsInitializationMethod.Explicit,
        problem_type=RmsProblemTypes.PowerBalanceVectorized, verbose=0), pf_results=power_flow)
    driver.run()
    assert driver.logger.error_count() == 0, str(driver.logger)
    assert driver.results.well_initialized[0] and driver.results.converged[0]

"""Check DGS capture timing through the production RMS integration path."""

import numpy as np
import pytest

import VeraGridEngine.api as gce
from VeraGridEngine.basic_structures import Logger
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.IO.dgs.devices.dgs_circuit import DgsCircuit
from VeraGridEngine.IO.dgs.devices.controls.blkdef import BlkDef
from VeraGridEngine.IO.dgs.devices.controls.elmdsl import ElmDsl
from VeraGridEngine.IO.dgs.parser.events.dgs_event_import import (
    DgsEventScope, find_event_variable, import_dgs_events,
)
from VeraGridEngine.IO.dgs.parser.blocks.dgs_to_blocks import (
    ParsedDgsBlockDefinition, build_block_from_parsed, build_standalone_blkdef_block_from_parsed_block,
    parse_dgs_block_definitions_from_circuit,
)
from VeraGridEngine.Simulations.Rms.numerical.back_euler_fx import BackEulerImplicitIntegration
from VeraGridEngine.Simulations.Rms.problems.rms_problem_dae import RmsProblemDae
from VeraGridEngine.Simulations.Rms.rms_options import RmsOptions
from VeraGridEngine.Templates.Rms.common.voltage_source_template import build_thevenin_voltage_source
from VeraGridEngine.Templates.Rms.buses.bus_rms_template import initialize_bus_rms
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.templates_common_functions import set_rms_model
from VeraGridEngine.Utils.Symbolic.symbolic import Var
from VeraGridEngine.enumerations import RmsInitializationMethod


def test_rms_captures_state_at_event_time_between_macro_steps() -> None:
    """Capture x(0.75) with a 0.3-second step and retain it until the end.

    :return: None.
    """
    definition: BlkDef = BlkDef()
    definition.ID = 'capture'
    definition.loc_name = 'Capture'
    definition.states = list(('x',))
    definition.outputs = list(('held_output',))
    definition.internals = list(('held',))
    definition.equations_raw = list((
        'inc(x)=0', 'x.=1', 'inc(held)=0', 'held_output=held',
        "event(1,time()>=0.75, 'name=this value=x variable=held')",
    ))
    source: DgsCircuit = DgsCircuit()
    source.blkdefs.append(definition)
    parsed: ParsedDgsBlockDefinition = parse_dgs_block_definitions_from_circuit(source)['capture']
    capture: Block = build_standalone_blkdef_block_from_parsed_block(parsed)
    grid: gce.MultiCircuit = gce.MultiCircuit()
    bus: gce.Bus = gce.Bus(name='Slack', Vnom=110.0, is_slack=True)
    grid.add_bus(bus)
    initialize_bus_rms(bus, vf=grid.var_factory)
    generator: gce.Generator = gce.Generator(name='Source', P=0.0, r1=0.01, x1=0.1)
    grid.add_generator(bus, generator)
    generator.rms_model = build_thevenin_voltage_source(VarFactory(), resistance_pu=0.01, reactance_pu=0.1).block
    generator.rms_model.children.append(capture)
    set_rms_model(generator, generator.rms_model, grid.var_factory)
    pf: gce.PowerFlowResults = gce.power_flow(grid)
    assert pf.converged
    options: RmsOptions = RmsOptions(
        time_step=0.3, simulation_time=1.2,
        initialization_method=RmsInitializationMethod.Explicit)
    problem: RmsProblemDae = RmsProblemDae(grid=grid, options=options, pf_results=pf, logger=Logger())
    problem.set_events_group(None)
    problem.reset_boundary_update_state(0.0)
    solver: BackEulerImplicitIntegration = BackEulerImplicitIntegration(
        problem=problem, t0=0.0, t_end=1.2, h=0.3, max_iter=100)
    times: np.ndarray
    values: np.ndarray
    initialized: bool
    converged: bool
    times, values, initialized, converged = solver.simulate()
    assert initialized
    assert converged
    output: Var = capture.out_vars[0]
    np.testing.assert_allclose(times, np.asarray((0.0, 0.3, 0.6, 0.9, 1.2)))
    np.testing.assert_allclose(values[:, problem.uid2idx_vars[output.uid]],
                               np.asarray((0.0, 0.0, 0.0, 0.75, 0.75)), atol=1e-8)
    held: Var = next(iter(capture.mode_dict))
    assert problem._variable_parameters_values[problem.uid2idx_event_params[held.uid]] == pytest.approx(0.75)


@pytest.mark.parametrize("configuration,expected", (
    ("value=x", (0.0, 0.0, 0.0, 0.5, 0.5)),
    ("value=1 opt_evt=1 t_ramp=0.3", (0.0, 0.0, 0.0, 0.5, 1.0)),
))
def test_created_parameter_event_captures_trigger_value_and_executes_after_delay(
        configuration: str, expected: tuple[float, ...]) -> None:
    """Exercise an imported delayed EvtParam through the production RMS solver.

    :param configuration: Event value and optional ramp profile.
    :param expected: Analytic output at macro time steps.
    :return: None.
    """
    definition: BlkDef = BlkDef()
    definition.ID = "value-event-type"
    definition.loc_name = "Value event"
    definition.states = list(("x",))
    definition.outputs = list(("held_output",))
    definition.internals = list(("held",))
    definition.equations_raw = list((
        "inc(x)=0", "x.=1", "inc(held)=0", "held_output=held",
        f"event(1,time()>=0.5,'create=EvtParam target=this name=Capture variable=held {configuration} dtime=0.25')",
    ))
    source: DgsCircuit = DgsCircuit()
    source.blkdefs.append(definition)
    instance: ElmDsl = ElmDsl()
    instance.ID = "controller"
    instance.typ_id = definition.ID
    source.elmdsls.append(instance)
    parsed: ParsedDgsBlockDefinition = parse_dgs_block_definitions_from_circuit(source)[definition.ID]
    assert parsed.unsupported_lines == list()
    capture: Block = build_standalone_blkdef_block_from_parsed_block(parsed)
    grid: gce.MultiCircuit = gce.MultiCircuit()
    bus: gce.Bus = grid.add_bus(gce.Bus(name="Slack", Vnom=110.0, is_slack=True))
    initialize_bus_rms(bus, vf=grid.var_factory)
    generator: gce.Generator = gce.Generator(name="Source", P=0.0, r1=0.01, x1=0.1)
    grid.add_generator(bus, generator)
    generator.rms_model = build_thevenin_voltage_source(
        VarFactory(), resistance_pu=0.01, reactance_pu=0.1).block
    generator.rms_model.children.append(capture)
    scope: DgsEventScope = DgsEventScope(instance.ID, capture, dict(),
        dict((("x", find_event_variable(capture, "x")),)), generator)
    logger: Logger = Logger()
    assert import_dgs_events(source, grid, list((scope,)), logger) == 1, str(logger)
    set_rms_model(generator, generator.rms_model, grid.var_factory)
    pf: gce.PowerFlowResults = gce.power_flow(grid)
    assert pf.converged
    options: RmsOptions = RmsOptions(time_step=0.3, simulation_time=1.2,
        initialization_method=RmsInitializationMethod.Explicit)
    problem: RmsProblemDae = RmsProblemDae(grid=grid, options=options, pf_results=pf, logger=logger)
    problem.set_events_group(None)
    problem.reset_boundary_update_state(0.0)
    solver: BackEulerImplicitIntegration = BackEulerImplicitIntegration(
        problem=problem, t0=0.0, t_end=1.2, h=0.3, max_iter=100)
    times: np.ndarray
    values: np.ndarray
    initialized: bool
    converged: bool
    times, values, initialized, converged = solver.simulate()
    assert initialized and converged
    output: Var = capture.out_vars[0]
    np.testing.assert_allclose(values[:, problem.uid2idx_vars[output.uid]],
                               np.asarray(expected), atol=1e-8)


def test_rms_dgs_clock_selector_chain_switches_at_zero() -> None:
    """Resolve both selectors from the same clock boundary through the RMS solver.

    :return: None.
    """
    definition: BlkDef = BlkDef()
    definition.ID = "clock-selector-chain"
    definition.loc_name = "Clock selector chain"
    definition.outputs = list(("switched", "window"))
    definition.internals = list(("clock_value", "comparison"))
    definition.params = list(("threshold",))
    definition.equations_raw = list((
        "clock_value = time()",
        "comparison = select_const(clock_value > threshold, 1, 0)",
        "switched = select(comparison < 0.5, -0.17, 0)",
        "window = select(time() > -0.002, 1, 0)",
    ))
    source: DgsCircuit = DgsCircuit()
    source.blkdefs.append(definition)
    parsed: ParsedDgsBlockDefinition = parse_dgs_block_definitions_from_circuit(source)[definition.ID]
    controller: Block = build_block_from_parsed(
        parsed=parsed, shared_signals=dict(), parameter_values=dict((("threshold", 0.0),)))

    # Attach the imported controls to a minimal network and prepare RMS normally.
    grid: gce.MultiCircuit = gce.MultiCircuit()
    bus: gce.Bus = gce.Bus(name="Slack", Vnom=110.0, is_slack=True)
    grid.add_bus(bus)
    initialize_bus_rms(bus, vf=grid.var_factory)
    generator: gce.Generator = gce.Generator(name="Source", P=0.0, r1=0.01, x1=0.1)
    grid.add_generator(bus, generator)
    generator.rms_model = build_thevenin_voltage_source(
        VarFactory(), resistance_pu=0.01, reactance_pu=0.1).block
    generator.rms_model.children.append(controller)
    set_rms_model(generator, generator.rms_model, grid.var_factory)
    pf: gce.PowerFlowResults = gce.power_flow(grid)
    assert pf.converged
    options: RmsOptions = RmsOptions(
        time_step=0.001, simulation_time=0.002, use_block_string_cache=False,
        initialization_method=RmsInitializationMethod.Explicit)
    problem: RmsProblemDae = RmsProblemDae(grid=grid, options=options, pf_results=pf, logger=Logger())
    problem.set_events_group(None)

    # Check that a step straddling zero gets split and that downstream output
    # already uses the new branch at the sample stamped zero.
    assert problem.get_next_forced_event_time(-0.0004, 0.0006) == 0.0
    problem.reset_boundary_update_state(-0.002)
    solver: BackEulerImplicitIntegration = BackEulerImplicitIntegration(
        problem=problem, t0=-0.002, t_end=0.002, h=0.001, max_iter=100)
    times: np.ndarray
    values: np.ndarray
    initialized: bool
    converged: bool
    times, values, initialized, converged = solver.simulate()
    assert initialized
    assert converged
    output: Var = controller.out_vars[0]
    np.testing.assert_allclose(times[1:], np.asarray((-0.001, 0.0, 0.001, 0.002)))
    np.testing.assert_allclose(values[1:, problem.uid2idx_vars[output.uid]],
                               np.asarray((-0.17, 0.0, 0.0, 0.0)), atol=1e-8)
    window: Var = controller.out_vars[1]
    np.testing.assert_allclose(values[:, problem.uid2idx_vars[window.uid]],
                               np.asarray((0.0, 1.0, 1.0, 1.0, 1.0)), atol=1e-8)

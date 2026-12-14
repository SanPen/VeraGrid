"""Bounded DGS integral states must stop windup and release on input reversal."""

from VeraGridEngine.IO.dgs.devices.dgs_circuit import DgsCircuit
from VeraGridEngine.IO.dgs.parser.blocks.dgs_to_blocks import (
    DgsGraphicalInitialization,
    bind_graphical_reference_states,
    build_block_from_parsed,
    parse_dgs_block_definitions_from_circuit,
)


from pathlib import Path
import numpy as np
import pytest

import VeraGridEngine.IO.dgs.devices as dgs_dev
import VeraGridEngine.api as gce
from VeraGridEngine.Devices.Events.rms_events_group import RmsEventsGroup
from VeraGridEngine.IO.dgs.dgs_to_veragrid import dgs_to_circuit
from VeraGridEngine.Simulations.Rms.numerical.back_euler_fx import BackEulerImplicitIntegration
from VeraGridEngine.Simulations.Rms.problems.rms_problem_dae import RmsProblemDae
from VeraGridEngine.Simulations.Rms.rms_options import RmsOptions
from VeraGridEngine.enumerations import DynamicSimulationMode, RmsInitializationMethod



def limited_definition(function='limstate', initial=0.):
    definition = dgs_dev.BlkDef()
    definition.ID = 'bounded_integrator'
    definition.loc_name = 'bounded_integrator'
    definition.states = ['x']
    definition.outputs = ['y']
    definition.params = ['drive', 'lower', 'upper']
    definition.equations_raw = [f'inc(x)={initial}', 'x.=drive', f'y={function}(x,lower,upper)']
    source = DgsCircuit()
    source.blkdefs.append(definition)
    return parse_dgs_block_definitions_from_circuit(source)[definition.ID]


@pytest.mark.parametrize('function', ['limstate', 'limstate_const'])
@pytest.mark.parametrize('initial,direction', [(0., 1.), (0., -1.), (.095, 1.), (-.095, -1.)])
def test_limited_integrator_hits_bound_and_releases_without_hidden_windup(function, initial, direction):
    from VeraGridEngine.Devices.Events.rms_event import RmsEvent
    path = Path(__file__).resolve().parents[2]/'data/grids/DGS/native_source_laws_pf2024/source_law_current.dgs'
    grid = dgs_to_circuit(str(path), use_dynamic_information=True, dynamic_simulation_mode=DynamicSimulationMode.RMS)
    host = grid.static_generators[0]
    parsed = limited_definition(function, initial)
    assert not parsed.unsupported_lines
    block = build_block_from_parsed(parsed, {}, {'drive': direction, 'lower': -.095, 'upper': .095})
    host.rms_model.children.append(block)
    drive = next(v for v in block.event_dict if v.name.endswith('__drive'))
    group = RmsEventsGroup(name='integrator reversal')
    grid.add_rms_events_group(group)
    grid.add_rms_event(RmsEvent(device=host, parameter=drive, time=.3, value=-direction,
                               group=group, force_step_alignment=True))
    pf = gce.power_flow(grid, options=gce.PowerFlowOptions(tolerance=1e-9))
    assert pf.converged
    options = RmsOptions(time_step=.01, simulation_time=.35, tolerance=1e-9, max_iter=100,
                         initialization_method=RmsInitializationMethod.Explicit)
    problem = RmsProblemDae(grid=grid, options=options, pf_results=pf)
    problem.set_events_group(group)
    times, values, initialized, converged = BackEulerImplicitIntegration(
        problem, t0=0., t_end=.35, h=.01, max_iter=100, tolerance=1e-9).simulate()
    assert initialized and converged and times[-1] == pytest.approx(.35)
    state = values[:, problem.uid2idx_vars[block.state_vars[0].uid]]
    assert np.isfinite(values).all()
    # The 0.095 bound lies between nominal 0.01 s integration steps.
    assert np.max(state) <= .095 + 1e-8 and np.min(state) >= -.095 - 1e-8
    assert state[np.argmin(abs(times-.29))] == pytest.approx(direction*.095, abs=1e-8)
    # Five reversed steps must immediately unwind by 0.05, irrespective of
    # how long the integrator previously spent at its bound.
    assert state[-1] == pytest.approx(direction*.045, abs=1e-7)


@pytest.mark.parametrize(('initial', 'expected', 'state_dependent_bound', 'graphical', 'implicit_seed'),
                         ((1.0, 0.3, False, False, False), (-0.13, -0.095, False, False, False),
                          (0.2, 0.2, True, False, False), (1.0, 0.3, False, True, False),
                          (0.0, 0.5, False, False, True)))
def test_limstate_initial_state_is_projected_to_its_bound(initial: float,
                                                        expected: float,
                                                        state_dependent_bound: bool,
                                                        graphical: bool,
                                                        implicit_seed: bool) -> None:
    """Project a seed to exact parameter bounds without adding a state-dependent initialization cycle.

    :param initial: Value from the source inc expression.
    :param expected: Feasible initial coordinate at the start of integration.
    :param state_dependent_bound: Whether the upper bound depends on the state it limits.
    :param graphical: Whether the enclosing macro declares the seed and supplies the upper bound.
    :param implicit_seed: Whether the startup expression is an equation in the state itself.
    """
    path: Path = Path(__file__).resolve().parents[2] / 'data/grids/DGS/native_source_laws_pf2024/source_law_current.dgs'
    grid = dgs_to_circuit(str(path), use_dynamic_information=True, dynamic_simulation_mode=DynamicSimulationMode.RMS)
    host = grid.static_generators[0]
    parsed = limited_definition('limstate', initial)
    parameters: dict[str, float] = dict(drive=0.0, lower=-0.095, upper=0.3)
    if state_dependent_bound:
        # Adding x → upper here would cycle with the source initializer upper → x.
        parsed.blkdef.params = ['drive', 'lower']
        parsed.blkdef.internals = ['upper']
        parsed.blkdef.equations_raw += ['inc(upper)=1+x', 'upper=1+x']
        source: DgsCircuit = DgsCircuit()
        source.blkdefs.append(parsed.blkdef)
        parsed = parse_dgs_block_definitions_from_circuit(source)[parsed.blkdef.ID]
        parameters.pop('upper')
    elif implicit_seed:
        parsed.blkdef.equations_raw[0] = 'inc(x)=2*x-0.5'
        source = DgsCircuit()
        source.blkdefs.append(parsed.blkdef)
        parsed = parse_dgs_block_definitions_from_circuit(source)[parsed.blkdef.ID]
        parameters['lower'] = 0.0
        parameters['upper'] = 1.0
    else:
        pass
    assert not parsed.unsupported_lines
    # Zero drive isolates startup behavior from integration and events.
    if graphical:
        parsed.blkdef.params = ['drive', 'lower']
        parsed.blkdef.inputs = ['upper']
        parsed.blkdef.equations_raw = parsed.blkdef.equations_raw[1:]
        parent_definition: dgs_dev.BlkDef = dgs_dev.BlkDef()
        parent_definition.ID = 'parent_integrator'
        parent_definition.loc_name = 'parent_integrator'
        parent_definition.states = ['xp']
        parent_definition.params = ['a1u']
        parent_definition.equations_raw = [f'inc(xp)={initial}']
        graphical_source: DgsCircuit = DgsCircuit()
        graphical_source.blkdefs.extend((parent_definition, parsed.blkdef))
        definitions = parse_dgs_block_definitions_from_circuit(graphical_source)
        assembly: DgsGraphicalInitialization = DgsGraphicalInitialization()
        child = definitions[parsed.blkdef.ID]
        parent = definitions[parent_definition.ID]
        parameters.pop('upper')
        block = build_block_from_parsed(child, dict(), parameters, initialization=assembly)
        root = build_block_from_parsed(parent, dict(), dict(a1u=0.3), initialization=assembly)
        root.children.append(block)
        reference: dgs_dev.BlkRef = dgs_dev.BlkRef()
        reference.states = ['xp']
        bind_graphical_reference_states(reference, child, block, parent, root, assembly)
        # Bind the child's upper-limit input to the parent's parameter before materializing inc().
        assembly.connect(block.in_vars[0], next(iter(root.event_dict)))
        assembly.materialize(root)
    else:
        block = build_block_from_parsed(parsed, dict(), parameters)
        root = block
    host.rms_model.children.append(root)
    group: RmsEventsGroup = RmsEventsGroup(name='No events')
    grid.add_rms_events_group(group)
    pf = gce.power_flow(grid, options=gce.PowerFlowOptions(tolerance=1e-9))
    assert pf.converged
    options: RmsOptions = RmsOptions(time_step=0.001, simulation_time=0.002, tolerance=1e-9, max_iter=40,
                                     initialization_method=RmsInitializationMethod.Explicit)
    problem: RmsProblemDae = RmsProblemDae(grid=grid, options=options, pf_results=pf)
    problem.set_events_group(group)
    index: int = problem.uid2idx_vars[block.state_vars[0].uid]
    assert problem.get_x0()[index] == expected
    times, values, initialized, converged = BackEulerImplicitIntegration(
        problem, t0=0.0, t_end=0.002, h=0.001, max_iter=40, tolerance=1e-9).simulate()
    assert initialized and converged
    np.testing.assert_array_equal(times, np.array((0.0, 0.001, 0.002)))
    assert np.isfinite(values).all()
    np.testing.assert_allclose(values[:, index], expected, atol=1e-12, rtol=0.0)


@pytest.mark.parametrize('function', ['limstate', 'limstate_const'])
def test_limstate_rejects_an_algebraic_argument(function):
    parsed = limited_definition(function)
    parsed.blkdef.equations_raw[-1] = f'y={function}(2*x,lower,upper)'
    source = DgsCircuit()
    source.blkdefs.append(parsed.blkdef)
    result = parse_dgs_block_definitions_from_circuit(source)[parsed.blkdef.ID]
    assert result.unsupported_lines == [f'y={function}(2*x,lower,upper)']

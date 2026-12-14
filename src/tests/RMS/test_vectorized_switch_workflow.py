"""Compile and advance a switched network through each vectorized RMS path."""

from VeraGridEngine.IO.dgs.parser.dynamics.dgs_rms_preparation import prepare_dgs_circuit_for_rms


import numpy as np
import pytest

from VeraGridEngine.basic_structures import Logger
from VeraGridEngine.Devices.Branches.line import Line
from VeraGridEngine.Devices.Branches.switch import Switch
from VeraGridEngine.Devices.Events.rms_events_group import RmsEventsGroup
from VeraGridEngine.Devices.Injections.generator import Generator
from VeraGridEngine.Devices.Injections.load import Load
from VeraGridEngine.Devices.Substation.bus import Bus
from VeraGridEngine.Devices.multi_circuit import MultiCircuit

from VeraGridEngine.Simulations.PowerFlow.power_flow_driver import PowerFlowDriver
from VeraGridEngine.Simulations.Rms.numerical.back_euler_fx import BackEulerImplicitIntegration
from VeraGridEngine.Simulations.Rms.problems.rms_problem_dae_full_vectorized import RmsProblemDaeFullVec
from VeraGridEngine.Simulations.Rms.problems.rms_problem_dae_full_vectorized_numba_comp import RmsProblemDaeFullVec as CompiledFullVec
from VeraGridEngine.Simulations.Rms.problems.rms_problem_template import RmsProblemTemplate
from VeraGridEngine.Simulations.Rms.rms_options import RmsOptions


@pytest.mark.parametrize('problem_class', (RmsProblemDaeFullVec, CompiledFullVec))
def test_vectorized_switch_terminals_compile_and_advance(problem_class: type[RmsProblemTemplate]) -> None:
    """Retain switch voltage dependencies through compilation and integration.

    :param problem_class: Existing full-vectorized RMS implementation under test.
    :return: None.
    """
    grid: MultiCircuit = MultiCircuit(Sbase=100.0)
    reference: Bus = Bus(name='Reference', Vnom=110.0, is_slack=True)
    junction: Bus = Bus(name='Junction', Vnom=110.0)
    demand: Bus = Bus(name='Demand', Vnom=110.0)
    bus: Bus
    for bus in (reference, junction, demand):
        grid.add_bus(bus)
    source: Generator = grid.add_generator(reference, Generator(vset=1.0))
    grid.add_switch(Switch(bus_from=reference, bus_to=junction, active=True))
    grid.add_line(Line(bus_from=junction, bus_to=demand, r=0.01, x=0.1))
    grid.add_load(demand, Load(P=20.0, Q=5.0))
    power_flow: PowerFlowDriver = PowerFlowDriver(grid)
    power_flow.run()
    assert power_flow.results.converged
    prepare_dgs_circuit_for_rms(
        circuit=grid, external_grid_source_ids=set((source.idtag,)), logger=Logger())
    problem: RmsProblemTemplate = problem_class(grid=grid, options=RmsOptions(), pf_results=power_flow.results)
    # Compilation must bind switch terminal Vm/Va exactly like line terminals.
    problem.set_events_group(RmsEventsGroup())
    values: np.ndarray = problem.get_x0()
    derivatives: np.ndarray = problem.get_dx0()
    assert np.max(abs(problem.rhs_algebraic(values, derivatives))) < 1e-6
    solver: BackEulerImplicitIntegration = BackEulerImplicitIntegration(
        problem=problem, t0=0.0, t_end=0.001, h=0.001, max_iter=25)
    times: np.ndarray
    trajectory: np.ndarray
    initialized: bool
    converged: bool
    times, trajectory, initialized, converged = solver.simulate()
    assert initialized and converged
    assert times[-1] == pytest.approx(0.001)
    assert np.all(np.isfinite(trajectory))

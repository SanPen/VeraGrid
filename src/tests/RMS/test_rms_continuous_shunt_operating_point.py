"""Verify the power flow reports shared voltage-shunt Q and RMS starts from that report."""
import numpy as np
import pytest

import VeraGridEngine.api as gce
from VeraGridEngine.enumerations import GeneratorControlMode, ShuntControlMode, SolverType
from VeraGridEngine.Simulations.Rms.problems.rms_problem_template import RmsProblemTemplate


def build_shunt_grid() -> gce.MultiCircuit:
    """Create a loaded network with one voltage-controlled shunt.

    :return: Network ready for joint reactive-power allocation.
    """
    grid: gce.MultiCircuit = gce.MultiCircuit(Sbase=100.)
    slack: gce.Bus = gce.Bus(name='Slack', Vnom=110., is_slack=True)
    terminal: gce.Bus = gce.Bus(name='SVC bus', Vnom=110.)
    grid.add_bus(slack)
    grid.add_bus(terminal)
    grid.add_generator(slack, gce.Generator(name='Reference', vset=1.))
    grid.add_line(gce.Line(bus_from=slack, bus_to=terminal, r=.01, x=.08))
    grid.add_load(terminal, gce.Load(P=40., Q=30.))
    # Start with zero fixed B: the PV equation supplies the controlled output.
    shunt: gce.ControllableShunt = gce.ControllableShunt(
        name='Voltage controller', number_of_steps=1, step=0, B=0., G=0.,
        Bmin=-20., Bmax=20., control_mode=ShuntControlMode.Continuous)
    shunt.b_steps = np.zeros(1, dtype=float)
    grid.add_controllable_shunt(terminal, shunt)
    return grid


@pytest.mark.parametrize('behind_switches', (False, True))
@pytest.mark.parametrize('initial_b', (0.0, 5.0))
def test_generator_and_voltage_shunt_share_one_solved_bus_residual(
        initial_b: float, behind_switches: bool) -> None:
    """Do not assign the entire bus Q residual to both physical controllers.

    :param initial_b: Initially stamped shunt susceptance in MVAr at unit voltage.
    :param behind_switches: Place the load and SVC on separate contracted terminals.
    :return: None.
    """
    grid: gce.MultiCircuit = build_shunt_grid()
    shunt: gce.ControllableShunt = grid.controllable_shunts[0]
    shunt.B = initial_b
    shunt.b_steps[0] = initial_b
    shunt.control_mode = ShuntControlMode.Continuous
    shunt.Vset = 1.
    if behind_switches:
        load_bus: gce.Bus = grid.add_bus(gce.Bus(name='Load terminal', Vnom=110.))
        svc_bus: gce.Bus = grid.add_bus(gce.Bus(name='SVC terminal', Vnom=110.))
        grid.add_switch(gce.Switch(bus_from=grid.buses[1], bus_to=load_bus, active=True))
        grid.add_switch(gce.Switch(bus_from=grid.buses[1], bus_to=svc_bus, active=True))
        grid.loads[0].bus = load_bus
        shunt.bus = svc_bus
    else:
        pass
    grid.add_generator(grid.buses[1], gce.Generator(
        name='Local voltage regulator', P=0., vset=1., Qmin=-100., Qmax=100.,
        control_mode=GeneratorControlMode.V))
    result: gce.PowerFlowResults = gce.power_flow(grid, gce.PowerFlowOptions(
        solver_type=SolverType.NR, tolerance=1e-10, retry_with_other_methods=False))
    assert result.converged
    assert abs(result.voltage[1]) == pytest.approx(1., abs=1e-9)
    original_gen_q: np.ndarray = result.gen_q.copy()
    original_shunt_q: np.ndarray = result.shunt_q.copy()
    problem: RmsProblemTemplate = RmsProblemTemplate()
    problem.grid = grid
    problem.power_flow_results = result
    initial: dict[str, complex] = problem.get_injection_init_data(grid.get_bus_index_dict())
    generator_q: float = initial[grid.generators[1].idtag].imag * grid.Sbase
    shunt_q: float = initial[shunt.idtag].imag * grid.Sbase
    assert generator_q > 0.
    assert shunt_q > 0.
    assert result.St[0].imag + 30. - shunt_q - generator_q == pytest.approx(0., abs=1e-7)
    # The power flow report already holds the shared allocation, and RMS starts
    # from it without changing it: shunt_q uses the consumption convention.
    assert result.gen_q[1] == pytest.approx(generator_q, abs=1e-9)
    assert -result.shunt_q[len(grid.shunts)] == pytest.approx(shunt_q, abs=1e-9)
    np.testing.assert_array_equal(result.gen_q, original_gen_q)
    np.testing.assert_array_equal(result.shunt_q, original_shunt_q)

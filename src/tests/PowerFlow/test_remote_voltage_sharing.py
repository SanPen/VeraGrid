"""Exercise shared remote-voltage regulation through the normal PF driver."""

import numpy as np
import pytest

import VeraGridEngine.api as gce
from VeraGridEngine.Compilers.circuit_to_data import compile_numerical_circuit_at
from VeraGridEngine.DataStructures.numerical_circuit import NumericalCircuit
from VeraGridEngine.Simulations.PowerFlow.Formulations.pf_full_acdc_with_negative_poles import PfAcDcWithNegativePoles
from VeraGridEngine.Utils.Sparse.csc2 import mat_to_scipy


def make_shared_control_grid(merged_target: bool) -> gce.MultiCircuit:
    """Build two generators sharing a loaded remote voltage target.

    :param merged_target: Put the control target behind a closed reducible switch.
    :return: Grid containing a local load at one generator connection bus.
    """
    grid: gce.MultiCircuit = gce.MultiCircuit()
    slack: gce.Bus = grid.add_bus(gce.Bus(name='Reference', Vnom=110.0, is_slack=True))
    first: gce.Bus = grid.add_bus(gce.Bus(name='First generator', Vnom=110.0))
    second: gce.Bus = grid.add_bus(gce.Bus(name='Second generator', Vnom=110.0))
    load: gce.Bus = grid.add_bus(gce.Bus(name='Controlled load', Vnom=110.0))
    target: gce.Bus = load
    if merged_target:
        target = grid.add_bus(gce.Bus(name='Control measurement', Vnom=110.0))
        grid.add_switch(gce.Switch(bus_from=load, bus_to=target, active=True))
    else:
        pass
    grid.add_generator(slack, gce.Generator(name='Reference', vset=1.0, Snom=1000.0))
    grid.add_generator(first, gce.Generator(name='First', idtag='first', P=20.0, Snom=100.0,
        vset=1.02, Qmin=-1000.0, Qmax=1000.0))
    grid.add_generator(second, gce.Generator(name='Second', idtag='second', P=30.0, Snom=50.0,
        vset=1.02, Qmin=-1000.0, Qmax=1000.0))
    grid.generators[1].control_bus = target
    grid.generators[2].control_bus = target
    grid.add_line(gce.Line(bus_from=slack, bus_to=first, r=0.01, x=0.1))
    grid.add_line(gce.Line(bus_from=slack, bus_to=second, r=0.02, x=0.15))
    grid.add_line(gce.Line(bus_from=first, bus_to=load, r=0.01, x=0.08))
    grid.add_line(gce.Line(bus_from=second, bus_to=load, r=0.01, x=0.12))
    grid.add_load(load, gce.Load(P=100.0, Q=70.0))
    grid.add_load(first, gce.Load(P=5.0, Q=10.0))
    return grid


@pytest.mark.parametrize('merged_target', (False, True))
@pytest.mark.parametrize('solver', (gce.SolverType.NR, gce.SolverType.LM))
def test_remote_voltage_and_rated_q_sharing(merged_target: bool, solver: gce.SolverType) -> None:
    """Regulate one remote voltage while sharing equipment Q by rating.

    :param merged_target: Exercise contraction of the control corridor.
    :param solver: Nonlinear PF method.
    :return: None.
    """
    grid: gce.MultiCircuit = make_shared_control_grid(merged_target)
    result: gce.PowerFlowResults = gce.power_flow(grid, gce.PowerFlowOptions(
        solver_type=solver, retry_with_other_methods=False, control_q=False, tolerance=1e-9))
    assert result.converged
    np.testing.assert_allclose(abs(result.voltage[3]), 1.02, atol=1e-8)
    np.testing.assert_allclose(result.gen_q[1] / 100.0, result.gen_q[2] / 50.0, atol=1e-8)
    np.testing.assert_allclose(result.Sbus[1].imag, result.gen_q[1] - 10.0, atol=1e-7)


def test_shared_remote_controller_retains_target_when_one_generator_saturates() -> None:
    """Release a saturated source without releasing a still-regulated target.

    :return: None.
    """
    grid: gce.MultiCircuit = make_shared_control_grid(False)
    grid.generators[1].Qmax = 5.0
    result: gce.PowerFlowResults = gce.power_flow(grid, gce.PowerFlowOptions(
        control_q=True, retry_with_other_methods=False, tolerance=1e-9, max_iter=100))
    assert result.converged
    np.testing.assert_allclose(result.gen_q[1], 5.0, atol=1e-7)
    np.testing.assert_allclose(abs(result.voltage[3]), 1.02, atol=1e-8)
    assert result.gen_q[2] > 5.0


def test_complete_formulation_generator_q_includes_fixed_reactor_once() -> None:
    """Reconstruct generator Q from branch flows, loads and reactor consumption.

    :return: None.
    """
    grid: gce.MultiCircuit = make_shared_control_grid(False)
    grid.add_shunt(bus=grid.buses[0], api_obj=gce.Shunt(name="reference reactor", B=-20.0))
    grid.add_shunt(bus=grid.buses[1], api_obj=gce.Shunt(name="source reactor", B=-40.0))
    result: gce.PowerFlowResults = gce.power_flow(grid, gce.PowerFlowOptions(
        solver_type=gce.SolverType.LM, retry_with_other_methods=False, control_q=False, tolerance=1e-9))
    assert result.converged
    source_q: float = float(result.St[0].imag + result.Sf[2].imag + 10.0
                            + 40.0 * abs(result.voltage[1]) ** 2)
    slack_q: float = float(result.Sf[0].imag + result.Sf[1].imag + 20.0 * abs(result.voltage[0]) ** 2)
    assert result.gen_q[1] == pytest.approx(source_q, abs=1e-6)
    assert result.gen_q[0] == pytest.approx(slack_q, abs=1e-6)


def test_three_source_remote_voltage_sharing() -> None:
    """Share one remote target across three buses and repeat the reference row.

    :return: None.
    """
    grid: gce.MultiCircuit = make_shared_control_grid(False)
    third_bus: gce.Bus = grid.add_bus(gce.Bus(name='Third generator', Vnom=110.0))
    third_generator: gce.Generator = grid.add_generator(
        third_bus, gce.Generator(name='Third', P=10.0, Snom=25.0,
                                 vset=1.02, Qmin=-1000.0, Qmax=1000.0))
    third_generator.control_bus = grid.buses[3]
    grid.add_line(gce.Line(bus_from=grid.buses[0], bus_to=third_bus, r=0.02, x=0.2))
    grid.add_line(gce.Line(bus_from=third_bus, bus_to=grid.buses[3], r=0.01, x=0.1))

    result: gce.PowerFlowResults = gce.power_flow(grid, gce.PowerFlowOptions(
        retry_with_other_methods=False, control_q=False, tolerance=1e-9))
    assert result.converged
    np.testing.assert_allclose(abs(result.voltage[3]), 1.02, atol=1e-8)
    np.testing.assert_allclose(result.gen_q[1] / 100.0, result.gen_q[2] / 50.0, atol=1e-8)
    np.testing.assert_allclose(result.gen_q[1] / 100.0, result.gen_q[3] / 25.0, atol=1e-8)

    nc: NumericalCircuit = compile_numerical_circuit_at(grid)
    maximum, minimum = nc.get_reactive_power_limits()
    problem: PfAcDcWithNegativePoles = PfAcDcWithNegativePoles(
        V0=nc.bus_data.Vbus.copy(), S0=nc.get_power_injections_pu(),
        I0=nc.get_current_injections_pu(), Y0=-nc.get_admittance_injections_pu(),
        Qmin=minimum, Qmax=maximum, nc=nc,
        options=gce.PowerFlowOptions(control_q=False), logger=gce.Logger())
    problem.update(problem.var2x())
    analytical: np.ndarray = mat_to_scipy(problem.Jacobian(autodiff=False)).toarray()
    numerical: np.ndarray = mat_to_scipy(problem.Jacobian(autodiff=True)).toarray()
    np.testing.assert_allclose(analytical, numerical, atol=2e-5, rtol=1e-5)


def test_shared_remote_control_jacobian() -> None:
    """Check the sharing rows against differentiation of the full PF residual.

    :return: None.
    """
    grid: gce.MultiCircuit = make_shared_control_grid(False)
    nc: NumericalCircuit = compile_numerical_circuit_at(grid)
    maximum, minimum = nc.get_reactive_power_limits()
    problem: PfAcDcWithNegativePoles = PfAcDcWithNegativePoles(
        V0=nc.bus_data.Vbus.copy(), S0=nc.get_power_injections_pu(),
        I0=nc.get_current_injections_pu(), Y0=-nc.get_admittance_injections_pu(),
        Qmin=minimum, Qmax=maximum, nc=nc,
        options=gce.PowerFlowOptions(control_q=False), logger=gce.Logger())
    point: np.ndarray = problem.var2x()
    problem.update(point)
    analytical: np.ndarray = mat_to_scipy(problem.Jacobian(autodiff=False)).toarray()
    numerical: np.ndarray = mat_to_scipy(problem.Jacobian(autodiff=True)).toarray()
    assert analytical.shape[0] == analytical.shape[1]
    np.testing.assert_allclose(analytical, numerical, atol=2e-5, rtol=1e-5)

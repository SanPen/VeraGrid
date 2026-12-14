"""Verify shared PV-to-PQ switching preserves physical device injections."""
from enum import Enum

import numpy as np
import pytest

from VeraGridEngine.Devices.multi_circuit import MultiCircuit
from VeraGridEngine.Devices.Substation.bus import Bus
from VeraGridEngine.Devices.Branches.line import Line
from VeraGridEngine.Devices.Injections.generator import Generator
from VeraGridEngine.Devices.Injections.load import Load
from VeraGridEngine.Devices.Injections.static_generator import StaticGenerator
from VeraGridEngine.Devices.Injections.external_grid import ExternalGrid
from VeraGridEngine.Devices.Injections.current_injection import CurrentInjection
from VeraGridEngine.Devices.Branches.switch import Switch
from VeraGridEngine.Compilers.circuit_to_data import compile_numerical_circuit_at
from VeraGridEngine.DataStructures.numerical_circuit import NumericalCircuit
from VeraGridEngine.Simulations.PowerFlow.power_flow_options import PowerFlowOptions
from VeraGridEngine.Simulations.PowerFlow.power_flow_results import NumericPowerFlowResults, PowerFlowResults
from VeraGridEngine.Simulations.PowerFlow.power_flow_driver import PowerFlowDriver
from VeraGridEngine.Simulations.PowerFlow.Formulations.pf_formulation_template import PfFormulationTemplate
from VeraGridEngine.Simulations.PowerFlow.Formulations.pf_basic_formulation import PfBasicFormulation
from VeraGridEngine.Simulations.PowerFlow.Formulations.pf_full_acdc_with_negative_poles import PfAcDcWithNegativePoles
from VeraGridEngine.Simulations.PowerFlow.Formulations.pf_full_acdc_with_negative_poles_sc import PfAcDcWithNegativePolesSc
from VeraGridEngine.Simulations.PowerFlow.NumericalMethods.newton_raphson_fx import newton_raphson_fx
from VeraGridEngine.Simulations.SigmaAnalysis.sigma_dpr import DprSigmaResult, sigma_dpr
from VeraGridEngine.Topology.simulation_indices import SimulationIndices
from VeraGridEngine.Topology.admittance_matrices import AdmittanceMatrices, SeriesAdmittanceMatrices
from VeraGridEngine.basic_structures import Logger
from VeraGridEngine.enumerations import BusMode, ExternalGridMode, SolverType


class LimitFormulation(Enum):
    """Balanced formulation paths sharing equipment reactive-limit semantics."""
    Basic = 0
    Full = 1
    ShortCircuit = 2


def build_reactive_limit_grid(target_voltage: float, current_q: float) -> MultiCircuit:
    """Build a shared physical local-load case for all solver paths.

    :param target_voltage: Generator voltage target in per unit.
    :param current_q: Inductive current-load coefficient at unit voltage in MVAr.
    :return: Two-bus network with generator limits of -10 and +20 MVAr.
    """
    grid: MultiCircuit = MultiCircuit(Sbase=100.0)
    reference: Bus = grid.add_bus(Bus(name="Reference", Vnom=110.0, is_slack=True))
    target: Bus = grid.add_bus(Bus(name="PV and load", Vnom=110.0))
    grid.add_generator(reference, Generator(vset=1.0))
    grid.add_generator(target, Generator(P=10.0, vset=target_voltage, Qmin=-10.0, Qmax=20.0))
    grid.add_load(target, Load(P=40.0, Q=30.0, Ii=-current_q))
    grid.add_line(Line(bus_from=reference, bus_to=target, r=0.01, x=0.1))
    return grid


@pytest.mark.parametrize("current_q", (0.0, 5.0))
@pytest.mark.parametrize("formulation", tuple(LimitFormulation))
@pytest.mark.parametrize("target_voltage,expected_q", ((1.1, 20.0), (0.9, -10.0)))
def test_pv_limit_retains_local_load_across_formulations(
        formulation: LimitFormulation, target_voltage: float, expected_q: float, current_q: float) -> None:
    """Solve the local-load reproducer through each shared control caller.

    :param formulation: Numerical formulation selected explicitly without fallback.
    :param target_voltage: Voltage target that saturates the upper or lower Q limit.
    :param expected_q: Physical generator output at the selected limit in MVAr.
    :param current_q: Additional inductive current-load coefficient in MVAr at unit voltage.
    :return: None.
    """
    grid: MultiCircuit = build_reactive_limit_grid(target_voltage, current_q)
    logger: Logger = Logger()
    nc: NumericalCircuit = compile_numerical_circuit_at(grid, logger=logger)
    voltage: np.ndarray = nc.bus_data.Vbus.copy()
    specified: np.ndarray = nc.get_power_injections_pu()
    current: np.ndarray = nc.get_current_injections_pu()
    admittance: np.ndarray = nc.get_admittance_injections_pu()
    upper: np.ndarray
    lower: np.ndarray
    upper, lower = nc.get_reactive_power_limits()
    options: PowerFlowOptions = PowerFlowOptions(
        solver_type=SolverType.NR, control_q=True, tolerance=1e-10,
        max_iter=50, retry_with_other_methods=False)
    # Explicit construction makes every caller execute the same saturation
    # workflow; automatic solver selection must not hide an untested path.
    problem: PfFormulationTemplate
    if formulation == LimitFormulation.Basic:
        problem = PfBasicFormulation(voltage, specified, current, admittance, lower, upper, nc, options)
    elif formulation == LimitFormulation.Full:
        problem = PfAcDcWithNegativePoles(voltage, specified, current, admittance, lower, upper, nc, options, logger)
    else:
        problem = PfAcDcWithNegativePolesSc(
            voltage, specified, current, admittance, np.zeros(nc.nconv, dtype=complex),
            None, None, lower, upper, nc, options, logger)
    result: NumericPowerFlowResults = newton_raphson_fx(
        problem=problem, tol=1e-10, max_iter=50, logger=logger)
    assert result.converged, formulation
    # With one line, its target-terminal flow independently gives the net
    # node injection. Add the known load to recover physical generator Q.
    net_q: float = float(result.St[0].imag)
    if formulation == LimitFormulation.ShortCircuit:
        # ShortCircuit uses a network-frame Norton current phasor.
        current_load_q: float = current_q * float(result.V[1].real)
    else:
        # Conventional ZIP current follows the voltage magnitude.
        current_load_q = current_q * float(abs(result.V[1]))
    assert net_q == pytest.approx(expected_q - 30.0 - current_load_q, abs=1e-6)
    assert net_q + 30.0 + current_load_q == pytest.approx(expected_q, abs=1e-6)
    assert abs(abs(result.V[1]) - target_voltage) > 1e-4


@pytest.mark.parametrize("solver", (SolverType.IWAMOTO, SolverType.FASTDECOUPLED, SolverType.GAUSS, SolverType.HELM))
@pytest.mark.parametrize("target_voltage,expected_q", ((1.1, 20.0), (0.9, -10.0)))
def test_legacy_solver_limit_keeps_local_load(
        solver: SolverType, target_voltage: float, expected_q: float) -> None:
    """Preserve local load Q through each legacy solver's real control loop.

    :param solver: Numerical algorithm selected without solver fallback.
    :param target_voltage: Voltage target exceeding the upper or lower capability.
    :param expected_q: Physical generator Q at that limit in MVAr.
    :return: None.
    """
    grid: MultiCircuit = build_reactive_limit_grid(target_voltage, 0.0)
    driver: PowerFlowDriver = PowerFlowDriver(grid, PowerFlowOptions(
        solver_type=solver, control_q=True, tolerance=1e-9,
        max_iter=200, retry_with_other_methods=False))
    driver.run()
    result: PowerFlowResults = driver.results
    assert result.converged, solver
    assert result.gen_q[1] == pytest.approx(expected_q, abs=1e-5)
    assert result.St[0].imag == pytest.approx(expected_q - 30.0, abs=1e-5)
    assert result.Sbus[1].imag == pytest.approx(expected_q - 30.0, abs=1e-5)


@pytest.mark.parametrize("target_voltage,expected_q", ((1.1, 20.0), (0.9, -10.0)))
def test_sigma_dpr_limit_keeps_local_load(target_voltage: float, expected_q: float) -> None:
    """Keep the sigma diagnostic's controlled PF path physically balanced.

    :param target_voltage: Voltage target exceeding the upper or lower Q limit.
    :param expected_q: Generator reactive output at that limit in MVAr.
    :return: None.
    """
    grid: MultiCircuit = build_reactive_limit_grid(target_voltage, 0.0)
    nc: NumericalCircuit = compile_numerical_circuit_at(grid)
    specified: np.ndarray = nc.get_power_injections_pu()
    indices: SimulationIndices = nc.get_simulation_indices(Sbus=specified)
    admittance: AdmittanceMatrices = nc.get_admittance_matrices()
    series: SeriesAdmittanceMatrices = nc.get_series_admittance_matrices()
    upper: np.ndarray
    lower: np.ndarray
    upper, lower = nc.get_reactive_power_limits()
    result: DprSigmaResult = sigma_dpr(
        nc=nc, Ybus=admittance.Ybus, Yshunt_bus=admittance.Yshunt_bus,
        Yseries=series.Yseries, V0=nc.bus_data.Vbus, S0=specified, Ysh0=series.Yshunt,
        pq=indices.pq, pv=indices.pv, vd=indices.vd, no_slack=indices.no_slack,
        pqv=indices.pqv, p=indices.p, control_q=True, Qmin=lower, Qmax=upper,
        tolerance=1e-9, max_coefficients=50, logger=Logger())
    assert result.converged
    # Evaluate actual terminal power from the final voltage and line matrix;
    # sigma metadata cannot substitute for a physically settled PF solution.
    terminal_q: float = float((result.V[1] * np.conj((admittance.Yt @ result.V)[0])).imag * grid.Sbase)
    assert terminal_q == pytest.approx(expected_q - 30.0, abs=1e-5)


@pytest.mark.parametrize("control_remote_voltage", (True, False), ids=("remote-enabled", "remote-disabled"))
@pytest.mark.parametrize("merge_source,merge_target", ((False, False), (True, False), (False, True), (True, True)))
@pytest.mark.parametrize("solver", (SolverType.NR, SolverType.LM, SolverType.HELM))
@pytest.mark.parametrize("target_voltage,expected_q", ((1.1, 20.0), (0.9, -10.0)))
def test_remote_p_pqv_limit_keeps_both_loads(
        target_voltage: float, expected_q: float, solver: SolverType,
        merge_source: bool, merge_target: bool, control_remote_voltage: bool) -> None:
    """Apply local equipment limits while releasing the remote voltage target.

    :param target_voltage: Remote voltage request exceeding equipment capability.
    :param expected_q: Local generator output at its upper or lower limit in MVAr.
    :param solver: Remote-control-capable solver selected without fallback.
    :param merge_source: Connect the generator through a reducible switch.
    :param merge_target: Connect the controlled bus through a reducible switch.
    :param control_remote_voltage: Honor the remote target or regulate locally.
    :return: None.
    """
    grid: MultiCircuit = build_reactive_limit_grid(target_voltage, 0.0)
    local: Bus = grid.buses[1]
    remote: Bus = grid.add_bus(Bus(name="Remote controlled load", Vnom=110.0))
    grid.add_line(Line(bus_from=local, bus_to=remote, r=0.005, x=0.05))
    if merge_source:
        terminal: Bus = grid.add_bus(Bus(name="Generator switch terminal", Vnom=110.0))
        grid.add_switch(Switch(bus_from=local, bus_to=terminal, active=True))
        grid.generators[1].bus = terminal
    else:
        pass
    if merge_target:
        remote_terminal: Bus = grid.add_bus(Bus(name="Control switch terminal", Vnom=110.0))
        grid.add_switch(Switch(bus_from=remote, bus_to=remote_terminal, active=True))
        remote = remote_terminal
    else:
        pass
    grid.generators[1].control_bus = remote
    grid.add_load(remote, Load(P=10.0, Q=5.0))
    nc: NumericalCircuit = compile_numerical_circuit_at(grid, control_remote_voltage=control_remote_voltage)
    source_index: int = grid.get_bus_index_dict()[grid.generators[1].bus]
    target_index: int = grid.get_bus_index_dict()[remote]
    expected_source_mode: BusMode = BusMode.P_tpe if control_remote_voltage else BusMode.PV_tpe
    expected_target_mode: BusMode = BusMode.PQV_tpe if control_remote_voltage else BusMode.PQ_tpe
    assert nc.bus_data.bus_types[source_index] == expected_source_mode.value
    assert nc.bus_data.bus_types[target_index] == expected_target_mode.value
    assert nc.get_voltage_control_bus_indices()[source_index] == (target_index if control_remote_voltage else source_index)
    assert nc.bus_data.q_fixed[1] == -30.0
    assert nc.bus_data.q_fixed[target_index] == -5.0
    nc.process_reducible_branches()
    assert nc.get_voltage_control_bus_indices()[1] == (2 if control_remote_voltage else 1)
    driver: PowerFlowDriver = PowerFlowDriver(grid, PowerFlowOptions(
        solver_type=solver, control_q=True, control_remote_voltage=control_remote_voltage,
        tolerance=1e-9, max_iter=100, retry_with_other_methods=False))
    driver.run()
    result: PowerFlowResults = driver.results
    assert result.converged
    assert result.gen_q[1] == pytest.approx(expected_q, abs=1e-5)
    # Two incident line terminals give the local source's physical balance.
    local_line_q: float = float(result.St[0].imag + result.Sf[1].imag)
    assert local_line_q + 30.0 == pytest.approx(expected_q, abs=1e-5)
    assert result.St[1].imag == pytest.approx(-5.0, abs=1e-5)
    assert abs(abs(result.voltage[2]) - target_voltage) > 1e-4
    assert tuple(load.Q for load in grid.loads) == (30.0, 5.0)


@pytest.mark.parametrize("behind_switch", (False, True))
def test_compiled_load_like_q_is_removed_before_generator_allocation(behind_switch: bool) -> None:
    """Use one compiled sign/unit convention for every fixed load-like source.

    :param behind_switch: Put all load-like injections behind an ideal switch.
    :return: None.
    """
    grid: MultiCircuit = build_reactive_limit_grid(1.1, 0.0)
    terminal: Bus
    if behind_switch:
        terminal = grid.add_bus(Bus(name="Load-like terminal", Vnom=110.0))
        grid.add_switch(Switch(bus_from=grid.buses[1], bus_to=terminal, active=True))
        grid.loads[0].bus = terminal
    else:
        terminal = grid.buses[1]
    fixed_source: StaticGenerator = StaticGenerator(Q=7000.0)
    fixed_source.use_kw = True
    grid.add_static_generator(terminal, fixed_source)
    grid.add_static_generator(terminal, StaticGenerator(Q=999.0, active=False))
    grid.add_external_grid(terminal, ExternalGrid(Q=3.0, mode=ExternalGridMode.PQ))
    grid.add_current_injection(terminal, CurrentInjection(Ii=-5.0))
    nc: NumericalCircuit = compile_numerical_circuit_at(grid)
    terminal_index: int = grid.get_bus_index_dict()[terminal]
    # 30 MVAr load + 3 MVAr external-grid consumption - 7 MVAr static source.
    assert nc.bus_data.q_fixed[terminal_index] == pytest.approx(-26.0)
    nc.process_reducible_branches()
    assert nc.bus_data.q_fixed[1] == pytest.approx(-26.0)
    assert nc.bus_data.ii_fixed[1] == pytest.approx(5.0)
    driver: PowerFlowDriver = PowerFlowDriver(grid, PowerFlowOptions(
        solver_type=SolverType.NR, control_q=True, tolerance=1e-9,
        max_iter=100, retry_with_other_methods=False))
    driver.run()
    result: PowerFlowResults = driver.results
    assert result.converged
    assert result.gen_q[1] == pytest.approx(20.0, abs=1e-5)
    current_load_q: float = 5.0 * float(abs(result.voltage[terminal_index]))
    assert result.St[0].imag + 26.0 + current_load_q == pytest.approx(20.0, abs=1e-5)
    assert grid.loads[0].Q == 30.0
    assert fixed_source.Q == 7000.0

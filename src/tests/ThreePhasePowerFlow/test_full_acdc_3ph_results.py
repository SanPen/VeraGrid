"""Result mapping for coupled unbalanced AC/DC power flow."""

import numpy as np
import pytest
import VeraGridEngine.api as gce
from VeraGridEngine.basic_structures import Logger
from VeraGridEngine.Compilers.circuit_to_data import compile_numerical_circuit_at
from VeraGridEngine.DataStructures.numerical_circuit import NumericalCircuit
from VeraGridEngine.Simulations.PowerFlow3ph.Formulations.pf_full_acdc_3ph import (
    PfFullAcDc3Ph, compile_coupled_acdc_3ph, solve_coupled_acdc_3ph)
from VeraGridEngine.Simulations.PowerFlow3ph.power_flow_results_3ph import PowerFlowResults3Ph
from VeraGridEngine.Simulations.PowerFlow3ph.power_flow_worker_3ph import coupled_acdc_results, multi_island_pf_nc_3ph
from tests.ThreePhasePowerFlow.test_full_acdc_3ph_coupled_vsc import build_case


def test_coupled_results_match_balanced_and_terminal_power() -> None:
    """Result arrays preserve DC signs, branch power and phase converter power."""
    grid: gce.MultiCircuit = build_case()
    options: gce.PowerFlowOptions = gce.PowerFlowOptions(tolerance=1e-9, control_q=False,
                                                         retry_with_other_methods=False)
    expected: gce.PowerFlowResults = gce.power_flow(grid, options)
    assert expected.converged
    nc: NumericalCircuit = compile_numerical_circuit_at(grid, fill_three_phase=True)
    problem = compile_coupled_acdc_3ph(nc, options, Logger())
    assert isinstance(problem, PfFullAcDc3Ph)
    converged, error, iterations = solve_coupled_acdc_3ph(problem, options, Logger())
    assert converged
    result: PowerFlowResults3Ph = coupled_acdc_results(nc, problem, converged, error, iterations, 0.1)
    np.testing.assert_allclose(result.voltage_A[:2], expected.voltage[:2], atol=2e-7)
    np.testing.assert_allclose(result.voltage_dc[2:], expected.voltage[2:].real, atol=2e-7)
    np.testing.assert_allclose(result.Pfp_vsc, expected.Pfp_vsc, atol=2e-5)
    np.testing.assert_allclose(result.Sbus_A[2:], expected.Sbus[2:], atol=2e-5)
    np.testing.assert_allclose(result.St_vsc_A + result.St_vsc_B + result.St_vsc_C, expected.St_vsc, atol=2e-5)
    dc_branch: np.ndarray = np.flatnonzero(nc.passive_branch_data.dc)
    np.testing.assert_allclose(result.Sf_dc[dc_branch], expected.Sf[dc_branch].real, atol=2e-5)
    np.testing.assert_allclose(result.St_dc[dc_branch], expected.St[dc_branch].real, atol=2e-5)
    assert result.converged


def test_public_three_phase_driver_solves_converter_grid() -> None:
    """The public driver returns coupled voltages and converter terminal powers."""
    grid: gce.MultiCircuit = build_case()
    options: gce.PowerFlowOptions = gce.PowerFlowOptions(tolerance=1e-9, control_q=False,
                                                         retry_with_other_methods=False)
    expected: gce.PowerFlowResults = gce.power_flow(grid, options)
    driver: gce.PowerFlowDriver3Ph = gce.PowerFlowDriver3Ph(grid, options)
    driver.run()
    result: PowerFlowResults3Ph = driver.results
    assert result.converged
    np.testing.assert_allclose(result.voltage_A[:2], expected.voltage[:2], atol=2e-7)
    np.testing.assert_allclose(result.voltage_dc[2:], expected.voltage[2:].real, atol=2e-7)
    np.testing.assert_allclose(result.Pfp_vsc, expected.Pfp_vsc, atol=2e-5)
    np.testing.assert_allclose(result.St_vsc_A + result.St_vsc_B + result.St_vsc_C, expected.St_vsc, atol=2e-5)


def test_public_unbalanced_converter_results_respect_phase_power() -> None:
    """The public result records actual phase powers under unbalanced voltage."""
    grid: gce.MultiCircuit = build_case()
    grid.add_load(grid.buses[1], gce.Load(P=18.0, Q=6.0, P1=10.0, P2=5.0, P3=3.0,
                                          Q1=3.0, Q2=2.0, Q3=1.0))
    options: gce.PowerFlowOptions = gce.PowerFlowOptions(tolerance=1e-9, control_q=False,
                                                         retry_with_other_methods=False)
    driver: gce.PowerFlowDriver3Ph = gce.PowerFlowDriver3Ph(grid, options)
    driver.run()
    result: PowerFlowResults3Ph = driver.results
    assert result.converged
    powers: np.ndarray = np.array([result.St_vsc_A[0], result.St_vsc_B[0], result.St_vsc_C[0]])
    currents: np.ndarray = np.array([result.It_vsc_A[0], result.It_vsc_B[0], result.It_vsc_C[0]])
    voltages: np.ndarray = np.array([result.voltage_A[1], result.voltage_B[1], result.voltage_C[1]])
    np.testing.assert_allclose(powers, voltages * currents.conj() * grid.Sbase / 3.0, atol=1e-10)
    assert abs(powers[0] - powers[1]) > 1e-3
    np.testing.assert_allclose(powers.sum().real + result.Pfp_vsc[0] + result.Pfn_vsc[0],
                               result.losses_vsc[0], atol=1e-10)


def test_public_zero_transfer_with_linear_converter_losses() -> None:
    """A converter with linear losses can solve its zero-current operating point."""
    grid: gce.MultiCircuit = build_case()
    grid.loads[0].P = 0.0
    grid.vsc_devices[0].alpha1 = 0.0
    grid.vsc_devices[0].alpha2 = 0.02
    grid.vsc_devices[0].alpha3 = 0.0
    options: gce.PowerFlowOptions = gce.PowerFlowOptions(tolerance=1e-9, control_q=False,
                                                         retry_with_other_methods=False)
    driver: gce.PowerFlowDriver3Ph = gce.PowerFlowDriver3Ph(grid, options)
    driver.run()
    assert driver.results.converged
    np.testing.assert_allclose(driver.results.Pfp_vsc, 0.0, atol=1e-7)
    np.testing.assert_allclose(driver.results.St_vsc_A + driver.results.St_vsc_B + driver.results.St_vsc_C,
                               0.0, atol=1e-7)


def test_public_coupled_power_flow_enforces_generator_reactive_limit() -> None:
    """An AC generator at a converter bus switches its U1 control to its Q limit."""
    grid: gce.MultiCircuit = build_case()
    generator: gce.Generator = gce.Generator(name="limited", P=5.0, vset=1.05,
                                               Qmin=-1.0, Qmax=1.0, Snom=100.0)
    grid.add_generator(grid.buses[1], generator)
    options: gce.PowerFlowOptions = gce.PowerFlowOptions(tolerance=1e-8, control_q=True,
                                                         retry_with_other_methods=False, max_iter=40)
    driver: gce.PowerFlowDriver3Ph = gce.PowerFlowDriver3Ph(grid, options)
    driver.run()
    assert driver.results.converged
    np.testing.assert_allclose(driver.results.gen_q_total[1], 1.0, atol=1e-5)
    assert abs(driver.results.voltage_A[1]) < 1.05 - 1e-4


def test_public_converter_reactive_droop_matches_balanced_power_flow() -> None:
    """Reactive droop uses the positive-sequence voltage and balanced control law."""
    grid: gce.MultiCircuit = build_case()
    vsc: gce.VSC = grid.vsc_devices[0]
    vsc.control1 = gce.ConverterControlType.Q_droop
    vsc.control1_val = 0.02
    vsc.control1_val_droop = 100.0
    vsc.control1_droop_val = 1.0
    options: gce.PowerFlowOptions = gce.PowerFlowOptions(tolerance=1e-9, control_q=False,
                                                         retry_with_other_methods=False)
    expected: gce.PowerFlowResults = gce.power_flow(grid, options)
    assert expected.converged
    driver: gce.PowerFlowDriver3Ph = gce.PowerFlowDriver3Ph(grid, options)
    driver.run()
    assert driver.results.converged
    np.testing.assert_allclose(driver.results.voltage_A[:2], expected.voltage[:2], atol=2e-7)
    np.testing.assert_allclose(driver.results.St_vsc_A + driver.results.St_vsc_B + driver.results.St_vsc_C,
                               expected.St_vsc, atol=2e-5)


def test_public_dc_power_droop_matches_balanced_power_flow() -> None:
    """A DC power droop converter shares a DC node with a voltage controller."""
    grid: gce.MultiCircuit = build_case()
    grid.add_vsc(gce.VSC(name="droop", bus_from=grid.buses[2], bus_to=grid.buses[1], rate=100.0,
                          control1=gce.ConverterControlType.Qac,
                          control2=gce.ConverterControlType.Pdc_droop,
                          control1_val=0.0, control2_val=0.1, control2_droop=100.0,
                          control2_droop_val=1.0, control2_val_min=-100.0, control2_val_max=100.0))
    options: gce.PowerFlowOptions = gce.PowerFlowOptions(tolerance=1e-9, control_q=False,
                                                         retry_with_other_methods=False)
    expected: gce.PowerFlowResults = gce.power_flow(grid, options)
    assert expected.converged
    driver: gce.PowerFlowDriver3Ph = gce.PowerFlowDriver3Ph(grid, options)
    driver.run()
    assert driver.results.converged
    np.testing.assert_allclose(driver.results.voltage_A[:2], expected.voltage[:2], atol=2e-7)
    np.testing.assert_allclose(driver.results.voltage_dc[2:], expected.voltage[2:].real, atol=2e-7)
    np.testing.assert_allclose(driver.results.Pfp_vsc, expected.Pfp_vsc, atol=2e-5)
    np.testing.assert_allclose(driver.results.St_vsc_A + driver.results.St_vsc_B + driver.results.St_vsc_C,
                               expected.St_vsc, atol=2e-5)


def test_coupled_driver_accepts_voltage_and_power_overrides() -> None:
    """Explicit seeds and selected bus injections reach the coupled solver."""
    grid: gce.MultiCircuit = build_case()
    options: gce.PowerFlowOptions = gce.PowerFlowOptions(tolerance=1e-9, control_q=False,
                                                         retry_with_other_methods=False)
    nc: NumericalCircuit = compile_numerical_circuit_at(grid, fill_three_phase=True)
    voltage: np.ndarray = np.array([1.0, 0.99 - 0.02j, 1.0, 0.98], dtype=complex)
    power: np.ndarray = nc.get_power_injections_pu().copy()
    power[3] = -0.15
    result: PowerFlowResults3Ph = multi_island_pf_nc_3ph(nc, options, Logger(),
                                                          V_guess=voltage, Sbus_input=power)
    assert result.converged
    grid.loads[0].P = 15.0
    expected: gce.PowerFlowResults = gce.power_flow(grid, options)
    assert expected.converged
    np.testing.assert_allclose(result.voltage_A[:2], expected.voltage[:2], atol=2e-7)
    np.testing.assert_allclose(result.voltage_dc[2:], expected.voltage[2:].real, atol=2e-7)
    np.testing.assert_allclose(power[3], -0.15)
    np.testing.assert_allclose(voltage[1], 0.99 - 0.02j)


def test_public_explicit_vsc_current_control() -> None:
    """An Imax-controlled converter solves at its rated positive-sequence current."""
    grid: gce.MultiCircuit = build_case()
    grid.add_vsc(gce.VSC(name="limited", bus_from=grid.buses[2], bus_to=grid.buses[1], rate=50.0,
                          control1=gce.ConverterControlType.Imax, control2=gce.ConverterControlType.Qac,
                          control2_val=0.0))
    options: gce.PowerFlowOptions = gce.PowerFlowOptions(tolerance=1e-9, control_q=False,
                                                         retry_with_other_methods=False, max_iter=40)
    driver: gce.PowerFlowDriver3Ph = gce.PowerFlowDriver3Ph(grid, options)
    driver.run()
    assert driver.results.converged
    assert abs(driver.results.It_vsc_A[1]) == pytest.approx(0.5, abs=1e-8)
    np.testing.assert_allclose(driver.results.loading_vsc[1], 1.0, atol=1e-8)


def test_public_vsc_switches_active_power_control_to_current_limit() -> None:
    """An overloaded Pdc-controlled VSC releases Pdc and limits current."""
    grid: gce.MultiCircuit = build_case()
    grid.vsc_devices[0].rate = 300.0
    grid.add_vsc(gce.VSC(name="limited", bus_from=grid.buses[2], bus_to=grid.buses[1], rate=50.0,
                          control1=gce.ConverterControlType.Pdc, control1_val=80.0,
                          control2=gce.ConverterControlType.Qac, control2_val=0.0))
    options: gce.PowerFlowOptions = gce.PowerFlowOptions(tolerance=1e-8, control_q=False,
                                                         limit_i_vsc=True, retry_with_other_methods=False,
                                                         max_iter=40)
    driver: gce.PowerFlowDriver3Ph = gce.PowerFlowDriver3Ph(grid, options)
    driver.run()
    assert driver.results.converged
    np.testing.assert_allclose(driver.results.loading_vsc[1], 1.0, atol=1e-7)
    assert abs(driver.results.Pfp_vsc[1]) < 80.0

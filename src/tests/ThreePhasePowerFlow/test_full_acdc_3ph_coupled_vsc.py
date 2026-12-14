"""Coupled VSC AC/DC Newton system and balanced positive-sequence parity."""

import numpy as np
import pytest
import VeraGridEngine.api as gce
from scipy.sparse.linalg import spsolve
from VeraGridEngine.basic_structures import Logger
from VeraGridEngine.Compilers.circuit_to_data import compile_numerical_circuit_at
from VeraGridEngine.DataStructures.numerical_circuit import NumericalCircuit
from VeraGridEngine.enumerations import ConverterControlType
from VeraGridEngine.Simulations.PowerFlow.power_flow_options import PowerFlowOptions
from VeraGridEngine.Simulations.PowerFlow3ph.Formulations.pf_full_acdc_3ph import (
    PfFullAcDc3Ph, compile_dc_balance_3ph, expand3ph, expandVoltage3ph)


def build_case() -> gce.MultiCircuit:
    """Construct an AC feeder connected to a resistive DC load."""
    grid: gce.MultiCircuit = gce.MultiCircuit(Sbase=100.0)
    source: gce.Bus = gce.Bus(name="source", Vnom=230.0, is_slack=True)
    terminal: gce.Bus = gce.Bus(name="terminal", Vnom=230.0)
    dc_source: gce.Bus = gce.Bus(name="dc source", Vnom=320.0, is_dc=True)
    dc_load: gce.Bus = gce.Bus(name="dc load", Vnom=320.0, is_dc=True)
    grid.add_bus(source)
    grid.add_bus(terminal)
    grid.add_bus(dc_source)
    grid.add_bus(dc_load)
    grid.add_generator(source, gce.Generator(name="slack", vset=1.0, Snom=100.0))
    grid.add_line(gce.Line(bus_from=source, bus_to=terminal, r=0.01, x=0.1, rate=100.0))
    grid.add_dc_line(gce.DcLine(bus_from=dc_source, bus_to=dc_load, r=0.02, rate=100.0))
    grid.add_load(dc_load, gce.Load(P=30.0, Q=0.0))
    grid.add_vsc(gce.VSC(bus_from=dc_source, bus_to=terminal, rate=100.0,
                          control1=ConverterControlType.Qac, control1_val=0.0,
                          control2=ConverterControlType.Vm_dc, control2_val=1.0))
    return grid


@pytest.mark.parametrize("unbalanced", [False, True])
@pytest.mark.parametrize("ac_voltage_control", [False, True])
def test_coupled_vsc_balanced_parity_and_full_jacobian(unbalanced: bool, ac_voltage_control: bool) -> None:
    """Solve coupled equations and compare the balanced case with positive sequence.

    :param unbalanced: Add unequal phase powers at the AC converter bus.
    :param ac_voltage_control: Regulate AC positive-sequence voltage instead of Q.
    """
    grid: gce.MultiCircuit = build_case()
    if ac_voltage_control:
        grid.vsc_devices[0].control1 = ConverterControlType.Vm_ac
        grid.vsc_devices[0].control1_val = 1.02
    else:
        pass
    if unbalanced:
        grid.add_load(grid.buses[1], gce.Load(P=18.0, Q=6.0, P1=10.0, P2=5.0, P3=3.0,
                                               Q1=3.0, Q2=2.0, Q3=1.0))
    else:
        pass
    options: PowerFlowOptions = PowerFlowOptions(tolerance=1e-9, control_q=False,
                                                  retry_with_other_methods=False)
    positive: gce.PowerFlowResults = gce.power_flow(grid, options=options)
    assert positive.converged
    nc: NumericalCircuit = compile_numerical_circuit_at(grid, fill_three_phase=True)
    ac_nc: NumericalCircuit = nc.get_island(np.array([0, 1]), logger=Logger())
    qmax, qmin = ac_nc.get_reactive_power_limits()
    ac: PfFullAcDc3Ph = PfFullAcDc3Ph(
        V0=expandVoltage3ph(ac_nc.bus_data.Vbus), S0=expand3ph(ac_nc.get_power_injections_pu()),
        Qmin=qmin, Qmax=qmax, nc=ac_nc, options=options, logger=Logger(), converter_buses=np.array([1]))
    (dc_bus_indices, dc_bus_lookup, dc_branch_indices, dc_converter_indices,
     dc_conductance, dc_converter_incidence, dc_positive_terminals,
     dc_exp_bus_local, dc_exp_power, dc_exp_alpha) = compile_dc_balance_3ph(nc)
    ac.configure_coupled_dc(
        dc_bus_indices=dc_bus_indices, dc_bus_lookup=dc_bus_lookup, dc_branch_indices=dc_branch_indices,
        dc_converter_indices=dc_converter_indices, dc_conductance=dc_conductance,
        dc_converter_incidence=dc_converter_incidence, dc_positive_terminals=dc_positive_terminals,
        dc_exp_bus_local=dc_exp_bus_local, dc_exp_power=dc_exp_power, dc_exp_alpha=dc_exp_alpha,
        ac_buses=np.array([1]), dc_free=np.array([0, 1]),
        voltage_dc=np.ones(2), power_dc=nc.get_power_injections_pu()[dc_bus_indices].real,
        current_dc=np.zeros(2), reactive_ac=np.zeros(1), loss_constant=nc.converter_data.alpha1.copy(),
        loss_linear=nc.converter_data.alpha2.copy(), loss_quadratic=nc.converter_data.alpha3.copy(),
        voltage_control=np.ones(1, dtype=bool), control_target=np.ones(1),
        converter_current=np.array([-0.3]), active_ac=np.array([0.3]),
        ac_voltage_control=np.array([ac_voltage_control]),
        reactive_target=np.array([1.02 if ac_voltage_control else 0.0]))
    coupled: PfFullAcDc3Ph = ac
    x: np.ndarray = coupled.var2x()
    analytic: np.ndarray = coupled.jacobian(x).toarray()
    step: float = 1e-6
    finite: np.ndarray = np.empty_like(analytic)
    for column in range(len(x)):
        dx: np.ndarray = np.zeros_like(x)
        dx[column] = step
        finite[:, column] = (coupled.eval_residual(x + dx) - coupled.eval_residual(x - dx)) / (2 * step)
    np.testing.assert_allclose(analytic, finite, atol=2e-6)
    for iteration in range(12):
        residual: np.ndarray = coupled.eval_residual(x)
        if np.max(np.abs(residual)) < 1e-10:
            break
        else:
            x -= spsolve(coupled.jacobian(x), residual)
    assert np.max(np.abs(coupled.eval_residual(x))) < 1e-9
    full_voltage: np.ndarray = ac.reconstruct_voltage(ac.V) if ac.voltage_lift is not None else ac.V
    phase_a: np.ndarray = full_voltage[ac.bus_lookup_full[4 * np.arange(ac_nc.nbus) + 1]]
    if not unbalanced:
        np.testing.assert_allclose(phase_a, positive.voltage[:2], atol=2e-7)
        np.testing.assert_allclose(coupled.voltage_dc, positive.voltage[dc_bus_indices].real, atol=2e-7)
        np.testing.assert_allclose(coupled.active_ac, positive.St_vsc.real / nc.Sbase, atol=2e-7)
        np.testing.assert_allclose(coupled.reactive_ac, positive.St_vsc.imag / nc.Sbase, atol=2e-7)
    else:
        phase_b: np.ndarray = full_voltage[ac.bus_lookup_full[4 * np.arange(ac_nc.nbus) + 2]]
        assert abs(abs(phase_a[1]) - abs(phase_b[1])) > 1e-4


def test_dc_power_control_derivative_and_solution() -> None:
    """Pole-to-return power control includes both DC voltage and current derivatives."""
    grid: gce.MultiCircuit = build_case()
    options: PowerFlowOptions = PowerFlowOptions(tolerance=1e-9, control_q=False,
                                                  retry_with_other_methods=False)
    nc: NumericalCircuit = compile_numerical_circuit_at(grid, fill_three_phase=True)
    ac_nc: NumericalCircuit = nc.get_island(np.array([0, 1]), logger=Logger())
    qmax, qmin = ac_nc.get_reactive_power_limits()
    ac: PfFullAcDc3Ph = PfFullAcDc3Ph(
        V0=expandVoltage3ph(ac_nc.bus_data.Vbus), S0=expand3ph(ac_nc.get_power_injections_pu()),
        Qmin=qmin, Qmax=qmax, nc=ac_nc, options=options, logger=Logger(), converter_buses=np.array([1]))
    (dc_bus_indices, dc_bus_lookup, dc_branch_indices, dc_converter_indices,
     dc_conductance, dc_converter_incidence, dc_positive_terminals,
     dc_exp_bus_local, dc_exp_power, dc_exp_alpha) = compile_dc_balance_3ph(nc)
    ac.configure_coupled_dc(
        dc_bus_indices=dc_bus_indices, dc_bus_lookup=dc_bus_lookup, dc_branch_indices=dc_branch_indices,
        dc_converter_indices=dc_converter_indices, dc_conductance=dc_conductance,
        dc_converter_incidence=dc_converter_incidence, dc_positive_terminals=dc_positive_terminals,
        dc_exp_bus_local=dc_exp_bus_local, dc_exp_power=dc_exp_power, dc_exp_alpha=dc_exp_alpha,
        ac_buses=np.array([1]), dc_free=np.array([1]), voltage_dc=np.ones(2),
        power_dc=nc.get_power_injections_pu()[dc_bus_indices].real, current_dc=np.zeros(2),
        reactive_ac=np.zeros(1), loss_constant=nc.converter_data.alpha1.copy(),
        loss_linear=nc.converter_data.alpha2.copy(), loss_quadratic=nc.converter_data.alpha3.copy(),
        voltage_control=np.zeros(1, dtype=bool), dc_power_control=np.ones(1, dtype=bool),
        control_target=np.array([-0.3]), converter_current=np.array([-0.3]), active_ac=np.array([0.3]))
    coupled: PfFullAcDc3Ph = ac
    x: np.ndarray = coupled.var2x()
    analytic: np.ndarray = coupled.jacobian(x).toarray()
    step: float = 1e-6
    finite: np.ndarray = np.empty_like(analytic)
    for column in range(len(x)):
        dx: np.ndarray = np.zeros_like(x)
        dx[column] = step
        finite[:, column] = (coupled.eval_residual(x + dx) - coupled.eval_residual(x - dx)) / (2 * step)
    np.testing.assert_allclose(analytic, finite, atol=2e-6)
    for iteration in range(12):
        residual: np.ndarray = coupled.eval_residual(x)
        if np.max(np.abs(residual)) < 1e-10:
            break
        else:
            x -= spsolve(coupled.jacobian(x), residual)
    assert np.max(np.abs(coupled.eval_residual(x))) < 1e-9
    np.testing.assert_allclose(coupled.converter_current * coupled.voltage_dc[0], -0.3, atol=1e-10)

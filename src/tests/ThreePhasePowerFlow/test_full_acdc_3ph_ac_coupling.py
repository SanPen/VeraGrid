"""Converter injections coupled to the existing three-phase AC equations."""

import numpy as np
import pytest
from VeraGridEngine.basic_structures import Logger
from VeraGridEngine.Compilers.circuit_to_data import compile_numerical_circuit_at
from VeraGridEngine.DataStructures.numerical_circuit import NumericalCircuit
from VeraGridEngine.Simulations.PowerFlow.power_flow_options import PowerFlowOptions
from VeraGridEngine.Simulations.PowerFlow3ph.Formulations.pf_full_acdc_3ph import (
    PfFullAcDc3Ph, expand3ph, expandVoltage3ph)
from VeraGridEngine.Utils.Sparse.csc2 import csc_todense
from tests.ThreePhasePowerFlow.test_3ph_positive_sequence_voltage_control import make_grid


def test_coupled_converter_ac_residual_and_jacobian() -> None:
    """Two colocated stations affect AC KCL and yield the exact voltage Jacobian."""
    nc: NumericalCircuit = compile_numerical_circuit_at(make_grid(), fill_three_phase=True)
    qmax, qmin = nc.get_reactive_power_limits()
    problem: PfFullAcDc3Ph = PfFullAcDc3Ph(
        V0=expandVoltage3ph(nc.bus_data.Vbus), S0=expand3ph(nc.get_power_injections_pu()),
        Qmin=qmin, Qmax=qmax, nc=nc, options=PowerFlowOptions(), logger=Logger())
    problem.set_converter_injections(np.array([1, 1]), np.array([-0.25 - 0.08j, 0.10 + 0.03j]))
    problem.Vm[problem.idx_dVm] *= np.linspace(0.98, 1.02, len(problem.idx_dVm))
    problem.update(problem.var2x(), update_controls=False)
    analytic: np.ndarray = csc_todense(problem.Jacobian(False))
    finite: np.ndarray = csc_todense(problem.Jacobian(True))
    np.testing.assert_allclose(analytic, finite, atol=2e-6)
    voltage: np.ndarray = problem.V.copy()
    converter_current: np.ndarray = problem.generator_currents(voltage, problem.positive_sequence.q)
    problem.set_converter_injections(np.array([], dtype=int), np.array([], dtype=complex))
    without_converter: np.ndarray = problem.generator_currents(voltage, problem.positive_sequence.q)
    phases: np.ndarray = problem.bus_lookup[4 + np.arange(1, 4)]
    injected: complex = np.sum(voltage[phases] * np.conj(converter_current[phases] - without_converter[phases]))
    np.testing.assert_allclose(injected / nc.Sbase, -0.15 - 0.05j, atol=1e-14)


def test_converter_injection_rejects_bad_bus_index() -> None:
    """Invalid converter attachment is rejected before evaluating KCL."""
    nc: NumericalCircuit = compile_numerical_circuit_at(make_grid(), fill_three_phase=True)
    qmax, qmin = nc.get_reactive_power_limits()
    problem: PfFullAcDc3Ph = PfFullAcDc3Ph(
        V0=expandVoltage3ph(nc.bus_data.Vbus), S0=expand3ph(nc.get_power_injections_pu()),
        Qmin=qmin, Qmax=qmax, nc=nc, options=PowerFlowOptions(), logger=Logger())
    with pytest.raises(ValueError, match="Invalid converter"):
        problem.set_converter_injections(np.array([nc.nbus]), np.array([0j]))


def test_converter_power_columns_match_ac_residual_differences() -> None:
    """Converter P and Q columns remain correct for shared and slack buses."""
    nc: NumericalCircuit = compile_numerical_circuit_at(make_grid(), fill_three_phase=True)
    qmax, qmin = nc.get_reactive_power_limits()
    problem: PfFullAcDc3Ph = PfFullAcDc3Ph(
        V0=expandVoltage3ph(nc.bus_data.Vbus), S0=expand3ph(nc.get_power_injections_pu()),
        Qmin=qmin, Qmax=qmax, nc=nc, options=PowerFlowOptions(), logger=Logger())
    buses: np.ndarray = np.array([0, 1, 1])
    powers: np.ndarray = np.array([0.1 + 0.05j, -0.25 - 0.08j, 0.1 + 0.03j])
    problem.set_converter_injections(buses, powers)
    problem.update(problem.var2x(), update_controls=False)
    x: np.ndarray = problem.var2x()
    analytic: np.ndarray = problem.converter_power_jacobian(problem.V).toarray()
    numeric: np.ndarray = np.empty_like(analytic)
    step: float = 1e-6
    for column in range(2 * len(powers)):
        change: np.ndarray = np.zeros_like(powers)
        change[column % len(powers)] = step if column < len(powers) else 1j * step
        problem.set_converter_injections(buses, powers + change)
        plus: np.ndarray = problem.compute_f(x)
        problem.set_converter_injections(buses, powers - change)
        minus: np.ndarray = problem.compute_f(x)
        numeric[:, column] = (plus - minus) / (2 * step)
    np.testing.assert_allclose(analytic, numeric, atol=1e-8)

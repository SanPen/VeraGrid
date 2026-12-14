"""Compile converter controls into coupled three-phase equations."""

import numpy as np
import pytest
import VeraGridEngine.api as gce
from VeraGridEngine.basic_structures import Logger
from VeraGridEngine.Compilers.circuit_to_data import compile_numerical_circuit_at
from VeraGridEngine.DataStructures.numerical_circuit import NumericalCircuit
from VeraGridEngine.enumerations import ConverterControlType
from VeraGridEngine.Simulations.PowerFlow3ph.Formulations.pf_full_acdc_3ph import (
    PfFullAcDc3Ph, compile_coupled_acdc_3ph, solve_coupled_acdc_3ph)
from tests.ThreePhasePowerFlow.test_full_acdc_3ph_coupled_vsc import build_case


@pytest.mark.parametrize("ac_voltage", [False, True])
@pytest.mark.parametrize("zip_load", [False, True])
def test_compile_and_solve_vsc(ac_voltage: bool, zip_load: bool) -> None:
    """Compile a VSC control pair and reproduce a balanced AC/DC solution.

    :param ac_voltage: Select AC-voltage control instead of fixed Q.
    :param zip_load: Include DC current and admittance load components.
    """
    grid: gce.MultiCircuit = build_case()
    if ac_voltage:
        grid.vsc_devices[0].control1 = ConverterControlType.Vm_ac
        grid.vsc_devices[0].control1_val = 1.02
    else:
        pass
    if zip_load:
        grid.loads[0].Ir = 5.0
        grid.loads[0].G = 3.0
    else:
        pass
    options: gce.PowerFlowOptions = gce.PowerFlowOptions(tolerance=1e-9, control_q=False,
                                                         retry_with_other_methods=False)
    expected: gce.PowerFlowResults = gce.power_flow(grid, options)
    assert expected.converged
    nc: NumericalCircuit = compile_numerical_circuit_at(grid, fill_three_phase=True)
    problem = compile_coupled_acdc_3ph(nc, options, Logger())
    assert isinstance(problem, PfFullAcDc3Ph)
    converged, error, iterations = solve_coupled_acdc_3ph(problem, options, Logger())
    assert converged and error < 1e-9 and iterations > 0
    np.testing.assert_allclose(problem.voltage_dc, expected.voltage[problem.dc_bus_indices].real, atol=2e-7)
    np.testing.assert_allclose(problem.active_ac, expected.St_vsc.real / nc.Sbase, atol=2e-7)
    np.testing.assert_allclose(problem.reactive_ac, expected.St_vsc.imag / nc.Sbase, atol=2e-7)


def test_compile_rejects_unsupported_controls() -> None:
    """Unsupported phase-angle control cannot silently become fixed reactive power."""
    grid: gce.MultiCircuit = build_case()
    grid.vsc_devices[0].control1 = ConverterControlType.Va_ac
    nc: NumericalCircuit = compile_numerical_circuit_at(grid, fill_three_phase=True)
    with pytest.raises(ValueError, match="Unsupported VSC control"):
        compile_coupled_acdc_3ph(nc, gce.PowerFlowOptions(), Logger())


@pytest.mark.parametrize("saturated", [False, True])
def test_reactive_droop_coupled_jacobian(saturated: bool) -> None:
    """The droop Jacobian follows both interior and voltage-clamped branches.

    :param saturated: Clamp voltage below the initial AC terminal voltage.
    """
    grid: gce.MultiCircuit = build_case()
    grid.vsc_devices[0].control1 = ConverterControlType.Q_droop
    grid.vsc_devices[0].control1_val_droop = 100.0
    options: gce.PowerFlowOptions = gce.PowerFlowOptions(tolerance=1e-9, control_q=False,
                                                         retry_with_other_methods=False)
    nc: NumericalCircuit = compile_numerical_circuit_at(grid, fill_three_phase=True)
    problem = compile_coupled_acdc_3ph(nc, options, Logger())
    assert isinstance(problem, PfFullAcDc3Ph)
    if saturated:
        problem.q_droop_vmax[0] = 0.95
    else:
        pass
    x: np.ndarray = problem.var2x()
    analytic: np.ndarray = problem.jacobian(x).toarray()
    numeric: np.ndarray = np.empty_like(analytic)
    for column in range(len(x)):
        dx: np.ndarray = np.zeros_like(x)
        dx[column] = 1e-6
        numeric[:, column] = (problem.eval_residual(x + dx) - problem.eval_residual(x - dx)) / 2e-6
    np.testing.assert_allclose(analytic, numeric, atol=2e-6)


@pytest.mark.parametrize("negative", [False, True])
@pytest.mark.parametrize("saturated", [False, True])
def test_dc_power_droop_coupled_jacobian(negative: bool, saturated: bool) -> None:
    """Differentiate DC droop on either pole and at a clamped power limit.

    :param negative: Evaluate the droop on a negative DC pole.
    :param saturated: Clamp the droop power away from its unconstrained value.
    """
    grid: gce.MultiCircuit = build_case()
    grid.add_vsc(gce.VSC(name="droop", bus_from=grid.buses[2], bus_to=grid.buses[1], rate=100.0,
                          control1=ConverterControlType.Qac, control2=ConverterControlType.Pdc_droop,
                          control2_val=0.1, control2_droop=100.0,
                          control2_val_min=-100.0, control2_val_max=100.0))
    nc: NumericalCircuit = compile_numerical_circuit_at(grid, fill_three_phase=True)
    problem = compile_coupled_acdc_3ph(nc, gce.PowerFlowOptions(), Logger())
    assert isinstance(problem, PfFullAcDc3Ph)
    if negative:
        problem.voltage_dc[:] = -1.0
    else:
        pass
    if saturated:
        problem.pdc_droop_pmax[1] = -0.05
    else:
        pass
    x: np.ndarray = problem.var2x()
    analytic: np.ndarray = problem.jacobian(x).toarray()
    numeric: np.ndarray = np.empty_like(analytic)
    for column in range(len(x)):
        dx: np.ndarray = np.zeros_like(x)
        dx[column] = 1e-6
        numeric[:, column] = (problem.eval_residual(x + dx) - problem.eval_residual(x - dx)) / 2e-6
    np.testing.assert_allclose(analytic, numeric, atol=2e-6)


@pytest.mark.parametrize("limit_active", [False, True])
def test_vsc_current_limit_coupled_jacobian(limit_active: bool) -> None:
    """Current control can replace either an active or reactive control row.

    :param limit_active: Pair the limit with Q rather than DC active power.
    """
    grid: gce.MultiCircuit = build_case()
    second: gce.VSC = gce.VSC(name="limited", bus_from=grid.buses[2], bus_to=grid.buses[1], rate=50.0,
                               control1=ConverterControlType.Imax,
                               control2=ConverterControlType.Qac if limit_active else ConverterControlType.Pdc,
                               control2_val=0.0 if limit_active else 10.0)
    grid.add_vsc(second)
    nc: NumericalCircuit = compile_numerical_circuit_at(grid, fill_three_phase=True)
    problem = compile_coupled_acdc_3ph(nc, gce.PowerFlowOptions(), Logger())
    assert isinstance(problem, PfFullAcDc3Ph)
    x: np.ndarray = problem.var2x()
    analytic: np.ndarray = problem.jacobian(x).toarray()
    numeric: np.ndarray = np.empty_like(analytic)
    for column in range(len(x)):
        dx: np.ndarray = np.zeros_like(x)
        dx[column] = 1e-6
        numeric[:, column] = (problem.eval_residual(x + dx) - problem.eval_residual(x - dx)) / 2e-6
    np.testing.assert_allclose(analytic, numeric, atol=2e-6)

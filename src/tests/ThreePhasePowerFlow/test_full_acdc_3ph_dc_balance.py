"""Physical DC nodal balance for the coupled three-phase formulation."""

import numpy as np
import pytest
import VeraGridEngine.api as gce
from VeraGridEngine.Compilers.circuit_to_data import compile_numerical_circuit_at
from VeraGridEngine.DataStructures.numerical_circuit import NumericalCircuit
from VeraGridEngine.Simulations.PowerFlow.Formulations.pf_full_acdc_with_negative_poles import calculate_vsc_currents
from VeraGridEngine.Simulations.PowerFlow3ph.Formulations.pf_full_acdc_3ph import (
    compile_dc_balance_3ph, dc_balance_residual, dc_balance_voltage_jacobian)


def build_dc_case() -> NumericalCircuit:
    """Compile a two-converter network with a shared explicit return."""
    grid: gce.MultiCircuit = gce.MultiCircuit(Sbase=100.0)
    ac: gce.Bus = gce.Bus(name="AC", Vnom=230.0, is_slack=True)
    positive: gce.Bus = gce.Bus(name="positive", Vnom=320.0, is_dc=True)
    remote: gce.Bus = gce.Bus(name="remote", Vnom=320.0, is_dc=True)
    ret: gce.Bus = gce.Bus(name="return", Vnom=320.0, is_dc=True)
    grid.add_bus(ac)
    grid.add_bus(positive)
    grid.add_bus(remote)
    grid.add_bus(ret)
    grid.add_dc_line(gce.DcLine(bus_from=positive, bus_to=remote, r=0.1))
    grid.add_dc_line(gce.DcLine(bus_from=remote, bus_to=ret, r=0.2))
    grid.add_vsc(gce.VSC(bus_from=positive, bus_to=ac))
    grid.add_vsc(gce.VSC(bus_from=positive, bus_to=ac))
    nc: NumericalCircuit = compile_numerical_circuit_at(grid)
    nc.converter_data.F_dcn[:] = 3
    return nc


def test_dc_network_kcl_and_jacobian() -> None:
    """DC lines, shared poles and power injections preserve physical KCL."""
    (bus_indices, _, _, _, conductance, converter_incidence, _,
     exp_bus_local, exp_power, exp_alpha) = compile_dc_balance_3ph(build_dc_case())
    voltage: np.ndarray = np.array([1.0, 0.9, -0.1])
    power: np.ndarray = np.array([0.0, -0.2, 0.0])
    fixed: np.ndarray = np.array([0.0, 0.03, 0.0])
    converter: np.ndarray = np.array([0.2, 0.3])
    residual: np.ndarray = dc_balance_residual(
        conductance, converter_incidence, exp_bus_local, exp_power, exp_alpha,
        voltage, power, fixed, converter)
    np.testing.assert_allclose(residual, np.array([1.5, 4.0 + 0.2 / 0.9 - 0.03, -5.5]))
    direction: np.ndarray = np.array([0.1, -0.2, 0.3])
    step: float = 1e-6
    finite: np.ndarray = (
        dc_balance_residual(conductance, converter_incidence, exp_bus_local, exp_power, exp_alpha,
                            voltage + step * direction, power, fixed, converter)
        - dc_balance_residual(conductance, converter_incidence, exp_bus_local, exp_power, exp_alpha,
                              voltage - step * direction, power, fixed, converter)) / (2 * step)
    jac = dc_balance_voltage_jacobian(conductance, exp_bus_local, exp_power, exp_alpha, voltage, power)
    np.testing.assert_allclose(jac @ direction, finite, atol=1e-9)
    np.testing.assert_allclose(converter_incidence.toarray(), [[1, 1], [0, 0], [-1, -1]])


def test_dc_zero_reference_and_invalid_power() -> None:
    """A grounded zero-voltage bus is allowed only without constant power."""
    (_, _, _, _, conductance, converter_incidence, _,
     exp_bus_local, exp_power, exp_alpha) = compile_dc_balance_3ph(build_dc_case())
    voltage: np.ndarray = np.array([1.0, 0.9, 0.0])
    zero: np.ndarray = np.zeros(3)
    dc_balance_residual(conductance, converter_incidence, exp_bus_local, exp_power, exp_alpha,
                        voltage, zero, zero, np.zeros(2))
    dc_balance_voltage_jacobian(conductance, exp_bus_local, exp_power, exp_alpha, voltage, zero)
    with pytest.raises(ValueError, match="zero voltage"):
        dc_balance_residual(conductance, converter_incidence, exp_bus_local, exp_power, exp_alpha,
                            voltage, np.array([0.0, 0.0, 1.0]), zero, np.zeros(2))


def test_dc_inactive_branches_and_converters_are_excluded() -> None:
    """Inactive equipment does not stamp conductance or terminal current."""
    nc: NumericalCircuit = build_dc_case()
    nc.passive_branch_data.active[1] = False
    nc.converter_data.active[1] = False
    (_, _, _, _, conductance, converter_incidence, _, _, _, _) = compile_dc_balance_3ph(nc)
    np.testing.assert_allclose(conductance.toarray(), [[10.0, -10.0, 0.0],
                                                       [-10.0, 10.0, 0.0],
                                                       [0.0, 0.0, 0.0]])
    np.testing.assert_allclose(converter_incidence.toarray(), [[1.0], [0.0], [-1.0]])


def test_dc_implicit_return_keeps_its_one_terminal_injection() -> None:
    """An implicit return is not treated as an explicit grounded DC bus."""
    nc: NumericalCircuit = build_dc_case()
    nc.converter_data.F_dcn[0] = -1
    (_, _, _, _, _, converter_incidence, _, _, _, _) = compile_dc_balance_3ph(nc)
    np.testing.assert_allclose(converter_incidence.toarray(), [[1.0, 1.0], [0.0, 0.0], [0.0, -1.0]])


def test_dc_converter_incidence_matches_balanced_formulation() -> None:
    """The signed converter term agrees with the existing balanced solver."""
    nc: NumericalCircuit = build_dc_case()
    nc.converter_data.F_dcn[0] = -1
    (bus_indices, _, _, _, _, converter_incidence, _, _, _, _) = compile_dc_balance_3ph(nc)
    converter_current: np.ndarray = np.array([0.3, -0.5])
    balanced: np.ndarray = calculate_vsc_currents(nc.nbus, nc.converter_data.F,
                                                   nc.converter_data.F_dcn, converter_current).real
    np.testing.assert_allclose(converter_incidence @ converter_current, balanced[bus_indices])

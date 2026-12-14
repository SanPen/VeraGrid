"""Mixed three-phase AC/DC LCC Newton equations."""

import numpy as np
import pytest
from scipy.sparse.linalg import spsolve
import VeraGridEngine.api as gce
from VeraGridEngine.Compilers.circuit_to_data import compile_numerical_circuit_at
from VeraGridEngine.DataStructures.numerical_circuit import NumericalCircuit
from VeraGridEngine.Devices.Branches.lcc import LCC
from VeraGridEngine.enumerations import LccControlType, LccOperatingMode, LccPole
from VeraGridEngine.basic_structures import Logger
from VeraGridEngine.Simulations.PowerFlow3ph.Formulations.pf_full_acdc_3ph import (
    PfFullAcDc3Ph, compile_dc_balance_3ph, expand3ph, expandVoltage3ph,
    compile_coupled_acdc_3ph, solve_coupled_acdc_3ph)


@pytest.mark.parametrize("pole", [LccPole.Positive, LccPole.Negative])
@pytest.mark.parametrize("unbalanced", [False, True])
def test_two_station_lcc_link(pole: LccPole, unbalanced: bool) -> None:
    """Solve bridge and control equations with either pole and match balanced PF.

    :param pole: DC pole polarity.
    :param unbalanced: Add unequal phase loads at the inverter AC bus.
    """
    grid: gce.MultiCircuit = gce.MultiCircuit(Sbase=100.0)
    ac1: gce.Bus = grid.add_bus(gce.Bus(name="AC1", Vnom=200.0, is_slack=True))
    ac2: gce.Bus = grid.add_bus(gce.Bus(name="AC2", Vnom=200.0))
    dc1: gce.Bus = grid.add_bus(gce.Bus(name="DC1", Vnom=500.0, is_dc=True))
    dc2: gce.Bus = grid.add_bus(gce.Bus(name="DC2", Vnom=500.0, is_dc=True))
    grid.add_line(gce.Line(bus_from=ac1, bus_to=ac2, r=0.001, x=0.01))
    if unbalanced:
        grid.add_load(ac2, gce.Load(P=18.0, Q=6.0, P1=10.0, P2=5.0, P3=3.0,
                                     Q1=3.0, Q2=2.0, Q3=1.0))
    else:
        pass
    grid.add_dc_line(gce.DcLine(bus_from=dc1, bus_to=dc2, r=0.018))
    grid.add_lcc(LCC(bus_from=dc1, bus_to=ac1, pole=pole, commutation_reactance=12.0,
                     lcc_control=LccControlType.DcPower, control_setpoint=200.0))
    grid.add_lcc(LCC(bus_from=dc2, bus_to=ac2, pole=pole, commutation_reactance=12.0,
                     operating_mode=LccOperatingMode.Inverter, lcc_control=LccControlType.DcVoltage,
                     control_setpoint=500.0 if pole == LccPole.Positive else -500.0))
    options: gce.PowerFlowOptions = gce.PowerFlowOptions(tolerance=1e-9, control_q=False,
                                                         retry_with_other_methods=False, max_iter=100)
    positive: gce.PowerFlowResults = gce.power_flow(grid, options)
    assert positive.converged
    nc: NumericalCircuit = compile_numerical_circuit_at(grid, fill_three_phase=True)
    ac_nc: NumericalCircuit = nc.get_island(np.array([0, 1]), logger=Logger())
    qmax, qmin = ac_nc.get_reactive_power_limits()
    ac: PfFullAcDc3Ph = PfFullAcDc3Ph(V0=expandVoltage3ph(ac_nc.bus_data.Vbus),
        S0=expand3ph(ac_nc.get_power_injections_pu()), Qmin=qmin, Qmax=qmax, nc=ac_nc,
        options=options, logger=Logger(), converter_buses=np.array([0, 1]))
    (dc_bus_indices, dc_bus_lookup, dc_branch_indices, dc_converter_indices,
     dc_conductance, dc_converter_incidence, dc_positive_terminals,
     dc_exp_bus_local, dc_exp_power, dc_exp_alpha) = compile_dc_balance_3ph(nc)
    sign: float = 1.0 if pole == LccPole.Positive else -1.0
    ac.configure_coupled_dc(
        dc_bus_indices=dc_bus_indices, dc_bus_lookup=dc_bus_lookup, dc_branch_indices=dc_branch_indices,
        dc_converter_indices=dc_converter_indices, dc_conductance=dc_conductance,
        dc_converter_incidence=dc_converter_incidence, dc_positive_terminals=dc_positive_terminals,
        dc_exp_bus_local=dc_exp_bus_local, dc_exp_power=dc_exp_power, dc_exp_alpha=dc_exp_alpha,
        ac_buses=np.array([0, 1]), dc_free=np.array([0, 1]),
        voltage_dc=np.full(2, sign), power_dc=np.zeros(2), current_dc=np.zeros(2),
        reactive_ac=np.array([0.6, 0.6]), loss_constant=np.zeros(2), loss_linear=np.zeros(2),
        loss_quadratic=np.zeros(2), voltage_control=np.zeros(2, dtype=bool), control_target=np.zeros(2),
        converter_current=sign * np.array([-2.0, 2.0]), active_ac=np.array([2.0, -2.0]), full_nc=nc)
    coupled: PfFullAcDc3Ph = ac
    x: np.ndarray = coupled.var2x()
    analytic: np.ndarray = coupled.jacobian(x).toarray()
    finite: np.ndarray = np.empty_like(analytic)
    for column in range(len(x)):
        dx: np.ndarray = np.zeros_like(x)
        dx[column] = 1e-6
        finite[:, column] = (coupled.eval_residual(x + dx) - coupled.eval_residual(x - dx)) / 2e-6
    np.testing.assert_allclose(analytic, finite, atol=2e-6)
    for iteration in range(25):
        residual: np.ndarray = coupled.eval_residual(x)
        if np.max(np.abs(residual)) < 1e-9:
            break
        else:
            x -= spsolve(coupled.jacobian(x), residual)
    assert np.max(np.abs(coupled.eval_residual(x))) < 1e-8
    if not unbalanced:
        np.testing.assert_allclose(coupled.voltage_dc, positive.voltage[dc_bus_indices].real, atol=2e-7)
        np.testing.assert_allclose(coupled.active_ac, positive.St_vsc.real / nc.Sbase, atol=2e-7)
        np.testing.assert_allclose(coupled.reactive_ac, positive.St_vsc.imag / nc.Sbase, atol=2e-7)
    else:
        phases: np.ndarray = ac.bus_lookup[4 + np.arange(1, 4)]
        assert abs(abs(ac.V[phases[0]]) - abs(ac.V[phases[1]])) > 1e-5


@pytest.mark.parametrize("pole", [LccPole.Positive, LccPole.Negative])
def test_compile_lcc_link(pole: LccPole) -> None:
    """Compile a two-station LCC link and solve from its flat start.

    :param pole: DC pole polarity.
    """
    grid: gce.MultiCircuit = gce.MultiCircuit(Sbase=100.0)
    ac1: gce.Bus = grid.add_bus(gce.Bus(name="AC1", Vnom=200.0, is_slack=True))
    ac2: gce.Bus = grid.add_bus(gce.Bus(name="AC2", Vnom=200.0))
    dc1: gce.Bus = grid.add_bus(gce.Bus(name="DC1", Vnom=500.0, is_dc=True))
    dc2: gce.Bus = grid.add_bus(gce.Bus(name="DC2", Vnom=500.0, is_dc=True))
    grid.add_line(gce.Line(bus_from=ac1, bus_to=ac2, r=0.001, x=0.01))
    grid.add_dc_line(gce.DcLine(bus_from=dc1, bus_to=dc2, r=0.018))
    grid.add_lcc(LCC(bus_from=dc1, bus_to=ac1, pole=pole, commutation_reactance=12.0,
                     lcc_control=LccControlType.DcPower, control_setpoint=200.0))
    grid.add_lcc(LCC(bus_from=dc2, bus_to=ac2, pole=pole, commutation_reactance=12.0,
                     operating_mode=LccOperatingMode.Inverter, lcc_control=LccControlType.DcVoltage,
                     control_setpoint=500.0 if pole == LccPole.Positive else -500.0))
    options: gce.PowerFlowOptions = gce.PowerFlowOptions(tolerance=1e-9, control_q=False,
                                                         retry_with_other_methods=False, max_iter=100)
    expected: gce.PowerFlowResults = gce.power_flow(grid, options)
    assert expected.converged
    nc: NumericalCircuit = compile_numerical_circuit_at(grid, fill_three_phase=True)
    coupled = compile_coupled_acdc_3ph(nc, options, Logger())
    assert isinstance(coupled, PfFullAcDc3Ph)
    converged, error, iterations = solve_coupled_acdc_3ph(coupled, options, Logger())
    assert converged and error < 1e-9 and iterations > 0
    np.testing.assert_allclose(coupled.voltage_dc, expected.voltage[coupled.dc_bus_indices].real, atol=2e-7)
    np.testing.assert_allclose(coupled.active_ac, expected.St_vsc.real / nc.Sbase, atol=2e-7)
    driver: gce.PowerFlowDriver3Ph = gce.PowerFlowDriver3Ph(grid, options)
    driver.run()
    assert driver.results.converged
    np.testing.assert_allclose(driver.results.voltage_dc[coupled.dc_bus_indices],
                               expected.voltage[coupled.dc_bus_indices].real, atol=2e-7)
    np.testing.assert_allclose(driver.results.St_vsc_A + driver.results.St_vsc_B + driver.results.St_vsc_C,
                               expected.St_vsc, atol=2e-5)


@pytest.mark.parametrize("margin", [1.0, 0.2])
def test_lcc_rectifier_order_redistribution_3ph(margin: float) -> None:
    """Redistribute an angle-limited rectifier's feasible power deficit in 3ph AC/DC.

    :param margin: Allowed rectifier order reduction fraction.
    """
    grid: gce.MultiCircuit = gce.MultiCircuit()
    ac_low: gce.Bus = grid.add_bus(gce.Bus(name="Low AC", Vnom=200.0, Vm0=0.938, is_slack=True))
    ac_other: gce.Bus = grid.add_bus(gce.Bus(name="Other AC", Vnom=200.0, is_slack=True))
    ac_inv: gce.Bus = grid.add_bus(gce.Bus(name="Inverter AC", Vnom=200.0, is_slack=True))
    dc: gce.Bus = grid.add_bus(gce.Bus(name="DC", Vnom=500.0, is_dc=True))
    for ac, name, order in ((ac_low, "Limited", 200.0), (ac_other, "Supporting", 50.0)):
        grid.add_lcc(LCC(name=name, bus_from=dc, bus_to=ac, bridges=2, commutation_reactance=12.0,
                         tap_min=1.0, tap_max=1.0, transformer_tap=1.0, angle_min=5.0, angle_max=30.0,
                         dc_control_group="link", dc_scheduled_voltage=500.0, dc_margin=margin,
                         lcc_control=LccControlType.DcPower, control_setpoint=order))
    grid.add_lcc(LCC(name="Inverter", bus_from=dc, bus_to=ac_inv, bridges=2, commutation_reactance=12.0,
                     dc_control_group="link", dc_scheduled_voltage=500.0,
                     operating_mode=LccOperatingMode.Inverter, lcc_control=LccControlType.DcVoltage,
                     control_setpoint=500.0))
    options: gce.PowerFlowOptions = gce.PowerFlowOptions(tolerance=1e-8, control_q=False,
                                                         retry_with_other_methods=False, max_iter=100,
                                                         use_stored_guess=True)
    expected: gce.PowerFlowResults = gce.power_flow(grid, options)
    assert expected.converged
    driver: gce.PowerFlowDriver3Ph = gce.PowerFlowDriver3Ph(grid, options)
    driver.run()
    assert driver.results.converged
    np.testing.assert_allclose(driver.results.voltage_dc[3], expected.voltage[3].real, atol=1e-6)
    np.testing.assert_allclose(driver.results.Pfp_vsc, expected.Pfp_vsc, atol=1e-3)
    np.testing.assert_allclose(np.rad2deg(driver.results.lcc_firing_angle), expected.lcc_firing_angle, atol=1e-6)


@pytest.mark.parametrize("pole", [LccPole.Positive, LccPole.Negative])
@pytest.mark.parametrize("control", [LccControlType.DcCurrent, LccControlType.DcPower])
def test_lcc_margin_exhaustion_transfers_voltage_control_3ph(pole: LccPole, control: LccControlType) -> None:
    """Transfer DC voltage control to an angle-limited rectifier after margin exhaustion.

    :param pole: DC pole polarity.
    :param control: Rectifier order control.
    """
    grid: gce.MultiCircuit = gce.MultiCircuit()
    ac_rect: gce.Bus = grid.add_bus(gce.Bus(name="Rectifier AC", Vnom=200.0, Vm0=0.938, is_slack=True))
    ac_inv: gce.Bus = grid.add_bus(gce.Bus(name="Inverter AC", Vnom=200.0, is_slack=True))
    dc: gce.Bus = grid.add_bus(gce.Bus(name="DC", Vnom=500.0, is_dc=True,
                                       Va0=np.pi if pole == LccPole.Negative else 0.0))
    grid.add_lcc(LCC(name="Rectifier", bus_from=dc, bus_to=ac_rect, bridges=2, commutation_reactance=12.0,
                     tap_min=1.0, tap_max=1.0, transformer_tap=1.0, angle_min=5.0, angle_max=30.0,
                     dc_control_group="link", dc_scheduled_voltage=500.0, dc_margin=0.2,
                     pole=pole, lcc_control=control,
                     control_setpoint=0.4 if control == LccControlType.DcCurrent else 200.0))
    grid.add_lcc(LCC(name="Inverter", bus_from=dc, bus_to=ac_inv, bridges=2, commutation_reactance=12.0,
                     dc_control_group="link", dc_scheduled_voltage=500.0,
                     operating_mode=LccOperatingMode.Inverter, lcc_control=LccControlType.DcVoltage,
                     pole=pole, control_setpoint=-500.0 if pole == LccPole.Negative else 500.0))
    options: gce.PowerFlowOptions = gce.PowerFlowOptions(tolerance=1e-8, control_q=False,
                                                         retry_with_other_methods=False, max_iter=100,
                                                         use_stored_guess=True)
    expected: gce.PowerFlowResults = gce.power_flow(grid, options)
    assert expected.converged
    nc: NumericalCircuit = compile_numerical_circuit_at(grid, use_stored_guess=True, fill_three_phase=True)
    coupled = compile_coupled_acdc_3ph(nc, options, Logger())
    assert isinstance(coupled, PfFullAcDc3Ph)
    converged, error, _ = solve_coupled_acdc_3ph(coupled, options, Logger())
    assert converged and error < 1e-8
    assert coupled.margin_source[1] == 0
    # Verify the analytic Jacobian with remote margin transfer against finite differences.
    x: np.ndarray = coupled.var2x()
    analytic: np.ndarray = coupled.jacobian(x).toarray()
    finite: np.ndarray = np.empty_like(analytic)
    for column in range(len(x)):
        dx: np.ndarray = np.zeros_like(x)
        dx[column] = 1e-6
        finite[:, column] = (coupled.eval_residual(x + dx) - coupled.eval_residual(x - dx)) / 2e-6
    np.testing.assert_allclose(analytic, finite, atol=2e-5, rtol=1e-5)
    driver: gce.PowerFlowDriver3Ph = gce.PowerFlowDriver3Ph(grid, options)
    driver.run()
    assert driver.results.converged
    np.testing.assert_allclose(driver.results.voltage_dc[2], expected.voltage[2].real, atol=1e-6)
    np.testing.assert_allclose(driver.results.Pfp_vsc, expected.Pfp_vsc, atol=1e-3)
    np.testing.assert_allclose(np.rad2deg(driver.results.lcc_firing_angle), expected.lcc_firing_angle, atol=1e-6)


@pytest.mark.parametrize("weak_control,strong_control", [
    (LccControlType.DcCurrent, LccControlType.DcCurrent),
    (LccControlType.DcPower, LccControlType.DcPower),
    (LccControlType.DcPower, LccControlType.DcCurrent),
    (LccControlType.DcCurrent, LccControlType.DcPower),
])
def test_lcc_shared_bus_margin_control_exchange_3ph(weak_control: LccControlType,
                                                    strong_control: LccControlType) -> None:
    """Transfer control when a shared-bus multi-terminal margin is exhausted in 3ph.

    :param weak_control: Weak rectifier order control.
    :param strong_control: Strong rectifier order control.
    """
    grid: gce.MultiCircuit = gce.MultiCircuit()
    weak: gce.Bus = grid.add_bus(gce.Bus(name="Weak AC", Vnom=200.0, Vm0=0.938, is_slack=True))
    strong: gce.Bus = grid.add_bus(gce.Bus(name="Strong AC", Vnom=200.0, is_slack=True))
    inv: gce.Bus = grid.add_bus(gce.Bus(name="Inverter AC", Vnom=200.0, is_slack=True))
    dc: gce.Bus = grid.add_bus(gce.Bus(name="DC", Vnom=500.0, is_dc=True))
    for ac, name, order, margin, control in ((weak, "Weak", 0.4, 0.2, weak_control),
                                              (strong, "Strong", 0.1, 0.0, strong_control)):
        grid.add_lcc(LCC(name=name, bus_from=dc, bus_to=ac, bridges=2, commutation_reactance=12.0,
                         tap_min=1.0, tap_max=1.0, transformer_tap=1.0, angle_min=5.0, angle_max=30.0,
                         dc_control_group="link", dc_scheduled_voltage=500.0, dc_margin=margin,
                         dc_participation=0.0, lcc_control=control,
                         control_setpoint=order if control == LccControlType.DcCurrent else order * 500.0))
    grid.add_lcc(LCC(name="Inverter", bus_from=dc, bus_to=inv, bridges=2, commutation_reactance=12.0,
                     dc_control_group="link", dc_scheduled_voltage=500.0, operating_mode=LccOperatingMode.Inverter,
                     lcc_control=LccControlType.DcVoltage, control_setpoint=500.0))
    options: gce.PowerFlowOptions = gce.PowerFlowOptions(tolerance=1e-8, control_q=False,
                                                         retry_with_other_methods=False, max_iter=100,
                                                         use_stored_guess=True)
    expected: gce.PowerFlowResults = gce.power_flow(grid, options)
    assert expected.converged
    driver: gce.PowerFlowDriver3Ph = gce.PowerFlowDriver3Ph(grid, options)
    driver.run()
    assert driver.results.converged
    np.testing.assert_allclose(driver.results.voltage_dc[3], expected.voltage[3].real, atol=1e-6)
    np.testing.assert_allclose(driver.results.Pfp_vsc, expected.Pfp_vsc, atol=1e-3)


def test_lcc_tap_adjustment_for_angle_limit_3ph() -> None:
    """Verify transformer tap stepping before releasing LCC control at an angle limit."""
    grid: gce.MultiCircuit = gce.MultiCircuit()
    ac_rect: gce.Bus = grid.add_bus(gce.Bus(name="Rectifier AC", Vnom=200.0, Vm0=0.96, is_slack=True))
    ac_inv: gce.Bus = grid.add_bus(gce.Bus(name="Inverter AC", Vnom=200.0, is_slack=True))
    dc: gce.Bus = grid.add_bus(gce.Bus(name="DC", Vnom=500.0, is_dc=True))
    grid.add_lcc(LCC(name="Rectifier", bus_from=dc, bus_to=ac_rect, bridges=2, commutation_reactance=12.0,
                     tap_min=0.9, tap_max=1.1, tap_step=0.05, transformer_tap=1.0, angle_min=5.0, angle_max=30.0,
                     lcc_control=LccControlType.DcPower, control_setpoint=200.0))
    grid.add_lcc(LCC(name="Inverter", bus_from=dc, bus_to=ac_inv, bridges=2, commutation_reactance=12.0,
                     operating_mode=LccOperatingMode.Inverter, lcc_control=LccControlType.DcVoltage,
                     control_setpoint=500.0))
    options: gce.PowerFlowOptions = gce.PowerFlowOptions(tolerance=1e-8, control_q=False,
                                                         retry_with_other_methods=False, max_iter=100,
                                                         use_stored_guess=True)
    expected: gce.PowerFlowResults = gce.power_flow(grid, options)
    assert expected.converged
    driver: gce.PowerFlowDriver3Ph = gce.PowerFlowDriver3Ph(grid, options)
    driver.run()
    assert driver.results.converged
    np.testing.assert_allclose(driver.results.voltage_dc[2], expected.voltage[2].real, atol=1e-6)
    np.testing.assert_allclose(driver.results.Pfp_vsc, expected.Pfp_vsc, atol=1e-3)
    np.testing.assert_allclose(np.rad2deg(driver.results.lcc_firing_angle), expected.lcc_firing_angle, atol=1e-6)


def test_lcc_undervoltage_switch_3ph() -> None:
    """Verify coordinated DC undervoltage switching from DcPower to DcCurrent in 3ph."""
    grid: gce.MultiCircuit = gce.MultiCircuit()
    ac1: gce.Bus = grid.add_bus(gce.Bus(name="AC1", Vnom=200.0, is_slack=True))
    ac2: gce.Bus = grid.add_bus(gce.Bus(name="AC2", Vnom=200.0, is_slack=True))
    dc: gce.Bus = grid.add_bus(gce.Bus(name="DC", Vnom=500.0, is_dc=True, Vm0=0.8))
    grid.add_lcc(LCC(name="Rectifier", bus_from=dc, bus_to=ac1, bridges=2, commutation_reactance=12.0,
                     dc_control_group="link", dc_scheduled_voltage=500.0, dc_mode_switch_voltage=450.0,
                     lcc_control=LccControlType.DcPower, control_setpoint=200.0))
    grid.add_lcc(LCC(name="Inverter", bus_from=dc, bus_to=ac2, bridges=2, commutation_reactance=12.0,
                     dc_control_group="link", dc_scheduled_voltage=500.0, dc_mode_switch_voltage=450.0,
                     operating_mode=LccOperatingMode.Inverter, lcc_control=LccControlType.DcVoltage,
                     control_setpoint=400.0))
    options: gce.PowerFlowOptions = gce.PowerFlowOptions(tolerance=1e-8, control_q=False,
                                                         retry_with_other_methods=False, max_iter=100,
                                                         use_stored_guess=True)
    expected: gce.PowerFlowResults = gce.power_flow(grid, options)
    assert expected.converged
    driver: gce.PowerFlowDriver3Ph = gce.PowerFlowDriver3Ph(grid, options)
    driver.run()
    assert driver.results.converged
    np.testing.assert_allclose(driver.results.voltage_dc[2], expected.voltage[2].real, atol=1e-6)
    np.testing.assert_allclose(driver.results.Pfp_vsc, expected.Pfp_vsc, atol=1e-3)
    assert np.all(np.isfinite(driver.results.lcc_firing_angle))


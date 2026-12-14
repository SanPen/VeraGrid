"""Validate the LCC bridge equations and their local Newton derivatives."""

import numpy as np
import pytest
from pathlib import Path
from scipy.optimize import root
import VeraGridEngine.api as gce
from VeraGridEngine.Devices.Branches.lcc import LCC
from VeraGridEngine.Devices.Parents.branch_parent import BranchParent
from VeraGridEngine.Compilers.circuit_to_data import compile_numerical_circuit_at
from VeraGridEngine.Compilers.circuit_to_pgm import get_pgm_input_data
from VeraGridEngine.Compilers.Gslv.conversion import to_gslv
from VeraGridEngine.basic_structures import Logger
from VeraGridEngine.DataStructures.converter_data import ConverterData
from VeraGridEngine.DataStructures.bus_data import BusData
from VeraGridEngine.Simulations.PowerFlow.Formulations.pf_full_acdc_with_negative_poles import (calculate_lcc_residuals as evaluate_lcc_residuals,
                                                                                               PfAcDcWithNegativePoles,
                                                                                               switch_lcc_power_orders,
                                                                                               select_lcc_margin_source,
                                                                                               select_shared_bus_lcc_margin,
                                                                                               redistribute_lcc_orders)
from VeraGridEngine.Utils.Sparse.csc2 import CscTuple, csc_todense, mat_to_scipy, csc_add_ff, csc_stack_2d_ff
import VeraGridEngine.Simulations.Derivatives.csc_derivatives as deriv
from VeraGridEngine.Simulations.PowerFlow.NumericalMethods.newton_raphson_fx import newton_raphson_fx
from VeraGridEngine.enumerations import DeviceType, LccControlType, LccOperatingMode, LccPole, ResultTypes, SolverType


def calculate_lcc_jacobian(indices: np.ndarray, positive_bus: np.ndarray, negative_bus: np.ndarray,
                           ac_bus: np.ndarray, voltage_base: np.ndarray, modes: np.ndarray, poles: np.ndarray,
                           controls: np.ndarray, ratios: np.ndarray, taps: np.ndarray, reactance: np.ndarray,
                           resistance: np.ndarray, bridges: np.ndarray, sbase: float, vm: np.ndarray,
                           va: np.ndarray, current: np.ndarray, alpha: np.ndarray, overlap: np.ndarray,
                           vm_lookup: np.ndarray, current_lookup: np.ndarray, reactive_lookup: np.ndarray,
                           base_columns: int, margin_source: np.ndarray, original_control: np.ndarray,
                           voltage_code: int, current_code: int, power_code: int, firing_code: int,
                           extinction_code: int) -> CscTuple:
    """Assemble the local test Jacobian from the production CSC derivatives.

    :return: Four LCC equation groups by base, firing and overlap columns.
    """
    sources: np.ndarray = margin_source[indices]
    remote: np.ndarray = np.flatnonzero(sources >= 0)
    source: np.ndarray = indices.copy()
    source[remote] = sources[remote]
    control: np.ndarray = controls[indices].copy()
    control[remote] = original_control[source[remote]]
    voltage_rows: np.ndarray = np.flatnonzero((control == voltage_code) | (control == power_code))
    current_rows: np.ndarray = np.flatnonzero((control == current_code) | (control == power_code))
    sign: np.ndarray = np.zeros(len(indices))
    sign[(sources < 0) & (control == firing_code)] = 1.0
    sign[(sources < 0) & (control == extinction_code)] = -1.0
    dvm: CscTuple = deriv.dLcc_dVm_csc(indices, positive_bus, negative_bus, ac_bus, voltage_base, modes, poles,
                                        ratios, taps, reactance, bridges, sbase, vm, va, current, alpha, overlap,
                                        vm_lookup, base_columns, voltage_rows, source, control, voltage_code)
    difp: CscTuple = deriv.dLcc_dIfp_csc(indices, positive_bus, negative_bus, ac_bus, voltage_base, modes, poles,
                                         ratios, taps, reactance, resistance, bridges, sbase, vm, va,
                                         current_lookup, base_columns, current_rows, source, control, current_code)
    dqt: CscTuple = deriv.dLcc_dQt_csc(indices, reactive_lookup, base_columns)
    dalpha: CscTuple = deriv.dLcc_dAlpha_csc(indices, ac_bus, positive_bus, voltage_base, ratios, taps,
                                             reactance, bridges, sbase, vm, alpha, overlap, sign)
    doverlap: CscTuple = deriv.dLcc_dOverlap_csc(indices, ac_bus, voltage_base, ratios, taps, reactance,
                                                 bridges, sbase, vm, alpha, overlap, sign)
    return csc_stack_2d_ff([csc_add_ff(csc_add_ff(dvm, difp), dqt), dalpha, doverlap], n_rows=1, n_cols=3)


def calculate_lcc_residuals(indices: np.ndarray, positive_bus: np.ndarray, negative_bus: np.ndarray,
                            ac_bus: np.ndarray, voltage_base: np.ndarray, modes: np.ndarray, poles: np.ndarray,
                            controls: np.ndarray, setpoints: np.ndarray, ratios: np.ndarray, taps: np.ndarray,
                            reactance: np.ndarray, resistance: np.ndarray, bridges: np.ndarray, sbase: float,
                            vm: np.ndarray, va: np.ndarray, current: np.ndarray, reactive: np.ndarray,
                            alpha: np.ndarray, overlap: np.ndarray, margin_source: np.ndarray,
                            original_control: np.ndarray, original_order: np.ndarray, margins: np.ndarray,
                            voltage_code: int, current_code: int, power_code: int, firing_code: int,
                            extinction_code: int) -> np.ndarray:
    """Evaluate the production residual using row selections derived for this test.

    :return: The four concatenated LCC residual groups.
    """
    sources: np.ndarray = margin_source[indices]
    local: np.ndarray = sources < 0
    control: np.ndarray = controls[indices]
    remote: np.ndarray = np.flatnonzero(~local)
    remote_control: np.ndarray = original_control[sources[remote]]
    source: np.ndarray = indices.copy()
    source[remote] = sources[remote]
    residual = evaluate_lcc_residuals(
        indices, positive_bus, negative_bus, ac_bus, voltage_base, modes, poles, setpoints, ratios, taps,
        reactance, resistance, bridges, sbase, vm, va, current, reactive, alpha, overlap, original_order, margins,
        np.flatnonzero(local & (control == voltage_code)), np.flatnonzero(local & (control == current_code)),
        np.flatnonzero(local & (control == power_code)), np.flatnonzero(local & (control == firing_code)),
        np.flatnonzero(local & (control == extinction_code)), remote[remote_control == current_code],
        remote[remote_control == power_code], source, np.flatnonzero(negative_bus[indices] >= 0),
        np.flatnonzero(negative_bus[source] >= 0))
    return np.concatenate(residual)


# Independent bridge equations used to check the formulation's CSC derivatives.
def bridge_reference(voltage_ac: float, voltage_dc: float, current_dc: float,
                        firing_angle: float, overlap_angle: float, reactive_power: float,
                        reactance: float, bridges: int, resistance: float = 0.0) -> np.ndarray:
    """Evaluate voltage, overlap and reactive-power equations for a bridge.

    :param voltage_ac: RMS line-to-line valve voltage, kV; strictly positive.
    :param voltage_dc: Signed station DC voltage, kV.
    :param current_dc: DC current in the valve direction, kA.
    :param firing_angle: Firing angle, rad.
    :param overlap_angle: Commutation overlap, rad.
    :param reactive_power: Reactive power absorbed, Mvar.
    :param reactance: Commutation reactance per bridge, ohm; strictly positive.
    :param bridges: Number of series six-pulse bridges.
    :param resistance: Commutation resistance per bridge, ohm.
    :return: Residuals in kV, dimensionless units and Mvar.
    """
    voltage_factor: float = 3.0 * np.sqrt(2.0) / np.pi
    impedance_factor: float = 3.0 / np.pi
    angle_term: float = (2.0 * overlap_angle + np.sin(2.0 * firing_angle)
                         - np.sin(2.0 * (firing_angle + overlap_angle)))
    result: np.ndarray = np.empty(3, dtype=float)
    result[0] = (voltage_dc - bridges * (voltage_factor * voltage_ac * np.cos(firing_angle)
                                         - (impedance_factor * reactance + 2.0 * resistance) * current_dc))
    result[1] = (np.cos(firing_angle) - np.cos(firing_angle + overlap_angle)
                 - np.sqrt(2.0) * reactance * current_dc / voltage_ac)
    result[2] = (reactive_power - 3.0 * bridges * voltage_ac ** 2 * angle_term
                 / (4.0 * np.pi * reactance))
    return result


def test_lcc_order_redistribution_respects_pole_and_margin() -> None:
    """Distribute a feasible order reduction by participation on its own pole.

    :return: None.
    """
    data: ConverterData = ConverterData(nelm=5, nbus=5)
    buses: BusData = BusData(nbus=5)
    buses.Vnom[:] = 500.0
    data.F[:] = np.arange(5)
    data.F_dcn[:] = -1
    data.lcc_mode[:] = [1, 1, 1, 1, -1]
    data.lcc_pole[:] = [1, 1, 1, -1, 1]
    data.lcc_control_group[:] = 0
    data.lcc_control[:] = [LccControlType.FiringAngle.idx(), LccControlType.DcPower.idx(),
                           LccControlType.DcPower.idx(), LccControlType.DcPower.idx(), LccControlType.DcVoltage.idx()]
    original_control: np.ndarray = np.array([LccControlType.DcPower.idx()] * 4 + [LccControlType.DcVoltage.idx()])
    original_order: np.ndarray = np.array([20.0, 10.0, 20.0, 10.0, 500.0])
    data.lcc_setpoint[:] = [5.0, 10.0, 20.0, 10.0, 500.0]
    data.lcc_margin[0] = 0.5
    data.lcc_participation[:] = [1.0, 1.0, 3.0, 1.0, 1.0]
    currents: np.ndarray = np.array([-0.16, 0.0, 0.0, 0.0, 0.0])
    args: tuple = (np.array([3, 0, 1, 2, 4]), np.array([0, 1, 5]), data.lcc_mode, data.lcc_pole, data.lcc_control,
                   data.lcc_setpoint, data.lcc_margin, data.lcc_participation, data.F, data.F_dcn, buses.Vnom,
                   100.0, np.ones(5), np.zeros(5), currents, original_control, original_order,
                   LccControlType.FiringAngle.idx(), LccControlType.DcPower.idx(), LccControlType.DcCurrent.idx())
    assert redistribute_lcc_orders(*args)
    np.testing.assert_allclose(data.lcc_setpoint, [5.0, 11.0, 23.0, 10.0, 500.0])
    assert not redistribute_lcc_orders(*args)
    data.lcc_margin[0] = 0.1
    data.lcc_setpoint[1:3] = original_order[1:3]
    assert not redistribute_lcc_orders(*args)
    np.testing.assert_allclose(data.lcc_setpoint[1:3], [10.0, 20.0])


def test_lcc_current_order_redistribution_on_negative_pole() -> None:
    """Adjust rectifier and inverter current orders on a negative pole.

    :return: None.
    """
    data: ConverterData = ConverterData(nelm=4, nbus=4)
    buses: BusData = BusData(nbus=4)
    buses.Vnom[:] = 500.0
    data.F[:] = np.arange(4)
    data.F_dcn[:] = -1
    data.lcc_mode[:] = [1, 1, -1, -1]
    data.lcc_pole[:] = -1
    data.lcc_control_group[:] = 0
    data.lcc_control[:] = [LccControlType.FiringAngle.idx(), LccControlType.DcCurrent.idx(),
                           LccControlType.DcCurrent.idx(), LccControlType.DcVoltage.idx()]
    original_control: np.ndarray = np.array([LccControlType.DcCurrent.idx()] * 3 + [LccControlType.DcVoltage.idx()])
    original_order: np.ndarray = np.array([0.4, 0.1, 0.2, -500.0])
    data.lcc_setpoint[:] = [5.0, 0.1, 0.2, -500.0]
    data.lcc_margin[0] = 0.5
    currents: np.ndarray = np.array([1.5, 0.0, 0.0, 0.0])
    assert redistribute_lcc_orders(np.arange(4), np.array([0, 4]), data.lcc_mode, data.lcc_pole,
                                   data.lcc_control, data.lcc_setpoint, data.lcc_margin, data.lcc_participation,
                                   data.F, data.F_dcn, buses.Vnom, 100.0, np.ones(4), np.full(4, np.pi), currents,
                                   original_control, original_order, LccControlType.FiringAngle.idx(),
                                   LccControlType.DcPower.idx(), LccControlType.DcCurrent.idx())
    np.testing.assert_allclose(data.lcc_setpoint, [5.0, 0.15, 0.15, -500.0])


@pytest.mark.parametrize("margin", [1.0, 0.2])
def test_lcc_rectifier_order_redistribution_power_flow(margin: float) -> None:
    """Redistribute an angle-limited rectifier's feasible power deficit.

    :param margin: Allowed rectifier order reduction fraction.
    :return: None.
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
    result = gce.power_flow(grid, gce.PowerFlowOptions(solver_type=SolverType.NR, control_q=False,
                                                      retry_with_other_methods=False, max_iter=100,
                                                      use_stored_guess=True))
    assert result.converged
    assert 0.0 < -result.Pfp_vsc[0] < 199.0
    assert -result.Pfp_vsc[1] > 50.0
    assert -(result.Pfp_vsc[0] + result.Pfp_vsc[1]) == pytest.approx(250.0, abs=1e-4)
    if margin == 0.2:
        assert -result.Pfp_vsc[0] == pytest.approx(160.0, abs=1e-4)
    else:
        pass
        assert result.voltage[grid.buses.index(dc)].real == pytest.approx(1.0, abs=1e-6)


@pytest.mark.parametrize("extra_branch,extra_converter", [(False, False), (True, False), (False, True)])
def test_lcc_shared_bus_topology_index(extra_branch: bool, extra_converter: bool) -> None:
    """Index the shared-bus inverter only for an isolated converter group.

    :param extra_branch: Attach a DC line.
    :param extra_converter: Attach an additional converter outside the group.
    :return: None.
    """
    grid: gce.MultiCircuit = gce.MultiCircuit()
    ac: gce.Bus = grid.add_bus(gce.Bus(name="AC", Vnom=200.0, is_slack=True))
    dc: gce.Bus = grid.add_bus(gce.Bus(name="DC", Vnom=500.0, is_dc=True))
    for _ in range(2):
        grid.add_lcc(LCC(bus_from=dc, bus_to=ac, dc_control_group="link", dc_scheduled_voltage=500.0,
                         lcc_control=LccControlType.DcCurrent))
    grid.add_lcc(LCC(bus_from=dc, bus_to=ac, dc_control_group="link", dc_scheduled_voltage=500.0,
                     operating_mode=LccOperatingMode.Inverter, lcc_control=LccControlType.DcVoltage))
    if extra_branch:
        dc2: gce.Bus = grid.add_bus(gce.Bus(name="DC2", Vnom=500.0, is_dc=True))
        grid.add_dc_line(gce.DcLine(bus_from=dc, bus_to=dc2, r=0.01))
    else:
        pass
    if extra_converter:
        grid.add_lcc(LCC(bus_from=dc, bus_to=ac))
    else:
        pass
    nc = compile_numerical_circuit_at(grid)
    maximum, minimum = nc.get_reactive_power_limits()
    problem: PfAcDcWithNegativePoles = PfAcDcWithNegativePoles(
        V0=nc.bus_data.Vbus.copy(), S0=nc.get_power_injections_pu(), I0=nc.get_current_injections_pu(),
        Y0=-nc.get_admittance_injections_pu(), Qmin=minimum, Qmax=maximum, nc=nc,
        options=gce.PowerFlowOptions(control_q=False), logger=Logger())
    np.testing.assert_array_equal(problem.lcc_group_inverter, [-1 if extra_branch or extra_converter else 2])


@pytest.mark.parametrize("pole", [LccPole.Positive, LccPole.Negative])
@pytest.mark.parametrize("control", [LccControlType.DcCurrent, LccControlType.DcPower])
def test_lcc_margin_exhaustion_transfers_voltage_control(pole: LccPole, control: LccControlType) -> None:
    """Let an angle-limited rectifier set DC voltage after its margin is exhausted.

    :param pole: DC pole polarity.
    :param control: Rectifier order control.
    :return: None.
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
    result = gce.power_flow(grid, gce.PowerFlowOptions(solver_type=SolverType.NR, control_q=False,
                                                      retry_with_other_methods=False, max_iter=100,
                                                      use_stored_guess=True))
    assert result.converged
    voltage: float = abs(result.voltage[grid.buses.index(dc)].real) * dc.Vnom
    assert voltage < 500.0
    if control == LccControlType.DcCurrent:
        assert -result.Pfp_vsc[0] / voltage == pytest.approx(0.32, abs=1e-6)
        assert result.Pfp_vsc[1] / voltage == pytest.approx(0.32, abs=1e-6)
    else:
        assert -result.Pfp_vsc[0] == pytest.approx(160.0, abs=1e-3)
        assert result.Pfp_vsc[1] == pytest.approx(160.0, abs=1e-3)
    if pole == LccPole.Positive:
        nc = compile_numerical_circuit_at(grid, use_stored_guess=True)
        maximum, minimum = nc.get_reactive_power_limits()
        problem = PfAcDcWithNegativePoles(V0=nc.bus_data.Vbus.copy(), S0=nc.get_power_injections_pu(),
                                           I0=nc.get_current_injections_pu(), Y0=-nc.get_admittance_injections_pu(),
                                           Qmin=minimum, Qmax=maximum, nc=nc, logger=Logger(),
                                           options=gce.PowerFlowOptions(use_stored_guess=True, control_q=False))
        solved = newton_raphson_fx(problem, tol=1e-8, max_iter=100)
        assert solved.converged
        assert problem.lcc_margin_source[1] == 0
        analytic: np.ndarray = mat_to_scipy(problem.Jacobian(autodiff=False)).toarray()
        numerical: np.ndarray = mat_to_scipy(problem.Jacobian(autodiff=True)).toarray()
        np.testing.assert_allclose(analytic, numerical, atol=2e-5, rtol=1e-5)
    else:
        pass


@pytest.mark.parametrize("pole", [LccPole.Positive, LccPole.Negative])
@pytest.mark.parametrize("weak_control,strong_control", [
    (LccControlType.DcCurrent, LccControlType.DcCurrent),
    (LccControlType.DcPower, LccControlType.DcPower),
    (LccControlType.DcPower, LccControlType.DcCurrent),
    (LccControlType.DcCurrent, LccControlType.DcPower),
])
def test_lcc_shared_bus_margin_control_exchange(pole: LccPole, weak_control: LccControlType,
                                                strong_control: LccControlType) -> None:
    """Transfer control when a shared-bus multi-terminal margin is exhausted.

    :param pole: DC pole polarity.
    :param weak_control: Weak rectifier order control.
    :param strong_control: Strong rectifier order control.
    :return: None.
    """
    grid: gce.MultiCircuit = gce.MultiCircuit()
    weak: gce.Bus = grid.add_bus(gce.Bus(name="Weak AC", Vnom=200.0, Vm0=0.938, is_slack=True))
    strong: gce.Bus = grid.add_bus(gce.Bus(name="Strong AC", Vnom=200.0, is_slack=True))
    inv: gce.Bus = grid.add_bus(gce.Bus(name="Inverter AC", Vnom=200.0, is_slack=True))
    dc: gce.Bus = grid.add_bus(gce.Bus(name="DC", Vnom=500.0, is_dc=True,
                                       Va0=np.pi if pole == LccPole.Negative else 0.0))
    for ac, name, order, margin, control in ((weak, "Weak", 0.4, 0.2, weak_control),
                                              (strong, "Strong", 0.1, 0.0, strong_control)):
        grid.add_lcc(LCC(name=name, bus_from=dc, bus_to=ac, pole=pole, bridges=2, commutation_reactance=12.0,
                         tap_min=1.0, tap_max=1.0, transformer_tap=1.0, angle_min=5.0, angle_max=30.0,
                         dc_control_group="link", dc_scheduled_voltage=500.0, dc_margin=margin,
                         dc_participation=0.0, lcc_control=control,
                         control_setpoint=order if control == LccControlType.DcCurrent else order * 500.0))
    grid.add_lcc(LCC(name="Inverter", bus_from=dc, bus_to=inv, pole=pole, bridges=2, commutation_reactance=12.0,
                     dc_control_group="link", dc_scheduled_voltage=500.0, operating_mode=LccOperatingMode.Inverter,
                     lcc_control=LccControlType.DcVoltage,
                     control_setpoint=-500.0 if pole == LccPole.Negative else 500.0))
    result = gce.power_flow(grid, gce.PowerFlowOptions(solver_type=SolverType.NR, control_q=False,
                                                      retry_with_other_methods=False, max_iter=100,
                                                      use_stored_guess=True))
    assert result.converged
    voltage: float = abs(result.voltage[grid.buses.index(dc)].real) * dc.Vnom
    assert voltage < 500.0
    if weak_control == LccControlType.DcCurrent:
        assert -result.Pfp_vsc[0] / voltage == pytest.approx(0.32, abs=1e-6)
    else:
        assert -result.Pfp_vsc[0] == pytest.approx(160.0, abs=1e-3)
    if strong_control == LccControlType.DcCurrent:
        assert -result.Pfp_vsc[1] / voltage == pytest.approx(0.1, abs=1e-6)
    else:
        assert -result.Pfp_vsc[1] == pytest.approx(50.0, abs=1e-3)
    assert result.Pfp_vsc[2] == pytest.approx(-result.Pfp_vsc[0] - result.Pfp_vsc[1], abs=1e-3)
    if pole == LccPole.Positive:
        nc = compile_numerical_circuit_at(grid, use_stored_guess=True)
        maximum, minimum = nc.get_reactive_power_limits()
        problem = PfAcDcWithNegativePoles(V0=nc.bus_data.Vbus.copy(), S0=nc.get_power_injections_pu(),
                                           I0=nc.get_current_injections_pu(), Y0=-nc.get_admittance_injections_pu(),
                                           Qmin=minimum, Qmax=maximum, nc=nc, logger=Logger(),
                                           options=gce.PowerFlowOptions(use_stored_guess=True, control_q=False))
        solved = newton_raphson_fx(problem, tol=1e-8, max_iter=100)
        assert solved.converged
        assert problem.lcc_margin_source[2] == 0
        analytic: np.ndarray = mat_to_scipy(problem.Jacobian(autodiff=False)).toarray()
        numerical: np.ndarray = mat_to_scipy(problem.Jacobian(autodiff=True)).toarray()
        np.testing.assert_allclose(analytic, numerical, atol=2e-5, rtol=1e-5)
    else:
        pass


@pytest.mark.parametrize("control", [LccControlType.DcCurrent, LccControlType.DcPower])
def test_lcc_shared_bus_two_exhausted_rectifiers(control: LccControlType) -> None:
    """Choose the stricter DC voltage when two rectifiers exhaust margins.

    :param control: Rectifier order control.
    :return: None.
    """
    grid: gce.MultiCircuit = gce.MultiCircuit()
    ac_first: gce.Bus = grid.add_bus(gce.Bus(name="AC1", Vnom=200.0, Vm0=0.938, is_slack=True))
    ac_second: gce.Bus = grid.add_bus(gce.Bus(name="AC2", Vnom=200.0, Vm0=0.935, is_slack=True))
    ac_inv: gce.Bus = grid.add_bus(gce.Bus(name="AC inverter", Vnom=200.0, is_slack=True))
    dc: gce.Bus = grid.add_bus(gce.Bus(name="DC", Vnom=500.0, is_dc=True))
    for ac, order, margin in ((ac_first, 0.4, 0.2), (ac_second, 0.2, 0.1)):
        grid.add_lcc(LCC(bus_from=dc, bus_to=ac, bridges=2, commutation_reactance=12.0,
                         tap_min=1.0, tap_max=1.0, dc_control_group="link", dc_scheduled_voltage=500.0,
                         dc_margin=margin, dc_participation=0.0, lcc_control=control,
                         control_setpoint=order if control == LccControlType.DcCurrent else order * 500.0))
    grid.add_lcc(LCC(bus_from=dc, bus_to=ac_inv, bridges=2, commutation_reactance=12.0,
                     dc_control_group="link", dc_scheduled_voltage=500.0,
                     operating_mode=LccOperatingMode.Inverter, lcc_control=LccControlType.DcVoltage,
                     control_setpoint=500.0))
    result = gce.power_flow(grid, gce.PowerFlowOptions(solver_type=SolverType.NR, control_q=False,
                                                      retry_with_other_methods=False, max_iter=100,
                                                      use_stored_guess=True))
    assert result.converged
    voltage: float = abs(result.voltage[grid.buses.index(dc)].real) * dc.Vnom
    rectifier_currents: np.ndarray = -result.Pfp_vsc[:2] / voltage
    if control == LccControlType.DcCurrent:
        assert rectifier_currents[0] >= 0.32 - 1e-6 and rectifier_currents[1] >= 0.18 - 1e-6
        assert min(abs(rectifier_currents[0] - 0.32), abs(rectifier_currents[1] - 0.18)) < 1e-6
    else:
        rectifier_power: np.ndarray = -result.Pfp_vsc[:2]
        assert rectifier_power[0] >= 160.0 - 1e-3 and rectifier_power[1] >= 90.0 - 1e-3
        assert min(abs(rectifier_power[0] - 160.0), abs(rectifier_power[1] - 90.0)) < 1e-3
    assert result.Pfp_vsc[2] / voltage == pytest.approx(np.sum(rectifier_currents), abs=1e-6)


def test_lcc_shared_bus_rejects_incompatible_power_margins() -> None:
    """Do not exchange controls if the selected voltage violates another bridge's margin.

    :return: None.
    """
    power: int = LccControlType.DcPower.idx()
    angle: int = LccControlType.FiringAngle.idx()
    voltage: int = LccControlType.DcVoltage.idx()
    current: int = LccControlType.DcCurrent.idx()
    controls: np.ndarray = np.array([angle, angle, voltage])
    margin_source: np.ndarray = np.full(3, -1)
    blocked: np.ndarray = np.zeros(1, dtype=bool)
    base: np.ndarray = np.array([500.0, 1000.0 * np.pi / (3.0 * np.sqrt(2.0)),
                                 300.0 * np.pi / (3.0 * np.sqrt(2.0)), 200.0])
    changed: np.ndarray = select_shared_bus_lcc_margin(
        np.arange(3), np.array([0, 3]), np.array([2]), np.array([1, 1, -1]), np.ones(3, dtype=int),
        controls, margin_source, np.zeros(3), np.ones(3), np.ones(3), np.full(3, np.pi / 3.0),
        np.zeros(3), np.ones(3), np.zeros(3), np.zeros(3, dtype=int), np.full(3, -1), np.array([1, 2, 3]),
        base, 100.0, np.ones(4), np.zeros(4), np.array([-0.2, -0.2, 0.4]),
        np.array([power, power, voltage]), np.array([210000.0, 20000.0, 500.0]),
        np.zeros(4, dtype=complex), np.zeros(4, dtype=complex), np.zeros(4, dtype=complex),
        np.zeros(4, dtype=complex), blocked, angle, current, power, voltage)
    assert not np.any(changed)
    assert controls[2] == voltage
    assert blocked[0]
    changed = select_lcc_margin_source(
        np.arange(3), np.array([0, 3]), np.array([1, 1, -1]), np.ones(3, dtype=int), controls,
        np.array([power, power, voltage]), np.array([210000.0, 20000.0, 500.0]), np.zeros(3),
        np.zeros(3, dtype=int), np.full(3, -1), base, 100.0, np.ones(4), np.zeros(4),
        np.array([-0.2, -0.2, 0.4]), margin_source, blocked, angle, current, power, voltage)
    assert not np.any(changed)
    assert margin_source[2] == -1


def test_lcc_undervoltage_switch_is_scoped_to_group() -> None:
    """Switch only the affected group and retain the voltage controller.

    :return: None.
    """
    data: ConverterData = ConverterData(nelm=4, nbus=4)
    buses: BusData = BusData(nbus=4)
    buses.Vnom[:] = 500.0
    data.F[:] = np.arange(4)
    data.F_dcn[:] = -1
    data.lcc_mode[:] = [1, -1, 1, -1]
    data.lcc_control_group[:] = [0, 0, 1, 1]
    data.lcc_switch_voltage[:] = 450.0
    data.lcc_scheduled_voltage[:] = 500.0
    data.lcc_control[:] = [LccControlType.DcPower.idx(), LccControlType.DcVoltage.idx(),
                           LccControlType.DcPower.idx(), LccControlType.DcVoltage.idx()]
    data.lcc_setpoint[:] = [100.0, 500.0, 100.0, 500.0]
    vm: np.ndarray = np.array([1.0, 0.8, 1.0, 1.0])
    va: np.ndarray = np.zeros(4)
    changed = switch_lcc_power_orders(np.arange(4), np.array([0, 2, 4]), data.lcc_mode, data.lcc_control,
                                      data.lcc_setpoint, data.lcc_switch_voltage, data.lcc_scheduled_voltage,
                                      data.F, data.F_dcn, buses.Vnom, vm, va,
                                      LccControlType.DcPower.idx(), LccControlType.DcCurrent.idx())
    assert np.any(changed)
    assert data.lcc_control[0] == LccControlType.DcCurrent.idx()
    assert data.lcc_setpoint[0] == pytest.approx(0.2)
    assert data.lcc_control[1] == LccControlType.DcVoltage.idx()
    assert data.lcc_control[2] == LccControlType.DcPower.idx()
    changed = switch_lcc_power_orders(np.arange(4), np.array([0, 2, 4]), data.lcc_mode, data.lcc_control,
                                      data.lcc_setpoint, data.lcc_switch_voltage, data.lcc_scheduled_voltage,
                                      data.F, data.F_dcn, buses.Vnom, vm, va,
                                      LccControlType.DcPower.idx(), LccControlType.DcCurrent.idx())
    assert not np.any(changed)


def test_lcc_undervoltage_switch_crosses_poles() -> None:
    """A low-voltage inverter switches both poles of its control group.

    :return: None.
    """
    modes: np.ndarray = np.array([1, -1, 1, -1, 1])
    controls: np.ndarray = np.array([LccControlType.DcPower.idx(), LccControlType.DcVoltage.idx(),
                                     LccControlType.DcPower.idx(), LccControlType.DcVoltage.idx(),
                                     LccControlType.DcPower.idx()])
    orders: np.ndarray = np.array([100.0, 500.0, 150.0, 500.0, 200.0])
    changed: np.ndarray = switch_lcc_power_orders(
        np.arange(5), np.array([0, 4, 5]), modes, controls, orders, np.full(5, 450.0), np.full(5, 500.0),
        np.arange(5), np.full(5, -1), np.full(5, 500.0), np.array([1.0, 0.8, 1.0, 1.0, 1.0]),
        np.zeros(5), LccControlType.DcPower.idx(), LccControlType.DcCurrent.idx())
    np.testing.assert_array_equal(changed, [True, False, True, False, False])
    np.testing.assert_allclose(orders, [0.2, 500.0, 0.3, 500.0, 200.0])


def test_lcc_undervoltage_switch_uses_stored_start() -> None:
    """Switch at a stored low voltage before requiring Newton convergence.

    :return: None.
    """
    grid: gce.MultiCircuit = gce.MultiCircuit()
    ac: gce.Bus = grid.add_bus(gce.Bus(name="AC", Vnom=200.0, is_slack=True))
    dc: gce.Bus = grid.add_bus(gce.Bus(name="DC", Vnom=500.0, is_dc=True))
    grid.add_lcc(LCC(bus_from=dc, bus_to=ac, dc_control_group="link", dc_mode_switch_voltage=450.0,
                     dc_scheduled_voltage=500.0, control_setpoint=100.0))
    grid.add_lcc(LCC(bus_from=dc, bus_to=ac, dc_control_group="link", dc_mode_switch_voltage=450.0,
                     dc_scheduled_voltage=500.0, operating_mode=LccOperatingMode.Inverter,
                     lcc_control=LccControlType.DcVoltage, control_setpoint=500.0))
    nc = compile_numerical_circuit_at(grid)
    initial: np.ndarray = nc.bus_data.Vbus.copy()
    initial[nc.converter_data.F[1]] = 0.8 + 0.0j
    maximum, minimum = nc.get_reactive_power_limits()
    PfAcDcWithNegativePoles(V0=initial, S0=nc.get_power_injections_pu(), I0=nc.get_current_injections_pu(),
                            Y0=-nc.get_admittance_injections_pu(), Qmin=minimum, Qmax=maximum, nc=nc,
                            options=gce.PowerFlowOptions(use_stored_guess=True, control_q=False),
                            logger=Logger())
    assert nc.converter_data.lcc_control[0] == LccControlType.DcCurrent.idx()
    assert nc.converter_data.lcc_setpoint[0] == pytest.approx(0.2)
    assert nc.converter_data.lcc_control[1] == LccControlType.DcVoltage.idx()


def test_external_converter_exports_reject_lcc() -> None:
    """Reject incomplete LCC stations and unsupported Power Grid Model exports.

    :return: None.
    """
    circuit: gce.MultiCircuit = gce.MultiCircuit()
    circuit.add_lcc(LCC())
    with pytest.raises((AttributeError, KeyError)):
        to_gslv(circuit=circuit, use_time_series=False, scn_idx=0)
    with pytest.raises(NotImplementedError, match="Power Grid Model.*LCC"):
        get_pgm_input_data(circuit=circuit, logger=Logger(), scn_idx=0)


@pytest.mark.parametrize("case", [0, 1, 2, 3, 4])
def test_invalid_lcc_parameters_are_rejected(case: int) -> None:
    """Reject invalid numerical inputs before they enter the solver.

    :param case: Invalid parameter scenario.
    :return: None.
    """
    circuit: gce.MultiCircuit = gce.MultiCircuit()
    ac: gce.Bus = circuit.add_bus(gce.Bus(name="AC", Vnom=200.0))
    dc: gce.Bus = circuit.add_bus(gce.Bus(name="DC", Vnom=500.0, is_dc=True))
    with pytest.raises(ValueError, match="LCC"):
        if case == 0:
            station: LCC = LCC(bus_from=dc, bus_to=ac, commutation_reactance=float("nan"))
        elif case == 1:
            station = LCC(bus_from=dc, bus_to=ac, transformer_ratio=float("inf"))
        elif case == 2:
            station = LCC(bus_from=dc, bus_to=ac, tap_min=1.1, tap_max=0.9)
        elif case == 3:
            station = LCC(bus_from=dc, bus_to=ac, angle_min=35.0, angle_max=20.0)
        else:
            station = LCC(bus_from=dc, bus_to=ac, control_setpoint=float("nan"))
        circuit.add_lcc(station)
        compile_numerical_circuit_at(circuit)


@pytest.mark.parametrize("batch,delete_associated", [(False, False), (False, True), (True, False), (True, True)])
def test_deleting_lcc_return_bus(batch: bool, delete_associated: bool) -> None:
    """Remove or disconnect an LCC when its return bus is deleted.

    :param batch: Use the batch bus deletion path.
    :param delete_associated: Delete connected branches rather than disconnecting them.
    :return: None.
    """
    circuit: gce.MultiCircuit = gce.MultiCircuit()
    ac: gce.Bus = circuit.add_bus(gce.Bus(name="AC", Vnom=200.0))
    dc: gce.Bus = circuit.add_bus(gce.Bus(name="DC", Vnom=500.0, is_dc=True))
    return_bus: gce.Bus = circuit.add_bus(gce.Bus(name="Return", Vnom=500.0, is_dc=True))
    station: LCC = LCC(bus_from=dc, bus_to=ac, bus_dc_n=return_bus)
    circuit.add_lcc(station)
    if batch:
        circuit.delete_buses([return_bus], delete_associated=delete_associated)
    else:
        circuit.delete_bus(return_bus, delete_associated=delete_associated)
    assert return_bus not in circuit.buses
    if delete_associated:
        assert station not in circuit.lcc_devices
    else:
        assert station in circuit.lcc_devices and station.bus_dc_n is None


def test_lcc_station_persistence(tmp_path: Path) -> None:
    """Keep LCC terminals, controls and bridge data in a native project.

    :param tmp_path: Temporary project directory.
    :return: None.
    """
    circuit = gce.MultiCircuit()
    ac = gce.Bus(name="AC", Vnom=230.0)
    dc = gce.Bus(name="DC", Vnom=500.0, is_dc=True)
    circuit.add_bus(ac)
    circuit.add_bus(dc)
    station: LCC = LCC(bus_from=dc, bus_to=ac, bridges=4, commutation_reactance=19.0,
                       transformer_ratio=0.22, transformer_tap=1.01, operating_mode=LccOperatingMode.Inverter,
                       pole=LccPole.Negative, lcc_control=LccControlType.DcVoltage, control_setpoint=-500.0,
                       dc_control_group="bipole", dc_mode_switch_voltage=400.0, dc_scheduled_voltage=500.0,
                       dc_participation=1.5, dc_margin=0.2)
    assert isinstance(station, BranchParent)
    assert not isinstance(station, gce.VSC)
    assert "control1" not in station.registered_properties and "alpha1" not in station.registered_properties
    circuit.add_lcc(station)
    project: Path = tmp_path / "lcc.veragrid"
    gce.save_file(circuit, str(project))
    restored = gce.open_file(str(project))
    assert len(restored.lcc_devices) == 1
    loaded: LCC = restored.lcc_devices[0]
    assert loaded.device_type == DeviceType.LccDevice
    assert loaded.operating_mode == LccOperatingMode.Inverter
    assert loaded.pole == LccPole.Negative
    assert loaded.lcc_control == LccControlType.DcVoltage
    assert loaded.control_setpoint == -500.0 and loaded.bridges == 4
    assert loaded.dc_control_group == "bipole" and loaded.dc_mode_switch_voltage == 400.0
    assert loaded.dc_scheduled_voltage == 500.0
    assert loaded.dc_participation == 1.5 and loaded.dc_margin == 0.2
    assert loaded.commutation_reactance == 19.0 and loaded.transformer_ratio == 0.22
    assert loaded.bus_from.name == "DC" and loaded.bus_to.name == "AC"
    objects, valid = restored.get_all_elements_dict()
    assert valid and objects[loaded.idtag] is loaded
    assert restored.get_branch_number(add_vsc=True) == 1
    assert restored.get_elements_by_type(DeviceType.LccDevice) == [loaded]
    data: ConverterData = compile_numerical_circuit_at(restored).converter_data
    assert data.lcc_mode[0] == LccOperatingMode.Inverter.idx()
    assert data.lcc_control[0] == LccControlType.DcVoltage.idx()
    assert data.lcc_bridges[0] == 4 and data.lcc_reactance[0] == 19.0
    copied: ConverterData = data.copy()
    sliced: ConverterData = data.slice(np.array([0]), np.array([0, 1]), np.array([0, 1]), None)
    assert copied.lcc_ratio[0] == sliced.lcc_ratio[0] == 0.22
    assert copied.lcc_switch_voltage[0] == sliced.lcc_switch_voltage[0] == 400.0
    assert copied.lcc_scheduled_voltage[0] == sliced.lcc_scheduled_voltage[0] == 500.0
    assert copied.lcc_participation[0] == sliced.lcc_participation[0] == 1.5
    assert copied.lcc_margin[0] == sliced.lcc_margin[0] == 0.2
    assert sliced.F[0] == data.F[0] and sliced.T[0] == data.T[0]
    compiled = compile_numerical_circuit_at(restored)
    assert compiled.nconv == 1 and compiled.converter_data.lcc_mode[0] == LccOperatingMode.Inverter.idx()
    assert compiled.converter_data.lcc_bridges[0] == 4
    restored.delete_element(loaded)
    assert restored.get_lcc_number() == 0


def test_mixed_converter_compilation() -> None:
    """Compile VSC and LCC stations together with their respective parameters.

    :return: None.
    """
    circuit = gce.MultiCircuit()
    ac = circuit.add_bus(gce.Bus(name="AC", Vnom=200.0))
    dc = circuit.add_bus(gce.Bus(name="DC", Vnom=500.0, is_dc=True))
    vsc = gce.VSC(bus_from=dc, bus_to=ac, name="VSC", alpha1=0.01, alpha2=0.02, alpha3=0.03)
    lcc = LCC(bus_from=dc, bus_to=ac, name="LCC", commutation_reactance=12.0, bridges=2)
    circuit.add_vsc(vsc)
    circuit.add_lcc(lcc)
    numerical = compile_numerical_circuit_at(circuit)
    data: ConverterData = numerical.converter_data
    assert list(data.names) == ["VSC", "LCC"]
    assert list(data.lcc_mode) == [0, 1]
    assert data.alpha1[0] == pytest.approx(0.01) and data.alpha3[0] == pytest.approx(0.03)
    assert data.lcc_reactance[1] == 12.0 and data.lcc_bridges[1] == 2
    assert data.F[0] == data.F[1] and data.T[0] == data.T[1]


def test_negative_pole_lcc_power_flow() -> None:
    """Solve an LCC link on a negative DC pole using signed network voltages.

    :return: None.
    """
    grid = gce.MultiCircuit()
    ac1 = grid.add_bus(gce.Bus(name="AC1", Vnom=200.0, is_slack=True))
    ac2 = grid.add_bus(gce.Bus(name="AC2", Vnom=200.0, is_slack=True))
    dc1 = grid.add_bus(gce.Bus(name="DC1-", Vnom=500.0, is_dc=True))
    dc2 = grid.add_bus(gce.Bus(name="DC2-", Vnom=500.0, is_dc=True))
    grid.add_dc_line(gce.DcLine(bus_from=dc1, bus_to=dc2, r=0.018))
    grid.add_lcc(LCC(bus_from=dc1, bus_to=ac1, pole=LccPole.Negative,
                     commutation_reactance=12.0, lcc_control=LccControlType.DcPower, control_setpoint=200.0))
    grid.add_lcc(LCC(bus_from=dc2, bus_to=ac2, pole=LccPole.Negative,
                     commutation_reactance=12.0, operating_mode=LccOperatingMode.Inverter,
                     lcc_control=LccControlType.DcVoltage, control_setpoint=-500.0))
    results = gce.power_flow(grid, gce.PowerFlowOptions(solver_type=SolverType.NR, control_q=False, max_iter=50,
                                                       retry_with_other_methods=False))
    assert results.converged
    assert results.voltage[2].real < -1.0
    assert results.voltage[3].real == pytest.approx(-1.0, abs=1e-7)
    assert results.St_vsc[0].real == pytest.approx(200.0, abs=1e-4)


def test_linear_opf_recycles_lcc_power_into_power_flow() -> None:
    """Dispatch through LCCs, then preserve DC voltage while applying the OPF flow.

    :return: None.
    """
    path: Path = Path(__file__).resolve().parents[3] / "Grids_and_profiles/grids/LCC examples/02_12_pulse.veragrid"
    grid = gce.open_file(str(path))
    for gen in grid.generators:
        gen.active = False
    for load in grid.loads:
        load.active = False
    grid.add_generator(grid.buses[0], gce.Generator(name="Cheap", Pmax=250.0, Pmin=0.0, Cost=1.0,
                                                   enabled_dispatch=True))
    grid.add_generator(grid.buses[3], gce.Generator(name="Expensive", Pmax=250.0, Pmin=0.0, Cost=100.0,
                                                   enabled_dispatch=True))
    grid.add_load(grid.buses[3], gce.Load(name="Demand", P=100.0, Q=0.0))
    opf = gce.OptimalPowerFlowDriver(grid=grid, options=gce.OptimalPowerFlowOptions())
    opf.run()
    assert opf.results.converged
    np.testing.assert_allclose(opf.results.vsc_Pf, [-100.0, 100.0], atol=1e-5)
    opf_lcc = opf.results.mdl(ResultTypes.LccPowerFromPositive)
    assert opf_lcc.idx_device_type == DeviceType.LccDevice
    np.testing.assert_allclose(opf_lcc.data_c[:, 0], [-100.0, 100.0], atol=1e-5)
    numerical = compile_numerical_circuit_at(grid, consider_grounded_buses=True,
                                              opf_results=opf.results)
    assert numerical.converter_data.lcc_control[0] == LccControlType.DcPower.idx()
    assert numerical.converter_data.lcc_setpoint[0] == pytest.approx(100.0)
    assert numerical.converter_data.lcc_control[1] == LccControlType.DcVoltage.idx()
    pf = gce.PowerFlowDriver(grid=grid, opf_results=opf.results,
                            options=gce.PowerFlowOptions(solver_type=SolverType.NR, control_q=False, max_iter=60))
    pf.run()
    assert pf.results.converged
    assert pf.results.St_vsc[0].real == pytest.approx(100.0, abs=1e-4)
    assert pf.results.St_vsc[0].imag > 0.0
    grid.create_profiles(steps=3, step_length=1, step_unit="h")
    opf_ts = gce.OptimalPowerFlowTimeSeriesDriver(grid=grid, options=gce.OptimalPowerFlowOptions(),
                                                 time_indices=np.array([2, 0]), scn_idx=0)
    opf_ts.results.vsc_Pf[:] = np.array([[-120.0, 120.0], [-80.0, 80.0]])
    opf_lcc_ts = opf_ts.results.mdl(ResultTypes.LccPowerFromPositive)
    assert opf_lcc_ts.cols_device_type == DeviceType.LccDevice
    np.testing.assert_allclose(opf_lcc_ts.data_c, [[-120.0, 120.0], [-80.0, 80.0]])
    later = compile_numerical_circuit_at(grid, t_idx=2, opf_results=opf_ts.results)
    earlier = compile_numerical_circuit_at(grid, t_idx=0, opf_results=opf_ts.results)
    assert later.converter_data.lcc_setpoint[0] == pytest.approx(120.0)
    assert earlier.converter_data.lcc_setpoint[0] == pytest.approx(80.0)


@pytest.mark.parametrize("filename,bridges,lcc_count,vsc_count", [
    ("01_6_pulse.veragrid", 1, 2, 0),
    ("02_12_pulse.veragrid", 2, 2, 0),
    ("03_hybrid_lcc_vsc.veragrid", 2, 1, 1),
])
def test_lcc_example_projects(filename: str, bridges: int, lcc_count: int, vsc_count: int) -> None:
    """Open the delivered examples and check their saved converter schematics.

    :param filename: Native project file name.
    :param bridges: Expected LCC bridge count.
    :param lcc_count: Expected number of LCCs.
    :param vsc_count: Expected number of VSCs.
    :return: None.
    """
    path: Path = Path(__file__).resolve().parents[3] / "Grids_and_profiles/grids/LCC examples" / filename
    circuit = gce.open_file(str(path))
    assert len(circuit.lcc_devices) == lcc_count and len(circuit.vsc_devices) == vsc_count
    assert all(station.bridges == bridges for station in circuit.lcc_devices)
    assert len(circuit.diagrams) == 1
    for converter_list in (circuit.lcc_devices, circuit.vsc_devices):
        for converter in converter_list:
            assert converter.bus_from is not None and converter.bus_to is not None and converter.bus_dc_n is not None
            assert circuit.diagrams[0].query_point(converter) is not None
    numerical = compile_numerical_circuit_at(circuit, consider_grounded_buses=True)
    assert len(numerical.converter_data) == lcc_count + vsc_count
    results = gce.power_flow(circuit, gce.PowerFlowOptions(solver_type=SolverType.NR, control_q=False,
                                                          retry_with_other_methods=False, max_iter=50))
    assert results.converged
    assert len(results.St_vsc) == lcc_count + vsc_count
    assert np.all(np.isfinite(results.mdl(ResultTypes.LccFiringAngle).data_c))
    assert np.all(np.isfinite(results.mdl(ResultTypes.LccOverlapAngle).data_c))
    assert np.all(np.isfinite(results.mdl(ResultTypes.LccExtinctionAngle).data_c))
    assert np.all(np.isfinite(results.mdl(ResultTypes.LccTransformerTap).data_c))
    lcc_table = results.mdl(ResultTypes.LccPowerTo)
    vsc_table = results.mdl(ResultTypes.VscPowerTo)
    assert lcc_table.idx_device_type == DeviceType.LccDevice
    assert vsc_table.idx_device_type == DeviceType.VscDevice
    assert list(lcc_table.index_c) == [station.name for station in circuit.lcc_devices]
    assert list(vsc_table.index_c) == [station.name for station in circuit.vsc_devices]
    circuit.create_profiles(steps=2, step_length=1, step_unit="h")
    ts_results = gce.PowerFlowTimeSeriesDriver(grid=circuit, scn_idx=0).results
    ts_results.Pf_vsc[0, :] = np.arange(lcc_count + vsc_count)
    lcc_ts = ts_results.mdl(ResultTypes.LccPowerFromPositive)
    vsc_ts = ts_results.mdl(ResultTypes.VscPowerFromPositive)
    assert lcc_ts.cols_device_type == DeviceType.LccDevice
    assert vsc_ts.cols_device_type == DeviceType.VscDevice
    assert list(lcc_ts.cols_c) == [station.name for station in circuit.lcc_devices]
    assert list(vsc_ts.cols_c) == [station.name for station in circuit.vsc_devices]
    np.testing.assert_array_equal(lcc_ts.data_c[0, :], np.arange(vsc_count, vsc_count + lcc_count))
    opf_results = gce.OptimalPowerFlowDriver(grid=circuit).results
    opf_results.vsc_Pf[:] = np.arange(lcc_count + vsc_count)
    opf_lcc = opf_results.mdl(ResultTypes.LccPowerFromPositive)
    opf_vsc = opf_results.mdl(ResultTypes.VscPowerFromPositive)
    assert list(opf_lcc.index_c) == [station.name for station in circuit.lcc_devices]
    assert list(opf_vsc.index_c) == [station.name for station in circuit.vsc_devices]
    np.testing.assert_array_equal(opf_lcc.data_c[:, 0], np.arange(vsc_count, vsc_count + lcc_count))
    opf_ts = gce.OptimalPowerFlowTimeSeriesDriver(grid=circuit, scn_idx=0).results
    opf_ts.vsc_Pf[0, :] = np.arange(lcc_count + vsc_count)
    opf_lcc_ts = opf_ts.mdl(ResultTypes.LccPowerFromPositive)
    opf_vsc_ts = opf_ts.mdl(ResultTypes.VscPowerFromPositive)
    assert list(opf_lcc_ts.cols_c) == [station.name for station in circuit.lcc_devices]
    assert list(opf_vsc_ts.cols_c) == [station.name for station in circuit.vsc_devices]
    np.testing.assert_array_equal(opf_lcc_ts.data_c[0, :], np.arange(vsc_count, vsc_count + lcc_count))
    rectifier_index: int = vsc_count
    expected_power: float = 40.0 if bridges == 1 else 200.0
    assert results.St_vsc[rectifier_index].real == pytest.approx(expected_power, abs=1e-4)


def test_hybrid_power_flow_time_series_results() -> None:
    """Solve a hybrid time series and keep its converter result columns distinct.

    :return: None.
    """
    path: Path = Path(__file__).resolve().parents[3] / "Grids_and_profiles/grids/LCC examples/03_hybrid_lcc_vsc.veragrid"
    circuit: gce.MultiCircuit = gce.open_file(str(path))
    circuit.create_profiles(steps=1, step_length=1, step_unit="h")
    driver = gce.PowerFlowTimeSeriesDriver(grid=circuit, scn_idx=0,
                                          options=gce.PowerFlowOptions(solver_type=SolverType.NR,
                                                                       control_q=False, max_iter=50))
    driver.run()
    assert driver.results.converged_values[0]
    assert np.isfinite(driver.results.mdl(ResultTypes.LccFiringAngle).data_c[0, 0])
    assert np.isfinite(driver.results.mdl(ResultTypes.LccTransformerTap).data_c[0, 0])
    lcc_table = driver.results.mdl(ResultTypes.LccPowerTo)
    vsc_table = driver.results.mdl(ResultTypes.VscPowerTo)
    assert list(lcc_table.cols_c) == [circuit.lcc_devices[0].name]
    assert list(vsc_table.cols_c) == [circuit.vsc_devices[0].name]
    assert np.isfinite(lcc_table.data_c[0, 0]) and abs(lcc_table.data_c[0, 0]) > 1.0


def two_station_residual(state: np.ndarray) -> np.ndarray:
    """Couple two bridges through a resistive line and an extinction-angle control.

    :param state: Rectifier and inverter DC voltages, current, inverter firing
        angle, overlap angles, and absorbed reactive powers.
    :return: Coupled bridge, line and control residuals.
    """
    rectifier: np.ndarray = bridge_reference(200.0, state[0], state[2], np.deg2rad(20.0),
                                                state[4], state[6], 12.0, 2)
    inverter: np.ndarray = bridge_reference(200.0, -state[1], state[2], state[3],
                                               state[5], state[7], 12.0, 2)
    result: np.ndarray = np.empty(8)
    result[:3] = rectifier
    result[3:6] = inverter
    result[6] = state[0] - state[1] - 45.0 * state[2]
    result[7] = np.pi - state[3] - state[5] - np.deg2rad(25.0)
    return result


def test_two_station_dc_link() -> None:
    """Solve coupled LCC stations, including line loss and inverter extinction angle.

    :return: None.
    """
    initial: np.ndarray = np.array([500.0, 470.0, 0.7, 2.65, 0.15, 0.15, 150.0, 200.0])
    solution = root(two_station_residual, initial)
    assert solution.success
    np.testing.assert_allclose(two_station_residual(solution.x), 0.0, atol=1e-8)
    assert solution.x[2] > 0.0
    assert solution.x[0] > solution.x[1] > 0.0
    assert solution.x[6] > 0.0 and solution.x[7] > 0.0
    assert solution.x[0] * solution.x[2] - solution.x[1] * solution.x[2] == pytest.approx(
        45.0 * solution.x[2] ** 2)
    data: ConverterData = ConverterData(nelm=2, nbus=4)
    data.F[:] = np.array([0, 1])
    data.T[:] = np.array([2, 3])
    data.F_dcn[:] = -1
    data.lcc_mode[:] = np.array([1, -1])
    data.lcc_control[:] = np.array([LccControlType.FiringAngle.idx(), LccControlType.ExtinctionAngle.idx()])
    data.lcc_setpoint[:] = np.array([20.0, 25.0])
    data.lcc_bridges[:] = 2.0
    data.lcc_reactance[:] = 12.0
    data.lcc_ratio[:] = 1.0
    buses: BusData = BusData(nbus=4)
    buses.Vnom[:] = np.array([500.0, 500.0, 200.0, 200.0])
    vm: np.ndarray = np.array([solution.x[0] / 500.0, solution.x[1] / 500.0, 1.0, 1.0])
    current: np.ndarray = np.array([-solution.x[2] * 5.0, solution.x[2] * 5.0])
    reactive: np.ndarray = np.array([solution.x[6] / 100.0, solution.x[7] / 100.0])
    lcc_args: tuple = (np.array([0, 1]), data.F, data.F_dcn, data.T, buses.Vnom, data.lcc_mode, data.lcc_pole,
                       data.lcc_control, data.lcc_setpoint, data.lcc_ratio, data.lcc_tap, data.lcc_reactance,
                       data.lcc_resistance, data.lcc_bridges, 100.0)
    codes: tuple = (LccControlType.DcVoltage.idx(), LccControlType.DcCurrent.idx(), LccControlType.DcPower.idx(),
                    LccControlType.FiringAngle.idx(), LccControlType.ExtinctionAngle.idx())
    margin_args: tuple = (np.full(2, -1), data.lcc_control.copy(), data.lcc_setpoint.copy(), data.lcc_margin)
    residual: np.ndarray = calculate_lcc_residuals(*lcc_args, vm, np.zeros(4),
                                                   current, reactive, np.array([np.deg2rad(20.0), solution.x[3]]),
                                                   np.array([solution.x[4], solution.x[5]]), *margin_args, *codes)
    np.testing.assert_allclose(residual, 0.0, atol=1e-8)
    alpha: np.ndarray = np.array([np.deg2rad(20.0), solution.x[3]])
    overlap: np.ndarray = np.array([solution.x[4], solution.x[5]])
    analytic = calculate_lcc_jacobian(np.array([0, 1]), data.F, data.F_dcn, data.T, buses.Vnom, data.lcc_mode,
                                      data.lcc_pole, data.lcc_control, data.lcc_ratio, data.lcc_tap,
                                      data.lcc_reactance, data.lcc_resistance, data.lcc_bridges,
                                      100.0, vm, np.zeros(4), current,
                                      alpha, overlap, np.array([0, 1, 2, 3]), np.array([4, 5]),
                                      np.array([6, 7]), 8, margin_args[0], margin_args[1], *codes)
    state: np.ndarray = np.concatenate((vm, current, reactive, alpha, overlap))
    numerical: np.ndarray = np.empty((8, 12))
    for column in range(len(state)):
        upper: np.ndarray = state.copy()
        lower: np.ndarray = state.copy()
        upper[column] += 1e-6
        lower[column] -= 1e-6
        upper_f: np.ndarray = calculate_lcc_residuals(*lcc_args, upper[:4], np.zeros(4),
                                                       upper[4:6], upper[6:8], upper[8:10], upper[10:12], *margin_args, *codes)
        lower_f: np.ndarray = calculate_lcc_residuals(*lcc_args, lower[:4], np.zeros(4),
                                                       lower[4:6], lower[6:8], lower[8:10], lower[10:12], *margin_args, *codes)
        numerical[:, column] = (upper_f - lower_f) / 2e-6
    np.testing.assert_allclose(csc_todense(analytic), numerical, rtol=1e-6, atol=1e-7)
    data.lcc_pole[0] = -1
    negative_angles: np.ndarray = np.array([np.pi, 0.0, 0.0, 0.0])
    negative_current: np.ndarray = np.array([-current[0], current[1]])
    negative_residual: np.ndarray = calculate_lcc_residuals(
        *lcc_args, vm, negative_angles, negative_current, reactive, alpha, overlap, *margin_args, *codes)
    np.testing.assert_allclose(negative_residual, 0.0, atol=1e-8)


@pytest.mark.parametrize(
    "control",
    [
        LccControlType.DcVoltage,
        LccControlType.DcCurrent,
        LccControlType.DcPower,
        LccControlType.FiringAngle,
        LccControlType.ExtinctionAngle,
    ],
)
@pytest.mark.parametrize("pole", [1, -1])
@pytest.mark.parametrize("mode", [1, -1])
def test_lcc_return_bus_csc_jacobian(control: LccControlType, pole: int, mode: int) -> None:
    """Check the actual formulation Jacobian with an explicit DC return terminal.

    :param control: DC voltage or power control.
    :param pole: Active DC pole sign.
    :param mode: Rectifier or inverter operating sign.
    :return: None.
    """
    data: ConverterData = ConverterData(nelm=1, nbus=3)
    data.F[:], data.F_dcn[:], data.T[:] = 1, 2, 0
    data.lcc_mode[:], data.lcc_pole[:], data.lcc_control[:] = mode, pole, control.idx()
    data.lcc_bridges[:], data.lcc_reactance[:], data.lcc_resistance[:] = 2.0, 12.0, 1.0
    data.lcc_ratio[:] = 1.0
    base: np.ndarray = np.array([200.0, 500.0, 500.0])
    va: np.ndarray = np.array([0.0, 0.0 if pole > 0 else np.pi, np.pi if pole > 0 else 0.0])
    state: np.ndarray = np.array([1.02, 1.1, 0.2, -mode * pole * 4.0, 1.0, 1.0, 0.15])
    sources: np.ndarray = np.array([-1])
    original: np.ndarray = data.lcc_control.copy()
    codes: tuple = (LccControlType.DcVoltage.idx(), LccControlType.DcCurrent.idx(), LccControlType.DcPower.idx(),
                    LccControlType.FiringAngle.idx(), LccControlType.ExtinctionAngle.idx())
    args: tuple = (np.array([0]), data.F, data.F_dcn, data.T, base, data.lcc_mode, data.lcc_pole,
                   data.lcc_control, data.lcc_setpoint, data.lcc_ratio, data.lcc_tap, data.lcc_reactance,
                   data.lcc_resistance, data.lcc_bridges, 100.0)
    analytic: np.ndarray = csc_todense(calculate_lcc_jacobian(
        np.array([0]), data.F, data.F_dcn, data.T, base, data.lcc_mode, data.lcc_pole, data.lcc_control,
        data.lcc_ratio, data.lcc_tap, data.lcc_reactance, data.lcc_resistance, data.lcc_bridges,
        100.0, state[:3], va, state[3:4], state[5:6], state[6:7], np.arange(3), np.array([3]),
        np.array([4]), 5, sources, original, *codes))
    numerical: np.ndarray = np.empty((4, len(state)))
    for column in range(len(state)):
        upper: np.ndarray = state.copy()
        lower: np.ndarray = state.copy()
        upper[column] += 1e-6
        lower[column] -= 1e-6
        upper_f: np.ndarray = calculate_lcc_residuals(*args, upper[:3], va, upper[3:4], upper[4:5],
                                                       upper[5:6], upper[6:7], sources, original,
                                                       data.lcc_setpoint, data.lcc_margin, *codes)
        lower_f: np.ndarray = calculate_lcc_residuals(*args, lower[:3], va, lower[3:4], lower[4:5],
                                                       lower[5:6], lower[6:7], sources, original,
                                                       data.lcc_setpoint, data.lcc_margin, *codes)
        numerical[:, column] = (upper_f - lower_f) / 2e-6
    np.testing.assert_allclose(analytic, numerical, rtol=1e-6, atol=1e-7)


def test_unified_lcc_jacobian() -> None:
    """Compare the full multipole CSC Jacobian with its nonlinear residual.

    :return: None.
    """
    grid = gce.MultiCircuit()
    ac1 = grid.add_bus(gce.Bus(name="AC1", Vnom=200.0, is_slack=True))
    ac2 = grid.add_bus(gce.Bus(name="AC2", Vnom=200.0, is_slack=True))
    dc1 = grid.add_bus(gce.Bus(name="DC1", Vnom=500.0, is_dc=True))
    dc2 = grid.add_bus(gce.Bus(name="DC2", Vnom=500.0, is_dc=True))
    grid.add_dc_line(gce.DcLine(bus_from=dc1, bus_to=dc2, r=0.018))
    grid.add_lcc(LCC(bus_from=dc1, bus_to=ac1, commutation_reactance=12.0,
                         commutation_resistance=2.0, lcc_control=LccControlType.DcPower,
                         control_setpoint=200.0))
    grid.add_lcc(LCC(bus_from=dc2, bus_to=ac2, commutation_reactance=12.0,
                         commutation_resistance=1.0, operating_mode=LccOperatingMode.Inverter,
                         lcc_control=LccControlType.DcVoltage, control_setpoint=500.0))
    nc = compile_numerical_circuit_at(grid)
    nc.bus_data.is_vm_controlled[nc.bus_data.is_dc.astype(bool)] = False
    nc.bus_data.Vbus[:] = 1.0 + 0.0j
    maximum, minimum = nc.get_reactive_power_limits()
    problem: PfAcDcWithNegativePoles = PfAcDcWithNegativePoles(
        V0=nc.bus_data.Vbus.copy(), S0=nc.get_power_injections_pu(), I0=nc.get_current_injections_pu(),
        Y0=-nc.get_admittance_injections_pu(), Qmin=minimum, Qmax=maximum, nc=nc,
        options=gce.PowerFlowOptions(control_q=False), logger=gce.Logger())
    problem.Ifp_vsc[:] = np.array([-3.0, 3.0])
    problem.Pt_vsc[:] = np.array([3.0, -3.0])
    problem.Qt_vsc[:] = np.array([1.0, 1.0])
    point: np.ndarray = problem.var2x()
    problem.update(point)
    analytic: np.ndarray = mat_to_scipy(problem.Jacobian(autodiff=False)).toarray()
    numerical: np.ndarray = mat_to_scipy(problem.Jacobian(autodiff=True)).toarray()
    assert analytic.shape == numerical.shape and analytic.shape[0] == analytic.shape[1]
    np.testing.assert_allclose(analytic, numerical, atol=2e-5, rtol=1e-5)
    solution = newton_raphson_fx(problem, tol=1e-8, max_iter=50)
    assert solution.converged
    assert problem.Vm[nc.converter_data.F[1]] == pytest.approx(1.0, abs=1e-8)
    assert abs(problem.Ifp_vsc[0] * problem.Vm[nc.converter_data.F[0]]) == pytest.approx(2.0, abs=1e-8)
    nc.converter_data.lcc_control[0] = LccControlType.FiringAngle.idx()
    nc.converter_data.lcc_setpoint[0] = 2.0
    limited = newton_raphson_fx(problem, tol=1e-8, max_iter=50)
    assert limited.converged
    assert nc.converter_data.lcc_setpoint[0] == pytest.approx(5.0)
    assert np.rad2deg(problem.lcc_alpha[0]) == pytest.approx(5.0, abs=1e-5)
    nc.converter_data.lcc_control_group[0] = 0
    nc.converter_data.lcc_control[0] = LccControlType.DcPower.idx()
    nc.converter_data.lcc_setpoint[0] = 200.0
    nc.converter_data.lcc_angle_min[0] = np.deg2rad(30.0)
    problem.lcc_tap_locked[0] = True
    newton_raphson_fx(problem, tol=1e-8, max_iter=50)
    assert "LCC control released at angle limit" in str(problem.logger)


@pytest.mark.parametrize("pole", [LccPole.Positive, LccPole.Negative])
def test_lcc_meshed_three_terminal_network(pole: LccPole) -> None:
    """Solve a meshed three-terminal DC network and check its full CSC Jacobian.

    :param pole: DC pole polarity.
    :return: None.
    """
    grid: gce.MultiCircuit = gce.MultiCircuit()
    ac: list[gce.Bus] = [grid.add_bus(gce.Bus(name=f"AC {index}", Vnom=200.0, is_slack=True))
                         for index in range(3)]
    dc: list[gce.Bus] = [grid.add_bus(gce.Bus(name=f"DC {index}", Vnom=500.0, is_dc=True,
                                              Va0=np.pi if pole == LccPole.Negative else 0.0))
                         for index in range(3)]
    for first, second, resistance in ((0, 1, 0.01), (1, 2, 0.02), (0, 2, 0.03)):
        grid.add_dc_line(gce.DcLine(bus_from=dc[first], bus_to=dc[second], r=resistance))
    for index, power in ((0, 100.0), (1, 50.0)):
        grid.add_lcc(LCC(bus_from=dc[index], bus_to=ac[index], pole=pole, bridges=2,
                         commutation_reactance=12.0, dc_control_group="mesh", dc_scheduled_voltage=500.0,
                         lcc_control=LccControlType.DcPower, control_setpoint=power))
    grid.add_lcc(LCC(bus_from=dc[2], bus_to=ac[2], pole=pole, bridges=2, commutation_reactance=12.0,
                     dc_control_group="mesh", dc_scheduled_voltage=500.0, operating_mode=LccOperatingMode.Inverter,
                     lcc_control=LccControlType.DcVoltage,
                     control_setpoint=-500.0 if pole == LccPole.Negative else 500.0))
    nc = compile_numerical_circuit_at(grid, use_stored_guess=True)
    maximum, minimum = nc.get_reactive_power_limits()
    problem: PfAcDcWithNegativePoles = PfAcDcWithNegativePoles(
        V0=nc.bus_data.Vbus.copy(), S0=nc.get_power_injections_pu(), I0=nc.get_current_injections_pu(),
        Y0=-nc.get_admittance_injections_pu(), Qmin=minimum, Qmax=maximum, nc=nc,
        options=gce.PowerFlowOptions(use_stored_guess=True, control_q=False), logger=Logger())
    solution = newton_raphson_fx(problem, tol=1e-8, max_iter=100)
    assert solution.converged
    analytic: np.ndarray = mat_to_scipy(problem.Jacobian(autodiff=False)).toarray()
    numerical: np.ndarray = mat_to_scipy(problem.Jacobian(autodiff=True)).toarray()
    np.testing.assert_allclose(analytic, numerical, atol=2e-5, rtol=1e-5)
    voltage: np.ndarray = problem.V.real[nc.converter_data.F]
    powers: np.ndarray = voltage * problem.Ifp_vsc * nc.Sbase
    loss: float = nc.Sbase * ((voltage[0] - voltage[1]) ** 2 / 0.01
                              + (voltage[1] - voltage[2]) ** 2 / 0.02
                              + (voltage[0] - voltage[2]) ** 2 / 0.03)
    assert powers[0] == pytest.approx(-100.0, abs=1e-4)
    assert powers[1] == pytest.approx(-50.0, abs=1e-4)
    assert np.sum(powers) + loss == pytest.approx(0.0, abs=1e-5)
    problem.lcc_margin_source[2] = 0
    for control in (LccControlType.DcCurrent, LccControlType.DcPower):
        problem.lcc_original_control[0] = control.idx()
        analytic = mat_to_scipy(problem.Jacobian(autodiff=False)).toarray()
        numerical = mat_to_scipy(problem.Jacobian(autodiff=True)).toarray()
        np.testing.assert_allclose(analytic, numerical, atol=2e-5, rtol=1e-5)


@pytest.mark.parametrize("pole", [LccPole.Positive, LccPole.Negative])
@pytest.mark.parametrize("control", [LccControlType.DcCurrent, LccControlType.DcPower])
def test_lcc_meshed_rectifier_margin_exchange(pole: LccPole, control: LccControlType) -> None:
    """Enforce a remote rectifier margin through the meshed DC network.

    :param pole: DC pole polarity.
    :param control: Rectifier power or current control.
    :return: None.
    """
    grid: gce.MultiCircuit = gce.MultiCircuit()
    ac: list[gce.Bus] = [grid.add_bus(gce.Bus(name=f"AC {index}", Vnom=200.0, is_slack=True,
                                              Vm0=0.99 if index == 0 else 1.0)) for index in range(3)]
    dc: list[gce.Bus] = [grid.add_bus(gce.Bus(name=f"DC {index}", Vnom=500.0, is_dc=True,
                                              Va0=np.pi if pole == LccPole.Negative else 0.0))
                         for index in range(3)]
    for first, second, resistance in ((0, 1, 0.01), (1, 2, 0.02), (0, 2, 0.03)):
        grid.add_dc_line(gce.DcLine(bus_from=dc[first], bus_to=dc[second], r=resistance))
    for index, order in ((0, 0.4), (1, 0.1)):
        grid.add_lcc(LCC(bus_from=dc[index], bus_to=ac[index], pole=pole, bridges=2,
                         commutation_reactance=12.0, tap_min=1.0, tap_max=1.0, angle_min=13.0, angle_max=30.0,
                         dc_control_group="mesh", dc_scheduled_voltage=500.0, dc_margin=0.2,
                         dc_participation=0.0, lcc_control=control,
                         control_setpoint=order if control == LccControlType.DcCurrent else order * 500.0))
    grid.add_lcc(LCC(bus_from=dc[2], bus_to=ac[2], pole=pole, bridges=2, commutation_reactance=12.0,
                     dc_control_group="mesh", dc_scheduled_voltage=500.0, operating_mode=LccOperatingMode.Inverter,
                     lcc_control=LccControlType.DcVoltage,
                     control_setpoint=-500.0 if pole == LccPole.Negative else 500.0))
    nc = compile_numerical_circuit_at(grid, use_stored_guess=True)
    maximum, minimum = nc.get_reactive_power_limits()
    problem: PfAcDcWithNegativePoles = PfAcDcWithNegativePoles(
        V0=nc.bus_data.Vbus.copy(), S0=nc.get_power_injections_pu(), I0=nc.get_current_injections_pu(),
        Y0=-nc.get_admittance_injections_pu(), Qmin=minimum, Qmax=maximum, nc=nc,
        options=gce.PowerFlowOptions(use_stored_guess=True, control_q=False), logger=Logger())
    solution = newton_raphson_fx(problem, tol=1e-8, max_iter=100)
    assert solution.converged, (solution.norm_f, str(problem.logger), problem.lcc_margin_source,
                                nc.converter_data.lcc_control, problem.Ifp_vsc, problem.Vm)
    assert problem.lcc_margin_source[2] == 0, (str(problem.logger), nc.converter_data.lcc_control,
                                               problem.Ifp_vsc, problem.Vm, problem.lcc_alpha)
    current: float = -pole.idx() * problem.Ifp_vsc[0] * nc.Sbase / 500.0
    if control == LccControlType.DcCurrent:
        assert current == pytest.approx(0.32, abs=1e-6)
    else:
        assert abs(problem.V.real[nc.converter_data.F[0]]) * 500.0 * current == pytest.approx(160.0, abs=1e-4)
    analytic: np.ndarray = mat_to_scipy(problem.Jacobian(autodiff=False)).toarray()
    numerical: np.ndarray = mat_to_scipy(problem.Jacobian(autodiff=True)).toarray()
    np.testing.assert_allclose(analytic, numerical, atol=2e-5, rtol=1e-5)
    nc.converter_data.lcc_angle_min[2] = np.pi / 2.0
    problem.lcc_tap_locked[2] = True
    problem.update(problem.var2x(), update_controls=True)
    assert problem.lcc_margin_source[2] == -1
    assert nc.converter_data.lcc_control[2] == LccControlType.ExtinctionAngle.idx()


@pytest.mark.parametrize("firing_angle", [np.deg2rad(18.0), np.deg2rad(145.0)])
@pytest.mark.parametrize("resistance", [0.0, 2.0])
@pytest.mark.parametrize("bridges", [1, 2])
def test_lcc_bridge_operating_point_and_derivatives(firing_angle: float, resistance: float, bridges: int) -> None:
    """Solve rectifier and inverter bridge points and check the analytic Jacobian.

    :param firing_angle: Bridge firing angle in radians.
    :param resistance: Per-bridge commutation resistance, ohm.
    :param bridges: One six-pulse bridge or two for twelve-pulse operation.
    :return: None.
    """
    voltage_ac: float = 200.0
    current_dc: float = 0.8
    reactance: float = 12.0
    overlap: float = np.arccos(np.cos(firing_angle) - np.sqrt(2.0) * reactance * current_dc / voltage_ac) - firing_angle
    voltage_dc: float = bridges * (3.0 * np.sqrt(2.0) / np.pi * voltage_ac * np.cos(firing_angle)
                                   - (3.0 / np.pi * reactance + 2.0 * resistance) * current_dc)
    reactive: float = (3.0 * bridges * voltage_ac ** 2 / (4.0 * np.pi * reactance)
                       * (2.0 * overlap + np.sin(2.0 * firing_angle) - np.sin(2.0 * (firing_angle + overlap))))
    assert reactive > 0.0
    assert (voltage_dc > 0.0) == (firing_angle < np.pi / 2.0)
    np.testing.assert_allclose(bridge_reference(voltage_ac, voltage_dc, current_dc, firing_angle,
                                                   overlap, reactive, reactance, bridges, resistance), 0.0, atol=1e-12)
    direction: int = 1 if voltage_dc > 0.0 else -1
    data: ConverterData = ConverterData(nelm=1, nbus=2)
    data.F[:], data.T[:], data.F_dcn[:] = 1, 0, -1
    data.lcc_mode[:], data.lcc_pole[:] = direction, 1
    data.lcc_control[:], data.lcc_setpoint[:] = LccControlType.FiringAngle.idx(), np.rad2deg(firing_angle)
    data.lcc_bridges[:], data.lcc_reactance[:], data.lcc_resistance[:] = bridges, reactance, resistance
    data.lcc_ratio[:] = 1.0
    base: np.ndarray = np.array([200.0, 500.0])
    va: np.ndarray = np.zeros(2)
    values: np.ndarray = np.array([1.0, abs(voltage_dc) / 500.0, -direction * current_dc * 5.0,
                                    reactive / 100.0, firing_angle, overlap])
    sources: np.ndarray = np.array([-1])
    original: np.ndarray = data.lcc_control.copy()
    codes: tuple = (LccControlType.DcVoltage.idx(), LccControlType.DcCurrent.idx(), LccControlType.DcPower.idx(),
                    LccControlType.FiringAngle.idx(), LccControlType.ExtinctionAngle.idx())
    args: tuple = (np.array([0]), data.F, data.F_dcn, data.T, base, data.lcc_mode, data.lcc_pole,
                   data.lcc_control, data.lcc_setpoint, data.lcc_ratio, data.lcc_tap, data.lcc_reactance,
                   data.lcc_resistance, data.lcc_bridges, 100.0)
    residual: np.ndarray = calculate_lcc_residuals(*args, values[:2], va, values[2:3], values[3:4],
                                                   values[4:5], values[5:6], sources, original,
                                                   data.lcc_setpoint, data.lcc_margin, *codes)
    np.testing.assert_allclose(residual, 0.0, atol=1e-12)
    analytic: np.ndarray = csc_todense(calculate_lcc_jacobian(
        np.array([0]), data.F, data.F_dcn, data.T, base, data.lcc_mode, data.lcc_pole, data.lcc_control,
        data.lcc_ratio, data.lcc_tap, data.lcc_reactance, data.lcc_resistance, data.lcc_bridges,
        100.0, values[:2], va, values[2:3], values[4:5], values[5:6], np.arange(2), np.array([2]),
        np.array([3]), 4, sources, original, *codes))
    numerical: np.ndarray = np.empty((4, len(values)))
    for index in range(len(values)):
        step: float = 1e-6
        upper: np.ndarray = values.copy()
        lower: np.ndarray = values.copy()
        upper[index] += step
        lower[index] -= step
        upper_f: np.ndarray = calculate_lcc_residuals(*args, upper[:2], va, upper[2:3], upper[3:4],
                                                       upper[4:5], upper[5:6], sources, original,
                                                       data.lcc_setpoint, data.lcc_margin, *codes)
        lower_f: np.ndarray = calculate_lcc_residuals(*args, lower[:2], va, lower[2:3], lower[3:4],
                                                       lower[4:5], lower[5:6], sources, original,
                                                       data.lcc_setpoint, data.lcc_margin, *codes)
        numerical[:, index] = (upper_f - lower_f) / (2.0 * step)
    np.testing.assert_allclose(analytic, numerical, rtol=1e-7, atol=1e-7)

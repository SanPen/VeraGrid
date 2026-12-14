# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from typing import Tuple, List, Callable, Dict
import numba as nb
from math import fsum
import numpy as np
from scipy.sparse import lil_matrix, csc_matrix, vstack, diags, bmat
from scipy.sparse.linalg import splu, SuperLU, spsolve
from VeraGridEngine.DataStructures.numerical_circuit import NumericalCircuit
from VeraGridEngine.Simulations.PowerFlow.power_flow_results import NumericPowerFlowResults
from VeraGridEngine.Simulations.PowerFlow.power_flow_options import PowerFlowOptions
from VeraGridEngine.Simulations.Derivatives.ac_jacobian import make_lookup
from VeraGridEngine.Simulations.PowerFlow.NumericalMethods.common_functions import (
    compute_fx_error, power_flow_post_process_nonlinear_3ph, floating_star_currents, floating_star_powers,
    asynchronous_gen_currents, asynchronous_impedance, active_power_mismatch, solve_slip
)
from VeraGridEngine.Simulations.PowerFlow.NumericalMethods.discrete_controls import (
    compute_slack_distribution, switch_lcc_power_orders, redistribute_lcc_orders,
    select_lcc_margin_source, select_shared_bus_lcc_margin)
from VeraGridEngine.Simulations.PowerFlow.Formulations.pf_formulation_template import PfFormulationTemplate
from VeraGridEngine.Simulations.PowerFlow.NumericalMethods.common_functions import (compute_current,
                                                                                    compute_power,
                                                                                    compute_fx,
                                                                                    polar_to_rect,
                                                                                    fortescue_012_to_abc)
from VeraGridEngine.Topology.simulation_indices import compile_types
from VeraGridEngine.basic_structures import Vec, IntVec, CxVec, CxMat, BoolVec, Logger
from VeraGridEngine.Utils.Sparse.csc2 import CscTuple, csc_empty, csc_resize, scipy_to_mat, mat_to_scipy
from VeraGridEngine.enumerations import (BusMode, WindingType, GeneratorType, GeneratorControlMode,
                                         ShuntConnectionType, LccControlType, ConverterControlType, SolverType)
from VeraGridEngine.Simulations.PowerFlow.NumericalMethods.newton_raphson_fx import newton_raphson_fx
from VeraGridEngine.Simulations.PowerFlow.NumericalMethods.levenberg_marquadt_fx import levenberg_marquardt_fx
from VeraGridEngine.Simulations.PowerFlow.NumericalMethods.powell_fx import powell_fx
from VeraGridEngine.Simulations.PowerFlow3ph.Formulations.positive_sequence_control import PositiveSequenceControl
from VeraGridEngine.Simulations.PowerFlow3ph.Formulations.common_mode_control import CommonModeControl


def converter_positive_sequence_currents(phase_voltage: CxMat, power: CxVec) -> CxMat:
    """Compute balanced converter phase-current injections on the system base.

    ``power`` is total three-phase complex injection in system per unit, and
    ``phase_voltage`` contains phase-to-neutral voltage phasors in per unit.
    The returned phase currents use the corresponding per-phase current base.

    :param phase_voltage: Converter terminal voltages, shape (n, 3).
    :param power: Total converter complex power injections, shape (n,).
    :return: Positive-sequence phase current injections, shape (n, 3).
    :raises ValueError: If array shapes disagree or positive-sequence voltage is zero.
    """
    if phase_voltage.ndim != 2 or phase_voltage.shape[1] != 3 or power.shape != (phase_voltage.shape[0],):
        raise ValueError("Converter voltages must have shape (n, 3) and powers shape (n,)")
    else:
        pass

    # The existing three-phase formulation uses this ABC phase rotation.
    rotation: CxVec = np.exp(-2j * np.pi / 3.0 * np.arange(3))
    voltage_positive: CxVec = phase_voltage @ rotation.conj() / 3.0
    if np.any(~np.isfinite(voltage_positive)) or np.any(np.abs(voltage_positive) == 0.0):
        raise ValueError("Converter positive-sequence voltage must be finite and nonzero")
    else:
        pass
    if np.any(~np.isfinite(power)):
        raise ValueError("Converter power must be finite")
    else:
        pass

    # Total three-phase system-base power equals U1 * conjugate(I1).
    current_positive: CxVec = np.conj(power / voltage_positive)
    return current_positive[:, None] * rotation[None, :]


def converter_positive_sequence_current_derivative(
        phase_voltage: CxMat, power: CxVec, voltage_change: CxMat, power_change: CxVec) -> CxMat:
    """Evaluate the directional derivative of converter phase currents.

    :param phase_voltage: Terminal phase voltages, shape (n, 3).
    :param power: Total complex power injections, shape (n,).
    :param voltage_change: Perturbations in phase voltage, shape (n, 3).
    :param power_change: Perturbations in total power, shape (n,).
    :return: Phase current directional derivatives, shape (n, 3).
    :raises ValueError: If voltage, power or perturbations are invalid.
    """
    # Share input and singular-voltage validation with the current evaluator.
    converter_positive_sequence_currents(phase_voltage, power)
    if voltage_change.shape != phase_voltage.shape or power_change.shape != power.shape:
        raise ValueError("Converter perturbation shapes must match voltage and power")
    else:
        pass
    if np.any(~np.isfinite(voltage_change)) or np.any(~np.isfinite(power_change)):
        raise ValueError("Converter perturbations must be finite")
    else:
        pass
    rotation: CxVec = np.exp(-2j * np.pi / 3.0 * np.arange(3))
    voltage_positive: CxVec = phase_voltage @ rotation.conj() / 3.0
    change_positive: CxVec = voltage_change @ rotation.conj() / 3.0
    current_change: CxVec = np.conj(power_change / voltage_positive
                                    - power * change_positive / voltage_positive ** 2)
    return current_change[:, None] * rotation[None, :]


def add_converter_phase_currents(currents: CxVec, bus_lookup: IntVec, bus_indices: IntVec,
                                 voltage: CxVec, power: CxVec) -> None:
    """Accumulate positive-sequence injections at converter AC terminals.

    Multiple converters may share a bus; indexed accumulation preserves every
    contribution. A common neutral voltage cancels in the sequence projection.

    :param currents: Retained conductor current vector, modified in place.
    :param bus_lookup: Full NABC conductor to retained-conductor mapping.
    :param bus_indices: AC bus index for each active converter.
    :param voltage: Retained conductor voltages in per unit.
    :param power: Total converter complex power injections in system per unit.
    :return: None.
    :raises ValueError: If converter buses lack any AC phase or indices are invalid.
    """
    if bus_indices.ndim != 1 or power.shape != bus_indices.shape:
        raise ValueError("Converter bus and power arrays must have matching shapes")
    else:
        pass
    if np.any(bus_indices < 0) or np.any(4 * bus_indices + 3 >= len(bus_lookup)):
        raise ValueError("Converter AC bus index is out of range")
    else:
        pass
    phases: np.ndarray = bus_lookup[4 * bus_indices[:, None] + np.arange(1, 4)]
    if np.any(phases < 0) or np.any(phases >= len(voltage)) or len(currents) != len(voltage):
        raise ValueError("Converter AC terminals require three retained phases")
    else:
        pass
    phase_currents: CxMat = converter_positive_sequence_currents(voltage[phases], power)
    np.add.at(currents, phases.ravel(), phase_currents.ravel())


def vsc_power_balance(voltage_ac: Vec, voltage_positive: Vec, voltage_return: Vec,
                      current_dc: Vec, active_power: Vec, reactive_power: Vec,
                      loss_constant: Vec, loss_linear: Vec, loss_quadratic: Vec) -> Tuple[Vec, np.ndarray]:
    """Evaluate VSC loss balance and its local analytical derivatives.

    This is the same sign convention as the balanced AC/DC formulation:
    AC terminal power and positive-pole DC current are positive entering the
    converter, and the residual is loss minus total terminal power. Voltages,
    powers, current and loss coefficients use the system per-unit base.

    :param voltage_ac: Positive-sequence AC voltage magnitude.
    :param voltage_positive: Signed positive DC terminal voltage.
    :param voltage_return: Signed return voltage, or zero for an implicit return.
    :param current_dc: Positive-pole current leaving the DC bus.
    :param active_power: Active power entering the converter at its AC terminal.
    :param reactive_power: Reactive power entering the converter at its AC terminal.
    :param loss_constant: Constant loss coefficient.
    :param loss_linear: Linear current loss coefficient.
    :param loss_quadratic: Quadratic current loss coefficient.
    :return: Residual and derivative columns ordered as the first six arguments.
    :raises ValueError: If inputs are nonfinite or incompatible.
    """
    arrays: Tuple[Vec, ...] = (voltage_ac, voltage_positive, voltage_return, current_dc,
                               active_power, reactive_power, loss_constant, loss_linear, loss_quadratic)
    if voltage_ac.ndim != 1 or any(array.shape != voltage_ac.shape for array in arrays):
        raise ValueError("VSC balance arrays must be one-dimensional and have matching shapes")
    else:
        pass
    if any(np.any(~np.isfinite(array)) for array in arrays) or np.any(voltage_ac <= 0.0):
        raise ValueError("VSC balance inputs must be finite and AC voltage positive")
    else:
        pass
    apparent: Vec = np.hypot(active_power, reactive_power)
    # The norm is nonsmooth at zero current. Use the zero member of its
    # generalized derivative, which preserves an exact zero-transfer solution.
    current_ac: Vec = apparent / voltage_ac
    loss: Vec = loss_constant + loss_linear * current_ac + loss_quadratic * current_ac ** 2
    voltage_dc: Vec = voltage_positive - voltage_return
    residual: Vec = loss - active_power - voltage_dc * current_dc
    d_loss_d_current: Vec = loss_linear + 2.0 * loss_quadratic * current_ac
    ratio: Vec = np.zeros_like(apparent)
    np.divide(d_loss_d_current, apparent * voltage_ac, out=ratio, where=apparent != 0.0)
    derivative: np.ndarray = np.column_stack((
        -d_loss_d_current * current_ac / voltage_ac,
        -current_dc,
        current_dc,
        -voltage_dc,
        ratio * active_power - 1.0,
        ratio * reactive_power,
    ))
    return residual, derivative


def lcc_bridge_equations(voltage_ac: Vec, voltage_positive: Vec, voltage_return: Vec,
                         positive_base: Vec, return_base: Vec, ac_base: Vec,
                         current_dc: Vec, reactive_ac: Vec, alpha: Vec, overlap: Vec,
                         direction: Vec, ratio: Vec, tap: Vec, reactance: Vec,
                         resistance: Vec, bridges: Vec, system_base: float) -> Tuple[np.ndarray, np.ndarray]:
    """Evaluate LCC bridge, overlap and reactive equations and derivatives.

    This is the existing balanced LCC model evaluated at positive-sequence AC
    voltage. Its DC pole voltages use their individual physical voltage bases.
    Derivative columns are voltage_ac, voltage_positive, voltage_return,
    current_dc, reactive_ac, alpha and overlap, respectively.

    :param voltage_ac: Positive-sequence AC voltage magnitude in pu.
    :param voltage_positive: Signed active-pole voltage in pu.
    :param voltage_return: Signed return voltage in pu, or zero if implicit.
    :param positive_base: Active-pole DC voltage base in kV.
    :param return_base: Return-bus voltage base in kV, or zero if implicit.
    :param ac_base: AC line-to-line voltage base in kV.
    :param current_dc: Current leaving each active-pole DC bus in pu.
    :param reactive_ac: Reactive power entering each converter in system pu.
    :param alpha: Firing angles in radians.
    :param overlap: Commutation overlap angles in radians.
    :param direction: Rectifier/inverter mode multiplied by pole sign.
    :param ratio: Valve-to-primary transformer voltage ratio.
    :param tap: Transformer tap divisor.
    :param reactance: Per-bridge commutation reactance in ohms.
    :param resistance: Per-bridge commutation resistance in ohms.
    :param bridges: Number of six-pulse bridges.
    :param system_base: System power base in MVA.
    :return: Residual array (n, 3) and derivative array (n, 3, 7).
    :raises ValueError: If data has invalid shapes, values, or physical bases.
    """
    arrays: Tuple[Vec, ...] = (voltage_ac, voltage_positive, voltage_return, positive_base, return_base,
                               ac_base, current_dc, reactive_ac, alpha, overlap, direction, ratio, tap,
                               reactance, resistance, bridges)
    if voltage_ac.ndim != 1 or any(item.shape != voltage_ac.shape for item in arrays):
        raise ValueError("LCC arrays must be one-dimensional and have matching shapes")
    else:
        pass
    if (any(np.any(~np.isfinite(item)) for item in arrays) or not np.isfinite(system_base)
            or system_base <= 0.0 or np.any(voltage_ac <= 0.0) or np.any(positive_base <= 0.0)
            or np.any(return_base < 0.0) or np.any(ac_base <= 0.0) or np.any(ratio <= 0.0)
            or np.any(tap <= 0.0) or np.any(reactance <= 0.0) or np.any(resistance < 0.0)
            or np.any(bridges <= 0.0) or np.any(np.abs(direction) != 1.0)):
        raise ValueError("Invalid LCC electrical data, voltage, or direction")
    else:
        pass
    valve_scale: Vec = ac_base * ratio / tap
    valve_voltage: Vec = voltage_ac * valve_scale
    current_scale: Vec = -direction * system_base / positive_base
    valve_current: Vec = current_scale * current_dc
    voltage_dc: Vec = voltage_positive * positive_base - voltage_return * return_base
    k: float = 3.0 * np.sqrt(2.0) / np.pi
    impedance: Vec = 3.0 * reactance / np.pi + 2.0 * resistance
    angle_sum: Vec = alpha + overlap
    harmonic: Vec = 2.0 * overlap + np.sin(2.0 * alpha) - np.sin(2.0 * angle_sum)
    reactive_scale: Vec = 3.0 * bridges / (4.0 * np.pi * reactance * system_base)
    bridge: Vec = (direction * voltage_dc - bridges * (k * valve_voltage * np.cos(alpha)
                                                        - impedance * valve_current)) / positive_base
    commutation: Vec = np.cos(alpha) - np.cos(angle_sum) - np.sqrt(2.0) * reactance * valve_current / valve_voltage
    reactive: Vec = reactive_ac - reactive_scale * valve_voltage ** 2 * harmonic
    derivative: np.ndarray = np.zeros((len(voltage_ac), 3, 7))
    derivative[:, 0, 0] = -bridges * k * valve_scale * np.cos(alpha) / positive_base
    derivative[:, 0, 1] = direction
    derivative[:, 0, 2] = -direction * return_base / positive_base
    derivative[:, 0, 3] = bridges * impedance * current_scale / positive_base
    derivative[:, 0, 5] = bridges * k * valve_voltage * np.sin(alpha) / positive_base
    derivative[:, 1, 0] = np.sqrt(2.0) * reactance * valve_current * valve_scale / valve_voltage ** 2
    derivative[:, 1, 3] = -np.sqrt(2.0) * reactance * current_scale / valve_voltage
    derivative[:, 1, 5] = -np.sin(alpha) + np.sin(angle_sum)
    derivative[:, 1, 6] = np.sin(angle_sum)
    derivative[:, 2, 0] = -2.0 * reactive_scale * valve_voltage * valve_scale * harmonic
    derivative[:, 2, 4] = 1.0
    derivative[:, 2, 5] = -reactive_scale * valve_voltage ** 2 * (2.0 * np.cos(2.0 * alpha)
                                                                     - 2.0 * np.cos(2.0 * angle_sum))
    derivative[:, 2, 6] = -reactive_scale * valve_voltage ** 2 * (2.0 - 2.0 * np.cos(2.0 * angle_sum))
    return np.column_stack((bridge, commutation, reactive)), derivative


@nb.njit(cache=True)
def _dc_power_and_exp_current_nb(voltage: Vec,
                                 power_injection: Vec,
                                 exp_bus_local: IntVec,
                                 exp_power: Vec,
                                 exp_alpha: Vec) -> Tuple[Vec, Vec]:
    """Compute constant-power and exponential DC load currents in one pass.

    :param voltage: Signed DC bus voltages in per unit.
    :param power_injection: Constant-power injections on the system base.
    :param exp_bus_local: Local DC bus indices for exponential loads.
    :param exp_power: Signed exponential-load powers in system per unit.
    :param exp_alpha: Voltage exponents for exponential DC loads.
    :return: Constant-power current array and exponential-load current array.
    """
    n: int = len(voltage)
    power_current: Vec = np.zeros(n, dtype=np.float64)
    exp_current: Vec = np.zeros(n, dtype=np.float64)
    for i in range(n):
        v: float = voltage[i]
        if v != 0.0:
            power_current[i] = power_injection[i] / v
        else:
            pass
    for k in range(len(exp_bus_local)):
        bus: int = exp_bus_local[k]
        v_exp: float = voltage[bus]
        vm: float = abs(v_exp)
        if vm < 1e-6:
            vm = 1e-6
        else:
            pass
        exp_current[bus] += exp_power[k] * (vm ** exp_alpha[k]) / v_exp
    return power_current, exp_current


@nb.njit(cache=True)
def _dc_voltage_diag_nb(voltage: Vec,
                        power_injection: Vec,
                        exp_bus_local: IntVec,
                        exp_power: Vec,
                        exp_alpha: Vec) -> Vec:
    """Compute the DC KCL diagonal Jacobian contribution from power and exponential loads.

    :param voltage: Signed DC bus voltages in per unit.
    :param power_injection: Constant-power injections on the system base.
    :param exp_bus_local: Local DC bus indices for exponential loads.
    :param exp_power: Signed exponential-load powers in system per unit.
    :param exp_alpha: Voltage exponents for exponential DC loads.
    :return: Diagonal derivative vector.
    """
    n: int = len(voltage)
    diagonal: Vec = np.zeros(n, dtype=np.float64)
    for i in range(n):
        v: float = voltage[i]
        if v != 0.0:
            diagonal[i] = power_injection[i] / (v * v)
        else:
            pass
    for k in range(len(exp_bus_local)):
        bus: int = exp_bus_local[k]
        v_exp: float = voltage[bus]
        vm_raw: float = abs(v_exp)
        if vm_raw > 1e-6:
            vm: float = vm_raw
            active_exp: float = exp_alpha[k] - 1.0
        else:
            vm = 1e-6
            active_exp = -1.0
        diagonal[bus] += -exp_power[k] * active_exp * (vm ** exp_alpha[k]) / (v_exp * v_exp)
    return diagonal


def compile_dc_balance_3ph(
    nc: NumericalCircuit,
) -> Tuple[IntVec, IntVec, IntVec, IntVec, csc_matrix, csc_matrix, IntVec, IntVec, Vec, Vec]:
    """Compile active DC branches, converter poles, and exponential loads into sparse matrices.

    :param nc: Compiled circuit in its current island ordering.
    :return: Tuple of ``(bus_indices, bus_lookup, branch_indices, converter_indices, conductance,
             converter_incidence, positive_terminals, exp_bus_local, exp_power, exp_alpha)``.
    :raises ValueError: If active DC topology or electrical data is invalid.
    """
    buses: IntVec = np.flatnonzero(nc.bus_data.is_dc & (nc.bus_data.active != 0))
    lookup: IntVec = np.full(nc.nbus, -1, dtype=int)
    lookup[buses] = np.arange(len(buses))
    branch = nc.passive_branch_data
    indices: IntVec = np.flatnonzero(branch.active & (branch.dc != 0))
    if (np.any(branch.F[indices] < 0) or np.any(branch.F[indices] >= nc.nbus)
            or np.any(branch.T[indices] < 0) or np.any(branch.T[indices] >= nc.nbus)):
        raise ValueError("DC branch terminal index is out of range")
    else:
        pass
    f: IntVec = lookup[branch.F[indices]]
    t: IntVec = lookup[branch.T[indices]]
    resistance: Vec = branch.R[indices]
    tap_f: Vec = branch.virtual_tap_f[indices] * nc.active_branch_data.tap_module[indices]
    tap_t: Vec = branch.virtual_tap_t[indices]
    if (np.any(f < 0) or np.any(t < 0) or np.any(~np.isfinite(resistance))
            or np.any(resistance <= 0.0) or np.any(~np.isfinite(tap_f))
            or np.any(~np.isfinite(tap_t)) or np.any(tap_f <= 0.0) or np.any(tap_t <= 0.0)
            or np.any(branch.X[indices] != 0.0) or np.any(branch.B[indices] != 0.0)
            or np.any(nc.active_branch_data.tap_angle[indices] != 0.0)):
        raise ValueError("Invalid DC branch terminals, impedance, or tap")
    else:
        pass
    shunt: CxVec = nc.get_Yshunt_bus_pu()[buses]
    if np.any(~np.isfinite(shunt)) or np.any(shunt.imag != 0.0):
        raise ValueError("DC bus shunt admittance must be finite and real")
    else:
        pass
    series: Vec = 1.0 / resistance
    half_shunt: Vec = branch.G[indices] / 2.0
    if np.any(~np.isfinite(half_shunt)):
        raise ValueError("DC branch shunt conductance must be finite")
    else:
        pass
    diagonal: IntVec = np.arange(len(buses))
    rows: IntVec = np.concatenate((f, f, t, t, diagonal))
    cols: IntVec = np.concatenate((f, t, f, t, diagonal))
    values: Vec = np.concatenate(((series + half_shunt) / tap_f ** 2,
                                   -series / (tap_f * tap_t), -series / (tap_f * tap_t),
                                   (series + half_shunt) / tap_t ** 2, shunt.real))
    conductance: csc_matrix = csc_matrix((values, (rows, cols)), shape=(len(buses), len(buses)))
    converters = nc.converter_data
    converter_indices: IntVec = np.flatnonzero(converters.active)
    positive_buses: IntVec = converters.F[converter_indices]
    if np.any(positive_buses < 0) or np.any(positive_buses >= nc.nbus):
        raise ValueError("Converter positive DC terminal index is out of range")
    else:
        pass
    positive: IntVec = lookup[positive_buses]
    negative_buses: IntVec = converters.F_dcn[converter_indices]
    has_return: BoolVec = negative_buses >= 0
    if (np.any(positive < 0) or np.any(negative_buses < -1)
            or np.any(negative_buses[has_return] >= len(lookup))):
        raise ValueError("Converter DC terminal is not an active DC bus")
    else:
        pass
    negative: IntVec = lookup[negative_buses[has_return]]
    if np.any(negative < 0):
        raise ValueError("Converter return terminal is not an active DC bus")
    else:
        pass
    columns: IntVec = np.arange(len(converter_indices))
    converter_incidence: csc_matrix = csc_matrix(
        (np.concatenate((np.ones(len(columns)), -np.ones(len(negative)))),
         (np.concatenate((positive, negative)), np.concatenate((columns, columns[has_return])))),
        shape=(len(buses), len(columns)))
    exp_idx: IntVec = nc.load_data.exp_load_idx
    exp_dc_mask: BoolVec = nc.bus_data.is_dc[nc.load_data.bus_idx[exp_idx]]
    exp_dc: IntVec = exp_idx[exp_dc_mask]
    exp_bus_local: IntVec = lookup[nc.load_data.bus_idx[exp_dc]]
    if np.any(exp_bus_local < 0):
        raise ValueError("Exponential DC load bus is not an active DC bus")
    else:
        pass
    exp_power: Vec = -nc.load_data.S.real[exp_dc] / nc.Sbase
    exp_alpha: Vec = nc.load_data.alpha[exp_dc]
    return (buses, lookup, indices, converter_indices, conductance, converter_incidence,
            positive, exp_bus_local, exp_power, exp_alpha)


def dc_balance_residual(conductance: csc_matrix,
                        converter_incidence: csc_matrix,
                        exp_bus_local: IntVec,
                        exp_power: Vec,
                        exp_alpha: Vec,
                        voltage: Vec,
                        power_injection: Vec,
                        current_injection: Vec,
                        converter_current: Vec) -> Vec:
    """Evaluate physical DC KCL with signed injections and voltage.

    :param conductance: Compiled DC bus conductance matrix.
    :param converter_incidence: Sparse bus-by-converter pole incidence matrix.
    :param exp_bus_local: Local DC bus indices for exponential loads.
    :param exp_power: Signed exponential-load powers in system per unit.
    :param exp_alpha: Voltage exponents for exponential DC loads.
    :param voltage: Signed DC bus voltages in per unit.
    :param power_injection: Constant-power injections on the system base.
    :param current_injection: Fixed signed current injections in per unit.
    :param converter_current: Converter positive-pole currents leaving the DC bus in per unit.
    :return: Current leaving each DC bus minus current injected at that bus.
    :raises ValueError: If vector sizes or constant-power voltages are invalid.
    """
    n: int = conductance.shape[0]
    n_conv: int = converter_incidence.shape[1]
    if (voltage.shape != (n,) or power_injection.shape != (n,) or current_injection.shape != (n,)
            or converter_current.shape != (n_conv,)):
        raise ValueError("DC current balance vector shapes do not match compiled topology")
    else:
        pass
    if (np.any(~np.isfinite(voltage)) or np.any(~np.isfinite(power_injection))
            or np.any(~np.isfinite(current_injection)) or np.any(~np.isfinite(converter_current))
            or np.any((voltage == 0.0) & (power_injection != 0.0))):
        raise ValueError("DC current balance received nonfinite data or power at zero voltage")
    else:
        pass
    if len(exp_bus_local) > 0 and np.any(voltage[exp_bus_local] == 0.0):
        raise ValueError("DC current balance received exponential load at zero voltage")
    else:
        pass
    power_current, exp_current = _dc_power_and_exp_current_nb(
        voltage, power_injection, exp_bus_local, exp_power, exp_alpha)
    return (conductance @ voltage - current_injection - power_current - exp_current
            + converter_incidence @ converter_current)


def dc_balance_voltage_jacobian(conductance: csc_matrix,
                                exp_bus_local: IntVec,
                                exp_power: Vec,
                                exp_alpha: Vec,
                                voltage: Vec,
                                power_injection: Vec) -> csc_matrix:
    """Return the DC KCL derivative with respect to signed bus voltages.

    :param conductance: Compiled DC bus conductance matrix.
    :param exp_bus_local: Local DC bus indices for exponential loads.
    :param exp_power: Signed exponential-load powers in system per unit.
    :param exp_alpha: Voltage exponents for exponential DC loads.
    :param voltage: Signed DC bus voltages in per unit.
    :param power_injection: Constant-power injections on the system base.
    :return: Sparse CSC derivative matrix.
    :raises ValueError: If vector sizes or constant-power voltages are invalid.
    """
    n: int = conductance.shape[0]
    if (voltage.shape != (n,) or power_injection.shape != (n,)
            or np.any(~np.isfinite(voltage)) or np.any(~np.isfinite(power_injection))
            or np.any((voltage == 0.0) & (power_injection != 0.0))):
        raise ValueError("Invalid DC voltage or power in Jacobian")
    else:
        pass
    if len(exp_bus_local) > 0 and np.any(voltage[exp_bus_local] == 0.0):
        raise ValueError("Invalid DC voltage for exponential load in Jacobian")
    else:
        pass
    diagonal: Vec = _dc_voltage_diag_nb(voltage, power_injection, exp_bus_local, exp_power, exp_alpha)
    return (conductance + diags(diagonal, format='csc')).tocsc()


@nb.njit(cache=True)
def dIbus_dV_numba_sparse_csc(
        Yx: CxVec,
        Yp: IntVec,
        Yi: IntVec,
        V: CxVec,
        Vm: Vec,
        Iinj: CxVec,
        Ifixed: CxVec,
        bus_lookup: IntVec,
        load_bus_idx: IntVec,
        Sstar: CxVec,
        Sfloating: CxVec,
        Sdelta: CxVec,
        Istar: CxVec,
        Idelta: CxVec,
        Ifloating: CxVec,
        source_dVa: np.ndarray,
        source_dVm: np.ndarray,
        scale: float) -> Tuple[CxVec, CxVec]:
    """Differentiate the evaluated current residual in Ybus CSC order.

    For ``E = V / |V|`` and ``R = (Ybus @ V - Iinj) / E``, each stored
    ``(row, column)`` receives the network derivative minus the injection
    derivative, divided by the row's ``E``. The angle diagonal also contains
    ``-1j * R[row]`` from differentiating that row's voltage rotation.

    ``source_dVa`` and ``source_dVm`` have shape ``(original_buses, 4, 4)``;
    their last axes are the injected-current terminal and changed-voltage
    terminal, in NABC order. ``Ifixed`` covers only ordinary fixed-power
    generator injections; local sequence sources and loads use the tensors.

    :param Yx: Ybus data in CSC order.
    :param Yp: Ybus CSC column pointers.
    :param Yi: Ybus CSC row indices.
    :param V: Conductor voltages.
    :param Vm: Voltage magnitudes.
    :param Iinj: Evaluated current injections in system pu.
    :param Ifixed: Injections with a fixed-power diagonal derivative.
    :param bus_lookup: Full NABC to retained conductor lookup.
    :param load_bus_idx: Original bus index for each load.
    :param Sstar: Star load powers.
    :param Sfloating: Floating-star load powers.
    :param Sdelta: Delta load powers.
    :param Istar: Star load current parameters.
    :param Idelta: Delta load current parameters.
    :param Ifloating: Floating-star load current parameters.
    :param source_dVa: Other local source angle derivatives in system pu.
    :param source_dVm: Other local source magnitude derivatives in system pu.
    :param scale: Three-phase to system-base current conversion.
    :return: Magnitude and angle derivative data aligned with ``Yx``.
    """
    n: int = len(Yp) - 1
    E: CxVec = V / Vm
    Icalc: CxVec = np.zeros(n, dtype=np.complex128)
    dI_dVm_x: CxVec = Yx.copy()
    dI_dVa_x: CxVec = Yx.copy()

    # A load touches only its own NABC bus. Reindex its four terminals to a
    # one-load problem so the derivative clones follow the evaluator's exact
    # connection and missing-phase branches.
    local_dVa: np.ndarray = source_dVa.copy()
    local_dVm: np.ndarray = source_dVm.copy()
    local_bus_idx: IntVec = np.zeros(1, dtype=np.int32)
    local_lookup: IntVec = np.empty(4, dtype=np.int32)
    local_voltage: CxVec = np.empty(4, dtype=np.complex128)
    local_change: CxVec = np.zeros(4, dtype=np.complex128)
    retained_slot: IntVec = np.empty(n, dtype=np.int32)
    for slot in range(len(bus_lookup)):
        retained: int = bus_lookup[slot]
        if retained >= 0:
            retained_slot[retained] = slot
        else:
            pass

    for load in range(len(load_bus_idx)):
        bus: int = load_bus_idx[load]
        start: int = 4 * load
        end: int = start + 4
        star_power: CxVec = Sstar[start:end]
        floating_power: CxVec = Sfloating[start:end]
        delta_power: CxVec = Sdelta[start:end]
        star_current: CxVec = Istar[start:end]
        delta_current: CxVec = Idelta[start:end]
        floating_current: CxVec = Ifloating[start:end]

        for phase in range(4):
            conductor: int = bus_lookup[4 * bus + phase]
            if conductor >= 0:
                local_lookup[phase] = phase
                local_voltage[phase] = V[conductor]
            else:
                local_lookup[phase] = -1
                local_voltage[phase] = 0j

        for column_phase in range(4):
            conductor = bus_lookup[4 * bus + column_phase]
            if conductor >= 0:
                local_change[column_phase] = 1j * V[conductor]
                power_angle: CxVec = compute_power_load_derivatives(
                    bus_idx=local_bus_idx,
                    bus_lookup=local_lookup,
                    V=local_voltage,
                    dV=local_change,
                    Sstar=star_power,
                    Sfloating=floating_power,
                    Sdelta=delta_power)
                current_angle: CxVec = compute_current_load_derivatives(
                    bus_idx=local_bus_idx,
                    bus_lookup=local_lookup,
                    V=local_voltage,
                    dV=local_change,
                    Istar=star_current,
                    Idelta=delta_current,
                    Ifloating=floating_current)

                local_change[column_phase] = V[conductor] / Vm[conductor]
                power_magnitude: CxVec = compute_power_load_derivatives(
                    bus_idx=local_bus_idx,
                    bus_lookup=local_lookup,
                    V=local_voltage,
                    dV=local_change,
                    Sstar=star_power,
                    Sfloating=floating_power,
                    Sdelta=delta_power)
                current_magnitude: CxVec = compute_current_load_derivatives(
                    bus_idx=local_bus_idx,
                    bus_lookup=local_lookup,
                    V=local_voltage,
                    dV=local_change,
                    Istar=star_current,
                    Idelta=delta_current,
                    Ifloating=floating_current)

                for row_phase in range(4):
                    if local_lookup[row_phase] >= 0:
                        local_dVa[bus, row_phase, column_phase] += scale * (
                            power_angle[row_phase] + current_angle[row_phase])
                        local_dVm[bus, row_phase, column_phase] += scale * (
                            power_magnitude[row_phase] + current_magnitude[row_phase])
                    else:
                        pass
                local_change[column_phase] = 0j
            else:
                pass

    # Stream the network current and its polar voltage derivatives in the
    # original CSC column order, without constructing intermediate matrices.
    for j in range(n):
        for k in range(Yp[j], Yp[j + 1]):
            i: int = Yi[k]
            network_current: complex = Yx[k] * V[j]
            Icalc[i] += network_current
            dI_dVm_x[k] = Yx[k] * E[j]
            dI_dVa_x[k] = 1j * network_current

    # The Ybus pattern also stores zero entries for local terminal pairs, so
    # every cross-phase load/source derivative has a matching CSC position.
    # Subtract injection derivatives, then differentiate the row rotation.
    for j in range(n):
        column_slot: int = retained_slot[j]
        for k in range(Yp[j], Yp[j + 1]):
            i = Yi[k]
            row_slot: int = retained_slot[i]
            if row_slot // 4 == column_slot // 4:
                bus = column_slot // 4
                dI_dVm_x[k] -= local_dVm[bus, row_slot % 4, column_slot % 4]
                dI_dVa_x[k] -= local_dVa[bus, row_slot % 4, column_slot % 4]
            else:
                pass
            if i == j:
                dI_dVm_x[k] += Ifixed[j] / Vm[j]
                dI_dVa_x[k] -= 1j * Ifixed[j]
            else:
                pass
            dI_dVm_x[k] /= E[i]
            dI_dVa_x[k] /= E[i]
            if i == j:
                dI_dVa_x[k] -= 1j * (Icalc[j] - Iinj[j]) / E[j]
            else:
                pass

    return dI_dVm_x, dI_dVa_x


@nb.jit(nopython=True)
def pack_J_Ibus_csc(
        Yx: CxVec,
        Yp: IntVec,
        Yi: IntVec,
        V: CxVec,
        idx_dtheta: IntVec,
        idx_dVm: IntVec,
        idx_dP: IntVec,
        idx_dQ: IntVec,
        lookup_dP: IntVec,
        lookup_dQ: IntVec,
        Iinj: CxVec,
        Ifixed: CxVec,
        bus_lookup: IntVec,
        load_bus_idx: IntVec,
        Sstar: CxVec,
        Sfloating: CxVec,
        Sdelta: CxVec,
        Istar: CxVec,
        Idelta: CxVec,
        Ifloating: CxVec,
        source_dVa: np.ndarray,
        source_dVm: np.ndarray,
        scale: float) -> CscTuple:
    """Pack the complex current derivatives into the real solver Jacobian.

    Columns follow ``[angle(idx_dtheta), magnitude(idx_dVm)]``. Rows follow
    ``[real residual(idx_dP), imaginary residual(idx_dQ)]``. The derivative
    kernel shares Ybus's CSC pattern; this function only selects and packs
    those values in the original sparse assembly order.

    :param Yx: Ybus data in CSC order.
    :param Yp: Ybus CSC column pointers.
    :param Yi: Ybus CSC row indices.
    :param V: Retained conductor voltages.
    :param Iinj: Evaluated current injections in system pu.
    :param Ifixed: Fixed-power current injections in system pu.
    :param bus_lookup: Full NABC to retained conductor lookup.
    :param load_bus_idx: Original bus index for each load.
    :param Sstar: Star load powers.
    :param Sfloating: Floating-star load powers.
    :param Sdelta: Delta load powers.
    :param Istar: Star load current parameters.
    :param Idelta: Delta load current parameters.
    :param Ifloating: Floating-star load current parameters.
    :param source_dVa: Local source angle derivatives indexed by bus, row and column terminal.
    :param source_dVm: Local source magnitude derivatives with the same indexing.
    :param scale: Three-phase to system-base current conversion.
    :param idx_dtheta: Conductors whose voltage angles are solver variables.
    :param idx_dVm: Conductors whose voltage magnitudes are solver variables.
    :param idx_dP: Conductors whose real current residuals are equations.
    :param idx_dQ: Conductors whose imaginary current residuals are equations.
    :param lookup_dP: Retained conductor to real row lookup.
    :param lookup_dQ: Retained conductor to imaginary row lookup.
    :return: Real current-equation Jacobian in CSC format.
    """

    # Compute complex current derivatives before selecting real solver rows.
    dI_dVm_x, dI_dVa_x = dIbus_dV_numba_sparse_csc(
        Yx=Yx,
        Yp=Yp,
        Yi=Yi,
        V=V,
        Vm=np.abs(V),
        Iinj=Iinj,
        Ifixed=Ifixed,
        bus_lookup=bus_lookup,
        load_bus_idx=load_bus_idx,
        Sstar=Sstar,
        Sfloating=Sfloating,
        Sdelta=Sdelta,
        Istar=Istar,
        Idelta=Idelta,
        Ifloating=Ifloating,
        source_dVa=source_dVa,
        source_dVm=source_dVm,
        scale=scale)

    nj = len(idx_dtheta) + len(idx_dVm)
    nnz_estimate = 5 * len(dI_dVm_x)
    _, _, J_indices, J_indptr, J_data = csc_empty(
        nj,
        nj,
        nnz_estimate,
        False)

    # get length of vectors
    n_no_slack = len(idx_dtheta)

    # nonzeros in J
    nnz = 0
    p = 0
    J_indptr[p] = nnz

    # J1 and J3 -----------------------------------------------------------------------------------------
    for j in idx_dtheta:  # columns

        # J1
        for k in range(Yp[j], Yp[j + 1]):  # rows
            i = Yi[k]
            ii = lookup_dP[i]

            # The lookup marks unselected rows with -1; an empty selection has no element to compare.
            if ii > -1 and idx_dtheta[ii] == i:
                J_data[nnz] = dI_dVa_x[k].real
                J_indices[nnz] = ii
                nnz += 1

        # J3
        for k in range(Yp[j], Yp[j + 1]):  # rows
            i = Yi[k]
            ii = lookup_dQ[i]

            # The lookup marks unselected rows with -1; an empty selection has no element to compare.
            if ii > -1 and idx_dQ[ii] == i:
                J_data[nnz] = dI_dVa_x[k].imag
                J_indices[nnz] = ii + n_no_slack
                nnz += 1

        p += 1
        J_indptr[p] = nnz

    # J2 and J4 -----------------------------------------------------------------------------------------
    for j in idx_dVm:  # columns

        # J2
        for k in range(Yp[j], Yp[j + 1]):
            i = Yi[k]  # row at Y
            ii = lookup_dP[i]

            # The lookup marks unselected rows with -1; an empty selection has no element to compare.
            if ii > -1 and idx_dtheta[ii] == i:
                J_data[nnz] = dI_dVm_x[k].real
                J_indices[nnz] = ii
                nnz += 1

        # J4
        for k in range(Yp[j], Yp[j + 1]):  # rows
            i = Yi[k]
            ii = lookup_dQ[i]

            # The lookup marks unselected rows with -1; an empty selection has no element to compare.
            if ii > -1 and idx_dQ[ii] == i:
                J_data[nnz] = dI_dVm_x[k].imag
                J_indices[nnz] = ii + n_no_slack
                nnz += 1

        p += 1
        J_indptr[p] = nnz

    J_indptr[p] = nnz
    return csc_resize((nj, nj, J_indices, J_indptr, J_data), nnz)


def calc_autodiff_jacobian(func: Callable[[Vec], Vec], x: Vec, h: float = 1e-6) -> CscTuple:
    """
    Compute the Jacobian matrix of `func` at `x` using finite differences.
    df/dx = (f(x+h) - f(x)) / h

    :param func: function accepting a vector x and args, and returning either a vector or a
                 tuple where the first argument is a vector and the second.
    :param x: Point at which to evaluate the Jacobian (numpy array).
    :param h: Small step for finite difference.
    :return: Jacobian matrix as a CSC matrix.
    """
    nx = len(x)
    f0 = func(x)

    n_rows = len(f0)

    jac = lil_matrix((n_rows, nx))

    for j in range(nx):
        x_plus_h = np.copy(x)
        x_plus_h[j] += h
        f_plus_h = func(x_plus_h)
        row = (f_plus_h - f0) / h

        any_nan = np.isnan(row)
        if any_nan.any():
            print(any_nan.any())

        for i in range(n_rows):
            if row[i] != 0.0:
                jac[i, j] = row[i]

    return scipy_to_mat(jac.tocsc())



@nb.jit(cache=True)
def lookup_from_mask(mask: BoolVec) -> IntVec:
    """
    This function builds the lookup vector based on the information provided by the mask vector.
    The mask is a boolean vector with True for existing buses and False for non-existing buses.
    The lookup vector will save a -1 for non-existing buses and will order the existing buses from 0 to n.
    :param mask: Boolean vector with True for existing buses and False for non-existing buses.
    :return: lookup
    """
    lookup = np.full(len(mask), -1, dtype=nb.int64)
    counter = 0
    for i, m in enumerate(mask):
        if m:
            lookup[i] = counter
            counter += 1

    return lookup


def compute_ybus_generator(nc: NumericalCircuit) -> Tuple[csc_matrix]:
    """
    Compute the Ybus matrix for a generator in a 3-phase system with neutral.
    It is used only during the short-circuit analysis, not in power flow simulations.
    :param nc: NumericalCircuit
    :return: Ybus
    """

    n = nc.bus_data.nbus
    m = nc.generator_data.nelm

    Ybus_gen = lil_matrix((4 * n, 4 * n), dtype=complex)
    idx4 = np.array([0, 1, 2, 3])

    for k in range(m):
        f = nc.generator_data.bus_idx[k]
        f4 = 4 * f + idx4

        r0 = nc.generator_data.r0[k]
        x0 = nc.generator_data.x0[k]
        r1 = nc.generator_data.r1[k]
        x1 = nc.generator_data.x1[k]
        r2 = nc.generator_data.r2[k]
        x2 = nc.generator_data.x2[k]

        # Fortescue
        Zabc = fortescue_012_to_abc(complex(r0, x0), complex(r1, x1), complex(r2, x2))
        Ybus_gen[np.ix_(f4[1:4], f4[1:4])] = np.linalg.inv(Zabc)

    return Ybus_gen.tocsc()


def compute_ybus(nc: NumericalCircuit, converter_buses: IntVec | None = None) -> Tuple[csc_matrix, csc_matrix, csc_matrix, CxVec, BoolVec, IntVec, IntVec]:
    """
    Compute admittances and masks

    The mask is a boolean vector that indicates which bus phases are active

    The bus_idx_lookup will relate the original bus indices with the sliced bus indices
    This is useful for managing the sliced bus indices in the power flow problem. For instance:

    original_pq_buses = [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20]
    mask = [0, 1, 0, 1, 0, 1, 0, 1, 0, 1, 0, 1, 0, 1, 0, 1, 0, 1, 0, 1, 0]

    And the lookup becomes:
    bus_idx_lookup = [0, 1, -1, 2, -1, 3, -1, 4, -1, 5, -1, 6, -1, 7, -1, 8, -1, 9, -1, 10, -1]

    And then it will be simple to get the sliced bus indices that we finally need:
    sliced_pq_buses = [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10]


    :param nc: NumericalCircuit
    :return: Ybus, Yf, Yt, Yshunt_bus, mask, bus_idx_lookup
    """

    n = nc.bus_data.nbus
    m = nc.passive_branch_data.nelm
    Cf = lil_matrix((4 * m, 4 * n), dtype=int)
    Ct = lil_matrix((4 * m, 4 * n), dtype=int)
    Yf = lil_matrix((4 * m, 4 * n), dtype=complex)
    Yt = lil_matrix((4 * m, 4 * n), dtype=complex)

    idx4 = np.array([0, 1, 2, 3])  # array that we use to generate the 3-phase indices

    R = np.zeros(4 * m, dtype=bool)
    is_facts_branch: BoolVec = (nc.passive_branch_data.active != 0) & (
        nc.active_branch_data.is_upfc | nc.active_branch_data.is_tcsc
        | nc.active_branch_data.is_sssc | nc.active_branch_data.is_ipfc)

    for k in range(m):
        f = nc.passive_branch_data.F[k]
        t = nc.passive_branch_data.T[k]

        f4 = 4 * f + idx4
        t4 = 4 * t + idx4
        k4 = 4 * k + idx4

        if not is_facts_branch[k]:
            Yf[np.ix_(k4, f4)] = nc.passive_branch_data.Yff3[k4, :]
            Yf[np.ix_(k4, t4)] = nc.passive_branch_data.Yft3[k4, :]
            Yt[np.ix_(k4, f4)] = nc.passive_branch_data.Ytf3[k4, :]
            Yt[np.ix_(k4, t4)] = nc.passive_branch_data.Ytt3[k4, :]
        else:
            pass

        R[4 * k + 0] = nc.passive_branch_data.phN[k]
        R[4 * k + 1] = nc.passive_branch_data.phA[k]
        R[4 * k + 2] = nc.passive_branch_data.phB[k]
        R[4 * k + 3] = nc.passive_branch_data.phC[k]

        Cf[k4, f4] = 1
        Ct[k4, t4] = 1

    if nc.passive_branch_data.Ycoupling3.nnz > 0:
        mutual: csc_matrix = nc.passive_branch_data.Ycoupling3 @ vstack((Cf, Ct), format='csc')
        Yf += mutual[:4 * m, :]
        Yt += mutual[4 * m:, :]
    else:
        pass

    zero_mask = (R == 0)
    Cfcopy = Cf.copy()
    Ctcopy = Ct.copy()

    Cfcopy[zero_mask, :] = 0
    Ctcopy[zero_mask, :] = 0

    Ctot = Cfcopy + Ctcopy
    col_sums = np.array(Ctot.sum(axis=0))[0, :]
    binary_bus_mask = (col_sums > 0).astype(bool)
    # A converter is a live AC terminal even when no passive branch touches
    # its bus. Preserve its three phase coordinates for KCL and references.
    if converter_buses is not None:
        binary_bus_mask[4 * converter_buses[:, None] + np.arange(1, 4)] = True
    else:
        pass

    F = np.array(nc.passive_branch_data.F, dtype=int)
    T = np.array(nc.passive_branch_data.T, dtype=int)

    # --- build CSR-like incidence list: branches per bus (Numba-friendly) ---
    deg = np.zeros(n, dtype=np.int64)  # number of incident branches per bus (the bus “degree”)
    for k in range(m):
        deg[F[k]] += 1
        deg[T[k]] += 1

    # Index pointer into bus_branches that gives where each bus’s incident branches start and end
    ptr = np.zeros(n + 1, dtype=np.int64)
    for i in range(n):
        ptr[i + 1] = ptr[i] + deg[i]

    bus_branches = np.zeros(ptr[-1], dtype=np.int64)
    fill = np.zeros(n, dtype=np.int64)
    for k in range(m):
        f = F[k]
        t = T[k]

        pos_f = ptr[f] + fill[f]
        bus_branches[pos_f] = k
        fill[f] += 1

        pos_t = ptr[t] + fill[t]
        bus_branches[pos_t] = k
        fill[t] += 1

    bus_has_neutral = np.ones(4 * n, dtype=bool)  # por defecto el neutro del bus está activo

    for bus_idx in range(n):
        start = ptr[bus_idx]
        end = ptr[bus_idx + 1]

        grounded_here = False

        # Only buses with at least one incident branch need the explicit grounding scan.
        # Isolated buses keep the default neutral-active state and fall through untouched.
        if start == end:
            grounded_here = False
        else:
            # Iterate only over branches actually connected to this bus and stop as
            # soon as one grounded-star terminal is found.
            for p in range(start, end):
                k = bus_branches[p]

                # A grounded star or any zig-zag primitive anchors the local neutral reference.
                if F[k] == bus_idx and nc.passive_branch_data.is_transformer[k] and nc.passive_branch_data.conn_f[k] in (
                        WindingType.GroundedStar.idx(), WindingType.NeutralZigZag.idx(),
                        WindingType.FloatingZigZag.idx(), WindingType.GroundedZigZag.idx()):
                    grounded_here = True
                    break
                else:
                    if T[k] == bus_idx and nc.passive_branch_data.is_transformer[k] and nc.passive_branch_data.conn_t[k] in (
                            WindingType.GroundedStar.idx(), WindingType.NeutralZigZag.idx(),
                            WindingType.FloatingZigZag.idx(), WindingType.GroundedZigZag.idx()):
                        grounded_here = True
                        break
                    else:
                        pass

        if grounded_here:
            bus_has_neutral[4 * bus_idx + 0] = False  # desactiva el nodo de neutro del bus
        else:
            pass

    bus_has_neutral[0::4] &= nc.bus_data.bus_types != BusMode.Slack_tpe.value

    grounded_shunt_buses = nc.shunt_data.bus_idx[nc.shunt_data.active & nc.shunt_data.grounds_neutral]
    bus_has_neutral[4 * grounded_shunt_buses] = False
    grounded_load_buses: IntVec = nc.load_data.bus_idx[nc.load_data.active & nc.load_data.grounds_neutral]
    bus_has_neutral[4 * grounded_load_buses] = False

    # Grounded transformers, shunts, loads and slack buses fix their neutral to zero.
    binary_bus_mask[0::4] = binary_bus_mask[0::4] & bus_has_neutral[0::4]

    Ysh_bus = np.zeros((n * 4, n * 4), dtype=complex)
    for k in range(nc.shunt_data.nelm):
        f = nc.shunt_data.bus_idx[k]
        k4 = 4 * k + idx4
        f4 = 4 * f + idx4
        Ysh_bus[np.ix_(f4, f4)] += nc.shunt_data.Y3_star[np.ix_(k4, idx4)] / (nc.Sbase / 3)

    for k in range(nc.load_data.nelm):
        f = nc.load_data.bus_idx[k]
        k4 = 4 * k + idx4
        f4 = 4 * f + idx4
        Ysh_bus[np.ix_(f4, f4)] += nc.load_data.Y3_star[np.ix_(k4, idx4)] / (nc.Sbase / 3)

    Ybus = Cfcopy.T @ Yf + Ctcopy.T @ Yt + Ysh_bus

    Ybus = Ybus[np.ix_(binary_bus_mask, binary_bus_mask)]
    Ysh_bus = Ysh_bus[np.ix_(binary_bus_mask, binary_bus_mask)]
    Yf = Yf[np.ix_(R, binary_bus_mask)]
    Yt = Yt[np.ix_(R, binary_bus_mask)]

    bus_idx_lookup = lookup_from_mask(binary_bus_mask)
    branch_lookup = lookup_from_mask(R)

    Ybus = csc_matrix(Ybus)

    return Ybus.tocsc(), Yf.tocsc(), Yt.tocsc(), Ysh_bus, binary_bus_mask, bus_idx_lookup, branch_lookup


def compute_generators(bus_idx: IntVec,
                       bus_lookup: IntVec,
                       V: CxVec,
                       P: Vec,
                       Q: Vec,
                       control_mode_int: IntVec) -> CxVec:
    """

    :param bus_idx:
    :param bus_lookup:
    :param V:
    :param P:
    :param Q:
    :param control_mode_int:
    :return:
    """
    n = len(V)
    nelm = len(bus_idx)
    Igen = np.zeros(n, dtype=complex)

    for k in range(nelm):

        if control_mode_int[k] == 1:  # GeneratorControlMode.V: 1
            Q[k] = 0.0

        f = bus_idx[k]

        a = 4 * f + 1
        b = 4 * f + 2
        c = 4 * f + 3

        a2 = bus_lookup[a]
        b2 = bus_lookup[b]
        c2 = bus_lookup[c]

        # Fixed-power units can share a terminal with each other and a U1 regulator.
        Igen[a2] += np.conj((P[k] + Q[k] * 1j) / 3 / V[a2])
        Igen[b2] += np.conj((P[k] + Q[k] * 1j) / 3 / V[b2])
        Igen[c2] += np.conj((P[k] + Q[k] * 1j) / 3 / V[c2])

    return Igen


@nb.jit(cache=True)
def compute_current_loads(bus_idx: IntVec,
                          bus_lookup: IntVec,
                          V: CxVec,
                          Istar: CxVec,
                          Idelta: CxVec,
                          Ifloating: CxVec) -> Tuple[CxVec, CxVec, CxVec]:
    """Accumulate constant-current load injections in retained NABC order.

    :param bus_idx: Bus index for each load.
    :param bus_lookup: Full NABC slot to retained conductor lookup.
    :param V: Retained conductor voltages.
    :param Istar: Star branch-current parameters.
    :param Idelta: Delta branch-current parameters.
    :param Ifloating: Floating-star branch-current parameters.
    :return: Injection currents, linearized admittances, and floating neutral voltages.
    """
    n = len(V)
    nelm = len(bus_idx)

    # I = np.zeros(n, dtype=nb.complex128)
    I = np.zeros(n, dtype=np.complex128)

    # zero_load = nb.complex128(0.0)
    zero_load = complex(0.0, 0.0)

    # Un_floating = np.zeros(len(V), dtype=nb.complex128)
    Un_floating = np.zeros(len(V), dtype=np.complex128)

    for k in range(nelm):

        f = bus_idx[k]

        n = 4 * f + 0
        a = 4 * f + 1
        b = 4 * f + 2
        c = 4 * f + 3

        n2 = bus_lookup[n]
        a2 = bus_lookup[a]
        b2 = bus_lookup[b]
        c2 = bus_lookup[c]

        nn = 4 * k + 0
        ab = 4 * k + 1
        bc = 4 * k + 2
        ca = 4 * k + 3

        star = (Istar[ab] != zero_load or Istar[bc] != zero_load or Istar[ca] != zero_load)
        floating = (Ifloating[ab] != zero_load or Ifloating[bc] != zero_load or Ifloating[ca] != zero_load)
        delta = (Idelta[ab] != zero_load or Idelta[bc] != zero_load or Idelta[ca] != zero_load)

        n_connected = (Istar[nn] != zero_load and n2 >= 0)
        a_connected = (Istar[ab] != zero_load and a2 >= 0)
        b_connected = (Istar[bc] != zero_load and b2 >= 0)
        c_connected = (Istar[ca] != zero_load and c2 >= 0)

        ab_connected = (Idelta[ab] != zero_load)
        bc_connected = (Idelta[bc] != zero_load)
        ca_connected = (Idelta[ca] != zero_load)

        voltage_angle_a = np.angle(V[a2]) if a2 >= 0 else 0.0
        voltage_angle_b = np.angle(V[b2]) if b2 >= 0 else 0.0
        voltage_angle_c = np.angle(V[c2]) if c2 >= 0 else 0.0

        voltage_angle_ab = np.angle(V[a2] - V[b2]) if a2 >= 0 and b2 >= 0 else 0.0
        voltage_angle_bc = np.angle(V[b2] - V[c2]) if b2 >= 0 and c2 >= 0 else 0.0
        voltage_angle_ca = np.angle(V[c2] - V[a2]) if c2 >= 0 and a2 >= 0 else 0.0

        if delta and ab_connected and bc_connected and ca_connected:

            if a2 >= 0 and b2 >= 0 and c2 >= 0:
                Iab = np.conj(Idelta[ab] / np.sqrt(3)) * np.exp(1j * voltage_angle_ab)
                Ibc = np.conj(Idelta[bc] / np.sqrt(3)) * np.exp(1j * voltage_angle_bc)
                Ica = np.conj(Idelta[ca] / np.sqrt(3)) * np.exp(1j * voltage_angle_ca)
                I[a2] -= Iab - Ica
                I[b2] -= Ibc - Iab
                I[c2] -= Ica - Ibc

            elif a2 < 0 <= b2 and c2 >= 0:
                Ibc = np.conj(Idelta[bc] / np.sqrt(3)) * np.exp(1j * voltage_angle_bc)
                I[b2] -= Ibc
                I[c2] += Ibc

            elif b2 < 0 <= a2 and c2 >= 0:
                Ica = np.conj(Idelta[ca] / np.sqrt(3)) * np.exp(1j * voltage_angle_ca)
                I[a2] += Ica
                I[c2] -= Ica

            elif c2 < 0 <= a2 and b2 >= 0:
                Iab = np.conj(Idelta[ab] / np.sqrt(3)) * np.exp(1j * voltage_angle_ab)
                I[a2] -= Iab
                I[b2] += Iab

            else:
                pass

        elif delta and ab_connected:

            if a2 >= 0 and b2 >= 0:
                Iab = np.conj(Idelta[ab] / np.sqrt(3)) * np.exp(1j * voltage_angle_ab)
                I[a2] -= Iab
                I[b2] += Iab
            else:
                pass

        elif delta and bc_connected:

            if b2 >= 0 and c2 >= 0:
                Ibc = np.conj(Idelta[bc] / np.sqrt(3)) * np.exp(1j * voltage_angle_bc)
                I[b2] -= Ibc
                I[c2] += Ibc
            else:
                pass

        elif delta and ca_connected:

            if c2 >= 0 and a2 >= 0:
                Ica = np.conj(Idelta[ca] / np.sqrt(3)) * np.exp(1j * voltage_angle_ca)
                I[a2] += Ica
                I[c2] -= Ica
            else:
                pass

        elif star and a_connected and b_connected and c_connected and n_connected:

            Uan = V[a2] - V[n2]
            Ubn = V[b2] - V[n2]
            Ucn = V[c2] - V[n2]

            Ian = np.conj(Istar[ab]) * (Uan / abs(Uan))
            Ibn = np.conj(Istar[bc]) * (Ubn / abs(Ubn))
            Icn = np.conj(Istar[ca]) * (Ucn / abs(Ucn))

            I[a2] -= Ian
            I[b2] -= Ibn
            I[c2] -= Icn
            I[n2] += (Ian + Ibn + Icn)

        elif star and a_connected and b_connected and n_connected:

            Uan = V[a2] - V[n2]
            Ubn = V[b2] - V[n2]

            Ian = np.conj(Istar[ab]) * (Uan / abs(Uan))
            Ibn = np.conj(Istar[bc]) * (Ubn / abs(Ubn))

            I[a2] -= Ian
            I[b2] -= Ibn
            I[n2] += (Ian + Ibn)

        elif star and b_connected and c_connected and n_connected:

            Ubn = V[b2] - V[n2]
            Ucn = V[c2] - V[n2]

            Ibn = np.conj(Istar[bc]) * (Ubn / abs(Ubn))
            Icn = np.conj(Istar[ca]) * (Ucn / abs(Ucn))

            I[b2] -= Ibn
            I[c2] -= Icn
            I[n2] += (Ibn + Icn)

        elif star and a_connected and c_connected and n_connected:

            Uan = V[a2] - V[n2]
            Ucn = V[c2] - V[n2]

            Ian = np.conj(Istar[ab]) * (Uan / abs(Uan))
            Icn = np.conj(Istar[ca]) * (Ucn / abs(Ucn))

            I[a2] -= Ian
            I[c2] -= Icn
            I[n2] += (Ian + Icn)

        elif star and a_connected and n_connected:

            Uan = V[a2] - V[n2]
            Ian = np.conj(Istar[ab]) * (Uan / abs(Uan))
            I[a2] -= Ian
            I[n2] += Ian

        elif star and b_connected and n_connected:

            Ubn = V[b2] - V[n2]
            Ibn = np.conj(Istar[bc]) * (Ubn / abs(Ubn))
            I[b2] -= Ibn
            I[n2] += Ibn

        elif star and c_connected and n_connected:

            Ucn = V[c2] - V[n2]
            Icn = np.conj(Istar[ca]) * (Ucn / abs(Ucn))
            I[c2] -= Icn
            I[n2] += Icn

        elif star and a_connected and b_connected and c_connected:

            if a2 >= 0:
                I[a2] -= np.conj(Istar[ab]) * np.exp(1j * voltage_angle_a)
            if b2 >= 0:
                I[b2] -= np.conj(Istar[bc]) * np.exp(1j * voltage_angle_b)
            if c2 >= 0:
                I[c2] -= np.conj(Istar[ca]) * np.exp(1j * voltage_angle_c)

        elif star and a_connected and b_connected:

            if a2 >= 0:
                I[a2] -= np.conj(Istar[ab]) * np.exp(1j * voltage_angle_a)
            if b2 >= 0:
                I[b2] -= np.conj(Istar[bc]) * np.exp(1j * voltage_angle_b)

        elif star and b_connected and c_connected:

            if b2 >= 0:
                I[b2] -= np.conj(Istar[bc]) * np.exp(1j * voltage_angle_b)
            if c2 >= 0:
                I[c2] -= np.conj(Istar[ca]) * np.exp(1j * voltage_angle_c)

        elif star and a_connected and c_connected:

            if a2 >= 0:
                I[a2] -= np.conj(Istar[ab]) * np.exp(1j * voltage_angle_a)
            if c2 >= 0:
                I[c2] -= np.conj(Istar[ca]) * np.exp(1j * voltage_angle_c)

        elif star and a_connected:
            if a2 >= 0:
                I[a2] -= np.conj(Istar[ab]) * np.exp(1j * voltage_angle_a)

        elif star and b_connected:
            if b2 >= 0:
                I[b2] -= np.conj(Istar[bc]) * np.exp(1j * voltage_angle_b)

        elif star and c_connected:
            if c2 >= 0:
                I[c2] -= np.conj(Istar[ca]) * np.exp(1j * voltage_angle_c)

        elif floating:

            connected_count: int = int(a2 >= 0) + int(b2 >= 0) + int(c2 >= 0)
            Vn_prev: complex = ((V[a2] if a2 >= 0 else 0j)
                                + (V[b2] if b2 >= 0 else 0j)
                                + (V[c2] if c2 >= 0 else 0j)) / max(connected_count, 1)

            if a2 >= 0 and b2 >= 0 and c2 >= 0:
                Ia, Ib, Ic, Un = floating_star_currents(V[a2], V[b2], V[c2],
                                                        Ifloating[ab], Ifloating[bc], Ifloating[ca],
                                                        Vn_prev)
            elif a2 >= 0 and b2 >= 0:
                Ia, Ib, Ic, Un = floating_star_currents(V[a2], V[b2], zero_load,
                                                        Ifloating[ab], Ifloating[bc], zero_load,
                                                        Vn_prev)
            elif b2 >= 0 and c2 >= 0:
                Ia, Ib, Ic, Un = floating_star_currents(zero_load, V[b2], V[c2],
                                                        zero_load, Ifloating[bc], Ifloating[ca],
                                                        Vn_prev)
            elif a2 >= 0 and c2 >= 0:
                Ia, Ib, Ic, Un = floating_star_currents(V[a2], zero_load, V[c2],
                                                        Ifloating[ab], zero_load, Ifloating[ca],
                                                        Vn_prev)
            else:
                Ia, Ib, Ic, Un = zero_load, zero_load, zero_load, zero_load

            if a2 >= 0:
                I[a2] -= Ia
                Un_floating[a2] = Un
            else:
                pass
            if b2 >= 0:
                I[b2] -= Ib
                Un_floating[b2] = Un
            else:
                pass
            if c2 >= 0:
                I[c2] -= Ic
                Un_floating[c2] = Un
            else:
                pass

        else:
            pass

    # Y_current_linear = np.zeros_like(I, dtype=nb.complex128)
    Y_current_linear = np.zeros_like(I, dtype=np.complex128)
    for i in range(len(V)):
        if abs(V[i]) > 1e-12:
            Y_current_linear[i] = I[i] / V[i]

    return I, Y_current_linear, Un_floating


@nb.jit(cache=True)
def compute_current_load_derivatives(bus_idx: IntVec,
                                     bus_lookup: IntVec,
                                     V: CxVec,
                                     dV: CxVec,
                                     Istar: CxVec,
                                     Idelta: CxVec,
                                     Ifloating: CxVec) -> CxVec:
    """Differentiate ``compute_current_loads`` in the direction ``dV``.

    This follows the evaluator's delta, grounded/neutral star, and floating
    star branches in the same order. For a branch voltage ``U``, its current
    is ``conj(I0) * U / |U|``; the derivative includes both the voltage change
    and the change in ``|U|``. A floating star differentiates the evaluator's
    damped secant neutral iterations, including their initial neutral guess.

    :param bus_idx: Bus index for each load.
    :param bus_lookup: Full NABC slot to retained conductor lookup.
    :param V: Retained conductor voltages.
    :param dV: Change in retained conductor voltages.
    :param Istar: Star branch-current parameters.
    :param Idelta: Delta branch-current parameters.
    :param Ifloating: Floating-star branch-current parameters.
    :return: Directional change in unscaled retained load-current injections.
    """
    n: int = len(V)
    nelm: int = len(bus_idx)
    dI: CxVec = np.zeros(n, dtype=np.complex128)
    zero_load: complex = complex(0.0, 0.0)

    for k in range(nelm):
        f: int = bus_idx[k]
        n: int = 4 * f + 0
        a: int = 4 * f + 1
        b: int = 4 * f + 2
        c: int = 4 * f + 3
        n2: int = bus_lookup[n]
        a2: int = bus_lookup[a]
        b2: int = bus_lookup[b]
        c2: int = bus_lookup[c]
        nn: int = 4 * k + 0
        ab: int = 4 * k + 1
        bc: int = 4 * k + 2
        ca: int = 4 * k + 3

        star: bool = (Istar[ab] != zero_load or Istar[bc] != zero_load or Istar[ca] != zero_load)
        floating: bool = (Ifloating[ab] != zero_load or Ifloating[bc] != zero_load or Ifloating[ca] != zero_load)
        delta: bool = (Idelta[ab] != zero_load or Idelta[bc] != zero_load or Idelta[ca] != zero_load)
        n_connected: bool = (Istar[nn] != zero_load and n2 >= 0)
        a_connected: bool = (Istar[ab] != zero_load and a2 >= 0)
        b_connected: bool = (Istar[bc] != zero_load and b2 >= 0)
        c_connected: bool = (Istar[ca] != zero_load and c2 >= 0)
        ab_connected: bool = (Idelta[ab] != zero_load)
        bc_connected: bool = (Idelta[bc] != zero_load)
        ca_connected: bool = (Idelta[ca] != zero_load)

        if delta and ab_connected and bc_connected and ca_connected:
            if a2 >= 0 and b2 >= 0 and c2 >= 0:
                Uab: complex = V[a2] - V[b2]
                Ubc: complex = V[b2] - V[c2]
                Uca: complex = V[c2] - V[a2]
                dUab: complex = dV[a2] - dV[b2]
                dUbc: complex = dV[b2] - dV[c2]
                dUca: complex = dV[c2] - dV[a2]
                Iab: complex = np.conj(Idelta[ab] / np.sqrt(3)) * Uab / abs(Uab)
                Ibc: complex = np.conj(Idelta[bc] / np.sqrt(3)) * Ubc / abs(Ubc)
                Ica: complex = np.conj(Idelta[ca] / np.sqrt(3)) * Uca / abs(Uca)
                dIab: complex = Iab * (dUab / Uab - np.real(np.conj(Uab) * dUab) / abs(Uab) ** 2)
                dIbc: complex = Ibc * (dUbc / Ubc - np.real(np.conj(Ubc) * dUbc) / abs(Ubc) ** 2)
                dIca: complex = Ica * (dUca / Uca - np.real(np.conj(Uca) * dUca) / abs(Uca) ** 2)
                dI[a2] -= dIab - dIca
                dI[b2] -= dIbc - dIab
                dI[c2] -= dIca - dIbc
            elif a2 < 0 <= b2 and c2 >= 0:
                Ubc = V[b2] - V[c2]
                dUbc = dV[b2] - dV[c2]
                Ibc = np.conj(Idelta[bc] / np.sqrt(3)) * Ubc / abs(Ubc)
                dIbc = Ibc * (dUbc / Ubc - np.real(np.conj(Ubc) * dUbc) / abs(Ubc) ** 2)
                dI[b2] -= dIbc
                dI[c2] += dIbc
            elif b2 < 0 <= a2 and c2 >= 0:
                Uca = V[c2] - V[a2]
                dUca = dV[c2] - dV[a2]
                Ica = np.conj(Idelta[ca] / np.sqrt(3)) * Uca / abs(Uca)
                dIca = Ica * (dUca / Uca - np.real(np.conj(Uca) * dUca) / abs(Uca) ** 2)
                dI[a2] += dIca
                dI[c2] -= dIca
            elif c2 < 0 <= a2 and b2 >= 0:
                Uab = V[a2] - V[b2]
                dUab = dV[a2] - dV[b2]
                Iab = np.conj(Idelta[ab] / np.sqrt(3)) * Uab / abs(Uab)
                dIab = Iab * (dUab / Uab - np.real(np.conj(Uab) * dUab) / abs(Uab) ** 2)
                dI[a2] -= dIab
                dI[b2] += dIab
            else:
                pass

        elif delta and ab_connected:
            if a2 >= 0 and b2 >= 0:
                Uab = V[a2] - V[b2]
                dUab = dV[a2] - dV[b2]
                Iab = np.conj(Idelta[ab] / np.sqrt(3)) * Uab / abs(Uab)
                dIab = Iab * (dUab / Uab - np.real(np.conj(Uab) * dUab) / abs(Uab) ** 2)
                dI[a2] -= dIab
                dI[b2] += dIab
            else:
                pass
        elif delta and bc_connected:
            if b2 >= 0 and c2 >= 0:
                Ubc = V[b2] - V[c2]
                dUbc = dV[b2] - dV[c2]
                Ibc = np.conj(Idelta[bc] / np.sqrt(3)) * Ubc / abs(Ubc)
                dIbc = Ibc * (dUbc / Ubc - np.real(np.conj(Ubc) * dUbc) / abs(Ubc) ** 2)
                dI[b2] -= dIbc
                dI[c2] += dIbc
            else:
                pass
        elif delta and ca_connected:
            if c2 >= 0 and a2 >= 0:
                Uca = V[c2] - V[a2]
                dUca = dV[c2] - dV[a2]
                Ica = np.conj(Idelta[ca] / np.sqrt(3)) * Uca / abs(Uca)
                dIca = Ica * (dUca / Uca - np.real(np.conj(Uca) * dUca) / abs(Uca) ** 2)
                dI[a2] += dIca
                dI[c2] -= dIca
            else:
                pass

        elif star and a_connected and b_connected and c_connected and n_connected:
            Uan: complex = V[a2] - V[n2]
            Ubn: complex = V[b2] - V[n2]
            Ucn: complex = V[c2] - V[n2]
            dUan: complex = dV[a2] - dV[n2]
            dUbn: complex = dV[b2] - dV[n2]
            dUcn: complex = dV[c2] - dV[n2]
            Ian: complex = np.conj(Istar[ab]) * Uan / abs(Uan)
            Ibn: complex = np.conj(Istar[bc]) * Ubn / abs(Ubn)
            Icn: complex = np.conj(Istar[ca]) * Ucn / abs(Ucn)
            dIan: complex = Ian * (dUan / Uan - np.real(np.conj(Uan) * dUan) / abs(Uan) ** 2)
            dIbn: complex = Ibn * (dUbn / Ubn - np.real(np.conj(Ubn) * dUbn) / abs(Ubn) ** 2)
            dIcn: complex = Icn * (dUcn / Ucn - np.real(np.conj(Ucn) * dUcn) / abs(Ucn) ** 2)
            dI[a2] -= dIan
            dI[b2] -= dIbn
            dI[c2] -= dIcn
            dI[n2] += dIan + dIbn + dIcn
        elif star and a_connected and b_connected and n_connected:
            Uan = V[a2] - V[n2]
            Ubn = V[b2] - V[n2]
            dUan = dV[a2] - dV[n2]
            dUbn = dV[b2] - dV[n2]
            Ian = np.conj(Istar[ab]) * Uan / abs(Uan)
            Ibn = np.conj(Istar[bc]) * Ubn / abs(Ubn)
            dIan = Ian * (dUan / Uan - np.real(np.conj(Uan) * dUan) / abs(Uan) ** 2)
            dIbn = Ibn * (dUbn / Ubn - np.real(np.conj(Ubn) * dUbn) / abs(Ubn) ** 2)
            dI[a2] -= dIan
            dI[b2] -= dIbn
            dI[n2] += dIan + dIbn
        elif star and b_connected and c_connected and n_connected:
            Ubn = V[b2] - V[n2]
            Ucn = V[c2] - V[n2]
            dUbn = dV[b2] - dV[n2]
            dUcn = dV[c2] - dV[n2]
            Ibn = np.conj(Istar[bc]) * Ubn / abs(Ubn)
            Icn = np.conj(Istar[ca]) * Ucn / abs(Ucn)
            dIbn = Ibn * (dUbn / Ubn - np.real(np.conj(Ubn) * dUbn) / abs(Ubn) ** 2)
            dIcn = Icn * (dUcn / Ucn - np.real(np.conj(Ucn) * dUcn) / abs(Ucn) ** 2)
            dI[b2] -= dIbn
            dI[c2] -= dIcn
            dI[n2] += dIbn + dIcn
        elif star and a_connected and c_connected and n_connected:
            Uan = V[a2] - V[n2]
            Ucn = V[c2] - V[n2]
            dUan = dV[a2] - dV[n2]
            dUcn = dV[c2] - dV[n2]
            Ian = np.conj(Istar[ab]) * Uan / abs(Uan)
            Icn = np.conj(Istar[ca]) * Ucn / abs(Ucn)
            dIan = Ian * (dUan / Uan - np.real(np.conj(Uan) * dUan) / abs(Uan) ** 2)
            dIcn = Icn * (dUcn / Ucn - np.real(np.conj(Ucn) * dUcn) / abs(Ucn) ** 2)
            dI[a2] -= dIan
            dI[c2] -= dIcn
            dI[n2] += dIan + dIcn
        elif star and a_connected and n_connected:
            Uan = V[a2] - V[n2]
            dUan = dV[a2] - dV[n2]
            Ian = np.conj(Istar[ab]) * Uan / abs(Uan)
            dIan = Ian * (dUan / Uan - np.real(np.conj(Uan) * dUan) / abs(Uan) ** 2)
            dI[a2] -= dIan
            dI[n2] += dIan
        elif star and b_connected and n_connected:
            Ubn = V[b2] - V[n2]
            dUbn = dV[b2] - dV[n2]
            Ibn = np.conj(Istar[bc]) * Ubn / abs(Ubn)
            dIbn = Ibn * (dUbn / Ubn - np.real(np.conj(Ubn) * dUbn) / abs(Ubn) ** 2)
            dI[b2] -= dIbn
            dI[n2] += dIbn
        elif star and c_connected and n_connected:
            Ucn = V[c2] - V[n2]
            dUcn = dV[c2] - dV[n2]
            Icn = np.conj(Istar[ca]) * Ucn / abs(Ucn)
            dIcn = Icn * (dUcn / Ucn - np.real(np.conj(Ucn) * dUcn) / abs(Ucn) ** 2)
            dI[c2] -= dIcn
            dI[n2] += dIcn

        elif star and a_connected and b_connected and c_connected:
            Uan = V[a2]
            Ubn = V[b2]
            Ucn = V[c2]
            dUan = dV[a2]
            dUbn = dV[b2]
            dUcn = dV[c2]
            Ian = np.conj(Istar[ab]) * Uan / abs(Uan)
            Ibn = np.conj(Istar[bc]) * Ubn / abs(Ubn)
            Icn = np.conj(Istar[ca]) * Ucn / abs(Ucn)
            dI[a2] -= Ian * (dUan / Uan - np.real(np.conj(Uan) * dUan) / abs(Uan) ** 2)
            dI[b2] -= Ibn * (dUbn / Ubn - np.real(np.conj(Ubn) * dUbn) / abs(Ubn) ** 2)
            dI[c2] -= Icn * (dUcn / Ucn - np.real(np.conj(Ucn) * dUcn) / abs(Ucn) ** 2)
        elif star and a_connected and b_connected:
            Uan = V[a2]
            Ubn = V[b2]
            Ian = np.conj(Istar[ab]) * Uan / abs(Uan)
            Ibn = np.conj(Istar[bc]) * Ubn / abs(Ubn)
            dI[a2] -= Ian * (dV[a2] / Uan - np.real(np.conj(Uan) * dV[a2]) / abs(Uan) ** 2)
            dI[b2] -= Ibn * (dV[b2] / Ubn - np.real(np.conj(Ubn) * dV[b2]) / abs(Ubn) ** 2)
        elif star and b_connected and c_connected:
            Ubn = V[b2]
            Ucn = V[c2]
            Ibn = np.conj(Istar[bc]) * Ubn / abs(Ubn)
            Icn = np.conj(Istar[ca]) * Ucn / abs(Ucn)
            dI[b2] -= Ibn * (dV[b2] / Ubn - np.real(np.conj(Ubn) * dV[b2]) / abs(Ubn) ** 2)
            dI[c2] -= Icn * (dV[c2] / Ucn - np.real(np.conj(Ucn) * dV[c2]) / abs(Ucn) ** 2)
        elif star and a_connected and c_connected:
            Uan = V[a2]
            Ucn = V[c2]
            Ian = np.conj(Istar[ab]) * Uan / abs(Uan)
            Icn = np.conj(Istar[ca]) * Ucn / abs(Ucn)
            dI[a2] -= Ian * (dV[a2] / Uan - np.real(np.conj(Uan) * dV[a2]) / abs(Uan) ** 2)
            dI[c2] -= Icn * (dV[c2] / Ucn - np.real(np.conj(Ucn) * dV[c2]) / abs(Ucn) ** 2)
        elif star and a_connected:
            Uan = V[a2]
            Ian = np.conj(Istar[ab]) * Uan / abs(Uan)
            dI[a2] -= Ian * (dV[a2] / Uan - np.real(np.conj(Uan) * dV[a2]) / abs(Uan) ** 2)
        elif star and b_connected:
            Ubn = V[b2]
            Ibn = np.conj(Istar[bc]) * Ubn / abs(Ubn)
            dI[b2] -= Ibn * (dV[b2] / Ubn - np.real(np.conj(Ubn) * dV[b2]) / abs(Ubn) ** 2)
        elif star and c_connected:
            Ucn = V[c2]
            Icn = np.conj(Istar[ca]) * Ucn / abs(Ucn)
            dI[c2] -= Icn * (dV[c2] / Ucn - np.real(np.conj(Ucn) * dV[c2]) / abs(Ucn) ** 2)

        elif floating:
            connected_count: int = int(a2 >= 0) + int(b2 >= 0) + int(c2 >= 0)
            Vn_prev: complex = ((V[a2] if a2 >= 0 else 0j)
                                + (V[b2] if b2 >= 0 else 0j)
                                + (V[c2] if c2 >= 0 else 0j)) / max(connected_count, 1)
            dVn_prev: complex = ((dV[a2] if a2 >= 0 else 0j)
                                 + (dV[b2] if b2 >= 0 else 0j)
                                 + (dV[c2] if c2 >= 0 else 0j)) / max(connected_count, 1)
            phase_bus: IntVec = np.array([a2, b2, c2], dtype=np.int32)
            phase_parameter: CxVec = np.array([Ifloating[ab], Ifloating[bc], Ifloating[ca]])
            active: BoolVec = np.zeros(3, dtype=np.bool_)
            present_a: bool = a2 >= 0 and abs(V[a2]) > 1e-5
            present_b: bool = b2 >= 0 and abs(V[b2]) > 1e-5
            present_c: bool = c2 >= 0 and abs(V[c2]) > 1e-5
            if present_a and present_b and present_c:
                active[:] = True
            elif present_a and present_b:
                active[0] = True
                active[1] = True
            elif present_b and present_c:
                active[1] = True
                active[2] = True
            elif present_a and present_c:
                active[0] = True
                active[2] = True
            else:
                pass

            active_current: BoolVec = np.zeros(3, dtype=np.bool_)
            for phase in range(3):
                active_current[phase] = active[phase] and abs(phase_parameter[phase]) > 1e-12
            if np.sum(active_current) == 2:
                first_magnitude: float = 0.0
                second_magnitude: float = 0.0
                for phase in range(3):
                    if active_current[phase]:
                        if first_magnitude == 0.0:
                            first_magnitude = abs(phase_parameter[phase])
                        else:
                            second_magnitude = abs(phase_parameter[phase])
                    else:
                        pass
                if abs(first_magnitude - second_magnitude) > 1e-10:
                    raise ValueError('Two-phase floating-star current magnitudes must match')
                else:
                    pass
            else:
                pass

            Vn: complex = Vn_prev
            dVn: complex = dVn_prev
            error: float = 1.0
            iteration: int = 0
            failed: bool = False
            while error > 1e-6 and iteration <= 25 and np.any(active):
                F: complex = 0j
                dF: complex = 0j
                Fd: complex = 0j
                dFd: complex = 0j
                neutral_step: complex = 1e-6 * (1.0 + 1.0j)
                for phase in range(3):
                    if active[phase]:
                        conductor: int = phase_bus[phase]
                        U: complex = V[conductor] - Vn
                        dU: complex = dV[conductor] - dVn
                        Ud: complex = U - neutral_step
                        parameter: complex = np.conj(phase_parameter[phase])
                        if abs(U) >= 1e-12:
                            current: complex = parameter * U / abs(U)
                            derivative: complex = current * (dU / U
                                                             - np.real(np.conj(U) * dU) / abs(U) ** 2)
                            F += current
                            dF += derivative
                        else:
                            pass
                        if abs(Ud) >= 1e-12:
                            moved_current: complex = parameter * Ud / abs(Ud)
                            moved_derivative: complex = moved_current * (dU / Ud
                                                                          - np.real(np.conj(Ud) * dU)
                                                                          / abs(Ud) ** 2)
                            Fd += moved_current
                            dFd += moved_derivative
                        else:
                            pass
                    else:
                        pass
                if abs(F) < 1e-9:
                    break
                else:
                    Jsec: complex = (Fd - F) / neutral_step
                    if Jsec == 0:
                        failed = True
                        break
                    else:
                        dJsec: complex = (dFd - dF) / neutral_step
                        Vn -= 0.7 * F / Jsec
                        dVn -= 0.7 * (dF / Jsec - F * dJsec / Jsec ** 2)
                        error = abs(Vn - Vn_prev)
                        iteration += 1

            if not failed:
                for phase in range(3):
                    if active[phase]:
                        conductor = phase_bus[phase]
                        U = V[conductor] - Vn
                        dU = dV[conductor] - dVn
                        if abs(U) >= 1e-12:
                            current = np.conj(phase_parameter[phase]) * U / abs(U)
                            dI[conductor] -= current * (dU / U
                                                       - np.real(np.conj(U) * dU) / abs(U) ** 2)
                        else:
                            pass
                    else:
                        pass
            else:
                pass
        else:
            pass

    return dI


@nb.jit(cache=True)
def compute_power_load_derivatives(bus_idx: IntVec,
                                     bus_lookup: IntVec,
                                     V: CxVec,
                                     dV: CxVec,
                                     Sstar: CxVec,
                                     Sfloating: CxVec,
                                     Sdelta: CxVec) -> CxVec:
    """Differentiate ``compute_power_loads`` in the direction ``dV``.

    Branch selection and terminal signs mirror the power-load evaluator. A
    branch with voltage ``U`` draws ``conj(S / U)``; its derivative is
    ``-conj(S / U) * conj(dU / U)``. For a floating star, the selected
    quadratic neutral root is differentiated before its branch currents.

    :param bus_idx: Bus index for each load.
    :param bus_lookup: Full NABC slot to retained conductor lookup.
    :param V: Retained conductor voltages.
    :param dV: Change in retained conductor voltages.
    :param Sstar: Star branch powers.
    :param Sdelta: Delta branch powers.
    :param Sfloating: Floating-star branch-power parameters.
    :return: Directional change in unscaled retained load-current injections.
    """
    n: int = len(V)
    nelm: int = len(bus_idx)
    dI: CxVec = np.zeros(n, dtype=np.complex128)
    zero_load: complex = complex(0.0, 0.0)

    for k in range(nelm):
        f: int = bus_idx[k]
        n: int = 4 * f + 0
        a: int = 4 * f + 1
        b: int = 4 * f + 2
        c: int = 4 * f + 3
        n2: int = bus_lookup[n]
        a2: int = bus_lookup[a]
        b2: int = bus_lookup[b]
        c2: int = bus_lookup[c]
        nn: int = 4 * k + 0
        ab: int = 4 * k + 1
        bc: int = 4 * k + 2
        ca: int = 4 * k + 3

        star: bool = (Sstar[ab] != zero_load or Sstar[bc] != zero_load or Sstar[ca] != zero_load)
        floating: bool = (Sfloating[ab] != zero_load or Sfloating[bc] != zero_load or Sfloating[ca] != zero_load)
        delta: bool = (Sdelta[ab] != zero_load or Sdelta[bc] != zero_load or Sdelta[ca] != zero_load)
        n_connected: bool = (Sstar[nn] != zero_load and n2 >= 0)
        a_connected: bool = (Sstar[ab] != zero_load and a2 >= 0)
        b_connected: bool = (Sstar[bc] != zero_load and b2 >= 0)
        c_connected: bool = (Sstar[ca] != zero_load and c2 >= 0)
        ab_connected: bool = (Sdelta[ab] != zero_load)
        bc_connected: bool = (Sdelta[bc] != zero_load)
        ca_connected: bool = (Sdelta[ca] != zero_load)

        if delta and ab_connected and bc_connected and ca_connected:
            if a2 >= 0 and b2 >= 0 and c2 >= 0:
                Uab: complex = V[a2] - V[b2]
                Ubc: complex = V[b2] - V[c2]
                Uca: complex = V[c2] - V[a2]
                dUab: complex = dV[a2] - dV[b2]
                dUbc: complex = dV[b2] - dV[c2]
                dUca: complex = dV[c2] - dV[a2]
                Iab: complex = np.conj(Sdelta[ab] / Uab)
                Ibc: complex = np.conj(Sdelta[bc] / Ubc)
                Ica: complex = np.conj(Sdelta[ca] / Uca)
                dIab: complex = -Iab * np.conj(dUab / Uab)
                dIbc: complex = -Ibc * np.conj(dUbc / Ubc)
                dIca: complex = -Ica * np.conj(dUca / Uca)
                dI[a2] -= dIab - dIca
                dI[b2] -= dIbc - dIab
                dI[c2] -= dIca - dIbc
            elif a2 < 0 <= b2 and c2 >= 0:
                Ubc = V[b2] - V[c2]
                dUbc = dV[b2] - dV[c2]
                Ibc = np.conj(Sdelta[bc] / Ubc)
                dIbc = -Ibc * np.conj(dUbc / Ubc)
                dI[b2] -= dIbc
                dI[c2] += dIbc
            elif b2 < 0 <= a2 and c2 >= 0:
                Uca = V[c2] - V[a2]
                dUca = dV[c2] - dV[a2]
                Ica = np.conj(Sdelta[ca] / Uca)
                dIca = -Ica * np.conj(dUca / Uca)
                dI[a2] += dIca
                dI[c2] -= dIca
            elif c2 < 0 <= a2 and b2 >= 0:
                Uab = V[a2] - V[b2]
                dUab = dV[a2] - dV[b2]
                Iab = np.conj(Sdelta[ab] / Uab)
                dIab = -Iab * np.conj(dUab / Uab)
                dI[a2] -= dIab
                dI[b2] += dIab
            else:
                pass

        elif delta and ab_connected:
            if a2 >= 0 and b2 >= 0:
                Uab = V[a2] - V[b2]
                dUab = dV[a2] - dV[b2]
                Iab = np.conj(Sdelta[ab] / Uab)
                dIab = -Iab * np.conj(dUab / Uab)
                dI[a2] -= dIab
                dI[b2] += dIab
            else:
                pass
        elif delta and bc_connected:
            if b2 >= 0 and c2 >= 0:
                Ubc = V[b2] - V[c2]
                dUbc = dV[b2] - dV[c2]
                Ibc = np.conj(Sdelta[bc] / Ubc)
                dIbc = -Ibc * np.conj(dUbc / Ubc)
                dI[b2] -= dIbc
                dI[c2] += dIbc
            else:
                pass
        elif delta and ca_connected:
            if c2 >= 0 and a2 >= 0:
                Uca = V[c2] - V[a2]
                dUca = dV[c2] - dV[a2]
                Ica = np.conj(Sdelta[ca] / Uca)
                dIca = -Ica * np.conj(dUca / Uca)
                dI[a2] += dIca
                dI[c2] -= dIca
            else:
                pass

        elif star and a_connected and b_connected and c_connected and n_connected:
            Uan: complex = V[a2] - V[n2]
            Ubn: complex = V[b2] - V[n2]
            Ucn: complex = V[c2] - V[n2]
            dUan: complex = dV[a2] - dV[n2]
            dUbn: complex = dV[b2] - dV[n2]
            dUcn: complex = dV[c2] - dV[n2]
            Ian: complex = np.conj(Sstar[ab] / Uan)
            Ibn: complex = np.conj(Sstar[bc] / Ubn)
            Icn: complex = np.conj(Sstar[ca] / Ucn)
            dIan: complex = -Ian * np.conj(dUan / Uan)
            dIbn: complex = -Ibn * np.conj(dUbn / Ubn)
            dIcn: complex = -Icn * np.conj(dUcn / Ucn)
            dI[a2] -= dIan
            dI[b2] -= dIbn
            dI[c2] -= dIcn
            dI[n2] += dIan + dIbn + dIcn
        elif star and a_connected and b_connected and n_connected:
            Uan = V[a2] - V[n2]
            Ubn = V[b2] - V[n2]
            dUan = dV[a2] - dV[n2]
            dUbn = dV[b2] - dV[n2]
            Ian = np.conj(Sstar[ab] / Uan)
            Ibn = np.conj(Sstar[bc] / Ubn)
            dIan = -Ian * np.conj(dUan / Uan)
            dIbn = -Ibn * np.conj(dUbn / Ubn)
            dI[a2] -= dIan
            dI[b2] -= dIbn
            dI[n2] += dIan + dIbn
        elif star and b_connected and c_connected and n_connected:
            Ubn = V[b2] - V[n2]
            Ucn = V[c2] - V[n2]
            dUbn = dV[b2] - dV[n2]
            dUcn = dV[c2] - dV[n2]
            Ibn = np.conj(Sstar[bc] / Ubn)
            Icn = np.conj(Sstar[ca] / Ucn)
            dIbn = -Ibn * np.conj(dUbn / Ubn)
            dIcn = -Icn * np.conj(dUcn / Ucn)
            dI[b2] -= dIbn
            dI[c2] -= dIcn
            dI[n2] += dIbn + dIcn
        elif star and a_connected and c_connected and n_connected:
            Uan = V[a2] - V[n2]
            Ucn = V[c2] - V[n2]
            dUan = dV[a2] - dV[n2]
            dUcn = dV[c2] - dV[n2]
            Ian = np.conj(Sstar[ab] / Uan)
            Icn = np.conj(Sstar[ca] / Ucn)
            dIan = -Ian * np.conj(dUan / Uan)
            dIcn = -Icn * np.conj(dUcn / Ucn)
            dI[a2] -= dIan
            dI[c2] -= dIcn
            dI[n2] += dIan + dIcn
        elif star and a_connected and n_connected:
            Uan = V[a2] - V[n2]
            dUan = dV[a2] - dV[n2]
            Ian = np.conj(Sstar[ab] / Uan)
            dIan = -Ian * np.conj(dUan / Uan)
            dI[a2] -= dIan
            dI[n2] += dIan
        elif star and b_connected and n_connected:
            Ubn = V[b2] - V[n2]
            dUbn = dV[b2] - dV[n2]
            Ibn = np.conj(Sstar[bc] / Ubn)
            dIbn = -Ibn * np.conj(dUbn / Ubn)
            dI[b2] -= dIbn
            dI[n2] += dIbn
        elif star and c_connected and n_connected:
            Ucn = V[c2] - V[n2]
            dUcn = dV[c2] - dV[n2]
            Icn = np.conj(Sstar[ca] / Ucn)
            dIcn = -Icn * np.conj(dUcn / Ucn)
            dI[c2] -= dIcn
            dI[n2] += dIcn

        elif star and a_connected and b_connected and c_connected:
            Uan = V[a2]
            Ubn = V[b2]
            Ucn = V[c2]
            dUan = dV[a2]
            dUbn = dV[b2]
            dUcn = dV[c2]
            Ian = np.conj(Sstar[ab] / Uan)
            Ibn = np.conj(Sstar[bc] / Ubn)
            Icn = np.conj(Sstar[ca] / Ucn)
            dI[a2] += Ian * np.conj(dUan / Uan)
            dI[b2] += Ibn * np.conj(dUbn / Ubn)
            dI[c2] += Icn * np.conj(dUcn / Ucn)
        elif star and a_connected and b_connected:
            Uan = V[a2]
            Ubn = V[b2]
            Ian = np.conj(Sstar[ab] / Uan)
            Ibn = np.conj(Sstar[bc] / Ubn)
            dI[a2] += Ian * np.conj(dV[a2] / Uan)
            dI[b2] += Ibn * np.conj(dV[b2] / Ubn)
        elif star and b_connected and c_connected:
            Ubn = V[b2]
            Ucn = V[c2]
            Ibn = np.conj(Sstar[bc] / Ubn)
            Icn = np.conj(Sstar[ca] / Ucn)
            dI[b2] += Ibn * np.conj(dV[b2] / Ubn)
            dI[c2] += Icn * np.conj(dV[c2] / Ucn)
        elif star and a_connected and c_connected:
            Uan = V[a2]
            Ucn = V[c2]
            Ian = np.conj(Sstar[ab] / Uan)
            Icn = np.conj(Sstar[ca] / Ucn)
            dI[a2] += Ian * np.conj(dV[a2] / Uan)
            dI[c2] += Icn * np.conj(dV[c2] / Ucn)
        elif star and a_connected:
            Uan = V[a2]
            Ian = np.conj(Sstar[ab] / Uan)
            dI[a2] += Ian * np.conj(dV[a2] / Uan)
        elif star and b_connected:
            Ubn = V[b2]
            Ibn = np.conj(Sstar[bc] / Ubn)
            dI[b2] += Ibn * np.conj(dV[b2] / Ubn)
        elif star and c_connected:
            Ucn = V[c2]
            Icn = np.conj(Sstar[ca] / Ucn)
            dI[c2] += Icn * np.conj(dV[c2] / Ucn)

        elif floating:
            if a2 >= 0 and b2 >= 0 and c2 >= 0:
                Ua: complex = V[a2]
                Ub: complex = V[b2]
                Uc: complex = V[c2]
                dUa: complex = dV[a2]
                dUb: complex = dV[b2]
                dUc: complex = dV[c2]
                Sa: complex = Sfloating[ab]
                Sb: complex = Sfloating[bc]
                Sc: complex = Sfloating[ca]
                Ia, Ib, Ic, Un = floating_star_powers(
                    Ua=Ua,
                    Ub=Ub,
                    Uc=Uc,
                    Sa=Sa,
                    Sb=Sb,
                    Sc=Sc)
            elif a2 >= 0 and b2 >= 0:
                Ua = V[a2]
                Ub = V[b2]
                Uc = zero_load
                dUa = dV[a2]
                dUb = dV[b2]
                dUc = zero_load
                Sa = Sfloating[ab]
                Sb = Sfloating[bc]
                Sc = zero_load
                Ia, Ib, Ic, Un = floating_star_powers(
                    Ua=Ua,
                    Ub=Ub,
                    Uc=Uc,
                    Sa=Sa,
                    Sb=Sb,
                    Sc=Sc)
            elif b2 >= 0 and c2 >= 0:
                Ua = zero_load
                Ub = V[b2]
                Uc = V[c2]
                dUa = zero_load
                dUb = dV[b2]
                dUc = dV[c2]
                Sa = zero_load
                Sb = Sfloating[bc]
                Sc = Sfloating[ca]
                Ia, Ib, Ic, Un = floating_star_powers(
                    Ua=Ua,
                    Ub=Ub,
                    Uc=Uc,
                    Sa=Sa,
                    Sb=Sb,
                    Sc=Sc)
            elif a2 >= 0 and c2 >= 0:
                Ua = V[a2]
                Ub = zero_load
                Uc = V[c2]
                dUa = dV[a2]
                dUb = zero_load
                dUc = dV[c2]
                Sa = Sfloating[ab]
                Sb = zero_load
                Sc = Sfloating[ca]
                Ia, Ib, Ic, Un = floating_star_powers(
                    Ua=Ua,
                    Ub=Ub,
                    Uc=Uc,
                    Sa=Sa,
                    Sb=Sb,
                    Sc=Sc)
            else:
                Ua = zero_load
                Ub = zero_load
                Uc = zero_load
                dUa = zero_load
                dUb = zero_load
                dUc = zero_load
                Sa = zero_load
                Sb = zero_load
                Sc = zero_load
                Ia, Ib, Ic, Un = zero_load, zero_load, zero_load, zero_load

            # The selected neutral root satisfies A*Un**2 + B*Un + C = 0.
            A: complex = Sa + Sb + Sc
            if abs(A) <= abs(complex(1e-10, 1e-10)):
                A = complex(1e-10, 1e-10)
            else:
                pass
            B: complex = -(Sa * (Ub + Uc) + Sb * (Ua + Uc) + Sc * (Ua + Ub))
            dB: complex = -(Sa * (dUb + dUc) + Sb * (dUa + dUc) + Sc * (dUa + dUb))
            dC: complex = (Sa * (dUb * Uc + Ub * dUc)
                           + Sb * (dUa * Uc + Ua * dUc)
                           + Sc * (dUa * Ub + Ua * dUb))
            if Un != 0j and 2.0 * A * Un + B != 0j:
                dUn: complex = -(dB * Un + dC) / (2.0 * A * Un + B)
            else:
                dUn = zero_load

            if a2 >= 0 and abs(Ua) > abs(complex(1e-10, 1e-10)) and abs(Ua - Un) > abs(complex(1e-10, 1e-10)):
                dI[a2] += Ia * np.conj((dUa - dUn) / (Ua - Un))
            else:
                pass
            if b2 >= 0 and abs(Ub) > abs(complex(1e-10, 1e-10)) and abs(Ub - Un) > abs(complex(1e-10, 1e-10)):
                dI[b2] += Ib * np.conj((dUb - dUn) / (Ub - Un))
            else:
                pass
            if c2 >= 0 and abs(Uc) > abs(complex(1e-10, 1e-10)) and abs(Uc - Un) > abs(complex(1e-10, 1e-10)):
                dI[c2] += Ic * np.conj((dUc - dUn) / (Uc - Un))
            else:
                pass
        else:
            pass

    return dI

@nb.njit(cache=True)
def exp_branch_current(Snom: complex, Va: complex, Vb: complex, scale: float,
                       alpha: float, beta: float) -> complex:
    """Compute exponential load branch current ``conj(S(V) / (Va - Vb))``.

    :param Snom: Nominal complex branch power in MVA.
    :param Va: From-terminal complex voltage in pu.
    :param Vb: To-terminal complex voltage in pu.
    :param scale: Nominal voltage magnitude base (1.0 for star, sqrt(3) for delta).
    :param alpha: Active power voltage exponent.
    :param beta: Reactive power voltage exponent.
    :return: Complex branch current leaving Va toward Vb.
    """
    U: complex = Va - Vb
    if U == 0.0:
        return 1e20 + 0.0j
    else:
        r: float = abs(U)
        vm: float = max(r / scale, 1e-6)
        S_eff: complex = complex(Snom.real * (vm ** alpha), Snom.imag * (vm ** beta))
        return np.conj(S_eff / U)


@nb.njit(cache=True)
def exp_branch_derivative(Snom: complex, Va: complex, Vb: complex, dVa: complex, dVb: complex,
                          scale: float, alpha: float, beta: float) -> complex:
    """Differentiate ``exp_branch_current`` in the direction ``(dVa, dVb)``.

    :param Snom: Nominal complex branch power in MVA.
    :param Va: From-terminal complex voltage in pu.
    :param Vb: To-terminal complex voltage in pu.
    :param dVa: Directional change in Va.
    :param dVb: Directional change in Vb.
    :param scale: Nominal voltage magnitude base (1.0 for star, sqrt(3) for delta).
    :param alpha: Active power voltage exponent.
    :param beta: Reactive power voltage exponent.
    :return: Directional derivative of branch current.
    """
    U: complex = Va - Vb
    if U == 0.0:
        return 0.0j
    else:
        dU: complex = dVa - dVb
        r: float = abs(U)
        vm_raw: float = r / scale
        if vm_raw > 1e-6:
            vm: float = vm_raw
            dr_over_r: float = (U.real * dU.real + U.imag * dU.imag) / (r * r)
            dS: complex = complex(Snom.real * alpha * (vm ** alpha) * dr_over_r,
                                  Snom.imag * beta * (vm ** beta) * dr_over_r)
        else:
            vm = 1e-6
            dS = 0.0j
        S_eff: complex = complex(Snom.real * (vm ** alpha), Snom.imag * (vm ** beta))
        return np.conj(dS / U) - np.conj(S_eff / U) * np.conj(dU / U)


@nb.njit(cache=True)
def compute_exponential_loads(bus_idx: IntVec, bus_lookup: IntVec, V: CxVec,
                              Sstar: CxVec, Sdelta: CxVec, alpha: Vec, beta: Vec) -> CxVec:
    """Accumulate three-phase exponential load current injections in retained NABC order.

    :param bus_idx: Bus index for each exponential load.
    :param bus_lookup: Full NABC slot to retained conductor lookup.
    :param V: Retained conductor voltages.
    :param Sstar: Star branch nominal powers in MVA.
    :param Sdelta: Delta branch nominal powers in MVA.
    :param alpha: Active power voltage exponents.
    :param beta: Reactive power voltage exponents.
    :return: Unscaled retained load-current injections.
    """
    I: CxVec = np.zeros(len(V), dtype=np.complex128)
    zero_load: complex = 0.0 + 0.0j
    sqrt3: float = np.sqrt(3.0)
    for k in range(len(bus_idx)):
        f: int = bus_idx[k]
        n2: int = bus_lookup[4 * f + 0]
        a2: int = bus_lookup[4 * f + 1]
        b2: int = bus_lookup[4 * f + 2]
        c2: int = bus_lookup[4 * f + 3]
        nn: int = 4 * k + 0
        ab: int = 4 * k + 1
        bc: int = 4 * k + 2
        ca: int = 4 * k + 3
        al: float = alpha[k]
        be: float = beta[k]
        if Sdelta[ab] != zero_load and a2 >= 0 and b2 >= 0:
            Iab: complex = exp_branch_current(Sdelta[ab], V[a2], V[b2], sqrt3, al, be)
            I[a2] -= Iab
            I[b2] += Iab
        else:
            pass
        if Sdelta[bc] != zero_load and b2 >= 0 and c2 >= 0:
            Ibc: complex = exp_branch_current(Sdelta[bc], V[b2], V[c2], sqrt3, al, be)
            I[b2] -= Ibc
            I[c2] += Ibc
        else:
            pass
        if Sdelta[ca] != zero_load and c2 >= 0 and a2 >= 0:
            Ica: complex = exp_branch_current(Sdelta[ca], V[c2], V[a2], sqrt3, al, be)
            I[c2] -= Ica
            I[a2] += Ica
        else:
            pass
        has_n: bool = Sstar[nn] != zero_load and n2 >= 0
        vn: complex = V[n2] if has_n else 0.0j
        if Sstar[ab] != zero_load and a2 >= 0:
            Ia: complex = exp_branch_current(Sstar[ab], V[a2], vn, 1.0, al, be)
            I[a2] -= Ia
            if has_n:
                I[n2] += Ia
            else:
                pass
        else:
            pass
        if Sstar[bc] != zero_load and b2 >= 0:
            Ib: complex = exp_branch_current(Sstar[bc], V[b2], vn, 1.0, al, be)
            I[b2] -= Ib
            if has_n:
                I[n2] += Ib
            else:
                pass
        else:
            pass
        if Sstar[ca] != zero_load and c2 >= 0:
            Ic: complex = exp_branch_current(Sstar[ca], V[c2], vn, 1.0, al, be)
            I[c2] -= Ic
            if has_n:
                I[n2] += Ic
            else:
                pass
        else:
            pass
    return I


@nb.njit(cache=True)
def exponential_load_derivative_blocks(nbus: int, bus_idx: IntVec, bus_lookup: IntVec, V: CxVec,
                                       Sstar: CxVec, Sdelta: CxVec, alpha: Vec, beta: Vec,
                                       scale: float) -> Tuple[np.ndarray, np.ndarray]:
    """Compute per-bus 4x4 polar voltage derivative tensors for exponential loads.

    :param nbus: Number of buses in the AC circuit.
    :param bus_idx: Bus index for each exponential load.
    :param bus_lookup: Full NABC slot to retained conductor lookup.
    :param V: Retained conductor voltages.
    :param Sstar: Star branch nominal powers in MVA.
    :param Sdelta: Delta branch nominal powers in MVA.
    :param alpha: Active power voltage exponents.
    :param beta: Reactive power voltage exponents.
    :param scale: Three-phase to system-base current conversion (3.0 / Sbase).
    :return: Angle and magnitude derivative tensors of shape ``(nbus, 4, 4)``.
    """
    d_va: np.ndarray = np.zeros((nbus, 4, 4), dtype=np.complex128)
    d_vm: np.ndarray = np.zeros((nbus, 4, 4), dtype=np.complex128)
    zero_load: complex = 0.0 + 0.0j
    sqrt3: float = np.sqrt(3.0)
    Vm: Vec = np.abs(V)
    for k in range(len(bus_idx)):
        f: int = bus_idx[k]
        conds: IntVec = np.array([bus_lookup[4 * f + 0], bus_lookup[4 * f + 1],
                                  bus_lookup[4 * f + 2], bus_lookup[4 * f + 3]])
        nn: int = 4 * k + 0
        ab: int = 4 * k + 1
        bc: int = 4 * k + 2
        ca: int = 4 * k + 3
        al: float = alpha[k]
        be: float = beta[k]
        has_n: bool = Sstar[nn] != zero_load and conds[0] >= 0
        vn: complex = V[conds[0]] if has_n else 0.0j
        for col_p in range(4):
            c_idx: int = conds[col_p]
            if c_idx >= 0:
                dV_dir: CxVec = np.zeros(4, dtype=np.complex128)
                for mode in range(2):
                    dV_dir[col_p] = 1j * V[c_idx] if mode == 0 else V[c_idx] / Vm[c_idx]
                    d_local: CxVec = np.zeros(4, dtype=np.complex128)
                    if Sdelta[ab] != zero_load and conds[1] >= 0 and conds[2] >= 0:
                        dIab: complex = exp_branch_derivative(
                            Sdelta[ab], V[conds[1]], V[conds[2]], dV_dir[1], dV_dir[2], sqrt3, al, be)
                        d_local[1] -= dIab
                        d_local[2] += dIab
                    else:
                        pass
                    if Sdelta[bc] != zero_load and conds[2] >= 0 and conds[3] >= 0:
                        dIbc: complex = exp_branch_derivative(
                            Sdelta[bc], V[conds[2]], V[conds[3]], dV_dir[2], dV_dir[3], sqrt3, al, be)
                        d_local[2] -= dIbc
                        d_local[3] += dIbc
                    else:
                        pass
                    if Sdelta[ca] != zero_load and conds[3] >= 0 and conds[1] >= 0:
                        dIca: complex = exp_branch_derivative(
                            Sdelta[ca], V[conds[3]], V[conds[1]], dV_dir[3], dV_dir[1], sqrt3, al, be)
                        d_local[3] -= dIca
                        d_local[1] += dIca
                    else:
                        pass
                    dvn: complex = dV_dir[0] if has_n else 0.0j
                    if Sstar[ab] != zero_load and conds[1] >= 0:
                        dIa: complex = exp_branch_derivative(
                            Sstar[ab], V[conds[1]], vn, dV_dir[1], dvn, 1.0, al, be)
                        d_local[1] -= dIa
                        if has_n:
                            d_local[0] += dIa
                        else:
                            pass
                    else:
                        pass
                    if Sstar[bc] != zero_load and conds[2] >= 0:
                        dIb: complex = exp_branch_derivative(
                            Sstar[bc], V[conds[2]], vn, dV_dir[2], dvn, 1.0, al, be)
                        d_local[2] -= dIb
                        if has_n:
                            d_local[0] += dIb
                        else:
                            pass
                    else:
                        pass
                    if Sstar[ca] != zero_load and conds[3] >= 0:
                        dIc: complex = exp_branch_derivative(
                            Sstar[ca], V[conds[3]], vn, dV_dir[3], dvn, 1.0, al, be)
                        d_local[3] -= dIc
                        if has_n:
                            d_local[0] += dIc
                        else:
                            pass
                    else:
                        pass
                    for row_p in range(4):
                        if conds[row_p] >= 0:
                            if mode == 0:
                                d_va[f, row_p, col_p] += scale * d_local[row_p]
                            else:
                                d_vm[f, row_p, col_p] += scale * d_local[row_p]
                        else:
                            pass
            else:
                pass
    return d_va, d_vm


@nb.njit(cache=True)
def calc_current(Sdelta: complex, Va: complex, Vb: complex):
    """
    Performs I = conj(S / (Va - Vb))
    :param Sdelta:
    :param Va:
    :param Vb:
    :return:
    """
    dV = Va - Vb
    if dV != 0.0:
        return np.conj(Sdelta / dV)
    else:
        return 1e20


@nb.jit(cache=True)
def compute_power_loads(bus_idx: IntVec,
                        bus_lookup: IntVec,
                        V: CxVec,
                        Sstar: CxVec,
                        Sfloating: CxVec,
                        Sdelta: CxVec) -> Tuple[CxVec, CxVec, CxVec]:
    """Accumulate constant-power load injections in retained NABC order.

    :param bus_idx: Bus index for each load.
    :param bus_lookup: Full NABC slot to retained conductor lookup.
    :param V: Retained conductor voltages.
    :param Sstar: Star branch powers.
    :param Sfloating: Floating-star branch powers.
    :param Sdelta: Delta branch powers.
    :return: Injection currents, linearized admittances, and floating neutral voltages.
    """
    n = len(V)
    nelm = len(bus_idx)

    # I = np.zeros(n, dtype=nb.complex128)
    I = np.zeros(n, dtype=np.complex128)

    # zero_load = nb.complex128(0.0)
    zero_load = 0.0 + 0.0j

    # Un_floating = np.zeros(len(V), dtype=nb.complex128)
    Un_floating = np.zeros(len(V), dtype=np.complex128)

    for k in range(nelm):

        f = bus_idx[k]

        n = 4 * f + 0
        a = 4 * f + 1
        b = 4 * f + 2
        c = 4 * f + 3

        n2 = bus_lookup[n]
        a2 = bus_lookup[a]
        b2 = bus_lookup[b]
        c2 = bus_lookup[c]

        nn = 4 * k + 0
        ab = 4 * k + 1
        bc = 4 * k + 2
        ca = 4 * k + 3

        star = (Sstar[ab] != zero_load or Sstar[bc] != zero_load or Sstar[ca] != zero_load)
        floating = (Sfloating[ab] != zero_load or Sfloating[bc] != zero_load or Sfloating[ca] != zero_load)
        delta = (Sdelta[ab] != zero_load or Sdelta[bc] != zero_load or Sdelta[ca] != zero_load)

        n_connected = (Sstar[nn] != zero_load and n2 >= 0)
        a_connected = (Sstar[ab] != zero_load and a2 >= 0)
        b_connected = (Sstar[bc] != zero_load and b2 >= 0)
        c_connected = (Sstar[ca] != zero_load and c2 >= 0)

        ab_connected = (Sdelta[ab] != zero_load)
        bc_connected = (Sdelta[bc] != zero_load)
        ca_connected = (Sdelta[ca] != zero_load)

        if delta and ab_connected and bc_connected and ca_connected:

            if a2 >= 0 and b2 >= 0 and c2 >= 0:
                I[a2] -= calc_current(Sdelta[ab],V[a2], V[b2])
                I[a2] -= calc_current(Sdelta[ca],V[a2], V[c2])
                I[b2] -= calc_current(Sdelta[ab],V[b2], V[a2])
                I[b2] -= calc_current(Sdelta[bc],V[b2], V[c2])
                I[c2] -= calc_current(Sdelta[bc],V[c2], V[b2])
                I[c2] -= calc_current(Sdelta[ca],V[c2], V[a2])

            elif a2 < 0 <= b2 and c2 >= 0:
                I[b2] -= calc_current(Sdelta[bc], V[b2], V[c2])
                I[c2] -= calc_current(Sdelta[bc], V[c2], V[b2])

            elif b2 < 0 <= a2 and c2 >= 0:
                I[a2] -= calc_current(Sdelta[ca], V[a2], V[c2])
                I[c2] -= calc_current(Sdelta[ca], V[c2], V[a2])

            elif c2 < 0 <= a2 and b2 >= 0:
                I[a2] -= calc_current(Sdelta[ab], V[a2], V[b2])
                I[b2] -= calc_current(Sdelta[ab], V[b2], V[a2])

        elif delta and ab_connected:

            if a2 >= 0 and b2 >= 0:
                I[a2] -= calc_current(Sdelta[ab], V[a2], V[b2])
                I[b2] -= calc_current(Sdelta[ab], V[b2], V[a2])
            else:
                pass

        elif delta and bc_connected:

            if b2 >= 0 and c2 >= 0:
                I[b2] -= calc_current(Sdelta[bc], V[b2], V[c2])
                I[c2] -= calc_current(Sdelta[bc], V[c2], V[b2])
            else:
                pass

        elif delta and ca_connected:

            if c2 >= 0 and a2 >= 0:
                I[c2] -= calc_current(Sdelta[ca], V[c2], V[a2])
                I[a2] -= calc_current(Sdelta[ca], V[a2], V[c2])
            else:
                pass

        elif star and a_connected and b_connected and c_connected and n_connected:

            Ian = calc_current(Sstar[ab], V[a2], V[n2])
            Ibn = calc_current(Sstar[bc], V[b2], V[n2])
            Icn = calc_current(Sstar[ca], V[c2], V[n2])

            I[a2] -= Ian
            I[b2] -= Ibn
            I[c2] -= Icn
            I[n2] += (Ian + Ibn + Icn)

        elif star and a_connected and b_connected and n_connected:

            Ian = calc_current(Sstar[ab], V[a2], V[n2])
            Ibn = calc_current(Sstar[bc], V[b2], V[n2])

            I[a2] -= Ian
            I[b2] -= Ibn
            I[n2] += (Ian + Ibn)

        elif star and b_connected and c_connected and n_connected:

            Ibn = calc_current(Sstar[bc], V[b2], V[n2])
            Icn = calc_current(Sstar[ca], V[c2], V[n2])

            I[b2] -= Ibn
            I[c2] -= Icn
            I[n2] += (Ibn + Icn)

        elif star and a_connected and c_connected and n_connected:

            Ian = calc_current(Sstar[ab], V[a2], V[n2])
            Icn = calc_current(Sstar[ca], V[c2], V[n2])

            I[a2] -= Ian
            I[c2] -= Icn
            I[n2] += (Ian + Icn)

        elif star and a_connected and n_connected:

            Ian = calc_current(Sstar[ab], V[a2], V[n2])
            I[a2] -= Ian
            I[n2] += Ian

        elif star and b_connected and n_connected:

            Ibn = calc_current(Sstar[bc], V[b2], V[n2])
            I[b2] -= Ibn
            I[n2] += Ibn

        elif star and c_connected and n_connected:

            Icn = calc_current(Sstar[ca], V[c2], V[n2])
            I[c2] -= Icn
            I[n2] += Icn

        elif star and a_connected and b_connected and c_connected:

            if a2 >= 0:
                I[a2] -= np.conj(Sstar[ab] / (V[a2]))
            if b2 >= 0:
                I[b2] -= np.conj(Sstar[bc] / (V[b2]))
            if c2 >= 0:
                I[c2] -= np.conj(Sstar[ca] / (V[c2]))

        elif star and a_connected and b_connected:

            if a2 >= 0:
                I[a2] -= np.conj(Sstar[ab] / (V[a2]))
            if b2 >= 0:
                I[b2] -= np.conj(Sstar[bc] / (V[b2]))

        elif star and b_connected and c_connected:

            if b2 >= 0:
                I[b2] -= np.conj(Sstar[bc] / (V[b2]))
            if c2 >= 0:
                I[c2] -= np.conj(Sstar[ca] / (V[c2]))

        elif star and a_connected and c_connected:

            if a2 >= 0:
                I[a2] -= np.conj(Sstar[ab] / (V[a2]))
            if c2 >= 0:
                I[c2] -= np.conj(Sstar[ca] / (V[c2]))

        elif star and a_connected:
            if a2 >= 0:
                I[a2] -= np.conj(Sstar[ab] / (V[a2]))

        elif star and b_connected:
            if b2 >= 0:
                I[b2] -= np.conj(Sstar[bc] / (V[b2]))

        elif star and c_connected:
            if c2 >= 0:
                I[c2] -= np.conj(Sstar[ca] / (V[c2]))

        elif floating:

            if a2 >= 0 and b2 >= 0 and c2 >= 0:
                Ia, Ib, Ic, Un = floating_star_powers(V[a2], V[b2], V[c2],
                                                      Sfloating[ab], Sfloating[bc], Sfloating[ca])
                I[a2] -= Ia
                I[b2] -= Ib
                I[c2] -= Ic

            elif a2 >= 0 and b2 >= 0:
                Ia, Ib, Ic, Un = floating_star_powers(V[a2], V[b2], zero_load,
                                                      Sfloating[ab], Sfloating[bc], zero_load)
                I[a2] -= Ia
                I[b2] -= Ib

            elif b2 >= 0 and c2 >= 0:
                Ia, Ib, Ic, Un = floating_star_powers(zero_load, V[b2], V[c2],
                                                      zero_load, Sfloating[bc], Sfloating[ca])
                I[b2] -= Ib
                I[c2] -= Ic

            elif a2 >= 0 and c2 >= 0:
                Ia, Ib, Ic, Un = floating_star_powers(V[a2], zero_load, V[c2],
                                                      Sfloating[ab], zero_load, Sfloating[ca])
                I[a2] -= Ia
                I[c2] -= Ic

            else:
                Un = zero_load

            if a2 >= 0:
                Un_floating[a2] = Un
            else:
                pass
            if b2 >= 0:
                Un_floating[b2] = Un
            else:
                pass
            if c2 >= 0:
                Un_floating[c2] = Un
            else:
                pass

        else:
            pass

    # Y_power_linear = np.zeros_like(I, dtype=nb.complex128)
    Y_power_linear = np.zeros_like(I, dtype=np.complex128)
    for i in range(len(V)):
        if abs(V[i]) > 1e-12:
            Y_power_linear[i] = I[i] / V[i]

    return I, Y_power_linear, Un_floating


@nb.jit(cache=True)
def expand3ph(x: np.ndarray) -> np.ndarray:
    """
    Expands a numpy array to 3-pase copying the same values
    :param x:
    :return:
    """
    n = len(x)
    idx4 = np.array([0, 1, 2, 3])
    x4 = np.zeros(4 * n, dtype=x.dtype)

    for k in range(n):
        x4[4 * k + idx4] = x[k]
    return x4


@nb.jit(cache=True)
def slice_indices(pq: IntVec, bus_lookup: IntVec) -> IntVec:
    """
    Slice the indices based on the bus_lookup
    :param pq: original bus indices
    :param bus_lookup: mapping between original and sliced bus indices
    :return:
    """

    max_nnz = len(pq)
    vec = np.zeros(max_nnz, dtype=nb.int64)
    counter = 0
    for pq_idx in pq:
        val = bus_lookup[pq_idx]
        if val > -1:
            vec[counter] = val
            counter += 1

    return vec[:counter]


@nb.jit(cache=True)
def expand_indices_3ph(x: np.ndarray) -> np.ndarray:
    """
    Expands a numpy array to 3-pase copying the same values
    :param x:
    :return:
    """
    n = len(x)
    idx4 = np.array([0, 1, 2, 3])
    x4 = np.zeros(4 * n, dtype=nb.int64)

    for k in range(n):
        x4[4 * k + idx4] = 4 * x[k] + idx4

    return x4


@nb.jit(cache=True)
def expand_slice_indices_3ph(x: np.ndarray, bus_lookup: IntVec) -> np.ndarray:
    """
    Expands and slices a numpy array to 3-phase copying the same values
    :param x:
    :param bus_lookup:
    :return:
    """
    x3 = expand_indices_3ph(x)

    x3_final = slice_indices(x3, bus_lookup)
    return np.sort(x3_final)


@nb.jit(cache=True)
def expandVoltage3ph(V0: CxVec) -> CxVec:
    """
    Expands a numpy array to 3-pase copying the same values
    :param V0: array of bus voltages in positive sequence
    :return: Array of three-phase voltages in 3-phase ABC
    """
    n = len(V0)
    idx4 = np.array([0, 1, 2, 3], dtype=nb.int64)

    angles = np.array([0, 0, -2 * np.pi / 3, 2 * np.pi / 3], dtype=nb.float64)

    Vm = np.abs(V0)
    Va = np.angle(V0)
    x4 = np.zeros(4 * n, dtype=nb.complex128)

    for k in range(n):
        x4[4 * k] = 1e-4 * np.exp(1j * Va[k])
        x4[4 * k + idx4[1:]] = Vm[k] * np.exp(1j * (Va[k] + angles[1:]))

    return x4


@nb.jit(cache=True)
def expand_magnitudes(magnitude: CxVec, lookup: IntVec) -> CxVec:
    """
    Expands the masked magnitude using the lookup saving zeros where the lookup is -1,
    which means that this bus did not exist, and it was previously eliminated.
    :param magnitude: The magnitude to expand, for instance, the voltage vector at each bus
    :param lookup: The vector which contains the information about the existing and eliminated buses
    :return: magnitude_expanded
    """
    n_buses_total = len(lookup)
    magnitude_expanded = np.zeros(n_buses_total, dtype=nb.complex128)
    for i, value in enumerate(lookup):
        if value < 0:
            magnitude_expanded[i] = nb.complex128(0.0)
        else:
            magnitude_expanded[i] = magnitude[value]

    return magnitude_expanded


@nb.jit(cache=True)
def expand_matrix(magnitude: np.ndarray, lookup: IntVec) -> CxMat:
    """
    Expands a matrix by adding zero rows and columns based on the lookup indices.
    If a lookup value is negative, the corresponding row and column in the matrix
    will be replaced by zeros.

    :param magnitude: 2D numpy array (matrix to expand)
    :param lookup: List of indices for lookup
    :return: Expanded matrix with zeros in the rows and columns where lookup values are negative
    """
    n_buses_total = len(lookup)

    # Initialize the expanded matrix as a zero matrix of the same size as the lookup
    magnitude_expanded = np.zeros((n_buses_total, n_buses_total), dtype=nb.complex128)

    for i, value in enumerate(lookup):
        if value >= 0:
            # Assign the value from the original matrix to the expanded matrix
            magnitude_expanded[i, i] = magnitude[value, value]
        # Else, the row and column for that index will already be zeros by default.

    return magnitude_expanded


def passive_neutral_reduction(nc: NumericalCircuit, ybus: csc_matrix,
                              mask: BoolVec, converter_buses: IntVec | None = None) -> Tuple[IntVec, csc_matrix | None]:
    """Eliminate linear, zero-injection conductors by exact Schur reduction.

    The voltage map reconstructs eliminated voltages without adding a ground or
    constraining a phase common mode. Singular blocks remain explicit.

    :param nc: Compiled network and nonlinear injection connections.
    :param ybus: Admittance matrix after removing absent or grounded conductors.
    :param mask: Full NABC conductor mask corresponding to ybus.
    :param converter_buses: AC buses attached to external converter equations.
    :return: Retained indices and optional full-voltage reconstruction matrix.
    """
    candidates: BoolVec = np.flatnonzero(mask) % 4 == 0
    protected: BoolVec = np.zeros(nc.nbus, dtype=bool)
    # Explicit star P/I loads need their neutral voltage during each iteration.
    for k in range(nc.load_data.nelm):
        if nc.load_data.S3_star[4 * k] != 0 or nc.load_data.I3_star[4 * k] != 0:
            protected[nc.load_data.bus_idx[k]] = True
        else:
            pass
    candidates &= ~np.repeat(protected, 4)[mask]
    neutral_candidates: BoolVec = candidates.copy()
    # Device presence matters: cancelling scheduled powers do not make a bus passive.
    protected = ((nc.bus_data.bus_types != BusMode.PQ_tpe.value)
                 | nc.bus_data.is_vm_controlled | nc.bus_data.is_va_controlled)
    if converter_buses is not None:
        protected[converter_buses] = True
    else:
        pass
    for data in (nc.load_data, nc.generator_data, nc.battery_data, nc.shunt_data):
        protected[data.bus_idx[data.active.astype(bool)]] = True
    for data in (nc.generator_data, nc.battery_data, nc.shunt_data):
        remote: IntVec = data.controllable_bus_idx[data.active.astype(bool)]
        protected[remote[remote >= 0]] = True
    for data in (nc.hvdc_data, nc.converter_data):
        active: BoolVec = data.active.astype(bool)
        protected[data.F[active]] = True
        protected[data.T[active]] = True
    lookup: IntVec = lookup_from_mask(mask)
    for bus in np.flatnonzero(~protected):
        phases: IntVec = lookup[4 * bus + np.arange(1, 4)]
        if np.all(phases >= 0):
            # Keep a local free common mode explicit for reference handling.
            local_block: CxMat = ybus[phases, :][:, phases].toarray()
            if np.linalg.matrix_rank(local_block,
                    tol=32 * np.finfo(float).eps * np.max(abs(local_block))) == 3:
                candidates[phases] = True
            else:
                pass
        else:
            pass
    # If a phase group is singular, preserve the previous neutral-only reduction.
    for selection in (candidates, neutral_candidates):
        keep: IntVec = np.flatnonzero(~selection)
        eliminated: IntVec = np.flatnonzero(selection)
        if len(eliminated) == 0:
            return keep, None
        else:
            pass
        internal_block: csc_matrix = ybus[eliminated, :][:, eliminated].tocsc()
        scale: Vec = np.asarray(abs(internal_block).max(axis=1).toarray()).ravel()
        if np.all(scale > 0) and np.all(np.isfinite(scale)):
            scaling: csc_matrix = diags(1.0 / scale, format='csc')
            try:
                factor: SuperLU = splu(scaling @ internal_block)
                # Individually invertible buses may form a singular floating
                # group. Roundoff pivots retain the explicit physical problem.
                valid: bool = np.all(abs(factor.U.diagonal()) > 32 * np.finfo(float).eps * len(eliminated)
                    * max(1.0, np.max(abs(factor.U.data))))
                if valid:
                    coupling: csc_matrix = (scaling @ ybus[eliminated, :][:, keep]).tocsc()
                    boundary: IntVec = np.flatnonzero(np.diff(coupling.indptr))
                    # Only connected retained columns need a dense solve workspace.
                    response: CxMat = -factor.solve(coupling[:, boundary].toarray())
                    lift: lil_matrix = lil_matrix((ybus.shape[0], len(keep)), dtype=complex)
                    lift[keep, np.arange(len(keep))] = 1.0
                    lift[np.ix_(eliminated, boundary)] = response
                    return keep, lift.tocsc()
                else:
                    pass
            except RuntimeError:
                pass
            else:
                pass
        else:
            pass
    return np.arange(ybus.shape[0]), None


def include_local_couplings_in_ybus_pattern(ybus: csc_matrix,
                                             bus_lookup: IntVec) -> csc_matrix:
    """Store zero CSC entries for every retained terminal pair at each bus.

    A local load or source can couple any NABC terminal to any other one.
    Its derivative must have a CSC slot even when the network admittance at
    that position is zero. Adding stored zeros leaves ``Ybus @ V`` unchanged.

    :param ybus: Retained network admittance in CSC format.
    :param bus_lookup: Full NABC to retained conductor lookup.
    :return: Numerically identical admittance with local device positions stored.
    """
    nbus: int = ybus.shape[0]
    original_bus: IntVec = np.empty(nbus, dtype=np.int32)
    for full in range(len(bus_lookup)):
        retained: int = bus_lookup[full]
        if retained >= 0:
            original_bus[retained] = full // 4
        else:
            pass

    indptr: IntVec = np.empty(nbus + 1, dtype=ybus.indptr.dtype)
    indices: IntVec = np.empty(ybus.nnz + 4 * nbus, dtype=ybus.indices.dtype)
    data: CxVec = np.empty(ybus.nnz + 4 * nbus, dtype=ybus.data.dtype)
    nnz: int = 0
    indptr[0] = 0
    for column in range(nbus):
        start: int = ybus.indptr[column]
        end: int = ybus.indptr[column + 1]
        old_rows: IntVec = ybus.indices[start:end]
        bus: int = original_bus[column]
        terminals: IntVec = bus_lookup[4 * bus:4 * bus + 4]
        rows: IntVec = np.union1d(old_rows, terminals[terminals >= 0])
        size: int = len(rows)
        indices[nnz:nnz + size] = rows
        data[nnz:nnz + size] = 0j
        data[nnz + np.searchsorted(rows, old_rows)] = ybus.data[start:end]
        nnz += size
        indptr[column + 1] = nnz
    return csc_matrix((data[:nnz], indices[:nnz], indptr), shape=ybus.shape)


def asynchronous_current_derivative_blocks(
        voltage: CxVec,
        bus_lookup: IntVec,
        generator_buses: IntVec,
        generator_indices: IntVec,
        connections: IntVec,
        r0: Vec,
        x0: Vec,
        rs: Vec,
        xs: Vec,
        xm: Vec,
        rr: Vec,
        xr: Vec,
        power: Vec,
        nominal_power: Vec,
        system_base: float) -> tuple[np.ndarray, np.ndarray]:
    """Differentiate asynchronous ABC currents, including their solved slip.

    The machine slip solves the same active-power equation as the evaluator.
    Implicit differentiation gives ``ds = -dF_voltage / dF_slip``; the current
    derivative then includes both ``Yabc @ dV`` and ``dYabc/ds @ V * ds``.
    Each returned block is indexed by original bus, injected terminal, and
    changed terminal, in NABC order.

    :param voltage: Retained conductor voltages.
    :param bus_lookup: Full NABC to retained conductor lookup.
    :param generator_buses: Original bus index of each generator.
    :param generator_indices: Active asynchronous generator indices.
    :param connections: Generator connection codes.
    :param r0: Zero-sequence resistance on system base.
    :param x0: Zero-sequence reactance on system base.
    :param rs: Stator resistance on machine base.
    :param xs: Stator reactance on machine base.
    :param xm: Magnetising reactance on machine base.
    :param rr: Rotor resistance on machine base.
    :param xr: Rotor reactance on machine base.
    :param power: Active-power setpoints.
    :param nominal_power: Machine ratings.
    :param system_base: System MVA base.
    :return: Local angle and magnitude injection derivatives in system pu.
    """
    nbus: int = len(bus_lookup) // 4
    d_va: np.ndarray = np.zeros((nbus, 4, 4), dtype=np.complex128)
    d_vm: np.ndarray = np.zeros((nbus, 4, 4), dtype=np.complex128)
    rotation: CxVec = np.exp(-2j * np.pi / 3 * np.arange(3))

    for gen in generator_indices:
        bus: int = generator_buses[gen]
        phases: IntVec = bus_lookup[4 * bus + np.array((1, 2, 3))]
        phase_voltage: CxVec = voltage[phases]
        u1: complex = phase_voltage @ rotation.conj() / 3.0
        slip: float = solve_slip(
            a=-0.05,
            b=-1e-6,
            tol=1e-14,
            max_iter=200,
            u=u1,
            Rs=rs[gen],
            Xs=xs[gen],
            Xm=xm[gen],
            Rr=rr[gen],
            Xr=xr[gen],
            P=power[gen],
            Sr=nominal_power[gen])
        if connections[gen] == ShuntConnectionType.GroundedStar.idx():
            y0: complex = system_base / (nominal_power[gen] * complex(r0[gen], x0[gen]))
        else:
            y0 = 0j

        z1: complex = asynchronous_impedance(
            slip=slip,
            Rs=rs[gen],
            Xs=xs[gen],
            Xm=xm[gen],
            Rr=rr[gen],
            Xr=xr[gen])
        z2: complex = asynchronous_impedance(
            slip=2.0 - slip,
            Rs=rs[gen],
            Xs=xs[gen],
            Xm=xm[gen],
            Rr=rr[gen],
            Xr=xr[gen])
        magnetising: complex = 1j * xm[gen]
        rotor1: complex = rr[gen] / slip + 1j * xr[gen]
        rotor2: complex = rr[gen] / (2.0 - slip) + 1j * xr[gen]
        dz1_ds: complex = (magnetising ** 2 / (magnetising + rotor1) ** 2
                           * (-rr[gen] / slip ** 2))
        dz2_ds: complex = (magnetising ** 2 / (magnetising + rotor2) ** 2
                           * (rr[gen] / (2.0 - slip) ** 2))
        dy1_ds: complex = -dz1_ds / z1 ** 2
        dy2_ds: complex = -dz2_ds / z2 ** 2
        y1: complex = 1.0 / z1
        admittance: np.ndarray = fortescue_012_to_abc(
            z0=y0,
            z1=y1,
            z2=1.0 / z2)
        admittance_slope: np.ndarray = fortescue_012_to_abc(
            z0=0j,
            z1=dy1_ds,
            z2=dy2_ds)
        active_slope: float = -abs(u1) ** 2 * dy1_ds.real

        for phase in range(3):
            change: CxVec = np.zeros(3, dtype=np.complex128)
            change[phase] = 1j * phase_voltage[phase]
            d_u1: complex = change @ rotation.conj() / 3.0
            d_active: float = -2.0 * np.real(np.conj(u1) * d_u1) * y1.real
            d_slip: float = -d_active / active_slope
            d_current: CxVec = -(admittance @ change
                                  + (admittance_slope @ phase_voltage) * d_slip) * nominal_power[gen] / system_base
            d_va[bus, 1:4, phase + 1] += d_current

            change[phase] = phase_voltage[phase] / abs(phase_voltage[phase])
            d_u1 = change @ rotation.conj() / 3.0
            d_active = -2.0 * np.real(np.conj(u1) * d_u1) * y1.real
            d_slip = -d_active / active_slope
            d_current = -(admittance @ change
                          + (admittance_slope @ phase_voltage) * d_slip) * nominal_power[gen] / system_base
            d_vm[bus, 1:4, phase + 1] += d_current

    return d_va, d_vm


@nb.njit(cache=True)
def append_positive_sequence_control_jacobian(
        Jx: Vec,
        Jp: IntVec,
        Ji: IntVec,
        voltage: CxVec,
        idx_dVa: IntVec,
        idx_dVm: IntVec,
        idx_dP: IntVec,
        lookup_p: IntVec,
        lookup_q: IntVec,
        lookup_angle: IntVec,
        lookup_magnitude: IntVec,
        phases: np.ndarray,
        rotation: CxVec,
        limited: BoolVec,
        source_dq: np.ndarray) -> CscTuple:
    """Append controlled-Q columns and U1 or limited-Q rows to a CSC Jacobian.

    :param Jx: Voltage-block CSC data.
    :param Jp: Voltage-block CSC column pointers.
    :param Ji: Voltage-block CSC row indices.
    :param voltage: Retained conductor voltages.
    :param idx_dVa: Angle variable conductors.
    :param idx_dVm: Magnitude variable conductors.
    :param idx_dP: Real current-residual conductors.
    :param lookup_p: Retained conductor to real residual row.
    :param lookup_q: Retained conductor to imaginary residual row.
    :param lookup_angle: Retained conductor to angle column.
    :param lookup_magnitude: Retained conductor to magnitude column.
    :param phases: Retained ABC phase indices for each controlled bus.
    :param rotation: Positive-sequence ABC rotation.
    :param limited: Whether each control uses a fixed-Q equation.
    :param source_dq: Current-injection derivatives by control and NABC terminal.
    :return: Complete real CSC Jacobian before common-mode row replacement.
    """
    n_angle: int = len(idx_dVa)
    n_voltage: int = n_angle + len(idx_dVm)
    n_controls: int = len(limited)
    q_columns: np.ndarray = np.zeros((n_voltage, n_controls))
    control_rows: np.ndarray = np.zeros((n_controls, n_voltage))
    unit: CxVec = voltage / np.abs(voltage)

    for control in range(n_controls):
        u1: complex = 0j
        for phase in range(3):
            u1 += voltage[phases[control, phase]] * np.conj(rotation[phase]) / 3.0

        for phase in range(3):
            conductor: int = phases[control, phase]
            q_change: complex = -source_dq[control, phase + 1] / unit[conductor]
            p_row: int = lookup_p[conductor]
            q_row: int = lookup_q[conductor]
            if p_row >= 0:
                q_columns[p_row, control] += q_change.real
            else:
                pass
            if q_row >= 0:
                q_columns[len(idx_dP) + q_row, control] += q_change.imag
            else:
                pass

            if not limited[control]:
                factor: complex = np.conj(rotation[phase]) / 3.0
                angle_column: int = lookup_angle[conductor]
                magnitude_column: int = lookup_magnitude[conductor]
                if angle_column >= 0:
                    d_u1: complex = 1j * voltage[conductor] * factor
                    control_rows[control, angle_column] = np.real(np.conj(u1) * d_u1) / abs(u1)
                else:
                    pass
                if magnitude_column >= 0:
                    d_u1 = unit[conductor] * factor
                    control_rows[control, n_angle + magnitude_column] = (
                        np.real(np.conj(u1) * d_u1) / abs(u1))
                else:
                    pass
            else:
                pass

    # Count before allocating so the completed matrix has only stored entries.
    nnz: int = len(Jx)
    for column in range(n_voltage):
        for control in range(n_controls):
            if control_rows[control, column] != 0.0:
                nnz += 1
            else:
                pass
    for control in range(n_controls):
        for row in range(n_voltage):
            if q_columns[row, control] != 0.0:
                nnz += 1
            else:
                pass
        if limited[control]:
            nnz += 1
        else:
            pass

    res_dim: int = n_voltage + n_controls
    _, _, res_indices, res_indptr, res_data = csc_empty(
        res_dim,
        res_dim,
        nnz,
        False)
    position: int = 0
    for column in range(n_voltage):
        res_indptr[column] = position
        for k in range(Jp[column], Jp[column + 1]):
            res_indices[position] = Ji[k]
            res_data[position] = Jx[k]
            position += 1
        for control in range(n_controls):
            change: float = control_rows[control, column]
            if change != 0.0:
                res_indices[position] = n_voltage + control
                res_data[position] = change
                position += 1
            else:
                pass
        res_indptr[column + 1] = position

    for control in range(n_controls):
        column = n_voltage + control
        res_indptr[column] = position
        for row in range(n_voltage):
            change = q_columns[row, control]
            if change != 0.0:
                res_indices[position] = row
                res_data[position] = change
                position += 1
            else:
                pass
        if limited[control]:
            res_indices[position] = n_voltage + control
            res_data[position] = 1.0
            position += 1
        else:
            pass
        res_indptr[column + 1] = position

    return res_dim, res_dim, res_indices, res_indptr, res_data


@nb.njit(cache=True)
def apply_common_mode_jacobian(
        Jx: Vec, Jp: IntVec, Ji: IntVec, nrows: int, ncols: int,
        voltage: CxVec, idx_dVa: IntVec, idx_dVm: IntVec,
        constraints_x: CxVec, constraints_p: IntVec, constraints_i: IntVec,
        real_rows: IntVec, imag_rows: IntVec) -> CscTuple:
    """Replace constrained KCL rows with exact linear complex-voltage derivatives.

    The cached constraint matrix contains mean U0, complex U1 and scaled
    physical common-mode balances. Sharing it with the residual preserves
    every row replacement, including partial phases and Schur-reduced networks.

    :param Jx: Analytic current/control CSC values after current projection.
    :param Jp: Analytic Jacobian CSC column pointers.
    :param Ji: Analytic Jacobian CSC row indices.
    :param nrows: Number of residual equations.
    :param ncols: Number of solver variables.
    :param voltage: Retained conductor voltages.
    :param idx_dVa: Conductors with angle variables.
    :param idx_dVm: Conductors with magnitude variables.
    :param constraints_x: Linear complex constraint CSC values.
    :param constraints_p: Constraint CSC column pointers.
    :param constraints_i: Constraint CSC row indices.
    :param real_rows: Real KCL row replaced by each complex constraint.
    :param imag_rows: Imaginary KCL row replaced by each complex constraint.
    :return: CSC Jacobian with the residual's exact voltage constraints.
    """
    replaced: BoolVec = np.zeros(nrows, dtype=np.bool_)
    replaced[real_rows] = True
    replaced[imag_rows] = True
    # Each stored complex voltage coefficient contributes at most four real
    # entries: real/imaginary parts in its angle and magnitude columns.
    _, _, res_indices, res_indptr, res_data = csc_empty(nrows, ncols, len(Jx) + 4 * len(constraints_x), False)
    position: int = 0
    n_angle: int = len(idx_dVa)
    n_voltage: int = n_angle + len(idx_dVm)
    for column in range(ncols):
        res_indptr[column] = position
        column_start: int = position
        for k in range(Jp[column], Jp[column + 1]):
            row: int = Ji[k]
            if not replaced[row]:
                res_indices[position] = row
                res_data[position] = Jx[k]
                position += 1
            else:
                pass
        if column < n_voltage:
            conductor: int = idx_dVa[column] if column < n_angle else idx_dVm[column - n_angle]
            direction: complex = (1j * voltage[conductor] if column < n_angle
                                  else voltage[conductor] / abs(voltage[conductor]))
            for k in range(constraints_p[conductor], constraints_p[conductor + 1]):
                constraint: int = constraints_i[k]
                change: complex = constraints_x[k] * direction
                if change.real != 0.0:
                    res_indices[position] = real_rows[constraint]
                    res_data[position] = change.real
                    position += 1
                else:
                    pass
                if change.imag != 0.0:
                    res_indices[position] = imag_rows[constraint]
                    res_data[position] = change.imag
                    position += 1
                else:
                    pass
        else:
            pass
        # Replacement rows may precede copied KCL rows. Keep canonical CSC
        # ordering so solver conversion need not sort a second matrix.
        if position - column_start > 1:
            order: IntVec = np.argsort(res_indices[column_start:position])
            column_indices: IntVec = res_indices[column_start:position].copy()
            column_values: Vec = res_data[column_start:position].copy()
            res_indices[column_start:position] = column_indices[order]
            res_data[column_start:position] = column_values[order]
        else:
            pass
        res_indptr[column + 1] = position
    return csc_resize((nrows, ncols, res_indices, res_indptr, res_data), position)


def create_J_Ibus_csc(
        Yx: CxVec,
        Yp: IntVec,
        Yi: IntVec,
        V: CxVec,
        idx_dtheta: IntVec,
        idx_dVm: IntVec,
        idx_dP: IntVec,
        idx_dQ: IntVec,
        lookup_p: IntVec,
        lookup_q: IntVec,
        lookup_angle: IntVec,
        lookup_magnitude: IntVec,
        Igen: CxVec,
        Ipower: CxVec,
        Icurrent: CxVec,
        bus_lookup: IntVec,
        load_bus_idx: IntVec,
        Sstar: CxVec,
        Sfloating: CxVec,
        Sdelta: CxVec,
        Istar: CxVec,
        Idelta: CxVec,
        Ifloating: CxVec,
        source_dVa: np.ndarray,
        source_dVm: np.ndarray,
        source_dq: np.ndarray,
        control_phases: np.ndarray,
        control_rotation: CxVec,
        control_limited: BoolVec,
        regular_generator_idx: IntVec,
        asynchronous_generator_idx: IntVec,
        generator_bus_idx: IntVec,
        generator_conn: IntVec,
        generator_p: Vec,
        generator_q: Vec,
        generator_control_mode: IntVec,
        generator_r0: Vec,
        generator_x0: Vec,
        generator_rs: Vec,
        generator_xs: Vec,
        generator_xm: Vec,
        generator_rr: Vec,
        generator_xr: Vec,
        generator_snom: Vec,
        system_base: float) -> CscTuple:
    """Assemble the complete analytic Jacobian from evaluated currents.

    The current arrays must be the same ones used by ``fx``. This function
    prepares injection derivatives, invokes the cache-friendly CSC packer,
    appends positive-sequence control equations, and applies common-mode row
    replacements. All indices refer to retained conductors except the NABC
    bus lookup and original generator/load bus indices.

    :param Yx: Ybus CSC data.
    :param Yp: Ybus CSC column pointers.
    :param Yi: Ybus CSC row indices.
    :param V: Retained conductor voltages.
    :param idx_dtheta: Angle variable conductors.
    :param idx_dVm: Magnitude variable conductors.
    :param idx_dP: Real current-residual conductors.
    :param idx_dQ: Imaginary current-residual conductors.
    :param lookup_p: Cached retained conductor to real residual row lookup.
    :param lookup_q: Cached retained conductor to imaginary residual row lookup.
    :param lookup_angle: Cached retained conductor to angle column lookup.
    :param lookup_magnitude: Cached retained conductor to magnitude column lookup.
    :param Igen: Evaluated generator current injections before system-base scaling.
    :param Ipower: Evaluated power-load current injections before scaling.
    :param Icurrent: Evaluated current-load injections before scaling.
    :param bus_lookup: Original NABC slot to retained conductor lookup.
    :param load_bus_idx: Original bus index of each load.
    :param Sstar: Star load powers.
    :param Sfloating: Floating-star load powers.
    :param Sdelta: Delta load powers.
    :param Istar: Star load current parameters.
    :param Idelta: Delta load current parameters.
    :param Ifloating: Floating-star load current parameters.
    :param source_dVa: Positive-sequence source angle derivatives by local terminal.
    :param source_dVm: Positive-sequence source magnitude derivatives by local terminal.
    :param source_dq: Positive-sequence source reactive-control derivatives.
    :param control_phases: Retained ABC terminal indices of each controlled bus.
    :param control_rotation: Positive-sequence ABC rotation.
    :param control_limited: Fixed-Q equation flags for controlled buses.
    :param regular_generator_idx: Cached ordinary generator indices.
    :param asynchronous_generator_idx: Cached asynchronous generator indices.
    :param generator_bus_idx: Original bus index of each generator.
    :param generator_conn: Generator connection codes.
    :param generator_p: Generator active-power settings.
    :param generator_q: Generator reactive-power settings.
    :param generator_control_mode: Generator control-mode codes.
    :param generator_r0: Zero-sequence machine resistances.
    :param generator_x0: Zero-sequence machine reactances.
    :param generator_rs: Machine stator resistances.
    :param generator_xs: Machine stator reactances.
    :param generator_xm: Machine magnetising reactances.
    :param generator_rr: Machine rotor resistances.
    :param generator_xr: Machine rotor reactances.
    :param generator_snom: Machine nominal MVA ratings.
    :param system_base: System MVA base.
    :return: Complete real Jacobian in CSC format.
    """
    scale: float = 3.0 / system_base
    Iinj: CxVec = scale * (Igen + Ipower + Icurrent)

    Ifixed: CxVec = scale * compute_generators(
        bus_idx=generator_bus_idx[regular_generator_idx],
        bus_lookup=bus_lookup,
        V=V,
        P=generator_p[regular_generator_idx],
        Q=generator_q[regular_generator_idx],
        control_mode_int=generator_control_mode[regular_generator_idx]
    )

    asynchronous_dVa, asynchronous_dVm = asynchronous_current_derivative_blocks(
        voltage=V,
        bus_lookup=bus_lookup,
        generator_buses=generator_bus_idx,
        generator_indices=asynchronous_generator_idx,
        connections=generator_conn,
        r0=generator_r0,
        x0=generator_x0,
        rs=generator_rs,
        xs=generator_xs,
        xm=generator_xm,
        rr=generator_rr,
        xr=generator_xr,
        power=generator_p,
        nominal_power=generator_snom,
        system_base=system_base
    )
    source_dVa += asynchronous_dVa
    source_dVm += asynchronous_dVm

    Jvoltage: CscTuple = pack_J_Ibus_csc(
        Yx=Yx,
        Yp=Yp,
        Yi=Yi,
        V=V,
        idx_dtheta=idx_dtheta,
        idx_dVm=idx_dVm,
        idx_dP=idx_dP,
        idx_dQ=idx_dQ,
        lookup_dP=lookup_p,
        lookup_dQ=lookup_q,
        Iinj=Iinj,
        Ifixed=Ifixed,
        bus_lookup=bus_lookup,
        load_bus_idx=load_bus_idx,
        Sstar=Sstar,
        Sfloating=Sfloating,
        Sdelta=Sdelta,
        Istar=Istar,
        Idelta=Idelta,
        Ifloating=Ifloating,
        source_dVa=source_dVa,
        source_dVm=source_dVm,
        scale=scale
    )

    if len(control_limited) > 0:
        Jcomplete: CscTuple = append_positive_sequence_control_jacobian(
            Jx=Jvoltage[4],
            Jp=Jvoltage[3],
            Ji=Jvoltage[2],
            voltage=V,
            idx_dVa=idx_dtheta,
            idx_dVm=idx_dVm,
            idx_dP=idx_dP,
            lookup_p=lookup_p,
            lookup_q=lookup_q,
            lookup_angle=lookup_angle,
            lookup_magnitude=lookup_magnitude,
            phases=control_phases,
            rotation=control_rotation,
            limited=control_limited,
            source_dq=source_dq
        )
    else:
        Jcomplete = Jvoltage

    return Jcomplete


@nb.njit(cache=True)
def _facts_pos_seq_voltages(voltage: CxVec, phases: np.ndarray, rotation: CxVec) -> CxVec:
    """Compute positive-sequence complex voltages for a set of 3-phase buses.

    :param voltage: Retained NABC conductor voltages in pu.
    :param phases: Array of shape ``(m, 3)`` with retained A, B, C indices.
    :param rotation: Fortescue rotation vector ``[1, a^2, a]``.
    :return: Positive-sequence complex voltages of length ``m``.
    """
    m: int = phases.shape[0]
    out: CxVec = np.empty(m, dtype=np.complex128)
    r0: complex = rotation[0].conjugate() / 3.0
    r1: complex = rotation[1].conjugate() / 3.0
    r2: complex = rotation[2].conjugate() / 3.0
    for i in range(m):
        out[i] = (voltage[phases[i, 0]] * r0
                  + voltage[phases[i, 1]] * r1
                  + voltage[phases[i, 2]] * r2)
    return out


@nb.njit(cache=True)
def _facts_scatter_i1(currents: CxVec, phases: np.ndarray, i1: CxVec, rotation: CxVec) -> None:
    """Scatter positive-sequence current injections ``i1`` into ABC phase conductors.

    :param currents: Retained conductor current injection vector, modified in place.
    :param phases: Array of shape ``(m, 3)`` with retained A, B, C indices.
    :param i1: Positive-sequence current injections in system pu.
    :param rotation: Fortescue rotation vector ``[1, a^2, a]``.
    """
    m: int = len(i1)
    r0: complex = rotation[0]
    r1: complex = rotation[1]
    r2: complex = rotation[2]
    for i in range(m):
        val: complex = i1[i]
        currents[phases[i, 0]] += val * r0
        currents[phases[i, 1]] += val * r1
        currents[phases[i, 2]] += val * r2


@nb.njit(cache=True)
def _facts_svc_q_and_dq(um: Vec, b_fixed: Vec, droop_active: BoolVec,
                        droop: Vec, vset: Vec, bmin: Vec, bmax: Vec) -> Tuple[Vec, Vec]:
    """Compute SVC reactive injection Q and dQ/dVm for fixed-B and Q-V droop SVCs.

    :param um: Positive-sequence voltage magnitudes at selected SVC buses.
    :param b_fixed: Fixed susceptances in system pu.
    :param droop_active: Flags selecting Q-V droop SVCs.
    :param droop: Droop slopes in pu.
    :param vset: Voltage setpoints in pu.
    :param bmin: Minimum susceptances in system pu.
    :param bmax: Maximum susceptances in system pu.
    :return: Reactive power injections in system pu and derivatives wrt ``um``.
    """
    m: int = len(um)
    q_out: Vec = np.empty(m, dtype=np.float64)
    dq_out: Vec = np.empty(m, dtype=np.float64)
    for i in range(m):
        vm: float = um[i]
        if droop_active[i]:
            vm_sq: float = vm * vm
            q_raw: float = (vset[i] - vm) / droop[i]
            q_min: float = bmin[i] * vm_sq
            q_max: float = bmax[i] * vm_sq
            if q_raw < q_min:
                q_out[i] = q_min
                dq_out[i] = 2.0 * bmin[i] * vm
            elif q_raw > q_max:
                q_out[i] = q_max
                dq_out[i] = 2.0 * bmax[i] * vm
            else:
                q_out[i] = q_raw
                dq_out[i] = -1.0 / droop[i]
        else:
            q_out[i] = b_fixed[i] * vm * vm
            dq_out[i] = 2.0 * b_fixed[i] * vm
    return q_out, dq_out


@nb.njit(cache=True)
def _facts_ipfc_flows(u1_f: CxVec, u1_t: CxVec,
                      ipfc_pset: Vec, ipfc_qset: Vec,
                      ipfc_r: Vec, ipfc_x: Vec, ipfc_vcr: CxVec,
                      ipfc_is_master: BoolVec, ipfc_master_pos: IntVec,
                      ipfc_control_mode: IntVec) -> Tuple[CxVec, CxVec, Vec, CxVec]:
    """Evaluate IPFC positive-sequence series currents and terminal powers.

    :param u1_f: Positive-sequence voltages at from-buses.
    :param u1_t: Positive-sequence voltages at to-buses.
    :param ipfc_pset: Target active power setpoints.
    :param ipfc_qset: Target reactive power setpoints.
    :param ipfc_r: Branch series resistances.
    :param ipfc_x: Branch series reactances.
    :param ipfc_vcr: Series voltage injections.
    :param ipfc_is_master: Master IPFC flags.
    :param ipfc_master_pos: Master row index per IPFC, or ``-1``.
    :param ipfc_control_mode: Control mode integer codes.
    :return: ``(is_ipfc, s_to_ipfc, p_se, s_to_m)``.
    """
    m: int = len(ipfc_pset)
    s_to_m: CxVec = np.empty(m, dtype=np.complex128)
    p_se: Vec = np.empty(m, dtype=np.float64)
    for i in range(m):
        sm: complex = complex(ipfc_pset[i], ipfc_qset[i])
        s_to_m[i] = sm
        is_m: complex = (sm / (u1_t[i] + 1e-20)).conjugate()
        p_se[i] = ipfc_pset[i] + (abs(is_m) ** 2) * ipfc_r[i] - (u1_f[i] * is_m.conjugate()).real

    s_to_ipfc: CxVec = np.empty(m, dtype=np.complex128)
    is_ipfc: CxVec = np.empty(m, dtype=np.complex128)
    for i in range(m):
        if ipfc_control_mode[i] == 1:
            ys_sv: complex = 1.0 / (complex(ipfc_r[i], ipfc_x[i]) + 1e-20)
            is_sv: complex = (u1_f[i] + ipfc_vcr[i] - u1_t[i]) * ys_sv
            is_ipfc[i] = is_sv
            s_to_ipfc[i] = u1_t[i] * is_sv.conjugate()
        else:
            p_to: float = ipfc_pset[i]
            if (not ipfc_is_master[i]) and ipfc_master_pos[i] >= 0 and ipfc_control_mode[i] == 0:
                m_pos: int = int(ipfc_master_pos[i])
                s_slave: complex = complex(p_to, ipfc_qset[i])
                is_s: complex = (s_slave / (u1_t[i] + 1e-20)).conjugate()
                p_to = (u1_f[i] * is_s.conjugate()).real - (abs(is_s) ** 2) * ipfc_r[i] - p_se[m_pos]
            else:
                pass
            st_val: complex = complex(p_to, ipfc_qset[i])
            s_to_ipfc[i] = st_val
            is_ipfc[i] = (st_val / (u1_t[i] + 1e-20)).conjugate()
    return is_ipfc, s_to_ipfc, p_se, s_to_m


@nb.njit(cache=True)
def _facts_append_wire_block(rows_arr: IntVec, cols_arr: IntVec, vals_arr: Vec, count: int,
                             row_phases: IntVec, col_phases: IntVec,
                             voltage: CxVec, idx_dP_lookup: IntVec, idx_dQ_lookup: IntVec,
                             idx_va_lookup: IntVec, idx_vm_lookup: IntVec,
                             g_u: complex, g_uc: complex, rotation: CxVec) -> int:
    """Accumulate 3x3 phase-to-phase Jacobian entries from Wirtinger derivatives ``(g_u, g_uc)``.

    :param rows_arr: Preallocated row index buffer.
    :param cols_arr: Preallocated column index buffer.
    :param vals_arr: Preallocated value buffer.
    :param count: Current fill count.
    :param row_phases: Retained A, B, C indices of the injected bus.
    :param col_phases: Retained A, B, C indices of the differentiated bus.
    :param voltage: Retained conductor voltages.
    :param idx_dP_lookup: Conductor to real-KCL row lookup.
    :param idx_dQ_lookup: Conductor to imag-KCL row lookup.
    :param idx_va_lookup: Conductor to angle column lookup.
    :param idx_vm_lookup: Conductor to magnitude column lookup.
    :param g_u: Derivative ``dI1 / du1``.
    :param g_uc: Derivative ``dI1 / d(conj(u1))``.
    :param rotation: Fortescue rotation vector ``[1, a^2, a]``.
    :return: Updated fill count.
    """
    if abs(g_u) == 0.0 and abs(g_uc) == 0.0:
        return count
    else:
        pass
    for c_p in range(3):
        c_cond: int = int(col_phases[c_p])
        vc: complex = voltage[c_cond]
        vm_c: float = abs(vc)
        rot_conj: complex = rotation[c_p].conjugate() / 3.0
        du1_va: complex = (1j * vc) * rot_conj
        du1_vm: complex = (vc / vm_c) * rot_conj
        di1_va: complex = g_u * du1_va + g_uc * du1_va.conjugate()
        di1_vm: complex = g_u * du1_vm + g_uc * du1_vm.conjugate()
        col_va: int = int(idx_va_lookup[c_cond])
        col_vm: int = int(idx_vm_lookup[c_cond])
        for r_p in range(3):
            r_cond: int = int(row_phases[r_p])
            vr: complex = voltage[r_cond]
            e_inv: complex = abs(vr) / vr
            term_va: complex = -(di1_va * rotation[r_p]) * e_inv
            term_vm: complex = -(di1_vm * rotation[r_p]) * e_inv
            row_p: int = int(idx_dP_lookup[r_cond])
            row_q: int = int(idx_dQ_lookup[r_cond])
            if row_p >= 0 and col_va >= 0:
                rows_arr[count] = row_p
                cols_arr[count] = col_va
                vals_arr[count] = term_va.real
                count += 1
            else:
                pass
            if row_q >= 0 and col_va >= 0:
                rows_arr[count] = row_q
                cols_arr[count] = col_va
                vals_arr[count] = term_va.imag
                count += 1
            else:
                pass
            if row_p >= 0 and col_vm >= 0:
                rows_arr[count] = row_p
                cols_arr[count] = col_vm
                vals_arr[count] = term_vm.real
                count += 1
            else:
                pass
            if row_q >= 0 and col_vm >= 0:
                rows_arr[count] = row_q
                cols_arr[count] = col_vm
                vals_arr[count] = term_vm.imag
                count += 1
            else:
                pass
    return count


@nb.njit(cache=True)
def _facts_add_kcl_col(top_r: IntVec, top_c: IntVec, top_v: Vec, count: int,
                       phases: IntVec, col_idx: int, di1: complex,
                       voltage: CxVec, lookup_p: IntVec, lookup_q: IntVec, rot: CxVec) -> int:
    """Append KCL derivative column entries for one positive-sequence variable.

    :param top_r: Preallocated row index buffer.
    :param top_c: Preallocated column index buffer.
    :param top_v: Preallocated value buffer.
    :param count: Current fill count.
    :param phases: Retained A, B, C indices of the injected bus.
    :param col_idx: Variable column index.
    :param di1: Derivative of positive-sequence current injection wrt variable.
    :param voltage: Retained conductor voltages.
    :param lookup_p: Conductor to real-KCL row lookup.
    :param lookup_q: Conductor to imag-KCL row lookup.
    :param rot: Fortescue rotation vector ``[1, a^2, a]``.
    :return: Updated fill count.
    """
    for rp in range(3):
        rc: int = int(phases[rp])
        vr: complex = voltage[rc]
        term: complex = -((di1 * rot[rp]) * (abs(vr) / vr))
        row_p: int = int(lookup_p[rc])
        row_q: int = int(lookup_q[rc])
        if row_p >= 0:
            top_r[count] = row_p
            top_c[count] = col_idx
            top_v[count] = term.real
            count += 1
        else:
            pass
        if row_q >= 0:
            top_r[count] = row_q
            top_c[count] = col_idx
            top_v[count] = term.imag
            count += 1
        else:
            pass
    return count


@nb.njit(cache=True)
def _facts_add_um_row(bl_r: IntVec, bl_c: IntVec, bl_v: Vec, count: int,
                      row_idx: int, phases: IntVec, u1_val: complex, scale: float,
                      voltage: CxVec, lookup_angle: IntVec, lookup_magnitude: IntVec, rot: CxVec) -> int:
    """Append positive-sequence voltage magnitude derivative row entries.

    :param bl_r: Preallocated row index buffer.
    :param bl_c: Preallocated column index buffer.
    :param bl_v: Preallocated value buffer.
    :param count: Current fill count.
    :param row_idx: Control equation row index.
    :param phases: Retained A, B, C indices of the controlled bus.
    :param u1_val: Positive-sequence complex voltage.
    :param scale: Scalar multiplier for the magnitude derivative.
    :param voltage: Retained conductor voltages.
    :param lookup_angle: Conductor to angle column lookup.
    :param lookup_magnitude: Conductor to magnitude column lookup.
    :param rot: Fortescue rotation vector ``[1, a^2, a]``.
    :return: Updated fill count.
    """
    um_val: float = abs(u1_val)
    factor: complex = u1_val.conjugate() / um_val
    for cp in range(3):
        cc: int = int(phases[cp])
        vc: complex = voltage[cc]
        proj: complex = factor * rot[cp].conjugate() / 3.0
        d_va: float = (proj * 1j * vc).real * scale
        d_vm: float = (proj * vc / abs(vc)).real * scale
        c_va: int = int(lookup_angle[cc])
        c_vm: int = int(lookup_magnitude[cc])
        if c_va >= 0:
            bl_r[count] = row_idx
            bl_c[count] = c_va
            bl_v[count] = d_va
            count += 1
        else:
            pass
        if c_vm >= 0:
            bl_r[count] = row_idx
            bl_c[count] = c_vm
            bl_v[count] = d_vm
            count += 1
        else:
            pass
    return count


@nb.njit(cache=True)
def _facts_write_branch_result(br_idx: int, i1_f: complex, i1_t: complex, s_f_pu: complex, s_t_pu: complex,
                               rot: CxVec, sbase: float, rates: Vec,
                               sf: CxVec, st: CxVec, if_arr: CxVec, it_arr: CxVec,
                               losses: CxVec, loading: CxVec) -> None:
    """Write three-phase balanced flows and currents for one FACTS branch.

    :param br_idx: Branch index in the AC circuit.
    :param i1_f: Positive-sequence sending-end current in system pu.
    :param i1_t: Positive-sequence receiving-end current in system pu.
    :param s_f_pu: Sending-end complex power in system pu.
    :param s_t_pu: Receiving-end complex power in system pu.
    :param rot: Fortescue rotation vector ``[1, a^2, a]``.
    :param sbase: System power base in MVA.
    :param rates: Expanded 3-phase branch rates.
    :param sf: Sending-end complex power array, modified in place.
    :param st: Receiving-end complex power array, modified in place.
    :param if_arr: Sending-end complex current array, modified in place.
    :param it_arr: Receiving-end complex current array, modified in place.
    :param losses: Branch losses array, modified in place.
    :param loading: Branch loading array, modified in place.
    """
    for p in range(3):
        slot: int = 4 * br_idx + p + 1
        if_arr[slot] = i1_f * rot[p]
        it_arr[slot] = i1_t * rot[p]
        sf[slot] = s_f_pu * (sbase / 3.0)
        st[slot] = s_t_pu * (sbase / 3.0)
        losses[slot] = sf[slot] + st[slot]
        rate: float = float(rates[slot])
        if rate > 0.0:
            loading[slot] = sf[slot] / (rate + 1e-9)
        else:
            loading[slot] = 0.0j


class PfFullAcDc3Ph(PfFormulationTemplate):
    __slots__ = (
        "Ybus",
        "Yf",
        "Yt",
        "Yshunt_bus",
        "mask",
        "bus_lookup",
        "branch_lookup",
        "Ybus_full",
        "Yf_full",
        "Yt_full",
        "Yshunt_bus_full",
        "bus_lookup_full",
        "retained",
        "voltage_lift",
        "passive_admittance",
        "Un_floating_current",
        "Un_floating_power",
        "logger",
        "nc",
        "S0",
        "Qmin",
        "Qmax",
        "vd",
        "pq",
        "pv",
        "pqv",
        "p",
        "no_slack",
        "idx_dVa",
        "idx_dVm",
        "idx_dP",
        "idx_dQ",
        "lookup_p",
        "lookup_q",
        "lookup_angle",
        "lookup_magnitude",
        "regular_generator_idx",
        "asynchronous_generator_idx",
        "positive_sequence",
        "common_mode",
        "power_bus_idx",
        "power_star",
        "power_delta",
        "power_floating",
        "current_star",
        "current_delta",
        "current_floating",
        "converter_ac_buses",
        "converter_ac_power",
        "exp_bus_idx",
        "exp_star",
        "exp_delta",
        "exp_alpha",
        "exp_beta",
        "facts_rotation",
        "facts_statcom_idx",
        "facts_statcom_bus",
        "facts_statcom_phases",
        "facts_statcom_vset",
        "facts_statcom_qset",
        "facts_statcom_qmin",
        "facts_statcom_qmax",
        "facts_statcom_snom",
        "facts_statcom_controlled",
        "facts_statcom_clamped",
        "facts_statcom_q_fixed",
        "facts_statcom_var_pos",
        "facts_svc_idx",
        "facts_svc_bus",
        "facts_svc_phases",
        "facts_svc_vset",
        "facts_svc_bset",
        "facts_svc_bmin",
        "facts_svc_bmax",
        "facts_svc_droop",
        "facts_svc_controlled",
        "facts_svc_droop_active",
        "facts_svc_clamped",
        "facts_svc_b_fixed",
        "facts_svc_var_pos",
        "facts_sc_idx",
        "facts_sc_bus",
        "facts_sc_phases",
        "facts_sc_vset",
        "facts_sc_qset",
        "facts_sc_qmin",
        "facts_sc_qmax",
        "facts_sc_controlled",
        "facts_sc_clamped",
        "facts_sc_q_fixed",
        "facts_sc_var_pos",
        "facts_upfc_idx",
        "facts_upfc_f",
        "facts_upfc_t",
        "facts_upfc_f_phases",
        "facts_upfc_t_phases",
        "facts_upfc_pset",
        "facts_upfc_qset",
        "facts_upfc_s_to",
        "facts_upfc_s2",
        "facts_upfc_r",
        "facts_upfc_x",
        "facts_upfc_vset",
        "facts_upfc_qsh_min",
        "facts_upfc_qsh_max",
        "facts_upfc_control_mode",
        "facts_upfc_vcr",
        "facts_upfc_ys",
        "facts_upfc_shunt_controlled",
        "facts_upfc_shunt_clamped",
        "facts_upfc_qsh_fixed",
        "facts_upfc_var_pos",
        "facts_q_vars",
        "facts_ser_x_idx",
        "facts_ser_x_f",
        "facts_ser_x_t",
        "facts_ser_x_f_phases",
        "facts_ser_x_t_phases",
        "facts_ser_x_r",
        "facts_ser_x_pset",
        "facts_ser_x_is_tcsc",
        "facts_ser_x_min",
        "facts_ser_x_max",
        "facts_x_ser",
        "facts_ser_x_clamped",
        "facts_ser_x_fixed_val",
        "facts_fixed_tcsc_idx",
        "facts_fixed_tcsc_f",
        "facts_fixed_tcsc_t",
        "facts_fixed_tcsc_f_phases",
        "facts_fixed_tcsc_t_phases",
        "facts_fixed_tcsc_ys",
        "facts_ipfc_idx",
        "facts_ipfc_f",
        "facts_ipfc_t",
        "facts_ipfc_f_phases",
        "facts_ipfc_t_phases",
        "facts_ipfc_pset",
        "facts_ipfc_qset",
        "facts_ipfc_r",
        "facts_ipfc_x",
        "facts_ipfc_control_mode",
        "facts_ipfc_vcr",
        "facts_ipfc_is_master",
        "facts_ipfc_master_pos",
        "coupled_enabled",
        "dc_bus_indices",
        "dc_bus_lookup",
        "dc_branch_indices",
        "dc_converter_indices",
        "dc_conductance",
        "dc_converter_incidence",
        "dc_positive_terminals",
        "dc_exp_bus_local",
        "dc_exp_power",
        "dc_exp_alpha",
        "ac_buses",
        "dc_free",
        "voltage_dc",
        "power_dc",
        "current_dc",
        "reactive_ac",
        "loss_constant",
        "loss_linear",
        "loss_quadratic",
        "voltage_control",
        "control_target",
        "converter_current",
        "active_ac",
        "ac_voltage_control",
        "reactive_target",
        "dc_power_control",
        "q_droop",
        "q_droop_slope",
        "q_droop_vset",
        "q_droop_vmin",
        "q_droop_vmax",
        "pdc_droop",
        "pdc_droop_slope",
        "pdc_droop_vset",
        "pdc_droop_vmin",
        "pdc_droop_vmax",
        "pdc_droop_pmin",
        "pdc_droop_pmax",
        "imax_active",
        "imax_reactive",
        "imax",
        "limit_eligible",
        "coupled_nc",
        "coupled_logger",
        "lcc_indices",
        "station_indices",
        "station_to_row",
        "positive",
        "negative",
        "has_return",
        "positive_base",
        "return_base",
        "ac_base",
        "direction",
        "ratio",
        "tap",
        "reactance",
        "resistance",
        "bridges",
        "control",
        "setpoint",
        "alpha",
        "overlap",
        "group_members",
        "group_ptr",
        "control_group_ptr",
        "group_inverter",
        "control_full",
        "setpoint_full",
        "tap_full",
        "original_control",
        "original_order",
        "margin_source",
        "tap_previous",
        "tap_direction",
        "tap_locked",
        "lcc_s0",
        "lcc_i0",
        "lcc_y0",
        "lcc_shunt",
    )

    def __init__(self,
                 V0: CxVec,
                 S0: CxVec,
                 Qmin: Vec,
                 Qmax: Vec,
                 nc: NumericalCircuit,
                 options: PowerFlowOptions,
                 logger: Logger,
                 additional_Sbus: CxVec | None = None,
                 converter_buses: IntVec | None = None) -> None:
        """
        Starting point for the coupled AC/DC three-phase formulation.

        Active converters are rejected until their equations are implemented.
        :param V0: Array of nodal initial solution (3N)
        :param S0: Array of power injections (3N)
        :param Qmin: Array of bus reactive power upper limit (N, not 3N)
        :param Qmax: Array of bus reactive power lower limit (N, not 3N)
        :param nc: NumericalCircuit
        :param options: PowerFlowOptions
        :param additional_Sbus: Additional balanced bus injections in system per unit.
        :param converter_buses: Local AC buses that must remain explicit for converter equations.
        """
        if np.any(nc.converter_data.active):
            raise NotImplementedError("Three-phase AC/DC converter equations are not implemented yet")
        else:
            pass

        self.converter_ac_buses: IntVec = np.empty(0, dtype=int)
        self.converter_ac_power: CxVec = np.empty(0, dtype=complex)

        facts_buses: list[IntVec] = list()
        sh_active: BoolVec = nc.shunt_data.active.astype(bool)
        sh_facts: BoolVec = sh_active & (
            nc.shunt_data.is_statcom | nc.shunt_data.is_svc | nc.shunt_data.is_synchronous_compensator)
        if np.any(sh_facts):
            facts_buses.append(nc.shunt_data.bus_idx[sh_facts])
        else:
            pass
        br_active: BoolVec = nc.passive_branch_data.active != 0
        br_facts: BoolVec = br_active & (
            nc.active_branch_data.is_upfc | nc.active_branch_data.is_tcsc
            | nc.active_branch_data.is_sssc | nc.active_branch_data.is_ipfc)
        if np.any(br_facts):
            facts_buses.append(nc.passive_branch_data.F[br_facts])
            facts_buses.append(nc.passive_branch_data.T[br_facts])
        else:
            pass
        if converter_buses is not None:
            facts_buses.append(converter_buses)
        else:
            pass
        protected_buses: IntVec | None = (np.unique(np.concatenate(facts_buses))
                                          if len(facts_buses) > 0 else None)

        self.Ybus, self.Yf, self.Yt, self.Yshunt_bus, self.mask, self.bus_lookup, self.branch_lookup = compute_ybus(
            nc, protected_buses)
        # Post-processing uses the original conductor layout after passive neutrals are reconstructed.
        self.Ybus_full: csc_matrix = self.Ybus
        self.Yf_full: csc_matrix = self.Yf
        self.Yt_full: csc_matrix = self.Yt
        self.Yshunt_bus_full: CxMat = self.Yshunt_bus
        self.bus_lookup_full: IntVec = self.bus_lookup

        if converter_buses is not None and (np.any(converter_buses < 0) or np.any(converter_buses >= nc.nbus)):
            raise ValueError("Invalid converter bus index")
        else:
            pass
        self.retained, self.voltage_lift = passive_neutral_reduction(nc, self.Ybus, self.mask, protected_buses)
        eliminated: IntVec = np.setdiff1d(np.arange(self.Ybus.shape[0]), self.retained)
        self.passive_admittance: csc_matrix = self.Ybus[eliminated, :]

        if self.voltage_lift is not None:
            # Schur complement of passive N equations, using the existing solver unchanged.
            self.Ybus = (self.Ybus[self.retained, :] @ self.voltage_lift).tocsc()
            self.Yf = (self.Yf @ self.voltage_lift).tocsc()
            self.Yt = (self.Yt @ self.voltage_lift).tocsc()
            self.Yshunt_bus = self.Yshunt_bus[np.ix_(self.retained, self.retained)]
            retained_full: IntVec = np.flatnonzero(self.mask)[self.retained]
            self.mask = np.zeros_like(self.mask)
            self.mask[retained_full] = True
            self.bus_lookup = lookup_from_mask(self.mask)
            self.voltage_lift = self.voltage_lift.tocsr()
            V0new = V0[self.mask]
        else:
            V0new = V0[self.mask]

        # The same CSC traversal must contain every local device coupling.
        self.Ybus = include_local_couplings_in_ybus_pattern(self.Ybus, self.bus_lookup)

        self.Un_floating_current = np.zeros(len(V0new), dtype=complex)
        self.Un_floating_power = np.zeros(len(V0new), dtype=complex)

        PfFormulationTemplate.__init__(self, V0=V0new.astype(complex), options=options)
        self.logger = logger
        self.nc = nc
        self.power_bus_idx: IntVec = nc.load_data.bus_idx
        self.power_star: CxVec = nc.load_data.S3_star.copy()
        self.power_delta: CxVec = nc.load_data.S3_delta.copy()
        self.power_floating: CxVec = nc.load_data.S3_floatingstar.copy()
        exp_ac_mask: BoolVec = (~nc.bus_data.is_dc[nc.load_data.bus_idx[nc.load_data.exp_load_idx]])
        exp_idx: IntVec = nc.load_data.exp_load_idx[exp_ac_mask]
        if len(exp_idx) > 0:
            if np.any(self.power_floating.reshape(-1, 4)[exp_idx] != 0.0):
                raise ValueError("Floating-star exponential loads are not yet supported in 3-phase power flow")
            else:
                pass
            self.power_star.reshape(-1, 4)[exp_idx, :] = 0.0
            self.power_delta.reshape(-1, 4)[exp_idx, :] = 0.0
            self.power_floating.reshape(-1, 4)[exp_idx, :] = 0.0
            self.exp_bus_idx: IntVec = nc.load_data.bus_idx[exp_idx]
            self.exp_star: CxVec = nc.load_data.S3_star.reshape(-1, 4)[exp_idx].ravel()
            self.exp_delta: CxVec = nc.load_data.S3_delta.reshape(-1, 4)[exp_idx].ravel()
            self.exp_alpha: Vec = nc.load_data.alpha[exp_idx]
            self.exp_beta: Vec = nc.load_data.beta[exp_idx]
        else:
            self.exp_bus_idx = np.empty(0, dtype=int)
            self.exp_star = np.empty(0, dtype=complex)
            self.exp_delta = np.empty(0, dtype=complex)
            self.exp_alpha = np.empty(0, dtype=float)
            self.exp_beta = np.empty(0, dtype=float)
        self.current_star: CxVec = nc.load_data.I3_star
        self.current_delta: CxVec = nc.load_data.I3_delta
        self.current_floating: CxVec = nc.load_data.I3_floatingstar
        if additional_Sbus is not None:
            if additional_Sbus.shape != (nc.nbus,):
                raise ValueError("Additional three-phase bus power has an invalid shape")
            else:
                pass
            buses: IntVec = np.flatnonzero(additional_Sbus)
            if len(buses) > 0:
                phase_power: CxVec = np.zeros(4 * len(buses), dtype=complex)
                phase_power.reshape(-1, 4)[:, 1:] = (-additional_Sbus[buses] * nc.Sbase / 3.0)[:, None]
                empty: CxVec = np.zeros(4 * len(buses), dtype=complex)
                self.power_bus_idx = np.concatenate((self.power_bus_idx, buses))
                self.power_star = np.concatenate((self.power_star, phase_power))
                self.power_delta = np.concatenate((self.power_delta, empty))
                self.power_floating = np.concatenate((self.power_floating, empty))
                self.current_star = np.concatenate((self.current_star, empty))
                self.current_delta = np.concatenate((self.current_delta, empty))
                self.current_floating = np.concatenate((self.current_floating, empty))
            else:
                pass
        else:
            pass
        self.S0: CxVec = S0[self.mask].copy()
        self.positive_sequence: PositiveSequenceControl = PositiveSequenceControl(nc, self.bus_lookup)
        self._init_facts(nc, self.positive_sequence.bus_idx, logger)
        regular: IntVec = self.positive_sequence.regular_idx
        asynchronous: BoolVec = nc.generator_data.tpe_int[regular] == GeneratorType.Asynchronous.idx()
        self.regular_generator_idx: IntVec = regular[~asynchronous]
        self.asynchronous_generator_idx: IntVec = regular[asynchronous]

        self.Qmin = expand3ph(Qmin)[self.mask] * 100e6
        self.Qmax = expand3ph(Qmax)[self.mask] * 100e6

        # U1 regulation retains all phase balance equations; its extra Q unknown
        # and voltage constraint replace the three fixed phase magnitudes.
        bus_types: IntVec = self.nc.bus_data.bus_types.copy()
        bus_types[self.positive_sequence.bus_idx] = BusMode.PQ_tpe.value
        vd, pq, pv, pqv, p, no_slack = compile_types(
            Pbus=S0.real,
            types=bus_types
        )

        self.vd = expand_slice_indices_3ph(vd, self.bus_lookup)
        self.pq = expand_slice_indices_3ph(pq, self.bus_lookup)
        # A physical synchronous slack prescribes complex U1, retaining ABC unknowns.
        self.pq = np.r_[self.pq, self.positive_sequence.slack_phases.ravel()]
        self.pv = expand_slice_indices_3ph(pv, self.bus_lookup)
        self.pqv = expand_slice_indices_3ph(pqv, self.bus_lookup)
        self.p = expand_slice_indices_3ph(p, self.bus_lookup)
        self.no_slack = expand_slice_indices_3ph(no_slack, self.bus_lookup)

        self.idx_dVa = np.r_[self.pv, self.pq, self.pqv, self.p]
        self.idx_dVm = np.r_[self.pq, self.p]
        self.idx_dP = self.idx_dVa
        self.idx_dQ = np.r_[self.pq, self.pqv]
        nbus: int = len(self.V)
        self.lookup_p: IntVec = make_lookup(size=nbus, indices=self.idx_dP)
        self.lookup_q: IntVec = make_lookup(size=nbus, indices=self.idx_dQ)
        self.lookup_angle: IntVec = make_lookup(size=nbus, indices=self.idx_dVa)
        self.lookup_magnitude: IntVec = make_lookup(size=nbus, indices=self.idx_dVm)

        # ybus: csc_matrix = admittances[0]
        # yf: csc_matrix = admittances[1]
        # yt: csc_matrix = admittances[2]
        # mask: BoolVec = admittances[4]
        # full_lookup: IntVec = admittances[5]

        # self.Ybus, self.Yf, self.Yt, self.Yshunt_bus, self.mask, self.bus_lookup, self.branch_lookup = compute_ybus(nc)

        self.common_mode: CommonModeControl = CommonModeControl(
            nc=nc,
            ybus=self.Ybus_full,
            yf=self.Yf_full,
            yt=self.Yt_full,
            mask=self.bus_lookup_full >= 0,
            full_lookup=self.bus_lookup_full,
            lookup=self.bus_lookup,
            idx_p=self.idx_dP,
            idx_q=self.idx_dQ,
            positive=self.positive_sequence,
            reduced_ybus=self.Ybus
        )
        # Passive islands can be fully reconstructed without a Newton step.
        self.coupled_enabled: bool = False
        self.dc_bus_indices: IntVec = np.zeros(0, dtype=int)
        self.dc_bus_lookup: IntVec = np.zeros(0, dtype=int)
        self.dc_branch_indices: IntVec = np.zeros(0, dtype=int)
        self.dc_converter_indices: IntVec = np.zeros(0, dtype=int)
        self.dc_conductance: csc_matrix = csc_matrix((0, 0), dtype=float)
        self.dc_converter_incidence: csc_matrix = csc_matrix((0, 0), dtype=float)
        self.dc_positive_terminals: IntVec = np.zeros(0, dtype=int)
        self.dc_exp_bus_local: IntVec = np.zeros(0, dtype=int)
        self.dc_exp_power: Vec = np.zeros(0, dtype=float)
        self.dc_exp_alpha: Vec = np.zeros(0, dtype=float)
        self.coupled_nc: NumericalCircuit | None = None
        self.coupled_logger: Logger = logger
        self.lcc_indices: IntVec = np.zeros(0, dtype=int)
        self.converter_current: Vec = np.zeros(0, dtype=float)
        self.dc_free: IntVec = np.zeros(0, dtype=int)
        self.alpha: Vec = np.zeros(0, dtype=float)
        self.overlap: Vec = np.zeros(0, dtype=float)
        if self.size() == 0:
            self.Scalc = compute_power(self.Ybus, self.V)
            self._error = self.passive_current_error(self.V)
            self._converged = self._error < self.options.tolerance
        else:
            pass

    def _ac_x2var(self, x: Vec) -> None:
        """
        Convert AC X to decision variables
        :param x: solution vector
        """
        a = len(self.idx_dVa)
        b = a + len(self.idx_dVm)
        c = b + len(self.positive_sequence.q)

        # update the vectors
        self.Va[self.idx_dVa] = x[0:a]
        self.Vm[self.idx_dVm] = x[a:b]
        self.positive_sequence.q[:] = x[b:c]
        self._facts_x2var(x[c:])

    def _ac_var2x(self) -> Vec:
        """
        Convert the internal AC decision variables into the vector
        :return: Vector
        """
        return np.r_[
            self.Va[self.idx_dVa],
            self.Vm[self.idx_dVm],
            self.positive_sequence.q,
            self._facts_var2x()
        ]

    def x2var(self, x: Vec) -> None:
        """Convert X to decision variables.

        :param x: Solution vector.
        """
        if not self.coupled_enabled:
            self._ac_x2var(x)
        else:
            n_ac: int = self.ac_size()
            n_dc: int = len(self.dc_free)
            n: int = len(self.converter_current)
            k: int = len(self.lcc_indices)
            n_base: int = n_ac + n_dc + 3 * n
            if x.shape != (n_base + 2 * k,):
                raise ValueError("Coupled AC/DC Newton vector has incorrect length")
            else:
                pass
            self.voltage_dc[self.dc_free] = x[n_ac:n_ac + n_dc]
            self.converter_current[:] = x[n_ac + n_dc:n_ac + n_dc + n]
            self.active_ac[:] = x[n_ac + n_dc + n:n_ac + n_dc + 2 * n]
            self.reactive_ac[:] = x[n_ac + n_dc + 2 * n:n_base]
            if k > 0:
                self.alpha[:] = x[n_base:n_base + k]
                self.overlap[:] = x[n_base + k:]
            else:
                pass
            self.set_converter_injections(self.ac_buses, -self.active_ac - 1j * self.reactive_ac)
            self._ac_x2var(x[:n_ac])
            self.V = polar_to_rect(self.Vm, self.Va)

    def var2x(self) -> Vec:
        """Convert the internal decision variables into the vector.

        :return: Vector.
        """
        if not self.coupled_enabled:
            return self._ac_var2x()
        else:
            x_base: Vec = np.concatenate((self._ac_var2x(), self.voltage_dc[self.dc_free],
                                          self.converter_current, self.active_ac, self.reactive_ac))
            if len(self.lcc_indices) > 0:
                return np.concatenate((x_base, self.alpha, self.overlap))
            else:
                return x_base

    def update_bus_types(self, pq: IntVec, pv: IntVec, pqv: IntVec, p: IntVec) -> None:
        """

        :param pq:
        :param pv:
        :param pqv:
        :param p:
        :return:
        """
        self.pq = pq
        self.pv = pv
        self.pqv = pqv
        self.p = p

        self.idx_dVa = np.r_[self.pv, self.pq, self.pqv, self.p]
        self.idx_dVm = np.r_[self.pq, self.p]
        self.idx_dP = self.idx_dVa
        self.idx_dQ = np.r_[self.pq, self.pqv]
        nbus: int = len(self.V)
        self.lookup_p = make_lookup(size=nbus, indices=self.idx_dP)
        self.lookup_q = make_lookup(size=nbus, indices=self.idx_dQ)
        self.lookup_angle = make_lookup(size=nbus, indices=self.idx_dVa)
        self.lookup_magnitude = make_lookup(size=nbus, indices=self.idx_dVm)

        self.common_mode: CommonModeControl = CommonModeControl(
            nc=self.nc,
            ybus=self.Ybus_full,
            yf=self.Yf_full,
            yt=self.Yt_full,
            mask=self.bus_lookup_full >= 0,
            full_lookup=self.bus_lookup_full,
            lookup=self.bus_lookup,
            idx_p=self.idx_dP,
            idx_q=self.idx_dQ,
            positive=self.positive_sequence,
            reduced_ybus=self.Ybus
        )

    def ac_size(self) -> int:
        """
        Size of the AC + FACTS Jacobian block
        :return:
        """
        return len(self.idx_dVa) + len(self.idx_dVm) + len(self.positive_sequence.q) + self._facts_size()

    def size(self) -> int:
        """
        Size of the jacobian matrix
        :return:
        """
        if not self.coupled_enabled:
            return self.ac_size()
        else:
            return self.ac_size() + len(self.dc_free) + 3 * len(self.converter_current) + 2 * len(self.lcc_indices)

    def set_converter_injections(self, ac_buses: IntVec, power_injection: CxVec) -> None:
        """Set phase-balanced converter injections for this AC subnetwork.

        The coupled formulation supplies total AC-side power injections in
        system per unit, opposite to the converter terminal-power convention.
        Mapping is local to this AC numerical circuit.

        :param ac_buses: Local AC bus index for each connected converter.
        :param power_injection: Complex power injected by each converter in system pu.
        :return: None.
        :raises ValueError: If indices, phases, or injection values are invalid.
        """
        if ac_buses.ndim != 1 or power_injection.shape != ac_buses.shape:
            raise ValueError("Converter buses and power must have matching vector shapes")
        else:
            pass
        if np.any(ac_buses < 0) or np.any(ac_buses >= self.nc.nbus) or np.any(~np.isfinite(power_injection)):
            raise ValueError("Invalid converter AC bus or power")
        else:
            pass
        phases: np.ndarray = self.bus_lookup[4 * ac_buses[:, None] + np.arange(1, 4)]
        if np.any(phases < 0):
            raise ValueError("Converter AC terminal requires three retained phases")
        else:
            pass
        self.converter_ac_buses = ac_buses.copy()
        self.converter_ac_power = power_injection.copy()

    def add_converter_voltage_derivatives(self, voltage: CxVec, d_va: np.ndarray, d_vm: np.ndarray) -> None:
        """Add vectorized converter injection derivatives to local bus blocks.

        :param voltage: Retained conductor voltages in per unit.
        :param d_va: Local injection angle derivatives, modified in place.
        :param d_vm: Local injection magnitude derivatives, modified in place.
        :return: None.
        """
        if len(self.converter_ac_buses) > 0:
            phases: np.ndarray = self.bus_lookup[4 * self.converter_ac_buses[:, None] + np.arange(1, 4)]
            phase_voltage: np.ndarray = voltage[phases]
            rotation: CxVec = np.exp(-2j * np.pi / 3.0 * np.arange(3))
            voltage_positive: CxVec = phase_voltage @ rotation.conj() / 3.0
            if np.any(np.abs(voltage_positive) == 0.0) or np.any(np.abs(phase_voltage) == 0.0):
                raise ValueError("Converter AC phase and positive-sequence voltages must be nonzero")
            else:
                pass
            base: np.ndarray = (-np.conj(self.converter_ac_power / voltage_positive ** 2)[:, None, None]
                                * rotation[None, :, None] * rotation[None, None, :] / 3.0)
            angle: np.ndarray = base * np.conj(1j * phase_voltage)[:, None, :]
            magnitude: np.ndarray = base * np.conj(phase_voltage / np.abs(phase_voltage))[:, None, :]
            rows: np.ndarray = np.arange(1, 4)[None, :, None]
            columns: np.ndarray = np.arange(1, 4)[None, None, :]
            np.add.at(d_va, (self.converter_ac_buses[:, None, None], rows, columns), angle)
            np.add.at(d_vm, (self.converter_ac_buses[:, None, None], rows, columns), magnitude)
        else:
            pass

    def converter_power_jacobian(self, voltage: CxVec) -> csc_matrix:
        """Differentiate AC residual rows with respect to converter P and Q.

        Columns are all active-power injections followed by all reactive-power
        injections in converter order. Apply the same ideal-source projections
        and voltage-reference row replacements as the main AC residual.

        :param voltage: Retained phase voltages in per unit.
        :return: Sparse CSC AC-residual derivative with respect to converter power.
        :raises ValueError: If a converter terminal voltage is invalid.
        """
        n: int = len(self.converter_ac_buses)
        n_conductors: int = len(voltage)
        phases: np.ndarray = self.bus_lookup[4 * self.converter_ac_buses[:, None] + np.arange(1, 4)]
        phase_voltage: np.ndarray = voltage[phases]
        rotation: CxVec = np.exp(-2j * np.pi / 3.0 * np.arange(3))
        voltage_positive: CxVec = phase_voltage @ rotation.conj() / 3.0
        if np.any(~np.isfinite(phase_voltage)) or np.any(np.abs(phase_voltage) == 0.0) or np.any(np.abs(voltage_positive) == 0.0):
            raise ValueError("Converter AC phase and positive-sequence voltages must be nonzero and finite")
        else:
            pass
        unit: CxVec = voltage / np.abs(voltage)
        d_p: np.ndarray = -np.conj(1.0 / voltage_positive)[:, None] * rotation[None, :] / unit[phases]
        d_q: np.ndarray = -1j * d_p
        columns: IntVec = np.repeat(np.arange(n), 3)
        raw: csc_matrix = csc_matrix((np.concatenate((d_p.ravel(), d_q.ravel())),
                                      (np.tile(phases.ravel(), 2), np.concatenate((columns, columns + n)))),
                                     shape=(n_conductors, 2 * n))
        groups: np.ndarray = self.common_mode.source_phases
        weights: np.ndarray = self.common_mode.source_weights
        if len(groups) > 0:
            local_unit: np.ndarray = unit[groups]
            projector: np.ndarray = (weights[:, :, None] * weights[:, None, :].conj()
                                     * local_unit[:, None, :] / local_unit[:, :, None] / 3.0)
            row: np.ndarray = np.broadcast_to(groups[:, :, None], projector.shape)
            column: np.ndarray = np.broadcast_to(groups[:, None, :], projector.shape)
            projection: csc_matrix = csc_matrix((projector.ravel(), (row.ravel(), column.ravel())),
                                                 shape=(n_conductors, n_conductors))
            raw = raw - projection @ raw
        else:
            pass
        result: csc_matrix = vstack((raw[self.idx_dP, :].real, raw[self.idx_dQ, :].imag,
                                     csc_matrix((len(self.positive_sequence.q) + self._facts_size(), 2 * n))),
                                    format='csc')
        keep: Vec = np.ones(result.shape[0])
        keep[self.common_mode.constraint_real_rows] = 0.0
        keep[self.common_mode.constraint_imag_rows] = 0.0
        return (diags(keep, format='csc') @ result).tocsc()

    def generator_currents(self, voltage: CxVec, q: Vec) -> CxVec:
        """Combine legacy injections and U1 sources with their passive sequence responses.

        :param voltage: Retained phase voltages in pu.
        :param q: U1 regulator reactive powers in system pu.
        :return: Generator currents in MW / pu voltage.
        """
        currents: CxVec = compute_generators(
            bus_idx=self.nc.generator_data.bus_idx[self.regular_generator_idx],
            bus_lookup=self.bus_lookup,
            V=voltage,
            P=self.nc.generator_data.p[self.regular_generator_idx],
            Q=self.nc.generator_data.q[self.regular_generator_idx],
            control_mode_int=self.nc.generator_data.control_mode_int[self.regular_generator_idx]
        )
        # Asynchronous machines replace the fixed PQ injection, including on a
        # bus shared with a voltage regulator. Their reactive power is not a setpoint.
        gen: int
        for gen in self.asynchronous_generator_idx:
            phases: IntVec = self.bus_lookup[4 * self.nc.generator_data.bus_idx[gen] + np.array((1, 2, 3))]
            if np.any(phases < 0):
                raise ValueError('Asynchronous generator requires all three phases: '
                                 + str(self.nc.generator_data.names[gen]))
            else:
                pass
            y0: complex = 0j
            connection: int = self.nc.generator_data.conn[gen]
            if connection == ShuntConnectionType.GroundedStar.idx():
                z0: complex = complex(self.nc.generator_data.r0[gen], self.nc.generator_data.x0[gen])
                if not np.isfinite(z0) or abs(z0) < 1e-12:
                    raise ValueError('Asynchronous generator Z0 must be finite and nonzero for Yg: '
                                     + str(self.nc.generator_data.names[gen]) + '. Check R0/X0 and grounding data.')
                else:
                    # R0/X0 use the system base; the equivalent uses the machine base.
                    y0 = self.nc.Sbase / (self.nc.generator_data.snom[gen] * z0)
            elif connection in (ShuntConnectionType.Delta.idx(), ShuntConnectionType.FloatingStar.idx()):
                pass
            else:
                raise ValueError('Asynchronous generator with an explicit neutral is not supported in ABC: '
                                 + str(self.nc.generator_data.names[gen]))
            try:
                currents[phases] += asynchronous_gen_currents(
                    voltage=voltage[phases], Rs=self.nc.generator_data.Rs[gen],
                    Xs=self.nc.generator_data.Xs[gen], Xm=self.nc.generator_data.Xm[gen],
                    Rr=self.nc.generator_data.Rr[gen], Xr=self.nc.generator_data.Xr[gen],
                    P=self.nc.generator_data.p[gen], Sr=self.nc.generator_data.snom[gen], y0=y0)
            except ValueError as error:
                raise ValueError(str(self.nc.generator_data.names[gen]) + ': ' + str(error)) from error
        self.positive_sequence.add_currents(currents, voltage, q)
        if len(self.converter_ac_buses) > 0:
            converter_currents: CxVec = np.zeros_like(currents)
            add_converter_phase_currents(converter_currents, self.bus_lookup, self.converter_ac_buses,
                                         voltage, self.converter_ac_power)
            currents += converter_currents * (self.nc.Sbase / 3.0)
        else:
            pass
        return currents

    def compute_f(self, x: Vec) -> Vec:
        """
        Compute the function residual
        :param x: Solution vector
        :return: f
        """

        a = len(self.idx_dVa)
        b = a + len(self.idx_dVm)
        c = b + len(self.positive_sequence.q)

        # copy the sliceable vectors
        Va = self.Va.copy()
        Vm = self.Vm.copy()

        # update the vectors
        Va[self.idx_dVa] = x[0:a]
        Vm[self.idx_dVm] = x[a:b]

        V = polar_to_rect(Vm, Va)

        # compute the function residual
        # Assumes the internal vars were updated already with self.x2var()

        Igen = self.generator_currents(V, x[b:c]) + self._facts_currents(V, x[c:]) * (self.nc.Sbase / 3.0)

        (Ipower,
         Y_power_linear,
         floating_power) = compute_power_loads(
            bus_idx=self.power_bus_idx,
            bus_lookup=self.bus_lookup,
            V=V,
            Sstar=self.power_star,
            Sfloating=self.power_floating,
            Sdelta=self.power_delta
        )
        if len(self.exp_bus_idx) > 0:
            Ipower = Ipower + compute_exponential_loads(
                bus_idx=self.exp_bus_idx,
                bus_lookup=self.bus_lookup,
                V=V,
                Sstar=self.exp_star,
                Sdelta=self.exp_delta,
                alpha=self.exp_alpha,
                beta=self.exp_beta,
            )
        else:
            pass

        (Icurrent,
         Y_current_linear,
         floating_current) = compute_current_loads(
            bus_idx=self.power_bus_idx,
            bus_lookup=self.bus_lookup,
            V=V,
            Istar=self.current_star,
            Idelta=self.current_delta,
            Ifloating=self.current_floating
        )

        Ibus = (Igen + Ipower + Icurrent) / (self.nc.Sbase / 3) / (V / np.abs(V))
        Icalc = compute_current(self.Ybus, V) / (V / np.abs(V))

        dI = (Icalc - Ibus)  # compute the mismatch
        self.common_mode.remove_ideal_current(V, dI)
        _f = np.r_[
            dI[self.idx_dP].real,
            dI[self.idx_dQ].imag,
            self.positive_sequence.residual(V, x[b:c]),
            self._facts_residual(V, x[c:])
        ]

        self.common_mode.apply(V, _f)
        return _f

    def _ac_check_error(self, x: Vec) -> Tuple[float, Vec]:
        """
        Check error of the solution without affecting the problem
        :param x: Solution vector
        :return: error
        """
        a = len(self.idx_dVa)
        b = a + len(self.idx_dVm)
        c = b + len(self.positive_sequence.q)

        # update the vectors
        Va = self.Va.copy()
        Vm = self.Vm.copy()
        Va[self.idx_dVa] = x[0:a]
        Vm[self.idx_dVm] = x[a:b]

        # compute the complex voltage
        V = polar_to_rect(Vm, Va)

        # compute the function residual
        # Assumes the internal vars were updated already with self.x2var()

        Igen = self.generator_currents(V, x[b:c]) + self._facts_currents(V, x[c:]) * (self.nc.Sbase / 3.0)

        (Ipower,
         Y_power_linear,
         floating_power) = compute_power_loads(bus_idx=self.power_bus_idx,
                                                       bus_lookup=self.bus_lookup,
                                                       V=V,
                                                       Sstar=self.power_star,
                                                       Sfloating=self.power_floating,
                                                       Sdelta=self.power_delta)
        if len(self.exp_bus_idx) > 0:
            Ipower = Ipower + compute_exponential_loads(
                bus_idx=self.exp_bus_idx,
                bus_lookup=self.bus_lookup,
                V=V,
                Sstar=self.exp_star,
                Sdelta=self.exp_delta,
                alpha=self.exp_alpha,
                beta=self.exp_beta,
            )
        else:
            pass

        (Icurrent,
         Y_current_linear,
         floating_current) = compute_current_loads(bus_idx=self.power_bus_idx,
                                                           bus_lookup=self.bus_lookup,
                                                           V=V,
                                                           Istar=self.current_star,
                                                           Idelta=self.current_delta,
                                                           Ifloating=self.current_floating)

        Ibus = (Igen + Ipower + Icurrent) / (self.nc.Sbase / 3) / (V / np.abs(V))
        Icalc = compute_current(self.Ybus, V) / (V / np.abs(V))

        # print('\nIbus =', abs(Ibus))
        # print('Icalc =', abs(Icalc))

        dI = (Icalc - Ibus)  # compute the mismatch
        self.common_mode.remove_ideal_current(V, dI)
        _f = np.r_[
            dI[self.idx_dP].real,
            dI[self.idx_dQ].imag,
            self.positive_sequence.residual(V, x[b:c]),
            self._facts_residual(V, x[c:])
        ]

        # compute the error
        original_error: float = compute_fx_error(_f)
        self.common_mode.apply(V, _f)
        return max(original_error, compute_fx_error(_f), self.passive_current_error(V)), x

    def reconstruct_voltage(self, voltage: CxVec) -> CxVec:
        """Recover passive voltages with compensated sums of the existing lift coefficients.

        :param voltage: Retained solver voltages in pu.
        :return: Full voltages, including the original passive conductors.
        """
        if self.voltage_lift is None:
            return voltage
        full: CxVec = np.empty(self.voltage_lift.shape[0], dtype=complex)
        for row in range(len(full)):
            start, end = self.voltage_lift.indptr[row:row + 2]
            terms: CxVec = self.voltage_lift.data[start:end] * voltage[self.voltage_lift.indices[start:end]]
            full[row] = (complex(fsum(terms.real), fsum(terms.imag)) if np.all(np.isfinite(terms))
                         else np.sum(terms))
        return full

    def passive_current_error(self, voltage: CxVec) -> float:
        """Check original eliminated KCL after voltage reconstruction, including roundoff.

        :param voltage: Retained solver voltages in pu.
        :return: Largest eliminated current residual in pu.
        """
        if self.voltage_lift is None:
            return 0.0
        return float(np.max(np.abs(self.passive_admittance @ self.reconstruct_voltage(voltage))))

    def _ac_update(self, x: Vec, update_controls: bool = False) -> Tuple[float, bool, Vec, Vec]:
        """
        Update step
        :param x: Solution vector
        :param update_controls:
        :return: error, converged?, x
        """
        # set the problem state
        self._ac_x2var(x)

        # compute the complex voltage
        self.V = polar_to_rect(self.Vm, self.Va)

        # compute the function residual
        # Assumes the internal vars were updated already with self.x2var()

        Igen = self.generator_currents(self.V, self.positive_sequence.q) + self._facts_currents(self.V) * (self.nc.Sbase / 3.0)

        (Ipower,
         Y_power_linear,
         self.Un_floating_power) = compute_power_loads(bus_idx=self.power_bus_idx,
                                                       bus_lookup=self.bus_lookup,
                                                       V=self.V,
                                                       Sstar=self.power_star,
                                                       Sfloating=self.power_floating,
                                                       Sdelta=self.power_delta)
        if len(self.exp_bus_idx) > 0:
            Ipower = Ipower + compute_exponential_loads(
                bus_idx=self.exp_bus_idx,
                bus_lookup=self.bus_lookup,
                V=self.V,
                Sstar=self.exp_star,
                Sdelta=self.exp_delta,
                alpha=self.exp_alpha,
                beta=self.exp_beta,
            )
        else:
            pass

        (Icurrent,
         Y_current_linear,
         self.Un_floating_current) = compute_current_loads(bus_idx=self.power_bus_idx,
                                                           bus_lookup=self.bus_lookup,
                                                           V=self.V,
                                                           Istar=self.current_star,
                                                           Idelta=self.current_delta,
                                                           Ifloating=self.current_floating)

        Ibus = (Igen + Ipower + Icurrent) / (self.nc.Sbase / 3) / (self.V / np.abs(self.V))
        Icalc = compute_current(self.Ybus, self.V) / (self.V / np.abs(self.V))
        self.Scalc = compute_power(self.Ybus, self.V)

        dI = (Icalc - Ibus)  # compute the mismatch
        self.common_mode.remove_ideal_current(self.V, dI)
        self._f = np.r_[
            dI[self.idx_dP].real,
            dI[self.idx_dQ].imag,
            self.positive_sequence.residual(self.V, self.positive_sequence.q),
            self._facts_residual(self.V)
        ]

        # Keep every original KCL/control equation in the convergence check. A reference
        # must never hide an incompatible injection in the replaced equation.
        original_error: float = compute_fx_error(self._f)
        self.common_mode.apply(self.V, self._f)
        self._error = max(original_error, compute_fx_error(self._f), self.passive_current_error(self.V))

        # review reactive power limits
        # it is only worth checking Q limits with a low error
        # since with higher errors, the Q values may be far from realistic
        # finally, the Q control only makes sense if there are pv nodes
        if update_controls and self._error < self._controls_tol:
            if self.options.control_Q:
                any_change = self.positive_sequence.enforce_limits()
            else:
                any_change = False
            if self._facts_enforce_limits(self.V):
                any_change = True
            else:
                pass

            # PositiveSequenceControl limits the equipment-Q unknown directly.
            # Keep phase load KCL intact; a second balanced-net-Q transition
            # would overwrite S0 without changing these current-injection laws.

            # update Slack control
            if self.options.distributed_slack:
                ok, delta = compute_slack_distribution(Scalc=self.Scalc,
                                                       vd=self.vd,
                                                       bus_installed_power=expand3ph(self.nc.bus_data.installed_power)[
                                                           self.mask])
                if ok:
                    any_change = True
                    # Update the objective power to reflect the slack distribution
                    self.S0 += delta

            if any_change:
                # recompute the error based on the new Scalc and S0
                self._f = self._ac_fx()

                # compute the error
                self._error, _ = self._ac_check_error(x)

        # converged?
        self._converged = self._error < self.options.tolerance

        return self._error, self._converged, x, self.f

    def _ac_fx(self) -> Vec:
        """
        # Scalc = V · (Y x V - I)^*
        # Sbus = S0 + I0*Vm + Y0*Vm^2
        :return:
        """

        # NOTE: Assumes the internal vars were updated already with self.x2var()

        Igen = self.generator_currents(self.V, self.positive_sequence.q) + self._facts_currents(self.V) * (self.nc.Sbase / 3.0)

        Ipower, Y_power_linear, self.Un_floating_power = compute_power_loads(bus_idx=self.power_bus_idx,
                                                                             bus_lookup=self.bus_lookup,
                                                                             V=self.V,
                                                                             Sstar=self.power_star,
                                                                             Sfloating=self.power_floating,
                                                                             Sdelta=self.power_delta)
        if len(self.exp_bus_idx) > 0:
            Ipower = Ipower + compute_exponential_loads(
                bus_idx=self.exp_bus_idx,
                bus_lookup=self.bus_lookup,
                V=self.V,
                Sstar=self.exp_star,
                Sdelta=self.exp_delta,
                alpha=self.exp_alpha,
                beta=self.exp_beta,
            )
        else:
            pass

        Icurrent, Y_current_linear, self.Un_floating_current = compute_current_loads(bus_idx=self.power_bus_idx,
                                                                                     bus_lookup=self.bus_lookup,
                                                                                     V=self.V,
                                                                                     Istar=self.current_star,
                                                                                     Idelta=self.current_delta,
                                                                                     Ifloating=self.current_floating)

        Ibus = (Igen + Ipower + Icurrent) / (self.nc.Sbase / 3) / (self.V / np.abs(self.V))
        Icalc = compute_current(self.Ybus, self.V) / (self.V / np.abs(self.V))

        dI = Icalc - Ibus
        self.common_mode.remove_ideal_current(self.V, dI)
        self._f = np.r_[dI[self.idx_dP].real, dI[self.idx_dQ].imag,
                        self.positive_sequence.residual(self.V, self.positive_sequence.q),
                        self._facts_residual(self.V)]

        self.common_mode.apply(self.V, self._f)
        return self._f

    def _ac_jacobian(self, autodiff: bool = False) -> CscTuple:
        """Build the Jacobian of ``fx`` in the current solver coordinates.

        Evaluate injections exactly as ``fx`` does, collect analytical source
        derivatives, and let the CSC kernel add local load derivatives and
        differentiate the rotated current balance. Append reactive-control
        columns and U1 or limited-Q rows, then replace common-mode rows.

        Rows are real KCL, imaginary KCL, and control equations; columns are
        voltage angles, voltage magnitudes, and reactive-control coordinates.

        :param autodiff: Use the finite-difference comparison path.
        :return: Current-equation Jacobian in solver coordinate order.
        """
        if self.Ybus.format != 'csc':
            self.Ybus = self.Ybus.tocsc()
        else:
            pass

        if autodiff:
            return calc_autodiff_jacobian(func=self.compute_f, x=self.var2x(), h=1e-8)
        else:
            pass

        Igen: CxVec = (self.generator_currents(
            voltage=self.V,
            q=self.positive_sequence.q) + self._facts_currents(self.V) * (self.nc.Sbase / 3.0))

        Ipower, _, _ = compute_power_loads(
            bus_idx=self.power_bus_idx,
            bus_lookup=self.bus_lookup,
            V=self.V,
            Sstar=self.power_star,
            Sfloating=self.power_floating,
            Sdelta=self.power_delta)
        if len(self.exp_bus_idx) > 0:
            Ipower = Ipower + compute_exponential_loads(
                bus_idx=self.exp_bus_idx,
                bus_lookup=self.bus_lookup,
                V=self.V,
                Sstar=self.exp_star,
                Sdelta=self.exp_delta,
                alpha=self.exp_alpha,
                beta=self.exp_beta,
            )
        else:
            pass

        Icurrent, _, _ = compute_current_loads(
            bus_idx=self.power_bus_idx,
            bus_lookup=self.bus_lookup,
            V=self.V,
            Istar=self.current_star,
            Idelta=self.current_delta,
            Ifloating=self.current_floating)

        source_dVa, source_dVm, source_dq = self.positive_sequence.current_derivative_blocks(
            voltage=self.V,
            q=self.positive_sequence.q,
            bus_lookup=self.bus_lookup)
        if len(self.exp_bus_idx) > 0:
            exp_dVa, exp_dVm = exponential_load_derivative_blocks(
                nbus=self.nc.nbus,
                bus_idx=self.exp_bus_idx,
                bus_lookup=self.bus_lookup,
                V=self.V,
                Sstar=self.exp_star,
                Sdelta=self.exp_delta,
                alpha=self.exp_alpha,
                beta=self.exp_beta,
                scale=3.0 / self.nc.Sbase,
            )
            source_dVa += exp_dVa
            source_dVm += exp_dVm
        else:
            pass
        self.add_converter_voltage_derivatives(self.V, source_dVa, source_dVm)

        jacobian: CscTuple = create_J_Ibus_csc(
            Yx=self.Ybus.data,
            Yp=self.Ybus.indptr,
            Yi=self.Ybus.indices,
            V=self.V,
            idx_dtheta=self.idx_dVa,
            idx_dVm=self.idx_dVm,
            idx_dP=self.idx_dP,
            idx_dQ=self.idx_dQ,
            lookup_p=self.lookup_p,
            lookup_q=self.lookup_q,
            lookup_angle=self.lookup_angle,
            lookup_magnitude=self.lookup_magnitude,
            Igen=Igen,
            Ipower=Ipower,
            Icurrent=Icurrent,
            bus_lookup=self.bus_lookup,
            load_bus_idx=self.power_bus_idx,
            Sstar=self.power_star,
            Sfloating=self.power_floating,
            Sdelta=self.power_delta,
            Istar=self.current_star,
            Idelta=self.current_delta,
            Ifloating=self.current_floating,
            source_dVa=source_dVa,
            source_dVm=source_dVm,
            source_dq=source_dq,
            control_phases=self.positive_sequence.phases,
            control_rotation=self.positive_sequence.rotation,
            control_limited=self.positive_sequence.limited,
            regular_generator_idx=self.regular_generator_idx,
            asynchronous_generator_idx=self.asynchronous_generator_idx,
            generator_bus_idx=self.nc.generator_data.bus_idx,
            generator_conn=self.nc.generator_data.conn,
            generator_p=self.nc.generator_data.p,
            generator_q=self.nc.generator_data.q,
            generator_control_mode=self.nc.generator_data.control_mode_int,
            generator_r0=self.nc.generator_data.r0,
            generator_x0=self.nc.generator_data.x0,
            generator_rs=self.nc.generator_data.Rs,
            generator_xs=self.nc.generator_data.Xs,
            generator_xm=self.nc.generator_data.Xm,
            generator_rr=self.nc.generator_data.Rr,
            generator_xr=self.nc.generator_data.Xr,
            generator_snom=self.nc.generator_data.snom,
            system_base=self.nc.Sbase)

        if self._facts_has_devices():
            lookup_q_off: IntVec = np.where(self.lookup_q >= 0, self.lookup_q + len(self.idx_dP), -1)
            lookup_mag_off: IntVec = np.where(self.lookup_magnitude >= 0,
                                              self.lookup_magnitude + len(self.idx_dVa), -1)
            j_sp: csc_matrix = mat_to_scipy(jacobian)
            j_sp = j_sp + self._facts_kcl_voltage_jacobian(
                self.V, j_sp.shape[0], j_sp.shape[1],
                self.lookup_p, lookup_q_off, self.lookup_angle, lookup_mag_off)
            jacobian = scipy_to_mat(j_sp)
        else:
            pass

        mismatch: CxVec = (self.Ybus @ self.V - (Igen + Ipower + Icurrent) * (3.0 / self.nc.Sbase)) / (
            self.V / np.abs(self.V))
        jacobian = self.common_mode.project_jacobian(
            jacobian=jacobian, voltage=self.V, mismatch=mismatch,
            lookup_p=self.lookup_p, lookup_q=self.lookup_q, lookup_angle=self.lookup_angle)
        if len(self.common_mode.constraint_real_rows) > 0:
            jacobian = apply_common_mode_jacobian(
                Jx=jacobian[4], Jp=jacobian[3], Ji=jacobian[2],
                nrows=jacobian[0], ncols=jacobian[1],
                voltage=self.V, idx_dVa=self.idx_dVa, idx_dVm=self.idx_dVm,
                constraints_x=self.common_mode.constraints.data,
                constraints_p=self.common_mode.constraints.indptr,
                constraints_i=self.common_mode.constraints.indices,
                real_rows=self.common_mode.constraint_real_rows,
                imag_rows=self.common_mode.constraint_imag_rows)
        else:
            pass

        if self._facts_size() > 0:
            j_sp = mat_to_scipy(jacobian)
            j_sp = self._facts_augment_jacobian(
                j_sp, self.V, self.lookup_p, lookup_q_off, self.lookup_angle, lookup_mag_off)
            jacobian = scipy_to_mat(j_sp)
        else:
            pass

        # Kernels differentiate the physical radius abs(V). Newton retains
        # signed Vm coordinates, especially for a neutral starting near zero.
        # dV/dVm reverses when Vm is negative; apply that exact coordinate
        # change to the complete column, including controls and references.
        n_angle: int = len(self.idx_dVa)
        magnitude: int
        for magnitude in range(len(self.idx_dVm)):
            if self.Vm[self.idx_dVm[magnitude]] < 0.0:
                column: int = n_angle + magnitude
                jacobian[4][jacobian[3][column]:jacobian[3][column + 1]] *= -1.0
            else:
                pass
        return jacobian

    def get_x_names(self) -> List[str]:
        """
        Names matching x
        :return:
        """
        cols = [f'dVa {i}' for i in self.idx_dVa]
        cols += [f'dVm {i}' for i in self.idx_dVm]
        cols += [f'Q U1 bus {i}' for i in self.positive_sequence.bus_idx]

        return cols

    def get_fx_names(self) -> List[str]:
        """
        Names matching fx
        :return:
        """
        rows = [f'dP {i}' for i in self.idx_dP]
        rows += [f'dQ {i}' for i in self.idx_dQ]
        rows += [f'U1 or Q limit bus {i}' for i in self.positive_sequence.bus_idx]

        return rows

    def get_solution(self, elapsed: float, iterations: int) -> NumericPowerFlowResults:
        """
        Get the problem solution
        :param elapsed: Elapsed seconds
        :param iterations: Iteration number
        :return: NumericPowerFlowResults
        """
        voltage: CxVec = self.V
        floating: CxVec = self.Un_floating_current + self.Un_floating_power
        if self.voltage_lift is not None:
            voltage = self.reconstruct_voltage(self.V)
            floating = np.zeros(len(voltage), dtype=complex)
            floating[self.retained] = self.Un_floating_current + self.Un_floating_power
        else:
            pass
        # Compute the Branches power and the slack buses power
        Sf, St, If, It, Vbranch, loading, losses, Sbus, V_expanded = power_flow_post_process_nonlinear_3ph(
            Sbus=self.Scalc,
            V=voltage,
            Vn_floating=floating,
            F=expand_indices_3ph(self.nc.passive_branch_data.F),
            T=expand_indices_3ph(self.nc.passive_branch_data.T),
            pv=self.retained[self.pv],
            vd=self.retained[self.vd],
            Ybus=self.Ybus_full,
            Yf=self.Yf_full,
            Yt=self.Yt_full,
            Yshunt_bus=self.Yshunt_bus_full,
            branch_rates=expand3ph(self.nc.passive_branch_data.rates),
            Sbase=self.nc.Sbase,
            bus_lookup=self.bus_lookup_full,
            branch_lookup=self.branch_lookup
        )

        if self._facts_has_devices():
            self._facts_update_branch_results(
                self.V, self.nc.Sbase, expand3ph(self.nc.passive_branch_data.rates),
                Sf, St, If, It, losses, loading)
        else:
            pass

        # Preserve unambiguous individual PV generator Q for downstream studies.
        generator_q_total: Vec = np.full(self.nc.ngen, np.nan)
        for group_index, bus in enumerate(self.positive_sequence.bus_idx):
            members: IntVec = np.flatnonzero(self.nc.generator_data.active
                                             & (self.nc.generator_data.bus_idx == bus)
                                             & (self.nc.generator_data.tpe_int != GeneratorType.Asynchronous.idx())
                                             & (self.nc.generator_data.control_mode_int == GeneratorControlMode.V.idx()))
            if len(members) == 1:
                generator_q_total[members[0]] = (self.positive_sequence.generator_offset[group_index]
                                                 + self.positive_sequence.generator_share[group_index]
                                                 * self.positive_sequence.q[group_index]) * self.nc.Sbase
            else:
                pass

        return NumericPowerFlowResults(
            V=V_expanded,
            Scalc=Sbus * (self.nc.Sbase / 3),
            m=expand3ph(self.nc.active_branch_data.tap_module),
            tau=expand3ph(self.nc.active_branch_data.tap_angle),
            Sf=Sf,
            St=St,
            If=If,
            It=It,
            loading=loading,
            losses=losses,
            Pfp_vsc=np.zeros(self.nc.nconv, dtype=float),
            Pfn_vsc=np.zeros(self.nc.nconv, dtype=float),
            St_vsc=np.zeros(3 * self.nc.nconv, dtype=complex),
            If_vsc=np.zeros(self.nc.nconv, dtype=float),
            It_vsc=np.zeros(3 * self.nc.nconv, dtype=complex),
            losses_vsc=np.zeros(self.nc.nconv, dtype=float),
            loading_vsc=np.zeros(self.nc.nconv, dtype=float),
            Sf_hvdc=np.zeros(3 * self.nc.nhvdc, dtype=complex),
            St_hvdc=np.zeros(3 * self.nc.nhvdc, dtype=complex),
            losses_hvdc=np.zeros(self.nc.nhvdc, dtype=complex),
            loading_hvdc=np.zeros(self.nc.nhvdc, dtype=complex),
            norm_f=self.error,
            converged=self.converged,
            iterations=iterations,
            elapsed=elapsed,
            generator_q_total=generator_q_total
        )

    def _facts_require_phases(self, buses: IntVec, label: str) -> np.ndarray:
        """Return retained A, B, C phase indices for positive-sequence FACTS buses.

        :param buses: Bus indices in the AC numerical circuit.
        :param label: Device label for diagnostic error messages.
        :return: Array of shape ``(len(buses), 3)``.
        :raises ValueError: If any bus lacks all three retained phases.
        """
        if len(buses) == 0:
            return np.empty((0, 3), dtype=int)
        else:
            phases: np.ndarray = self.bus_lookup[4 * buses[:, None] + np.arange(1, 4)]
            if np.any(phases < 0):
                raise ValueError(f"{label} positive-sequence model requires all three terminal phases")
            else:
                return phases

    def _init_facts(self, nc: NumericalCircuit, ps_bus_idx: IntVec, logger: Logger) -> None:
        """Compile active FACTS devices and allocate their positive-sequence coordinates.

        :param nc: Compiled AC numerical circuit.
        :param ps_bus_idx: Buses already voltage-controlled by PositiveSequenceControl.
        :param logger: Diagnostic logger for voltage-control conflicts and limit switching.
        """
        self.facts_rotation: CxVec = np.exp(-2j * np.pi / 3.0 * np.arange(3))
        vm_claimed: BoolVec = nc.bus_data.bus_types == BusMode.Slack_tpe.value
        if len(ps_bus_idx) > 0:
            vm_claimed[ps_bus_idx] = True
        else:
            pass
        q_list: list[float] = list()

        # 1. STATCOM
        self.facts_statcom_idx: IntVec = np.where(nc.shunt_data.active & nc.shunt_data.is_statcom)[0]
        self.facts_statcom_bus: IntVec = nc.shunt_data.bus_idx[self.facts_statcom_idx]
        self.facts_statcom_phases: np.ndarray = self._facts_require_phases(self.facts_statcom_bus, "STATCOM")
        self.facts_statcom_vset: Vec = nc.shunt_data.vset[self.facts_statcom_idx]
        self.facts_statcom_qset: Vec = nc.shunt_data.qset[self.facts_statcom_idx]
        self.facts_statcom_qmin: Vec = nc.shunt_data.qmin[self.facts_statcom_idx]
        self.facts_statcom_qmax: Vec = nc.shunt_data.qmax[self.facts_statcom_idx]
        self.facts_statcom_snom: Vec = nc.shunt_data.snom[self.facts_statcom_idx]
        self.facts_statcom_controlled: BoolVec = nc.shunt_data.is_controlled[self.facts_statcom_idx].copy()
        self.facts_statcom_clamped: BoolVec = np.zeros(len(self.facts_statcom_idx), dtype=bool)
        self.facts_statcom_q_fixed: Vec = np.where(~self.facts_statcom_controlled, self.facts_statcom_qset, 0.0)
        self.facts_statcom_var_pos: IntVec = np.full(len(self.facts_statcom_idx), -1, dtype=int)
        for row in range(len(self.facts_statcom_idx)):
            b_idx: int = int(self.facts_statcom_bus[row])
            if self.facts_statcom_controlled[row] and self.facts_statcom_vset[row] > 0.0 and not vm_claimed[b_idx]:
                vm_claimed[b_idx] = True
                self.facts_statcom_var_pos[row] = len(q_list)
                q_list.append(0.0)
            else:
                self.facts_statcom_controlled[row] = False

        # 2. SVC
        self.facts_svc_idx: IntVec = np.where(nc.shunt_data.active & nc.shunt_data.is_svc)[0]
        self.facts_svc_bus: IntVec = nc.shunt_data.bus_idx[self.facts_svc_idx]
        self.facts_svc_phases: np.ndarray = self._facts_require_phases(self.facts_svc_bus, "SVC")
        self.facts_svc_vset: Vec = nc.shunt_data.vset[self.facts_svc_idx]
        self.facts_svc_bset: Vec = nc.shunt_data.qset[self.facts_svc_idx]
        self.facts_svc_bmin: Vec = nc.shunt_data.qmin[self.facts_svc_idx]
        self.facts_svc_bmax: Vec = nc.shunt_data.qmax[self.facts_svc_idx]
        self.facts_svc_droop: Vec = nc.shunt_data.q_droop[self.facts_svc_idx]
        self.facts_svc_controlled: BoolVec = nc.shunt_data.is_controlled[self.facts_svc_idx].copy()
        self.facts_svc_droop_active: BoolVec = (
            self.facts_svc_controlled & (self.facts_svc_droop > 0.0) & (self.facts_svc_vset > 0.0))
        self.facts_svc_clamped: BoolVec = np.zeros(len(self.facts_svc_idx), dtype=bool)
        self.facts_svc_b_fixed: Vec = np.where(~self.facts_svc_controlled, self.facts_svc_bset, 0.0)
        self.facts_svc_var_pos: IntVec = np.full(len(self.facts_svc_idx), -1, dtype=int)
        for row in range(len(self.facts_svc_idx)):
            b_idx = int(self.facts_svc_bus[row])
            if self.facts_svc_droop_active[row]:
                self.facts_svc_controlled[row] = False
            elif self.facts_svc_controlled[row] and self.facts_svc_vset[row] > 0.0 and not vm_claimed[b_idx]:
                vm_claimed[b_idx] = True
                self.facts_svc_var_pos[row] = len(q_list)
                q_list.append(0.0)
            else:
                self.facts_svc_controlled[row] = False

        # 3. Synchronous compensators
        self.facts_sc_idx: IntVec = np.where(nc.shunt_data.active & nc.shunt_data.is_synchronous_compensator)[0]
        self.facts_sc_bus: IntVec = nc.shunt_data.bus_idx[self.facts_sc_idx]
        self.facts_sc_phases: np.ndarray = self._facts_require_phases(self.facts_sc_bus, "Synchronous compensator")
        self.facts_sc_vset: Vec = nc.shunt_data.vset[self.facts_sc_idx]
        self.facts_sc_qset: Vec = nc.shunt_data.qset[self.facts_sc_idx]
        self.facts_sc_qmin: Vec = nc.shunt_data.qmin[self.facts_sc_idx]
        self.facts_sc_qmax: Vec = nc.shunt_data.qmax[self.facts_sc_idx]
        self.facts_sc_controlled: BoolVec = nc.shunt_data.is_controlled[self.facts_sc_idx].copy()
        self.facts_sc_clamped: BoolVec = np.zeros(len(self.facts_sc_idx), dtype=bool)
        self.facts_sc_q_fixed: Vec = np.where(~self.facts_sc_controlled, self.facts_sc_qset, 0.0)
        self.facts_sc_var_pos: IntVec = np.full(len(self.facts_sc_idx), -1, dtype=int)
        for row in range(len(self.facts_sc_idx)):
            b_idx = int(self.facts_sc_bus[row])
            if self.facts_sc_controlled[row] and self.facts_sc_vset[row] > 0.0 and not vm_claimed[b_idx]:
                vm_claimed[b_idx] = True
                self.facts_sc_var_pos[row] = len(q_list)
                q_list.append(0.0)
            else:
                self.facts_sc_controlled[row] = False

        # 4. UPFC
        self.facts_upfc_idx: IntVec = np.where(
            nc.active_branch_data.is_upfc & (nc.passive_branch_data.active != 0))[0]
        self.facts_upfc_f: IntVec = nc.passive_branch_data.F[self.facts_upfc_idx]
        self.facts_upfc_t: IntVec = nc.passive_branch_data.T[self.facts_upfc_idx]
        self.facts_upfc_f_phases: np.ndarray = self._facts_require_phases(self.facts_upfc_f, "UPFC")
        self.facts_upfc_t_phases: np.ndarray = self._facts_require_phases(self.facts_upfc_t, "UPFC")
        self.facts_upfc_pset: Vec = nc.active_branch_data.Pset[self.facts_upfc_idx]
        self.facts_upfc_qset: Vec = nc.active_branch_data.Qset[self.facts_upfc_idx]
        self.facts_upfc_s_to: CxVec = self.facts_upfc_pset + 1j * self.facts_upfc_qset
        self.facts_upfc_s2: Vec = self.facts_upfc_pset ** 2 + self.facts_upfc_qset ** 2
        self.facts_upfc_r: Vec = nc.passive_branch_data.R[self.facts_upfc_idx]
        self.facts_upfc_x: Vec = nc.passive_branch_data.X[self.facts_upfc_idx]
        self.facts_upfc_vset: Vec = nc.active_branch_data.vset[self.facts_upfc_idx]
        self.facts_upfc_qsh_min: Vec = nc.active_branch_data.upfc_qsh_min[self.facts_upfc_idx]
        self.facts_upfc_qsh_max: Vec = nc.active_branch_data.upfc_qsh_max[self.facts_upfc_idx]
        self.facts_upfc_control_mode: IntVec = nc.active_branch_data.upfc_control_mode[self.facts_upfc_idx]
        self.facts_upfc_vcr: CxVec = nc.active_branch_data.upfc_vcr[self.facts_upfc_idx]
        self.facts_upfc_ys: CxVec = 1.0 / (self.facts_upfc_r + 1j * (self.facts_upfc_x + 1e-20))
        self.facts_upfc_shunt_controlled: BoolVec = np.zeros(len(self.facts_upfc_idx), dtype=bool)
        self.facts_upfc_shunt_clamped: BoolVec = np.zeros(len(self.facts_upfc_idx), dtype=bool)
        self.facts_upfc_qsh_fixed: Vec = np.zeros(len(self.facts_upfc_idx), dtype=float)
        self.facts_upfc_var_pos: IntVec = np.full(len(self.facts_upfc_idx), -1, dtype=int)
        for row in range(len(self.facts_upfc_idx)):
            f_bus: int = int(self.facts_upfc_f[row])
            vsh: float = float(self.facts_upfc_vset[row])
            if vsh > 0.0 and not vm_claimed[f_bus]:
                vm_claimed[f_bus] = True
                self.facts_upfc_shunt_controlled[row] = True
                self.facts_upfc_var_pos[row] = len(q_list)
                q_list.append(0.0)
            else:
                if vsh > 0.0:
                    logger.add_warning("UPFC shunt bus is already voltage-controlled",
                                       device=nc.passive_branch_data.names[self.facts_upfc_idx[row]], value=vsh)
                else:
                    pass
                self.facts_upfc_shunt_controlled[row] = False

        self.facts_q_vars: Vec = np.array(q_list, dtype=float)

        # 5. TCSC & SSSC
        tcsc_ctrl: BoolVec = (nc.active_branch_data.is_tcsc & (nc.passive_branch_data.active != 0)
                              & (nc.active_branch_data.tcsc_mode == 0))
        sssc_ctrl: BoolVec = nc.active_branch_data.is_sssc & (nc.passive_branch_data.active != 0)
        self.facts_ser_x_idx: IntVec = np.where(tcsc_ctrl | sssc_ctrl)[0]
        self.facts_ser_x_f: IntVec = nc.passive_branch_data.F[self.facts_ser_x_idx]
        self.facts_ser_x_t: IntVec = nc.passive_branch_data.T[self.facts_ser_x_idx]
        self.facts_ser_x_f_phases: np.ndarray = self._facts_require_phases(self.facts_ser_x_f, "TCSC/SSSC")
        self.facts_ser_x_t_phases: np.ndarray = self._facts_require_phases(self.facts_ser_x_t, "TCSC/SSSC")
        self.facts_ser_x_r: Vec = nc.passive_branch_data.R[self.facts_ser_x_idx]
        self.facts_ser_x_pset: Vec = nc.active_branch_data.Pset[self.facts_ser_x_idx]
        self.facts_ser_x_is_tcsc: BoolVec = tcsc_ctrl[self.facts_ser_x_idx]
        self.facts_ser_x_min: Vec = nc.active_branch_data.tcsc_x_min[self.facts_ser_x_idx]
        self.facts_ser_x_max: Vec = nc.active_branch_data.tcsc_x_max[self.facts_ser_x_idx]
        self.facts_x_ser: Vec = nc.passive_branch_data.X[self.facts_ser_x_idx].copy()
        self.facts_ser_x_clamped: BoolVec = np.zeros(len(self.facts_ser_x_idx), dtype=bool)
        self.facts_ser_x_fixed_val: Vec = np.zeros(len(self.facts_ser_x_idx), dtype=float)

        tcsc_fixed: BoolVec = (nc.active_branch_data.is_tcsc & (nc.passive_branch_data.active != 0)
                               & (nc.active_branch_data.tcsc_mode != 0))
        self.facts_fixed_tcsc_idx: IntVec = np.where(tcsc_fixed)[0]
        self.facts_fixed_tcsc_f: IntVec = nc.passive_branch_data.F[self.facts_fixed_tcsc_idx]
        self.facts_fixed_tcsc_t: IntVec = nc.passive_branch_data.T[self.facts_fixed_tcsc_idx]
        self.facts_fixed_tcsc_f_phases: np.ndarray = self._facts_require_phases(self.facts_fixed_tcsc_f, "TCSC")
        self.facts_fixed_tcsc_t_phases: np.ndarray = self._facts_require_phases(self.facts_fixed_tcsc_t, "TCSC")
        self.facts_fixed_tcsc_ys: CxVec = 1.0 / (
            nc.passive_branch_data.R[self.facts_fixed_tcsc_idx]
            + 1j * (nc.passive_branch_data.X[self.facts_fixed_tcsc_idx] + 1e-20))

        # 6. IPFC
        self.facts_ipfc_idx: IntVec = np.where(
            nc.active_branch_data.is_ipfc & (nc.passive_branch_data.active != 0))[0]
        self.facts_ipfc_f: IntVec = nc.passive_branch_data.F[self.facts_ipfc_idx]
        self.facts_ipfc_t: IntVec = nc.passive_branch_data.T[self.facts_ipfc_idx]
        self.facts_ipfc_f_phases: np.ndarray = self._facts_require_phases(self.facts_ipfc_f, "IPFC")
        self.facts_ipfc_t_phases: np.ndarray = self._facts_require_phases(self.facts_ipfc_t, "IPFC")
        self.facts_ipfc_pset: Vec = nc.active_branch_data.Pset[self.facts_ipfc_idx]
        self.facts_ipfc_qset: Vec = nc.active_branch_data.Qset[self.facts_ipfc_idx]
        self.facts_ipfc_r: Vec = nc.passive_branch_data.R[self.facts_ipfc_idx]
        self.facts_ipfc_x: Vec = nc.passive_branch_data.X[self.facts_ipfc_idx]
        self.facts_ipfc_control_mode: IntVec = nc.active_branch_data.ipfc_control_mode[self.facts_ipfc_idx]
        self.facts_ipfc_vcr: CxVec = nc.active_branch_data.ipfc_vcr[self.facts_ipfc_idx]
        self.facts_ipfc_is_master: BoolVec = nc.active_branch_data.ipfc_is_master[self.facts_ipfc_idx]
        ipfc_map: Dict[int, int] = dict()
        for pos, br_idx in enumerate(self.facts_ipfc_idx):
            ipfc_map[int(br_idx)] = pos
        self.facts_ipfc_master_pos: IntVec = np.array(
            [ipfc_map.get(int(nc.active_branch_data.ipfc_master_idx[br_idx]), -1) for br_idx in self.facts_ipfc_idx],
            dtype=int)

    def _facts_size(self) -> int:
        """Return the number of additional FACTS Newton unknowns and equations.

        :return: Total count of ``facts_q_vars`` plus ``facts_x_ser``.
        """
        return len(self.facts_q_vars) + len(self.facts_x_ser)

    def _facts_has_devices(self) -> bool:
        """Return whether any active FACTS device is present.

        :return: True if at least one shunt or branch FACTS device is active.
        """
        return (len(self.facts_statcom_idx) + len(self.facts_svc_idx) + len(self.facts_sc_idx)
                + len(self.facts_upfc_idx) + len(self.facts_ser_x_idx)
                + len(self.facts_fixed_tcsc_idx) + len(self.facts_ipfc_idx)) > 0

    def _facts_var2x(self) -> Vec:
        """Return the FACTS slice of the Newton unknown vector.

        :return: Concatenated ``facts_q_vars`` and ``facts_x_ser``.
        """
        if self._facts_size() == 0:
            return np.empty(0, dtype=float)
        else:
            return np.r_[self.facts_q_vars, self.facts_x_ser]

    def _facts_x2var(self, x: Vec) -> None:
        """Update internal FACTS variables from the FACTS slice of ``x``.

        :param x: FACTS slice of length ``self._facts_size()``.
        """
        nq: int = len(self.facts_q_vars)
        if nq > 0:
            self.facts_q_vars[:] = x[:nq]
        else:
            pass
        if len(self.facts_x_ser) > 0:
            self.facts_x_ser[:] = x[nq:]
        else:
            pass

    def _facts_currents(self, voltage: CxVec, x_facts: Vec | None = None) -> CxVec:
        """Evaluate total FACTS positive-sequence current injections in system pu.

        :param voltage: Retained NABC conductor voltages in pu.
        :param x_facts: Optional FACTS variable slice; defaults to internal state.
        :return: Conductor current injections in system pu.
        """
        currents: CxVec = np.zeros(len(voltage), dtype=complex)
        if not self._facts_has_devices():
            return currents
        else:
            pass
        q_vars: Vec = self.facts_q_vars if x_facts is None else x_facts[:len(self.facts_q_vars)]
        x_ser: Vec = self.facts_x_ser if x_facts is None else x_facts[len(self.facts_q_vars):]
        rot: CxVec = self.facts_rotation

        if len(self.facts_statcom_idx) > 0:
            u1_st: CxVec = _facts_pos_seq_voltages(voltage, self.facts_statcom_phases, rot)
            q_st: Vec = np.where(self.facts_statcom_var_pos >= 0,
                                 q_vars[np.maximum(self.facts_statcom_var_pos, 0)],
                                 self.facts_statcom_q_fixed)
            _facts_scatter_i1(currents, self.facts_statcom_phases, -1j * q_st / np.conj(u1_st), rot)
        else:
            pass

        if len(self.facts_svc_idx) > 0:
            u1_svc: CxVec = _facts_pos_seq_voltages(voltage, self.facts_svc_phases, rot)
            um_svc: Vec = np.abs(u1_svc)
            q_svc: Vec = np.zeros(len(self.facts_svc_idx))
            has_var: BoolVec = self.facts_svc_var_pos >= 0
            if np.any(has_var):
                q_svc[has_var] = q_vars[self.facts_svc_var_pos[has_var]]
            else:
                pass
            if np.any(~has_var):
                mask: BoolVec = ~has_var
                q_u, _ = _facts_svc_q_and_dq(
                    um_svc[mask], self.facts_svc_b_fixed[mask], self.facts_svc_droop_active[mask],
                    self.facts_svc_droop[mask], self.facts_svc_vset[mask],
                    self.facts_svc_bmin[mask], self.facts_svc_bmax[mask])
                q_svc[mask] = q_u
            else:
                pass
            _facts_scatter_i1(currents, self.facts_svc_phases, -1j * q_svc / np.conj(u1_svc), rot)
        else:
            pass

        if len(self.facts_sc_idx) > 0:
            u1_sc: CxVec = _facts_pos_seq_voltages(voltage, self.facts_sc_phases, rot)
            q_sc: Vec = np.where(self.facts_sc_var_pos >= 0,
                                 q_vars[np.maximum(self.facts_sc_var_pos, 0)],
                                 self.facts_sc_q_fixed)
            _facts_scatter_i1(currents, self.facts_sc_phases, -1j * q_sc / np.conj(u1_sc), rot)
        else:
            pass

        if len(self.facts_upfc_idx) > 0:
            u1_f: CxVec = _facts_pos_seq_voltages(voltage, self.facts_upfc_f_phases, rot)
            u1_t: CxVec = _facts_pos_seq_voltages(voltage, self.facts_upfc_t_phases, rot)
            um_t: Vec = np.abs(u1_t)
            p_f_out: Vec = np.zeros(len(self.facts_upfc_idx))
            q_f_out: Vec = np.zeros(len(self.facts_upfc_idx))
            i1_t: CxVec = np.zeros(len(self.facts_upfc_idx), dtype=complex)
            sv_mask: BoolVec = self.facts_upfc_control_mode == 1
            if np.any(sv_mask):
                v_eff: CxVec = u1_f[sv_mask] + self.facts_upfc_vcr[sv_mask]
                i_s: CxVec = self.facts_upfc_ys[sv_mask] * (v_eff - u1_t[sv_mask])
                p_f_out[sv_mask] = (v_eff * np.conj(i_s)).real
                i1_t[sv_mask] = i_s
                clamped_sv: BoolVec = sv_mask & self.facts_upfc_shunt_clamped
                if np.any(clamped_sv):
                    q_f_out[clamped_sv] = (
                        (u1_f[clamped_sv] * np.conj(i_s[self.facts_upfc_shunt_clamped[sv_mask]])).imag
                        - self.facts_upfc_qsh_fixed[clamped_sv])
                else:
                    pass
            else:
                pass
            pf_mask: BoolVec = ~sv_mask
            if np.any(pf_mask):
                p_loss: Vec = self.facts_upfc_s2[pf_mask] / (um_t[pf_mask] ** 2 + 1e-20) * self.facts_upfc_r[pf_mask]
                p_f_out[pf_mask] = self.facts_upfc_pset[pf_mask] + p_loss
                i1_t[pf_mask] = np.conj(self.facts_upfc_s_to[pf_mask] / (u1_t[pf_mask] + 1e-20))
                clamped_pf: BoolVec = pf_mask & self.facts_upfc_shunt_clamped
                if np.any(clamped_pf):
                    is_pu: CxVec = np.conj(self.facts_upfc_s_to[clamped_pf] / (u1_t[clamped_pf] + 1e-20))
                    q_f_out[clamped_pf] = (
                        (u1_f[clamped_pf] * np.conj(is_pu)).imag - self.facts_upfc_qsh_fixed[clamped_pf])
                else:
                    pass
            else:
                pass
            has_qvar: BoolVec = self.facts_upfc_var_pos >= 0
            if np.any(has_qvar):
                q_f_out[has_qvar] = -q_vars[self.facts_upfc_var_pos[has_qvar]]
            else:
                pass
            i1_f: CxVec = -np.conj((p_f_out + 1j * q_f_out) / (u1_f + 1e-20))
            _facts_scatter_i1(currents, self.facts_upfc_f_phases, i1_f, rot)
            _facts_scatter_i1(currents, self.facts_upfc_t_phases, i1_t, rot)
        else:
            pass

        if len(self.facts_ser_x_idx) > 0:
            u1_f_s: CxVec = _facts_pos_seq_voltages(voltage, self.facts_ser_x_f_phases, rot)
            u1_t_s: CxVec = _facts_pos_seq_voltages(voltage, self.facts_ser_x_t_phases, rot)
            x_eff: Vec = np.where(self.facts_ser_x_clamped, self.facts_ser_x_fixed_val, x_ser)
            ys_ser: CxVec = 1.0 / (self.facts_ser_x_r + 1j * (x_eff + 1e-20))
            i_ser: CxVec = (u1_f_s - u1_t_s) * ys_ser
            _facts_scatter_i1(currents, self.facts_ser_x_f_phases, -i_ser, rot)
            _facts_scatter_i1(currents, self.facts_ser_x_t_phases, i_ser, rot)
        else:
            pass

        if len(self.facts_fixed_tcsc_idx) > 0:
            u1_f_fx: CxVec = _facts_pos_seq_voltages(voltage, self.facts_fixed_tcsc_f_phases, rot)
            u1_t_fx: CxVec = _facts_pos_seq_voltages(voltage, self.facts_fixed_tcsc_t_phases, rot)
            i_fx: CxVec = (u1_f_fx - u1_t_fx) * self.facts_fixed_tcsc_ys
            _facts_scatter_i1(currents, self.facts_fixed_tcsc_f_phases, -i_fx, rot)
            _facts_scatter_i1(currents, self.facts_fixed_tcsc_t_phases, i_fx, rot)
        else:
            pass

        if len(self.facts_ipfc_idx) > 0:
            u1_f_ip: CxVec = _facts_pos_seq_voltages(voltage, self.facts_ipfc_f_phases, rot)
            u1_t_ip: CxVec = _facts_pos_seq_voltages(voltage, self.facts_ipfc_t_phases, rot)
            is_ipfc, s_to_ipfc, _, _ = _facts_ipfc_flows(
                u1_f_ip, u1_t_ip, self.facts_ipfc_pset, self.facts_ipfc_qset,
                self.facts_ipfc_r, self.facts_ipfc_x, self.facts_ipfc_vcr,
                self.facts_ipfc_is_master, self.facts_ipfc_master_pos, self.facts_ipfc_control_mode)
            _facts_scatter_i1(currents, self.facts_ipfc_f_phases, -is_ipfc, rot)
            _facts_scatter_i1(currents, self.facts_ipfc_t_phases, np.conj(s_to_ipfc / (u1_t_ip + 1e-20)), rot)
        else:
            pass

        return currents

    def _facts_residual(self, voltage: CxVec, x_facts: Vec | None = None) -> Vec:
        """Evaluate FACTS control equations ``[q_ctrl_eqs, ser_x_ctrl_eqs]``.

        :param voltage: Retained NABC conductor voltages in pu.
        :param x_facts: Optional FACTS variable slice; defaults to internal state.
        :return: Residual vector of length ``self._facts_size()``.
        """
        if self._facts_size() == 0:
            return np.empty(0, dtype=float)
        else:
            pass
        q_vars: Vec = self.facts_q_vars if x_facts is None else x_facts[:len(self.facts_q_vars)]
        x_ser: Vec = self.facts_x_ser if x_facts is None else x_facts[len(self.facts_q_vars):]
        res_q: Vec = np.zeros(len(self.facts_q_vars), dtype=float)
        rot: CxVec = self.facts_rotation

        for rows, phases, controlled, vset, q_fixed, var_pos in (
            (len(self.facts_statcom_idx), self.facts_statcom_phases, self.facts_statcom_controlled,
             self.facts_statcom_vset, self.facts_statcom_q_fixed, self.facts_statcom_var_pos),
            (len(self.facts_sc_idx), self.facts_sc_phases, self.facts_sc_controlled,
             self.facts_sc_vset, self.facts_sc_q_fixed, self.facts_sc_var_pos),
        ):
            if rows > 0:
                um: Vec = np.abs(_facts_pos_seq_voltages(voltage, phases, rot))
                for r in range(rows):
                    vp: int = int(var_pos[r])
                    if vp >= 0:
                        if controlled[r]:
                            res_q[vp] = um[r] - vset[r]
                        else:
                            res_q[vp] = q_vars[vp] - q_fixed[r]
                    else:
                        pass
            else:
                pass

        if len(self.facts_svc_idx) > 0:
            um_svc: Vec = np.abs(_facts_pos_seq_voltages(voltage, self.facts_svc_phases, rot))
            for r in range(len(self.facts_svc_idx)):
                vp = int(self.facts_svc_var_pos[r])
                if vp >= 0:
                    if self.facts_svc_controlled[r]:
                        res_q[vp] = um_svc[r] - self.facts_svc_vset[r]
                    else:
                        res_q[vp] = q_vars[vp] - self.facts_svc_b_fixed[r] * (um_svc[r] ** 2)
                else:
                    pass
        else:
            pass

        if len(self.facts_upfc_idx) > 0:
            u1_f: CxVec = _facts_pos_seq_voltages(voltage, self.facts_upfc_f_phases, rot)
            u1_t: CxVec = _facts_pos_seq_voltages(voltage, self.facts_upfc_t_phases, rot)
            um_f: Vec = np.abs(u1_f)
            for r in range(len(self.facts_upfc_idx)):
                vp = int(self.facts_upfc_var_pos[r])
                if vp >= 0:
                    if self.facts_upfc_shunt_controlled[r]:
                        res_q[vp] = um_f[r] - self.facts_upfc_vset[r]
                    else:
                        if self.facts_upfc_control_mode[r] == 1:
                            i_s: complex = self.facts_upfc_ys[r] * (u1_f[r] + self.facts_upfc_vcr[r] - u1_t[r])
                        else:
                            i_s = np.conj(self.facts_upfc_s_to[r] / (u1_t[r] + 1e-20))
                        q_se_f: float = (u1_f[r] * np.conj(i_s)).imag
                        res_q[vp] = q_vars[vp] - (self.facts_upfc_qsh_fixed[r] - q_se_f)
                else:
                    pass
        else:
            pass

        res_x: Vec = np.zeros(len(self.facts_x_ser), dtype=float)
        if len(self.facts_ser_x_idx) > 0:
            u1_f_s: CxVec = _facts_pos_seq_voltages(voltage, self.facts_ser_x_f_phases, rot)
            u1_t_s: CxVec = _facts_pos_seq_voltages(voltage, self.facts_ser_x_t_phases, rot)
            x_eff: Vec = np.where(self.facts_ser_x_clamped, self.facts_ser_x_fixed_val, x_ser)
            ys_ser: CxVec = 1.0 / (self.facts_ser_x_r + 1j * (x_eff + 1e-20))
            i_ser: CxVec = (u1_f_s - u1_t_s) * ys_ser
            pf_ser: Vec = (u1_f_s * np.conj(i_ser)).real
            res_x = np.where(self.facts_ser_x_clamped, x_ser - self.facts_ser_x_fixed_val,
                             pf_ser - self.facts_ser_x_pset)
        else:
            pass

        return np.r_[res_q, res_x]

    def _facts_enforce_limits(self, voltage: CxVec) -> bool:
        """Check and clamp FACTS reactive, UPFC shunt, and TCSC reactance limits.

        :param voltage: Retained NABC conductor voltages in pu.
        :return: True if any FACTS device switched control state.
        """
        changed: bool = False
        rot: CxVec = self.facts_rotation
        if len(self.facts_statcom_idx) > 0:
            um_st: Vec = np.abs(_facts_pos_seq_voltages(voltage, self.facts_statcom_phases, rot))
            for r in range(len(self.facts_statcom_idx)):
                if self.facts_statcom_controlled[r]:
                    vp: int = int(self.facts_statcom_var_pos[r])
                    q_val: float = float(self.facts_q_vars[vp])
                    qmax_eff: float = min(float(self.facts_statcom_qmax[r]),
                                          um_st[r] * float(self.facts_statcom_snom[r]))
                    qmin_eff: float = max(float(self.facts_statcom_qmin[r]),
                                          -um_st[r] * float(self.facts_statcom_snom[r]))
                    if q_val < qmin_eff - 1e-6 or q_val > qmax_eff + 1e-6:
                        self.facts_statcom_q_fixed[r] = float(np.clip(q_val, qmin_eff, qmax_eff))
                        self.facts_statcom_clamped[r] = True
                        self.facts_statcom_controlled[r] = False
                        changed = True
                    else:
                        pass
                else:
                    pass
        else:
            pass

        if len(self.facts_svc_idx) > 0:
            um_svc: Vec = np.abs(_facts_pos_seq_voltages(voltage, self.facts_svc_phases, rot))
            for r in range(len(self.facts_svc_idx)):
                if self.facts_svc_controlled[r]:
                    vp = int(self.facts_svc_var_pos[r])
                    q_val = float(self.facts_q_vars[vp])
                    vm_sq: float = max(float(um_svc[r] ** 2), 1e-12)
                    qmin_s: float = float(self.facts_svc_bmin[r]) * vm_sq
                    qmax_s: float = float(self.facts_svc_bmax[r]) * vm_sq
                    if q_val < qmin_s - 1e-6 or q_val > qmax_s + 1e-6:
                        self.facts_svc_b_fixed[r] = float(
                            np.clip(q_val / vm_sq, self.facts_svc_bmin[r], self.facts_svc_bmax[r]))
                        self.facts_svc_clamped[r] = True
                        self.facts_svc_controlled[r] = False
                        changed = True
                    else:
                        pass
                else:
                    pass
        else:
            pass

        if len(self.facts_sc_idx) > 0:
            for r in range(len(self.facts_sc_idx)):
                if self.facts_sc_controlled[r]:
                    vp = int(self.facts_sc_var_pos[r])
                    q_val = float(self.facts_q_vars[vp])
                    if q_val < self.facts_sc_qmin[r] - 1e-6 or q_val > self.facts_sc_qmax[r] + 1e-6:
                        self.facts_sc_q_fixed[r] = float(
                            np.clip(q_val, self.facts_sc_qmin[r], self.facts_sc_qmax[r]))
                        self.facts_sc_clamped[r] = True
                        self.facts_sc_controlled[r] = False
                        changed = True
                    else:
                        pass
                else:
                    pass
        else:
            pass

        if len(self.facts_upfc_idx) > 0:
            u1_f: CxVec = _facts_pos_seq_voltages(voltage, self.facts_upfc_f_phases, rot)
            u1_t: CxVec = _facts_pos_seq_voltages(voltage, self.facts_upfc_t_phases, rot)
            for r in range(len(self.facts_upfc_idx)):
                if self.facts_upfc_shunt_controlled[r]:
                    vp = int(self.facts_upfc_var_pos[r])
                    if self.facts_upfc_control_mode[r] == 1:
                        i_s: complex = self.facts_upfc_ys[r] * (u1_f[r] + self.facts_upfc_vcr[r] - u1_t[r])
                    else:
                        i_s = np.conj(self.facts_upfc_s_to[r] / (u1_t[r] + 1e-20))
                    q_se_f: float = (u1_f[r] * np.conj(i_s)).imag
                    q_sh_inj: float = float(self.facts_q_vars[vp]) + q_se_f
                    if q_sh_inj < self.facts_upfc_qsh_min[r] - 1e-6 or q_sh_inj > self.facts_upfc_qsh_max[r] + 1e-6:
                        self.facts_upfc_qsh_fixed[r] = float(
                            np.clip(q_sh_inj, self.facts_upfc_qsh_min[r], self.facts_upfc_qsh_max[r]))
                        self.facts_upfc_shunt_clamped[r] = True
                        self.facts_upfc_shunt_controlled[r] = False
                        changed = True
                    else:
                        pass
                else:
                    pass
        else:
            pass

        if len(self.facts_ser_x_idx) > 0:
            for r in range(len(self.facts_ser_x_idx)):
                if self.facts_ser_x_is_tcsc[r] and not self.facts_ser_x_clamped[r]:
                    if (self.facts_x_ser[r] < self.facts_ser_x_min[r] - 1e-7
                            or self.facts_x_ser[r] > self.facts_ser_x_max[r] + 1e-7):
                        self.facts_ser_x_fixed_val[r] = float(
                            np.clip(self.facts_x_ser[r], self.facts_ser_x_min[r], self.facts_ser_x_max[r]))
                        self.facts_x_ser[r] = self.facts_ser_x_fixed_val[r]
                        self.facts_ser_x_clamped[r] = True
                        changed = True
                    else:
                        pass
                else:
                    pass
        else:
            pass

        return changed

    def _facts_kcl_voltage_jacobian(self, voltage: CxVec, n_rows: int, n_cols: int,
                                    lookup_p: IntVec, lookup_q: IntVec,
                                    lookup_angle: IntVec, lookup_magnitude: IntVec) -> csc_matrix:
        """Assemble the sparse derivative of ``-I_facts / E`` wrt AC angles and magnitudes.

        :param voltage: Retained NABC conductor voltages in pu.
        :param n_rows: Number of rows in the base AC Jacobian.
        :param n_cols: Number of columns in the base AC Jacobian.
        :param lookup_p: Conductor to real-KCL row lookup.
        :param lookup_q: Conductor to imag-KCL row lookup.
        :param lookup_angle: Conductor to angle column lookup.
        :param lookup_magnitude: Conductor to magnitude column lookup (already offset by n_va).
        :return: Sparse CSC matrix of shape ``(n_rows, n_cols)``.
        """
        if not self._facts_has_devices():
            return csc_matrix((n_rows, n_cols), dtype=float)
        else:
            pass
        max_blocks: int = (len(self.facts_statcom_idx) + len(self.facts_svc_idx) + len(self.facts_sc_idx)
                           + 4 * len(self.facts_upfc_idx) + 4 * len(self.facts_ser_x_idx)
                           + 4 * len(self.facts_fixed_tcsc_idx) + 8 * len(self.facts_ipfc_idx))
        max_nnz: int = 36 * max_blocks
        rows_arr: IntVec = np.empty(max_nnz, dtype=int)
        cols_arr: IntVec = np.empty(max_nnz, dtype=int)
        vals_arr: Vec = np.empty(max_nnz, dtype=float)
        count: int = 0
        rot: CxVec = self.facts_rotation

        for dev_count, phases, var_pos, q_fixed, is_svc in (
            (len(self.facts_statcom_idx), self.facts_statcom_phases, self.facts_statcom_var_pos,
             self.facts_statcom_q_fixed, False),
            (len(self.facts_svc_idx), self.facts_svc_phases, self.facts_svc_var_pos,
             self.facts_svc_b_fixed, True),
            (len(self.facts_sc_idx), self.facts_sc_phases, self.facts_sc_var_pos,
             self.facts_sc_q_fixed, False),
        ):
            if dev_count > 0:
                u1: CxVec = _facts_pos_seq_voltages(voltage, phases, rot)
                um: Vec = np.abs(u1)
                q_arr: Vec = np.zeros(dev_count)
                dq_arr: Vec = np.zeros(dev_count)
                has_v: BoolVec = var_pos >= 0
                if np.any(has_v):
                    q_arr[has_v] = self.facts_q_vars[var_pos[has_v]]
                else:
                    pass
                if np.any(~has_v):
                    mask: BoolVec = ~has_v
                    if is_svc:
                        q_u, dq_u = _facts_svc_q_and_dq(
                            um[mask], self.facts_svc_b_fixed[mask], self.facts_svc_droop_active[mask],
                            self.facts_svc_droop[mask], self.facts_svc_vset[mask],
                            self.facts_svc_bmin[mask], self.facts_svc_bmax[mask])
                        q_arr[mask] = q_u
                        dq_arr[mask] = dq_u
                    else:
                        q_arr[mask] = q_fixed[mask]
                else:
                    pass
                for r in range(dev_count):
                    uc: complex = u1[r].conjugate()
                    g_u: complex = -0.5j * dq_arr[r] / um[r] if dq_arr[r] != 0.0 else 0.0j
                    g_uc: complex = (1j * q_arr[r] / (uc * uc)
                                     + (-0.5j * dq_arr[r] * u1[r] / (um[r] * uc) if dq_arr[r] != 0.0 else 0.0j))
                    count = _facts_append_wire_block(
                        rows_arr, cols_arr, vals_arr, count, phases[r], phases[r],
                        voltage, lookup_p, lookup_q, lookup_angle, lookup_magnitude, g_u, g_uc, rot)
            else:
                pass

        if len(self.facts_upfc_idx) > 0:
            u1_f: CxVec = _facts_pos_seq_voltages(voltage, self.facts_upfc_f_phases, rot)
            u1_t: CxVec = _facts_pos_seq_voltages(voltage, self.facts_upfc_t_phases, rot)
            for r in range(len(self.facts_upfc_idx)):
                uf: complex = u1_f[r]
                ut: complex = u1_t[r]
                uf_c: complex = uf.conjugate()
                ut_c: complex = ut.conjugate()
                has_qv: bool = self.facts_upfc_var_pos[r] >= 0
                if self.facts_upfc_control_mode[r] == 1:
                    ys: complex = self.facts_upfc_ys[r]
                    count = _facts_append_wire_block(
                        rows_arr, cols_arr, vals_arr, count, self.facts_upfc_t_phases[r],
                        self.facts_upfc_f_phases[r], voltage, lookup_p, lookup_q, lookup_angle,
                        lookup_magnitude, ys, 0j, rot)
                    count = _facts_append_wire_block(
                        rows_arr, cols_arr, vals_arr, count, self.facts_upfc_t_phases[r],
                        self.facts_upfc_t_phases[r], voltage, lookup_p, lookup_q, lookup_angle,
                        lookup_magnitude, -ys, 0j, rot)
                    v_eff: complex = uf + self.facts_upfc_vcr[r]
                    i_s: complex = ys * (v_eff - ut)
                    p_f_out: float = (v_eff * i_s.conjugate()).real
                    q_f_out: float = (
                        -self.facts_q_vars[self.facts_upfc_var_pos[r]] if has_qv else
                        ((uf * i_s.conjugate()).imag - self.facts_upfc_qsh_fixed[r]
                         if self.facts_upfc_shunt_clamped[r] else 0.0))
                    s_inj_f: complex = -(p_f_out + 1j * q_f_out)
                    dp_duf: complex = 0.5 * (i_s.conjugate() + v_eff.conjugate() * ys)
                    dp_dut: complex = -0.5 * v_eff.conjugate() * ys
                    if self.facts_upfc_shunt_clamped[r] and not has_qv:
                        dq_duf: complex = -0.5j * (i_s.conjugate() - uf.conjugate() * ys)
                        dq_dut: complex = -0.5j * uf.conjugate() * ys
                    else:
                        dq_duf = 0.0j
                        dq_dut = 0.0j
                else:
                    s_to: complex = self.facts_upfc_s_to[r]
                    count = _facts_append_wire_block(
                        rows_arr, cols_arr, vals_arr, count, self.facts_upfc_t_phases[r],
                        self.facts_upfc_t_phases[r], voltage, lookup_p, lookup_q, lookup_angle,
                        lookup_magnitude, 0.0j, -s_to.conjugate() / (ut_c * ut_c), rot)
                    um_t_sq: float = abs(ut) ** 2 + 1e-20
                    p_f_out = self.facts_upfc_pset[r] + self.facts_upfc_s2[r] / um_t_sq * self.facts_upfc_r[r]
                    if has_qv:
                        q_f_out = -self.facts_q_vars[self.facts_upfc_var_pos[r]]
                        dq_duf = 0.0j
                        dq_dut = 0.0j
                    elif self.facts_upfc_shunt_clamped[r]:
                        is_pu: complex = (s_to / (ut + 1e-20)).conjugate()
                        q_f_out = (uf * is_pu.conjugate()).imag - self.facts_upfc_qsh_fixed[r]
                        dq_duf = -0.5j * s_to / ut
                        dq_dut = 0.5j * uf * s_to / (ut * ut)
                    else:
                        q_f_out = 0.0
                        dq_duf = 0.0j
                        dq_dut = 0.0j
                    s_inj_f = -(p_f_out + 1j * q_f_out)
                    dp_duf = 0.0j
                    dp_dut = -self.facts_upfc_s2[r] * self.facts_upfc_r[r] * ut_c / (um_t_sq * um_t_sq)

                ds_duf: complex = -(dp_duf + 1j * dq_duf)
                ds_dufc: complex = -(dp_duf.conjugate() + 1j * dq_duf.conjugate())
                ds_dut: complex = -(dp_dut + 1j * dq_dut)
                ds_dutc: complex = -(dp_dut.conjugate() + 1j * dq_dut.conjugate())
                g_uf_f: complex = ds_dufc.conjugate() / uf_c
                g_ufc_f: complex = ds_duf.conjugate() / uf_c - s_inj_f.conjugate() / (uf_c * uf_c)
                g_ut_f: complex = ds_dutc.conjugate() / uf_c
                g_utc_f: complex = ds_dut.conjugate() / uf_c
                count = _facts_append_wire_block(
                    rows_arr, cols_arr, vals_arr, count, self.facts_upfc_f_phases[r],
                    self.facts_upfc_f_phases[r], voltage, lookup_p, lookup_q, lookup_angle,
                    lookup_magnitude, g_uf_f, g_ufc_f, rot)
                count = _facts_append_wire_block(
                    rows_arr, cols_arr, vals_arr, count, self.facts_upfc_f_phases[r],
                    self.facts_upfc_t_phases[r], voltage, lookup_p, lookup_q, lookup_angle,
                    lookup_magnitude, g_ut_f, g_utc_f, rot)
        else:
            pass

        if len(self.facts_ser_x_idx) > 0:
            x_eff: Vec = np.where(self.facts_ser_x_clamped, self.facts_ser_x_fixed_val, self.facts_x_ser)
            ys_ser: CxVec = 1.0 / (self.facts_ser_x_r + 1j * (x_eff + 1e-20))
            for r in range(len(self.facts_ser_x_idx)):
                ys = ys_ser[r]
                count = _facts_append_wire_block(
                    rows_arr, cols_arr, vals_arr, count, self.facts_ser_x_f_phases[r],
                    self.facts_ser_x_f_phases[r], voltage, lookup_p, lookup_q, lookup_angle,
                    lookup_magnitude, -ys, 0j, rot)
                count = _facts_append_wire_block(
                    rows_arr, cols_arr, vals_arr, count, self.facts_ser_x_f_phases[r],
                    self.facts_ser_x_t_phases[r], voltage, lookup_p, lookup_q, lookup_angle,
                    lookup_magnitude, ys, 0j, rot)
                count = _facts_append_wire_block(
                    rows_arr, cols_arr, vals_arr, count, self.facts_ser_x_t_phases[r],
                    self.facts_ser_x_f_phases[r], voltage, lookup_p, lookup_q, lookup_angle,
                    lookup_magnitude, ys, 0j, rot)
                count = _facts_append_wire_block(
                    rows_arr, cols_arr, vals_arr, count, self.facts_ser_x_t_phases[r],
                    self.facts_ser_x_t_phases[r], voltage, lookup_p, lookup_q, lookup_angle,
                    lookup_magnitude, -ys, 0j, rot)
        else:
            pass

        if len(self.facts_fixed_tcsc_idx) > 0:
            for r in range(len(self.facts_fixed_tcsc_idx)):
                ys = self.facts_fixed_tcsc_ys[r]
                count = _facts_append_wire_block(
                    rows_arr, cols_arr, vals_arr, count, self.facts_fixed_tcsc_f_phases[r],
                    self.facts_fixed_tcsc_f_phases[r], voltage, lookup_p, lookup_q, lookup_angle,
                    lookup_magnitude, -ys, 0j, rot)
                count = _facts_append_wire_block(
                    rows_arr, cols_arr, vals_arr, count, self.facts_fixed_tcsc_f_phases[r],
                    self.facts_fixed_tcsc_t_phases[r], voltage, lookup_p, lookup_q, lookup_angle,
                    lookup_magnitude, ys, 0j, rot)
                count = _facts_append_wire_block(
                    rows_arr, cols_arr, vals_arr, count, self.facts_fixed_tcsc_t_phases[r],
                    self.facts_fixed_tcsc_f_phases[r], voltage, lookup_p, lookup_q, lookup_angle,
                    lookup_magnitude, ys, 0j, rot)
                count = _facts_append_wire_block(
                    rows_arr, cols_arr, vals_arr, count, self.facts_fixed_tcsc_t_phases[r],
                    self.facts_fixed_tcsc_t_phases[r], voltage, lookup_p, lookup_q, lookup_angle,
                    lookup_magnitude, -ys, 0j, rot)
        else:
            pass

        if len(self.facts_ipfc_idx) > 0:
            u1_f_ip: CxVec = _facts_pos_seq_voltages(voltage, self.facts_ipfc_f_phases, rot)
            u1_t_ip: CxVec = _facts_pos_seq_voltages(voltage, self.facts_ipfc_t_phases, rot)
            _, s_to_ipfc, _, s_to_m = _facts_ipfc_flows(
                u1_f_ip, u1_t_ip, self.facts_ipfc_pset, self.facts_ipfc_qset,
                self.facts_ipfc_r, self.facts_ipfc_x, self.facts_ipfc_vcr,
                self.facts_ipfc_is_master, self.facts_ipfc_master_pos, self.facts_ipfc_control_mode)
            for r in range(len(self.facts_ipfc_idx)):
                uf = u1_f_ip[r]
                ut = u1_t_ip[r]
                ut_c = ut.conjugate()
                if self.facts_ipfc_control_mode[r] == 1:
                    ys = 1.0 / (self.facts_ipfc_r[r] + 1j * self.facts_ipfc_x[r] + 1e-20)
                    count = _facts_append_wire_block(
                        rows_arr, cols_arr, vals_arr, count, self.facts_ipfc_f_phases[r],
                        self.facts_ipfc_f_phases[r], voltage, lookup_p, lookup_q, lookup_angle,
                        lookup_magnitude, -ys, 0j, rot)
                    count = _facts_append_wire_block(
                        rows_arr, cols_arr, vals_arr, count, self.facts_ipfc_f_phases[r],
                        self.facts_ipfc_t_phases[r], voltage, lookup_p, lookup_q, lookup_angle,
                        lookup_magnitude, ys, 0j, rot)
                    count = _facts_append_wire_block(
                        rows_arr, cols_arr, vals_arr, count, self.facts_ipfc_t_phases[r],
                        self.facts_ipfc_f_phases[r], voltage, lookup_p, lookup_q, lookup_angle,
                        lookup_magnitude, ys, 0j, rot)
                    count = _facts_append_wire_block(
                        rows_arr, cols_arr, vals_arr, count, self.facts_ipfc_t_phases[r],
                        self.facts_ipfc_t_phases[r], voltage, lookup_p, lookup_q, lookup_angle,
                        lookup_magnitude, -ys, 0j, rot)
                elif self.facts_ipfc_is_master[r] or self.facts_ipfc_master_pos[r] < 0:
                    s_to = s_to_ipfc[r]
                    g_uc_t: complex = -s_to.conjugate() / (ut_c * ut_c)
                    count = _facts_append_wire_block(
                        rows_arr, cols_arr, vals_arr, count, self.facts_ipfc_f_phases[r],
                        self.facts_ipfc_t_phases[r], voltage, lookup_p, lookup_q, lookup_angle,
                        lookup_magnitude, 0j, -g_uc_t, rot)
                    count = _facts_append_wire_block(
                        rows_arr, cols_arr, vals_arr, count, self.facts_ipfc_t_phases[r],
                        self.facts_ipfc_t_phases[r], voltage, lookup_p, lookup_q, lookup_angle,
                        lookup_magnitude, 0j, g_uc_t, rot)
                else:
                    m_pos: int = int(self.facts_ipfc_master_pos[r])
                    uf_m: complex = u1_f_ip[m_pos]
                    ut_m: complex = u1_t_ip[m_pos]
                    ut_m_c: complex = ut_m.conjugate()
                    sm: complex = s_to_m[m_pos]
                    s_s0: complex = complex(self.facts_ipfc_pset[r], self.facts_ipfc_qset[r])
                    r_s: float = float(self.facts_ipfc_r[r])
                    r_m: float = float(self.facts_ipfc_r[m_pos])
                    s_s: complex = s_to_ipfc[r]
                    um_t_sq = abs(ut) ** 2 + 1e-20
                    dp_duf_ip: complex = 0.5 * s_s0 / ut
                    dp_dut_ip: complex = (-0.5 * uf * s_s0 / (ut * ut)
                                          + r_s * (abs(s_s0) ** 2) * ut_c / (um_t_sq * um_t_sq))
                    um_m_sq: float = abs(ut_m) ** 2 + 1e-20
                    dp_dufm: complex = 0.5 * sm / ut_m
                    dp_dutm: complex = (-0.5 * uf_m * sm / (ut_m * ut_m)
                                        + r_m * (abs(sm) ** 2) * ut_m_c / (um_m_sq * um_m_sq))
                    for term_idx, (col_ph, dp_dz) in enumerate((
                        (self.facts_ipfc_f_phases[r], dp_duf_ip),
                        (self.facts_ipfc_t_phases[r], dp_dut_ip),
                        (self.facts_ipfc_f_phases[m_pos], dp_dufm),
                        (self.facts_ipfc_t_phases[m_pos], dp_dutm),
                    )):
                        dp_dzc: complex = dp_dz.conjugate()
                        gt_u: complex = dp_dz / ut_c
                        gt_uc: complex = dp_dzc / ut_c - (s_s.conjugate() / (ut_c * ut_c) if term_idx == 1 else 0j)
                        count = _facts_append_wire_block(
                            rows_arr, cols_arr, vals_arr, count, self.facts_ipfc_t_phases[r],
                            col_ph, voltage, lookup_p, lookup_q, lookup_angle,
                            lookup_magnitude, gt_u, gt_uc, rot)
                        count = _facts_append_wire_block(
                            rows_arr, cols_arr, vals_arr, count, self.facts_ipfc_f_phases[r],
                            col_ph, voltage, lookup_p, lookup_q, lookup_angle,
                            lookup_magnitude, -gt_u, -gt_uc, rot)
        else:
            pass

        return csc_matrix((vals_arr[:count], (rows_arr[:count], cols_arr[:count])), shape=(n_rows, n_cols))

    def _facts_augment_jacobian(self, j_base: csc_matrix, voltage: CxVec,
                                lookup_p: IntVec, lookup_q: IntVec,
                                lookup_angle: IntVec, lookup_magnitude: IntVec) -> csc_matrix:
        """Append FACTS variable columns and control equation rows to ``j_base``.

        :param j_base: Base AC Jacobian after ``kcl_voltage_jacobian`` and ``common_mode``.
        :param voltage: Retained NABC conductor voltages in pu.
        :param lookup_p: Conductor to real-KCL row lookup.
        :param lookup_q: Conductor to imag-KCL row lookup.
        :param lookup_angle: Conductor to angle column lookup.
        :param lookup_magnitude: Conductor to magnitude column lookup (already offset by n_va).
        :return: Augmented sparse CSC Jacobian.
        """
        n_extra: int = self._facts_size()
        if n_extra == 0:
            return j_base
        else:
            pass
        n_base_rows: int = j_base.shape[0]
        n_base_cols: int = j_base.shape[1]
        nq: int = len(self.facts_q_vars)
        nx: int = len(self.facts_x_ser)
        rot: CxVec = self.facts_rotation

        max_top: int = 6 * (nq + 2 * nx)
        top_r: IntVec = np.empty(max_top, dtype=int)
        top_c: IntVec = np.empty(max_top, dtype=int)
        top_v: Vec = np.empty(max_top, dtype=float)
        top_n: int = 0

        for dev_count, phases_arr, var_pos in (
            (len(self.facts_statcom_idx), self.facts_statcom_phases, self.facts_statcom_var_pos),
            (len(self.facts_svc_idx), self.facts_svc_phases, self.facts_svc_var_pos),
            (len(self.facts_sc_idx), self.facts_sc_phases, self.facts_sc_var_pos),
            (len(self.facts_upfc_idx), self.facts_upfc_f_phases, self.facts_upfc_var_pos),
        ):
            if dev_count > 0:
                u1: CxVec = _facts_pos_seq_voltages(voltage, phases_arr, rot)
                for r in range(dev_count):
                    vp: int = int(var_pos[r])
                    if vp >= 0:
                        top_n = _facts_add_kcl_col(
                            top_r, top_c, top_v, top_n, phases_arr[r], vp,
                            -1j / u1[r].conjugate(), voltage, lookup_p, lookup_q, rot)
                    else:
                        pass
            else:
                pass

        if nx > 0:
            u1_f_s: CxVec = _facts_pos_seq_voltages(voltage, self.facts_ser_x_f_phases, rot)
            u1_t_s: CxVec = _facts_pos_seq_voltages(voltage, self.facts_ser_x_t_phases, rot)
            for r in range(nx):
                if not self.facts_ser_x_clamped[r]:
                    ys: complex = 1.0 / complex(self.facts_ser_x_r[r], self.facts_x_ser[r] + 1e-20)
                    dys_dx: complex = -1j * ys * ys
                    di_dx: complex = (u1_f_s[r] - u1_t_s[r]) * dys_dx
                    top_n = _facts_add_kcl_col(
                        top_r, top_c, top_v, top_n, self.facts_ser_x_f_phases[r], nq + r,
                        -di_dx, voltage, lookup_p, lookup_q, rot)
                    top_n = _facts_add_kcl_col(
                        top_r, top_c, top_v, top_n, self.facts_ser_x_t_phases[r], nq + r,
                        di_dx, voltage, lookup_p, lookup_q, rot)
                else:
                    pass
        else:
            pass

        j_top_right: csc_matrix = csc_matrix(
            (top_v[:top_n], (top_r[:top_n], top_c[:top_n])), shape=(n_base_rows, n_extra))

        max_bl: int = 12 * (nq + nx)
        bl_r: IntVec = np.empty(max_bl, dtype=int)
        bl_c: IntVec = np.empty(max_bl, dtype=int)
        bl_v: Vec = np.empty(max_bl, dtype=float)
        bl_n: int = 0
        br_r: list[int] = list()
        br_c: list[int] = list()
        br_v: list[float] = list()

        for dev_count, phases_arr, controlled, var_pos in (
            (len(self.facts_statcom_idx), self.facts_statcom_phases,
             self.facts_statcom_controlled, self.facts_statcom_var_pos),
            (len(self.facts_sc_idx), self.facts_sc_phases,
             self.facts_sc_controlled, self.facts_sc_var_pos),
        ):
            if dev_count > 0:
                u1 = _facts_pos_seq_voltages(voltage, phases_arr, rot)
                for r in range(dev_count):
                    vp = int(var_pos[r])
                    if vp >= 0:
                        if controlled[r]:
                            bl_n = _facts_add_um_row(
                                bl_r, bl_c, bl_v, bl_n, vp, phases_arr[r], u1[r], 1.0,
                                voltage, lookup_angle, lookup_magnitude, rot)
                        else:
                            br_r.append(vp)
                            br_c.append(vp)
                            br_v.append(1.0)
                    else:
                        pass
            else:
                pass

        if len(self.facts_svc_idx) > 0:
            u1_svc = _facts_pos_seq_voltages(voltage, self.facts_svc_phases, rot)
            for r in range(len(self.facts_svc_idx)):
                vp = int(self.facts_svc_var_pos[r])
                if vp >= 0:
                    if self.facts_svc_controlled[r]:
                        bl_n = _facts_add_um_row(
                            bl_r, bl_c, bl_v, bl_n, vp, self.facts_svc_phases[r], u1_svc[r], 1.0,
                            voltage, lookup_angle, lookup_magnitude, rot)
                    else:
                        bl_n = _facts_add_um_row(
                            bl_r, bl_c, bl_v, bl_n, vp, self.facts_svc_phases[r], u1_svc[r],
                            -2.0 * float(self.facts_svc_b_fixed[r]) * abs(u1_svc[r]),
                            voltage, lookup_angle, lookup_magnitude, rot)
                        br_r.append(vp)
                        br_c.append(vp)
                        br_v.append(1.0)
                else:
                    pass
        else:
            pass

        if len(self.facts_upfc_idx) > 0:
            u1_f_u = _facts_pos_seq_voltages(voltage, self.facts_upfc_f_phases, rot)
            u1_t_u = _facts_pos_seq_voltages(voltage, self.facts_upfc_t_phases, rot)
            for r in range(len(self.facts_upfc_idx)):
                vp = int(self.facts_upfc_var_pos[r])
                if vp >= 0:
                    if self.facts_upfc_shunt_controlled[r]:
                        bl_n = _facts_add_um_row(
                            bl_r, bl_c, bl_v, bl_n, vp, self.facts_upfc_f_phases[r], u1_f_u[r], 1.0,
                            voltage, lookup_angle, lookup_magnitude, rot)
                    else:
                        br_r.append(vp)
                        br_c.append(vp)
                        br_v.append(1.0)
                        uf = u1_f_u[r]
                        ut = u1_t_u[r]
                        if self.facts_upfc_control_mode[r] == 1:
                            ys = self.facts_upfc_ys[r]
                            i_s = ys * (uf + self.facts_upfc_vcr[r] - ut)
                            dq_duf = -0.5j * (i_s.conjugate() - uf.conjugate() * ys)
                            dq_dut = -0.5j * uf.conjugate() * ys
                        else:
                            s_to = self.facts_upfc_s_to[r]
                            dq_duf = -0.5j * s_to / ut
                            dq_dut = 0.5j * uf * s_to / (ut * ut)
                        for phases_u, dq_dz in (
                            (self.facts_upfc_f_phases[r], dq_duf),
                            (self.facts_upfc_t_phases[r], dq_dut),
                        ):
                            for cp in range(3):
                                cc = int(phases_u[cp])
                                vc = voltage[cc]
                                rc_j = rot[cp].conjugate() / 3.0
                                du_va = (1j * vc) * rc_j
                                du_vm = (vc / abs(vc)) * rc_j
                                c_va = int(lookup_angle[cc])
                                c_vm = int(lookup_magnitude[cc])
                                if c_va >= 0:
                                    bl_r[bl_n] = vp
                                    bl_c[bl_n] = c_va
                                    bl_v[bl_n] = 2.0 * (dq_dz * du_va).real
                                    bl_n += 1
                                else:
                                    pass
                                if c_vm >= 0:
                                    bl_r[bl_n] = vp
                                    bl_c[bl_n] = c_vm
                                    bl_v[bl_n] = 2.0 * (dq_dz * du_vm).real
                                    bl_n += 1
                                else:
                                    pass
                else:
                    pass
        else:
            pass

        if nx > 0:
            u1_f_s = _facts_pos_seq_voltages(voltage, self.facts_ser_x_f_phases, rot)
            u1_t_s = _facts_pos_seq_voltages(voltage, self.facts_ser_x_t_phases, rot)
            for r in range(nx):
                row_idx: int = nq + r
                if self.facts_ser_x_clamped[r]:
                    br_r.append(row_idx)
                    br_c.append(row_idx)
                    br_v.append(1.0)
                else:
                    uf = u1_f_s[r]
                    ut = u1_t_s[r]
                    ys = 1.0 / complex(self.facts_ser_x_r[r], self.facts_x_ser[r] + 1e-20)
                    dys_dx = -1j * ys * ys
                    i_ser = (uf - ut) * ys
                    dp_dx: float = (uf * ((uf - ut) * dys_dx).conjugate()).real
                    br_r.append(row_idx)
                    br_c.append(row_idx)
                    br_v.append(dp_dx)
                    dp_duf: complex = 0.5 * (i_ser.conjugate() + uf.conjugate() * ys)
                    dp_dut: complex = -0.5 * uf.conjugate() * ys
                    for phases_s, dp_dz in (
                        (self.facts_ser_x_f_phases[r], dp_duf),
                        (self.facts_ser_x_t_phases[r], dp_dut),
                    ):
                        for cp in range(3):
                            cc = int(phases_s[cp])
                            vc = voltage[cc]
                            rc_j = rot[cp].conjugate() / 3.0
                            du_va = (1j * vc) * rc_j
                            du_vm = (vc / abs(vc)) * rc_j
                            c_va = int(lookup_angle[cc])
                            c_vm = int(lookup_magnitude[cc])
                            if c_va >= 0:
                                bl_r[bl_n] = row_idx
                                bl_c[bl_n] = c_va
                                bl_v[bl_n] = 2.0 * (dp_dz * du_va).real
                                bl_n += 1
                            else:
                                pass
                            if c_vm >= 0:
                                bl_r[bl_n] = row_idx
                                bl_c[bl_n] = c_vm
                                bl_v[bl_n] = 2.0 * (dp_dz * du_vm).real
                                bl_n += 1
                            else:
                                pass
        else:
            pass

        j_bot_left: csc_matrix = csc_matrix(
            (bl_v[:bl_n], (bl_r[:bl_n], bl_c[:bl_n])), shape=(n_extra, n_base_cols))
        j_bot_right: csc_matrix = csc_matrix((br_v, (br_r, br_c)), shape=(n_extra, n_extra))
        return bmat([[j_base, j_top_right], [j_bot_left, j_bot_right]], format='csc')

    def _facts_update_branch_results(self, voltage: CxVec, sbase: float, rates: Vec,
                                     sf: CxVec, st: CxVec, if_arr: CxVec, it_arr: CxVec,
                                     losses: CxVec, loading: CxVec) -> None:
        """Populate 3-phase branch flows, currents, losses and loading for FACTS branches.

        :param voltage: Retained NABC conductor voltages in pu.
        :param sbase: System base power in MVA.
        :param rates: Expanded 3-phase branch rates (length ``3 * m``).
        :param sf: Sending-end complex power array (length ``3 * m``), modified in place.
        :param st: Receiving-end complex power array (length ``3 * m``), modified in place.
        :param if_arr: Sending-end complex current array (length ``3 * m``), modified in place.
        :param it_arr: Receiving-end complex current array (length ``3 * m``), modified in place.
        :param losses: Branch losses array (length ``3 * m``), modified in place.
        :param loading: Branch loading array (length ``3 * m``), modified in place.
        """
        rot: CxVec = self.facts_rotation

        if len(self.facts_upfc_idx) > 0:
            u1_f: CxVec = _facts_pos_seq_voltages(voltage, self.facts_upfc_f_phases, rot)
            u1_t: CxVec = _facts_pos_seq_voltages(voltage, self.facts_upfc_t_phases, rot)
            for r, br in enumerate(self.facts_upfc_idx):
                if self.facts_upfc_control_mode[r] == 1:
                    i_s: complex = self.facts_upfc_ys[r] * (u1_f[r] + self.facts_upfc_vcr[r] - u1_t[r])
                    s_f: complex = (u1_f[r] + self.facts_upfc_vcr[r]) * i_s.conjugate()
                    s_t: complex = -u1_t[r] * i_s.conjugate()
                else:
                    i_s = np.conj(self.facts_upfc_s_to[r] / (u1_t[r] + 1e-20))
                    p_loss: float = (
                        self.facts_upfc_s2[r] / (abs(u1_t[r]) ** 2 + 1e-20) * self.facts_upfc_r[r])
                    s_f = complex(self.facts_upfc_pset[r] + p_loss, (u1_f[r] * i_s.conjugate()).imag)
                    s_t = -self.facts_upfc_s_to[r]
                _facts_write_branch_result(int(br), i_s, -i_s, s_f, s_t, rot, sbase, rates,
                                           sf, st, if_arr, it_arr, losses, loading)
        else:
            pass

        if len(self.facts_ser_x_idx) > 0:
            u1_f_s: CxVec = _facts_pos_seq_voltages(voltage, self.facts_ser_x_f_phases, rot)
            u1_t_s: CxVec = _facts_pos_seq_voltages(voltage, self.facts_ser_x_t_phases, rot)
            x_eff: Vec = np.where(self.facts_ser_x_clamped, self.facts_ser_x_fixed_val, self.facts_x_ser)
            ys_ser: CxVec = 1.0 / (self.facts_ser_x_r + 1j * (x_eff + 1e-20))
            for r, br in enumerate(self.facts_ser_x_idx):
                i_s = (u1_f_s[r] - u1_t_s[r]) * ys_ser[r]
                _facts_write_branch_result(int(br), i_s, -i_s, u1_f_s[r] * i_s.conjugate(),
                                           -u1_t_s[r] * i_s.conjugate(), rot, sbase, rates,
                                           sf, st, if_arr, it_arr, losses, loading)
        else:
            pass

        if len(self.facts_fixed_tcsc_idx) > 0:
            u1_f_fx: CxVec = _facts_pos_seq_voltages(voltage, self.facts_fixed_tcsc_f_phases, rot)
            u1_t_fx: CxVec = _facts_pos_seq_voltages(voltage, self.facts_fixed_tcsc_t_phases, rot)
            for r, br in enumerate(self.facts_fixed_tcsc_idx):
                i_s = (u1_f_fx[r] - u1_t_fx[r]) * self.facts_fixed_tcsc_ys[r]
                _facts_write_branch_result(int(br), i_s, -i_s, u1_f_fx[r] * i_s.conjugate(),
                                           -u1_t_fx[r] * i_s.conjugate(), rot, sbase, rates,
                                           sf, st, if_arr, it_arr, losses, loading)
        else:
            pass

        if len(self.facts_ipfc_idx) > 0:
            u1_f_ip: CxVec = _facts_pos_seq_voltages(voltage, self.facts_ipfc_f_phases, rot)
            u1_t_ip: CxVec = _facts_pos_seq_voltages(voltage, self.facts_ipfc_t_phases, rot)
            is_ipfc, s_to_ipfc, _, _ = _facts_ipfc_flows(
                u1_f_ip, u1_t_ip, self.facts_ipfc_pset, self.facts_ipfc_qset,
                self.facts_ipfc_r, self.facts_ipfc_x, self.facts_ipfc_vcr,
                self.facts_ipfc_is_master, self.facts_ipfc_master_pos, self.facts_ipfc_control_mode)
            for r, br in enumerate(self.facts_ipfc_idx):
                i_s = is_ipfc[r]
                _facts_write_branch_result(int(br), i_s, -i_s, u1_f_ip[r] * i_s.conjugate(),
                                           -s_to_ipfc[r], rot, sbase, rates,
                                           sf, st, if_arr, it_arr, losses, loading)
        else:
            pass


    def configure_coupled_dc(self, dc_bus_indices: IntVec, dc_bus_lookup: IntVec, dc_branch_indices: IntVec,
                             dc_converter_indices: IntVec, dc_conductance: csc_matrix,
                             dc_converter_incidence: csc_matrix, dc_positive_terminals: IntVec,
                             dc_exp_bus_local: IntVec, dc_exp_power: Vec, dc_exp_alpha: Vec,
                             ac_buses: IntVec,
                 dc_free: IntVec, voltage_dc: Vec, power_dc: Vec, current_dc: Vec,
                 reactive_ac: Vec, loss_constant: Vec, loss_linear: Vec, loss_quadratic: Vec,
                 voltage_control: BoolVec, control_target: Vec, converter_current: Vec,
                 active_ac: Vec, ac_voltage_control: BoolVec | None = None,
                 reactive_target: Vec | None = None, dc_power_control: BoolVec | None = None,
                 q_droop: BoolVec | None = None, q_droop_slope: Vec | None = None,
                 q_droop_vset: Vec | None = None, q_droop_vmin: Vec | None = None,
                 q_droop_vmax: Vec | None = None, pdc_droop: BoolVec | None = None,
                 pdc_droop_slope: Vec | None = None, pdc_droop_vset: Vec | None = None,
                 pdc_droop_vmin: Vec | None = None, pdc_droop_vmax: Vec | None = None,
                 pdc_droop_pmin: Vec | None = None, pdc_droop_pmax: Vec | None = None,
                 imax_active: BoolVec | None = None, imax_reactive: BoolVec | None = None,
                 imax: Vec | None = None, limit_eligible: BoolVec | None = None,
                 full_nc: NumericalCircuit | None = None, logger: Logger | None = None) -> None:
        """Initialize a coupled AC/DC system with explicitly chosen controls.

        :param dc: DC current-balance block for the full coupled island.
        :param ac_buses: AC-subnetwork bus index for each DC block converter.
        :param dc_free: DC voltage coordinates whose KCL rows are enforced.
        :param voltage_dc: Initial signed DC voltages; fixed entries remain fixed.
        :param power_dc: DC constant-power bus injections in pu.
        :param current_dc: DC fixed-current bus injections in pu.
        :param reactive_ac: Initial converter AC terminal reactive powers in pu.
        :param loss_constant: Constant converter loss coefficients in pu.
        :param loss_linear: Linear converter loss coefficients in pu.
        :param loss_quadratic: Quadratic converter loss coefficients in pu.
        :param voltage_control: True selects DC pole voltage, false AC active power.
        :param control_target: Setpoint corresponding to each control.
        :param converter_current: Initial converter positive-pole currents in pu.
        :param active_ac: Initial converter AC terminal active powers in pu.
        :param ac_voltage_control: True selects AC voltage, false selects reactive power.
        :param reactive_target: AC voltage or reactive-power setpoint; defaults to initial Q.
        :param dc_power_control: Select pole-to-return DC power instead of AC P or DC voltage.
        :raises ValueError: If indices or dimensions do not match the two networks.
        """
        n: int = len(dc_converter_indices)
        n_dc: int = len(dc_bus_indices)
        vectors: Tuple[Vec, ...] = (reactive_ac, loss_constant, loss_linear, loss_quadratic,
                                     control_target, converter_current, active_ac)
        if (ac_buses.shape != (n,) or voltage_control.shape != (n,)
                or any(item.shape != (n,) for item in vectors)
                or voltage_dc.shape != (n_dc,) or power_dc.shape != (n_dc,) or current_dc.shape != (n_dc,)
                or dc_free.ndim != 1 or np.any(dc_free < 0) or np.any(dc_free >= n_dc)
                or len(np.unique(dc_free)) != len(dc_free)):
            raise ValueError("Invalid dimensions or DC voltage coordinates for coupled VSC formulation")
        else:
            pass
        if dc_power_control is None:
            dc_power_control = np.zeros(n, dtype=bool)
        else:
            pass
        if dc_power_control.shape != (n,) or np.any(dc_power_control & voltage_control):
            raise ValueError("DC power and DC voltage controls must be mutually exclusive")
        else:
            pass
        if pdc_droop is None:
            pdc_droop = np.zeros(n, dtype=bool)
        else:
            pass
        if pdc_droop_slope is None:
            pdc_droop_slope = np.zeros(n)
        else:
            pass
        if pdc_droop_vset is None:
            pdc_droop_vset = np.ones(n)
        else:
            pass
        if pdc_droop_vmin is None:
            pdc_droop_vmin = np.zeros(n)
        else:
            pass
        if pdc_droop_vmax is None:
            pdc_droop_vmax = np.full(n, np.inf)
        else:
            pass
        if pdc_droop_pmin is None:
            pdc_droop_pmin = np.full(n, -np.inf)
        else:
            pass
        if pdc_droop_pmax is None:
            pdc_droop_pmax = np.full(n, np.inf)
        else:
            pass
        droop_vectors: Tuple[Vec, ...] = (pdc_droop_slope, pdc_droop_vset, pdc_droop_vmin,
                                         pdc_droop_vmax, pdc_droop_pmin, pdc_droop_pmax)
        if (pdc_droop.shape != (n,) or any(item.shape != (n,) for item in droop_vectors)
                or np.any(pdc_droop & ~dc_power_control) or np.any(pdc_droop_vmin > pdc_droop_vmax)
                or np.any(pdc_droop_pmin > pdc_droop_pmax)):
            raise ValueError("Invalid VSC DC-power droop controls")
        else:
            pass
        self.pdc_droop: BoolVec = pdc_droop.copy()
        self.pdc_droop_slope: Vec = pdc_droop_slope.copy()
        self.pdc_droop_vset: Vec = pdc_droop_vset.copy()
        self.pdc_droop_vmin: Vec = pdc_droop_vmin.copy()
        self.pdc_droop_vmax: Vec = pdc_droop_vmax.copy()
        self.pdc_droop_pmin: Vec = pdc_droop_pmin.copy()
        self.pdc_droop_pmax: Vec = pdc_droop_pmax.copy()
        self.dc_power_control: BoolVec = dc_power_control.copy()
        if ac_voltage_control is None:
            ac_voltage_control = np.zeros(n, dtype=bool)
        else:
            pass
        if reactive_target is None:
            reactive_target = reactive_ac.copy()
        else:
            pass
        if ac_voltage_control.shape != (n,) or reactive_target.shape != (n,):
            raise ValueError("Invalid VSC AC control vectors")
        else:
            pass
        if q_droop is None:
            q_droop = np.zeros(n, dtype=bool)
        else:
            pass
        if q_droop_slope is None:
            q_droop_slope = np.zeros(n)
        else:
            pass
        if q_droop_vset is None:
            q_droop_vset = np.ones(n)
        else:
            pass
        if q_droop_vmin is None:
            q_droop_vmin = np.zeros(n)
        else:
            pass
        if q_droop_vmax is None:
            q_droop_vmax = np.full(n, np.inf)
        else:
            pass
        if (q_droop.shape != (n,) or q_droop_slope.shape != (n,) or q_droop_vset.shape != (n,)
                or q_droop_vmin.shape != (n,) or q_droop_vmax.shape != (n,)
                or np.any(q_droop & ac_voltage_control) or np.any(q_droop_vmin > q_droop_vmax)):
            raise ValueError("Invalid VSC reactive droop controls")
        else:
            pass
        self.q_droop: BoolVec = q_droop.copy()
        self.q_droop_slope: Vec = q_droop_slope.copy()
        self.q_droop_vset: Vec = q_droop_vset.copy()
        self.q_droop_vmin: Vec = q_droop_vmin.copy()
        self.q_droop_vmax: Vec = q_droop_vmax.copy()
        if imax_active is None:
            imax_active = np.zeros(n, dtype=bool)
        else:
            pass
        if imax_reactive is None:
            imax_reactive = np.zeros(n, dtype=bool)
        else:
            pass
        if imax is None:
            imax = np.ones(n)
        else:
            pass
        if (imax_active.shape != (n,) or imax_reactive.shape != (n,) or imax.shape != (n,)
                or np.any(imax_active & imax_reactive) or np.any(imax_active & (dc_power_control | voltage_control))
                or np.any(imax_reactive & (ac_voltage_control | q_droop))
                or np.any((imax_active | imax_reactive) & ((imax <= 0.0) | ~np.isfinite(imax)))):
            raise ValueError("Invalid VSC current-limit controls")
        else:
            pass
        if limit_eligible is None:
            limit_eligible = np.ones(n, dtype=bool)
        else:
            pass
        if limit_eligible.shape != (n,):
            raise ValueError("Invalid VSC current-limit eligibility vector")
        else:
            pass
        self.limit_eligible: BoolVec = limit_eligible.copy()
        self.imax_active: BoolVec = imax_active.copy()
        self.imax_reactive: BoolVec = imax_reactive.copy()
        self.imax: Vec = imax.copy()
        self.ac_voltage_control: BoolVec = ac_voltage_control.copy()
        self.reactive_target: Vec = reactive_target.copy()
        self.coupled_enabled: bool = True
        self.dc_bus_indices = dc_bus_indices
        self.dc_bus_lookup = dc_bus_lookup
        self.dc_branch_indices = dc_branch_indices
        self.dc_converter_indices = dc_converter_indices
        self.dc_conductance = dc_conductance
        self.dc_converter_incidence = dc_converter_incidence
        self.dc_positive_terminals = dc_positive_terminals
        self.dc_exp_bus_local = dc_exp_bus_local
        self.dc_exp_power = dc_exp_power
        self.dc_exp_alpha = dc_exp_alpha
        self.ac_buses: IntVec = ac_buses.copy()
        self.dc_free: IntVec = dc_free.copy()
        self.voltage_dc: Vec = voltage_dc.copy()
        self.power_dc: Vec = power_dc.copy()
        self.current_dc: Vec = current_dc.copy()
        self.reactive_ac: Vec = reactive_ac.copy()
        self.loss_constant: Vec = loss_constant.copy()
        self.loss_linear: Vec = loss_linear.copy()
        self.loss_quadratic: Vec = loss_quadratic.copy()
        self.voltage_control: BoolVec = voltage_control.copy()
        self.control_target: Vec = control_target.copy()
        self.converter_current: Vec = converter_current.copy()
        self.active_ac: Vec = active_ac.copy()
        self.set_converter_injections(self.ac_buses, -self.active_ac - 1j * self.reactive_ac)
        self.coupled_nc: NumericalCircuit | None = full_nc
        self.coupled_logger: Logger = Logger() if logger is None else logger
        self.lcc_indices: IntVec = np.zeros(0, dtype=int)
        self.station_indices: IntVec = np.zeros(0, dtype=int)
        self.station_to_row: IntVec = np.zeros(0, dtype=int)
        self.positive: IntVec = np.zeros(0, dtype=int)
        self.negative: IntVec = np.zeros(0, dtype=int)
        self.has_return: BoolVec = np.zeros(0, dtype=bool)
        self.positive_base: Vec = np.zeros(0, dtype=float)
        self.return_base: Vec = np.zeros(0, dtype=float)
        self.ac_base: Vec = np.zeros(0, dtype=float)
        self.direction: Vec = np.zeros(0, dtype=float)
        self.ratio: Vec = np.zeros(0, dtype=float)
        self.tap: Vec = np.zeros(0, dtype=float)
        self.reactance: Vec = np.zeros(0, dtype=float)
        self.resistance: Vec = np.zeros(0, dtype=float)
        self.bridges: Vec = np.zeros(0, dtype=float)
        self.control: IntVec = np.zeros(0, dtype=int)
        self.setpoint: Vec = np.zeros(0, dtype=float)
        self.alpha: Vec = np.zeros(0, dtype=float)
        self.overlap: Vec = np.zeros(0, dtype=float)
        self.group_members: IntVec = np.zeros(0, dtype=int)
        self.group_ptr: IntVec = np.array([0], dtype=int)
        self.control_group_ptr: IntVec = np.array([0], dtype=int)
        self.group_inverter: IntVec = np.zeros(0, dtype=int)
        self.control_full: IntVec = np.zeros(0, dtype=int)
        self.setpoint_full: Vec = np.zeros(0, dtype=float)
        self.tap_full: Vec = np.zeros(0, dtype=float)
        self.original_control: IntVec = np.zeros(0, dtype=int)
        self.original_order: Vec = np.zeros(0, dtype=float)
        self.margin_source: IntVec = np.zeros(0, dtype=int)
        self.tap_previous: Vec = np.zeros(0, dtype=float)
        self.tap_direction: IntVec = np.zeros(0, dtype=int)
        self.tap_locked: BoolVec = np.zeros(0, dtype=bool)
        self.lcc_s0: CxVec = np.zeros(0, dtype=complex)
        self.lcc_i0: CxVec = np.zeros(0, dtype=complex)
        self.lcc_y0: CxVec = np.zeros(0, dtype=complex)
        self.lcc_shunt: CxVec = np.zeros(0, dtype=complex)
        if full_nc is not None and np.any(full_nc.converter_data.lcc_mode[dc_converter_indices] != 0):
            self._init_lcc(full_nc)
        else:
            pass

    def _init_lcc(self, nc: NumericalCircuit) -> None:
        """Initialize LCC bridge, control-group, and tap-state arrays."""
        data = nc.converter_data
        active: IntVec = self.dc_converter_indices
        self.lcc_indices = np.flatnonzero(data.lcc_mode[active] != 0)
        self.station_indices = active[self.lcc_indices]
        idx: IntVec = self.station_indices
        self.station_to_row = np.full(data.nelm, -1, dtype=int)
        self.station_to_row[idx] = np.arange(len(idx))
        self.positive = self.dc_bus_lookup[data.F[idx]]
        returns: IntVec = data.F_dcn[idx]
        self.has_return = returns >= 0
        self.negative = np.zeros(len(idx), dtype=int)
        self.negative[self.has_return] = self.dc_bus_lookup[returns[self.has_return]]
        self.positive_base = nc.bus_data.Vnom[data.F[idx]]
        self.return_base = np.zeros(len(idx))
        self.return_base[self.has_return] = nc.bus_data.Vnom[returns[self.has_return]]
        self.ac_base = nc.bus_data.Vnom[data.T[idx]]
        self.direction = (data.lcc_mode[idx] * data.lcc_pole[idx]).astype(float)
        self.ratio = data.lcc_ratio[idx].copy()
        self.tap = data.lcc_tap[idx].copy()
        self.reactance = data.lcc_reactance[idx].copy()
        self.resistance = data.lcc_resistance[idx].copy()
        self.bridges = data.lcc_bridges[idx].copy()
        self.control = data.lcc_control[idx].copy()
        self.setpoint = data.lcc_setpoint[idx].copy()
        allowed: IntVec = np.array([LccControlType.DcVoltage.idx(), LccControlType.DcCurrent.idx(),
                                    LccControlType.DcPower.idx(), LccControlType.FiringAngle.idx(),
                                    LccControlType.ExtinctionAngle.idx()])
        if np.any(~np.isin(self.control, allowed)):
            raise ValueError("Unsupported LCC control in coupled three-phase formulation")
        else:
            pass
        self.alpha = np.where(data.lcc_mode[idx] > 0, np.deg2rad(15.0), np.deg2rad(165.0))
        self.overlap = np.full(len(idx), np.deg2rad(10.0))
        self.control_full = data.lcc_control.copy()
        self.setpoint_full = data.lcc_setpoint.copy()
        self.tap_full = data.lcc_tap.copy()
        self.original_control = data.lcc_control.copy()
        self.original_order = data.lcc_setpoint.copy()
        self.margin_source = np.full(data.nelm, -1, dtype=int)
        self.tap_previous = self.tap.copy()
        self.tap_direction = np.zeros(len(idx), dtype=int)
        self.tap_locked = np.zeros(len(idx), dtype=bool)
        self.lcc_s0 = nc.get_power_injections_pu()
        self.lcc_i0 = nc.get_current_injections_pu()
        self.lcc_y0 = nc.get_admittance_injections_pu()
        self.lcc_shunt = nc.get_Yshunt_bus_pu()
        grouped: IntVec = idx[data.lcc_control_group[idx] >= 0]
        order: IntVec = np.lexsort((data.lcc_pole[grouped], data.lcc_control_group[grouped]))
        self.group_members = grouped[order]
        if len(grouped) > 0:
            group_ids: IntVec = data.lcc_control_group[self.group_members]
            group_poles: IntVec = data.lcc_pole[self.group_members]
            boundaries: IntVec = np.where((group_ids[1:] != group_ids[:-1]) | (group_poles[1:] != group_poles[:-1]))[0] + 1
            self.group_ptr = np.r_[0, boundaries, len(grouped)]
            control_boundaries: IntVec = np.where(group_ids[1:] != group_ids[:-1])[0] + 1
            self.control_group_ptr = np.r_[0, control_boundaries, len(grouped)]
            starts: IntVec = self.group_ptr[:-1]
            sizes: IntVec = np.diff(self.group_ptr)
            group_index: IntVec = np.repeat(np.arange(len(starts)), sizes)
            first_members: IntVec = self.group_members[starts]
            positive_buses: IntVec = data.F[first_members]
            negative_buses: IntVec = data.F_dcn[first_members]
            matching: BoolVec = ((data.F[self.group_members] == positive_buses[group_index])
                                 & (data.F_dcn[self.group_members] == negative_buses[group_index]))
            shared: BoolVec = np.logical_and.reduceat(matching, starts)
            inverter_mask: BoolVec = ((data.lcc_mode[self.group_members] < 0)
                                      & (data.lcc_control[self.group_members] == LccControlType.DcVoltage.idx()))
            inverter_count: IntVec = np.add.reduceat(inverter_mask.astype(int), starts)
            inverter_indices: IntVec = np.maximum.reduceat(np.where(inverter_mask, self.group_members, -1), starts)
            active_converters: IntVec = np.where(data.active != 0)[0]
            active_returns: IntVec = data.F_dcn[active_converters]
            distinct_returns: BoolVec = (active_returns >= 0) & (active_returns != data.F[active_converters])
            converter_degree: IntVec = (np.bincount(data.F[active_converters], minlength=nc.nbus)
                                        + np.bincount(active_returns[distinct_returns], minlength=nc.nbus))
            active_branches: IntVec = np.where(nc.passive_branch_data.active != 0)[0]
            branch_degree: IntVec = (np.bincount(nc.passive_branch_data.F[active_branches], minlength=nc.nbus)
                                     + np.bincount(nc.passive_branch_data.T[active_branches], minlength=nc.nbus))
            return_index: IntVec = np.maximum(negative_buses, 0)
            isolated: BoolVec = ((converter_degree[positive_buses] == sizes) & (branch_degree[positive_buses] == 0)
                                 & ((negative_buses < 0) | ((converter_degree[return_index] == sizes)
                                                            & (branch_degree[return_index] == 0))))
            self.group_inverter = np.where((sizes > 2) & shared & isolated & (inverter_count == 1),
                                           inverter_indices, -1)
        else:
            self.group_ptr = np.array([0], dtype=int)
            self.control_group_ptr = np.array([0], dtype=int)
            self.group_inverter = np.zeros(0, dtype=int)
        self.limit_eligible[self.lcc_indices] = False
        self.loss_constant[self.lcc_indices] = 0.0
        self.loss_linear[self.lcc_indices] = 0.0
        self.loss_quadratic[self.lcc_indices] = 0.0

    def enforce_current_limits(self) -> bool:
        """Latch VSC current limits, replacing the lowest-priority control.

        The switching priority matches the balanced formulation for supported
        controls: AC voltage, active power, then reactive power. An already
        limited converter remains limited for this power-flow run.

        :return: Whether any station changed control mode.
        """
        phases: np.ndarray = self.bus_lookup[4 * self.ac_buses[:, None] + np.arange(1, 4)]
        rotation: CxVec = np.exp(-2j * np.pi / 3.0 * np.arange(3))
        voltage: Vec = np.abs(self.V[phases] @ rotation.conj() / 3.0)
        current: Vec = np.hypot(self.active_ac, self.reactive_ac) / voltage
        violated: BoolVec = (self.limit_eligible & ~self.imax_active & ~self.imax_reactive
                              & (current > self.imax * (1.0 + 1e-10)))
        # AC-voltage control is sacrificed first; active-power controls next.
        replace_ac_voltage: BoolVec = violated & self.ac_voltage_control
        replace_active: BoolVec = violated & ~replace_ac_voltage & ~self.voltage_control
        replace_reactive: BoolVec = violated & ~replace_ac_voltage & ~replace_active
        self.imax_reactive |= replace_ac_voltage | replace_reactive
        self.imax_active |= replace_active
        self.ac_voltage_control[replace_ac_voltage] = False
        self.q_droop[replace_reactive] = False
        self.dc_power_control[replace_active] = False
        self.pdc_droop[replace_active] = False
        return bool(np.any(violated))

    def eval_residual(self, x: Vec) -> Vec:
        """Evaluate the coupled residual and update its AC/DC/VSC/LCC state.

        :param x: Coupled Newton vector.
        :return: AC, selected DC KCL, converter balance, control, and LCC bridge residuals.
        :raises ValueError: If the Newton vector has an invalid shape.
        """
        n_ac: int = self.ac_size()
        n_dc: int = len(self.dc_free)
        n: int = len(self.converter_current)
        k: int = len(self.lcc_indices)
        n_base: int = n_ac + n_dc + 3 * n
        if x.shape != (n_base + 2 * k,):
            raise ValueError("Coupled AC/DC Newton vector has incorrect length")
        else:
            pass
        self.voltage_dc[self.dc_free] = x[n_ac:n_ac + n_dc]
        self.converter_current[:] = x[n_ac + n_dc:n_ac + n_dc + n]
        self.active_ac[:] = x[n_ac + n_dc + n:n_ac + n_dc + 2 * n]
        self.reactive_ac[:] = x[n_ac + n_dc + 2 * n:n_base]
        if k > 0:
            self.alpha[:] = x[n_base:n_base + k]
            self.overlap[:] = x[n_base + k:]
        else:
            pass
        self.set_converter_injections(self.ac_buses, -self.active_ac - 1j * self.reactive_ac)
        _, _, _, ac_residual = self._ac_update(x[:n_ac], update_controls=False)
        dc_residual: Vec = dc_balance_residual(
            self.dc_conductance, self.dc_converter_incidence, self.dc_exp_bus_local,
            self.dc_exp_power, self.dc_exp_alpha, self.voltage_dc, self.power_dc,
            self.current_dc, self.converter_current)
        phases: np.ndarray = self.bus_lookup[4 * self.ac_buses[:, None] + np.arange(1, 4)]
        rotation: CxVec = np.exp(-2j * np.pi / 3.0 * np.arange(3))
        voltage_ac: Vec = np.abs(self.V[phases] @ rotation.conj() / 3.0)
        voltage_pole: Vec = np.asarray(self.dc_converter_incidence.T @ self.voltage_dc).ravel()
        balance, _ = vsc_power_balance(voltage_ac, voltage_pole, np.zeros(n), self.converter_current,
                                      self.active_ac, self.reactive_ac, self.loss_constant,
                                      self.loss_linear, self.loss_quadratic)
        controlled_power: Vec = np.where(self.dc_power_control, voltage_pole * self.converter_current, self.active_ac)
        pole_sign: Vec = np.where(self.voltage_dc[self.dc_positive_terminals] > 0.0, 1.0, -1.0)
        droop_voltage: Vec = np.clip(pole_sign * voltage_pole, self.pdc_droop_vmin, self.pdc_droop_vmax)
        droop_power: Vec = np.clip(self.control_target + self.pdc_droop_slope
                                   * (droop_voltage - self.pdc_droop_vset),
                                   self.pdc_droop_pmin, self.pdc_droop_pmax)
        active_target: Vec = np.where(self.pdc_droop, droop_power, self.control_target)
        controls: Vec = np.where(self.voltage_control, voltage_pole, controlled_power) - active_target
        droop_target: Vec = (self.reactive_target + self.q_droop_slope
                             * (np.clip(voltage_ac, self.q_droop_vmin, self.q_droop_vmax) - self.q_droop_vset))
        reactive_target: Vec = np.where(self.q_droop, droop_target, self.reactive_target)
        reactive_controls: Vec = np.where(self.ac_voltage_control, voltage_ac, self.reactive_ac) - reactive_target
        current_limit: Vec = (self.active_ac ** 2 + self.reactive_ac ** 2) / voltage_ac ** 2 - self.imax ** 2
        controls = np.where(self.imax_active, current_limit, controls)
        reactive_controls = np.where(self.imax_reactive, current_limit, reactive_controls)
        residual: Vec = np.concatenate((ac_residual, dc_residual[self.dc_free], balance, controls, reactive_controls))
        if k > 0 and self.coupled_nc is not None:
            bridge, _ = self.bridge()
            control, _ = self.control_equations()
            residual[n_ac + n_dc + n + self.lcc_indices] = control
            residual[n_ac + n_dc + 2 * n + self.lcc_indices] = bridge[:, 2]
            loss: Vec = (2.0 * self.bridges * self.resistance * self.coupled_nc.Sbase / self.positive_base ** 2
                         * self.converter_current[self.lcc_indices] ** 2)
            residual[n_ac + n_dc + self.lcc_indices] += loss
            return np.concatenate((residual, bridge[:, 0], bridge[:, 1]))
        else:
            return residual

    def check_error(self, x: Vec) -> Tuple[float, Vec]:
        """Evaluate coupled residual norm without corrupting accepted state.

        :param x: Trial coupled Newton vector.
        :return: Infinity norm of residual and trial vector.
        """
        if not self.coupled_enabled:
            return self._ac_check_error(x)
        else:
            pass
        saved_x: Vec = self.var2x()
        try:
            residual: Vec = self.eval_residual(x)
            error: float = max(float(np.max(np.abs(residual), initial=0.0)), self._error)
        except (ValueError, ZeroDivisionError, FloatingPointError):
            error = np.inf
        self.eval_residual(saved_x)
        return error, x

    def update(self, x: Vec, update_controls: bool = False) -> Tuple[float, bool, Vec, Vec]:
        """Evaluate the coupled residual, update state, and optionally enforce controls.

        :param x: Coupled Newton vector.
        :param update_controls: Whether to enforce AC Q, FACTS, and VSC current limits.
        :return: Error norm, convergence flag, possibly updated state vector, and residual.
        """
        if not self.coupled_enabled:
            return self._ac_update(x, update_controls=update_controls)
        else:
            pass
        residual: Vec = self.eval_residual(x)
        error: float = max(float(np.max(np.abs(residual), initial=0.0)), self._error)
        if update_controls and np.isfinite(error):
            q_changed: bool = self.options.control_Q and self.positive_sequence.enforce_limits()
            facts_changed: bool = self._facts_enforce_limits(self.V)
            current_changed: bool = self.options.limit_i_vsc and self.enforce_current_limits()
            lcc_changed: bool = (len(self.lcc_indices) > 0) and self.enforce_controls(self.coupled_logger)
            if q_changed or facts_changed or current_changed or lcc_changed:
                x = self.var2x()
                residual = self.eval_residual(x)
                error = max(float(np.max(np.abs(residual), initial=0.0)), self._error)
            else:
                pass
        else:
            pass
        self._f = residual
        self._error = error
        self._converged = bool(np.isfinite(error) and error <= self.options.tolerance)
        self.Scalc = self.Scalc
        return self._error, self._converged, x, self._f

    def fx(self) -> Vec:
        """Evaluate the current residual vector.

        :return: Residual vector at the current state.
        """
        if not self.coupled_enabled:
            return self._ac_fx()
        else:
            pass
        residual: Vec = self.eval_residual(self.var2x())
        self._f = residual
        self._error = max(float(np.max(np.abs(residual), initial=0.0)), self._error)
        return self._f

    def Jacobian(self, autodiff: bool = False) -> CscTuple:
        """Assemble the sparse analytical Jacobian in CscTuple format.

        :param autodiff: Unused flag kept for PfFormulationTemplate compatibility.
        :return: Sparse CSC Jacobian tuple.
        """
        if not self.coupled_enabled:
            return self._ac_jacobian(autodiff=autodiff)
        else:
            return scipy_to_mat(self.jacobian(self.var2x()))

    def jacobian(self, x: Vec) -> csc_matrix:
        """Assemble the coupled sparse analytical Newton Jacobian.

        :param x: Coupled Newton vector at which to evaluate the derivative.
        :return: CSC Jacobian in the same row and column order as eval_residual/var2x.
        """
        self.eval_residual(x)
        n_ac: int = self.ac_size()
        n_dc: int = len(self.dc_free)
        n: int = len(self.converter_current)
        phases: np.ndarray = self.bus_lookup[4 * self.ac_buses[:, None] + np.arange(1, 4)]
        phase_voltage: np.ndarray = self.V[phases]
        rotation: CxVec = np.exp(-2j * np.pi / 3.0 * np.arange(3))
        u1: CxVec = phase_voltage @ rotation.conj() / 3.0
        vm: Vec = np.abs(u1)
        pole_voltage: Vec = np.asarray(self.dc_converter_incidence.T @ self.voltage_dc).ravel()
        _, local = vsc_power_balance(vm, pole_voltage, np.zeros(n), self.converter_current,
                                     self.active_ac, self.reactive_ac, self.loss_constant,
                                     self.loss_linear, self.loss_quadratic)
        # Positive-sequence magnitude derivatives with respect to AC polar coordinates.
        projection: np.ndarray = u1.conj()[:, None] / vm[:, None] * rotation.conj()[None, :] / 3.0
        d_angle: np.ndarray = (projection * (1j * phase_voltage)).real
        signed_magnitude: np.ndarray = self.Vm[phases]
        d_magnitude: np.ndarray = (projection * phase_voltage / signed_magnitude).real
        angle_columns: np.ndarray = self.lookup_angle[phases]
        magnitude_columns: np.ndarray = self.lookup_magnitude[phases]
        magnitude_columns = np.where(magnitude_columns >= 0, magnitude_columns + len(self.idx_dVa), -1)
        row: np.ndarray = np.broadcast_to(np.arange(n)[:, None], phases.shape)
        columns: np.ndarray = np.concatenate((angle_columns.ravel(), magnitude_columns.ravel()))
        rows: np.ndarray = np.tile(row.ravel(), 2)
        voltage_values: np.ndarray = np.concatenate((d_angle.ravel(), d_magnitude.ravel()))
        valid: np.ndarray = columns >= 0
        u1_jacobian: csc_matrix = csc_matrix((voltage_values[valid], (rows[valid], columns[valid])),
                                             shape=(n, n_ac))
        ac_balance: csc_matrix = diags(local[:, 0], format="csc") @ u1_jacobian
        incidence: csc_matrix = self.dc_converter_incidence
        converter_columns: csc_matrix = -self.converter_power_jacobian(self.V)
        ac_power: csc_matrix = converter_columns[:, :n]
        ac_reactive: csc_matrix = converter_columns[:, n:]
        dc_voltage: csc_matrix = dc_balance_voltage_jacobian(
            self.dc_conductance, self.dc_exp_bus_local, self.dc_exp_power,
            self.dc_exp_alpha, self.voltage_dc, self.power_dc)[self.dc_free, :][:, self.dc_free]
        balance_voltage: csc_matrix = diags(-self.converter_current, format='csc') @ incidence.T[:, self.dc_free]
        pole_sign: Vec = np.where(self.voltage_dc[self.dc_positive_terminals] > 0.0, 1.0, -1.0)
        measured: Vec = pole_sign * pole_voltage
        droop_voltage: Vec = np.clip(measured, self.pdc_droop_vmin, self.pdc_droop_vmax)
        raw_droop: Vec = self.control_target + self.pdc_droop_slope * (droop_voltage - self.pdc_droop_vset)
        in_voltage_range: BoolVec = (measured > self.pdc_droop_vmin) & (measured < self.pdc_droop_vmax)
        in_power_range: BoolVec = (raw_droop > self.pdc_droop_pmin) & (raw_droop < self.pdc_droop_pmax)
        control_voltage_scale: Vec = (self.voltage_control.astype(float) + self.dc_power_control * self.converter_current
                                      - self.pdc_droop * self.pdc_droop_slope * pole_sign
                                      * in_voltage_range * in_power_range)
        control_voltage: csc_matrix = diags(control_voltage_scale, format='csc') @ incidence.T[:, self.dc_free]
        current_sq: Vec = (self.active_ac ** 2 + self.reactive_ac ** 2) / vm ** 2
        current_voltage: Vec = -2.0 * current_sq / vm
        active_voltage: Vec = self.imax_active * current_voltage
        reactive_voltage: Vec = (self.imax_reactive * current_voltage
                                 + self.ac_voltage_control.astype(float) - self.q_droop * self.q_droop_slope
                                 * ((vm > self.q_droop_vmin) & (vm < self.q_droop_vmax)))
        active_p: Vec = (self.imax_active * 2.0 * self.active_ac / vm ** 2
                         + (~self.imax_active & ~self.voltage_control & ~self.dc_power_control))
        active_q: Vec = self.imax_active * 2.0 * self.reactive_ac / vm ** 2
        reactive_p: Vec = self.imax_reactive * 2.0 * self.active_ac / vm ** 2
        reactive_q: Vec = (self.imax_reactive * 2.0 * self.reactive_ac / vm ** 2
                            + (~self.imax_reactive & ~self.ac_voltage_control))
        base_jacobian: csc_matrix = bmat([
            [mat_to_scipy(self._ac_jacobian()), None, None, ac_power, ac_reactive],
            [None, dc_voltage, incidence[self.dc_free, :], None, None],
            [ac_balance, balance_voltage, diags(local[:, 3]), diags(local[:, 4]), diags(local[:, 5])],
            [diags(active_voltage) @ u1_jacobian, control_voltage,
             diags(self.dc_power_control * pole_voltage), diags(active_p), diags(active_q)],
            [diags(reactive_voltage) @ u1_jacobian, None, None, diags(reactive_p), diags(reactive_q)],
        ], format='csc')
        k: int = len(self.lcc_indices)
        if k == 0 or self.coupled_nc is None:
            return base_jacobian
        else:
            n_base: int = n_ac + n_dc + 3 * n
            n_total: int = n_base + 2 * k
            _, lcc_local = self.bridge()
            _, lcc_control = self.control_equations()
            lcc_phases: np.ndarray = self.bus_lookup[4 * self.ac_buses[self.lcc_indices, None] + np.arange(1, 4)]
            lcc_phase_v: np.ndarray = self.V[lcc_phases]
            lcc_u1: CxVec = lcc_phase_v @ rotation.conj() / 3.0
            lcc_proj: np.ndarray = lcc_u1.conj()[:, None] / np.abs(lcc_u1)[:, None] * rotation.conj()[None, :] / 3.0
            angle_change: np.ndarray = (lcc_proj * 1j * lcc_phase_v).real
            magnitude_change: np.ndarray = (lcc_proj * lcc_phase_v / self.Vm[lcc_phases]).real
            lcc_angle_cols: np.ndarray = self.lookup_angle[lcc_phases]
            lcc_mag_cols: np.ndarray = self.lookup_magnitude[lcc_phases]
            lcc_mag_cols = np.where(lcc_mag_cols >= 0, lcc_mag_cols + len(self.idx_dVa), -1)
            lcc_rows: np.ndarray = np.tile(np.broadcast_to(np.arange(k)[:, None], lcc_phases.shape).ravel(), 2)
            lcc_cols: np.ndarray = np.concatenate((lcc_angle_cols.ravel(), lcc_mag_cols.ravel()))
            lcc_vals: np.ndarray = np.concatenate((angle_change.ravel(), magnitude_change.ravel()))
            lcc_valid: BoolVec = lcc_cols >= 0
            u: csc_matrix = csc_matrix((lcc_vals[lcc_valid], (lcc_rows[lcc_valid], lcc_cols[lcc_valid])),
                                       shape=(k, n_total))
            dc_lookup: IntVec = np.full(len(self.voltage_dc), -1, dtype=int)
            dc_lookup[self.dc_free] = n_ac + np.arange(n_dc)
            vp_columns: IntVec = dc_lookup[self.positive]
            vn_columns: IntVec = dc_lookup[self.negative]
            station: IntVec = np.arange(k)
            keep_p: BoolVec = vp_columns >= 0
            keep_n: BoolVec = self.has_return & (vn_columns >= 0)
            vp: csc_matrix = csc_matrix((np.ones(np.count_nonzero(keep_p)), (station[keep_p], vp_columns[keep_p])),
                                        shape=(k, n_total))
            vn: csc_matrix = csc_matrix((np.ones(np.count_nonzero(keep_n)), (station[keep_n], vn_columns[keep_n])),
                                        shape=(k, n_total))
            current: csc_matrix = csc_matrix((np.ones(k), (station, n_ac + n_dc + self.lcc_indices)), shape=(k, n_total))
            reactive: csc_matrix = csc_matrix((np.ones(k), (station, n_ac + n_dc + 2 * n + self.lcc_indices)),
                                              shape=(k, n_total))
            alpha_col: csc_matrix = csc_matrix((np.ones(k), (station, n_base + station)), shape=(k, n_total))
            overlap_col: csc_matrix = csc_matrix((np.ones(k), (station, n_base + k + station)), shape=(k, n_total))
            sources: IntVec = self.margin_source[self.station_indices]
            source_rows: IntVec = np.where(sources >= 0, self.station_to_row[np.maximum(sources, 0)], station)
            ctrl_vp_cols: IntVec = vp_columns[source_rows]
            ctrl_vn_cols: IntVec = vn_columns[source_rows]
            ctrl_keep_p: BoolVec = ctrl_vp_cols >= 0
            ctrl_keep_n: BoolVec = self.has_return[source_rows] & (ctrl_vn_cols >= 0)
            vp_ctrl: csc_matrix = csc_matrix(
                (np.ones(np.count_nonzero(ctrl_keep_p)), (station[ctrl_keep_p], ctrl_vp_cols[ctrl_keep_p])),
                shape=(k, n_total))
            vn_ctrl: csc_matrix = csc_matrix(
                (np.ones(np.count_nonzero(ctrl_keep_n)), (station[ctrl_keep_n], ctrl_vn_cols[ctrl_keep_n])),
                shape=(k, n_total))
            current_ctrl: csc_matrix = csc_matrix(
                (np.ones(k), (station, n_ac + n_dc + self.lcc_indices[source_rows])), shape=(k, n_total))
            deriv: np.ndarray = np.concatenate((lcc_local, lcc_control[:, None, :]), axis=1)
            blocks: list[csc_matrix] = list()
            for equation in range(4):
                d: np.ndarray = deriv[:, equation, :]
                vp_map: csc_matrix = vp_ctrl if equation == 3 else vp
                vn_map: csc_matrix = vn_ctrl if equation == 3 else vn
                curr_map: csc_matrix = current_ctrl if equation == 3 else current
                blocks.append((diags(d[:, 0]) @ u + diags(d[:, 1]) @ vp_map + diags(d[:, 2]) @ vn_map
                               + diags(d[:, 3]) @ curr_map + diags(d[:, 4]) @ reactive
                               + diags(d[:, 5]) @ alpha_col + diags(d[:, 6]) @ overlap_col).tocsc())
            local_jacobian: csc_matrix = vstack(blocks, format='csc')
            padded_base: csc_matrix = bmat([[base_jacobian, csc_matrix((n_base, 2 * k))],
                                            [csc_matrix((2 * k, n_base)), csc_matrix((2 * k, 2 * k))]], format='csc')
            reactive_rows: IntVec = n_ac + n_dc + 2 * n + self.lcc_indices
            control_rows: IntVec = n_ac + n_dc + n + self.lcc_indices
            keep: Vec = np.ones(n_total)
            keep[reactive_rows] = 0.0
            keep[control_rows] = 0.0
            target_rows: IntVec = np.concatenate((n_base + station, n_base + k + station,
                                                  reactive_rows, control_rows))
            insert: csc_matrix = csc_matrix((np.ones(4 * k), (target_rows, np.arange(4 * k))),
                                            shape=(n_total, 4 * k))
            loss_derivative: Vec = (4.0 * self.bridges * self.resistance * self.coupled_nc.Sbase
                                    / self.positive_base ** 2 * self.converter_current[self.lcc_indices])
            loss_rows: IntVec = n_ac + n_dc + self.lcc_indices
            loss: csc_matrix = csc_matrix((loss_derivative, (loss_rows, n_ac + n_dc + self.lcc_indices)),
                                          shape=(n_total, n_total))
            return (diags(keep, format='csc') @ padded_base + insert @ local_jacobian + loss).tocsc()

    def bridge(self) -> Tuple[np.ndarray, np.ndarray]:
        """Evaluate each LCC station's bridge residuals and local derivatives.

        :return: Three equation groups and derivatives per station.
        """
        assert self.coupled_nc is not None
        idx: IntVec = self.lcc_indices
        phases: np.ndarray = self.bus_lookup[4 * self.ac_buses[idx, None] + np.arange(1, 4)]
        rotation: CxVec = np.exp(-2j * np.pi / 3.0 * np.arange(3))
        voltage_ac: Vec = np.abs(self.V[phases] @ rotation.conj() / 3.0)
        voltage_return: Vec = np.zeros(len(idx))
        voltage_return[self.has_return] = self.voltage_dc[self.negative[self.has_return]]
        return lcc_bridge_equations(
            voltage_ac, self.voltage_dc[self.positive], voltage_return, self.positive_base,
            self.return_base, self.ac_base, self.converter_current[idx], self.reactive_ac[idx],
            self.alpha, self.overlap, self.direction, self.ratio, self.tap, self.reactance,
            self.resistance, self.bridges, self.coupled_nc.Sbase)

    def control_equations(self) -> Tuple[Vec, np.ndarray]:
        """Evaluate selected local or transferred-margin LCC controls and their derivatives.

        :return: Control residuals and seven-column derivatives in bridge order.
        """
        assert self.coupled_nc is not None
        n: int = len(self.lcc_indices)
        sources: IntVec = self.margin_source[self.station_indices]
        is_remote: BoolVec = sources >= 0
        safe_sources: IntVec = np.maximum(sources, 0)
        source_rows: IntVec = np.where(is_remote, self.station_to_row[safe_sources], np.arange(n))
        vp: Vec = self.voltage_dc[self.positive[source_rows]]
        vn: Vec = np.zeros(n)
        source_has_return: BoolVec = self.has_return[source_rows]
        vn[source_has_return] = self.voltage_dc[self.negative[source_rows[source_has_return]]]
        source_pbase: Vec = self.positive_base[source_rows]
        source_rbase: Vec = self.return_base[source_rows]
        source_dir: Vec = self.direction[source_rows]
        voltage: Vec = vp - vn * source_rbase / source_pbase
        current: Vec = self.converter_current[self.lcc_indices[source_rows]]
        effective_control: IntVec = np.where(is_remote, self.original_control[safe_sources], self.control)
        effective_target: Vec = np.where(
            is_remote,
            self.original_order[safe_sources] * (1.0 - self.coupled_nc.converter_data.lcc_margin[safe_sources]),
            self.setpoint)
        control: Vec = np.zeros(n)
        jac: np.ndarray = np.zeros((n, 7))
        mask: BoolVec = effective_control == LccControlType.DcVoltage.idx()
        control[mask] = voltage[mask] - effective_target[mask] / source_pbase[mask]
        jac[mask, 1] = 1.0
        jac[mask, 2] = -source_rbase[mask] / source_pbase[mask]
        mask = effective_control == LccControlType.DcCurrent.idx()
        control[mask] = (-source_dir[mask] * current[mask]
                         - effective_target[mask] * source_pbase[mask] / self.coupled_nc.Sbase)
        jac[mask, 3] = -source_dir[mask]
        mask = effective_control == LccControlType.DcPower.idx()
        control[mask] = -voltage[mask] * current[mask] - effective_target[mask] / self.coupled_nc.Sbase
        jac[mask, 1] = -current[mask]
        jac[mask, 2] = current[mask] * source_rbase[mask] / source_pbase[mask]
        jac[mask, 3] = -voltage[mask]
        mask = effective_control == LccControlType.FiringAngle.idx()
        control[mask] = self.alpha[mask] - np.deg2rad(effective_target[mask])
        jac[mask, 5] = 1.0
        mask = effective_control == LccControlType.ExtinctionAngle.idx()
        control[mask] = np.pi - self.alpha[mask] - self.overlap[mask] - np.deg2rad(effective_target[mask])
        jac[mask, 5] = -1.0
        jac[mask, 6] = -1.0
        return control, jac

    def enforce_controls(self, logger: Logger) -> bool:
        """Apply LCC undervoltage switching, angle/tap limits, order redistribution and margin transfer.

        :param logger: Diagnostic logger for tap adjustments and margin transfers.
        :return: Whether any LCC control, setpoint, tap or margin source changed.
        """
        assert self.coupled_nc is not None
        data = self.coupled_nc.converter_data
        idx: IntVec = self.station_indices
        k: int = len(idx)
        if k == 0:
            return False
        else:
            pass
        # Build scalar equivalent voltage/current arrays matching discrete_controls contracts.
        vm_eq: Vec = np.ones(self.coupled_nc.nbus)
        va_eq: Vec = np.zeros(self.coupled_nc.nbus)
        dc_buses: IntVec = self.dc_bus_indices
        vdc: Vec = self.voltage_dc
        vm_eq[dc_buses] = np.abs(vdc)
        va_eq[dc_buses] = np.where(vdc < 0.0, np.pi, 0.0)
        phases: np.ndarray = self.bus_lookup[4 * self.ac_buses[self.lcc_indices, None] + np.arange(1, 4)]
        rotation: CxVec = np.exp(-2j * np.pi / 3.0 * np.arange(3))
        vm_eq[data.T[idx]] = np.abs(self.V[phases] @ rotation.conj() / 3.0)
        current_eq: Vec = np.zeros(self.coupled_nc.nconv)
        current_eq[self.dc_converter_indices] = self.converter_current

        # 1. Coordinated DC undervoltage switching (DcPower -> DcCurrent) within each control group.
        changed_uv: BoolVec = switch_lcc_power_orders(
            self.group_members, self.control_group_ptr, data.lcc_mode, self.control_full,
            self.setpoint_full, data.lcc_switch_voltage, data.lcc_scheduled_voltage,
            data.F, data.F_dcn, self.coupled_nc.bus_data.Vnom, vm_eq, va_eq,
            LccControlType.DcPower.idx(), LccControlType.DcCurrent.idx())
        if np.any(changed_uv):
            for index in idx:
                if (self.original_control[index] == LccControlType.DcPower.idx()
                        and self.control_full[index] == LccControlType.DcCurrent.idx()):
                    self.original_order[index] = (abs(self.original_order[index])
                                                  / data.lcc_scheduled_voltage[index])
                    self.original_control[index] = LccControlType.DcCurrent.idx()
                else:
                    pass
            self.control[:] = self.control_full[idx]
            self.setpoint[:] = self.setpoint_full[idx]
            return True
        else:
            pass

        # 2. Transformer tap adjustment before releasing an LCC control at an angle limit.
        any_change: bool = False
        for row, index in enumerate(idx):
            angle: float = (self.alpha[row] if data.lcc_mode[index] > 0
                            else np.pi - self.alpha[row] - self.overlap[row])
            lower: float = data.lcc_angle_min[index]
            upper: float = data.lcc_angle_max[index]
            if angle < lower - 1e-7:
                bound: float = lower
                tap_direction: int = -1
            elif angle > upper + 1e-7:
                bound = upper
                tap_direction = 1
            else:
                bound = angle
                tap_direction = 0
            if tap_direction != 0:
                angle_control: int = (LccControlType.FiringAngle.idx() if data.lcc_mode[index] > 0
                                      else LccControlType.ExtinctionAngle.idx())
                current_control: int = int(self.control_full[index])
                tap: float = float(self.tap_full[index])
                next_tap: float = min(data.lcc_tap_max[index],
                                      max(data.lcc_tap_min[index], tap + tap_direction * data.lcc_tap_step[index]))
                reversed_step: bool = (self.tap_direction[row] != 0
                                       and tap_direction != self.tap_direction[row])
                if reversed_step and not self.tap_locked[row]:
                    self.tap_locked[row] = True
                    if tap_direction < 0:
                        self.tap_full[index] = self.tap_previous[row]
                        any_change = True
                    else:
                        pass
                elif (current_control != angle_control and not self.tap_locked[row]
                      and abs(next_tap - tap) > 1e-10):
                    self.tap_previous[row] = tap
                    self.tap_direction[row] = tap_direction
                    self.tap_full[index] = next_tap
                    any_change = True
                    logger.add_info("LCC transformer tap adjusted for angle limit",
                                    device=data.names[index], value=next_tap)
                elif tap_direction > 0 and current_control != angle_control:
                    # PSS/E ANGMX is a nominal tap-control target, not a hard valve limit.
                    pass
                elif current_control != angle_control or abs(np.deg2rad(self.setpoint_full[index]) - bound) > 1e-7:
                    self.control_full[index] = angle_control
                    self.setpoint_full[index] = np.rad2deg(bound)
                    self.margin_source[index] = -1
                    any_change = True
                    logger.add_warning("LCC control released at angle limit", device=data.names[index],
                                       value=self.setpoint_full[index])
                else:
                    pass
            else:
                pass
        if any_change:
            self.tap[:] = self.tap_full[idx]
            self.control[:] = self.control_full[idx]
            self.setpoint[:] = self.setpoint_full[idx]
            return True
        else:
            pass

        # 3. Shared-bus margin exchange on isolated multi-converter DC buses.
        blocked_groups: BoolVec = np.zeros(len(self.group_ptr) - 1, dtype=bool)
        changed_shared: BoolVec = select_shared_bus_lcc_margin(
            self.group_members, self.group_ptr, self.group_inverter, data.lcc_mode, data.lcc_pole,
            self.control_full, self.margin_source, data.lcc_margin, data.lcc_ratio, self.tap_full,
            data.lcc_reactance, data.lcc_resistance, data.lcc_bridges, data.lcc_angle_min,
            data.F, data.F_dcn, data.T, self.coupled_nc.bus_data.Vnom, self.coupled_nc.Sbase,
            vm_eq, va_eq, current_eq, self.original_control, self.original_order,
            self.lcc_s0, self.lcc_i0, self.lcc_y0, self.lcc_shunt, blocked_groups,
            LccControlType.FiringAngle.idx(), LccControlType.DcCurrent.idx(),
            LccControlType.DcPower.idx(), LccControlType.DcVoltage.idx())
        for index in np.flatnonzero(changed_shared):
            logger.add_info("LCC inverter regulates rectifier margin",
                            device=data.names[index], value=data.names[self.margin_source[index]])
        for group_index in np.flatnonzero(blocked_groups):
            first_member: int = self.group_members[self.group_ptr[group_index]]
            logger.add_warning("LCC rectifier margins cannot be met simultaneously",
                               device=data.names[first_member])
        if np.any(changed_shared):
            return True
        else:
            pass

        # 4. Feasible rectifier order redistribution within a pole group.
        changed_redist: bool = redistribute_lcc_orders(
            self.group_members, self.group_ptr, data.lcc_mode, data.lcc_pole, self.control_full,
            self.setpoint_full, data.lcc_margin, data.lcc_participation, data.F, data.F_dcn,
            self.coupled_nc.bus_data.Vnom, self.coupled_nc.Sbase, vm_eq, va_eq, current_eq,
            self.original_control, self.original_order, LccControlType.FiringAngle.idx(),
            LccControlType.DcPower.idx(), LccControlType.DcCurrent.idx())
        if changed_redist:
            self.setpoint[:] = self.setpoint_full[idx]
            return True
        else:
            pass

        # 5. Remote rectifier margin transfer for exhausted rectifiers.
        changed_remote: BoolVec = select_lcc_margin_source(
            self.group_members, self.group_ptr, data.lcc_mode, data.lcc_pole, self.control_full,
            self.original_control, self.original_order, data.lcc_margin, data.F, data.F_dcn,
            self.coupled_nc.bus_data.Vnom, self.coupled_nc.Sbase, vm_eq, va_eq, current_eq, self.margin_source,
            blocked_groups, LccControlType.FiringAngle.idx(), LccControlType.DcCurrent.idx(),
            LccControlType.DcPower.idx(), LccControlType.DcVoltage.idx())
        for index in np.flatnonzero(changed_remote):
            logger.add_info("LCC inverter regulates rectifier margin",
                            device=data.names[index], value=data.names[self.margin_source[index]])
        return bool(np.any(changed_remote))



def compile_coupled_acdc_3ph(nc: NumericalCircuit, options: PowerFlowOptions, logger: Logger,
                            voltage_guess: CxVec | None = None,
                            bus_power: CxVec | None = None) -> PfFullAcDc3Ph:
    """Prepare supported VSC/LCC coupled equations from one mixed circuit.

    Device and bus arrays preserve the original compiled ordering. Unsupported
    converter modes and remote controls are rejected until implemented rather
    than silently changed to a different operating model.

    :param nc: Compiled mixed AC/DC circuit with three-phase data.
    :param options: Power-flow settings.
    :param logger: Diagnostic logger.
    :param voltage_guess: Optional positive-sequence AC and signed DC voltage seeds.
    :param bus_power: Optional aggregate bus constant-power injections in system pu.
    :return: Coupled formulation with compiled topology and controls.
    :raises ValueError: If the circuit requires an unsupported converter control.
    """
    if np.any(nc.hvdc_data.active):
        raise ValueError("Legacy HVDC links are not yet supported in coupled three-phase power flow")
    else:
        pass
    (dc_bus_indices, dc_bus_lookup, dc_branch_indices, dc_converter_indices,
     dc_conductance, dc_converter_incidence, dc_positive_terminals,
     dc_exp_bus_local, dc_exp_power, dc_exp_alpha) = compile_dc_balance_3ph(nc)
    indices: IntVec = dc_converter_indices
    data = nc.converter_data
    n: int = len(indices)
    if n == 0:
        raise ValueError("The coupled AC/DC formulation needs active converters")
    else:
        pass
    ac_buses: IntVec = np.flatnonzero(~nc.bus_data.is_dc & (nc.bus_data.active != 0))
    ac_lookup: IntVec = np.full(nc.nbus, -1, dtype=int)
    ac_lookup[ac_buses] = np.arange(len(ac_buses))
    converter_ac: IntVec = ac_lookup[data.T[indices]]
    if np.any(converter_ac < 0):
        raise ValueError("Converter AC terminal is not an active AC bus")
    else:
        pass
    if voltage_guess is not None and (voltage_guess.shape != (nc.nbus,) or np.any(~np.isfinite(voltage_guess))):
        raise ValueError("Invalid coupled AC/DC voltage guess")
    else:
        pass
    if bus_power is not None and (bus_power.shape != (nc.nbus,) or np.any(~np.isfinite(bus_power))):
        raise ValueError("Invalid coupled AC/DC bus power override")
    else:
        pass
    ac_nc: NumericalCircuit = nc.get_island(ac_buses, logger)
    qmax, qmin = ac_nc.get_reactive_power_limits()
    ac_voltage: CxVec = ac_nc.bus_data.Vbus if voltage_guess is None else voltage_guess[ac_buses]
    actual_power: CxVec = nc.get_power_injections_pu()
    selected_power: CxVec = actual_power if bus_power is None else bus_power
    additional_power: CxVec = selected_power[ac_buses] - actual_power[ac_buses]
    protected_buses: IntVec = np.union1d(converter_ac, np.flatnonzero(additional_power))
    ac: PfFullAcDc3Ph = PfFullAcDc3Ph(
        V0=expandVoltage3ph(ac_voltage), S0=expand3ph(selected_power[ac_buses]),
        Qmin=qmin, Qmax=qmax, nc=ac_nc, options=options, logger=logger, converter_buses=protected_buses,
        additional_Sbus=additional_power)
    c1: IntVec = data.control1_int[indices]
    c2: IntVec = data.control2_int[indices]
    v1: Vec = data.control1_val[indices]
    v2: Vec = data.control2_val[indices]
    is_vsc: BoolVec = data.lcc_mode[indices] == 0
    ac_q: BoolVec = (c1 == ConverterControlType.Qac.idx()) | (c2 == ConverterControlType.Qac.idx())
    ac_v: BoolVec = (c1 == ConverterControlType.Vm_ac.idx()) | (c2 == ConverterControlType.Vm_ac.idx())
    ac_droop: BoolVec = (c1 == ConverterControlType.Q_droop.idx()) | (c2 == ConverterControlType.Q_droop.idx())
    dc_v: BoolVec = (c1 == ConverterControlType.Vm_dc.idx()) | (c2 == ConverterControlType.Vm_dc.idx())
    dc_p: BoolVec = (c1 == ConverterControlType.Pdc.idx()) | (c2 == ConverterControlType.Pdc.idx())
    dc_droop: BoolVec = (c1 == ConverterControlType.Pdc_droop.idx()) | (c2 == ConverterControlType.Pdc_droop.idx())
    is_imax: BoolVec = (c1 == ConverterControlType.Imax.idx()) | (c2 == ConverterControlType.Imax.idx())
    ac_p: BoolVec = (c1 == ConverterControlType.Pac.idx()) | (c2 == ConverterControlType.Pac.idx())
    has_reactive: BoolVec = ac_q | ac_v | ac_droop
    has_active: BoolVec = dc_v | dc_p | dc_droop | ac_p
    imax_active: BoolVec = is_imax & has_reactive & ~has_active
    imax_reactive: BoolVec = is_imax & has_active & ~has_reactive
    if (np.any(is_vsc & ((ac_q.astype(int) + ac_v.astype(int) + ac_droop.astype(int)
                          + imax_reactive.astype(int)) != 1))
            or np.any(is_vsc & ((dc_v.astype(int) + dc_p.astype(int) + dc_droop.astype(int)
                                  + ac_p.astype(int) + imax_active.astype(int)) != 1))):
        raise ValueError("Unsupported VSC control combination for coupled three-phase power flow")
    else:
        pass
    ac_control: IntVec = np.where(ac_q, ConverterControlType.Qac.idx(),
                                   np.where(ac_v, ConverterControlType.Vm_ac.idx(), ConverterControlType.Q_droop.idx()))
    active_control: IntVec = np.where(dc_v, ConverterControlType.Vm_dc.idx(),
                                      np.where(dc_p, ConverterControlType.Pdc.idx(),
                                               np.where(dc_droop, ConverterControlType.Pdc_droop.idx(), ConverterControlType.Pac.idx())))
    ac_target: Vec = np.where(c1 == ac_control, v1, v2)
    active_target: Vec = np.where(c1 == active_control, v1, v2)
    ac_target = np.where(ac_q, ac_target / nc.Sbase, ac_target)
    active_target = np.where(dc_v | dc_droop, active_target, active_target / nc.Sbase)
    # Only local controls have their measured bus or converter at their own terminal.
    c1_bus: IntVec = data.control1_bus_idx[indices]
    c2_bus: IntVec = data.control2_bus_idx[indices]
    bus1_expected: IntVec = np.where(c1 == ConverterControlType.Vm_dc.idx(), data.F[indices], data.T[indices])
    bus2_expected: IntVec = np.where(c2 == ConverterControlType.Vm_dc.idx(), data.F[indices], data.T[indices])
    if (np.any(is_vsc & (c1_bus >= 0) & (c1_bus != bus1_expected))
            or np.any(is_vsc & (c2_bus >= 0) & (c2_bus != bus2_expected))
            or np.any(is_vsc & (data.control1_branch_idx[indices] >= 0)
                      & (data.control1_branch_idx[indices] != indices))
            or np.any(is_vsc & (data.control2_branch_idx[indices] >= 0)
                      & (data.control2_branch_idx[indices] != indices))
            or np.any(is_vsc & (data.ysvs[indices] != 0.0))):
        raise ValueError("Remote or susceptance-based VSC controls are not yet supported")
    else:
        pass
    dc_buses: IntVec = dc_bus_indices
    power: CxVec = selected_power[dc_buses]
    fixed_current: CxVec = nc.get_current_injections_pu()[dc_buses]
    admittance: CxVec = nc.get_admittance_injections_pu()[dc_buses]
    if np.any(power.imag != 0.0) or np.any(fixed_current.imag != 0.0) or np.any(admittance.imag != 0.0):
        raise ValueError("Reactive power, current, or admittance is not supported on DC buses")
    else:
        pass
    dc_conductance = (dc_conductance - diags(admittance.real, format='csc')).tocsc()
    voltage_dc: Vec = (nc.bus_data.Vbus[dc_buses].real.copy() if voltage_guess is None
                       else voltage_guess[dc_buses].real.copy())
    if not options.use_stored_guess and voltage_guess is None:
        voltage_dc[:] = 1.0
        lcc: IntVec = indices[~is_vsc]
        negative: IntVec = dc_bus_lookup[data.F[lcc[data.lcc_pole[lcc] < 0]]]
        positive: IntVec = dc_bus_lookup[data.F[lcc[data.lcc_pole[lcc] > 0]]]
        if np.intersect1d(negative, positive).size:
            raise ValueError("LCC stations specify incompatible polarities at one DC bus")
        else:
            pass
        voltage_dc[negative] = -1.0
        grounded: BoolVec = nc.bus_data.is_grounded[dc_buses]
        voltage_dc[grounded] = 0.0
    else:
        pass
    dc_free: IntVec = np.flatnonzero(~nc.bus_data.is_grounded[dc_buses])
    initial_current: Vec = np.full(n, -0.1)
    initial_current[~is_vsc] = -0.1 * data.lcc_mode[indices[~is_vsc]] * data.lcc_pole[indices[~is_vsc]]
    positive_voltage: Vec = np.asarray(dc_converter_incidence.T @ voltage_dc).ravel()
    active_initial: Vec = -positive_voltage * initial_current
    reactive_initial: Vec = np.where((ac_q | ac_droop) & is_vsc, ac_target, 0.1)
    droop_first: BoolVec = c1 == ConverterControlType.Q_droop.idx()
    droop_percent: Vec = np.where(droop_first, data.control1_val_droop[indices], data.control2_val_droop[indices])
    if np.any(is_vsc & ac_droop & ((droop_percent == 0.0) | ~np.isfinite(droop_percent))):
        raise ValueError("VSC reactive droop must be finite and nonzero")
    else:
        pass
    droop_slope: Vec = np.zeros(n)
    np.divide(data.rates[indices] * 100.0, droop_percent * nc.Sbase, out=droop_slope,
              where=ac_droop & is_vsc)
    droop_vset: Vec = np.where(droop_first, data.control1_droop_val[indices], data.control2_droop_val[indices])
    droop_vmin: Vec = np.where(droop_first, data.control1_droop_val_min[indices], data.control2_droop_val_min[indices])
    droop_vmax: Vec = np.where(droop_first, data.control1_droop_val_max[indices], data.control2_droop_val_max[indices])
    pdc_first: BoolVec = c1 == ConverterControlType.Pdc_droop.idx()
    pdc_percent: Vec = np.where(pdc_first, data.control1_val_droop[indices], data.control2_val_droop[indices])
    if np.any(is_vsc & dc_droop & ((pdc_percent == 0.0) | ~np.isfinite(pdc_percent))):
        raise ValueError("VSC DC-power droop must be finite and nonzero")
    else:
        pass
    pdc_slope: Vec = np.zeros(n)
    np.divide(data.rates[indices] * 100.0, pdc_percent * nc.Sbase, out=pdc_slope,
              where=dc_droop & is_vsc)
    pdc_vset: Vec = np.where(pdc_first, data.control1_droop_val[indices], data.control2_droop_val[indices])
    pdc_vmin: Vec = np.where(pdc_first, data.control1_droop_val_min[indices], data.control2_droop_val_min[indices])
    pdc_vmax: Vec = np.where(pdc_first, data.control1_droop_val_max[indices], data.control2_droop_val_max[indices])
    pdc_pmin: Vec = np.where(pdc_first, data.control1_val_min[indices], data.control2_val_min[indices]) / nc.Sbase
    pdc_pmax: Vec = np.where(pdc_first, data.control1_val_max[indices], data.control2_val_max[indices]) / nc.Sbase
    ac.configure_coupled_dc(
        dc_bus_indices=dc_bus_indices, dc_bus_lookup=dc_bus_lookup, dc_branch_indices=dc_branch_indices,
        dc_converter_indices=dc_converter_indices, dc_conductance=dc_conductance,
        dc_converter_incidence=dc_converter_incidence, dc_positive_terminals=dc_positive_terminals,
        dc_exp_bus_local=dc_exp_bus_local, dc_exp_power=dc_exp_power, dc_exp_alpha=dc_exp_alpha,
        ac_buses=converter_ac, dc_free=dc_free, voltage_dc=voltage_dc,
        power_dc=power.real, current_dc=fixed_current.real, reactive_ac=reactive_initial,
        loss_constant=data.alpha1[indices], loss_linear=data.alpha2[indices], loss_quadratic=data.alpha3[indices],
        voltage_control=dc_v & is_vsc, dc_power_control=(dc_p | dc_droop) & is_vsc, control_target=active_target,
        converter_current=initial_current, active_ac=active_initial, ac_voltage_control=ac_v & is_vsc,
        reactive_target=ac_target, q_droop=ac_droop & is_vsc, q_droop_slope=droop_slope,
        q_droop_vset=droop_vset, q_droop_vmin=droop_vmin, q_droop_vmax=droop_vmax,
        pdc_droop=dc_droop & is_vsc, pdc_droop_slope=pdc_slope, pdc_droop_vset=pdc_vset,
        pdc_droop_vmin=pdc_vmin, pdc_droop_vmax=pdc_vmax, pdc_droop_pmin=pdc_pmin, pdc_droop_pmax=pdc_pmax,
        imax_active=imax_active & is_vsc, imax_reactive=imax_reactive & is_vsc,
        imax=data.rates[indices] / nc.Sbase, limit_eligible=is_vsc, full_nc=nc, logger=logger)
    return ac


def solve_coupled_acdc_3ph(problem: PfFullAcDc3Ph,
                           options: PowerFlowOptions, logger: Logger) -> Tuple[bool, float, int]:
    """Solve coupled AC/DC equations using the existing numerical solvers.

    :param problem: Compiled mixed converter system.
    :param options: Newton tolerance and iteration settings.
    :param logger: Diagnostic logger.
    :return: Convergence flag, maximum residual and accepted step count.
    :raises ValueError: If an unsupported solver type is requested.
    """
    problem.coupled_logger = logger
    problem.options = options
    if options.solver_type == SolverType.NR:
        sol: NumericPowerFlowResults = newton_raphson_fx(
            problem=problem,
            tol=options.tolerance,
            max_iter=options.max_iter,
            trust=options.trust_radius,
            verbose=options.verbose,
            logger=logger,
        )
    elif options.solver_type == SolverType.LM:
        sol = levenberg_marquardt_fx(
            problem=problem,
            tol=options.tolerance,
            max_iter=options.max_iter,
            verbose=options.verbose,
            logger=logger,
        )
    elif options.solver_type == SolverType.PowellDogLeg:
        sol = powell_fx(
            problem=problem,
            tol=options.tolerance,
            max_iter=options.max_iter,
            verbose=options.verbose,
            logger=logger,
        )
    else:
        raise ValueError(f"Unsupported solver type for coupled three-phase AC/DC: {options.solver_type}")
    return sol.converged, sol.norm_f, sol.iterations

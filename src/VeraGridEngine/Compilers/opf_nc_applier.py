# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0

from __future__ import annotations

import numpy as np
from types import SimpleNamespace
from typing import TYPE_CHECKING, Union
from VeraGridEngine.enumerations import (
    AvailableTransferMode,
    ConverterControlType,
    HvdcControlType,
    LccControlType,
    StudyResultsType,
    TapModuleControl,
    TapPhaseControl,
)

if TYPE_CHECKING:
    from VeraGridEngine.DataStructures.numerical_circuit import NumericalCircuit
    from VeraGridEngine.Simulations.NTC.ntc_results import OptimalNetTransferCapacityResults
    from VeraGridEngine.Simulations.NTC.ntc_ts_results import OptimalNetTransferCapacityTimeSeriesResults
    from VeraGridEngine.Simulations.OPF.opf_results import OptimalPowerFlowResults
    from VeraGridEngine.Simulations.OPF.opf_ts_results import OptimalPowerFlowTimeSeriesResults
    from VeraGridEngine.Simulations.Sddp.sddp_results import SddpResults

OpfResultTypes = Union[
    "OptimalPowerFlowResults",
    "OptimalPowerFlowTimeSeriesResults",
    "SddpResults",
]
NtcResultTypes = Union[
    "OptimalNetTransferCapacityResults",
    "OptimalNetTransferCapacityTimeSeriesResults",
]
OptimizationResultTypes = Union[OpfResultTypes, NtcResultTypes]


def get_opf_time_index(
    opf_results: OptimizationResultTypes,
    time_index: int | None,
    row_count: int,
) -> int:
    """
    Resolve a circuit time index against the OPF/NTC result row indices.

    :param opf_results: Time-series results.
    :param time_index: Circuit time index, or None for a single-row snapshot.
    :param row_count: Number of result rows.
    :return: Matching OPF row.
    """
    if time_index is None:
        if row_count != 1:
            raise ValueError("A snapshot cannot select from multiple OPF time steps")
        else:
            return 0
    elif opf_results.time_indices is not None:
        matches: np.ndarray = np.flatnonzero(opf_results.time_indices == time_index)
        if len(matches) == 0:
            raise ValueError("The OPF results do not contain the requested time step")
        else:
            return int(matches[0])
    elif time_index < 0 or time_index >= row_count:
        raise IndexError("OPF time index out of range")
    else:
        return time_index


def get_converter_opf_flow(
    opf_results: OptimizationResultTypes,
    time_index: int | None,
    converter_index: int,
) -> float:
    """
    Read one converter's active power flow from OPF/NTC results.

    :param opf_results: OPF or NTC results.
    :param time_index: Circuit time index, or None for snapshot.
    :param converter_index: Converter column index.
    :return: Converter AC active power flow (MW).
    """
    flows: np.ndarray = opf_results.vsc_Pf
    if flows.size == 0:
        return 0.0
    elif flows.ndim == 1:
        return float(flows[converter_index])
    elif flows.ndim != 2:
        raise ValueError("OPF converter results have an invalid shape")
    else:
        row: int = get_opf_time_index(opf_results, time_index, flows.shape[0])
        return float(flows[row, converter_index])


def _apply_converter_flows_from_1d(
    vsc_pf_1d: np.ndarray,
    nc: NumericalCircuit,
) -> None:
    """
    Apply a 1D array of converter active-power flows onto NumericalCircuit.

    :param vsc_pf_1d: 1D array of converter active-power flows (MW).
    :param nc: Target NumericalCircuit instance.
    :return: None.
    """
    i: int
    for i in range(nc.converter_data.nelm):
        flow_val: float = float(vsc_pf_1d[i])
        if nc.converter_data.lcc_mode[i] == 0:
            if nc.converter_data.control1_int[i] == ConverterControlType.Vm_dc.idx():
                nc.converter_data.control2_int[i] = ConverterControlType.Qac.idx()
                nc.converter_data.control2_val[i] = 0.0
                nc.converter_data.control2_bus_idx[i] = -1
                nc.converter_data.control2_branch_idx[i] = -1
            elif nc.converter_data.control2_int[i] == ConverterControlType.Vm_dc.idx():
                nc.converter_data.control1_int[i] = ConverterControlType.Qac.idx()
                nc.converter_data.control1_val[i] = 0.0
                nc.converter_data.control1_bus_idx[i] = -1
                nc.converter_data.control1_branch_idx[i] = -1
            else:
                nc.converter_data.control1_int[i] = ConverterControlType.Pac.idx()
                nc.converter_data.control1_val[i] = -flow_val
                nc.converter_data.control1_bus_idx[i] = -1
                nc.converter_data.control1_branch_idx[i] = -1
                nc.converter_data.control2_int[i] = ConverterControlType.Qac.idx()
                nc.converter_data.control2_val[i] = 0.0
                nc.converter_data.control2_bus_idx[i] = -1
                nc.converter_data.control2_branch_idx[i] = -1
        else:
            if nc.converter_data.lcc_control[i] != LccControlType.DcVoltage.idx():
                optimized_power: float = -flow_val
                if nc.converter_data.lcc_mode[i] * optimized_power < -1e-7:
                    raise ValueError(
                        f"{nc.converter_data.names[i]}: OPF converter flow reverses the LCC operating direction"
                    )
                else:
                    nc.converter_data.lcc_control[i] = LccControlType.DcPower.idx()
                    nc.converter_data.lcc_setpoint[i] = optimized_power
            else:
                pass


def _apply_converter_flows_to_nc(
    opf_results: OptimizationResultTypes,
    nc: NumericalCircuit,
    t_idx: int | None,
) -> None:
    """
    Apply VSC and LCC converter active-power flows from OPF/NTC results onto NumericalCircuit.

    :param opf_results: Result object exposing ``vsc_Pf`` and ``time_indices``.
    :param nc: Target NumericalCircuit instance.
    :param t_idx: Time index, or None for snapshot.
    :return: None.
    """
    vsc_pf: np.ndarray = opf_results.vsc_Pf
    if vsc_pf.size == 0:
        return
    elif vsc_pf.ndim == 1:
        _apply_converter_flows_from_1d(vsc_pf_1d=vsc_pf, nc=nc)
    elif vsc_pf.ndim == 2:
        row: int = get_opf_time_index(opf_results, t_idx, vsc_pf.shape[0])
        _apply_converter_flows_from_1d(vsc_pf_1d=vsc_pf[row, :], nc=nc)
    else:
        raise ValueError("OPF converter results have an invalid shape")


def _refresh_any_pf_control(nc: NumericalCircuit) -> None:
    """
    Recompute active_branch_data.any_pf_control after forcing tap controls to fixed.

    :param nc: Target NumericalCircuit instance.
    :return: None.
    """
    # Keep complete-support PF active only if converters or FACTS controls remain active.
    has_facts_control: bool = bool(
        np.any(
            (nc.active_branch_data.is_upfc
             | nc.active_branch_data.is_tcsc
             | nc.active_branch_data.is_sssc
             | nc.active_branch_data.is_ipfc)
            & (nc.passive_branch_data.active != 0)
        )
    )
    if nc.converter_data.nelm > 0 or has_facts_control:
        nc.active_branch_data.any_pf_control = True
    else:
        nc.active_branch_data.any_pf_control = False


def _apply_three_phase_load_shedding(nc: NumericalCircuit, shedding: np.ndarray) -> None:
    """Distribute an active-power shedding order across positive phase demands.

    :param nc: Compiled three-phase circuit.
    :param shedding: Device-ordered active-power reductions in MW.
    :return: None.
    """
    n_loads: int = len(shedding)
    star: np.ndarray = nc.load_data.S3_star[:4 * n_loads].reshape(n_loads, 4)
    delta: np.ndarray = nc.load_data.S3_delta[:4 * n_loads].reshape(n_loads, 4)
    floating: np.ndarray = nc.load_data.S3_floatingstar[:4 * n_loads].reshape(n_loads, 4)
    star_weight: np.ndarray = np.maximum(star[:, 1:].real, 0.0)
    delta_weight: np.ndarray = np.maximum(delta[:, 1:].real, 0.0)
    floating_weight: np.ndarray = np.maximum(floating[:, 1:].real, 0.0)
    total: np.ndarray = (star_weight.sum(axis=1) + delta_weight.sum(axis=1)
                         + floating_weight.sum(axis=1))
    factor: np.ndarray = np.divide(shedding, total, out=np.zeros_like(total), where=total > 0.0)
    reduction: np.ndarray = star_weight * factor[:, None]
    neutral: np.ndarray = star[:, 0] != 0.0
    star[:, 1:].real -= reduction
    star[:, 0] += np.where(neutral, reduction.sum(axis=1), 0.0)
    delta[:, 1:].real -= delta_weight * factor[:, None]
    floating[:, 1:].real -= floating_weight * factor[:, None]


def apply_opf_arrays_to_nc(
    opf_results: OpfResultTypes,
    nc: NumericalCircuit,
    t_idx: int | None,
) -> None:
    """
    Apply OPF dispatch, tap angles, load shedding, HVDC, and converter flows onto NumericalCircuit.

    :param opf_results: Snapshot or time-series OPF results object.
    :param nc: Target NumericalCircuit instance.
    :param t_idx: Time index, or None for snapshot.
    :return: None.
    """
    load_shed: np.ndarray = opf_results.load_shedding
    n_loads: int = load_shed.shape[-1] if load_shed.size > 0 else 0
    if n_loads > 0:
        if load_shed.ndim == 1:
            selected_shedding: np.ndarray = load_shed
        elif load_shed.ndim == 2:
            row_l: int = get_opf_time_index(opf_results, t_idx, load_shed.shape[0])
            selected_shedding = load_shed[row_l, :]
        else:
            raise ValueError("OPF load shedding has an invalid shape")
        nc.load_data.S[:n_loads] -= selected_shedding
        if nc.load_data.fixed_voltage is not None and np.any(selected_shedding):
            _apply_three_phase_load_shedding(nc, selected_shedding)
        else:
            pass
    else:
        pass

    if nc.generator_data.nelm > 0:
        gen_p: np.ndarray = opf_results.generator_power
        gen_shed: np.ndarray = opf_results.generator_shedding
        if gen_p.ndim == 2:
            row_g: int = get_opf_time_index(opf_results, t_idx, gen_p.shape[0])
            nc.generator_data.p[:] = gen_p[row_g, :] - gen_shed[row_g, :]
        else:
            nc.generator_data.p[:] = gen_p - gen_shed
    else:
        pass

    if nc.battery_data.nelm > 0:
        batt_p: np.ndarray = opf_results.battery_power
        if batt_p.ndim == 2:
            row_b: int = get_opf_time_index(opf_results, t_idx, batt_p.shape[0])
            nc.battery_data.p[:] = batt_p[row_b, :]
        else:
            nc.battery_data.p[:] = batt_p
    else:
        pass

    if nc.active_branch_data.nelm > 0:
        tap_angle: np.ndarray = opf_results.tap_angle
        if tap_angle.ndim == 1:
            selected_angle: np.ndarray = tap_angle
        else:
            row_t: int = get_opf_time_index(opf_results, t_idx, tap_angle.shape[0])
            selected_angle = tap_angle[row_t, :]
        if nc.load_data.fixed_voltage is not None:
            difference: np.ndarray = selected_angle - nc.active_branch_data.tap_angle
            if np.any(difference):
                rotation: np.ndarray = np.repeat(np.exp(1j * difference), 4)[:, None]
                nc.passive_branch_data.Yft3 *= rotation
                nc.passive_branch_data.Ytf3 *= np.conj(rotation)
            else:
                pass
        else:
            pass
        nc.active_branch_data.tap_angle[:] = selected_angle
        nc.active_branch_data.tap_phase_control_mode[:] = TapPhaseControl.fixed.idx()
        nc.active_branch_data.tap_module_control_mode[:] = TapModuleControl.fixed.idx()
    else:
        pass

    _refresh_any_pf_control(nc=nc)
    _apply_converter_flows_to_nc(opf_results=opf_results, nc=nc, t_idx=t_idx)

    if nc.hvdc_data.nelm > 0:
        hvdc_pf: np.ndarray = opf_results.hvdc_Pf
        nc.hvdc_data.control_mode_int[:] = HvdcControlType.type_1_Pset.idx()
        if hvdc_pf.ndim == 1:
            nc.hvdc_data.Pset[:] = hvdc_pf
        else:
            row_h: int = get_opf_time_index(opf_results, t_idx, hvdc_pf.shape[0])
            nc.hvdc_data.Pset[:] = hvdc_pf[row_h, :]
    else:
        pass


def resolve_ntc_time_row(
    ntc_results: OptimalNetTransferCapacityTimeSeriesResults,
    t_idx: int | None,
) -> int:
    """
    Resolve the result row index of an NTC time-series result at ``t_idx``.

    :param ntc_results: NTC time-series results object.
    :param t_idx: Circuit time index, or None for snapshot.
    :return: Matching row index in ``ntc_results``, or -1 if ``t_idx`` was not solved.
    """
    if t_idx is None:
        return 0
    else:
        pass

    solved: np.ndarray
    solved_rows: np.ndarray
    if ntc_results.clustering_results is not None:
        solved = np.asarray(ntc_results.clustering_results.time_indices, dtype=int)
        if len(ntc_results.inter_area_flows) == len(ntc_results.clustering_results.time_array):
            solved_rows = solved
        else:
            solved_rows = np.arange(len(solved), dtype=int)
    else:
        solved = np.asarray(ntc_results.time_indices, dtype=int)
        solved_rows = np.arange(len(solved), dtype=int)

    matches: np.ndarray = np.where(solved == int(t_idx))[0]
    if len(matches) > 0:
        return int(solved_rows[int(matches[0])])
    else:
        return -1


def apply_ntc_arrays_to_nc(
    ntc_results: NtcResultTypes,
    nc: NumericalCircuit,
    t_idx: int | None,
) -> None:
    """
    Apply NTC or NTC time-series results directly onto a NumericalCircuit.

    Splits bus injection changes across generators and loads using the transfer
    method weights, and fixes tap angles, converter flows, and HVDC setpoints.

    :param ntc_results: Snapshot or time-series NTC results object.
    :param nc: Target NumericalCircuit instance.
    :param t_idx: Time index, or None for snapshot.
    :return: None.
    """
    bus_change: np.ndarray
    phase_shift: np.ndarray
    hvdc_flow: np.ndarray
    vsc_flow: np.ndarray
    if ntc_results.study_results_type == StudyResultsType.NetTransferCapacity:
        bus_change = ntc_results.dSbus
        phase_shift = ntc_results.phase_shift
        hvdc_flow = ntc_results.hvdc_Pf
        vsc_flow = ntc_results.vsc_Pf
    elif ntc_results.study_results_type == StudyResultsType.NetTransferCapacityTimeSeries:
        row: int = resolve_ntc_time_row(ntc_results=ntc_results, t_idx=t_idx)
        if row < 0:
            return
        else:
            bus_change = ntc_results.dSbus[row, :]
            phase_shift = ntc_results.phase_shift[row, :]
            hvdc_flow = ntc_results.hvdc_Pf[row, :]
            vsc_flow = ntc_results.vsc_Pf[row, :]
    else:
        return

    transfer_method: AvailableTransferMode = ntc_results.transfer_method
    n_gen: int = nc.generator_data.nelm
    n_load: int = nc.load_data.nelm
    gen_injection: np.ndarray = nc.generator_data.p * nc.generator_data.active
    load_injection: np.ndarray = -np.real(nc.load_data.S) * nc.load_data.active
    battery_injection: np.ndarray = nc.battery_data.p * nc.battery_data.active

    # Balance the base operating point across generators before applying dSbus.
    imbalance: float = float(gen_injection.sum() + battery_injection.sum() + load_injection.sum())
    gen_total: float = float(gen_injection.sum())
    balanced_gen: np.ndarray = gen_injection.copy()
    if imbalance != 0.0 and gen_total != 0.0:
        balanced_gen -= gen_injection / gen_total * imbalance
    else:
        pass

    is_plain_load: np.ndarray = ~nc.load_data.is_static_generator
    gen_weight: np.ndarray = np.zeros(n_gen, dtype=float)
    load_weight: np.ndarray = np.zeros(n_load, dtype=float)
    if transfer_method == AvailableTransferMode.InstalledPower:
        gen_weight = nc.generator_data.pmax * nc.generator_data.active * nc.generator_data.dispatchable
    elif transfer_method == AvailableTransferMode.Generation:
        gen_weight = gen_injection
    elif transfer_method == AvailableTransferMode.Load:
        load_weight = np.where(is_plain_load, load_injection, 0.0)
    else:
        gen_weight = gen_injection
        load_weight = np.where(is_plain_load, -load_injection, 0.0)

    # Allocate each bus delta proportionally to participating devices at that bus.
    bus_weight: np.ndarray = (
        np.bincount(nc.generator_data.bus_idx, weights=gen_weight, minlength=nc.nbus)
        + np.bincount(nc.load_data.bus_idx, weights=load_weight, minlength=nc.nbus)
    )
    gen_bus_weight: np.ndarray = bus_weight[nc.generator_data.bus_idx]
    load_bus_weight: np.ndarray = bus_weight[nc.load_data.bus_idx]
    bus_change_mw: np.ndarray = np.real(np.asarray(bus_change, dtype=complex))
    gen_change: np.ndarray = np.divide(
        bus_change_mw[nc.generator_data.bus_idx] * gen_weight,
        gen_bus_weight,
        out=np.zeros(n_gen, dtype=float),
        where=gen_bus_weight != 0,
    )
    load_change: np.ndarray = np.divide(
        bus_change_mw[nc.load_data.bus_idx] * load_weight,
        load_bus_weight,
        out=np.zeros(n_load, dtype=float),
        where=load_bus_weight != 0,
    )

    if n_gen > 0:
        nc.generator_data.p[:] = np.where(nc.generator_data.active, balanced_gen, nc.generator_data.p) + gen_change
    else:
        pass

    if n_load > 0:
        nc.load_data.S[:] -= load_change
    else:
        pass

    if nc.active_branch_data.nelm > 0:
        nc.active_branch_data.tap_angle[:] = phase_shift
        nc.active_branch_data.tap_phase_control_mode[:] = TapPhaseControl.fixed.idx()
        nc.active_branch_data.tap_module_control_mode[:] = TapModuleControl.fixed.idx()
    else:
        pass

    _refresh_any_pf_control(nc=nc)
    _apply_converter_flows_from_1d(vsc_pf_1d=np.asarray(vsc_flow, dtype=float), nc=nc)

    if nc.hvdc_data.nelm > 0:
        nc.hvdc_data.control_mode_int[:] = HvdcControlType.type_1_Pset.idx()
        nc.hvdc_data.Pset[:] = hvdc_flow
    else:
        pass


def apply_opf_results_to_nc(
    opf_results: OptimizationResultTypes | SimpleNamespace | None,
    nc: NumericalCircuit,
    t_idx: int | None = None,
) -> None:
    """
    Apply solved OPF, SDDP, or NTC results onto NumericalCircuit by StudyResultsType.

    :param opf_results: Results object (or None).
    :param nc: Target NumericalCircuit instance.
    :param t_idx: Time index for time-series compilation, or None for snapshot.
    :return: None.
    """
    if opf_results is None:
        return
    elif isinstance(opf_results, SimpleNamespace):
        tap_angle: np.ndarray | None = opf_results.__dict__.get("tap_angle", None)
        if tap_angle is not None and nc.active_branch_data.nelm > 0:
            nc.active_branch_data.tap_angle[:] = tap_angle
            nc.active_branch_data.tap_phase_control_mode[:] = TapPhaseControl.fixed.idx()
            nc.active_branch_data.tap_module_control_mode[:] = TapModuleControl.fixed.idx()
            _refresh_any_pf_control(nc=nc)
        else:
            pass
        return
    else:
        pass

    res_tpe: StudyResultsType = opf_results.study_results_type
    if res_tpe == StudyResultsType.OptimalPowerFlow:
        apply_opf_arrays_to_nc(opf_results=opf_results, nc=nc, t_idx=t_idx)
    elif res_tpe == StudyResultsType.OptimalPowerFlowTimeSeries or res_tpe == StudyResultsType.Sddp:
        apply_opf_arrays_to_nc(opf_results=opf_results, nc=nc, t_idx=t_idx)
    elif res_tpe == StudyResultsType.NetTransferCapacity or res_tpe == StudyResultsType.NetTransferCapacityTimeSeries:
        apply_ntc_arrays_to_nc(ntc_results=opf_results, nc=nc, t_idx=t_idx)
    else:
        pass

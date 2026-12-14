# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations
import numpy as np
import time
from typing import TYPE_CHECKING
from VeraGridEngine.Compilers.Gslv.activation import pg
from VeraGridEngine.Compilers.Gslv.conversion import to_gslv
from VeraGridEngine.Compilers.opf_nc_applier import get_opf_time_index
from VeraGridEngine.Compilers.Gslv.Simulations.power_flow import get_gslv_pf_options
from VeraGridEngine.Devices.multi_circuit import MultiCircuit
from VeraGridEngine.Simulations.PowerFlow.power_flow_options import PowerFlowOptions
from VeraGridEngine.Simulations.PowerFlow3ph.power_flow_results_3ph import PowerFlowResults3Ph
from VeraGridEngine.basic_structures import ConvergenceReport, IntVec, Logger, StrVec

if TYPE_CHECKING:
    from VeraGridEngine.Simulations.OPF.opf_results import OptimalPowerFlowResults
    from VeraGridEngine.Simulations.OPF.opf_ts_results import OptimalPowerFlowTimeSeriesResults


def _opf_row(values: np.ndarray, opf: OptimalPowerFlowResults | OptimalPowerFlowTimeSeriesResults,
             time_index: int | None) -> np.ndarray:
    """Select an OPF result row using the source circuit's time indices.

    :param values: Snapshot vector or time-series matrix.
    :param opf: OPF result container with its original time indices.
    :param time_index: Source circuit time, or None for a snapshot.
    :return: One device-ordered vector.
    """
    if values.size == 0:
        return np.empty(0, dtype=float)
    elif values.ndim == 1:
        return values
    elif values.ndim == 2:
        return values[get_opf_time_index(opf, time_index, values.shape[0]), :]
    else:
        raise ValueError("OPF dispatch has an invalid shape")


def gslv_pf_3ph_opf_snapshot(gslv_grid: "pg.MultiCircuit", pf_options: "pg.PowerFlowOptions",
                             opf: OptimalPowerFlowResults | OptimalPowerFlowTimeSeriesResults,
                             native_index: int, source_index: int | None) -> "pg.NumericPowerFlowResults":
    """Apply OPF dispatch to the compiled native circuit and solve it.

    :param gslv_grid: Converted circuit with its selected timeline.
    :param pf_options: Native power-flow options.
    :param opf: Source OPF dispatch.
    :param native_index: Position in the converted circuit timeline.
    :param source_index: Corresponding original circuit time, or None.
    :return: Native three-phase snapshot.
    """
    nc: pg.NumericalCircuit = pg.compile(
        grid=gslv_grid, logger=pg.Logger(), t_idx=native_index,
        use_stored_guess=pf_options.use_stored_guess, control_remote_voltage=pf_options.control_remote_voltage,
        apply_temperature=pf_options.apply_temperature_correction,
        branch_tolerance_mode=pf_options.branch_impedance_tolerance_mode,
        control_taps_modules=pf_options.control_taps_modules, control_taps_phase=pf_options.control_taps_phase,
        fill_three_phase=True, scenario_idx=0, allow_svc_droop=True)
    nc.apply_opf_dispatch(
        _opf_row(opf.load_shedding, opf, source_index),
        _opf_row(opf.generator_power, opf, source_index) - _opf_row(opf.generator_shedding, opf, source_index),
        _opf_row(opf.battery_power, opf, source_index), _opf_row(opf.tap_angle, opf, source_index),
        _opf_row(opf.hvdc_Pf, opf, source_index), _opf_row(opf.vsc_Pf, opf, source_index))
    return pg.multi_island_pf_nc_3ph(nc, pf_options)


def gslv_pf_3ph(circuit: MultiCircuit,
                pf_opt: PowerFlowOptions,
                scn_idx: int,
                t_idx: int | None = None,
                logger: Logger | None = None,
                opf_results: OptimalPowerFlowResults | None = None) -> "pg.NumericPowerFlowResults":
    """
    Run one native GSLV three-phase power flow.

    :param circuit: VeraGrid circuit.
    :param pf_opt: VeraGrid power-flow options.
    :param t_idx: Optional VeraGrid time index to export as one sliced snapshot.
    :param logger: Optional execution logger.
    :param scn_idx: Stochastic scenario column selected for profile export.
    :param opf_results: Optional OPF dispatch to apply after compilation.
    :return: GSLV numeric three-phase results.
    """
    logger_obj: Logger
    pf_options = get_gslv_pf_options(pf_opt)
    snapshot_time_indices: IntVec | None

    if logger is None:
        logger_obj = Logger()
    else:
        logger_obj = logger

    if t_idx is None:
        snapshot_time_indices = None
    else:
        snapshot_time_indices = np.array([int(t_idx)], dtype=int)

    gslv_grid, _ = to_gslv(
        circuit=circuit,
        use_time_series=t_idx is not None,
        time_indices=snapshot_time_indices,
        override_branch_controls=not (pf_opt.control_taps_modules and pf_opt.control_taps_phase),
        opf_results=None,
        add_three_phase_data=True,
        scn_idx=scn_idx,
    )

    t0: float = time.time()
    if opf_results is None:
        results = pg.power_flow_3ph(grid=gslv_grid, options=pf_options, t_idx=0, logger=pg.Logger())
    else:
        results = gslv_pf_3ph_opf_snapshot(gslv_grid, pf_options, opf_results, 0, t_idx)
    logger_obj.add_info("gslv 3ph time", value=f"{(time.time() - t0)} s")
    return results


def gslv_pf_3ph_batch(circuit: MultiCircuit, pf_opt: PowerFlowOptions, scn_idx: int,
                      time_indices: IntVec, logger: Logger) -> "pg.PowerFlowTimeSeries3PhResults":
    """Export selected phase profiles once and solve the compact native timeline.

    :param circuit: VeraGrid circuit.
    :param pf_opt: Power-flow options.
    :param scn_idx: Source scenario column.
    :param time_indices: Source indices in requested output order.
    :param logger: Logger receiving timing information.
    :return: Native three-phase time-series results.
    """
    gslv_grid, _ = to_gslv(circuit=circuit, use_time_series=True, time_indices=time_indices,
                           override_branch_controls=not (pf_opt.control_taps_modules and pf_opt.control_taps_phase),
                           opf_results=None, add_three_phase_data=True, scn_idx=scn_idx)
    native_indices: list[int] = list(range(len(time_indices)))
    start: float = time.time()
    results: pg.PowerFlowTimeSeries3PhResults = pg.power_flow_3ph_time_series(
        grid=gslv_grid, options=get_gslv_pf_options(pf_opt), time_indices=native_indices, logger=pg.Logger())
    logger.add_info("gslv 3ph batch time", value=f"{(time.time() - start)} s")
    return results


def gslv_pf_3ph_opf_batch(circuit: MultiCircuit, pf_opt: PowerFlowOptions, scn_idx: int,
                          time_indices: IntVec, opf: OptimalPowerFlowTimeSeriesResults,
                          logger: Logger) -> list["pg.NumericPowerFlowResults"]:
    """Export one selected timeline and apply the matching OPF row at each time.

    :param circuit: Source circuit.
    :param pf_opt: Power-flow options.
    :param scn_idx: Source scenario column.
    :param time_indices: Source times in requested order, including duplicates.
    :param opf: OPF time-series results.
    :param logger: Timing log.
    :return: Solved native snapshots in requested order.
    """
    gslv_grid, _ = to_gslv(circuit=circuit, use_time_series=True, time_indices=time_indices,
                           override_branch_controls=not (pf_opt.control_taps_modules and pf_opt.control_taps_phase),
                           opf_results=None, add_three_phase_data=True, scn_idx=scn_idx)
    options: pg.PowerFlowOptions = get_gslv_pf_options(pf_opt)
    start: float = time.time()
    snapshots: list[pg.NumericPowerFlowResults] = []
    for position, time_index in enumerate(time_indices):
        snapshots.append(gslv_pf_3ph_opf_snapshot(gslv_grid, options, opf, position, int(time_index)))
    logger.add_info("gslv 3ph OPF-guided batch time", value=f"{(time.time() - start)} s")
    return snapshots


def translate_gslv_pf_3ph_results(grid: MultiCircuit,
                                  res: "pg.NumericPowerFlowResults") -> PowerFlowResults3Ph:
    """
    Translate one GSLV native three-phase result into VeraGrid's three-phase container.

    :param grid: Original VeraGrid circuit.
    :param res: GSLV three-phase numeric result.
    :return: VeraGrid three-phase power-flow results.
    """
    bus_names: StrVec = grid.get_bus_names()
    branch_names: StrVec = grid.get_branch_names(add_hvdc=False, add_vsc=False, add_switch=True)
    results = PowerFlowResults3Ph(
        n=3 * len(bus_names),
        m=3 * len(branch_names),
        n_hvdc=grid.get_hvdc_number(),
        n_vsc=grid.get_vsc_number(),
        n_gen=grid.get_generation_like_number(),
        n_batt=grid.get_batteries_number(),
        n_sh=grid.get_shunt_like_device_number(),
        n_load=grid.get_load_like_device_number(),
        bus_names=bus_names,
        branch_names=branch_names,
        hvdc_names=grid.get_hvdc_names(),
        vsc_names=grid.get_vsc_names(),
        gen_names=grid.get_generation_like_names(),
        batt_names=grid.get_battery_names(),
        sh_names=grid.get_shunt_like_devices_names(),
        load_names=grid.get_load_like_devices_names(),
        bus_types=np.ones(len(bus_names), dtype=int),
    )

    bus_idx: IntVec = np.arange(len(bus_names), dtype=int)
    branch_idx: IntVec = np.arange(len(branch_names), dtype=int)
    hvdc_idx: IntVec = np.arange(grid.get_hvdc_number(), dtype=int)
    vsc_idx: IntVec = np.arange(grid.get_vsc_number(), dtype=int)
    report: ConvergenceReport = ConvergenceReport()

    report.add(
        method=res.method,
        converged=bool(res.converged),
        error=float(res.norm_f),
        elapsed=float(res.elapsed),
        iterations=int(res.iterations),
    )

    results.apply_from_island(
        results=res,
        b_idx=bus_idx,
        br_idx=branch_idx,
        hvdc_idx=hvdc_idx,
        vsc_idx=vsc_idx,
    )
    results.convergence_reports.append(report)
    return results

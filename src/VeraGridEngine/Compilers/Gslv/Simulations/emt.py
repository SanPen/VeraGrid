# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from collections.abc import Mapping
import math
from pathlib import Path
import tempfile
from typing import Dict, List, Optional, Tuple

import numpy as np
import pandas as pd

from VeraGridEngine.Compilers.Gslv.activation import pg
from VeraGridEngine.Compilers.Gslv.conversion import to_gslv
from VeraGridEngine.Compilers.Gslv.Simulations.rms import (
    apply_var_factory_connections,
    block_to_gslv,
)
from VeraGridEngine.Devices.Events.emt_event import EmtEvent as VgEmtEvent
from VeraGridEngine.Devices.Events.emt_events_group import EmtEventsGroup
from VeraGridEngine.Devices.multi_circuit import MultiCircuit
from VeraGridEngine.Simulations.EMT.JMARTI_Sim.jmarti_model_data import JMartiFitBundle, JMartiRuntimeData
from VeraGridEngine.Simulations.EMT.ULM_Sim.ulm_model_data import UlmModelData
from VeraGridEngine.Simulations.EMT.emt_options import EmtOptions
from VeraGridEngine.Simulations.EMT.emt_results import EmtResults
from VeraGridEngine.Simulations.PowerFlow.power_flow_results import PowerFlowResults
from VeraGridEngine.Simulations.PowerFlow3ph.power_flow_results_3ph import PowerFlowResults3Ph
from VeraGridEngine.Utils.Symbolic.symbolic import Var
from VeraGridEngine.basic_structures import Logger, StrVec
from VeraGridEngine.enumerations import (
    DynamicEventTransitionType,
    DynamicIntegrationMethod,
    EmtInitializationMethod,
    EmtProblemTypes,
)


def _translate_ulm_lines(
        ulm_models: Mapping[str, UlmModelData] | None,
        omega_rad_s: float,
) -> List["pg.EmtUlmLineBinding"]:
    """
    Translate VeraGrid ULM line models into pygslv EmtUlmLineBinding entries.

    :param ulm_models: Optional ULM models keyed by branch idtag.
    :param omega_rad_s: Nominal angular frequency in rad/s.
    :return: List of pygslv EmtUlmLineBinding instances.
    """
    bindings: List["pg.EmtUlmLineBinding"] = list()
    if ulm_models is None or len(ulm_models) == 0:
        return bindings
    else:
        pass

    for _, model_data in ulm_models.items():
        pg_model = pg.UlmLineModel()
        pg_model.characteristic_direct_s = np.asarray(model_data.characteristic_direct_s, dtype=float)

        char_groups: List["pg.UlmPoleResidueGroup"] = list()
        for grp in model_data.characteristic_groups:
            pg_grp = pg.UlmPoleResidueGroup()
            pg_grp.delay_s = float(grp.delay_s)
            pg_grp.poles_s = np.asarray(grp.poles_s, dtype=np.complex128)
            pg_grp.residues = [np.asarray(mat, dtype=np.complex128) for mat in grp.residues]
            char_groups.append(pg_grp)
        pg_model.characteristic_groups = char_groups

        prop_groups: List["pg.UlmPoleResidueGroup"] = list()
        for grp in model_data.propagation_groups:
            pg_grp = pg.UlmPoleResidueGroup()
            pg_grp.delay_s = float(grp.delay_s)
            pg_grp.poles_s = np.asarray(grp.poles_s, dtype=np.complex128)
            pg_grp.residues = [np.asarray(mat, dtype=np.complex128) for mat in grp.residues]
            prop_groups.append(pg_grp)
        pg_model.propagation_groups = prop_groups

        pg_binding = pg.EmtUlmLineBinding()
        pg_binding.model = pg_model
        pg_binding.omega_rad_s = float(omega_rad_s)
        bindings.append(pg_binding)
    return bindings


def _translate_jmarti_lines(
        jmarti_models: Mapping[str, JMartiFitBundle | JMartiRuntimeData] | None,
        omega_rad_s: float,
) -> List["pg.EmtJMartiLineBinding"]:
    """
    Translate VeraGrid JMarti line models into pygslv EmtJMartiLineBinding entries.

    :param jmarti_models: Optional JMarti models keyed by branch idtag.
    :param omega_rad_s: Nominal angular frequency in rad/s.
    :return: List of pygslv EmtJMartiLineBinding instances.
    """
    bindings: List["pg.EmtJMartiLineBinding"] = list()
    if jmarti_models is None or len(jmarti_models) == 0:
        return bindings
    else:
        pass

    for _, raw_data in jmarti_models.items():
        if isinstance(raw_data, JMartiRuntimeData):
            pg_model = pg.JMartiLineModel()
            pg_model.tv = np.asarray(raw_data.tv, dtype=float)
            pg_model.ti = np.asarray(raw_data.ti, dtype=float)
            pg_modes: List["pg.JMartiModeData"] = list()
            for mode in raw_data.modes:
                pg_mode = pg.JMartiModeData()
                pg_mode.delay_s = float(mode.delay_s)
                pg_mode.yc_direct = float(mode.yc_direct)
                pg_mode.yc_poles = np.asarray(mode.yc_poles, dtype=np.complex128)
                pg_mode.yc_residues = np.asarray(mode.yc_residues, dtype=np.complex128)
                pg_mode.h_poles = np.asarray(mode.h_poles, dtype=np.complex128)
                pg_mode.h_residues = np.asarray(mode.h_residues, dtype=np.complex128)
                pg_modes.append(pg_mode)
            pg_model.modes = pg_modes
            pg_binding = pg.EmtJMartiLineBinding()
            pg_binding.model = pg_model
            pg_binding.omega_rad_s = float(omega_rad_s)
            bindings.append(pg_binding)
        else:
            pass
    return bindings


def get_gslv_emt_options(
        options: EmtOptions,
        ulm_models: Mapping[str, UlmModelData] | None = None,
        jmarti_models: Mapping[str, JMartiFitBundle | JMartiRuntimeData] | None = None,
        omega_rad_s: float = 2.0 * math.pi * 50.0,
) -> "pg.EmtOptions":
    """
    Translate VeraGrid EmtOptions into pygslv EmtOptions.

    :param options: VeraGrid EMT simulation options.
    :param ulm_models: Optional ULM models keyed by branch idtag.
    :param jmarti_models: Optional JMarti models keyed by branch idtag.
    :param omega_rad_s: Nominal angular frequency in rad/s.
    :return: Equivalent pygslv EmtOptions instance.
    """
    pg_opts = pg.EmtOptions()
    pg_opts.step = float(options.time_step)
    pg_opts.end_time = float(options.simulation_time)
    pg_opts.tolerance = float(options.tolerance)
    pg_opts.max_iterations = int(options.init_newton_max_iter)
    method_map: Dict[DynamicIntegrationMethod, "pg.EmtIntegrationMethod"] = {
        DynamicIntegrationMethod.DaeBackEuler: pg.EmtIntegrationMethod.BackwardEuler,
        DynamicIntegrationMethod.DaeTrapezoidal: pg.EmtIntegrationMethod.Trapezoidal,
        DynamicIntegrationMethod.DaeMidpoint: pg.EmtIntegrationMethod.Midpoint,
        DynamicIntegrationMethod.DaeBDF2: pg.EmtIntegrationMethod.Bdf2,
        DynamicIntegrationMethod.DaeAdaptiveBdf12: pg.EmtIntegrationMethod.AdaptiveBdf12,
        DynamicIntegrationMethod.DaeAdaptiveBdf15: pg.EmtIntegrationMethod.AdaptiveBdf15,
        DynamicIntegrationMethod.DaeContinuous: pg.EmtIntegrationMethod.Continuous,
        DynamicIntegrationMethod.OdeRungeKutta4: pg.EmtIntegrationMethod.OdeRungeKutta4,
        DynamicIntegrationMethod.OdeEuler: pg.EmtIntegrationMethod.OdeEuler,
    }
    pg_opts.integration_method = method_map.get(
        options.integration_method,
        pg.EmtIntegrationMethod.Trapezoidal,
    )
    pg_opts.use_pseudo_transient = options.initialization_method == EmtInitializationMethod.PseudoTransient
    if pg_opts.use_pseudo_transient:
        ptc_opts = pg.RmsPseudoTransientOptions()
        ptc_opts.dtau0 = float(options.init_ptc_dtau0)
        ptc_opts.dtau_min = float(options.init_ptc_dtau_min)
        ptc_opts.dtau_max = float(options.init_ptc_dtau_max)
        ptc_opts.max_steps = int(options.init_ptc_max_iter)
        ptc_opts.tolerance = float(options.init_newton_tol)
        ptc_opts.max_newton_iterations = int(options.init_newton_max_iter)
        pg_opts.pseudo_transient_options = ptc_opts
    else:
        pass
    pg_opts.ulm_lines = _translate_ulm_lines(ulm_models, omega_rad_s)
    pg_opts.jmarti_lines = _translate_jmarti_lines(jmarti_models, omega_rad_s)
    if options.problem_type == EmtProblemTypes.Multilinear:
        pg_opts.problem_type = pg.EmtProblemType.Multilinear
    else:
        pg_opts.problem_type = pg.EmtProblemType.CurrentBalance
    cache_dir: Path = Path(tempfile.gettempdir()) / "veragrid_gslv_emt_cache"
    cache_dir.mkdir(parents=True, exist_ok=True)
    pg_opts.cache_path = str(cache_dir / "emt_cache.sqlite")
    return pg_opts


def translate_emt_events_group(
        circuit: MultiCircuit,
        group: EmtEventsGroup,
        var_map: Dict[int, "pg.DynamicVariable"],
) -> List["pg.RmsEvent"]:
    """
    Translate one VeraGrid EmtEventsGroup into pygslv RmsEvent objects.

    :param circuit: VeraGrid MultiCircuit containing ``emt_events``.
    :param group: VeraGrid EMT events group.
    :param var_map: VeraGrid-uid-to-pygslv-DynamicVariable map.
    :return: List of pygslv RmsEvent instances.
    """
    pg_events: List["pg.RmsEvent"] = list()
    ev: VgEmtEvent
    for ev in circuit.emt_events:
        if ev.group is not None and ev.group.idtag == group.idtag:
            pg_var = var_map.get(ev.parameter.uid, None)
            if pg_var is not None:
                pg_ev = pg.RmsEvent()
                pg_ev.parameter = pg_var.signal
                pg_ev.time = float(ev.time)
                pg_ev.value = float(ev.value)
                pg_ev.force_step_alignment = bool(ev.force_step_alignment)
                if ev.transition_type == DynamicEventTransitionType.Ramp:
                    pg_ev.transition_type = pg.DynamicEventTransitionType.Ramp
                    if ev.end_time is not None:
                        pg_ev.end_time = float(ev.end_time)
                    else:
                        pass
                else:
                    pg_ev.transition_type = pg.DynamicEventTransitionType.Step
                pg_events.append(pg_ev)
            else:
                pass
        else:
            pass
    return pg_events


def prepare_gslv_emt_problem(
        circuit: MultiCircuit,
        pf_results_3ph: PowerFlowResults3Ph | None = None,
        pf_results: PowerFlowResults | None = None,
        t_idx: int | None = None,
        scn_idx: int = 0,
        logger: Logger | None = None,
) -> Tuple["pg.MultiCircuit", "pg.DaeBlock", Dict[int, float], Dict[int, "pg.DynamicVariable"], Dict[int, Var]]:
    """
    Convert a VeraGrid MultiCircuit, attach custom EMT models, and assemble + seed the pygslv EMT DAE.

    :param circuit: Source VeraGrid MultiCircuit.
    :param pf_results_3ph: Optional 3-phase power-flow results (unused when GSLV solves 3-phase PF).
    :param pf_results: Optional single-phase power-flow results.
    :param t_idx: Time step index or ``None`` for snapshot.
    :param scn_idx: Scenario index.
    :param logger: Optional diagnostic logger.
    :return: Tuple ``(gslv_grid, emt_system, bindings, var_map, vg_var_by_uid)``.
    """
    _ = (pf_results_3ph, pf_results, t_idx, logger)
    pg_logger = pg.Logger()
    gslv_grid, _ = to_gslv(
        circuit=circuit,
        use_time_series=False,
        scn_idx=scn_idx,
        add_three_phase_data=True,
    )

    pg_factory = pg.VarFactory()
    var_map: Dict[int, "pg.DynamicVariable"] = dict()
    vg_var_by_uid: Dict[int, Var] = dict()
    expr_cache: Dict[int, "pg.Expr"] = dict()
    block_cache: Dict[int, "pg.DaeBlock"] = dict()

    for gen_idx, vg_gen in enumerate(circuit.generators):
        if vg_gen.emt_model is not None and not vg_gen.emt_model.empty() and gen_idx < len(gslv_grid.generators):
            pg_block = block_to_gslv(
                vg_gen.emt_model, pg_factory, var_map, vg_var_by_uid, expr_cache, block_cache
            )
            pg.set_emt_injection_model(gslv_grid.generators[gen_idx], pg_block)
        else:
            pass

    for load_idx, vg_load in enumerate(circuit.loads):
        if vg_load.emt_model is not None and not vg_load.emt_model.empty() and load_idx < len(gslv_grid.loads):
            pg_block = block_to_gslv(
                vg_load.emt_model, pg_factory, var_map, vg_var_by_uid, expr_cache, block_cache
            )
            pg.set_emt_injection_model(gslv_grid.loads[load_idx], pg_block)
        else:
            pass

    apply_var_factory_connections(circuit.var_factory, pg_factory, var_map)

    nc = pg.compile(gslv_grid, pg_logger)
    pg_pf = pg.multi_island_pf_nc_3ph(nc)
    system = pg.assemble_emt_circuit(gslv_grid, pg_logger)
    omega: float = 2.0 * math.pi * float(circuit.fBase)
    seeded = pg.seed_emt_devices(gslv_grid, pg_pf, omega, 0.0)
    bindings = pg.initialize_emt_steady_state(system, seeded)
    return gslv_grid, system, bindings, var_map, vg_var_by_uid


def gslv_emt(
        circuit: MultiCircuit,
        options: EmtOptions,
        pf_results_3ph: PowerFlowResults3Ph | None = None,
        pf_results: PowerFlowResults | None = None,
        t_idx: int | None = None,
        scn_idx: int = 0,
        logger: Logger | None = None,
        jmarti_models: Mapping[str, JMartiFitBundle | JMartiRuntimeData] | None = None,
        ulm_models: Mapping[str, UlmModelData] | None = None,
) -> EmtResults:
    """
    Execute EMT time-domain simulation via pygslv and route results into VeraGrid EmtResults.

    :param circuit: VeraGrid MultiCircuit.
    :param options: EMT simulation options.
    :param pf_results_3ph: Optional 3-phase power-flow results.
    :param pf_results: Optional single-phase power-flow results.
    :param t_idx: Time step index or ``None`` for snapshot.
    :param scn_idx: Scenario index.
    :param logger: Optional diagnostic logger.
    :param jmarti_models: Optional JMarti line models keyed by branch idtag.
    :param ulm_models: Optional ULM line models keyed by branch idtag.
    :return: Populated VeraGrid EmtResults instance.
    """
    _, system, bindings, var_map, vg_var_by_uid = prepare_gslv_emt_problem(
        circuit=circuit,
        pf_results_3ph=pf_results_3ph,
        pf_results=pf_results,
        t_idx=t_idx,
        scn_idx=scn_idx,
        logger=logger,
    )
    omega_rad_s: float = 2.0 * math.pi * float(circuit.fBase)
    pg_opts = get_gslv_emt_options(
        options,
        ulm_models=ulm_models,
        jmarti_models=jmarti_models,
        omega_rad_s=omega_rad_s,
    )

    events_groups = circuit.emt_events_groups
    if events_groups is None or len(events_groups) == 0:
        events_groups = [EmtEventsGroup(name="default", active=True)]
    else:
        pass

    group_names: StrVec = np.array([g.name for g in events_groups], dtype=str)
    group_idtags: StrVec = np.array([str(g.idtag) for g in events_groups], dtype=str)
    has_event_group_results: np.ndarray = np.array([bool(g.active) for g in events_groups], dtype=bool)

    pg_signal_to_vg: Dict[int, Var] = dict()
    for vg_uid, pg_dyn_var in var_map.items():
        vg_var = vg_var_by_uid.get(vg_uid, None)
        if vg_var is not None:
            pg_signal_to_vg[pg_dyn_var.signal.uid] = vg_var
        else:
            pass

    first_events = translate_emt_events_group(circuit, events_groups[0], var_map)
    first_res = pg.run_emt_block(system, bindings, pg_opts, first_events)
    if not first_res.converged and logger is not None:
        logger.add_error("GSLV EMT failed", first_res.error)
    else:
        pass

    time_array_sec = np.asarray(first_res.time, dtype=float)
    time_array = pd.DatetimeIndex(pd.to_datetime(time_array_sec * 1e9))

    variables: List[Var] = list()
    uid2idx_vars: Dict[int, int] = dict()
    vars_glob_name2uid: Dict[str, int] = dict()
    for col_idx, pg_uid in enumerate(first_res.variable_uids):
        vg_var = pg_signal_to_vg.get(int(pg_uid), None)
        if vg_var is None:
            vg_var = Var(f"emt_var_{col_idx}")
        else:
            pass
        variables.append(vg_var)
        uid2idx_vars[vg_var.uid] = col_idx
        vars_glob_name2uid[f"{vg_var.name}_{col_idx}"] = vg_var.uid

    results = EmtResults(
        time_array=time_array,
        emt_events_group_names=group_names,
        emt_events_group_idtags=group_idtags,
        variables=variables,
        diff_variables=list(),
        uid2idx_vars=uid2idx_vars,
        uid2idx_diff=dict(),
        vars_glob_name2uid=vars_glob_name2uid,
        devices_vars_info=dict(),
        initial_parameter_value_maps=[dict() for _ in range(len(events_groups))],
        parameter_value_maps=[dict() for _ in range(len(events_groups))],
        has_event_group_results=has_event_group_results,
    )

    if len(time_array) > 0 and len(variables) > 0:
        results.values[:, :, 0] = np.asarray(first_res.values, dtype=float)
    else:
        pass
    results.well_initialized[0] = bool(first_res.converged)
    results.converged[0] = bool(first_res.converged)

    for g_idx in range(1, len(events_groups)):
        pg_events = translate_emt_events_group(circuit, events_groups[g_idx], var_map)
        g_res = pg.run_emt_block(system, bindings, pg_opts, pg_events)
        if g_res.converged and results.values.shape[0] == g_res.values.shape[0]:
            results.values[:, :, g_idx] = np.asarray(g_res.values, dtype=float)
        else:
            pass
        results.well_initialized[g_idx] = bool(g_res.converged)
        results.converged[g_idx] = bool(g_res.converged)
        if not g_res.converged and logger is not None:
            logger.add_error("GSLV EMT event group failed", g_res.error)
        else:
            pass

    return results

# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from typing import Dict, List

import numpy as np

from VeraGridEngine.Compilers.Gslv.activation import pg
from VeraGridEngine.Compilers.Gslv.Simulations.rms import (
    get_gslv_rms_options,
    prepare_gslv_rms_problem,
    translate_events_group,
)
from VeraGridEngine.Devices.Events.rms_events_group import RmsEventsGroup
from VeraGridEngine.Devices.multi_circuit import MultiCircuit
from VeraGridEngine.Simulations.PowerFlow.power_flow_results import PowerFlowResults
from VeraGridEngine.Simulations.Rms.rms_options import RmsOptions
from VeraGridEngine.Simulations.SmallSignalStabilityRms.small_signal_options import RmsSmallSignalStabilityOptions
from VeraGridEngine.Simulations.SmallSignalStabilityRms.small_signal_results import SmallSignalStabilityRmsResults
from VeraGridEngine.Utils.Symbolic.symbolic import Var
from VeraGridEngine.basic_structures import Logger


def gslv_small_signal_rms(
        circuit: MultiCircuit,
        rms_options: RmsOptions,
        sss_options: RmsSmallSignalStabilityOptions,
        pf_results: PowerFlowResults,
        logger: Logger | None = None,
) -> SmallSignalStabilityRmsResults:
    """
    Run RMS small-signal stability analysis via pygslv and route results into VeraGrid.

    :param circuit: VeraGrid MultiCircuit.
    :param rms_options: RMS options.
    :param sss_options: Small-signal options.
    :param pf_results: Power flow results.
    :param logger: Optional diagnostic logger.
    :return: Populated SmallSignalStabilityRmsResults instance.
    """
    _ = pf_results
    prep, var_map, vg_var_by_uid = prepare_gslv_rms_problem(circuit)

    events_group: RmsEventsGroup = RmsEventsGroup("simulation1")
    active_group_found: bool = False
    for declared_group in circuit.rms_events_groups:
        if declared_group.active and not active_group_found:
            events_group = declared_group
            active_group_found = True
        else:
            pass

    pg_events: List["pg.RmsEvent"] = translate_events_group(circuit, events_group, var_map)
    pre_rms_opts = get_gslv_rms_options(rms_options)
    pre_rms_opts.end_time = max(0.0, float(sss_options.ss_assessment_time))
    pre_rms_res = pg.run_rms(prep.block, prep.bindings, pre_rms_opts, pg_events)
    if not pre_rms_res.converged and logger is not None:
        logger.add_error("GSLV small-signal pre-RMS failed", pre_rms_res.error)
    else:
        pass

    eq_bindings: Dict[int, float] = dict(prep.bindings)
    if pre_rms_res.values.shape[0] > 0:
        for col_idx, pg_uid in enumerate(pre_rms_res.variable_uids):
            eq_bindings[int(pg_uid)] = float(pre_rms_res.values[-1, col_idx])
    else:
        pass

    ss_res = pg.run_small_signal_rms(prep.block, eq_bindings)

    if not ss_res.converged and logger is not None:
        logger.add_error("GSLV small-signal RMS failed", ss_res.error)
    else:
        pass

    pg_signal_to_vg: Dict[int, Var] = dict()
    for vg_uid, pg_dyn_var in var_map.items():
        vg_var = vg_var_by_uid.get(vg_uid, None)
        if vg_var is not None:
            pg_signal_to_vg[pg_dyn_var.signal.uid] = vg_var
        else:
            pass

    stat_vars: List[Var] = list()
    for idx, pg_uid in enumerate(ss_res.state_uids):
        vg_var = pg_signal_to_vg.get(int(pg_uid), None)
        if vg_var is None:
            vg_var = Var(f"state_{idx}")
        else:
            pass
        stat_vars.append(vg_var)

    n_modes: int = len(ss_res.modes)
    n_states: int = len(stat_vars)
    if n_modes > 0:
        damping_ratios = np.array([m.damping_ratio for m in ss_res.modes], dtype=float)
        conjugate_frequencies = np.array([m.frequency_hz for m in ss_res.modes], dtype=float)
        participation_factors = np.column_stack([np.asarray(m.participation_factors, dtype=float) for m in ss_res.modes])
    else:
        damping_ratios = np.empty(0, dtype=float)
        conjugate_frequencies = np.empty(0, dtype=float)
        participation_factors = np.empty((n_states, 0), dtype=float)

    return SmallSignalStabilityRmsResults(
        eigenvalues=np.asarray(ss_res.eigenvalues, dtype=np.complex128),
        right_eigenvectors=np.empty((n_states, n_modes), dtype=np.complex128),
        participation_factors=participation_factors,
        damping_ratios=damping_ratios,
        conjugate_frequencies=conjugate_frequencies,
        state_matrix=np.asarray(ss_res.state_matrix, dtype=float),
        stat_vars=stat_vars,
        algebraic_vars=list(),
    )

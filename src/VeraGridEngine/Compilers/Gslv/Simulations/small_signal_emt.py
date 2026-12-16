# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from typing import List, Union

import numpy as np

from VeraGridEngine.Compilers.Gslv.activation import pg
from VeraGridEngine.Compilers.Gslv.Simulations.emt import get_gslv_emt_options, prepare_gslv_emt_problem
from VeraGridEngine.Devices.multi_circuit import MultiCircuit
from VeraGridEngine.Simulations.EMT.emt_options import EmtOptions
from VeraGridEngine.Simulations.PowerFlow.power_flow_results import PowerFlowResults
from VeraGridEngine.Simulations.PowerFlow3ph.power_flow_results_3ph import PowerFlowResults3Ph
from VeraGridEngine.Simulations.SmallSignalStabilityEmt.small_signal_stability_emt_options import (
    SmallSignalStabilityEmtOptions,
)
from VeraGridEngine.Simulations.SmallSignalStabilityEmt.small_signal_stability_emt_results import (
    SmallSignalStabilityEmtResults,
)
from VeraGridEngine.Utils.Symbolic.symbolic import Var
from VeraGridEngine.basic_structures import Logger


def gslv_small_signal_emt(
        circuit: MultiCircuit,
        emt_options: EmtOptions,
        sss_options: SmallSignalStabilityEmtOptions,
        pf_results: Union[PowerFlowResults, PowerFlowResults3Ph, None] = None,
        logger: Logger | None = None,
) -> SmallSignalStabilityEmtResults:
    """
    Execute EMT Floquet small-signal stability analysis via pygslv and route results into VeraGrid.

    :param circuit: VeraGrid MultiCircuit.
    :param emt_options: EMT integration options.
    :param sss_options: EMT small-signal Floquet options.
    :param pf_results: Optional single-phase or 3-phase power-flow results.
    :param logger: Optional diagnostic logger.
    :return: Populated VeraGrid SmallSignalStabilityEmtResults instance.
    """
    pf_3ph: PowerFlowResults3Ph | None = pf_results if isinstance(pf_results, PowerFlowResults3Ph) else None
    pf_1ph: PowerFlowResults | None = pf_results if isinstance(pf_results, PowerFlowResults) else None
    _, system, bindings, var_map, vg_var_by_uid = prepare_gslv_emt_problem(
        circuit=circuit,
        pf_results_3ph=pf_3ph,
        pf_results=pf_1ph,
        logger=logger,
    )

    pg_signal_to_vg: dict[int, Var] = dict()
    for vg_uid, pg_dyn_var in var_map.items():
        vg_var = vg_var_by_uid.get(vg_uid, None)
        if vg_var is not None:
            pg_signal_to_vg[pg_dyn_var.signal.uid] = vg_var
        else:
            pass

    pg_opts = get_gslv_emt_options(emt_options)
    period_s: float = float(sss_options.target_period)
    if sss_options.ss_assessment_time > 0.0:
        pre_opts = get_gslv_emt_options(emt_options)
        pre_opts.end_time = float(sss_options.ss_assessment_time)
        pre_res = pg.run_emt(system, bindings, pre_opts, list())
        if pre_res.converged and pre_res.values.shape[0] > 0:
            for col_idx, pg_uid in enumerate(pre_res.variable_uids):
                bindings[int(pg_uid)] = float(pre_res.values[-1, col_idx])
        elif logger is not None:
            logger.add_error("GSLV small-signal EMT pre-simulation failed", pre_res.error)
        else:
            pass
    else:
        pass

    ss_res = pg.run_small_signal_emt(system, bindings, pg_opts, period_s)
    if not ss_res.converged and logger is not None:
        logger.add_error("GSLV small-signal EMT failed", ss_res.error)
    else:
        pass

    stat_vars: List[Var] = list()
    for idx, pg_uid in enumerate(ss_res.state_uids):
        vg_var = pg_signal_to_vg.get(int(pg_uid), None)
        if vg_var is None:
            vg_var = Var(f"emt_state_{idx}")
        else:
            pass
        stat_vars.append(vg_var)
    n_states: int = len(stat_vars)
    if ss_res.converged and n_states > 0:
        monodromy: np.ndarray = np.asarray(ss_res.monodromy_matrix, dtype=float)
        eigvals, right_vecs = np.linalg.eig(monodromy)
        left_vecs = np.linalg.inv(right_vecs).T.conj()
        multipliers = np.asarray(eigvals, dtype=np.complex128)
    else:
        multipliers = np.empty(0, dtype=np.complex128)
        right_vecs = np.empty((n_states, 0), dtype=np.complex128)
        left_vecs = np.empty((n_states, 0), dtype=np.complex128)

    return SmallSignalStabilityEmtResults(
        multipliers=multipliers,
        right_vecs=right_vecs,
        left_vecs=left_vecs,
        period=period_s,
        stat_vars=stat_vars,
    )

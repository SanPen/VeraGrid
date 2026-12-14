# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations
from VeraGridEngine.Compilers.Gslv.activation import (
    contingency_method_dict,
    pg,
)
from VeraGridEngine.Devices.multi_circuit import MultiCircuit
from VeraGridEngine.basic_structures import IntVec
from typing import TYPE_CHECKING, Union
from VeraGridEngine.Compilers.Gslv.conversion import to_gslv
from VeraGridEngine.Compilers.Gslv.Simulations.power_flow import get_gslv_pf_options

if TYPE_CHECKING:
    from VeraGridEngine.Simulations.ContingencyAnalysis.contingency_analysis_options import ContingencyAnalysisOptions
    from VeraGridEngine.Simulations.OPF.opf_results import OptimalPowerFlowResults


def gslv_contingencies_snapshot(
        circuit: MultiCircuit,
        con_opt: ContingencyAnalysisOptions,
        scn_idx: int,
        opf_results: Union[None, OptimalPowerFlowResults] = None,
) -> "pg.ContingencyResultsSnapshot":
    """
    GSLV power flow
    :param circuit: MultiCircuit instance
    :param con_opt: ContingencyAnalysisOptions
    :param opf_results: OptimalPowerFlowResults (optional)
    :param scn_idx: Required scenario identifier for this snapshot conversion.
    :return: GSLV Power flow results object
    """
    override_branch_controls = not (con_opt.pf_options.control_taps_modules and con_opt.pf_options.control_taps_phase)

    gslv_grid, _ = to_gslv(circuit,
                           use_time_series=False,
                           time_indices=None,
                           override_branch_controls=override_branch_controls,
                           opf_results=opf_results,
                           scn_idx=scn_idx)

    con_opt_gslv = pg.ContingencyAnalysisOptions(
        pf_options=get_gslv_pf_options(con_opt.pf_options),
        lin_options=pg.LinearAnalysisOptions(
            distribute_slack=con_opt.lin_options.distribute_slack,
            correct_values=con_opt.lin_options.correct_values,
            ptdf_threshold=con_opt.lin_options.ptdf_threshold,
            lodf_threshold=con_opt.lin_options.lodf_threshold,
        ),
        use_srap=con_opt.use_srap,
        srap_max_power=con_opt.srap_max_power,
        srap_top_n=con_opt.srap_top_n,
        srap_dead_band=con_opt.srap_deadband,
        srap_rever_to_nominal_rating=con_opt.srap_revert_to_nominal_rating,
        detailed_massive_report=con_opt.detailed_massive_report,
        contingency_dead_band=con_opt.contingency_deadband,
        contingency_method=contingency_method_dict[con_opt.contingency_method],
    )

    n_threads = 0  # max threads

    logger = pg.Logger()

    res = pg.run_contingencies_at(grid=gslv_grid,
                                  options=con_opt_gslv,
                                  n_threads=n_threads,
                                  t_idx=0,
                                  # logger=logger
                                  )

    return res


def gslv_contingencies_ts(circuit: MultiCircuit,
                          con_opt: ContingencyAnalysisOptions,
                          scn_idx: int,
                          time_series: bool = False,
                          time_indices: Union[IntVec, None] = None) -> "pg.ContingencyAnalysisResults":
    """
    GSLV power flow
    :param circuit: MultiCircuit instance
    :param con_opt: ContingencyAnalysisOptions
    :param time_series: Compile with VeraGrid time series?
    :param time_indices: Array of time indices
    :param scn_idx: Stochastic scenario column selected for profile export.
    :return: GSLV Power flow results object
    """
    override_branch_controls = not (con_opt.pf_options.control_taps_modules and con_opt.pf_options.control_taps_phase)

    gslv_grid, _ = to_gslv(circuit,
                           use_time_series=time_series,
                           time_indices=time_indices,
                           override_branch_controls=override_branch_controls,
                           opf_results=None,
                           scn_idx=scn_idx)

    con_opt_gslv = pg.ContingencyAnalysisOptions(
        pf_options=get_gslv_pf_options(con_opt.pf_options),
        lin_options=pg.LinearAnalysisOptions(
            distribute_slack=con_opt.lin_options.distribute_slack,
            correct_values=con_opt.lin_options.correct_values,
            ptdf_threshold=con_opt.lin_options.ptdf_threshold,
            lodf_threshold=con_opt.lin_options.lodf_threshold,
        ),
        use_srap=con_opt.use_srap,
        srap_max_power=con_opt.srap_max_power,
        srap_top_n=con_opt.srap_top_n,
        srap_dead_band=con_opt.srap_deadband,
        srap_rever_to_nominal_rating=con_opt.srap_revert_to_nominal_rating,
        detailed_massive_report=con_opt.detailed_massive_report,
        contingency_dead_band=con_opt.contingency_deadband,
        contingency_method=contingency_method_dict[con_opt.contingency_method],
    )

    gslv_time_indices: list[int]
    if time_series:
        # Profile export compacts requested source instants, so the native solver
        # must address the resulting local timeline rather than source indices.
        if time_indices is None:
            gslv_time_indices = [i for i in range(circuit.get_time_number())]
        else:
            gslv_time_indices = [i for i in range(len(time_indices))]
        n_threads = 0  # max threads
    else:
        gslv_time_indices = [0]
        n_threads = 1

    logger = pg.Logger()

    res = pg.run_contingencies(grid=gslv_grid,
                               options=con_opt_gslv,
                               n_threads=n_threads,
                               time_indices=gslv_time_indices,
                               logger=logger)

    return res

# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.  
# SPDX-License-Identifier: MPL-2.0

import numpy as np
from typing import Union, List

from VeraGridEngine.Devices.multi_circuit import MultiCircuit
from VeraGridEngine.Devices.Events.contingency_group import ContingencyGroup
from VeraGridEngine.Compilers.circuit_to_data import compile_numerical_circuit_at
from VeraGridEngine.Simulations.NTC.linear_analysis_for_ntc import (
    NtcLinearAnalysis,
    NtcLinearMultiContingencies,
)
from VeraGridEngine.Simulations.NTC.ntc_opf import run_linear_ntc_opf, NtcVars, has_pmode3_control
from VeraGridEngine.Simulations.NTC.ntc_driver import (
    OptimalNetTransferCapacityOptions,
    collect_contingency_group_device_names,
    collect_phase_shifter_indices,
    select_ntc_contingency_groups,
    get_ntc_operating_point_as_opf_results,
)
from VeraGridEngine.Simulations.OPF.opf_results import OptimalPowerFlowResults
from VeraGridEngine.Simulations.NTC.ntc_ts_results import OptimalNetTransferCapacityTimeSeriesResults
from VeraGridEngine.Simulations.driver_template import TimeSeriesDriverTemplate
from VeraGridEngine.Simulations.Clustering.clustering_results import ClusteringResults
from VeraGridEngine.basic_structures import Logger, IntVec
from VeraGridEngine.enumerations import SimulationTypes, AvailableTransferMode


def compute_topology_signature(branches: List,
                               switches: List,
                               trafos2w: List,
                               hvdc_lines: List,
                               vsc_devices: List,
                               time_step: int,
                               scn_idx: int) -> int:
    """
    Compute a hashable topology and converter-control signature at a given time step.

    Used by the time-series NTC driver to reuse precomputed PTDF/LODF and multi-contingency
    matrices across consecutive steps whose network topology and droop settings are identical.

    :param branches: List of circuit branches
    :param switches: List of circuit switches
    :param trafos2w: List of 2-winding transformers
    :param hvdc_lines: List of HVDC lines
    :param vsc_devices: List of VSC converters
    :param time_step: Time-series index to evaluate
    :param scn_idx: Scenario index
    :return: Integer hash representing the topology state
    """
    b_states = tuple(b.get_active_at(time_step, scn_idx) for b in branches)
    s_states = tuple(s.get_closed_at(time_step, scn_idx) for s in switches)
    t_taps = tuple(round(float(t.get_tap_module_at(time_step, scn_idx)), 4) for t in trafos2w)
    h_states = tuple((h.get_active_at(time_step, scn_idx), h.control_mode,
                      round(float(h.get_angle_droop_at(time_step, scn_idx)), 4)) for h in hvdc_lines)
    v_states = tuple((v.get_active_at(time_step, scn_idx), v.get_control1_at(time_step, scn_idx),
                      v.get_control2_at(time_step, scn_idx), round(float(v.get_control1_val_at(time_step, scn_idx)), 4))
                     for v in vsc_devices)
    return hash((b_states, s_states, t_taps, h_states, v_states))


class NtcOperatingPoints:
    """
    The operating points of an NTC time series, served one time step at a time as OPF results,
    so a power flow time series reproduces the NTC flows of every time step the NTC solved.
    """
    __slots__ = (
        "grid",
        "results",
        "transfer_method",
        "scn_idx",
        "rows",
    )

    def __init__(self,
                 grid: MultiCircuit,
                 results: OptimalNetTransferCapacityTimeSeriesResults,
                 transfer_method: AvailableTransferMode,
                 scn_idx: int) -> None:
        """
        Locate the results row of every time step the NTC solved.

        :param grid: circuit the NTC was solved on
        :param results: NTC time series results, with or without the clusters expanded
        :param transfer_method: transfer method of that NTC run
        :param scn_idx: Stochastic scenario column used to solve the NTC.
        """
        self.grid: MultiCircuit = grid
        self.results: OptimalNetTransferCapacityTimeSeriesResults = results
        self.transfer_method: AvailableTransferMode = transfer_method
        self.scn_idx: int = scn_idx

        # Only the solved steps hold an NTC solution
        solved: IntVec
        solved_rows: IntVec
        if results.clustering_results is not None:
            solved = np.asarray(results.clustering_results.time_indices, dtype=int)
            if len(results.inter_area_flows) == len(results.clustering_results.time_array):
                solved_rows = solved
            else:
                solved_rows = np.arange(len(solved), dtype=int)
        else:
            solved = np.asarray(results.time_indices, dtype=int)
            solved_rows = np.arange(len(solved), dtype=int)

        # row of the results for every time step, -1 where the NTC did not solve it
        self.rows: IntVec = np.full(grid.get_time_number(), -1, dtype=int)
        self.rows[solved] = solved_rows

    def get_at(self, t: int) -> OptimalPowerFlowResults | None:
        """
        NTC operating point of a time step.

        :param t: time step
        :return: OPF results holding the NTC operating point, or None where the NTC did not solve it
        """
        row: int = int(self.rows[t])
        if row < 0:
            return None
        else:
            return get_ntc_operating_point_as_opf_results(grid=self.grid,
                                                          t_idx=t,
                                                          scn_idx=self.scn_idx,
                                                          bus_change=self.results.dSbus[row, :],
                                                          phase_shift=self.results.phase_shift[row, :],
                                                          hvdc_flow=self.results.hvdc_Pf[row, :],
                                                          vsc_flow=self.results.vsc_Pf[row, :],
                                                          transfer_method=self.transfer_method)


class OptimalNetTransferCapacityTimeSeriesDriver(TimeSeriesDriverTemplate):
    __slots__ = (
        "options",
        "scn_idx",
        "unresolved_counter",
        "installed_alpha",
        "installed_alpha_n1",
    )

    tpe = SimulationTypes.OptimalNetTransferCapacityTimeSeries_run

    def __init__(self, grid: MultiCircuit,
                 options: OptimalNetTransferCapacityOptions,
                 time_indices: IntVec | None,
                 scn_idx: int,
                 clustering_results: Union[ClusteringResults, None] = None):
        """

        :param grid: MultiCircuit Object
        :param options: Optimal net transfer capacity options
        :param time_indices: time index to start (optional)
        :param clustering_results: ClusteringResults (optional)
        :param scn_idx: Stochastic scenario column to optimize.
        """
        TimeSeriesDriverTemplate.__init__(
            self,
            grid=grid,
            time_indices=time_indices,
            clustering_results=clustering_results)

        # Options to use
        self.options: OptimalNetTransferCapacityOptions = options
        self.scn_idx: int = scn_idx
        self.unresolved_counter = 0

        self.logger = Logger()

        self.results: Union[None, OptimalNetTransferCapacityTimeSeriesResults] = None

        self.installed_alpha = None
        self.installed_alpha_n1 = None

    def opf(self):
        """
        Run thread
        """

        self.report_progress(0)

        # Initialize results object
        self.results = OptimalNetTransferCapacityTimeSeriesResults(
            branch_names=self.grid.get_branch_names(add_hvdc=False, add_vsc=False, add_switch=True),
            bus_names=self.grid.get_bus_names(),
            hvdc_names=self.grid.get_hvdc_names(),
            vsc_names=self.grid.get_vsc_names(),
            contingency_group_names=self.grid.get_contingency_group_names(),
            time_array=self.grid.time_profile[self.time_indices],
            time_indices=self.time_indices,
            clustering_results=self.clustering_results,
            transmission_reliability_margin=self.options.transmission_reliability_margin,
            transfer_method=self.options.transfer_method,
        )
        self.results.phase_shifter_indices = collect_phase_shifter_indices(
            self.grid,
            scn_idx=self.scn_idx,
            time_indices=self.time_indices)
        self.results.consider_slacks = self.options.consider_slacks
        self.results.loading_threshold_to_report = self.options.loading_threshold_to_report

        contingency_groups_used: List[ContingencyGroup] = select_ntc_contingency_groups(
            self.grid, self.options.opf_options.contingency_groups_used)

        # Topological caching structures
        bus_dict = {bus: i for i, bus in enumerate(self.grid.buses)}
        areas_dict = {elm: i for i, elm in enumerate(self.grid.areas)}
        cached_topo_hash: int | None = None
        cached_ls: NtcLinearAnalysis | None = None
        cached_mctg: NtcLinearMultiContingencies | None = None

        branches: List = list(self.grid.get_branches())
        switches: List = list(self.grid.get_switches())
        trafos2w: List = list(self.grid.get_transformers2w())
        hvdc_lines: List = list(self.grid.get_hvdc())
        vsc_devices: List = list(self.grid.get_vsc())

        for t_idx, t in enumerate(self.time_indices):

            topo_hash: int = compute_topology_signature(
                branches=branches,
                switches=switches,
                trafos2w=trafos2w,
                hvdc_lines=hvdc_lines,
                vsc_devices=vsc_devices,
                time_step=int(t),
                scn_idx=self.scn_idx
            )
            if topo_hash != cached_topo_hash:
                # Topology changed (or initial step): compile circuit and compute PTDF & LODF
                nc_init = compile_numerical_circuit_at(
                    circuit=self.grid,
                    t_idx=t,
                    scn_idx=self.scn_idx,
                    bus_dict=bus_dict,
                    areas_dict=areas_dict,
                    logger=self.logger
                )
                cached_ls = NtcLinearAnalysis(
                    nc=nc_init,
                    distributed_slack=False,
                    correct_values=True,
                    converters_as_setpoint=True,
                    logger=self.logger
                )
                if self.options.consider_contingencies and len(contingency_groups_used) > 0:
                    has_pmode3 = has_pmode3_control(nc_init)
                    cached_mctg = NtcLinearMultiContingencies(
                        grid=self.grid,
                        contingency_groups_used=contingency_groups_used
                    )
                    cached_mctg.compute(
                        lin=cached_ls,
                        ptdf_threshold=self.options.lin_options.lodf_threshold,
                        lodf_threshold=self.options.lin_options.lodf_threshold,
                        with_corrective_converter_df=self.options.corrective_contingencies and not has_pmode3,
                        translate_dc_line_outages=not (self.options.corrective_contingencies and has_pmode3),
                        nc=nc_init
                    )
                else:
                    cached_mctg = None
                cached_topo_hash = topo_hash

            opf_vars, model = run_linear_ntc_opf(
                grid=self.grid,
                consider_slacks=self.options.consider_slacks,
                t=t,  # only one time index at a time
                scn_idx=self.scn_idx,
                solver_type=self.options.opf_options.mip_solver,
                zonal_grouping=self.options.opf_options.zonal_grouping,
                skip_generation_limits=self.options.skip_generation_limits,
                consider_contingencies=self.options.consider_contingencies,
                corrective_contingencies=self.options.corrective_contingencies,
                contingency_groups_used=contingency_groups_used,
                alpha_threshold=self.options.branch_exchange_sensitivity,
                lodf_threshold=self.options.lin_options.lodf_threshold,
                bus_a1_idx=self.options.sending_bus_idx,
                bus_a2_idx=self.options.receiving_bus_idx,
                transfer_method=self.options.transfer_method,
                monitor_only_sensitive_branches=self.options.use_branch_exchange_sensitivity,
                monitor_only_ntc_load_rule_branches=self.options.monitor_only_ntc_load_rule_branches,
                ntc_load_rule=self.options.branch_rating_contribution,
                include_hvdc_exchange_sensitivity=self.options.include_hvdc_exchange_sensitivity,
                logger=self.logger,
                progress_text=None,
                progress_func=None,
                verbose=self.options.opf_options.verbose,
                robust=self.options.opf_options.robust,
                mip_framework=self.options.opf_options.mip_framework,
                linear_analysis=cached_ls,
                multi_contingencies=cached_mctg,
                bus_dict=bus_dict,
                areas_dict=areas_dict
            )

            if t_idx == 0:
                # one time results
                self.results.rates = opf_vars.branch_vars.rates[0, :]
                self.results.contingency_rates = opf_vars.branch_vars.contingency_rates[0, :]
                self.results.sending_bus_idx = self.options.sending_bus_idx
                self.results.receiving_bus_idx = self.options.receiving_bus_idx
                self.results.inter_space_branches = opf_vars.branch_vars.inter_space_branches
                self.results.inter_space_hvdc = opf_vars.hvdc_vars.inter_space_hvdc
                self.results.inter_space_vsc = opf_vars.vsc_vars.inter_space_vsc
                self.results.contingency_group_device_names = collect_contingency_group_device_names(self.grid)

            self.results.voltage[t_idx, :] = opf_vars.get_voltages()[0, :]
            self.results.Sbus[t_idx, :] = opf_vars.bus_vars.Pinj[0, :]
            self.results.dSbus[t_idx, :] = opf_vars.bus_vars.delta_p[0, :]
            self.results.bus_shadow_prices[t_idx, :] = opf_vars.bus_vars.shadow_prices[0, :]

            self.results.nodal_balance[t_idx, :] = opf_vars.bus_vars.Pbalance[0, :]

            self.results.Sf[t_idx, :] = opf_vars.branch_vars.flows[0, :]
            self.results.St[t_idx, :] = -opf_vars.branch_vars.flows[0, :]

            self.results.load_shedding[t_idx, :] = opf_vars.bus_vars.load_shedding[0, :]
            self.results.overloads[t_idx, :] = (opf_vars.branch_vars.flow_slacks_pos[0, :]
                                                - opf_vars.branch_vars.flow_slacks_neg[0, :])

            self.results.loading[t_idx, :] = opf_vars.branch_vars.loading[0, :]
            self.results.phase_shift[t_idx, :] = opf_vars.branch_vars.tap_angles[0, :]

            self.results.alpha[t_idx, :] = opf_vars.branch_vars.alpha[0, :]
            self.results.monitor_logic[t_idx, :] = opf_vars.branch_vars.monitor_logic[0, :]
            self.results.worst_contingency_idx[t_idx, :] = opf_vars.branch_vars.worst_contingency_idx[0, :]
            self.results.worst_contingency_flow[t_idx, :] = opf_vars.branch_vars.worst_contingency_flow[0, :]
            self.results.worst_contingency_loading[t_idx, :] = opf_vars.branch_vars.worst_contingency_loading[0, :]
            self.results.alpha_n1_worst[t_idx, :] = opf_vars.branch_vars.alpha_n1_worst[0, :]
            # keep only the ties of rows the report can show
            for tie in opf_vars.branch_vars.worst_contingency_ties:
                tie_branch: int = tie[0]
                row_loading_pct: float = 100.0 * max(
                    float(opf_vars.branch_vars.worst_contingency_loading[0, tie_branch]),
                    abs(float(opf_vars.branch_vars.loading[0, tie_branch])))
                if (opf_vars.branch_vars.monitor_logic[0, tie_branch]
                        and row_loading_pct >= self.options.loading_threshold_to_report):
                    self.results.worst_contingency_ties.append((t_idx,) + tie)
                else:
                    pass  # the report never displays this branch

            # The time series only reads the relaxed rows back (total slack per step). Keeping every
            # admitted N-1 row instead grows the memory.
            for report_entry in opf_vars.branch_vars.contingency_flow_data:
                if abs(report_entry[4]) + abs(report_entry[5]) > 0.0:
                    self.results.contingency_flows_list.append((t_idx,) + tuple(report_entry[1:]))
                else:
                    pass  # the limit held without relaxation

            self.results.hvdc_Pf[t_idx, :] = opf_vars.hvdc_vars.flows[0, :]
            self.results.hvdc_loading[t_idx, :] = opf_vars.hvdc_vars.loading[0, :]

            self.results.vsc_Pf[t_idx, :] = opf_vars.vsc_vars.flows[0, :]
            self.results.vsc_loading[t_idx, :] = opf_vars.vsc_vars.loading[0, :]

            self.results.converged[t_idx] = opf_vars.acceptable_solution
            self.results.inter_area_flows[t_idx] = opf_vars.inter_area_flows[0]

            # The step results are copied, so release this step LP (several GB on national grids
            # with N-1) now; otherwise it stays alive while the next step builds its own
            del opf_vars, model

            # update progress bar
            self.report_progress2(t_idx, len(self.time_indices))

            if self.progress_text is not None:
                self.report_text('Optimal net transfer capacity at ' + str(self.grid.time_profile[t]))

            else:
                print('Optimal net transfer capacity at ' + str(self.grid.time_profile[t]))

            if self.is_cancel():
                return

        self.report_text('Done!')

    def run(self):
        """

        :return:
        """
        self.tic()
        self.report_text("Compiling and configuring...")

        self.opf()
        self.report_text('Done!')

        self.toc()

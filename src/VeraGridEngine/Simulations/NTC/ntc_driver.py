# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.  
# SPDX-License-Identifier: MPL-2.0

from typing import List, Tuple
import numpy as np
from VeraGridEngine.Devices.multi_circuit import MultiCircuit
from VeraGridEngine.Devices.Events.contingency_group import ContingencyGroup
from VeraGridEngine.Simulations.NTC.ntc_opf import run_linear_ntc_opf
from VeraGridEngine.Simulations.driver_template import SimulationDriverTemplate
from VeraGridEngine.Simulations.NTC.ntc_options import OptimalNetTransferCapacityOptions
from VeraGridEngine.Simulations.NTC.ntc_results import OptimalNetTransferCapacityResults
from VeraGridEngine.Simulations.OPF.opf_results import OptimalPowerFlowResults
from VeraGridEngine.Compilers.circuit_to_data import compile_numerical_circuit_at
from VeraGridEngine.DataStructures.numerical_circuit import NumericalCircuit
from VeraGridEngine.basic_structures import Logger
from VeraGridEngine.enumerations import SimulationTypes, TapPhaseControl, AvailableTransferMode
from VeraGridEngine.Devices.Parents.controllable_branch_parent import ControllableBranchParent
from VeraGridEngine.basic_structures import ObjVec, IntVec, BoolVec, Vec


def select_ntc_contingency_groups(grid: MultiCircuit,
                                  selected: List[ContingencyGroup]) -> List[ContingencyGroup]:
    """Resolve the same active contingency selection for both NTC drivers.

    :param grid: Circuit supplying the default contingency groups.
    :param selected: Explicit selection; an empty list selects all active groups.
    :return: Active groups in their original selection order.
    """
    candidates: List[ContingencyGroup]
    if len(selected) > 0:
        candidates = selected
    else:
        candidates = grid.get_contingency_groups()

    # Allocate once, filter by activity, and convert to the formulation's list API.
    group: ContingencyGroup
    active: BoolVec = np.fromiter((group.active for group in candidates), dtype=bool, count=len(candidates))
    groups: ObjVec = np.asarray(candidates, dtype=object)
    return list(groups[active])


def collect_phase_shifter_indices(grid: MultiCircuit,
                                  scn_idx: int,
                                  time_indices: IntVec | None = None) -> IntVec:
    """
    Select branches with phase-angle control in any simulated operating point.

    :param grid: circuit whose branch order matches the NTC results
    :param scn_idx: Stochastic scenario column to inspect.
    :param time_indices: simulated original time indices, or None for a snapshot
    :return: branch indices to expose in the control columns
    """
    # Use configuration rather than nonzero angles: an optimized angle can be zero.
    selected: np.ndarray = np.zeros(grid.get_branch_number(), dtype=bool)
    branch_index: int
    for branch_index, branch in enumerate(grid.get_branches()):
        if isinstance(branch, ControllableBranchParent):
            if time_indices is None:
                selected[branch_index] = branch.tap_phase_control_mode in (TapPhaseControl.Pf, TapPhaseControl.Pt)
            else:
                for time_index in time_indices:
                    mode: TapPhaseControl = branch.get_tap_phase_control_mode_at(
                        int(time_index), scn_idx=scn_idx)
                    selected[branch_index] |= mode in (TapPhaseControl.Pf, TapPhaseControl.Pt)
        else:
            pass
    return np.flatnonzero(selected)


def collect_contingency_group_device_names(grid: MultiCircuit) -> ObjVec:
    """
    Join the device names of every contingency that belongs to each group.

    The order matches ``grid.get_contingency_group_names()``. The report uses this
    string to make the outaged equipment visible next to the group name.

    :param grid: circuit that owns the contingency groups and contingency objects
    :return: object array of joined device names, one entry per group
    """
    groups = grid.get_contingency_groups()
    group_dict = grid.get_contingency_group_dict()
    n_g: int = len(groups)
    names: ObjVec = np.empty(n_g, dtype=object)
    i_g: int
    for i_g in range(n_g):
        cnt_list = group_dict.get(groups[i_g].idtag, None)
        if cnt_list is None:
            names[i_g] = ""
        else:
            parts: List[str] = list()
            i_c: int
            for i_c in range(len(cnt_list)):
                parts.append(cnt_list[i_c].device_name)
            names[i_g] = "; ".join(parts)
    return names


def get_ntc_operating_point_as_opf_results(grid: MultiCircuit,
                                           t_idx: int | None,
                                           scn_idx: int,
                                           bus_change: Vec,
                                           phase_shift: Vec,
                                           hvdc_flow: Vec,
                                           vsc_flow: Vec,
                                           transfer_method: AvailableTransferMode) -> OptimalPowerFlowResults:
    """
    Express one NTC operating point as OPF results, so a power flow reproduces its flows.

    The power flow takes OPF results through the "OPF results to power flow" option: the
    generators, batteries and load shedding set the injections, the angles fix the phase
    shifters and the HVDC and converter flows fix the links. The NTC stores its injection change
    per bus, so every bus change is split among the devices that carry it with the same weights
    the transfer method uses. Any split adds up to the bus change, which is all the flows see.

    :param grid: circuit the NTC was solved on
    :param t_idx: time step of the operating point, or None for the snapshot
    :param scn_idx: Stochastic scenario column of the operating point.
    :param bus_change: NTC injection change per bus (MW), real or complex
    :param phase_shift: NTC angle per branch (rad)
    :param hvdc_flow: NTC HVDC flows (MW)
    :param vsc_flow: NTC converter flows, leaving the DC side (MW)
    :param transfer_method: transfer method of that NTC run
    :return: snapshot shaped OPF results holding the NTC operating point
    """
    # the grid values at that time step, which the NTC started from
    nc: NumericalCircuit = compile_numerical_circuit_at(circuit=grid,
                                                        scn_idx=scn_idx,
                                                        t_idx=t_idx)

    # empty snapshot OPF results with the dimensions of the grid, filled below
    F: IntVec
    T: IntVec
    F, T = grid.get_branch_FT(add_vsc=False, add_hvdc=False, add_switch=True)
    F_hvdc: IntVec
    T_hvdc: IntVec
    F_hvdc, T_hvdc = grid.get_hvdc_FT()
    opf_results: OptimalPowerFlowResults = OptimalPowerFlowResults(
        bus_names=grid.get_bus_names(),
        branch_names=grid.get_branch_names(add_hvdc=False, add_vsc=False, add_switch=True),
        load_names=grid.get_load_names(),
        generator_names=grid.get_generator_names(),
        shunt_like_names=grid.get_shunt_like_devices_names(),
        battery_names=grid.get_battery_names(),
        hvdc_names=grid.get_hvdc_names(),
        vsc_names=grid.get_vsc_names(),
        bus_types=np.ones(grid.get_bus_number(), dtype=int),
        area_names=grid.get_area_names(),
        fluid_node_names=grid.get_fluid_node_names(),
        fluid_path_names=grid.get_fluid_path_names(),
        fluid_inj_names=grid.get_fluid_injection_names(),
        F=F,
        T=T,
        F_hvdc=F_hvdc,
        T_hvdc=T_hvdc,
        bus_area_indices=grid.get_bus_area_indices()
    )

    # per device transfer weights, with the signs get_transfer_power_scaling_per_bus uses
    gen_injection: Vec = nc.generator_data.p * nc.generator_data.active
    load_injection: Vec = -np.real(nc.load_data.S) * nc.load_data.active
    battery_injection: Vec = nc.battery_data.p * nc.battery_data.active

    # The NTC base is perfectly balanced (get_base_power). The generators absorb the imbalance in
    # proportion to their injection. Without this the power flow slack would take it instead.
    imbalance: float = float(gen_injection.sum() + battery_injection.sum() + load_injection.sum())
    gen_total: float = float(gen_injection.sum())
    balanced_gen: Vec = gen_injection.copy()
    if imbalance != 0.0 and gen_total != 0.0:
        balanced_gen -= gen_injection / gen_total * imbalance
    else:
        pass  # already balanced, or nothing generates (the NTC cannot run then)
    # Only the loads take the OPF load shedding in the power flow (get_load_data, where they come
    # first), so they carry the load side of every bus change. 
    n_load: int = opf_results.load_shedding.shape[0]
    load_bus_idx: IntVec = nc.load_data.bus_idx[:n_load]
    gen_weight: Vec = np.zeros(nc.generator_data.nelm)
    load_weight: Vec = np.zeros(n_load)
    if transfer_method == AvailableTransferMode.InstalledPower:
        gen_weight = nc.generator_data.pmax * nc.generator_data.active * nc.generator_data.dispatchable
    elif transfer_method == AvailableTransferMode.Generation:
        gen_weight = gen_injection
    elif transfer_method == AvailableTransferMode.Load:
        load_weight = load_injection[:n_load]
    else:
        gen_weight = gen_injection
        load_weight = -load_injection[:n_load]

    # share of every device in its bus change
    bus_weight: Vec = (np.bincount(nc.generator_data.bus_idx, weights=gen_weight, minlength=nc.nbus)
                       + np.bincount(load_bus_idx, weights=load_weight, minlength=nc.nbus))
    gen_bus_weight: Vec = bus_weight[nc.generator_data.bus_idx]
    load_bus_weight: Vec = bus_weight[load_bus_idx]
    bus_change_mw: Vec = np.real(np.asarray(bus_change, dtype=complex))
    gen_change: Vec = np.divide(bus_change_mw[nc.generator_data.bus_idx] * gen_weight, gen_bus_weight,
                                out=np.zeros(nc.generator_data.nelm), where=gen_bus_weight != 0)
    load_change: Vec = np.divide(bus_change_mw[load_bus_idx] * load_weight, load_bus_weight,
                                 out=np.zeros(n_load), where=load_bus_weight != 0)

    # fill the operating point into the arrays the results already hold
    opf_results.generator_power[:] = np.where(nc.generator_data.active, balanced_gen, nc.generator_data.p) + gen_change
    opf_results.battery_power[:] = nc.battery_data.p
    opf_results.load_shedding[:] = load_change
    opf_results.tap_angle[:] = phase_shift
    opf_results.hvdc_Pf[:] = hvdc_flow
    opf_results.vsc_Pf[:] = vsc_flow
    return opf_results


def apply_ntc_operating_point_to_circuit(grid: MultiCircuit,
                                         ntc_results: OptimalNetTransferCapacityResults,
                                         t_idx: int | None = None,
                                         transfer_method: AvailableTransferMode = AvailableTransferMode.InstalledPower) -> None:
    """
    Apply the solved NTC operating point directly to physical circuit devices.

    Updates the physical objects (generators, HVDC links, phase shifters) in the
    MultiCircuit so that direct AC power flow verification and saving preserve
    non-participating generators outside Area 1 and Area 2.

    :param grid: MultiCircuit instance to update in place
    :param ntc_results: Solved OptimalNetTransferCapacityResults
    :param t_idx: Optional time-series step index; None updates snapshot values
    :param transfer_method: Transfer allocation mode used to split multi-generator bus deltas
    :return: None
    """
    if ntc_results is None:
        return
    else:
        pass

    # 1. Update generators in participating areas
    bus_change = ntc_results.dSbus
    if bus_change is not None:
        bus_change_mw: Vec = np.real(np.asarray(bus_change, dtype=complex)).ravel()
        buses = list(grid.buses)
        bus_idx_map: dict = dict()
        for i, bus in enumerate(buses):
            bus_idx_map[bus] = i

        generators = list(grid.get_generators())
        gens_by_bus: dict[int, list] = dict()
        for g in generators:
            if g.active and g.bus in bus_idx_map:
                b_idx: int = bus_idx_map[g.bus]
                gen_list = gens_by_bus.get(b_idx, None)
                if gen_list is None:
                    gens_by_bus[b_idx] = [g]
                else:
                    gen_list.append(g)
            else:
                pass

        for b_idx, gens in gens_by_bus.items():
            if b_idx < len(bus_change_mw):
                delta_bus: float = float(bus_change_mw[b_idx])
                if abs(delta_bus) > 1e-6:
                    if len(gens) == 1:
                        g = gens[0]
                        if t_idx is None:
                            g.P += delta_bus
                        elif g.P_prof is not None and len(g.P_prof) > t_idx:
                            g.P_prof[t_idx] += delta_bus
                        else:
                            g.P += delta_bus
                    else:
                        if transfer_method == AvailableTransferMode.InstalledPower:
                            weights: Vec = np.array([max(0.0, float(g.Pmax)) for g in gens], dtype=float)
                        else:
                            weights = np.array([max(0.0, float(g.P)) for g in gens], dtype=float)

                        tot_w: float = float(weights.sum())
                        if tot_w > 0.0:
                            shares: Vec = weights / tot_w
                        else:
                            shares = np.ones(len(gens), dtype=float) / len(gens)

                        for g, share in zip(gens, shares):
                            delta_g: float = delta_bus * float(share)
                            if t_idx is None:
                                g.P += delta_g
                            elif g.P_prof is not None and len(g.P_prof) > t_idx:
                                g.P_prof[t_idx] += delta_g
                            else:
                                g.P += delta_g
                else:
                    pass
            else:
                pass
    else:
        pass

    # 2. Update HVDC set-points
    hvdc_flows = ntc_results.hvdc_Pf
    if hvdc_flows is not None:
        hvdc_flows_arr: Vec = np.asarray(hvdc_flows, dtype=float).ravel()
        hvdc_list = list(grid.get_hvdc())
        for i, hvdc in enumerate(hvdc_list):
            if i < len(hvdc_flows_arr):
                val: float = float(hvdc_flows_arr[i])
                if t_idx is None:
                    hvdc.Pset = val
                elif hvdc.Pset_prof is not None and len(hvdc.Pset_prof) > t_idx:
                    hvdc.Pset_prof[t_idx] = val
                else:
                    hvdc.Pset = val
            else:
                pass
    else:
        pass

    # 3. Update Phase Shifter tap angles (in radians)
    phase_shifts = ntc_results.phase_shift
    if phase_shifts is not None:
        phase_shifts_arr: Vec = np.asarray(phase_shifts, dtype=float).ravel()
        branches = list(grid.get_branches())
        for i, branch in enumerate(branches):
            if i < len(phase_shifts_arr) and isinstance(branch, ControllableBranchParent):
                val_ps: float = float(phase_shifts_arr[i])
                if t_idx is None:
                    branch.tap_phase = val_ps
                elif branch.tap_phase_prof is not None and len(branch.tap_phase_prof) > t_idx:
                    branch.tap_phase_prof[t_idx] = val_ps
                else:
                    branch.tap_phase = val_ps
            else:
                pass
    else:
        pass


class OptimalNetTransferCapacityDriver(SimulationDriverTemplate):
    __slots__ = (
        "options",
        "scn_idx",
        "all_solved",
    )

    name = 'Optimal net transfer capacity'
    tpe = SimulationTypes.OPF_NTC_run

    def __init__(self,
                 grid: MultiCircuit,
                 options: OptimalNetTransferCapacityOptions,
                 scn_idx: int):
        """
        PowerFlowDriver class constructor
        :param grid: MultiCircuit Object
        :param options: OptimalNetTransferCapacityOptions
        :param scn_idx: Stochastic scenario column to optimize.
        """
        SimulationDriverTemplate.__init__(self, grid=grid)

        # Options to use
        self.options: OptimalNetTransferCapacityOptions = options
        self.scn_idx: int = scn_idx

        self.all_solved = True

        self.logger = Logger()

    def get_steps(self) -> List[int]:
        """
        Get time steps list of strings
        """
        return list()

    def opf(self) -> OptimalNetTransferCapacityResults:
        """
        Run a power flow for every circuit
        @return: OptimalPowerFlowResults object
        """

        self.report_text('Compiling...')

        contingency_groups_used: List[ContingencyGroup] = select_ntc_contingency_groups(
            self.grid, self.options.opf_options.contingency_groups_used)

        if self.options.consider_contingencies:
            self.report_text(f'Formulating NTC OPF ({len(contingency_groups_used)} contingency groups)...')
        else:
            self.report_text('Formulating NTC OPF...')

        opf_vars, model = run_linear_ntc_opf(
            grid=self.grid,
            scn_idx=self.scn_idx,
            consider_slacks=self.options.consider_slacks,
            t=None,
            solver_type=self.options.opf_options.mip_solver,
            zonal_grouping=self.options.opf_options.zonal_grouping,
            skip_generation_limits=self.options.skip_generation_limits,
            consider_contingencies=self.options.consider_contingencies,
            corrective_contingencies=self.options.corrective_contingencies,
            contingency_groups_used=contingency_groups_used,
            lodf_threshold=self.options.lin_options.lodf_threshold,
            bus_a1_idx=self.options.sending_bus_idx,
            bus_a2_idx=self.options.receiving_bus_idx,
            transfer_method=self.options.transfer_method,
            monitor_only_ntc_load_rule_branches=self.options.monitor_only_ntc_load_rule_branches,
            alpha_threshold=self.options.branch_exchange_sensitivity,
            monitor_only_sensitive_branches=self.options.use_branch_exchange_sensitivity,
            ntc_load_rule=self.options.branch_rating_contribution,
            include_hvdc_exchange_sensitivity=self.options.include_hvdc_exchange_sensitivity,
            logger=self.logger,
            progress_text=self.report_text,
            progress_func=self.report_progress,
            verbose=self.options.opf_options.verbose,
            robust=self.options.opf_options.robust,
            mip_framework=self.options.opf_options.mip_framework
        )

        # pack the results
        self.results = OptimalNetTransferCapacityResults(
            bus_names=self.grid.get_bus_names(),
            branch_names=self.grid.get_branch_names(add_hvdc=False, add_vsc=False, add_switch=True),
            hvdc_names=self.grid.get_hvdc_names(),
            vsc_names=self.grid.get_vsc_names(),
            contingency_group_names=self.grid.get_contingency_group_names(),
            transmission_reliability_margin=self.options.transmission_reliability_margin,
            transfer_method=self.options.transfer_method,
        )

        self.results.phase_shifter_indices = collect_phase_shifter_indices(
            self.grid, scn_idx=self.scn_idx)
        self.results.voltage = opf_vars.get_voltages()[0, :]
        self.results.Sbus = opf_vars.bus_vars.Pinj[0, :]
        self.results.dSbus = opf_vars.bus_vars.delta_p[0, :]
        self.results.bus_shadow_prices = opf_vars.bus_vars.shadow_prices[0, :]

        self.results.nodal_balance = opf_vars.bus_vars.Pbalance[0, :]

        self.results.Sf = opf_vars.branch_vars.flows[0, :]
        self.results.St = -opf_vars.branch_vars.flows[0, :]

        self.results.load_shedding = opf_vars.bus_vars.load_shedding[0, :]
        self.results.overloads = (opf_vars.branch_vars.flow_slacks_pos[0, :]
                                  - opf_vars.branch_vars.flow_slacks_neg[0, :])

        self.results.loading = opf_vars.branch_vars.loading[0, :]
        self.results.phase_shift = opf_vars.branch_vars.tap_angles[0, :]
        self.results.rates = opf_vars.branch_vars.rates[0, :]
        self.results.contingency_rates = opf_vars.branch_vars.contingency_rates[0, :]
        self.results.alpha = opf_vars.branch_vars.alpha[0, :]
        self.results.monitor_logic = opf_vars.branch_vars.monitor_logic[0, :]
        self.results.contingency_flows_list = opf_vars.branch_vars.contingency_flow_data
        self.results.consider_slacks = self.options.consider_slacks
        self.results.loading_threshold_to_report = self.options.loading_threshold_to_report

        self.results.hvdc_Pf = opf_vars.hvdc_vars.flows[0, :]
        self.results.hvdc_loading = opf_vars.hvdc_vars.loading[0, :]

        self.results.vsc_Pf = opf_vars.vsc_vars.flows[0, :]
        self.results.vsc_loading = opf_vars.vsc_vars.loading[0, :]

        self.results.sending_bus_idx = self.options.sending_bus_idx
        self.results.receiving_bus_idx = self.options.receiving_bus_idx

        self.results.inter_space_branches = opf_vars.branch_vars.inter_space_branches
        self.results.inter_space_hvdc = opf_vars.hvdc_vars.inter_space_hvdc
        self.results.inter_space_vsc = opf_vars.vsc_vars.inter_space_vsc

        self.results.inter_area_flows = opf_vars.inter_area_flows[0]
        self.results.structural_inter_area_flows = opf_vars.structural_ntc[0]
        self.results.contingency_group_device_names = collect_contingency_group_device_names(self.grid)
        self.results.worst_contingency_idx = opf_vars.branch_vars.worst_contingency_idx[0, :]
        self.results.worst_contingency_flow = opf_vars.branch_vars.worst_contingency_flow[0, :]
        self.results.worst_contingency_loading = opf_vars.branch_vars.worst_contingency_loading[0, :]
        self.results.alpha_n1_worst = opf_vars.branch_vars.alpha_n1_worst[0, :]
        # keep only the ties of rows the report can show
        tie: Tuple[int, int, float, float, float]
        for tie in opf_vars.branch_vars.worst_contingency_ties:
            tie_branch: int = tie[0]
            row_loading_pct: float = 100.0 * max(
                float(opf_vars.branch_vars.worst_contingency_loading[0, tie_branch]),
                abs(float(opf_vars.branch_vars.loading[0, tie_branch])))
            if (opf_vars.branch_vars.monitor_logic[0, tie_branch]
                    and row_loading_pct >= self.options.loading_threshold_to_report):
                self.results.worst_contingency_ties.append((0,) + tie)
            else:
                pass  # the report never displays this branch

        self.results.converged = opf_vars.acceptable_solution

        if self.options.opf_options.report_formulation:
            self.results.report_text = model.model_as_string()

        self.report_text('Done!')

        return self.results

    def run(self) -> None:
        """
        Run this study
        """
        self.tic()
        self.report_text("Compiling and configuring...")

        self.opf()

        self.toc()

# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""SDDP driver with persistent native HiGHS stage models.

The production OPF formulation builds each template once, preserving the exact
VeraGrid model.  Subsequent SDDP state and cut solves bypass PuLP and update the
native HiGHS model in place.
"""
from __future__ import annotations

import datetime
from concurrent.futures import Future, ThreadPoolExecutor
from typing import Dict, List, Tuple, Union

import highspy
import numpy as np
import numpy.typing as npt
import pulp
from scipy.sparse import csc_matrix
from scipy.stats import t as student_t

from VeraGridEngine.Devices.multi_circuit import MultiCircuit
from VeraGridEngine.Devices.Injections.battery import Battery
from VeraGridEngine.Simulations.Clustering.clustering_results import ClusteringResults
from VeraGridEngine.Simulations.driver_template import TimeSeriesDriverTemplate
from VeraGridEngine.Simulations.OPF.Formulations.Linear.linear_opf_ts import OpfVars, run_linear_opf_ts
from VeraGridEngine.Simulations.OPF.Formulations.Linear.linear_opf_vars import get_time_increment_seconds
from VeraGridEngine.Simulations.Sddp.sddp_cut import (
    SddpCut, compute_cvar_weights, create_terminal_salvage_cut, evaluate_fcf_cuts, prune_dominated_cuts,
    select_level1_cuts,
)
from VeraGridEngine.Simulations.Sddp.sddp_options import SddpOptions
from VeraGridEngine.Simulations.Sddp.sddp_results import SddpResults
from VeraGridEngine.Utils.MIP.pulp_interface import PulpLpModel, get_model_constraint_items
from VeraGridEngine.basic_structures import IntVec, Vec, Mat, get_time_groups
from VeraGridEngine.enumerations import EngineType, MIPFramework, MIPSolvers, OpfDispatchMode, SddpCutSelection, SimulationTypes, TimeGrouping


def build_stage_slices(
    grid: MultiCircuit,
    time_indices: IntVec,
    grouping: TimeGrouping,
    stage_length: int = 0,
    stage_lengths: Union[List[int], None] = None,
) -> Tuple[List[IntVec], List[IntVec]]:
    """
    Partition the modeled time indices into contiguous SDDP stage slices.

    When ``stage_length > 0``, the horizon is partitioned into contiguous blocks of
    ``stage_length`` steps. Otherwise, when ``grouping == TimeGrouping.NoGrouping``, each
    individual time step becomes its own stage; for ``Daily``, ``Weekly``, ``Monthly``,
    or ``Hourly``, stages follow calendar boundaries via ``get_time_groups``.

    :param grid: MultiCircuit instance holding ``time_profile``.
    :param time_indices: Modeled global time indices.
    :param grouping: Selected TimeGrouping granularity.
    :param stage_length: Optional fixed number of time steps per stage (>0 overrides grouping).
    :param stage_lengths: Optional number of modeled time steps in each stage.
    :return: Tuple ``(stage_global_time_indices, stage_local_result_indices)``.
    """
    nt: int = len(time_indices)
    stage_global_list: List[IntVec] = list()
    stage_result_list: List[IntVec] = list()

    if nt == 0:
        return stage_global_list, stage_result_list
    else:
        pass

    if stage_lengths is not None:
        if any(length <= 0 for length in stage_lengths) or sum(stage_lengths) != nt:
            raise ValueError("SDDP stage lengths must be positive and cover every modeled time step")
        else:
            start_idx: int = 0
            for length in stage_lengths:
                end_idx: int = start_idx + length
                res_chunk: IntVec = np.arange(start_idx, end_idx, dtype=int)
                stage_result_list.append(res_chunk)
                stage_global_list.append(time_indices[res_chunk])
                start_idx = end_idx
            return stage_global_list, stage_result_list
    elif stage_length > 0:
        start_idx: int = 0
        while start_idx < nt:
            end_idx: int = min(nt, start_idx + stage_length)
            res_chunk: IntVec = np.arange(start_idx, end_idx, dtype=int)
            stage_result_list.append(res_chunk)
            stage_global_list.append(time_indices[res_chunk])
            start_idx = end_idx
        return stage_global_list, stage_result_list
    elif grouping == TimeGrouping.NoGrouping:
        idx: int
        for idx in range(nt):
            stage_result_list.append(np.array([idx], dtype=int))
            stage_global_list.append(np.array([int(time_indices[idx])], dtype=int))
        return stage_global_list, stage_result_list
    else:
        groups: List[int] = get_time_groups(
            t_array=grid.time_profile[time_indices],
            grouping=grouping,
        )
        n_bounds: int = len(groups)
        if n_bounds <= 1:
            res_idx: IntVec = np.arange(0, nt, dtype=int)
            stage_result_list.append(res_idx)
            stage_global_list.append(time_indices[res_idx])
            return stage_global_list, stage_result_list
        else:
            g_idx: int
            for g_idx in range(1, n_bounds):
                start_: int = int(groups[g_idx - 1])
                end_: int = int(groups[g_idx])
                if g_idx == n_bounds - 1:
                    res_slice: IntVec = np.arange(start_, end_ + 1, dtype=int)
                else:
                    res_slice = np.arange(start_, end_, dtype=int)

                if len(res_slice) > 0:
                    stage_result_list.append(res_slice)
                    stage_global_list.append(time_indices[res_slice])
                else:
                    pass
            return stage_global_list, stage_result_list


def build_stage_discount_map(stage_indices: List[IntVec], n_stages: int,
                             options: SddpOptions) -> Dict[Tuple[int, ...], float]:
    """Validate and map stage discounts to their global time indices.

    :param stage_indices: Global time indices for each stage.
    :param n_stages: Number of stages expected by the result container.
    :param options: Current SDDP options.
    :return: Discount factors keyed by stage time indices.
    """
    values: Vec = np.full(n_stages, options.discount_factor, dtype=float)
    if options.stage_discount_factors is not None:
        values = np.asarray(options.stage_discount_factors, dtype=float)
    else:
        pass
    if values.ndim != 1 or values.size != n_stages or np.any(~np.isfinite(values)) or np.any(values < 0.0):
        raise ValueError("SDDP stage discount factors must be finite, nonnegative, and match the stage count")
    else:
        pass
    return {tuple(int(index) for index in indices): float(values[stage])
            for stage, indices in enumerate(stage_indices)}


def get_initial_storage_states(grid: MultiCircuit) -> Tuple[Vec, Vec]:
    """
    Extract the initial battery stored energies (in MWh) and initial reservoir fluid levels (in m3)
    from the circuit devices.

    :param grid: MultiCircuit instance.
    :return: Tuple ``(energy_0_mwh, fluid_level_0_m3)``.
    """
    n_batt: int = grid.get_batteries_number()
    n_fluid: int = grid.get_fluid_nodes_number()

    energy_0: Vec = np.zeros(n_batt, dtype=float)
    b_idx: int
    for b_idx in range(n_batt):
        batt = grid.batteries[b_idx]
        energy_0[b_idx] = float(batt.soc_0) * float(batt.Enom)

    fluid_0: Vec = np.zeros(n_fluid, dtype=float)
    f_idx: int
    for f_idx in range(n_fluid):
        fnode = grid.fluid_nodes[f_idx]
        fluid_0[f_idx] = 1e6 * float(fnode.initial_level)

    return energy_0, fluid_0


def get_storage_bounds(grid: MultiCircuit) -> Tuple[Vec, Vec, Vec, Vec]:
    """
    Extract deliverable minimum and maximum storage bounds for all batteries (in MWh)
    and all fluid nodes (in m3).

    :param grid: MultiCircuit instance.
    :return: Tuple ``(batt_min_mwh, batt_max_mwh, fluid_min_m3, fluid_max_m3)``.
    """
    n_batt: int = grid.get_batteries_number()
    n_fluid: int = grid.get_fluid_nodes_number()

    batt_min: Vec = np.zeros(n_batt, dtype=float)
    batt_max: Vec = np.zeros(n_batt, dtype=float)
    b_idx: int
    for b_idx in range(n_batt):
        batt = grid.batteries[b_idx]
        enom: float = float(batt.Enom)
        batt_min[b_idx] = float(batt.min_soc) * enom
        batt_max[b_idx] = float(batt.max_soc) * enom

    fluid_min: Vec = np.zeros(n_fluid, dtype=float)
    fluid_max: Vec = np.zeros(n_fluid, dtype=float)
    f_idx: int
    for f_idx in range(n_fluid):
        fnode = grid.fluid_nodes[f_idx]
        min_lvl_m3: float = 1e6 * float(fnode.min_level)
        max_lvl_m3: float = 1e6 * float(fnode.max_level)
        fluid_min[f_idx] = max(min_lvl_m3, float(fnode.min_soc) * max_lvl_m3)
        fluid_max[f_idx] = min(max_lvl_m3, float(fnode.max_soc) * max_lvl_m3)

    return batt_min, batt_max, fluid_min, fluid_max


def build_scenario_transition_matrix(grid: MultiCircuit) -> Mat | None:
    """Build and validate the stage transition matrix from circuit devices.

    :param grid: Circuit containing ordered scenarios and their transition associations.
    :return: Transition matrix, or None for independent scenarios.
    """
    scenarios = grid.get_scenarios()
    if not any(len(scenario.transition_probabilities) for scenario in scenarios):
        return None
    else:
        scenario_indices: Dict[str, int] = {scenario.idtag: index for index, scenario in enumerate(scenarios)}
        matrix: Mat = np.zeros((len(scenarios), len(scenarios)), dtype=float)
        for from_idx, scenario in enumerate(scenarios):
            for association in scenario.transition_probabilities:
                if association.api_object is None:
                    raise ValueError("Scenario transition has no destination")
                else:
                    to_idx: int | None = scenario_indices.get(association.api_object.idtag, None)
                    if to_idx is None:
                        raise ValueError("Scenario transition references a scenario outside the circuit")
                    elif not np.isfinite(association.value) or not 0.0 <= association.value <= 1.0:
                        raise ValueError("Scenario transition probability must be between 0 and 1")
                    else:
                        matrix[from_idx, to_idx] = association.value
        if not np.allclose(matrix.sum(axis=1), 1.0, rtol=0.0, atol=1e-8):
            raise ValueError("Scenario transition probabilities must sum to 1 for each scenario")
        else:
            return matrix


def get_normalized_transition_matrix(
    transition_matrix: Union[Mat, None],
    base_probs: Vec,
) -> Tuple[bool, Mat]:
    """
    Validate and row-normalize an optional Markov scenario transition matrix.
    If ``transition_matrix`` is ``None`` or does not match ``(n_scn, n_scn)``,
    returns ``(False, P_iid)`` where every row of ``P_iid`` equals ``base_probs``.

    :param transition_matrix: Optional ``(n_scn, n_scn)`` matrix where row ``w`` gives ``P(w_next | w)``.
    :param base_probs: Normalized 1D scenario probability vector of shape ``(n_scn,)``.
    :return: Tuple ``(use_markov, normalized_matrix)``.
    """
    n_scn: int = int(base_probs.size)
    p_iid: Mat = np.tile(base_probs, (n_scn, 1))
    if transition_matrix is None:
        return False, p_iid
    else:
        mat: Mat = np.asarray(transition_matrix, dtype=float)
        if mat.ndim != 2 or mat.shape[0] != n_scn or mat.shape[1] != n_scn:
            return False, p_iid
        else:
            norm_mat: Mat = np.zeros((n_scn, n_scn), dtype=float)
            row_i: int
            for row_i in range(n_scn):
                row_vec: Vec = np.maximum(0.0, mat[row_i, :])
                row_sum: float = float(np.sum(row_vec))
                if row_sum <= 0.0:
                    norm_mat[row_i, :] = base_probs
                else:
                    norm_mat[row_i, :] = row_vec / row_sum
            return True, norm_mat


def get_normalized_scenario_probabilities(grid: MultiCircuit) -> Vec:
    """
    Extract and normalize the scenario probability vector from ``grid.scenarios``.

    :param grid: MultiCircuit instance.
    :return: Normalized 1D numpy array of scenario probabilities summing to 1.0.
    """
    n_scn: int = len(grid.scenarios)
    if n_scn <= 0:
        return np.ones(1, dtype=float)
    else:
        probs: Vec = np.zeros(n_scn, dtype=float)
        i: int
        for i in range(n_scn):
            probs[i] = float(grid.scenarios[i].probability)
        total_p: float = float(np.sum(probs))
        if not np.isfinite(total_p) or total_p <= 0.0 or np.any(probs < 0.0):
            raise ValueError("SDDP scenario probabilities must be nonnegative with a finite positive sum")
        else:
            return probs / total_p


def get_stage_initial_remaining_factors(
    grid: MultiCircuit,
    first_global_t_idx: int,
    scn_idx: int,
) -> Vec:
    """
    Compute the stored-fluid retention factor ``(1 - loss_factor) ** (dt_hours)`` at the first
    time step of a stage for every fluid node. This factor scales the water-balance dual at
    ``local_t = 0`` to obtain the exact derivative with respect to incoming ``fluid_level_0``.

    :param grid: MultiCircuit instance.
    :param first_global_t_idx: Global time index of the first step in the stage.
    :param scn_idx: Scenario index.
    :return: Vector of retention factors of shape ``(n_fluid_node,)``.
    """
    n_fluid: int = grid.get_fluid_nodes_number()
    factors: Vec = np.ones(n_fluid, dtype=float)
    if n_fluid == 0 or grid.time_profile is None:
        return factors
    else:
        dt_sec: float = get_time_increment_seconds(
            time_array=grid.time_profile,
            idx=first_global_t_idx,
        )
        dt_hours: float = dt_sec / 3600.0
        m: int
        for m in range(n_fluid):
            loss_factor: float = float(
                grid.fluid_nodes[m].get_loss_factor_at(first_global_t_idx, scn_idx)
            )
            factors[m] = max(0.0, 1.0 - loss_factor) ** dt_hours
        return factors


class SddpStageValues:
    """Storage states and duals needed by the SDDP training passes."""

    __slots__ = ("acceptable_solution", "fobj_value", "expected_future_cost", "battery_energy",
                 "fluid_level", "battery_dual", "fluid_dual")

    def __init__(self, acceptable_solution: bool, fobj_value: float, expected_future_cost: float,
                 battery_energy: Vec, fluid_level: Vec, battery_dual: Vec, fluid_dual: Vec) -> None:
        """Store the values used to propagate states and construct cuts.

        :param acceptable_solution: Whether the LP is optimal.
        :param fobj_value: LP objective value.
        :param expected_future_cost: Future cost variable value.
        :param battery_energy: Terminal battery energy in MWh.
        :param fluid_level: Terminal reservoir volumes in m3.
        :param battery_dual: Incoming battery balance duals.
        :param fluid_dual: Incoming water balance duals in currency/m3.
        :return: None.
        """
        self.acceptable_solution: bool = acceptable_solution
        self.fobj_value: float = fobj_value
        self.expected_future_cost: float = expected_future_cost
        self.battery_energy: Vec = battery_energy
        self.fluid_level: Vec = fluid_level
        self.battery_dual: Vec = battery_dual
        self.fluid_dual: Vec = fluid_dual


class CachedHighsStage:
    """Own one stage/scenario native HiGHS model and its mutable SDDP rows."""

    __slots__ = (
        "_grid",
        "_stage_time_indices",
        "_scenario_index",
        "_pulp_model",
        "_symbolic_vars",
        "_native_model",
        "_result_reader",
        "_fluid_initial_reference",
        "_fluid_base_rhs",
        "_fluid_volume_scale_m3",
        "_fluid_remaining_factors",
        "_battery_row_indices",
        "_fluid_row_indices",
        "_battery_terminal_columns",
        "_fluid_terminal_columns",
        "_theta_column",
        "_column_indices",
        "_applied_cuts",
        "_cut_rows",
        "_inactive_cut_rows",
        "_applied_feasibility_cuts",
    )

    def __init__(
        self,
        grid: MultiCircuit,
        stage_time_indices: IntVec,
        scenario_index: int,
        pulp_model: PulpLpModel,
        symbolic_vars: OpfVars,
        fluid_reference: Vec,
        applied_cuts: List[SddpCut],
        fluid_volume_scale_m3: float,
    ) -> None:
        """Capture one solved PuLP template and its native HiGHS representation.

        :param grid: Circuit that owns all static result-conversion data.
        :param stage_time_indices: Global time indices of this stage.
        :param scenario_index: Scenario column represented by this model.
        :param pulp_model: Solved PuLP model that owns the native HiGHS model.
        :param symbolic_vars: Symbolic OPF variables and constraints from the template.
        :param fluid_reference: Incoming fluid level used when building the template.
        :param applied_cuts: FCF cut rows already embedded in the initial template.
        :param fluid_volume_scale_m3: Physical m3 represented by one formulation state unit.
        :return: None.
        """
        self._grid: MultiCircuit = grid
        self._stage_time_indices: IntVec = np.array(stage_time_indices, dtype=int, copy=True)
        self._scenario_index: int = scenario_index
        self._pulp_model: PulpLpModel = pulp_model
        self._symbolic_vars: OpfVars = symbolic_vars
        self._native_model: highspy.Highs = pulp_model.model.solverModel
        self._result_reader: pulp.HiGHS = pulp.HiGHS(mip=False, msg=False)
        self._fluid_initial_reference: Vec = np.array(fluid_reference, dtype=float, copy=True)
        self._fluid_volume_scale_m3: float = fluid_volume_scale_m3
        if int(pulp.__version__.split(".")[0]) >= 4:
            exported_variables: List[pulp.LpVariable] = pulp_model.model.exported_variables()
        else:
            exported_variables = pulp_model.model.variables()
        self._column_indices: Dict[int, int] = {variable.id: index for index, variable in enumerate(exported_variables)}

        first_global_time: int = int(self._stage_time_indices[0])
        self._fluid_remaining_factors: Vec = get_stage_initial_remaining_factors(
            grid=grid,
            first_global_t_idx=first_global_time,
            scn_idx=scenario_index,
        )
        self._battery_row_indices: IntVec = self._get_battery_row_indices()
        self._fluid_row_indices: IntVec = self._get_fluid_row_indices()
        self._fluid_base_rhs: Vec = self._get_fluid_base_rhs()
        self._battery_terminal_columns: IntVec = self._get_terminal_columns(
            values=symbolic_vars.batt_vars.e,
        )
        self._fluid_terminal_columns: IntVec = self._get_terminal_columns(
            values=symbolic_vars.fluid_node_vars.current_level,
        )
        self._theta_column: int = self._get_theta_column()
        self._applied_cuts: List[SddpCut] = list(applied_cuts)
        constraints: Dict[str, pulp.LpConstraint] = dict(get_model_constraint_items(pulp_model.model))
        self._cut_rows: List[int] = [int(constraints[f"sddp_benders_cut_{i}"].id)
                                     for i in range(len(applied_cuts))]
        self._inactive_cut_rows: Dict[SddpCut, int] = dict()
        self._applied_feasibility_cuts: List[SddpCut] = list()

    def _get_battery_row_indices(self) -> IntVec:
        """Return native equality-row indices for the incoming battery state.

        :return: One row index per battery; inactive batteries have index -1.
        """
        count: int = self._symbolic_vars.nb
        indices: IntVec = np.full(count, -1, dtype=int)
        battery_index: int
        for battery_index in range(count):
            constraint = self._symbolic_vars.batt_vars.energy_balance[0, battery_index]
            if isinstance(constraint, pulp.LpConstraint):
                indices[battery_index] = int(constraint.id)
            else:
                pass
        return indices

    def _get_fluid_row_indices(self) -> IntVec:
        """Return native equality-row indices for the incoming reservoir state.

        :return: One row index per fluid node, or an empty vector when none exists.
        """
        count: int = self._symbolic_vars.n_fluid_node
        indices: IntVec = np.zeros(count, dtype=int)
        fluid_index: int
        for fluid_index in range(count):
            constraint = self._symbolic_vars.fluid_node_vars.water_balance[0, fluid_index]
            indices[fluid_index] = int(constraint.id)
        return indices

    def _get_fluid_base_rhs(self) -> Vec:
        """Capture immutable reservoir-balance RHS values from the template model.

        :return: Equality right-hand side per fluid node at the template state.
        """
        count: int = self._fluid_row_indices.size
        rhs_values: Vec = np.zeros(count, dtype=float)
        fluid_index: int
        for fluid_index in range(count):
            row_index: int = int(self._fluid_row_indices[fluid_index])
            status, lower, upper, _ = self._native_model.getRow(row_index)
            if status == highspy.HighsStatus.kOk and np.isclose(lower, upper):
                rhs_values[fluid_index] = float(lower)
            else:
                raise RuntimeError("Cached HiGHS stage found a non-equality fluid-state row.")
        return rhs_values

    def _get_terminal_columns(self, values: np.ndarray) -> IntVec:
        """Map terminal storage variables to native HiGHS column indices.

        :param values: Symbolic storage-variable matrix with time as its first axis.
        :return: Native column index per terminal storage state.
        """
        num_cols: int = int(self._native_model.getNumCol())
        count: int = int(values.shape[1])
        columns: IntVec = np.full(count, -1, dtype=int)
        terminal_time: int = int(values.shape[0] - 1)
        storage_index: int
        for storage_index in range(count):
            variable_object = values[terminal_time, storage_index]
            if isinstance(variable_object, pulp.LpVariable):
                col_idx: int = self._column_indices.get(variable_object.id, -1)
                if 0 <= col_idx < num_cols:
                    columns[storage_index] = col_idx
                else:
                    raise RuntimeError("Cached HiGHS stage could not map a storage variable column.")
            else:
                pass
        return columns

    def _get_theta_column(self) -> int:
        """Return the native FCF epigraph column, or -1 before cuts exist.

        :return: Native theta column index or -1 when this template has no FCF variable.
        """
        theta = self._symbolic_vars.future_cost_var
        theta_column: int = -1
        if isinstance(theta, pulp.LpVariable):
            col_idx: int = self._column_indices.get(theta.id, -1)
            if 0 <= col_idx < int(self._native_model.getNumCol()):
                theta_column = col_idx
            else:
                pass
        else:
            pass
        return theta_column

    def has_same_cut_prefix(self, cuts: List[SddpCut]) -> bool:
        """Check whether the current cut list only appends to this model's rows.

        :param cuts: Active SDDP cut family requested for the next solve.
        :return: True when native rows can be retained and only new rows are needed.
        """
        same_prefix: bool = len(cuts) >= len(self._applied_cuts)
        cut_index: int
        if same_prefix:
            for cut_index in range(len(self._applied_cuts)):
                if cuts[cut_index] is self._applied_cuts[cut_index]:
                    pass
                else:
                    same_prefix = False
                    break
        else:
            pass
        return same_prefix

    def remove_pruned_cuts(self, cuts: List[SddpCut], keep_inactive: bool = False) -> None:
        """Deactivate removed cut rows when the remaining cuts retain their order.

        :param cuts: Requested active cuts, possibly followed by new cuts.
        :param keep_inactive: Keep row indices for cuts that may be reactivated.
        :return: None.
        """
        requested_ids: set[int] = {id(cut) for cut in cuts}
        retained: List[SddpCut] = [cut for cut in self._applied_cuts if id(cut) in requested_ids]
        if len(cuts) > 0 and len(retained) <= len(cuts) and all(cuts[i] is cut for i, cut in enumerate(retained)):
            rows: List[int] = list()
            for cut, row in zip(self._applied_cuts, self._cut_rows):
                if id(cut) in requested_ids:
                    rows.append(row)
                else:
                    status: highspy.HighsStatus = self._native_model.changeRowBounds(row, -highspy.kHighsInf, highspy.kHighsInf)
                    if status != highspy.HighsStatus.kOk:
                        raise RuntimeError("HiGHS could not deactivate a pruned SDDP cut.")
                    else:
                        if keep_inactive:
                            self._inactive_cut_rows[cut] = row
                        else:
                            pass
            self._applied_cuts = retained
            self._cut_rows = rows
        else:
            pass

    def has_theta_variable(self) -> bool:
        """Report whether this template contains the FCF epigraph variable.

        :return: True when the native model can accept appended FCF cut rows.
        """
        return self._theta_column >= 0

    def training_values(self) -> SddpStageValues:
        """Read only the native primal and dual values needed for training.

        :return: Storage states, balance duals and objective values.
        """
        solution: highspy.HighsSolution = self._native_model.getSolution()
        battery_energy: Vec = np.zeros(self._battery_terminal_columns.size, dtype=float)
        fluid_level: Vec = np.zeros(self._fluid_terminal_columns.size, dtype=float)
        battery_dual: Vec = np.zeros(self._battery_row_indices.size, dtype=float)
        fluid_dual: Vec = np.zeros(self._fluid_row_indices.size, dtype=float)
        if self._native_model.getModelStatus() == highspy.HighsModelStatus.kOptimal:
            for i, column in enumerate(self._battery_terminal_columns):
                if column >= 0:
                    battery_energy[i] = solution.col_value[column] * float(self._grid.Sbase)
                else:
                    battery_energy[i] = float(self._symbolic_vars.batt_vars.e[-1, i]) * float(self._grid.Sbase)
            for i, column in enumerate(self._fluid_terminal_columns):
                if column >= 0:
                    fluid_level[i] = solution.col_value[column] * self._fluid_volume_scale_m3
                else:
                    fluid_level[i] = float(self._symbolic_vars.fluid_node_vars.current_level[-1, i]) * self._fluid_volume_scale_m3
            for i, row in enumerate(self._battery_row_indices):
                if row >= 0:
                    battery_dual[i] = solution.row_dual[row]
                else:
                    pass
            for i, row in enumerate(self._fluid_row_indices):
                fluid_dual[i] = solution.row_dual[row] / self._fluid_volume_scale_m3
            future_cost: float = solution.col_value[self._theta_column] if self._theta_column >= 0 else 0.0
        else:
            future_cost = 0.0
        return SddpStageValues(
            acceptable_solution=(self._native_model.getModelStatus() == highspy.HighsModelStatus.kOptimal
                                 and not self._pulp_model.model.isMIP()),
            fobj_value=float(self._native_model.getObjectiveValue()), expected_future_cost=future_cost,
            battery_energy=battery_energy, fluid_level=fluid_level,
            battery_dual=battery_dual, fluid_dual=fluid_dual,
        )

    def update_state(self, energy_0: Vec, fluid_level_0: Vec) -> None:
        """Update the incoming-storage equality rows without rebuilding the LP.

        :param energy_0: Current incoming battery energy in MWh.
        :param fluid_level_0: Current incoming reservoir volume in m3.
        :return: None.
        """
        sbase: float = float(self._grid.Sbase)
        battery_index: int
        for battery_index in range(self._battery_row_indices.size):
            rhs: float = float(energy_0[battery_index]) / sbase
            row_index: int = int(self._battery_row_indices[battery_index])
            if row_index >= 0:
                self._native_model.changeRowBounds(row_index, rhs, rhs)
            else:
                pass

        fluid_index: int
        for fluid_index in range(self._fluid_row_indices.size):
            row_index = int(self._fluid_row_indices[fluid_index])
            reference_delta: float = float(
                fluid_level_0[fluid_index] - self._fluid_initial_reference[fluid_index]
            )
            rhs = float(
                self._fluid_base_rhs[fluid_index]
                + self._fluid_remaining_factors[fluid_index]
                * reference_delta / self._fluid_volume_scale_m3
            )
            self._native_model.changeRowBounds(row_index, rhs, rhs)


    def append_cuts(self, cuts: List[SddpCut]) -> None:
        """Append new FCF rows to the persistent native model.

        :param cuts: Active cut family whose prefix already exists in the native model.
        :return: None.
        """
        if self._theta_column < 0 < len(cuts):
            raise RuntimeError("Cached HiGHS stage needs a rebuild before its first FCF cut.")
        else:
            pass

        cut_index: int
        for cut_index in range(len(self._applied_cuts), len(cuts)):
            cut: SddpCut = cuts[cut_index]
            old_row: int | None = self._inactive_cut_rows.get(cut, None)
            if old_row is not None:
                status: highspy.HighsStatus = self._native_model.changeRowBounds(
                    old_row, float(cut.lp_intercept), highspy.kHighsInf,
                )
                if status != highspy.HighsStatus.kOk:
                    raise RuntimeError("HiGHS could not reactivate an archived SDDP cut.")
                else:
                    del self._inactive_cut_rows[cut]
                self._cut_rows.append(old_row)
            else:
                indices: List[int] = [self._theta_column]
                coefficients: List[float] = [1.0]
                if cut.lp_pi_battery_pu.size == self._battery_terminal_columns.size:
                    battery_index: int
                    for battery_index in range(self._battery_terminal_columns.size):
                        column: int = int(self._battery_terminal_columns[battery_index])
                        slope: float = float(cut.lp_pi_battery_pu[battery_index])
                        if column >= 0 and slope != 0.0:
                            indices.append(column)
                            coefficients.append(-slope)
                        else:
                            pass
                else:
                    pass

                if cut.lp_pi_fluid.size == self._fluid_terminal_columns.size:
                    fluid_index: int
                    for fluid_index in range(self._fluid_terminal_columns.size):
                        column = int(self._fluid_terminal_columns[fluid_index])
                        slope = float(cut.lp_pi_fluid[fluid_index]) * self._fluid_volume_scale_m3
                        if column >= 0 and slope != 0.0:
                            indices.append(column)
                            coefficients.append(-slope)
                        else:
                            pass
                else:
                    pass

                self._native_model.addRow(
                    float(cut.lp_intercept), highspy.kHighsInf, len(indices),
                    np.asarray(indices, dtype=np.int32), np.asarray(coefficients, dtype=np.float64),
                )
                self._cut_rows.append(int(self._native_model.getNumRow()) - 1)
            self._applied_cuts.append(cut)

    def make_feasibility_cut(
        self,
        parent_stage: int,
        energy_0: Vec,
        fluid_level_0: Vec,
    ) -> Union[SddpCut, None]:
        """Construct a separating inequality from a HiGHS infeasibility ray.

        The returned cut evaluates to a positive value at the rejected state;
        all states feasible for this stage satisfy its value less than or equal
        to zero. It is independent of the future-cost epigraph variable.

        :param parent_stage: Stage whose terminal storage must satisfy the cut.
        :param energy_0: Rejected incoming battery energy in MWh.
        :param fluid_level_0: Rejected incoming reservoir level in m3.
        :return: Separating cut, or None if no reliable certificate is available.
        """
        status: highspy.HighsStatus
        exists: bool
        ray: Vec
        status, exists, ray = self._native_model.getDualRay()
        if status == highspy.HighsStatus.kWarning and exists:
            # HiGHS can finish constructing the ray on a second request.
            status, exists, ray = self._native_model.getDualRay()
        else:
            pass
        cut: Union[SddpCut, None] = None
        if status == highspy.HighsStatus.kOk and exists:
            lp: highspy.HighsLp = self._native_model.getLp()
            matrix: csc_matrix = csc_matrix(
                (lp.a_matrix_.value_, lp.a_matrix_.index_, lp.a_matrix_.start_),
                shape=(lp.num_row_, lp.num_col_),
            )
            column_ray: Vec = np.asarray(matrix.transpose() @ ray).ravel()
            row_lower: Vec = np.asarray(lp.row_lower_, dtype=float)
            row_upper: Vec = np.asarray(lp.row_upper_, dtype=float)
            col_lower: Vec = np.asarray(lp.col_lower_, dtype=float)
            col_upper: Vec = np.asarray(lp.col_upper_, dtype=float)
            active_rows: npt.NDArray[np.bool_] = ray != 0.0
            active_cols: npt.NDArray[np.bool_] = column_ray != 0.0
            selected_rows: Vec = np.where(ray[active_rows] > 0.0,
                                          row_lower[active_rows], row_upper[active_rows])
            selected_cols: Vec = np.where(column_ray[active_cols] > 0.0,
                                          col_upper[active_cols], col_lower[active_cols])
            if np.all(np.isfinite(selected_rows)) and np.all(np.isfinite(selected_cols)):
                violation: float = float(np.dot(ray[active_rows], selected_rows)
                                         - np.dot(column_ray[active_cols], selected_cols))
                if violation > 1e-7:
                    # Incoming battery rows use per-unit energy; fluid RHS uses scaled volume.
                    battery_slopes: Vec = np.zeros(self._battery_row_indices.size, dtype=float)
                    present_batteries: npt.NDArray[np.bool_] = self._battery_row_indices >= 0
                    battery_slopes[present_batteries] = ray[self._battery_row_indices[present_batteries]]
                    fluid_slopes: Vec = (ray[self._fluid_row_indices] * self._fluid_remaining_factors
                                         / self._fluid_volume_scale_m3)
                    cut = SddpCut(
                        stage_idx=parent_stage, iteration=0, trial_idx=0,
                        sbase=float(self._grid.Sbase), expected_lp_cost=violation,
                        lp_pi_battery_pu=battery_slopes, lp_pi_fluid=fluid_slopes,
                        trial_battery_energy_mwh=energy_0, trial_fluid_level_m3=fluid_level_0,
                    )
                else:
                    pass
            else:
                pass
        else:
            pass
        return cut

    def append_feasibility_cuts(self, cuts: List[SddpCut]) -> None:
        """Constrain outgoing storage with newly discovered feasibility cuts.

        :param cuts: Cuts already applied to the model followed by any new cuts.
        :return: None.
        """
        for cut_index in range(len(self._applied_feasibility_cuts), len(cuts)):
            cut: SddpCut = cuts[cut_index]
            indices: List[int] = list()
            coefficients: List[float] = list()
            for battery_index in range(self._battery_terminal_columns.size):
                column: int = int(self._battery_terminal_columns[battery_index])
                slope: float = float(cut.lp_pi_battery_pu[battery_index])
                if column >= 0 and slope != 0.0:
                    indices.append(column)
                    coefficients.append(slope)
                else:
                    pass
            for fluid_index in range(self._fluid_terminal_columns.size):
                column = int(self._fluid_terminal_columns[fluid_index])
                slope = float(cut.lp_pi_fluid[fluid_index]) * self._fluid_volume_scale_m3
                if column >= 0 and slope != 0.0:
                    indices.append(column)
                    coefficients.append(slope)
                else:
                    pass
            self._native_model.addRow(
                -highspy.kHighsInf, -float(cut.lp_intercept), len(indices),
                np.asarray(indices, dtype=np.int32), np.asarray(coefficients, dtype=np.float64),
            )
            self._applied_feasibility_cuts.append(cut)

    def solve(self, training: bool = False) -> OpfVars | SddpStageValues:
        """Solve the persistent model and read the values needed by the caller.

        :param training: Read only storage states, duals and objective values.
        :return: Training values or fully populated OPF variables.
        """
        self._native_model.run()
        status = self._native_model.getModelStatus()
        if status != highspy.HighsModelStatus.kOptimal:
            # A reused basis can fail numerically; retry from scratch before interpreting the status.
            self._native_model.clearSolver()
            self._native_model.run()
            status = self._native_model.getModelStatus()
        else:
            pass
        if training:
            return self.training_values()
        else:
            pass
        self._symbolic_vars.acceptable_solution = status == highspy.HighsModelStatus.kOptimal
        self._symbolic_vars.fobj_value = float(self._native_model.getObjectiveValue())
        self._result_reader.findSolutionValues(self._pulp_model.model)

        values: OpfVars = self._symbolic_vars.get_values(
            Sbase=float(self._grid.Sbase),
            model=self._pulp_model,
            gen_emissions_rates_matrix=self._grid.get_gen_emission_rates_sparse_matrix(),
            gen_fuel_rates_matrix=self._grid.get_gen_fuel_rates_sparse_matrix(),
            gen_tech_shares_matrix=self._grid.get_gen_technology_connectivity_matrix(),
            batt_tech_shares_matrix=self._grid.get_batt_technology_connectivity_matrix(),
            fluid_volume_scale_m3=self._fluid_volume_scale_m3,
        )
        return values

class SddpDriver(TimeSeriesDriverTemplate):
    """SDDP driver that reuses native HiGHS stage LPs across solves."""

    __slots__ = ("options", "_cached_stages", "_feasibility_cuts", "_stage_discounts", "_fluid_volume_scale_m3")

    name = "Stochastic Dual Dynamic Programming"
    tpe = SimulationTypes.SDDP_run

    def __init__(
        self,
        grid: MultiCircuit,
        options: SddpOptions,
        time_indices: Union[IntVec, None] = None,
        fluid_volume_scale_m3: float = 1.0,
        clustering_results: Union[ClusteringResults, None] = None,
        engine: EngineType = EngineType.VeraGrid,
    ) -> None:
        """Initialize the cached-HiGHS SDDP driver.

        :param grid: Study circuit.
        :param options: SDDP options using the required PuLP/HiGHS solver configuration.
        :param time_indices: Optional modeled time-index subset.
        :param fluid_volume_scale_m3: Physical m3 represented by one formulation state unit.
        :param clustering_results: Optional clustering results.
        :param engine: Calculation engine.
        :return: None.
        """
        if options.mip_framework == MIPFramework.PuLP and options.mip_solver == MIPSolvers.HIGHS:
            pass
        else:
            raise ValueError("SDDP requires the PuLP/HiGHS solver configuration.")
        losses_disabled: bool = options.opf_options.add_losses_approximation
        if losses_disabled:
            options.opf_options.add_losses_approximation = False
        else:
            pass
        discrete_dispatch: bool = (options.dispatch_mode == OpfDispatchMode.UnitCommitment or
                                   options.dispatch_mode == OpfDispatchMode.GenerationExpansionPlanning or
                                   options.opf_options.dispatch_mode == OpfDispatchMode.UnitCommitment or
                                   options.opf_options.dispatch_mode == OpfDispatchMode.GenerationExpansionPlanning)
        if discrete_dispatch:
            options.dispatch_mode = OpfDispatchMode.Normal
            options.opf_options.dispatch_mode = OpfDispatchMode.Normal
        else:
            pass
        up_down_disabled: bool = options.opf_options.consider_time_up_down
        if up_down_disabled:
            options.opf_options.consider_time_up_down = False
        else:
            pass
        TimeSeriesDriverTemplate.__init__(
            self,
            grid=grid,
            time_indices=(
                time_indices if time_indices is not None else grid.get_all_time_indices()
            ),
            clustering_results=clustering_results,
            engine=engine,
        )

        if options is None:
            self.options: SddpOptions = SddpOptions()
        else:
            self.options = options

        nt: int = len(self.time_indices) if self.time_indices is not None else 1
        n_scn: int = max(1, len(self.grid.scenarios))

        stage_global_list: List[IntVec]
        stage_result_list: List[IntVec]
        if self.time_indices is not None and len(self.time_indices) > 0:
            stage_global_list, stage_result_list = build_stage_slices(
                grid=self.grid,
                time_indices=self.time_indices,
                grouping=self.options.time_grouping,
                stage_length=self.options.stage_length,
                stage_lengths=self.options.stage_lengths,
            )
        else:
            stage_global_list = list()
            stage_result_list = list()

        n_stages: int = max(1, len(stage_global_list))
        self._stage_discounts: Dict[Tuple[int, ...], float] = build_stage_discount_map(
            stage_indices=stage_global_list, n_stages=n_stages, options=self.options,
        )

        self.results: SddpResults = SddpResults(
            bus_names=self.grid.get_bus_names(),
            branch_names=self.grid.get_branch_names(add_hvdc=False, add_vsc=False, add_switch=True),
            load_names=self.grid.get_load_names(),
            generator_names=self.grid.get_generator_names(),
            battery_names=self.grid.get_battery_names(),
            shunt_like_names=self.grid.get_shunt_like_devices_names(),
            hvdc_names=self.grid.get_hvdc_names(),
            vsc_names=self.grid.get_vsc_names(),
            fuel_names=self.grid.get_fuel_names(),
            emission_names=self.grid.get_emission_names(),
            technology_names=self.grid.get_technology_names(),
            fluid_node_names=self.grid.get_fluid_node_names(),
            fluid_path_names=self.grid.get_fluid_path_names(),
            fluid_injection_names=self.grid.get_fluid_injection_names(),
            nt=nt,
            n_stages=n_stages,
            n_scenarios=n_scn,
            time_array=(
                self.grid.time_profile[self.time_indices]
                if self.time_indices is not None
                else [datetime.datetime.now()]
            ),
            bus_types=np.ones(self.grid.get_bus_number(), dtype=int),
            clustering_results=clustering_results,
        )

        self.logger.add_info(
            msg="SDDP solver",
            value="PuLP/HiGHS",
            comment="Persistent native HiGHS stage models are required.",
        )
        if losses_disabled:
            self.logger.add_warning("Loss approximation disabled for SDDP: stage problems must remain continuous")
        else:
            pass
        if discrete_dispatch:
            self.logger.add_warning("Unit commitment or expansion planning disabled for SDDP; using normal dispatch")
        else:
            pass
        if up_down_disabled:
            self.logger.add_warning("Minimum up/down times disabled for SDDP: stage problems must remain continuous")
        else:
            pass
        self._cached_stages: Dict[Tuple[Tuple[int, ...], int], CachedHighsStage] = dict()
        self._feasibility_cuts: Dict[Tuple[Tuple[int, ...], int], List[SddpCut]] = dict()
        self._fluid_volume_scale_m3: float = fluid_volume_scale_m3

    def _accumulate_stage_results(
        self,
        result_indices: IntVec,
        scn_idx: int,
        weight: float,
        opf_vars: OpfVars,
        scenario_weight: float = 1.0,
    ) -> None:
        """
        Accumulate one scenario's solved stage variables into both the scenario-specific 3D
        arrays and the probability-weighted expected 2D time-series result arrays.

        :param result_indices: Local indices into ``self.results`` corresponding to this stage.
        :param scn_idx: Scenario index.
        :param weight: Probability weight of this scenario.
        :param opf_vars: Solved stage ``OpfVars``.
        :param scenario_weight: Weight used to accumulate scenario-specific results.
        :return: None.
        """
        vm_arr: Mat = np.asarray(opf_vars.bus_vars.Vm, dtype=float)
        va_arr: Mat = np.asarray(opf_vars.bus_vars.Va, dtype=float)
        self.results.voltage[result_indices, :] += weight * (vm_arr * np.exp(1j * va_arr))
        step_hours: Vec = np.array([
            get_time_increment_seconds(self.grid.time_profile, int(self.time_indices[index])) / 3600.0
            for index in result_indices
        ], dtype=float)
        self.results.bus_shadow_prices[result_indices, :] += weight * (
            np.asarray(opf_vars.bus_vars.shadow_prices, dtype=float) / step_hours[:, np.newaxis]
        )

        self.results.load_power[result_indices, :] += weight * np.asarray(opf_vars.load_vars.p, dtype=float)
        self.results.load_shedding[result_indices, :] += weight * np.asarray(
            opf_vars.load_vars.shedding, dtype=float
        )
        self.results.load_shedding_cost[result_indices, :] += weight * np.asarray(
            opf_vars.load_vars.shedding_cost, dtype=float
        )

        self.results.battery_power[result_indices, :] += weight * np.asarray(opf_vars.batt_vars.p, dtype=float)
        self.results.battery_energy[result_indices, :] += weight * np.asarray(opf_vars.batt_vars.e, dtype=float)
        self.results.battery_energy_value[result_indices, :] += weight * np.asarray(
            opf_vars.batt_vars.energy_value, dtype=float
        )

        self.results.generator_power[result_indices, :] += weight * np.asarray(opf_vars.gen_vars.p, dtype=float)
        self.results.generator_shedding[result_indices, :] += weight * np.asarray(
            opf_vars.gen_vars.shedding, dtype=float
        )
        self.results.generator_cost[result_indices, :] += weight * np.asarray(opf_vars.gen_vars.cost, dtype=float)
        self.results.generator_reserve[result_indices, :] += weight * np.asarray(
            opf_vars.gen_vars.reserve, dtype=float
        )

        br_flows: Mat = np.asarray(opf_vars.branch_vars.flows, dtype=float)
        self.results.Sf[result_indices, :] += weight * br_flows
        self.results.St[result_indices, :] += weight * (-br_flows)
        self.results.overloads[result_indices, :] += weight * (
            np.asarray(opf_vars.branch_vars.flow_slacks_pos, dtype=float)
            - np.asarray(opf_vars.branch_vars.flow_slacks_neg, dtype=float)
        )
        self.results.overloads_cost[result_indices, :] += weight * np.asarray(
            opf_vars.branch_vars.overload_cost, dtype=float
        )
        self.results.losses[result_indices, :] += weight * np.asarray(opf_vars.branch_vars.losses, dtype=float)
        self.results.loading[result_indices, :] += weight * np.asarray(opf_vars.branch_vars.loading, dtype=float)
        self.results.tap_angle[result_indices, :] += weight * np.asarray(
            opf_vars.branch_vars.tap_angles, dtype=float
        )

        self.results.hvdc_Pf[result_indices, :] += weight * np.asarray(opf_vars.hvdc_vars.flows, dtype=float)
        self.results.hvdc_loading[result_indices, :] += weight * np.asarray(
            opf_vars.hvdc_vars.loading, dtype=float
        )

        self.results.vsc_Pf[result_indices, :] += weight * np.asarray(opf_vars.vsc_vars.flows, dtype=float)
        self.results.vsc_loading[result_indices, :] += weight * np.asarray(opf_vars.vsc_vars.loading, dtype=float)

        self.results.fluid_node_current_level[result_indices, :] += weight * np.asarray(
            opf_vars.fluid_node_vars.current_level, dtype=float
        )
        self.results.fluid_node_fluid_value[result_indices, :] += weight * np.asarray(
            opf_vars.fluid_node_vars.fluid_value, dtype=float
        )
        self.results.fluid_node_flow_in[result_indices, :] += weight * np.asarray(
            opf_vars.fluid_node_vars.flow_in, dtype=float
        )
        self.results.fluid_node_flow_out[result_indices, :] += weight * np.asarray(
            opf_vars.fluid_node_vars.flow_out, dtype=float
        )
        self.results.fluid_node_p2x_flow[result_indices, :] += weight * np.asarray(
            opf_vars.fluid_node_vars.p2x_flow, dtype=float
        )
        self.results.fluid_node_spillage[result_indices, :] += weight * np.asarray(
            opf_vars.fluid_node_vars.spillage, dtype=float
        )
        self.results.fluid_path_flow[result_indices, :] += weight * np.asarray(
            opf_vars.fluid_path_vars.flow, dtype=float
        )
        self.results.fluid_injection_flow[result_indices, :] += weight * np.asarray(
            opf_vars.fluid_inject_vars.flow, dtype=float
        )

        self.results.system_fuel[result_indices, :] += weight * np.asarray(
            opf_vars.sys_vars.system_fuel, dtype=float
        )
        self.results.system_emissions[result_indices, :] += weight * np.asarray(
            opf_vars.sys_vars.system_emissions, dtype=float
        )
        self.results.system_energy_cost[result_indices] += weight * np.asarray(
            opf_vars.sys_vars.system_unit_energy_cost, dtype=float
        )
        self.results.system_total_energy_cost[result_indices] += weight * np.asarray(
            opf_vars.sys_vars.system_total_energy_cost, dtype=float
        )
        self.results.power_by_technology[result_indices, :] += weight * np.asarray(
            opf_vars.sys_vars.power_by_technology, dtype=float
        )

        # Store scenario-specific storage trajectories
        if 0 <= scn_idx < self.results.n_scenarios:
            if self.results.scenario_fluid_level.shape[1] > 0:
                self.results.scenario_fluid_level[result_indices, :, scn_idx] += scenario_weight * np.asarray(
                    opf_vars.fluid_node_vars.current_level, dtype=float
                )
                self.results.scenario_fluid_value[result_indices, :, scn_idx] += scenario_weight * np.asarray(
                    opf_vars.fluid_node_vars.fluid_value, dtype=float
                )
            else:
                pass

            if self.results.scenario_battery_energy.shape[1] > 0:
                self.results.scenario_battery_energy[result_indices, :, scn_idx] += scenario_weight * np.asarray(
                    opf_vars.batt_vars.e, dtype=float
                )
                self.results.scenario_battery_value[result_indices, :, scn_idx] += scenario_weight * np.asarray(
                    opf_vars.batt_vars.energy_value, dtype=float
                )
            else:
                pass

            self.results.scenario_total_cost[result_indices, scn_idx] += scenario_weight * np.asarray(
                opf_vars.sys_vars.system_total_energy_cost, dtype=float
            )
        else:
            pass

    def run(self) -> None:
        """
        Execute the multi-stage Stochastic Dual Dynamic Programming (SDDP) algorithm:
        1. Partition the horizon into stages according to ``options.time_grouping``.
        2. Alternate Forward Monte Carlo simulation passes and Backward Benders cut generation
           passes until the lower bound stabilizes within ``options.convergence_tol``.
        3. Evaluate the converged policy across all scenarios to populate expected dispatch,
           water values, and battery electricity values.

        :return: None.
        """
        self.tic()

        # A new run must rebuild models and cuts from the current circuit data.
        self._cached_stages.clear()
        self._feasibility_cuts.clear()
        for stage_cuts in self.results.stage_cuts:
            stage_cuts.clear()
        for stage_scenarios in self.results.scenario_stage_cuts:
            for scenario_cuts in stage_scenarios:
                scenario_cuts.clear()
        self.results.lower_bounds = np.zeros(0, dtype=float)
        self.results.upper_bounds = np.zeros(0, dtype=float)
        self.results.policy_cost_standard_errors = np.zeros(0, dtype=float)
        self.results.policy_evaluation_costs = np.zeros(0, dtype=float)
        self.results.policy_evaluation_mean = float("nan")
        self.results.policy_evaluation_interval = np.full(2, np.nan, dtype=float)
        self.results.training_converged = False
        self.results.converged = np.zeros(len(self.time_indices) if self.time_indices is not None else 0, dtype=bool)

        # Clear prior dispatch even if this run fails before policy evaluation.
        self.results.voltage.fill(0.0)
        self.results.bus_shadow_prices.fill(0.0)
        self.results.load_power.fill(0.0)
        self.results.load_shedding.fill(0.0)
        self.results.load_shedding_cost.fill(0.0)
        self.results.battery_power.fill(0.0)
        self.results.battery_energy.fill(0.0)
        self.results.battery_energy_value.fill(0.0)
        self.results.generator_power.fill(0.0)
        self.results.generator_shedding.fill(0.0)
        self.results.generator_cost.fill(0.0)
        self.results.generator_reserve.fill(0.0)
        self.results.Sf.fill(0.0)
        self.results.St.fill(0.0)
        self.results.overloads.fill(0.0)
        self.results.overloads_cost.fill(0.0)
        self.results.losses.fill(0.0)
        self.results.loading.fill(0.0)
        self.results.tap_angle.fill(0.0)
        self.results.hvdc_Pf.fill(0.0)
        self.results.hvdc_loading.fill(0.0)
        self.results.vsc_Pf.fill(0.0)
        self.results.vsc_loading.fill(0.0)
        self.results.fluid_node_current_level.fill(0.0)
        self.results.fluid_node_fluid_value.fill(0.0)
        self.results.fluid_node_flow_in.fill(0.0)
        self.results.fluid_node_flow_out.fill(0.0)
        self.results.fluid_node_p2x_flow.fill(0.0)
        self.results.fluid_node_spillage.fill(0.0)
        self.results.fluid_path_flow.fill(0.0)
        self.results.fluid_injection_flow.fill(0.0)
        self.results.system_fuel.fill(0.0)
        self.results.system_emissions.fill(0.0)
        self.results.system_energy_cost.fill(0.0)
        self.results.system_total_energy_cost.fill(0.0)
        self.results.power_by_technology.fill(0.0)
        self.results.stage_water_values.fill(0.0)
        self.results.stage_battery_values.fill(0.0)
        self.results.scenario_fluid_level.fill(0.0)
        self.results.scenario_fluid_value.fill(0.0)
        self.results.scenario_battery_energy.fill(0.0)
        self.results.scenario_battery_value.fill(0.0)
        self.results.scenario_total_cost.fill(0.0)

        if self.time_indices is None or len(self.time_indices) == 0:
            self.logger.add_error("SDDP requires a non-empty time series index range.")
            self.toc()
            return None
        else:
            pass

        stage_global_list: List[IntVec]
        stage_result_list: List[IntVec]
        stage_global_list, stage_result_list = build_stage_slices(
            grid=self.grid,
            time_indices=self.time_indices,
            grouping=self.options.time_grouping,
            stage_length=self.options.stage_length,
            stage_lengths=self.options.stage_lengths,
        )

        n_stages: int = len(stage_global_list)
        n_scn: int = max(1, len(self.grid.scenarios))
        n_batt: int = self.grid.get_batteries_number()
        n_fluid: int = self.grid.get_fluid_nodes_number()
        sbase: float = float(self.grid.Sbase)

        if self.options.path_delay_steps is not None and n_stages > 1:
            if isinstance(self.options.path_delay_steps, dict):
                has_delay: bool = any(delay > 0 for delay in self.options.path_delay_steps.values())
            else:
                has_delay = bool(np.any(self.options.path_delay_steps > 0))
            if has_delay:
                self.logger.add_warning("SDDP waterway delays do not carry in-transit flow across stage boundaries")
            else:
                pass
        else:
            pass

        # Stage-specific results and discounts must match the current partition.
        if n_stages != self.results.n_stages or n_scn != self.results.n_scenarios:
            self.results.n_stages = n_stages
            self.results.n_scenarios = n_scn
            self.results.stage_start_indices = np.zeros(n_stages, dtype=int)
            self.results.stage_end_indices = np.zeros(n_stages, dtype=int)
            self.results.stage_water_values = np.zeros((n_stages, n_fluid), dtype=float)
            self.results.stage_battery_values = np.zeros((n_stages, n_batt), dtype=float)
            self.results.stage_cuts = [list() for _ in range(n_stages)]
            self.results.scenario_stage_cuts = [[list() for _ in range(n_scn)] for _ in range(n_stages)]
            n_results: int = len(self.results.scenario_total_cost)
            self.results.scenario_fluid_level = np.zeros((n_results, n_fluid, n_scn), dtype=float)
            self.results.scenario_fluid_value = np.zeros((n_results, n_fluid, n_scn), dtype=float)
            self.results.scenario_battery_energy = np.zeros((n_results, n_batt, n_scn), dtype=float)
            self.results.scenario_battery_value = np.zeros((n_results, n_batt, n_scn), dtype=float)
            self.results.scenario_total_cost = np.zeros((n_results, n_scn), dtype=float)
        else:
            pass
        self._stage_discounts = build_stage_discount_map(
            stage_indices=stage_global_list, n_stages=n_stages, options=self.options,
        )

        base_probs: Vec = get_normalized_scenario_probabilities(grid=self.grid)
        use_markov: bool
        trans_mat: Mat
        transition_matrix: Mat | None = build_scenario_transition_matrix(self.grid)
        use_markov, trans_mat = get_normalized_transition_matrix(
            transition_matrix=transition_matrix,
            base_probs=base_probs,
        )
        stage_probabilities: Mat = np.zeros((n_stages, n_scn), dtype=float)
        stage_probabilities[0, :] = base_probs
        for stage_index in range(1, n_stages):
            if use_markov:
                stage_probabilities[stage_index, :] = stage_probabilities[stage_index - 1, :] @ trans_mat
            else:
                stage_probabilities[stage_index, :] = base_probs

        energy_0_init: Vec
        fluid_0_init: Vec
        energy_0_init, fluid_0_init = get_initial_storage_states(grid=self.grid)

        batt_min: Vec
        batt_max: Vec
        fluid_min: Vec
        fluid_max: Vec
        batt_min, batt_max, fluid_min, fluid_max = get_storage_bounds(grid=self.grid)

        self.results.sbase = sbase
        self.results.battery_min_energy_mwh = batt_min.copy()
        self.results.battery_max_energy_mwh = batt_max.copy()
        self.results.fluid_min_level_m3 = fluid_min.copy()
        self.results.fluid_max_level_m3 = fluid_max.copy()

        # Record stage index boundaries in results
        s_idx: int
        for s_idx in range(n_stages):
            self.results.stage_start_indices[s_idx] = int(stage_result_list[s_idx][0])
            self.results.stage_end_indices[s_idx] = int(stage_result_list[s_idx][-1])

        # Warm-start from initial Benders cuts when provided
        if self.options.initial_cuts is not None:
            for s_idx in range(min(n_stages, len(self.options.initial_cuts))):
                init_stage_list: List[SddpCut] = self.options.initial_cuts[s_idx]
                cut_init: SddpCut
                for cut_init in init_stage_list:
                    self.results.stage_cuts[s_idx].append(cut_init)
                    scn_init: int
                    for scn_init in range(n_scn):
                        self.results.scenario_stage_cuts[s_idx][scn_init].append(cut_init)
        else:
            pass

        # Initialize optional terminal salvage value cut at the final stage S-1
        if self.options.terminal_water_value > 0.0 or self.options.terminal_battery_value > 0.0:
            term_cut: SddpCut = create_terminal_salvage_cut(
                stage_idx=n_stages - 1,
                sbase=sbase,
                max_battery_energy_mwh=energy_0_init,
                max_fluid_level_m3=fluid_0_init,
                terminal_battery_value=self.options.terminal_battery_value,
                terminal_water_value=self.options.terminal_water_value,
            )
            self.results.stage_cuts[n_stages - 1].append(term_cut)
            scn_term: int
            for scn_term in range(n_scn):
                self.results.scenario_stage_cuts[n_stages - 1][scn_term].append(term_cut)
        else:
            pass

        if self.options.cyclic_horizon:
            zero_cut: SddpCut = SddpCut(
                stage_idx=n_stages - 1,
                iteration=-1,
                trial_idx=0,
                sbase=sbase,
                expected_lp_cost=0.0,
                lp_pi_battery_pu=np.zeros(n_batt, dtype=float),
                lp_pi_fluid=np.zeros(n_fluid, dtype=float),
                trial_battery_energy_mwh=energy_0_init.copy(),
                trial_fluid_level_m3=fluid_0_init.copy(),
            )
            self.results.stage_cuts[n_stages - 1].append(zero_cut)
            scn_z: int
            for scn_z in range(n_scn):
                self.results.scenario_stage_cuts[n_stages - 1][scn_z].append(zero_cut)
        else:
            pass

        rng: np.random.Generator = np.random.default_rng(self.options.random_seed)
        stage_archives: List[List[SddpCut]] = [list() for _ in range(n_stages)]
        scenario_archives: List[List[List[SddpCut]]] = [[list() for _ in range(n_scn)] for _ in range(n_stages)]

        # Determine number of forward sample paths per iteration
        n_samples: int = self.options.n_forward_samples
        if n_scn == 1:
            n_samples = 1
        else:
            pass

        # Preallocate trial state storage: shape (n_samples, n_stages, n_elm)
        trial_batt_states: npt.NDArray[np.float64] = np.zeros(
            (n_samples, n_stages, n_batt), dtype=float
        )
        trial_fluid_states: npt.NDArray[np.float64] = np.zeros(
            (n_samples, n_stages, n_fluid), dtype=float
        )

        lower_bounds_list: List[float] = list()
        upper_bounds_list: List[float] = list()
        policy_standard_errors: List[float] = list()
        prev_lower_bound: float = -1e30
        stall_count: int = 0
        converged_sddp: bool = False

        it: int
        for it in range(self.options.max_iterations):
            if self.is_cancel() or converged_sddp:
                pass
            else:
                self.report_text(f"SDDP iteration {it + 1}/{self.options.max_iterations}...")
                self.report_progress2(it, self.options.max_iterations)

                # =========================================================================
                # STEP 1: FORWARD PASS (Monte Carlo simulation of trial trajectories)
                # =========================================================================
                forward_path_costs: Vec = np.zeros(n_samples, dtype=float)
                recovery_needed: bool = False
                sample_idx: int
                for sample_idx in range(n_samples):
                    curr_e: Vec = energy_0_init.copy()
                    curr_v: Vec = fluid_0_init.copy()
                    discount_acc: float = 1.0
                    prev_scn: int = 0

                    stage_i: int
                    for stage_i in range(n_stages):
                        if n_scn == 1:
                            sampled_scn: int = 0
                        elif stage_i == 0 or not use_markov:
                            sampled_scn = int(rng.choice(n_scn, p=base_probs))
                        else:
                            sampled_scn = int(rng.choice(n_scn, p=trans_mat[prev_scn, :]))

                        prev_scn = sampled_scn

                        active_forward_cuts: List[SddpCut]
                        if (
                            use_markov
                            and len(self.results.scenario_stage_cuts[stage_i][sampled_scn]) > 0
                        ):
                            active_forward_cuts = self.results.scenario_stage_cuts[stage_i][sampled_scn]
                        else:
                            active_forward_cuts = self.results.stage_cuts[stage_i]

                        f_vars: SddpStageValues = self._solve_stage_subproblem(
                            stage_time_indices=stage_global_list[stage_i],
                            scn_idx=sampled_scn,
                            energy_0=curr_e,
                            fluid_level_0=curr_v,
                            fcf_cuts=active_forward_cuts,
                            training=True,
                        )
                        if not f_vars.acceptable_solution:
                            if stage_i > 0:
                                recovery_needed = self._register_feasibility_cut(
                                    parent_stage=stage_i - 1,
                                    parent_indices=stage_global_list[stage_i - 1],
                                    child_indices=stage_global_list[stage_i],
                                    child_scenario=sampled_scn,
                                    energy_0=curr_e, fluid_level_0=curr_v,
                                    probabilities=base_probs, transition_matrix=trans_mat,
                                    use_markov=use_markov,
                                )
                            else:
                                pass
                            if recovery_needed:
                                break
                            else:
                                if stage_i == 0:
                                    self.logger.add_error("SDDP initial stage solve failed; no preceding stage is available for feasibility recovery")
                                else:
                                    self.logger.add_error("SDDP stage failed without a usable feasibility certificate")
                                self.results.converged = np.zeros(len(self.time_indices), dtype=bool)
                                self.toc()
                                return None
                        else:
                            pass

                        # Stage immediate operating LP cost = total LP objective minus future cost variable
                        stage_discount: float = self._stage_discounts[tuple(int(index) for index in stage_global_list[stage_i])]
                        stage_immediate_lp_cost: float = f_vars.fobj_value - stage_discount * f_vars.expected_future_cost
                        # A terminal salvage cut is part of the finite-horizon objective.
                        if stage_i == n_stages - 1 and not self.options.cyclic_horizon:
                            stage_immediate_lp_cost += stage_discount * f_vars.expected_future_cost
                        else:
                            pass
                        forward_path_costs[sample_idx] += discount_acc * stage_immediate_lp_cost
                        discount_acc *= stage_discount

                        if n_batt > 0:
                            curr_e = f_vars.battery_energy.copy()
                        else:
                            pass
                        if n_fluid > 0:
                            curr_v = f_vars.fluid_level.copy()
                        else:
                            pass

                        trial_batt_states[sample_idx, stage_i, :] = curr_e
                        trial_fluid_states[sample_idx, stage_i, :] = curr_v

                    if recovery_needed:
                        break
                    else:
                        pass

                if not recovery_needed:
                    upper_bound: float = float(np.mean(forward_path_costs))
                    if n_samples > 1:
                        policy_standard_error: float = float(np.std(forward_path_costs, ddof=1) / np.sqrt(n_samples))
                    else:
                        policy_standard_error = float("nan")

                    # =========================================================================
                    # STEP 2: BACKWARD PASS (Benders optimality cut generation)
                    # =========================================================================
                    # Walk backward from the last stage S-1 down to stage 1 to build cuts for stage s-1
                    back_stage: int
                    for back_stage in range(n_stages - 1, 0, -1):
                        parent_stage: int = back_stage - 1
                        first_global_t: int = int(stage_global_list[back_stage][0])

                        trial_m: int
                        for trial_m in range(n_samples):
                            trial_e: Vec = trial_batt_states[trial_m, parent_stage, :].copy()
                            trial_v: Vec = trial_fluid_states[trial_m, parent_stage, :].copy()

                            scn_objectives: Vec = np.zeros(n_scn, dtype=float)
                            scn_pi_batt: Mat = np.zeros((n_scn, n_batt), dtype=float)
                            scn_pi_fluid: Mat = np.zeros((n_scn, n_fluid), dtype=float)

                            backward_cuts: List[List[SddpCut]] = list()
                            backward_indices: IntVec = np.flatnonzero(stage_probabilities[back_stage, :] > 0.0)
                            omega: int
                            for omega in backward_indices:
                                active_back_cuts: List[SddpCut]
                                if (
                                    use_markov
                                    and len(self.results.scenario_stage_cuts[back_stage][omega]) > 0
                                ):
                                    active_back_cuts = self.results.scenario_stage_cuts[back_stage][omega]
                                else:
                                    active_back_cuts = self.results.stage_cuts[back_stage]

                                backward_cuts.append(active_back_cuts)

                            backward_results: List[SddpStageValues] = self._solve_backward_scenarios(
                                stage_time_indices=stage_global_list[back_stage],
                                energy_0=trial_e,
                                fluid_level_0=trial_v,
                                scenario_cuts=backward_cuts,
                                scenario_indices=backward_indices,
                                training=True,
                            )
                            for result_index, omega in enumerate(backward_indices):
                                b_vars: SddpStageValues = backward_results[result_index]
                                if not b_vars.acceptable_solution:
                                    recovery_needed = self._register_feasibility_cut(
                                        parent_stage=parent_stage,
                                        parent_indices=stage_global_list[parent_stage],
                                        child_indices=stage_global_list[back_stage],
                                        child_scenario=omega,
                                        energy_0=trial_e, fluid_level_0=trial_v,
                                        probabilities=base_probs, transition_matrix=trans_mat,
                                        use_markov=use_markov,
                                    )
                                    if recovery_needed:
                                        break
                                    else:
                                        self.logger.add_error("SDDP backward stage failed without a usable feasibility certificate")
                                        self.results.converged = np.zeros(len(self.time_indices), dtype=bool)
                                        self.toc()
                                        return None
                                else:
                                    scn_objectives[omega] = b_vars.fobj_value
                                    if n_batt > 0:
                                        # Dual of batt_energy[0, k] is -energy_value[0, k]
                                        scn_pi_batt[omega, :] = b_vars.battery_dual
                                    else:
                                        pass
                                    if n_fluid > 0:
                                        rem_factors: Vec = get_stage_initial_remaining_factors(
                                            grid=self.grid,
                                            first_global_t_idx=first_global_t,
                                            scn_idx=omega,
                                        )
                                        scn_pi_fluid[omega, :] = (
                                            rem_factors * b_vars.fluid_dual
                                        )
                                    else:
                                        pass

                            if recovery_needed:
                                break
                            else:
                                pass

                            # Compute risk-adjusted scenario weights (blending E[.] and CVaR_alpha[.])
                            risk_weights: Vec = compute_cvar_weights(
                                base_probabilities=base_probs,
                                scenario_costs=scn_objectives,
                                risk_lambda=self.options.risk_measure_lambda,
                                cvar_alpha=self.options.cvar_alpha,
                            )

                            expected_q: float = float(np.dot(risk_weights, scn_objectives))
                            avg_pi_batt: Vec = np.dot(risk_weights, scn_pi_batt)
                            avg_pi_fluid: Vec = np.dot(risk_weights, scn_pi_fluid)

                            new_cut: SddpCut = SddpCut(
                                stage_idx=parent_stage,
                                iteration=it,
                                trial_idx=trial_m,
                                sbase=sbase,
                                expected_lp_cost=expected_q,
                                lp_pi_battery_pu=avg_pi_batt,
                                lp_pi_fluid=avg_pi_fluid,
                                trial_battery_energy_mwh=trial_e,
                                trial_fluid_level_m3=trial_v,
                            )
                            self.results.stage_cuts[parent_stage].append(new_cut)

                            # When Markov transitions are enabled, also build scenario-conditional cuts
                            if use_markov:
                                w_prev: int
                                for w_prev in range(n_scn):
                                    row_weights: Vec = compute_cvar_weights(
                                        base_probabilities=trans_mat[w_prev, :],
                                        scenario_costs=scn_objectives,
                                        risk_lambda=self.options.risk_measure_lambda,
                                        cvar_alpha=self.options.cvar_alpha,
                                    )
                                    cond_q: float = float(np.dot(row_weights, scn_objectives))
                                    cond_pi_batt: Vec = np.dot(row_weights, scn_pi_batt)
                                    cond_pi_fluid: Vec = np.dot(row_weights, scn_pi_fluid)
                                    cond_cut: SddpCut = SddpCut(
                                        stage_idx=parent_stage,
                                        iteration=it,
                                        trial_idx=trial_m,
                                        sbase=sbase,
                                        expected_lp_cost=cond_q,
                                        lp_pi_battery_pu=cond_pi_batt,
                                        lp_pi_fluid=cond_pi_fluid,
                                        trial_battery_energy_mwh=trial_e,
                                        trial_fluid_level_m3=trial_v,
                                    )
                                    self.results.scenario_stage_cuts[parent_stage][w_prev].append(cond_cut)
                            else:
                                w_copy: int
                                for w_copy in range(n_scn):
                                    self.results.scenario_stage_cuts[parent_stage][w_copy].append(new_cut)

                        if recovery_needed:
                            break
                        else:
                            pass

                        if self.options.prune_cuts and self.options.cut_selection == SddpCutSelection.Level1:
                            self.results.stage_cuts[parent_stage], stage_archives[parent_stage] = select_level1_cuts(
                                cuts=self.results.stage_cuts[parent_stage], archived=stage_archives[parent_stage],
                                max_cuts=self.options.max_cuts_per_stage,
                            )
                            for w_prune in range(n_scn):
                                if use_markov:
                                    (self.results.scenario_stage_cuts[parent_stage][w_prune],
                                     scenario_archives[parent_stage][w_prune]) = select_level1_cuts(
                                        cuts=self.results.scenario_stage_cuts[parent_stage][w_prune],
                                        archived=scenario_archives[parent_stage][w_prune],
                                        max_cuts=self.options.max_cuts_per_stage,
                                    )
                                else:
                                    self.results.scenario_stage_cuts[parent_stage][w_prune] = list(
                                        self.results.stage_cuts[parent_stage]
                                    )
                        elif self.options.prune_cuts:
                            self.results.stage_cuts[parent_stage] = prune_dominated_cuts(
                                cuts=self.results.stage_cuts[parent_stage],
                                max_cuts=self.options.max_cuts_per_stage,
                            )
                            w_prune: int
                            for w_prune in range(n_scn):
                                self.results.scenario_stage_cuts[parent_stage][w_prune] = prune_dominated_cuts(
                                    cuts=self.results.scenario_stage_cuts[parent_stage][w_prune],
                                    max_cuts=self.options.max_cuts_per_stage,
                                )
                        else:
                            pass

                    if not recovery_needed:
                        # Optional cyclic wrap-around: wrap Stage-0 subgradients onto terminal Stage S-1
                        if self.options.cyclic_horizon:
                            first_t_s0: int = int(stage_global_list[0][0])
                            trial_c: int
                            for trial_c in range(n_samples):
                                term_trial_e: Vec = trial_batt_states[trial_c, n_stages - 1, :].copy()
                                term_trial_v: Vec = trial_fluid_states[trial_c, n_stages - 1, :].copy()
                                s0_pi_b: Mat = np.zeros((n_scn, n_batt), dtype=float)
                                s0_pi_f: Mat = np.zeros((n_scn, n_fluid), dtype=float)
                                s0_objs: Vec = np.zeros(n_scn, dtype=float)

                                w_c: int
                                for w_c in np.flatnonzero(base_probs > 0.0):
                                    c_vars: SddpStageValues = self._solve_stage_subproblem(
                                        stage_time_indices=stage_global_list[0],
                                        scn_idx=w_c,
                                        energy_0=term_trial_e,
                                        fluid_level_0=term_trial_v,
                                        fcf_cuts=self.results.stage_cuts[0],
                                        training=True,
                                    )
                                    if not c_vars.acceptable_solution:
                                        recovery_needed = self._register_feasibility_cut(
                                            parent_stage=n_stages - 1,
                                            parent_indices=stage_global_list[n_stages - 1],
                                            child_indices=stage_global_list[0], child_scenario=w_c,
                                            energy_0=term_trial_e, fluid_level_0=term_trial_v,
                                            probabilities=base_probs, transition_matrix=trans_mat,
                                            use_markov=use_markov,
                                        )
                                        if recovery_needed:
                                            break
                                        else:
                                            self.logger.add_error("SDDP cyclic stage failed without a usable feasibility certificate")
                                            self.results.converged = np.zeros(len(self.time_indices), dtype=bool)
                                            self.toc()
                                            return None
                                    else:
                                        pass
                                    s0_objs[w_c] = c_vars.fobj_value
                                    if n_batt > 0:
                                        s0_pi_b[w_c, :] = c_vars.battery_dual
                                    else:
                                        pass
                                    if n_fluid > 0:
                                        rem_c: Vec = get_stage_initial_remaining_factors(
                                            grid=self.grid,
                                            first_global_t_idx=first_t_s0,
                                            scn_idx=w_c,
                                        )
                                        s0_pi_f[w_c, :] = rem_c * c_vars.fluid_dual
                                    else:
                                        pass

                                if recovery_needed:
                                    break
                                else:
                                    pass

                                c_weights: Vec = compute_cvar_weights(
                                    base_probabilities=base_probs,
                                    scenario_costs=s0_objs,
                                    risk_lambda=self.options.risk_measure_lambda,
                                    cvar_alpha=self.options.cvar_alpha,
                                )
                                cyc_pi_b: Vec = np.dot(c_weights, s0_pi_b)
                                cyc_pi_f: Vec = np.dot(c_weights, s0_pi_f)
                                # Anchor at zero penalty at (energy_0_init, fluid_0_init) so cyclic horizon restores initial storage
                                cyc_penalty_at_trial: float = 0.0
                                if n_batt > 0 and sbase > 0.0:
                                    cyc_penalty_at_trial += float(
                                        np.dot(-cyc_pi_b, (energy_0_init - term_trial_e) / sbase)
                                    )
                                else:
                                    pass
                                if n_fluid > 0:
                                    cyc_penalty_at_trial += float(
                                        np.dot(-cyc_pi_f, (fluid_0_init - term_trial_v))
                                    )
                                else:
                                    pass

                                cyc_cut: SddpCut = SddpCut(
                                    stage_idx=n_stages - 1,
                                    iteration=it,
                                    trial_idx=trial_c,
                                    sbase=sbase,
                                    expected_lp_cost=cyc_penalty_at_trial,
                                    lp_pi_battery_pu=cyc_pi_b,
                                    lp_pi_fluid=cyc_pi_f,
                                    trial_battery_energy_mwh=term_trial_e,
                                    trial_fluid_level_m3=term_trial_v,
                                )
                                self.results.stage_cuts[n_stages - 1].append(cyc_cut)
                                w_cyc: int
                                for w_cyc in range(n_scn):
                                    self.results.scenario_stage_cuts[n_stages - 1][w_cyc].append(cyc_cut)
                            if self.options.prune_cuts and self.options.cut_selection == SddpCutSelection.Level1:
                                self.results.stage_cuts[n_stages - 1], stage_archives[n_stages - 1] = select_level1_cuts(
                                    cuts=self.results.stage_cuts[n_stages - 1], archived=stage_archives[n_stages - 1],
                                    max_cuts=self.options.max_cuts_per_stage,
                                )
                                for w_cyc in range(n_scn):
                                    self.results.scenario_stage_cuts[n_stages - 1][w_cyc] = list(
                                        self.results.stage_cuts[n_stages - 1]
                                    )
                            else:
                                pass
                        else:
                            pass

                        if not recovery_needed:
                            # =========================================================================
                            # STEP 3: STAGE-0 LOWER BOUND EVALUATION & CONVERGENCE CHECK
                            # =========================================================================
                            stage0_costs: Vec = np.zeros(n_scn, dtype=float)
                            omega_0: int
                            for omega_0 in np.flatnonzero(base_probs > 0.0):
                                s0_cuts: List[SddpCut]
                                if (
                                    use_markov
                                    and len(self.results.scenario_stage_cuts[0][omega_0]) > 0
                                ):
                                    s0_cuts = self.results.scenario_stage_cuts[0][omega_0]
                                else:
                                    s0_cuts = self.results.stage_cuts[0]

                                s0_vars: SddpStageValues = self._solve_stage_subproblem(
                                    stage_time_indices=stage_global_list[0],
                                    scn_idx=omega_0,
                                    energy_0=energy_0_init,
                                    fluid_level_0=fluid_0_init,
                                    fcf_cuts=s0_cuts,
                                    training=True,
                                )
                                if not s0_vars.acceptable_solution:
                                    self.results.converged = np.zeros(len(self.time_indices), dtype=bool)
                                    self.toc()
                                    return None
                                else:
                                    pass
                                stage0_costs[omega_0] = s0_vars.fobj_value

                            s0_weights: Vec = compute_cvar_weights(
                                base_probabilities=base_probs,
                                scenario_costs=stage0_costs,
                                risk_lambda=self.options.risk_measure_lambda,
                                cvar_alpha=self.options.cvar_alpha,
                            )
                            lower_bound: float = float(np.dot(s0_weights, stage0_costs))

                            lower_bounds_list.append(lower_bound)
                            upper_bounds_list.append(upper_bound)
                            policy_standard_errors.append(policy_standard_error)

                            if self.options.verbose > 0:
                                print(
                                    f"SDDP Iter {it + 1}: LB = {lower_bound:.6f}, UB = {upper_bound:.6f}"
                                )
                            else:
                                pass

                            if it >= 1:
                                rel_lb_change: float = abs(lower_bound - prev_lower_bound) / max(
                                    1.0, abs(lower_bound)
                                )
                                rel_gap: float = abs(upper_bound - lower_bound) / max(1.0, abs(lower_bound))
                                if n_scn == 1:
                                    # LP roundoff scales with the objective; do not require an absolute ordering at every scale.
                                    if upper_bound >= lower_bound - 1e-10 * max(1.0, abs(lower_bound)) and rel_gap <= self.options.convergence_tol:
                                        converged_sddp = True
                                    else:
                                        pass
                                else:
                                    if rel_lb_change <= self.options.convergence_tol:
                                        stall_count += 1
                                    else:
                                        stall_count = 0
                                    if stall_count >= max(2, n_stages - 1):
                                        converged_sddp = True
                                    else:
                                        pass
                            else:
                                pass

                            prev_lower_bound = lower_bound
                        else:
                            self.logger.add_info("SDDP retrying after adding a cyclic feasibility cut")
                    else:
                        self.logger.add_info("SDDP retrying after adding a backward feasibility cut")
                else:
                    self.logger.add_info("SDDP retrying after adding a forward feasibility cut")

        self.results.lower_bounds = np.array(lower_bounds_list, dtype=float)
        self.results.upper_bounds = np.array(upper_bounds_list, dtype=float)
        self.results.policy_cost_standard_errors = np.array(policy_standard_errors, dtype=float)
        self.results.training_converged = converged_sddp
        if n_scn > 1:
            self.logger.add_info("SDDP stochastic convergence is based on lower-bound stabilization; policy costs are sampled estimates")
        else:
            pass
        if self.options.risk_measure_lambda > 0.0:
            self.logger.add_warning("SDDP sampled policy costs are risk-neutral and cannot be compared as bounds on the CVaR objective")
        else:
            pass

        # =========================================================================
        # STEP 4: FINAL POLICY SIMULATION ACROSS ALL SCENARIOS
        # =========================================================================
        all_acceptable: bool = True
        scn_eval: int
        report_scenarios: IntVec = np.flatnonzero(base_probs > 0.0) if n_scn == 1 else np.zeros(0, dtype=int)
        for scn_eval in report_scenarios:
            prob_w: float = float(base_probs[scn_eval])
            curr_e_eval: Vec = energy_0_init.copy()
            curr_v_eval: Vec = fluid_0_init.copy()

            st_eval: int
            for st_eval in range(n_stages):
                eval_cuts: List[SddpCut]
                if (
                    use_markov
                    and len(self.results.scenario_stage_cuts[st_eval][scn_eval]) > 0
                ):
                    eval_cuts = self.results.scenario_stage_cuts[st_eval][scn_eval]
                else:
                    eval_cuts = self.results.stage_cuts[st_eval]

                eval_vars: OpfVars = self._solve_stage_subproblem(
                    stage_time_indices=stage_global_list[st_eval],
                    scn_idx=scn_eval,
                    energy_0=curr_e_eval,
                    fluid_level_0=curr_v_eval,
                    fcf_cuts=eval_cuts,
                )
                if not eval_vars.acceptable_solution:
                    self.results.converged = np.zeros(len(self.time_indices), dtype=bool)
                    self.toc()
                    return None
                else:
                    pass

                res_slice_eval: IntVec = stage_result_list[st_eval]
                self._accumulate_stage_results(
                    result_indices=res_slice_eval,
                    scn_idx=scn_eval,
                    weight=prob_w,
                    opf_vars=eval_vars,
                )

                t_end_eval: int = eval_vars.nt - 1
                if n_batt > 0:
                    curr_e_eval = eval_vars.batt_vars.e[t_end_eval, :].copy()
                    self.results.stage_battery_values[st_eval, :] += (
                        prob_w * eval_vars.batt_vars.energy_value[t_end_eval, :]
                    )
                else:
                    pass

                if n_fluid > 0:
                    curr_v_eval = eval_vars.fluid_node_vars.current_level[t_end_eval, :].copy()
                    self.results.stage_water_values[st_eval, :] += (
                        prob_w * eval_vars.fluid_node_vars.fluid_value[t_end_eval, :]
                    )
                else:
                    pass

        # Evaluate the final policy on a fresh stream of complete scenario paths.
        self.results.policy_evaluation_costs = self._evaluate_policy(
            stage_global_list=stage_global_list,
            energy_0=energy_0_init,
            fluid_level_0=fluid_0_init,
            probabilities=base_probs,
            transition_matrix=trans_mat,
            use_markov=use_markov,
            stage_result_list=stage_result_list if n_scn > 1 else None,
        )
        if np.all(np.isfinite(self.results.policy_evaluation_costs)):
            self.results.policy_evaluation_mean = float(np.mean(self.results.policy_evaluation_costs))
            sample_count: int = len(self.results.policy_evaluation_costs)
            if sample_count > 1:
                standard_error: float = float(np.std(self.results.policy_evaluation_costs, ddof=1) / np.sqrt(sample_count))
                half_width: float = float(student_t.ppf(0.975, sample_count - 1) * standard_error)
                self.results.policy_evaluation_interval = np.array([
                    self.results.policy_evaluation_mean - half_width,
                    self.results.policy_evaluation_mean + half_width,
                ])
            else:
                pass
        else:
            all_acceptable = False
            self.logger.add_error("SDDP final policy was infeasible on an independently sampled path")

        self.results.converged = np.array([all_acceptable] * len(self.time_indices), dtype=bool)
        self.report_done("SDDP completed!")
        self.toc()

    def _evaluate_policy(
        self,
        stage_global_list: List[IntVec],
        energy_0: Vec,
        fluid_level_0: Vec,
        probabilities: Vec,
        transition_matrix: Mat,
        use_markov: bool,
        stage_result_list: Union[List[IntVec], None] = None,
    ) -> Vec:
        """Evaluate the trained policy on independent, risk-neutral scenario paths.

        :param stage_global_list: Global time indices for each stage.
        :param energy_0: Initial battery energy in MWh.
        :param fluid_level_0: Initial fluid levels in m3.
        :param probabilities: Initial and independent scenario probabilities.
        :param transition_matrix: Conditional scenario transition probabilities.
        :param use_markov: Whether the scenario process is Markovian.
        :param stage_result_list: Result indices to populate from the sampled paths, if requested.
        :return: Discounted path costs, with NaN for an infeasible path.
        """
        n_scenarios: int = len(probabilities)
        n_samples: int = self.options.n_policy_samples if n_scenarios > 1 else 1
        costs: Vec = np.zeros(n_samples, dtype=float)
        scenario_counts: Mat = np.zeros((len(stage_global_list), n_scenarios), dtype=float)
        rng: np.random.Generator = np.random.default_rng(np.random.SeedSequence([self.options.random_seed, 1]))
        for sample in range(n_samples):
            current_energy: Vec = energy_0.copy()
            current_fluid: Vec = fluid_level_0.copy()
            previous_scenario: int = 0
            discount: float = 1.0
            for stage in range(len(stage_global_list)):
                if stage == 0 or not use_markov:
                    scenario: int = int(rng.choice(n_scenarios, p=probabilities))
                else:
                    scenario = int(rng.choice(n_scenarios, p=transition_matrix[previous_scenario, :]))
                previous_scenario = scenario
                cuts: List[SddpCut]
                if use_markov and len(self.results.scenario_stage_cuts[stage][scenario]) > 0:
                    cuts = self.results.scenario_stage_cuts[stage][scenario]
                else:
                    cuts = self.results.stage_cuts[stage]
                values: OpfVars = self._solve_stage_subproblem(
                    stage_time_indices=stage_global_list[stage], scn_idx=scenario,
                    energy_0=current_energy, fluid_level_0=current_fluid, fcf_cuts=cuts,
                )
                if values.acceptable_solution:
                    if stage_result_list is not None:
                        sample_weight: float = 1.0 / n_samples
                        scenario_counts[stage, scenario] += sample_weight
                        self._accumulate_stage_results(
                            result_indices=stage_result_list[stage], scn_idx=scenario,
                            weight=sample_weight, opf_vars=values, scenario_weight=sample_weight,
                        )
                        self.results.stage_battery_values[stage, :] += (
                            sample_weight * values.batt_vars.energy_value[values.nt - 1, :]
                        )
                        self.results.stage_water_values[stage, :] += (
                            sample_weight * values.fluid_node_vars.fluid_value[values.nt - 1, :]
                        )
                    else:
                        pass
                    stage_discount: float = self._stage_discounts[tuple(int(index) for index in stage_global_list[stage])]
                    immediate_cost: float = values.fobj_value - stage_discount * values.expected_future_cost
                    if stage == len(stage_global_list) - 1 and not self.options.cyclic_horizon:
                        immediate_cost += stage_discount * values.expected_future_cost
                    else:
                        pass
                    costs[sample] += discount * immediate_cost
                    discount *= stage_discount
                    if current_energy.size > 0:
                        current_energy = values.batt_vars.e[values.nt - 1, :].copy()
                    else:
                        pass
                    if current_fluid.size > 0:
                        current_fluid = values.fluid_node_vars.current_level[values.nt - 1, :].copy()
                    else:
                        pass
                else:
                    costs[sample] = np.nan
                    break
        if stage_result_list is not None:
            # Scenario arrays are conditional means, while the other arrays are path means.
            for stage in range(len(stage_result_list)):
                for scenario in np.flatnonzero(scenario_counts[stage, :] > 0.0):
                    mass: float = scenario_counts[stage, scenario]
                    indices: IntVec = stage_result_list[stage]
                    self.results.scenario_fluid_level[indices, :, scenario] /= mass
                    self.results.scenario_fluid_value[indices, :, scenario] /= mass
                    self.results.scenario_battery_energy[indices, :, scenario] /= mass
                    self.results.scenario_battery_value[indices, :, scenario] /= mass
                    self.results.scenario_total_cost[indices, scenario] /= mass
        else:
            pass
        return costs

    def _build_stage(
        self,
        stage_time_indices: IntVec,
        scn_idx: int,
        energy_0: Vec,
        fluid_level_0: Vec,
        fcf_cuts: List[SddpCut],
    ) -> Tuple[OpfVars, CachedHighsStage]:
        """Build one exact production template before handing later solves to HiGHS.

        :param stage_time_indices: Global time indices of the stage.
        :param scn_idx: Scenario column index.
        :param energy_0: Incoming battery energy in MWh.
        :param fluid_level_0: Incoming reservoir levels in m3.
        :param fcf_cuts: Active FCF cuts embedded in the initial template.
        :return: Initial OPF result and its persistent native session.
        """
        initial_values: OpfVars
        pulp_model: PulpLpModel
        initial_values, pulp_model = run_linear_opf_ts(
            grid=self.grid,
            scn_idx=scn_idx,
            use_numerical_circuit_update=self.options.opf_options.use_numerical_circuit_update,
            weight_time_steps=True,
            time_indices=stage_time_indices,
            dispatch_mode=self.options.dispatch_mode,
            solver_type=self.options.mip_solver,
            zonal_grouping=self.options.zonal_grouping,
            skip_generation_limits=self.options.opf_options.skip_generation_limits,
            consider_contingencies=self.options.opf_options.consider_contingencies,
            contingency_groups_used=self.grid.contingency_groups,
            ramp_constraints=self.options.opf_options.consider_ramps,
            consider_time_up_down=self.options.opf_options.consider_time_up_down,
            area_spinning_reserve=self.options.opf_options.area_spinning_reserve,
            quadratic_costs=self.options.opf_options.quadratic_costs,
            lodf_threshold=self.options.opf_options.lodf_tolerance,
            inter_aggregation_info=self.options.opf_options.inter_aggregation_info,
            energy_0=energy_0,
            fluid_level_0=fluid_level_0,
            fcf_cuts=fcf_cuts,
            discount_factor=self._stage_discounts.get(
                tuple(int(index) for index in stage_time_indices), self.options.discount_factor,
            ),
            fluid_volume_scale_m3=self._fluid_volume_scale_m3,
            path_delay_steps=self.options.path_delay_steps,
            use_glsk_as_cost=self.options.opf_options.use_glsk_as_cost,
            add_losses_approximation=self.options.opf_options.add_losses_approximation,
            logger=self.logger,
            verbose=0,
            robust=self.options.opf_options.robust,
            mip_framework=self.options.mip_framework,
        )
        if pulp_model.model.isMIP():
            self.logger.add_warning("SDDP stopped: device settings introduced integer variables into a stage")
            initial_values.acceptable_solution = False
        else:
            pass
        session: CachedHighsStage = CachedHighsStage(
            grid=self.grid,
            stage_time_indices=stage_time_indices,
            scenario_index=scn_idx,
            pulp_model=pulp_model,
            symbolic_vars=pulp_model.symbolic_vars,
            fluid_reference=fluid_level_0,
            applied_cuts=fcf_cuts,
            fluid_volume_scale_m3=self._fluid_volume_scale_m3,
        )
        return initial_values, session

    def _solve_stage_subproblem(
        self,
        stage_time_indices: IntVec,
        scn_idx: int,
        energy_0: Vec,
        fluid_level_0: Vec,
        fcf_cuts: List[SddpCut],
        training: bool = False,
    ) -> OpfVars | SddpStageValues:
        """Solve one stage by reusing a compatible native HiGHS session.

        :param stage_time_indices: Global time indices belonging to this stage.
        :param scn_idx: Scenario column index.
        :param energy_0: Incoming battery energy in MWh.
        :param fluid_level_0: Incoming reservoir volume in m3.
        :param fcf_cuts: Active Benders-cut family for this stage and scenario.
        :param training: Read only values needed by the training passes.
        :return: Solved OPF variables compatible with the production SDDP loop.
        """
        key: Tuple[Tuple[int, ...], int] = (tuple(int(index) for index in stage_time_indices), scn_idx)
        session: Union[CachedHighsStage, None] = self._cached_stages.get(key, None)
        feasibility_cuts: Union[List[SddpCut], None] = self._feasibility_cuts.get(key, None)
        needs_rebuild: bool = session is None
        if session is not None:
            if not session.has_same_cut_prefix(fcf_cuts):
                session.remove_pruned_cuts(
                    fcf_cuts, keep_inactive=self.options.prune_cuts and self.options.cut_selection == SddpCutSelection.Level1,
                )
            else:
                pass
            if session.has_same_cut_prefix(fcf_cuts):
                if (len(fcf_cuts) == 0 and not session.has_theta_variable()) or (len(fcf_cuts) > 0 and session.has_theta_variable()):
                    pass
                else:
                    needs_rebuild = True
            else:
                needs_rebuild = True
        else:
            pass

        if needs_rebuild:
            values: OpfVars
            rebuilt_session: CachedHighsStage
            values, rebuilt_session = self._build_stage(
                stage_time_indices=stage_time_indices,
                scn_idx=scn_idx,
                energy_0=energy_0,
                fluid_level_0=fluid_level_0,
                fcf_cuts=fcf_cuts,
            )
            self._cached_stages[key] = rebuilt_session
            if feasibility_cuts is not None and len(feasibility_cuts) > 0:
                rebuilt_session.append_feasibility_cuts(feasibility_cuts)
                values = rebuilt_session.solve(training=training)
            else:
                if training:
                    values = rebuilt_session.training_values()
                else:
                    pass
        else:
            session.update_state(energy_0=energy_0, fluid_level_0=fluid_level_0)
            session.append_cuts(cuts=fcf_cuts)
            if feasibility_cuts is not None:
                session.append_feasibility_cuts(feasibility_cuts)
            else:
                pass
            values = session.solve(training=training)
        return values

    def _solve_backward_scenarios(
        self,
        stage_time_indices: IntVec,
        energy_0: Vec,
        fluid_level_0: Vec,
        scenario_cuts: List[List[SddpCut]],
        scenario_indices: Union[IntVec, None] = None,
        training: bool = False,
    ) -> List[OpfVars] | List[SddpStageValues]:
        """Solve independent backward scenarios, reusing one native model per worker.

        :param stage_time_indices: Global indices for this stage.
        :param energy_0: Incoming battery energy in MWh.
        :param fluid_level_0: Incoming reservoir levels in m3.
        :param scenario_cuts: Active future-cost cuts for each scenario.
        :param scenario_indices: Circuit scenario index for each cut family, or all scenarios.
        :param training: Read only values needed by the training passes.
        :return: Solved stage results in scenario order.
        """
        sessions: List[CachedHighsStage] = list()
        stage_key: Tuple[int, ...] = tuple(int(index) for index in stage_time_indices)
        if scenario_indices is None:
            scenario_indices = np.arange(len(scenario_cuts), dtype=int)
        else:
            pass
        if len(scenario_indices) != len(scenario_cuts):
            raise ValueError("Backward scenario indices and cut families must have the same length")
        else:
            pass
        compatible: bool = self.options.n_backward_workers > 1 and len(scenario_cuts) > 1
        for position, scn_idx in enumerate(scenario_indices):
            session: Union[CachedHighsStage, None] = self._cached_stages.get((stage_key, scn_idx), None)
            if session is not None and not session.has_same_cut_prefix(scenario_cuts[position]):
                session.remove_pruned_cuts(
                    scenario_cuts[position],
                    keep_inactive=self.options.prune_cuts and self.options.cut_selection == SddpCutSelection.Level1,
                )
            else:
                pass
            if session is not None and session.has_same_cut_prefix(scenario_cuts[position]):
                if (len(scenario_cuts[position]) == 0 and not session.has_theta_variable()) or (len(scenario_cuts[position]) > 0 and session.has_theta_variable()):
                    sessions.append(session)
                else:
                    compatible = False
            else:
                compatible = False

        if compatible:
            # Each scenario owns its HiGHS model; mutation happens before parallel solves.
            for position, scn_idx in enumerate(scenario_indices):
                sessions[position].update_state(energy_0=energy_0, fluid_level_0=fluid_level_0)
                sessions[position].append_cuts(cuts=scenario_cuts[position])
                feasibility_cuts: Union[List[SddpCut], None] = self._feasibility_cuts.get((stage_key, scn_idx), None)
                if feasibility_cuts is not None:
                    sessions[position].append_feasibility_cuts(feasibility_cuts)
                else:
                    pass
            with ThreadPoolExecutor(max_workers=min(self.options.n_backward_workers, len(sessions))) as executor:
                futures: List[Future[OpfVars | SddpStageValues]] = [executor.submit(session.solve, training) for session in sessions]
                values: List[OpfVars | SddpStageValues] = [future.result() for future in futures]
        else:
            # PuLP template construction and model rebuilds remain sequential.
            values = list()
            for position, scn_idx in enumerate(scenario_indices):
                values.append(self._solve_stage_subproblem(
                    stage_time_indices=stage_time_indices,
                    scn_idx=scn_idx,
                    energy_0=energy_0,
                    fluid_level_0=fluid_level_0,
                    fcf_cuts=scenario_cuts[position],
                    training=training,
                ))
        return values

    def _register_feasibility_cut(
        self,
        parent_stage: int,
        parent_indices: IntVec,
        child_indices: IntVec,
        child_scenario: int,
        energy_0: Vec,
        fluid_level_0: Vec,
        probabilities: Vec,
        transition_matrix: Mat,
        use_markov: bool,
    ) -> bool:
        """Add an infeasible child-state certificate to its possible parent scenarios.

        :param parent_stage: Index of the parent stage.
        :param parent_indices: Parent stage time indices.
        :param child_indices: Infeasible child stage time indices.
        :param child_scenario: Scenario whose child LP was infeasible.
        :param energy_0: Rejected incoming battery state.
        :param fluid_level_0: Rejected incoming reservoir state.
        :param probabilities: Independent scenario probabilities.
        :param transition_matrix: Conditional scenario probabilities.
        :param use_markov: Whether transitions depend on the parent scenario.
        :return: Whether a separating cut was added.
        """
        child_key: Tuple[Tuple[int, ...], int] = (tuple(int(i) for i in child_indices), child_scenario)
        session: Union[CachedHighsStage, None] = self._cached_stages.get(child_key, None)
        cut: Union[SddpCut, None] = None
        if session is not None and session._native_model.getModelStatus() == highspy.HighsModelStatus.kInfeasible:
            cut = session.make_feasibility_cut(parent_stage, energy_0, fluid_level_0)
            if cut is None:
                # An unscaled re-solve can provide a certifiable ray without discarding residuals.
                solver: highspy.Highs = session._native_model
                option_status: highspy.HighsStatus
                original_scale: int
                option_status, original_scale = solver.getOptionValue("simplex_scale_strategy")
                if option_status == highspy.HighsStatus.kOk and original_scale != 0:
                    solver.clearSolver()
                    try:
                        solver.setOptionValue("simplex_scale_strategy", 0)
                        solver.run()
                        if solver.getModelStatus() == highspy.HighsModelStatus.kInfeasible:
                            cut = session.make_feasibility_cut(parent_stage, energy_0, fluid_level_0)
                        else:
                            pass
                    finally:
                        solver.setOptionValue("simplex_scale_strategy", original_scale)
                    if cut is not None:
                        self.logger.add_info("SDDP recovered an infeasibility certificate using an unscaled solve")
                    else:
                        pass
                else:
                    pass
            else:
                pass
        else:
            pass
        added: bool = False
        if cut is not None:
            parent_key: Tuple[int, ...] = tuple(int(i) for i in parent_indices)
            for parent_scenario in range(len(probabilities)):
                probability: float = float(probabilities[child_scenario])
                if use_markov:
                    probability = float(transition_matrix[parent_scenario, child_scenario])
                else:
                    pass
                if probability > 0.0:
                    key: Tuple[Tuple[int, ...], int] = (parent_key, parent_scenario)
                    existing: Union[List[SddpCut], None] = self._feasibility_cuts.get(key, None)
                    if existing is None:
                        self._feasibility_cuts[key] = [cut]
                    else:
                        existing.append(cut)
                    added = True
                else:
                    pass
        else:
            pass
        return added


class SddpHm3Driver(SddpDriver):
    """Cached native HiGHS experiment with a canonical hm3 reservoir formulation."""

    __slots__ = ()

    def __init__(
        self,
        grid: MultiCircuit,
        options: SddpOptions,
        time_indices: Union[IntVec, None] = None,
        clustering_results: Union[ClusteringResults, None] = None,
        engine: EngineType = EngineType.VeraGrid,
    ) -> None:
        """Initialize the hm3 formulation while preserving public m3 results.

        :param grid: Study circuit.
        :param options: SDDP options restricted to the continuous PuLP/HiGHS path.
        :param time_indices: Optional modeled time-index subset.
        :param clustering_results: Optional clustering results.
        :param engine: Calculation engine.
        :return: None.
        """
        SddpDriver.__init__(
            self,
            grid=grid,
            options=options,
            time_indices=time_indices,
            fluid_volume_scale_m3=1e6,
            clustering_results=clustering_results,
            engine=engine,
        )

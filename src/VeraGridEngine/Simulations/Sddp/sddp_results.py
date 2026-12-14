# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from typing import List, Tuple, Union, TYPE_CHECKING
import numpy as np
import numpy.typing as npt
import pandas as pd

from VeraGridEngine.basic_structures import IntVec, Vec, StrVec, Mat
from VeraGridEngine.Simulations.results_table import ResultsTable
from VeraGridEngine.Simulations.results_template import ResultsProperty
from VeraGridEngine.Simulations.OPF.opf_ts_results import OptimalPowerFlowTimeSeriesResults
from VeraGridEngine.Simulations.Sddp.sddp_cut import (
    SddpCut,
    evaluate_fcf_cuts,
    load_cuts_from_json,
    save_cuts_to_json,
)
from VeraGridEngine.enumerations import DeviceType, ResultTypes, StudyResultsType

if TYPE_CHECKING:
    from VeraGridEngine.Simulations.Clustering.clustering_results import ClusteringResults


class SddpResults(OptimalPowerFlowTimeSeriesResults):
    """
    Results container for Stochastic Dual Dynamic Programming (SDDP) studies.

    Inherits all chronological time-series arrays from ``OptimalPowerFlowTimeSeriesResults``
    (holding the probability-weighted expected trajectory across scenarios, including
    ``fluid_node_fluid_value`` and ``battery_energy_value``) and extends them with:
    - Stage-level Benders cuts approximating the Future Cost Function (FCF)
    - Stage-boundary marginal water values and battery electricity values
    - Convergence history of SDDP lower and upper bounds
    - Scenario-by-scenario 3D trajectories of storage states and marginal storage values
    """

    LOCAL_RESULTS_DECLARATIONS = (
        ResultsProperty(name="lower_bounds", tpe=Vec, old_names=list(), expandable=False),
        ResultsProperty(name="upper_bounds", tpe=Vec, old_names=list(), expandable=False),
        ResultsProperty(name="policy_cost_standard_errors", tpe=Vec, old_names=list(), expandable=False),
        ResultsProperty(name="policy_evaluation_costs", tpe=Vec, old_names=list(), expandable=False),
        ResultsProperty(name="policy_evaluation_mean", tpe=float, old_names=list(), expandable=False),
        ResultsProperty(name="policy_evaluation_interval", tpe=Vec, old_names=list(), expandable=False),
        ResultsProperty(name="training_converged", tpe=bool, old_names=list(), expandable=False),
        ResultsProperty(name="stage_water_values", tpe=Mat, old_names=list(), expandable=False),
        ResultsProperty(name="stage_battery_values", tpe=Mat, old_names=list(), expandable=False),
        ResultsProperty(name="scenario_total_cost", tpe=Vec, old_names=list(), expandable=False),
        ResultsProperty(name="stage_start_indices", tpe=IntVec, old_names=list(), expandable=False),
        ResultsProperty(name="stage_end_indices", tpe=IntVec, old_names=list(), expandable=False),
    )

    __slots__ = (
        "n_stages",
        "n_scenarios",
        "sbase",
        "stage_start_indices",
        "stage_end_indices",
        "stage_cuts",
        "scenario_stage_cuts",
        "battery_min_energy_mwh",
        "battery_max_energy_mwh",
        "fluid_min_level_m3",
        "fluid_max_level_m3",
        "lower_bounds",
        "upper_bounds",
        "policy_cost_standard_errors",
        "policy_evaluation_costs",
        "policy_evaluation_mean",
        "policy_evaluation_interval",
        "training_converged",
        "stage_water_values",
        "stage_battery_values",
        "scenario_fluid_level",
        "scenario_fluid_value",
        "scenario_battery_energy",
        "scenario_battery_value",
        "scenario_total_cost",
        "_converged_vec",
    )

    def __init__(
        self,
        bus_names: StrVec,
        branch_names: StrVec,
        load_names: StrVec,
        generator_names: StrVec,
        battery_names: StrVec,
        shunt_like_names: StrVec,
        hvdc_names: StrVec,
        vsc_names: StrVec,
        fuel_names: StrVec,
        emission_names: StrVec,
        technology_names: StrVec,
        fluid_node_names: StrVec,
        fluid_path_names: StrVec,
        fluid_injection_names: StrVec,
        nt: int,
        n_stages: int = 1,
        n_scenarios: int = 1,
        time_array: object = None,
        bus_types: object = (),
        clustering_results: Union[None, ClusteringResults] = None,
    ) -> None:
        """
        Construct the SDDP results container.

        :param bus_names: Bus names array.
        :param branch_names: Branch names array.
        :param load_names: Load names array.
        :param generator_names: Generator names array.
        :param battery_names: Battery names array.
        :param shunt_like_names: Shunt names array.
        :param hvdc_names: HVDC names array.
        :param vsc_names: VSC names array.
        :param fuel_names: Fuel names array.
        :param emission_names: Emission names array.
        :param technology_names: Technology names array.
        :param fluid_node_names: Fluid node (reservoir) names array.
        :param fluid_path_names: Fluid path (river/conduit) names array.
        :param fluid_injection_names: Fluid injection (turbine/pump/p2x) names array.
        :param nt: Number of modeled time steps.
        :param n_stages: Number of SDDP stages.
        :param n_scenarios: Number of stochastic scenarios.
        :param time_array: Datetime array for the modeled horizon.
        :param bus_types: Bus types array.
        :param clustering_results: Optional clustering results.
        :return: None.
        """
        self._converged_vec: npt.NDArray[np.bool_] = np.empty(nt, dtype=bool)
        OptimalPowerFlowTimeSeriesResults.__init__(
            self,
            bus_names=bus_names,
            branch_names=branch_names,
            load_names=load_names,
            generator_names=generator_names,
            battery_names=battery_names,
            shunt_like_names=shunt_like_names,
            hvdc_names=hvdc_names,
            vsc_names=vsc_names,
            fuel_names=fuel_names,
            emission_names=emission_names,
            technology_names=technology_names,
            fluid_node_names=fluid_node_names,
            fluid_path_names=fluid_path_names,
            fluid_injection_names=fluid_injection_names,
            nt=nt,
            time_array=time_array,
            bus_types=bus_types,
            clustering_results=clustering_results,
        )

        self.name = "SDDP time series"
        self.study_results_type = StudyResultsType.Sddp

        self.n_stages: int = int(max(1, n_stages))
        self.n_scenarios: int = int(max(1, n_scenarios))
        self.sbase: float = 100.0

        n_fluid_node: int = len(fluid_node_names)
        nbat: int = len(battery_names)

        self.stage_start_indices: IntVec = np.zeros(self.n_stages, dtype=int)
        self.stage_end_indices: IntVec = np.zeros(self.n_stages, dtype=int)

        self.battery_min_energy_mwh: Vec = np.zeros(nbat, dtype=float)
        self.battery_max_energy_mwh: Vec = np.full(nbat, 100.0, dtype=float)
        self.fluid_min_level_m3: Vec = np.zeros(n_fluid_node, dtype=float)
        self.fluid_max_level_m3: Vec = np.full(n_fluid_node, 1e7, dtype=float)

        # Initialize the per-stage Benders cuts lists and scenario-conditional cut lists
        self.stage_cuts: List[List[SddpCut]] = list()
        self.scenario_stage_cuts: List[List[List[SddpCut]]] = list()
        s_idx: int
        scn_i: int
        for s_idx in range(self.n_stages):
            self.stage_cuts.append(list())
            scn_lists: List[List[SddpCut]] = list()
            for scn_i in range(self.n_scenarios):
                scn_lists.append(list())
            self.scenario_stage_cuts.append(scn_lists)

        self.lower_bounds: Vec = np.zeros(0, dtype=float)
        self.upper_bounds: Vec = np.zeros(0, dtype=float)
        self.policy_cost_standard_errors: Vec = np.zeros(0, dtype=float)
        self.policy_evaluation_costs: Vec = np.zeros(0, dtype=float)
        self.policy_evaluation_mean: float = float("nan")
        self.policy_evaluation_interval: Vec = np.full(2, np.nan, dtype=float)
        self.training_converged: bool = False

        self.stage_water_values: Mat = np.zeros((self.n_stages, n_fluid_node), dtype=float)
        self.stage_battery_values: Mat = np.zeros((self.n_stages, nbat), dtype=float)

        # Scenario-resolved 3D arrays: shape (nt, n_elm, n_scenarios)
        self.scenario_fluid_level: npt.NDArray[np.float64] = np.zeros(
            (nt, n_fluid_node, self.n_scenarios), dtype=float
        )
        self.scenario_fluid_value: npt.NDArray[np.float64] = np.zeros(
            (nt, n_fluid_node, self.n_scenarios), dtype=float
        )
        self.scenario_battery_energy: npt.NDArray[np.float64] = np.zeros(
            (nt, nbat, self.n_scenarios), dtype=float
        )
        self.scenario_battery_value: npt.NDArray[np.float64] = np.zeros(
            (nt, nbat, self.n_scenarios), dtype=float
        )
        self.scenario_total_cost: Mat = np.zeros((nt, self.n_scenarios), dtype=float)

        # Register SDDP-specific result tables
        self.available_results[ResultTypes.ReportsResults].append(ResultTypes.SddpBendersCuts)
        self.available_results[ResultTypes.ReportsResults].append(ResultTypes.SddpConvergence)
        self.available_results[ResultTypes.ReportsResults].append(ResultTypes.SddpBidCurves)

        self.available_results[ResultTypes.FluidNodeResults].append(ResultTypes.SddpStageWaterValue)
        self.available_results[ResultTypes.FluidNodeResults].extend((
            ResultTypes.SddpScenarioFluidLevelP10, ResultTypes.SddpScenarioFluidLevelP50,
            ResultTypes.SddpScenarioFluidLevelP90, ResultTypes.SddpScenarioFluidLevelMean,
            ResultTypes.SddpScenarioWaterValueP10, ResultTypes.SddpScenarioWaterValueP50,
            ResultTypes.SddpScenarioWaterValueP90, ResultTypes.SddpScenarioWaterValueMean,
        ))

        self.available_results[ResultTypes.BatteryResults].append(ResultTypes.SddpStageBatteryValue)
        self.available_results[ResultTypes.BatteryResults].extend((
            ResultTypes.SddpScenarioBatteryEnergyP10, ResultTypes.SddpScenarioBatteryEnergyP50,
            ResultTypes.SddpScenarioBatteryEnergyP90, ResultTypes.SddpScenarioBatteryEnergyMean,
        ))

    @property
    def converged(self) -> bool:
        """
        Return True when all modeled SDDP stages and time steps converged.

        :return: Boolean convergence status.
        """
        if self._converged_vec is None or len(self._converged_vec) == 0:
            return False
        else:
            return bool(np.all(self._converged_vec))

    @converged.setter
    def converged(self, value: Union[bool, npt.NDArray[np.bool_]]) -> None:
        """
        Set the convergence status from either a scalar boolean or a 1D boolean array.

        :param value: Boolean scalar or 1D array of booleans.
        :return: None.
        """
        if isinstance(value, (bool, np.bool_)):
            n_t: int = len(self._converged_vec) if self._converged_vec is not None else 1
            self._converged_vec = np.full(max(1, n_t), bool(value), dtype=bool)
        else:
            self._converged_vec = np.asarray(value, dtype=bool)

    def save_cuts_json(self, file_path: str) -> None:
        """
        Save all learned per-stage Benders cuts to a JSON file.

        :param file_path: Destination JSON file path.
        :return: None.
        """
        save_cuts_to_json(stage_cuts=self.stage_cuts, file_path=file_path)

    def load_cuts_json(self, file_path: str) -> List[List[SddpCut]]:
        """
        Load per-stage Benders cuts from a JSON file into ``self.stage_cuts``.

        :param file_path: Source JSON file path.
        :return: Loaded nested list of ``SddpCut`` objects.
        """
        loaded: List[List[SddpCut]] = load_cuts_from_json(file_path=file_path)
        self.stage_cuts = loaded
        return loaded

    def export_cuts_for_stage(
        self,
        stage_idx: int = 0,
        scn_idx: Union[int, None] = None,
    ) -> List[SddpCut]:
        """
        Return a copy of the learned Benders cuts at ``stage_idx`` suitable for passing
        into ``OptimalPowerFlowOptions(sddp_cuts=...)`` to couple short-term OPF dispatch
        with the long-term SDDP Future Cost Function.

        :param stage_idx: Stage index in ``0 .. n_stages - 1``.
        :param scn_idx: Optional Markov scenario index when ``transition_matrix`` was used.
        :return: List of ``SddpCut`` objects.
        """
        if not (0 <= stage_idx < self.n_stages):
            return list()
        else:
            if (
                scn_idx is not None
                and 0 <= scn_idx < self.n_scenarios
                and len(self.scenario_stage_cuts[stage_idx][scn_idx]) > 0
            ):
                return list(self.scenario_stage_cuts[stage_idx][scn_idx])
            else:
                return list(self.stage_cuts[stage_idx])

    def evaluate_storage_values(
        self,
        stage_idx: int,
        battery_energy_mwh: Vec,
        fluid_level_m3: Vec,
        scn_idx: Union[int, None] = None,
    ) -> Tuple[float, Vec, Vec]:
        """
        Evaluate the learned Future Cost Function (FCF) at the end of ``stage_idx`` for any
        arbitrary reservoir fluid level and battery state of charge, returning the future cost
        and active marginal water and battery values.

        :param stage_idx: Stage index in ``0 .. n_stages - 1``.
        :param battery_energy_mwh: Battery energy vector in MWh of shape ``(n_batt,)``.
        :param fluid_level_m3: Reservoir fluid level vector in m3 of shape ``(n_fluid_node,)``.
        :param scn_idx: Optional scenario index when Markov transition cuts are used.
        :return: Tuple ``(future_lp_cost, water_values_per_m3, battery_values_per_mwh)``.
        """
        cuts_to_eval: List[SddpCut] = self.export_cuts_for_stage(stage_idx=stage_idx, scn_idx=scn_idx)
        if len(cuts_to_eval) > 0:
            return evaluate_fcf_cuts(
                cuts=cuts_to_eval,
                battery_energy_mwh=battery_energy_mwh,
                fluid_level_m3=fluid_level_m3,
            )
        else:
            return (
                0.0,
                np.zeros(len(self.fluid_node_names), dtype=float),
                np.zeros(len(self.battery_names), dtype=float),
            )

    def to_bid_curves(
        self,
        stage_idx: int = 0,
        n_blocks: int = 10,
        reference_battery_energy_mwh: Union[Vec, None] = None,
        reference_fluid_level_m3: Union[Vec, None] = None,
        turbine_efficiency_mwh_per_m3: float = 1.0 / 3600.0,
        use_visited_range: bool = True,
    ) -> pd.DataFrame:
        """
        Convert the learned Benders cuts at ``stage_idx`` into piecewise-constant
        opportunity-cost bid curves across storage blocks for every hydro reservoir
        and battery in the grid.

        :param stage_idx: Stage index in ``0 .. n_stages - 1`` (default 0).
        :param n_blocks: Number of storage discretization blocks between min and max storage.
        :param reference_battery_energy_mwh: Baseline battery energy vector when sweeping other devices.
        :param reference_fluid_level_m3: Baseline reservoir volume vector when sweeping other devices.
        :param turbine_efficiency_mwh_per_m3: Conversion factor in MWh/m3 for expressing Water Value in currency/MWh.
        :param use_visited_range: If True, bound the upper sweep limit to the active range visited by Benders cuts.
        :return: Pandas DataFrame of opportunity-cost bid blocks.
        """
        nbat: int = len(self.battery_names)
        n_fluid: int = len(self.fluid_node_names)
        n_steps: int = max(2, int(n_blocks))

        if reference_battery_energy_mwh is not None:
            ref_bat: Vec = np.array(reference_battery_energy_mwh, dtype=float, copy=True)
        else:
            ref_bat = 0.5 * (self.battery_min_energy_mwh + self.battery_max_energy_mwh)

        if reference_fluid_level_m3 is not None:
            ref_fluid: Vec = np.array(reference_fluid_level_m3, dtype=float, copy=True)
        else:
            ref_fluid = 0.5 * (self.fluid_min_level_m3 + self.fluid_max_level_m3)

        columns: List[str] = [
            "Stage",
            "DeviceIndex",
            "Block",
            "StorageFrom",
            "StorageTo",
            "StorageMidpoint",
            "FutureCost_Currency",
            "MarginalValue_Currency_per_MWh",
            "MarginalValue_LP_per_Unit",
        ]
        rows: List[List[float]] = list()

        conv_mwh: float = max(1e-12, float(turbine_efficiency_mwh_per_m3))
        cuts_at_stage: List[SddpCut] = (
            self.stage_cuts[stage_idx]
            if (0 <= stage_idx < len(self.stage_cuts))
            else list()
        )

        # 1. Sweep each FluidNode reservoir from min_level to max_level
        m_idx: int
        for m_idx in range(n_fluid):
            v_min: float = float(self.fluid_min_level_m3[m_idx])
            v_max: float = float(self.fluid_max_level_m3[m_idx])
            if use_visited_range and len(cuts_at_stage) > 0:
                visited_vals: List[float] = [
                    float(c.trial_fluid_level_m3[m_idx])
                    for c in cuts_at_stage
                    if m_idx < c.trial_fluid_level_m3.size and float(c.trial_fluid_level_m3[m_idx]) > v_min
                ]
                if len(visited_vals) > 0:
                    max_visited: float = max(visited_vals)
                    v_max = min(v_max, max(v_min * 1.25, max_visited * 1.35))
                else:
                    pass
            else:
                pass
            if v_max <= v_min:
                v_max = v_min + 1.0
            else:
                pass
            edges: Vec = np.linspace(v_min, v_max, n_steps + 1)
            b_idx: int
            for b_idx in range(n_steps):
                v_lo: float = float(edges[b_idx])
                v_hi: float = float(edges[b_idx + 1])
                v_mid: float = 0.5 * (v_lo + v_hi)
                cand_fluid: Vec = ref_fluid.copy()
                cand_fluid[m_idx] = v_mid
                fcf_lp, wv_vec, _ = self.evaluate_storage_values(
                    stage_idx=stage_idx,
                    battery_energy_mwh=ref_bat,
                    fluid_level_m3=cand_fluid,
                )
                wv_lp: float = float(wv_vec[m_idx]) if m_idx < wv_vec.size else 0.0
                wv_eur_mwh: float = (wv_lp * self.sbase) / conv_mwh
                rows.append([
                    float(stage_idx),
                    float(m_idx),
                    float(b_idx + 1),
                    v_lo / 1e6,
                    v_hi / 1e6,
                    v_mid / 1e6,
                    float(fcf_lp * self.sbase),
                    wv_eur_mwh,
                    wv_lp,
                ])

        # 2. Sweep each Battery from min_energy to max_energy
        k_idx: int
        for k_idx in range(nbat):
            e_min: float = float(self.battery_min_energy_mwh[k_idx])
            e_max: float = float(self.battery_max_energy_mwh[k_idx])
            if e_max <= e_min:
                e_max = e_min + 1.0
            else:
                pass
            edges_b: Vec = np.linspace(e_min, e_max, n_steps + 1)
            b_idx_b: int
            for b_idx_b in range(n_steps):
                e_lo: float = float(edges_b[b_idx_b])
                e_hi: float = float(edges_b[b_idx_b + 1])
                e_mid: float = 0.5 * (e_lo + e_hi)
                cand_bat: Vec = ref_bat.copy()
                cand_bat[k_idx] = e_mid
                fcf_lp_b, _, bv_vec = self.evaluate_storage_values(
                    stage_idx=stage_idx,
                    battery_energy_mwh=cand_bat,
                    fluid_level_m3=ref_fluid,
                )
                bv_val: float = float(bv_vec[k_idx]) if k_idx < bv_vec.size else 0.0
                rows.append([
                    float(stage_idx),
                    float(n_fluid + k_idx),
                    float(b_idx_b + 1),
                    e_lo,
                    e_hi,
                    e_mid,
                    float(fcf_lp_b * self.sbase),
                    bv_val,
                    bv_val,
                ])

        if len(rows) == 0:
            return pd.DataFrame(np.zeros((0, len(columns)), dtype=float), columns=columns)
        else:
            return pd.DataFrame(np.array(rows, dtype=float), columns=columns)

    def cuts_to_dataframe(self) -> pd.DataFrame:
        """
        Export all learned Benders cuts across stages as a structured DataFrame.

        :return: Pandas DataFrame where each row is one Benders cut hyperplane.
        """
        columns: List[str] = ["Stage", "Iteration", "Trial", "Intercept_LP", "ExpectedCost_LP"]
        fn_name: str
        for fn_name in self.fluid_node_names:
            columns.append(f"WaterValue_{fn_name} (currency/m3)")
        bat_name: str
        for bat_name in self.battery_names:
            columns.append(f"BatteryValue_{bat_name} (currency/MWh)")

        rows: List[List[float]] = list()
        stage_idx: int
        cuts_at_stage: List[SddpCut]
        for stage_idx, cuts_at_stage in enumerate(self.stage_cuts):
            cut: SddpCut
            for cut in cuts_at_stage:
                row: List[float] = [
                    float(stage_idx),
                    float(cut.iteration),
                    float(cut.trial_idx),
                    float(cut.lp_intercept),
                    float(cut.expected_lp_cost),
                ]
                wv: float
                for wv in cut.water_values:
                    row.append(float(wv))
                bv: float
                for bv in cut.battery_values:
                    row.append(float(bv))
                rows.append(row)

        if len(rows) == 0:
            return pd.DataFrame(np.zeros((0, len(columns)), dtype=float), columns=columns)
        else:
            return pd.DataFrame(np.array(rows, dtype=float), columns=columns)

    def mdl(self, result_type: ResultTypes) -> ResultsTable:
        """
        Build a ``ResultsTable`` for the requested ``result_type``.

        :param result_type: Requested result enumeration entry.
        :return: ResultsTable instance.
        """
        # Build each statistic directly from its own scenario data.
        statistic_data: Mat | None = None
        statistic_names: StrVec = np.empty(0, dtype=str)
        statistic_device: DeviceType = DeviceType.NoDevice
        statistic_units: str = ''
        if result_type == ResultTypes.SddpScenarioFluidLevelP10:
            fluid_level_p10: Mat = np.percentile(self.scenario_fluid_level, 10.0, axis=2) * 1e-6
            statistic_data = fluid_level_p10
            statistic_names = self.fluid_node_names
            statistic_device = DeviceType.FluidNodeDevice
            statistic_units = '(hm3)'
        elif result_type == ResultTypes.SddpScenarioFluidLevelP50:
            fluid_level_p50: Mat = np.percentile(self.scenario_fluid_level, 50.0, axis=2) * 1e-6
            statistic_data = fluid_level_p50
            statistic_names = self.fluid_node_names
            statistic_device = DeviceType.FluidNodeDevice
            statistic_units = '(hm3)'
        elif result_type == ResultTypes.SddpScenarioFluidLevelP90:
            fluid_level_p90: Mat = np.percentile(self.scenario_fluid_level, 90.0, axis=2) * 1e-6
            statistic_data = fluid_level_p90
            statistic_names = self.fluid_node_names
            statistic_device = DeviceType.FluidNodeDevice
            statistic_units = '(hm3)'
        elif result_type == ResultTypes.SddpScenarioFluidLevelMean:
            fluid_level_mean: Mat = np.mean(self.scenario_fluid_level, axis=2) * 1e-6
            statistic_data = fluid_level_mean
            statistic_names = self.fluid_node_names
            statistic_device = DeviceType.FluidNodeDevice
            statistic_units = '(hm3)'
        elif result_type == ResultTypes.SddpScenarioWaterValueP10:
            water_value_p10: Mat = np.percentile(self.scenario_fluid_value, 10.0, axis=2)
            statistic_data = water_value_p10
            statistic_names = self.fluid_node_names
            statistic_device = DeviceType.FluidNodeDevice
            statistic_units = '(currency / m3)'
        elif result_type == ResultTypes.SddpScenarioWaterValueP50:
            water_value_p50: Mat = np.percentile(self.scenario_fluid_value, 50.0, axis=2)
            statistic_data = water_value_p50
            statistic_names = self.fluid_node_names
            statistic_device = DeviceType.FluidNodeDevice
            statistic_units = '(currency / m3)'
        elif result_type == ResultTypes.SddpScenarioWaterValueP90:
            water_value_p90: Mat = np.percentile(self.scenario_fluid_value, 90.0, axis=2)
            statistic_data = water_value_p90
            statistic_names = self.fluid_node_names
            statistic_device = DeviceType.FluidNodeDevice
            statistic_units = '(currency / m3)'
        elif result_type == ResultTypes.SddpScenarioWaterValueMean:
            water_value_mean: Mat = np.mean(self.scenario_fluid_value, axis=2)
            statistic_data = water_value_mean
            statistic_names = self.fluid_node_names
            statistic_device = DeviceType.FluidNodeDevice
            statistic_units = '(currency / m3)'
        elif result_type == ResultTypes.SddpScenarioBatteryEnergyP10:
            battery_energy_p10: Mat = np.percentile(self.scenario_battery_energy, 10.0, axis=2)
            statistic_data = battery_energy_p10
            statistic_names = self.battery_names
            statistic_device = DeviceType.BatteryDevice
            statistic_units = '(MWh)'
        elif result_type == ResultTypes.SddpScenarioBatteryEnergyP50:
            battery_energy_p50: Mat = np.percentile(self.scenario_battery_energy, 50.0, axis=2)
            statistic_data = battery_energy_p50
            statistic_names = self.battery_names
            statistic_device = DeviceType.BatteryDevice
            statistic_units = '(MWh)'
        elif result_type == ResultTypes.SddpScenarioBatteryEnergyP90:
            battery_energy_p90: Mat = np.percentile(self.scenario_battery_energy, 90.0, axis=2)
            statistic_data = battery_energy_p90
            statistic_names = self.battery_names
            statistic_device = DeviceType.BatteryDevice
            statistic_units = '(MWh)'
        elif result_type == ResultTypes.SddpScenarioBatteryEnergyMean:
            battery_energy_mean: Mat = np.mean(self.scenario_battery_energy, axis=2)
            statistic_data = battery_energy_mean
            statistic_names = self.battery_names
            statistic_device = DeviceType.BatteryDevice
            statistic_units = '(MWh)'
        else:
            pass

        if statistic_data is not None:
            return ResultsTable(data=statistic_data, index=pd.to_datetime(self.time_array),
                                idx_device_type=DeviceType.TimeDevice, columns=statistic_names,
                                cols_device_type=statistic_device,
                                title=f'{result_type.value} (unweighted scenario means)',
                                ylabel=statistic_units, xlabel='', units=statistic_units)
        else:
            pass
        if result_type == ResultTypes.SddpConvergence:
            n_it: int = len(self.lower_bounds)
            data: Mat = np.zeros((n_it, 2), dtype=float)
            if n_it > 0:
                data[:, 0] = self.lower_bounds
                data[:, 1] = self.upper_bounds
            else:
                pass
            idx_labels: List[str] = [f"Iter {i + 1}" for i in range(n_it)]
            return ResultsTable(
                data=data,
                index=np.array(idx_labels, dtype=str),
                idx_device_type=DeviceType.NoDevice,
                columns=np.array(["Lower Bound (LP)", "Sampled Policy Cost (LP)"], dtype=str),
                cols_device_type=DeviceType.NoDevice,
                title=str(result_type.value),
                ylabel="(LP cost units)",
                xlabel="Iteration",
                units="(LP cost units)",
            )

        elif result_type == ResultTypes.SddpStageWaterValue:
            stage_labels: List[str] = [f"Stage {s}" for s in range(self.n_stages)]
            return ResultsTable(
                data=self.stage_water_values,
                index=np.array(stage_labels, dtype=str),
                idx_device_type=DeviceType.NoDevice,
                columns=self.fluid_node_names,
                cols_device_type=DeviceType.FluidNodeDevice,
                title=str(result_type.value),
                ylabel="(currency / m3)",
                xlabel="Stage",
                units="(currency / m3)",
            )

        elif result_type == ResultTypes.SddpStageBatteryValue:
            stage_labels_b: List[str] = [f"Stage {s}" for s in range(self.n_stages)]
            return ResultsTable(
                data=self.stage_battery_values,
                index=np.array(stage_labels_b, dtype=str),
                idx_device_type=DeviceType.NoDevice,
                columns=self.battery_names,
                cols_device_type=DeviceType.BatteryDevice,
                title=str(result_type.value),
                ylabel="(currency / MWh)",
                xlabel="Stage",
                units="(currency / MWh)",
            )

        elif result_type == ResultTypes.SddpBendersCuts:
            df: pd.DataFrame = self.cuts_to_dataframe()
            row_labels: List[str] = [f"Cut {i}" for i in range(len(df))]
            return ResultsTable(
                data=df.to_numpy(dtype=float),
                index=np.array(row_labels, dtype=str),
                idx_device_type=DeviceType.NoDevice,
                columns=np.array(list(df.columns), dtype=str),
                cols_device_type=DeviceType.NoDevice,
                title=str(result_type.value),
                ylabel="",
                xlabel="",
                units="",
            )

        elif result_type == ResultTypes.SddpBidCurves:
            bid_df: pd.DataFrame = self.to_bid_curves(stage_idx=0)
            bid_labels: List[str] = [f"Offer {i}" for i in range(len(bid_df))]
            return ResultsTable(
                data=bid_df.to_numpy(dtype=float),
                index=np.array(bid_labels, dtype=str),
                idx_device_type=DeviceType.NoDevice,
                columns=np.array(list(bid_df.columns), dtype=str),
                cols_device_type=DeviceType.NoDevice,
                title=str(result_type.value),
                ylabel="(currency / MWh)",
                xlabel="Storage Block",
                units="(currency / MWh)",
            )

        else:
            return super().mdl(result_type=result_type)

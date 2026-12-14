# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from typing import List
import numpy as np
import pandas as pd
import pytest

import VeraGridEngine.api as gce
from VeraGridEngine.Simulations.Clustering.clustering_results import ClusteringResults
from VeraGridEngine.Simulations.driver_handler import create_driver
from VeraGridEngine.IO.veragrid.pack_unpack import gather_model_as_jsons, parse_veragrid_data
from VeraGridEngine.data_logger import DataLogger
from VeraGridEngine.basic_structures import Logger
from VeraGridEngine.Simulations.Sddp.sddp_driver import (
    SddpDriver, build_scenario_transition_matrix, get_initial_storage_states,
)
from VeraGridEngine.Simulations.Sddp.sddp_cut import SddpCut, evaluate_fcf_cuts, prune_dominated_cuts, select_level1_cuts
from VeraGridEngine.Simulations.OPF.Formulations.Linear.linear_opf_ts import run_linear_opf_ts
from VeraGridEngine.Simulations.OPF.Formulations.Linear.linear_opf_vars import get_model_step_hours
from VeraGridEngine.Simulations.OPF.Formulations.Linear.linear_opf_hydro import get_hydro_power_to_flow_coeff


def test_sddp_irregular_block_duration_uses_global_index() -> None:
    """Keep each block's duration when a stage starts partway through the horizon.

    :return: None.
    """
    time_array: pd.DatetimeIndex = pd.to_datetime([
        "2026-01-01 00:00", "2026-01-01 01:00", "2026-01-01 03:00",
        "2026-01-01 08:00", "2026-01-01 15:00",
    ])
    assert get_model_step_hours(time_array, 0, 3) == 5.0
    assert get_model_step_hours(time_array, 1, 4) == 7.0


def test_sddp_block_cost_weights_duration() -> None:
    """Match an irregular block model to the equivalent hourly dispatch cost.

    :return: None.
    """
    block_grid: gce.MultiCircuit = gce.MultiCircuit(name="duration test")
    bus: gce.Bus = gce.Bus(name="bus", Vnom=110.0, is_slack=True)
    block_grid.add_bus(bus)
    block_grid.add_generator(bus, gce.Generator(name="generator", Pmax=100.0, Cost=20.0))
    block_grid.add_load(bus, gce.Load(name="load", P=50.0))
    block_grid.time_profile = pd.to_datetime(["2026-01-01 00:00", "2026-01-01 02:00", "2026-01-01 07:00"])
    block_grid.format_profiles(index=block_grid.time_profile)
    options: gce.SddpOptions = gce.SddpOptions(
        time_grouping=gce.TimeGrouping.NoGrouping, stage_lengths=[1, 2],
        n_forward_samples=1, max_iterations=3,
    )
    block_results: gce.SddpResults = gce.sddp(grid=block_grid, options=options)
    hourly_grid: gce.MultiCircuit = block_grid.copy()
    hourly_grid.delete_profiles()
    hourly_grid.format_profiles(index=pd.date_range("2026-01-01", periods=9, freq="1h"))
    hourly_options: gce.SddpOptions = gce.SddpOptions(
        time_grouping=gce.TimeGrouping.NoGrouping, stage_length=9,
        n_forward_samples=1, max_iterations=3,
    )
    hourly_results: gce.SddpResults = gce.sddp(grid=hourly_grid, options=hourly_options)
    assert np.isclose(block_results.policy_evaluation_mean, hourly_results.policy_evaluation_mean, rtol=1e-8)
    assert np.allclose(block_results.bus_shadow_prices[:, 0], hourly_results.bus_shadow_prices[0, 0])


def test_sddp_stage_specific_discount_factors() -> None:
    """Apply each stage's discount when propagating and evaluating future cost.

    :return: None.
    """
    grid: gce.MultiCircuit = gce.MultiCircuit(name="discounted stages")
    bus: gce.Bus = gce.Bus(name="bus", Vnom=110.0, is_slack=True)
    grid.add_bus(bus)
    grid.add_generator(bus, gce.Generator(name="generator", Pmax=100.0, Cost=20.0))
    grid.add_load(bus, gce.Load(name="load", P=50.0))
    grid.format_profiles(pd.date_range("2026-01-01", periods=3, freq="1h"))
    options: gce.SddpOptions = gce.SddpOptions(
        stage_lengths=[1, 1, 1], stage_discount_factors=[0.5, 0.8, 1.0],
        n_forward_samples=1, max_iterations=5,
    )
    results: gce.SddpResults = gce.sddp(grid=grid, options=options)
    assert results.training_converged
    assert np.isclose(results.policy_evaluation_mean, 19.0)
    assert np.isclose(results.lower_bounds[-1], 19.0)


def test_sddp_cut_matches_physical_reference() -> None:
    """Match the physical Benders row used in the gtopt cut unit test.

    At a trial volume of 50, the value is 5000 and its slope is -10.
    VeraGrid's LP cost is divided by the 100 MVA system base.

    :return: None.
    """
    empty: np.ndarray = np.zeros(0)
    cut: SddpCut = SddpCut(
        stage_idx=0, iteration=0, trial_idx=0, sbase=100.0,
        expected_lp_cost=50.0, lp_pi_battery_pu=empty, lp_pi_fluid=np.array([-0.1]),
        trial_battery_energy_mwh=empty, trial_fluid_level_m3=np.array([50.0]),
    )
    assert np.isclose(cut.lp_intercept * 100.0, 5500.0)
    assert np.isclose(cut.evaluate_lp_cost(empty, np.array([50.0])) * 100.0, 5000.0)
    assert np.isclose(cut.evaluate_lp_cost(empty, np.array([60.0])) * 100.0, 4900.0)


def _build_hydrothermal_reference_grid() -> tuple[gce.MultiCircuit, gce.FluidNode, gce.Generator]:
    """Build the common physical system for the published SDDP references.

    :return: Circuit, reservoir and thermal generator.
    """
    grid: gce.MultiCircuit = gce.MultiCircuit(name="three-stage hydrothermal reference")
    bus: gce.Bus = gce.Bus(name="bus", Vnom=110.0, is_slack=True)
    grid.add_bus(bus)
    hydro: gce.Generator = gce.Generator(name="hydro", Pmax=200.0, Cost=0.0)
    thermal: gce.Generator = gce.Generator(name="thermal", Pmax=200.0, Cost=50.0)
    grid.add_generator(bus, hydro)
    grid.add_generator(bus, thermal)
    grid.add_load(bus, gce.Load(name="demand", P=150.0))
    reservoir: gce.FluidNode = gce.FluidNode(name="reservoir", min_level=0.0, max_level=0.72,
                                             current_level=0.72, spillage_cost=0.0)
    outlet: gce.FluidNode = gce.FluidNode(name="outlet", min_level=0.0, max_level=10.0,
                                          current_level=0.0, spillage_cost=0.0)
    grid.add_fluid_node(reservoir)
    grid.add_fluid_node(outlet)
    grid.add_fluid_path(gce.FluidPath(name="outflow", source=reservoir, target=outlet,
                                     min_flow=0.0, max_flow=200.0))
    grid.add_fluid_turbine(reservoir, gce.FluidTurbine(name="turbine", plant=reservoir,
                                                       generator=hydro, efficiency=1.0,
                                                       max_flow_rate=200.0))
    grid.format_profiles(pd.date_range("2026-01-01", periods=3, freq="1h"))
    return grid, reservoir, thermal


@pytest.mark.parametrize("n_backward_workers", [1, 4])
@pytest.mark.parametrize("cut_selection", [gce.SddpCutSelection.Dominance, gce.SddpCutSelection.Level1])
def test_sddp_published_hydrothermal_reference(n_backward_workers: int, cut_selection: gce.SddpCutSelection) -> None:
    """Match the three-stage first-steps benchmark also used by gtopt.

    The scenario-tree optimum is 8333.333 currency units. Reservoir volumes
    use m3, with 3600 m3 representing one MWh of hydro generation.

    :param n_backward_workers: Number of workers used in the backward pass.
    :param cut_selection: Cut selection rule.
    :return: None.
    """
    grid: gce.MultiCircuit
    reservoir: gce.FluidNode
    thermal: gce.Generator
    grid, reservoir, thermal = _build_hydrothermal_reference_grid()
    grid.scenarios = [gce.StochasticScenario(name=str(index), probability=1.0 / 3.0) for index in range(3)]
    grid.scenarios = grid.scenarios
    reservoir.inflow_prof.set(np.tile(np.array([0.0, 50.0, 100.0]), (3, 1)))
    thermal.Cost_prof.set(np.tile(np.array([50.0, 100.0, 150.0])[:, np.newaxis], (1, 3)))
    options: gce.SddpOptions = gce.SddpOptions(stage_length=1, max_iterations=50,
                                                n_forward_samples=10, convergence_tol=1e-6,
                                                n_backward_workers=n_backward_workers, max_cuts_per_stage=1,
                                                cut_selection=cut_selection)
    driver: SddpDriver = SddpDriver(grid=grid, options=options)
    driver.run()
    assert driver.results.converged
    assert np.isclose(driver.results.lower_bounds[-1] * grid.Sbase, 8333.3333333333, rtol=1e-5)


@pytest.mark.parametrize("cut_selection", [gce.SddpCutSelection.Dominance, gce.SddpCutSelection.Level1])
def test_sddp_published_markov_hydrothermal_reference(cut_selection: gce.SddpCutSelection) -> None:
    """Match the published Markov policy graph with scenario-dependent fuel costs.

    :param cut_selection: Cut selection rule.
    :return: None.
    """
    grid: gce.MultiCircuit
    reservoir: gce.FluidNode
    thermal: gce.Generator
    grid, reservoir, thermal = _build_hydrothermal_reference_grid()
    wet: np.ndarray = np.array([1.0 / 6.0, 1.0 / 3.0, 0.5])
    dry: np.ndarray = wet[::-1]
    grid.scenarios = [gce.StochasticScenario(name=str(index), probability=float(probability))
                      for index, probability in enumerate(np.concatenate((wet, np.zeros(3))))]
    grid.scenarios = grid.scenarios
    wet_next: np.ndarray = np.concatenate((0.75 * wet, 0.25 * dry))
    dry_next: np.ndarray = np.concatenate((0.25 * wet, 0.75 * dry))
    for source_index, source in enumerate(grid.scenarios):
        probabilities: np.ndarray = wet_next if source_index < 3 else dry_next
        for target_index, target in enumerate(grid.scenarios):
            source.transition_probabilities.add_object(target, float(probabilities[target_index]))
    reservoir.inflow_prof.set(np.tile(np.array([0.0, 50.0, 100.0, 0.0, 50.0, 100.0]), (3, 1)))
    thermal.Cost_prof.set(np.array([50.0, 100.0, 150.0])[:, np.newaxis]
                          * np.array([1.5, 1.0, 0.75, 1.5, 1.0, 0.75])[np.newaxis, :])
    options: gce.SddpOptions = gce.SddpOptions(stage_length=1, max_iterations=60,
                                                n_forward_samples=10, convergence_tol=1e-6,
                                                max_cuts_per_stage=1, cut_selection=cut_selection)
    driver: SddpDriver = SddpDriver(grid=grid, options=options)
    driver.run()
    assert driver.results.converged
    assert np.isclose(driver.results.lower_bounds[-1] * grid.Sbase, 8072.9166666667, rtol=1e-5)


def test_sddp_nested_cvar_matches_exact_two_stage_cost() -> None:
    """Check the nested risk-adjusted value against a two-stage calculation.

    Each stage costs either 0 or 1000 with equal probability. Blending the
    mean and worst half equally gives 750 per stage.

    :return: None.
    """
    grid: gce.MultiCircuit = gce.MultiCircuit(name="nested CVaR reference")
    bus: gce.Bus = gce.Bus(name="bus", Vnom=110.0, is_slack=True)
    grid.add_bus(bus)
    grid.add_generator(bus, gce.Generator(name="generator", Pmax=100.0, Cost=10.0))
    load: gce.Load = gce.Load(name="load", P=100.0)
    grid.add_load(bus, load)
    grid.format_profiles(pd.date_range("2026-01-01", periods=2, freq="1h"))
    grid.scenarios = [gce.StochasticScenario(name="low", probability=0.5),
                      gce.StochasticScenario(name="high", probability=0.5)]
    grid.scenarios = grid.scenarios
    load.P_prof.set(np.array([[0.0, 100.0], [0.0, 100.0]]))
    options: gce.SddpOptions = gce.SddpOptions(stage_length=1, max_iterations=8,
                                                n_forward_samples=2, risk_measure_lambda=0.5,
                                                cvar_alpha=0.5)
    driver: SddpDriver = SddpDriver(grid=grid, options=options)
    driver.run()
    assert driver.results.converged
    assert np.isclose(driver.results.lower_bounds[-1] * grid.Sbase, 1500.0)


def test_sddp_rerun_uses_current_grid_and_clears_diagnostics() -> None:
    """Rebuild cached stages and clear prior diagnostics when a driver is reused.

    :return: None.
    """
    grid: gce.MultiCircuit = gce.MultiCircuit(name="rerun")
    bus: gce.Bus = gce.Bus(name="bus", Vnom=110.0, is_slack=True)
    grid.add_bus(bus)
    generator: gce.Generator = gce.Generator(name="generator", Pmax=100.0, Cost=10.0)
    grid.add_generator(bus, generator)
    grid.add_load(bus, gce.Load(name="load", P=50.0))
    grid.format_profiles(pd.date_range("2026-01-01", periods=2, freq="1h"))
    options: gce.SddpOptions = gce.SddpOptions(stage_length=2, n_forward_samples=1, max_iterations=3)
    driver: SddpDriver = SddpDriver(grid=grid, options=options)
    driver.run()
    assert np.isclose(driver.results.policy_evaluation_mean, 10.0)
    generator.Cost_prof.set(np.full(2, 20.0))
    driver.run()
    assert np.isclose(driver.results.policy_evaluation_mean, 20.0)
    driver.time_indices = np.zeros(0, dtype=int)
    driver.run()
    assert not driver.results.training_converged
    assert len(driver.results.lower_bounds) == 0
    assert np.isnan(driver.results.policy_evaluation_mean)


def test_sddp_rerun_rebuilds_changed_stage_partition() -> None:
    """Use current stage lengths and discounts when reusing a driver.

    :return: None.
    """
    grid: gce.MultiCircuit = gce.MultiCircuit(name="stage partition rerun")
    bus: gce.Bus = gce.Bus(name="bus", Vnom=110.0, is_slack=True)
    grid.add_bus(bus)
    grid.add_generator(bus, gce.Generator(name="generator", Pmax=100.0, Cost=20.0))
    grid.add_load(bus, gce.Load(name="load", P=50.0))
    grid.format_profiles(pd.date_range("2026-01-01", periods=3, freq="1h"))
    options: gce.SddpOptions = gce.SddpOptions(stage_length=1, discount_factor=0.5,
                                                max_iterations=5, n_forward_samples=1)
    driver: SddpDriver = SddpDriver(grid=grid, options=options)
    driver.run()
    assert np.isclose(driver.results.policy_evaluation_mean, 17.5)
    options.stage_length = 3
    options.discount_factor = 1.0
    driver.run()
    assert np.all(driver.results.converged)
    assert driver.results.n_stages == 1
    assert np.isclose(driver.results.policy_evaluation_mean, 30.0)
    options.stage_length = 1
    driver.run()
    assert np.all(driver.results.converged)
    assert driver.results.n_stages == 3
    assert np.isclose(driver.results.policy_evaluation_mean, 30.0)
    options.stage_discount_factors = [0.5]
    with pytest.raises(ValueError, match="match the stage count"):
        driver.run()
    options.stage_discount_factors = None
    options.discount_factor = -0.5
    with pytest.raises(ValueError, match="finite, nonnegative"):
        driver.run()


def test_sddp_rerun_rebuilds_changed_scenario_count() -> None:
    """Resize scenario results when scenarios are added to a reused driver.

    :return: None.
    """
    grid: gce.MultiCircuit = gce.MultiCircuit(name="scenario count rerun")
    bus: gce.Bus = gce.Bus(name="bus", Vnom=110.0, is_slack=True)
    grid.add_bus(bus)
    grid.add_generator(bus, gce.Generator(name="generator", Pmax=100.0, Cost=20.0))
    load: gce.Load = gce.Load(name="load", P=50.0)
    grid.add_load(bus, load)
    grid.format_profiles(pd.date_range("2026-01-01", periods=2, freq="1h"))
    driver: SddpDriver = SddpDriver(grid=grid, options=gce.SddpOptions(stage_length=1, max_iterations=5))
    driver.run()
    assert driver.results.n_scenarios == 1
    grid.scenarios = [gce.StochasticScenario(name="low", probability=0.5),
                      gce.StochasticScenario(name="high", probability=0.5)]
    load.P_prof.set(np.array([[30.0, 70.0], [30.0, 70.0]]))
    driver.run()
    assert np.all(driver.results.converged)
    assert driver.results.n_scenarios == 2
    assert driver.results.scenario_total_cost.shape == (2, 2)
    assert np.isclose(driver.results.lower_bounds[-1], 20.0)
    grid.scenarios = [gce.StochasticScenario(name="single", probability=1.0)]
    load.P_prof.set(np.array([50.0, 50.0]))
    driver.run()
    assert np.all(driver.results.converged)
    assert driver.results.n_scenarios == 1
    assert driver.results.scenario_total_cost.shape == (2, 1)


def test_sddp_cut_evaluation_with_large_negative_values() -> None:
    """Select the actual envelope even when every cut is below -1e30.

    :return: None.
    """
    empty: np.ndarray = np.zeros(0)
    cuts: List[SddpCut] = [
        SddpCut(0, 0, 0, 100.0, -2e31, empty, np.array([-1.0]), empty, np.array([0.0])),
        SddpCut(0, 1, 0, 100.0, -1e31, empty, np.array([-2.0]), empty, np.array([0.0])),
    ]
    value: float
    water: np.ndarray
    battery: np.ndarray
    value, water, battery = evaluate_fcf_cuts(cuts, empty, np.array([0.0]))
    assert value == -1e31
    assert np.array_equal(water, np.array([2.0]))
    assert battery.size == 0


def test_sddp_pruning_keeps_boundary_cuts() -> None:
    """Keep terminal cuts even when the number of mandatory cuts exceeds the cap.

    :return: None.
    """
    empty: np.ndarray = np.zeros(0)
    cuts: List[SddpCut] = list()
    for iteration in (-1, -1, 0, 1):
        cuts.append(SddpCut(0, iteration, 0, 100.0, 0.0, empty, empty, empty, empty))

    assert prune_dominated_cuts(cuts, 1) == cuts[:2]
    assert prune_dominated_cuts(cuts, 3) == cuts[:2]


def test_sddp_level1_reactivates_archived_cut() -> None:
    """Restore an archived plane when it becomes best at a new trial state.

    :return: None.
    """
    empty: np.ndarray = np.zeros(0)
    flat: SddpCut = SddpCut(0, 0, 0, 100.0, 0.0, np.array([0.0]), empty, np.array([0.0]), empty)
    rising: SddpCut = SddpCut(0, 1, 0, 100.0, -2.0, np.array([1.0]), empty, np.array([0.0]), empty)
    boundary: SddpCut = SddpCut(0, -1, 0, 100.0, -10.0, np.array([0.0]), empty, np.array([0.0]), empty)
    active: List[SddpCut]
    archived: List[SddpCut]
    active, archived = select_level1_cuts([flat, rising, boundary], list(), 1)
    assert active == [flat, boundary]
    assert archived == [rising]
    trial: SddpCut = SddpCut(0, 2, 0, 100.0, -100.0, np.array([0.0]), empty, np.array([500.0]), empty)
    active.append(trial)
    active, archived = select_level1_cuts(active, archived, 1)
    assert rising in active and boundary in active
    all_cuts: List[SddpCut] = [flat, rising, boundary, trial]
    for cut in all_cuts:
        state: np.ndarray = cut.trial_battery_energy_mwh
        assert np.isclose(max(item.evaluate_lp_cost(state, empty) for item in active),
                          max(item.evaluate_lp_cost(state, empty) for item in all_cuts))


def test_sddp_pruning_preserves_visited_envelope() -> None:
    """Keep active cuts even when they exceed the target count.

    :return: None.
    """
    empty: np.ndarray = np.zeros(0)
    cuts: List[SddpCut] = [
        SddpCut(0, 0, 0, 100.0, 0.0, np.array([-1.0]), empty, np.array([0.0]), empty),
        SddpCut(0, 1, 0, 100.0, 0.0, np.array([1.0]), empty, np.array([100.0]), empty),
    ]
    kept: List[SddpCut] = prune_dominated_cuts(cuts, 1)
    assert kept == cuts
    for cut in cuts:
        state: np.ndarray = cut.trial_battery_energy_mwh
        assert max(item.evaluate_lp_cost(state, empty) for item in kept) == max(
            item.evaluate_lp_cost(state, empty) for item in cuts
        )
    dominated: SddpCut = SddpCut(0, 2, 0, 100.0, -5.0, np.array([0.0]), empty, np.array([50.0]), empty)
    candidates: List[SddpCut] = [cuts[0], dominated, cuts[1]]
    assert prune_dominated_cuts(candidates, 2) == candidates
    superior: SddpCut = SddpCut(0, 3, 0, 100.0, -4.0, np.array([0.0]), empty, np.array([50.0]), empty)
    candidates = [cuts[0], dominated, superior, cuts[1]]
    kept = prune_dominated_cuts(candidates, 3)
    assert kept == [cuts[0], superior, cuts[1]]
    for energy in np.linspace(-200.0, 300.0, 21):
        state = np.array([energy])
        assert max(item.evaluate_lp_cost(state, empty) for item in kept) == max(
            item.evaluate_lp_cost(state, empty) for item in candidates
        )


def _build_sddp_test_grid(
    n_hours: int = 24,
    n_scenarios: int = 1,
) -> gce.MultiCircuit:
    """
    Construct a 2-bus hydrothermal + battery test grid for SDDP unit tests.

    :param n_hours: Number of hourly steps.
    :param n_scenarios: Number of scenarios (1 = deterministic, 3 = Dry/Normal/Wet).
    :return: Configured MultiCircuit.
    """
    grid: gce.MultiCircuit = gce.MultiCircuit(name="SDDP_Unit_Test_Grid")
    dates: pd.DatetimeIndex = pd.date_range(
        start="2026-01-01 00:00:00",
        periods=n_hours,
        freq="1h",
    )
    grid.time_profile = dates

    if n_scenarios == 3:
        grid.scenarios = [
            gce.StochasticScenario(name="Dry_HighLoad", probability=0.25),
            gce.StochasticScenario(name="Normal", probability=0.50),
            gce.StochasticScenario(name="Wet_LowLoad", probability=0.25),
        ]
    else:
        grid.scenarios = [
            gce.StochasticScenario(name="Base", probability=1.0),
        ]

    bus_1: gce.Bus = gce.Bus(name="Bus_1_Hydro", Vnom=110.0)
    bus_2: gce.Bus = gce.Bus(name="Bus_2_Load", Vnom=110.0)
    grid.add_bus(bus_1)
    grid.add_bus(bus_2)
    grid.add_line(
        gce.Line(
            name="Line_1_2",
            bus_from=bus_1,
            bus_to=bus_2,
            r=0.005,
            x=0.05,
            rate=100.0,
        )
    )

    gen_hydro: gce.Generator = gce.Generator(
        name="Hydro_Turbine_Gen",
        P=0.0,
        Pmin=0.0,
        Pmax=50.0,
        Cost=0.0,
    )
    gen_base: gce.Generator = gce.Generator(
        name="Thermal_Base_Gen",
        P=20.0,
        Pmin=0.0,
        Pmax=35.0,
        Cost=35.0,
    )
    gen_peaker: gce.Generator = gce.Generator(
        name="Thermal_Peaker_Gen",
        P=10.0,
        Pmin=0.0,
        Pmax=80.0,
        Cost=95.0,
    )
    grid.add_generator(bus=bus_1, api_obj=gen_hydro)
    grid.add_generator(bus=bus_1, api_obj=gen_base)
    grid.add_generator(bus=bus_2, api_obj=gen_peaker)

    battery: gce.Battery = gce.Battery(
        name="Grid_Battery_1",
        P=0.0,
        Pmin=-25.0,
        Pmax=25.0,
        Cost=0.5,
        Enom=60.0,
        soc=0.50,
        min_soc=0.10,
        max_soc=0.95,
        charge_efficiency=0.95,
        discharge_efficiency=0.95,
    )
    grid.add_battery(bus=bus_2, api_obj=battery)

    upper_reservoir: gce.FluidNode = gce.FluidNode(
        name="Upper_Reservoir",
        min_level=1.0,
        max_level=10.0,
        min_soc=0.10,
        max_soc=1.00,
        current_level=2.2,
        spillage_cost=500.0,
        inflow=12.0,
        loss_factor=0.0,
        bus=bus_1,
    )
    downstream_sink: gce.FluidNode = gce.FluidNode(
        name="Downstream_River_Sink",
        min_level=0.0,
        max_level=50.0,
        min_soc=0.0,
        max_soc=1.0,
        current_level=5.0,
        spillage_cost=0.0,
        inflow=0.0,
        loss_factor=0.0,
    )
    grid.add_fluid_node(upper_reservoir)
    grid.add_fluid_node(downstream_sink)
    grid.add_fluid_path(
        gce.FluidPath(
            name="Tailrace_River_Path",
            source=upper_reservoir,
            target=downstream_sink,
            min_flow=0.0,
            max_flow=200.0,
            loss_factor=0.0,
        )
    )
    grid.add_fluid_turbine(
        upper_reservoir,
        gce.FluidTurbine(
            name="Hydro_Turbine_1",
            efficiency=0.90,
            max_flow_rate=45.0,
            plant=upper_reservoir,
            generator=gen_hydro,
        ),
    )

    load: gce.Load = gce.Load(name="City_Load", P=50.0, Q=10.0)
    grid.add_load(bus=bus_2, api_obj=load)

    grid.format_profiles(index=dates)
    grid.scenarios = grid.scenarios

    hours_vec: np.ndarray = np.arange(n_hours, dtype=float)
    base_load_mw: np.ndarray = (
        48.0
        + 18.0 * np.sin(2.0 * np.pi * (hours_vec - 6.0) / 24.0)
        + 12.0 * np.sin(4.0 * np.pi * (hours_vec - 4.0) / 24.0)
    )
    base_inflow_m3s: np.ndarray = 12.0 + 4.0 * np.cos(2.0 * np.pi * hours_vec / 24.0)
    base_cost_profile: np.ndarray = (
        32.0 + 3.0 * np.cos(2.0 * np.pi * hours_vec / 24.0) + 0.15 * hours_vec
    )
    peaker_cost_profile: np.ndarray = (
        90.0 + 15.0 * np.sin(2.0 * np.pi * (hours_vec - 7.0) / 24.0) + 0.25 * hours_vec
    )

    if n_scenarios == 3:
        load.P_prof.set(
            np.column_stack([1.10 * base_load_mw, 1.00 * base_load_mw, 0.90 * base_load_mw])
        )
        upper_reservoir.inflow_prof.set(
            np.column_stack(
                [0.40 * base_inflow_m3s, 1.00 * base_inflow_m3s, 1.80 * base_inflow_m3s]
            )
        )
        gen_base.Cost_prof.set(
            np.column_stack([base_cost_profile, base_cost_profile, base_cost_profile])
        )
        gen_peaker.Cost_prof.set(
            np.column_stack([peaker_cost_profile, peaker_cost_profile, peaker_cost_profile])
        )
    else:
        load.P_prof.set(base_load_mw)
        upper_reservoir.inflow_prof.set(base_inflow_m3s)
        gen_base.Cost_prof.set(base_cost_profile)
        gen_peaker.Cost_prof.set(peaker_cost_profile)

    return grid


def test_sddp_infeasibility_ray_separates_storage_states() -> None:
    """Verify the native LP ray excludes a rejected state and retains a feasible one.

    :return: None.
    """
    grid: gce.MultiCircuit = _build_sddp_test_grid(n_hours=12, n_scenarios=1)
    driver: SddpDriver = SddpDriver(grid=grid, options=gce.SddpOptions(stage_length=6))
    energy: np.ndarray
    fluid: np.ndarray
    energy, fluid = get_initial_storage_states(grid)
    initial, session = driver._build_stage(np.arange(6, dtype=int), 0, energy, fluid, list())
    assert initial.acceptable_solution
    impossible_energy: np.ndarray = np.full(energy.shape, 1e9)
    session.update_state(impossible_energy, fluid)
    session._native_model.run()
    cut: SddpCut | None = session.make_feasibility_cut(0, impossible_energy, fluid)
    assert cut is not None
    assert cut.evaluate_lp_cost(impossible_energy, fluid) > 1e-7
    assert cut.evaluate_lp_cost(energy, fluid) <= 1e-7


def test_sddp_inactive_battery_has_no_cached_state_row() -> None:
    """An inactive battery must not be mapped to an unrelated solver row.

    :return: None.
    """
    grid: gce.MultiCircuit = _build_sddp_test_grid(n_hours=12, n_scenarios=1)
    grid.batteries[0].active = False
    grid.batteries[0].active_prof.set(np.zeros(12, dtype=bool))
    options: gce.SddpOptions = gce.SddpOptions(stage_length=6, max_iterations=5, n_forward_samples=1)
    driver: SddpDriver = SddpDriver(grid=grid, options=options)
    energy: np.ndarray
    fluid: np.ndarray
    energy, fluid = get_initial_storage_states(grid)
    initial, session = driver._build_stage(np.arange(6, dtype=int), 0, energy, fluid, list())
    assert initial.acceptable_solution
    assert session._battery_row_indices[0] == -1
    session.update_state(np.full_like(energy, 1e9), fluid)
    assert session.solve().acceptable_solution
    impossible_fluid: np.ndarray = np.full_like(fluid, -1e12)
    session.update_state(energy, impossible_fluid)
    session._native_model.run()
    cut: SddpCut | None = session.make_feasibility_cut(0, energy, impossible_fluid)
    assert cut is not None
    assert np.allclose(cut.lp_pi_battery_pu, 0.0)
    assert cut.evaluate_lp_cost(energy, impossible_fluid) > 1e-7
    assert cut.evaluate_lp_cost(energy, fluid) <= 1e-7
    driver.run()
    assert np.all(driver.results.converged)


def test_sddp_zero_capacity_turbine_is_not_an_error() -> None:
    """An unavailable turbine with zero power and flow is a valid stage input.

    :return: None.
    """
    grid: gce.MultiCircuit = _build_sddp_test_grid(n_hours=12, n_scenarios=1)
    power_limit: np.ndarray = np.full(12, 50.0)
    flow_limit: np.ndarray = np.full(12, 45.0)
    power_limit[3:6] = 0.0
    flow_limit[3:6] = 0.0
    grid.generators[0].Pmax_prof.set(power_limit)
    grid.get_fluid_turbines()[0].max_flow_rate_prof.set(flow_limit)
    driver: SddpDriver = SddpDriver(grid=grid, options=gce.SddpOptions(stage_length=6, max_iterations=5))
    driver.run()
    assert np.all(driver.results.converged)
    assert np.allclose(driver.results.generator_power[3:6, 0], 0.0)
    assert driver.logger.error_count() == 0
    logger: Logger = Logger()
    assert get_hydro_power_to_flow_coeff(1.0, 1.0, 0.0, 100.0, logger, "turbine") == 0.0
    assert logger.error_count() == 1


def test_sddp_markov_feasibility_cut_only_constrains_reachable_parents() -> None:
    """Apply a child infeasibility certificate only to parents that can reach it.

    :return: None.
    """
    grid: gce.MultiCircuit = _build_sddp_test_grid(n_hours=12, n_scenarios=3)
    driver: SddpDriver = SddpDriver(grid=grid, options=gce.SddpOptions(stage_length=6))
    energy: np.ndarray
    fluid: np.ndarray
    energy, fluid = get_initial_storage_states(grid)
    parent_indices: np.ndarray = np.arange(6, dtype=int)
    child_indices: np.ndarray = np.arange(6, 12, dtype=int)
    impossible_energy: np.ndarray = np.full_like(energy, 1e9)
    child = driver._solve_stage_subproblem(child_indices, 1, impossible_energy, fluid, list())
    assert not child.acceptable_solution
    transitions: np.ndarray = np.array([[1.0, 0.0, 0.0], [0.0, 0.5, 0.5], [0.0, 1.0, 0.0]])
    added: bool = driver._register_feasibility_cut(
        parent_stage=0, parent_indices=parent_indices, child_indices=child_indices, child_scenario=1,
        energy_0=impossible_energy, fluid_level_0=fluid, probabilities=np.array([0.25, 0.5, 0.25]),
        transition_matrix=transitions, use_markov=True,
    )
    assert added
    parent_key: tuple[int, ...] = tuple(parent_indices)
    assert (parent_key, 0) not in driver._feasibility_cuts
    for parent_scenario in (1, 2):
        cuts: List[SddpCut] = driver._feasibility_cuts[(parent_key, parent_scenario)]
        assert len(cuts) == 1
        assert cuts[0].evaluate_lp_cost(impossible_energy, fluid) > 1e-7
        assert cuts[0].evaluate_lp_cost(energy, fluid) <= 1e-7


def test_sddp_recovers_from_infeasible_forward_state() -> None:
    """Recover when a later water withdrawal needs more storage than the first policy saves.

    :return: None.
    """
    grid: gce.MultiCircuit = _build_sddp_test_grid(n_hours=12, n_scenarios=1)
    inflow: np.ndarray = np.full(12, 12.0)
    inflow[6:] = -50.0
    grid.fluid_nodes[0].inflow_prof.set(inflow)
    options: gce.SddpOptions = gce.SddpOptions(
        time_grouping=gce.TimeGrouping.NoGrouping, stage_length=6,
        max_iterations=30, n_forward_samples=1,
    )
    driver: SddpDriver = SddpDriver(grid=grid, options=options)
    driver.run()
    assert driver.results.training_converged
    assert driver.results.converged
    assert sum(len(cuts) for cuts in driver._feasibility_cuts.values()) > 0
    assert np.isclose(driver.results.lower_bounds[-1], driver.results.upper_bounds[-1], rtol=1e-5)


def test_sddp_native_training_values_and_cut_removal() -> None:
    """Match full OPF results and a rebuilt model after removing an active cut.

    :return: None.
    """
    grid: gce.MultiCircuit = _build_sddp_test_grid(n_hours=12, n_scenarios=1)
    driver: SddpDriver = SddpDriver(grid=grid, options=gce.SddpOptions(
        stage_length=6, max_iterations=2, cut_selection=gce.SddpCutSelection.Level1,
    ))
    driver.run()
    energy: np.ndarray
    fluid: np.ndarray
    energy, fluid = get_initial_storage_states(grid)
    indices: np.ndarray = np.arange(6, dtype=int)
    cut1: SddpCut = SddpCut(0, 0, 0, grid.Sbase, 0.0, np.zeros(energy.size),
                            np.zeros(fluid.size), energy, fluid)
    cut2: SddpCut = SddpCut(0, 1, 0, grid.Sbase, 1.0, np.zeros(energy.size),
                            np.zeros(fluid.size), energy, fluid)
    driver._solve_stage_subproblem(indices, 0, energy, fluid, [cut1, cut2])
    cached = driver._cached_stages[(tuple(indices), 0)]
    lean = driver._solve_stage_subproblem(indices, 0, energy, fluid, [cut2], training=True)
    assert driver._cached_stages[(tuple(indices), 0)] is cached
    full = driver._solve_stage_subproblem(indices, 0, energy, fluid, [cut2])
    rebuilt, fresh_session = driver._build_stage(indices, 0, energy, fluid, [cut1, cut2])
    assert lean.acceptable_solution and full.acceptable_solution and rebuilt.acceptable_solution
    assert np.isclose(lean.fobj_value, full.fobj_value)
    fresh_session.remove_pruned_cuts([cut2])
    rebuilt = fresh_session.solve()
    assert np.isclose(full.fobj_value, rebuilt.fobj_value)
    assert np.isclose(lean.expected_future_cost, full.expected_future_cost)
    assert np.allclose(lean.battery_energy, full.batt_vars.e[-1, :])
    assert np.allclose(lean.fluid_level, full.fluid_node_vars.current_level[-1, :])
    assert np.allclose(lean.battery_dual, -full.batt_vars.energy_value[0, :])
    assert np.allclose(lean.fluid_dual, -full.fluid_node_vars.fluid_value[0, :])
    row_count: int = cached._native_model.getNumRow()
    restored = driver._solve_stage_subproblem(indices, 0, energy, fluid, [cut2, cut1])
    restored_fresh, _ = driver._build_stage(indices, 0, energy, fluid, [cut2, cut1])
    assert driver._cached_stages[(tuple(indices), 0)] is cached
    assert cached._native_model.getNumRow() == row_count
    assert np.isclose(restored.fobj_value, restored_fresh.fobj_value)


def test_sddp_reports_unrecoverable_initial_stage() -> None:
    """Explain why an infeasible initial stage cannot produce a parent cut.

    :return: None.
    """
    grid: gce.MultiCircuit = _build_sddp_test_grid(n_hours=12, n_scenarios=1)
    grid.fluid_nodes[0].inflow_prof.set(np.full(12, -1e6))
    driver: SddpDriver = SddpDriver(grid=grid, options=gce.SddpOptions(stage_length=6, max_iterations=3))
    driver.run()
    assert not np.all(driver.results.converged)
    assert any("initial stage solve failed" in entry.msg for entry in driver.logger.entries)


def test_sddp_failed_rerun_clears_previous_dispatch() -> None:
    """A failed rerun must not present dispatch from a previous successful run.

    :return: None.
    """
    grid: gce.MultiCircuit = _build_sddp_test_grid(n_hours=12, n_scenarios=1)
    driver: SddpDriver = SddpDriver(grid=grid, options=gce.SddpOptions(stage_length=6, max_iterations=5))
    driver.run()
    assert np.all(driver.results.converged)
    assert np.any(driver.results.generator_power != 0.0)
    grid.fluid_nodes[0].inflow_prof.set(np.full(12, -1e6))
    driver.run()
    assert not np.all(driver.results.converged)
    assert np.all(driver.results.generator_power == 0.0)
    assert np.all(driver.results.scenario_fluid_level == 0.0)


def test_sddp_recovers_from_infeasible_backward_scenario() -> None:
    """Train a policy that keeps enough water for a costly unsampled scenario.

    :return: None.
    """
    grid: gce.MultiCircuit = _build_sddp_test_grid(n_hours=12, n_scenarios=3)
    inflow: np.ndarray = np.full((12, 3), 12.0)
    inflow[6:, 0] = -50.0
    grid.fluid_nodes[0].inflow_prof.set(inflow)
    options: gce.SddpOptions = gce.SddpOptions(
        time_grouping=gce.TimeGrouping.NoGrouping, stage_length=6,
        max_iterations=20, n_forward_samples=1, random_seed=42,
    )
    driver: SddpDriver = SddpDriver(grid=grid, options=options)
    driver.run()
    assert driver.results.training_converged
    assert driver.results.converged
    assert sum(len(cuts) for cuts in driver._feasibility_cuts.values()) > 0
    assert np.isfinite(driver.results.lower_bounds[-1])


def test_sddp_ignores_impossible_zero_probability_scenario() -> None:
    """An impossible scenario with no probability must not invalidate a policy.

    :return: None.
    """
    grid: gce.MultiCircuit = _build_sddp_test_grid(n_hours=12, n_scenarios=3)
    grid.scenarios[0].probability = 0.5
    grid.scenarios[1].probability = 0.0
    grid.scenarios[2].probability = 0.5
    inflow: np.ndarray = np.full((12, 3), 12.0)
    inflow[:, 1] = -1e6
    grid.fluid_nodes[0].inflow_prof.set(inflow)
    driver: SddpDriver = SddpDriver(
        grid=grid, options=gce.SddpOptions(stage_length=6, max_iterations=8, n_forward_samples=1),
    )
    driver.run()
    assert np.all(driver.results.converged)
    assert np.isfinite(driver.results.policy_evaluation_mean)
    assert driver.logger.error_count() == 0
    energy: np.ndarray
    fluid: np.ndarray
    energy, fluid = get_initial_storage_states(grid)
    indices: np.ndarray = np.array([0, 2], dtype=int)
    sequential: list = driver._solve_backward_scenarios(np.arange(6, 12), energy, fluid, [list(), list()], indices)
    parallel: list = driver._solve_backward_scenarios(np.arange(6, 12), energy, fluid, [list(), list()], indices)
    assert all(result.acceptable_solution for result in parallel)
    assert np.allclose([result.fobj_value for result in sequential], [result.fobj_value for result in parallel])


def test_sddp_rejects_all_zero_scenario_probabilities() -> None:
    """Do not invent an equal distribution when every scenario has zero probability.

    :return: None.
    """
    grid: gce.MultiCircuit = _build_sddp_test_grid(n_hours=12, n_scenarios=3)
    for scenario in grid.scenarios:
        scenario.probability = 0.0
    driver: SddpDriver = SddpDriver(grid=grid, options=gce.SddpOptions(stage_length=6))
    with pytest.raises(ValueError, match="probabilit"):
        driver.run()


def test_sddp_checks_later_reachable_zero_initial_probability_scenario() -> None:
    """A Markov transition can make a zero-initial-probability scenario relevant.

    :return: None.
    """
    grid: gce.MultiCircuit = _build_sddp_test_grid(n_hours=12, n_scenarios=3)
    grid.scenarios[0].probability = 0.5
    grid.scenarios[1].probability = 0.5
    grid.scenarios[2].probability = 0.0
    transitions: np.ndarray = np.array([[0.5, 0.0, 0.5], [0.0, 0.5, 0.5], [0.0, 0.0, 1.0]])
    for source_index, source in enumerate(grid.scenarios):
        for target_index, target in enumerate(grid.scenarios):
            source.transition_probabilities.add_object(target, float(transitions[source_index, target_index]))
    inflow: np.ndarray = np.full((12, 3), 12.0)
    inflow[6:, 2] = -1e6
    grid.fluid_nodes[0].inflow_prof.set(inflow)
    driver: SddpDriver = SddpDriver(
        grid=grid, options=gce.SddpOptions(stage_length=6, max_iterations=8, n_forward_samples=1),
    )
    driver.run()
    assert not np.all(driver.results.converged)
    assert driver.logger.error_count() > 0


def test_sddp_reports_reachable_markov_paths() -> None:
    """Report valid paths when the initial scenarios cannot persist into stage two.

    :return: None.
    """
    grid: gce.MultiCircuit = _build_sddp_test_grid(n_hours=12, n_scenarios=3)
    grid.scenarios[0].probability = 0.5
    grid.scenarios[1].probability = 0.5
    grid.scenarios[2].probability = 0.0
    transitions: np.ndarray = np.array([[0.0, 0.0, 1.0], [0.0, 0.0, 1.0], [0.0, 0.0, 1.0]])
    for source_index, source in enumerate(grid.scenarios):
        for target_index, target in enumerate(grid.scenarios):
            source.transition_probabilities.add_object(target, float(transitions[source_index, target_index]))
    inflow: np.ndarray = np.full((12, 3), 12.0)
    inflow[:6, 1] = 20.0
    inflow[6:, :2] = -1e6
    grid.fluid_nodes[0].inflow_prof.set(inflow)
    driver: SddpDriver = SddpDriver(
        grid=grid, options=gce.SddpOptions(stage_length=6, max_iterations=8, n_forward_samples=1),
    )
    driver.run()
    assert np.all(driver.results.converged)
    assert np.isfinite(driver.results.policy_evaluation_mean)
    assert driver.logger.error_count() == 0
    assert np.allclose(driver.results.fluid_node_current_level[6:, :],
                       driver.results.scenario_fluid_level[6:, :, 2])
    assert np.allclose(driver.results.scenario_fluid_level[6:, :, :2], 0.0)
    rng: np.random.Generator = np.random.default_rng(np.random.SeedSequence([driver.options.random_seed, 1]))
    counts: np.ndarray = np.zeros(3, dtype=int)
    for sample in range(driver.options.n_policy_samples):
        initial: int = int(rng.choice(3, p=np.array([0.5, 0.5, 0.0])))
        counts[initial] += 1
        rng.choice(3, p=transitions[initial, :])
    expected_level: np.ndarray = (
        counts[0] * driver.results.scenario_fluid_level[5, :, 0]
        + counts[1] * driver.results.scenario_fluid_level[5, :, 1]
    ) / driver.options.n_policy_samples
    assert not np.allclose(driver.results.scenario_fluid_level[5, :, 0],
                           driver.results.scenario_fluid_level[5, :, 1])
    assert np.allclose(driver.results.fluid_node_current_level[5, :], expected_level)


def test_sddp_terminal_salvage_policy_cost() -> None:
    """Include terminal salvage when calculating the deterministic policy cost.

    :return: None.
    """
    grid: gce.MultiCircuit = _build_sddp_test_grid(n_hours=12, n_scenarios=1)
    options: gce.SddpOptions = gce.SddpOptions(
        time_grouping=gce.TimeGrouping.NoGrouping,
        stage_length=6,
        max_iterations=25,
        n_forward_samples=1,
        terminal_battery_value=10.0,
        convergence_tol=1e-5,
    )
    results: gce.SddpResults = gce.sddp(grid=grid, options=options)
    assert results.training_converged
    assert np.isclose(results.lower_bounds[-1], results.upper_bounds[-1], rtol=1e-5, atol=1e-5)


def test_sddp_parallel_backward_matches_sequential() -> None:
    """Check that parallel scenario solves preserve cuts and policy results.

    :return: None.
    """
    grid: gce.MultiCircuit = _build_sddp_test_grid(n_hours=12, n_scenarios=3)
    serial_options: gce.SddpOptions = gce.SddpOptions(
        time_grouping=gce.TimeGrouping.NoGrouping, stage_length=4, max_iterations=4,
        n_forward_samples=4, n_backward_workers=1, random_seed=32,
    )
    parallel_options: gce.SddpOptions = gce.SddpOptions(
        time_grouping=gce.TimeGrouping.NoGrouping, stage_length=4, max_iterations=4,
        n_forward_samples=4, n_backward_workers=3, random_seed=32,
    )
    serial: gce.SddpResults = gce.sddp(grid=grid, options=serial_options)
    parallel: gce.SddpResults = gce.sddp(grid=grid, options=parallel_options)
    assert np.allclose(serial.lower_bounds, parallel.lower_bounds, rtol=1e-7, atol=1e-7)
    assert np.allclose(serial.upper_bounds, parallel.upper_bounds, rtol=1e-7, atol=1e-7)
    assert np.allclose(serial.fluid_node_current_level, parallel.fluid_node_current_level, atol=1e-6)


def test_sddp_deterministic_equivalence() -> None:
    """
    Verify that 4-stage SDDP on a deterministic 24-hour hydrothermal + battery system
    converges to the exact monolithic 24-hour Linear OPF objective, deliverable storage
    trajectory, and Stage-0 marginal water and battery values.
    """
    grid: gce.MultiCircuit = _build_sddp_test_grid(n_hours=24, n_scenarios=1)

    opf_opts: gce.OptimalPowerFlowOptions = gce.OptimalPowerFlowOptions(
        zonal_grouping=gce.ZonalGrouping.NoGrouping,
        time_grouping=gce.TimeGrouping.NoGrouping,
        mip_solver=gce.MIPSolvers.HIGHS,
    )
    mono_drv: gce.OptimalPowerFlowTimeSeriesDriver = gce.OptimalPowerFlowTimeSeriesDriver(
        grid=grid,
        options=opf_opts,
        scn_idx=0,
    )
    mono_drv.run()

    sddp_opts: gce.SddpOptions = gce.SddpOptions(
        time_grouping=gce.TimeGrouping.NoGrouping,
        stage_length=6,
        zonal_grouping=gce.ZonalGrouping.NoGrouping,
        mip_solver=gce.MIPSolvers.HIGHS,
        max_iterations=25,
        n_forward_samples=1,
        convergence_tol=1e-5,
        discount_factor=1.0,
        risk_measure_lambda=0.0,
        opf_options=opf_opts,
    )
    sddp_res: gce.SddpResults = gce.sddp(grid=grid, options=sddp_opts)

    final_lb: float = float(sddp_res.lower_bounds[-1])
    final_ub: float = float(sddp_res.upper_bounds[-1])
    assert np.isclose(final_lb, final_ub, rtol=1e-5)
    assert sddp_res.training_converged
    assert np.isnan(sddp_res.policy_cost_standard_errors[-1])
    assert np.isclose(sddp_res.policy_evaluation_mean, final_ub, rtol=1e-5)

    # Combined deliverable storage in MWh (1 m3 = 1/3600 MWh + battery SoC * 0.95)
    turbine_eff_mwh_per_m3: float = 1.0 / 3600.0
    mono_deliv: np.ndarray = (
        mono_drv.results.fluid_node_current_level[:, 0] * turbine_eff_mwh_per_m3
        + mono_drv.results.battery_energy[:, 0] * 0.95
    )
    sddp_deliv: np.ndarray = (
        sddp_res.fluid_node_current_level[:, 0] * turbine_eff_mwh_per_m3
        + sddp_res.battery_energy[:, 0] * 0.95
    )
    assert np.allclose(mono_deliv, sddp_deliv, atol=1e-4)

    # Stage-0 Water Value and Battery Value equivalence
    assert np.isclose(
        mono_drv.results.fluid_node_fluid_value[0, 0],
        sddp_res.fluid_node_fluid_value[0, 0],
        atol=1e-5,
    )
    assert np.isclose(
        mono_drv.results.battery_energy_value[0, 0],
        sddp_res.battery_energy_value[0, 0],
        atol=1e-5,
    )


def test_sddp_coupling_into_short_term_opf() -> None:
    """
    Verify that passing Stage-0 Benders cuts learned by SDDP into a short-term (6-hour)
    OptimalPowerFlowTimeSeriesDriver eliminates the end-of-horizon storage emptying effect
    and matches the exact Stage-0 terminal storage of the full 24-hour optimal policy.
    """
    grid_24h: gce.MultiCircuit = _build_sddp_test_grid(n_hours=24, n_scenarios=1)
    sddp_opts: gce.SddpOptions = gce.SddpOptions(
        time_grouping=gce.TimeGrouping.NoGrouping,
        stage_length=6,
        max_iterations=20,
        n_forward_samples=1,
        convergence_tol=1e-5,
    )
    sddp_res: gce.SddpResults = gce.sddp(grid=grid_24h, options=sddp_opts)
    stage0_cuts: List[gce.SddpCut] = sddp_res.export_cuts_for_stage(stage_idx=0)
    assert len(stage0_cuts) > 0

    first_6h_indices: np.ndarray = np.arange(0, 6, dtype=int)

    # 1. Myopic 6-hour OPF without SDDP cuts (empties storage at hour 5)
    myopic_opts: gce.OptimalPowerFlowOptions = gce.OptimalPowerFlowOptions(
        zonal_grouping=gce.ZonalGrouping.NoGrouping,
        time_grouping=gce.TimeGrouping.NoGrouping,
        mip_solver=gce.MIPSolvers.HIGHS,
        sddp_cuts=None,
    )
    myopic_drv: gce.OptimalPowerFlowTimeSeriesDriver = gce.OptimalPowerFlowTimeSeriesDriver(
        grid=grid_24h,
        options=myopic_opts,
        time_indices=first_6h_indices,
        scn_idx=0,
    )
    myopic_drv.run()

    # 2. Coupled 6-hour OPF with SDDP Stage-0 Benders cuts
    coupled_opts: gce.OptimalPowerFlowOptions = gce.OptimalPowerFlowOptions(
        zonal_grouping=gce.ZonalGrouping.NoGrouping,
        time_grouping=gce.TimeGrouping.NoGrouping,
        mip_solver=gce.MIPSolvers.HIGHS,
        sddp_cuts=stage0_cuts,
        sddp_discount_factor=1.0,
    )
    coupled_drv: gce.OptimalPowerFlowTimeSeriesDriver = gce.OptimalPowerFlowTimeSeriesDriver(
        grid=grid_24h,
        options=coupled_opts,
        time_indices=first_6h_indices,
        scn_idx=0,
    )
    coupled_drv.run()

    # Coupled 6h OPF preserves significantly more terminal water+battery storage than myopic 6h OPF
    turbine_eff_mwh_per_m3: float = 1.0 / 3600.0
    myopic_end_deliv: float = float(
        myopic_drv.results.fluid_node_current_level[-1, 0] * turbine_eff_mwh_per_m3
        + myopic_drv.results.battery_energy[-1, 0] * 0.95
    )
    coupled_end_deliv: float = float(
        coupled_drv.results.fluid_node_current_level[-1, 0] * turbine_eff_mwh_per_m3
        + coupled_drv.results.battery_energy[-1, 0] * 0.95
    )
    full24_end_stage0_deliv: float = float(
        sddp_res.fluid_node_current_level[5, 0] * turbine_eff_mwh_per_m3
        + sddp_res.battery_energy[5, 0] * 0.95
    )

    assert coupled_end_deliv > myopic_end_deliv + 20.0
    assert np.isclose(coupled_end_deliv, full24_end_stage0_deliv, atol=1e-4)


def test_sddp_risk_averse_cvar_and_bid_curves() -> None:
    """
    Verify Risk-Neutral vs. Risk-Averse CVaR SDDP on a 3-scenario grid, along with
    Future Cost Function evaluation, opportunity-cost bid curve export, and cut serialization.
    """
    grid: gce.MultiCircuit = _build_sddp_test_grid(n_hours=24, n_scenarios=3)

    rn_opts: gce.SddpOptions = gce.SddpOptions(
        time_grouping=gce.TimeGrouping.NoGrouping,
        stage_length=6,
        max_iterations=15,
        n_forward_samples=4,
        convergence_tol=1e-3,
        risk_measure_lambda=0.0,
        random_seed=42,
    )
    rn_res: gce.SddpResults = gce.sddp(grid=grid, options=rn_opts)

    ra_opts: gce.SddpOptions = gce.SddpOptions(
        time_grouping=gce.TimeGrouping.NoGrouping,
        stage_length=6,
        max_iterations=15,
        n_forward_samples=4,
        convergence_tol=1e-3,
        risk_measure_lambda=0.6,
        cvar_alpha=0.25,
        random_seed=42,
    )
    ra_res: gce.SddpResults = gce.sddp(grid=grid, options=ra_opts)
    assert len(ra_res.policy_cost_standard_errors) == len(ra_res.upper_bounds)
    assert np.all(np.isfinite(ra_res.policy_cost_standard_errors))
    assert len(ra_res.policy_evaluation_costs) == ra_opts.n_policy_samples
    assert np.isclose(ra_res.policy_evaluation_mean, np.mean(ra_res.policy_evaluation_costs))
    assert ra_res.policy_evaluation_interval[0] <= ra_res.policy_evaluation_mean <= ra_res.policy_evaluation_interval[1]

    # Risk-averse expected future cost at Stage 0 must dominate risk-neutral expected future cost
    fcf_rn, wv_rn, bv_rn = rn_res.evaluate_storage_values(
        stage_idx=0,
        battery_energy_mwh=np.array([25.0], dtype=float),
        fluid_level_m3=np.array([1.6e6, 5.0e6], dtype=float),
    )
    fcf_ra, wv_ra, bv_ra = ra_res.evaluate_storage_values(
        stage_idx=0,
        battery_energy_mwh=np.array([25.0], dtype=float),
        fluid_level_m3=np.array([1.6e6, 5.0e6], dtype=float),
    )
    assert fcf_ra >= fcf_rn - 1e-6
    assert wv_ra[0] >= wv_rn[0] - 1e-6
    assert bv_ra[0] >= bv_rn[0] - 1e-6

    # Bid curves generation and ResultTypes tables
    bid_df: pd.DataFrame = ra_res.to_bid_curves(stage_idx=0, n_blocks=8)
    assert len(bid_df) == 8 * (grid.get_fluid_nodes_number() + grid.get_batteries_number())
    assert np.all(bid_df["MarginalValue_Currency_per_MWh"].to_numpy() >= -1e-9)

    for rtype in (
        gce.ResultTypes.SddpConvergence,
        gce.ResultTypes.SddpStageWaterValue,
        gce.ResultTypes.SddpStageBatteryValue,
        gce.ResultTypes.SddpBendersCuts,
        gce.ResultTypes.SddpBidCurves,
    ):
        tbl = ra_res.mdl(rtype)
        assert tbl is not None

    # Cut dictionary round-trip serialization
    first_cut: gce.SddpCut = ra_res.stage_cuts[0][0]
    cut_dict = first_cut.to_dict()
    reconstructed_cut: gce.SddpCut = gce.SddpCut.from_dict(cut_dict)
    assert np.isclose(first_cut.lp_intercept, reconstructed_cut.lp_intercept)
    assert np.allclose(first_cut.lp_pi_fluid, reconstructed_cut.lp_pi_fluid)
    assert np.allclose(first_cut.lp_pi_battery_pu, reconstructed_cut.lp_pi_battery_pu)


@pytest.mark.parametrize("cut_selection", [gce.SddpCutSelection.Dominance, gce.SddpCutSelection.Level1])
def test_sddp_markov_terminal_salvage_and_cyclic(cut_selection: gce.SddpCutSelection) -> None:
    """
    Verify Markov transition matrix support, terminal salvage values, cyclic horizon
    wrap-around cuts, cut pruning, and driver_handler registration.

    :param cut_selection: Cut selection rule.
    :return: None.
    """
    grid: gce.MultiCircuit = _build_sddp_test_grid(n_hours=12, n_scenarios=3)

    # Persistent Markov transition matrix (Dry stays Dry with p=0.70, etc.)
    trans_mat: np.ndarray = np.array(
        [
            [0.70, 0.25, 0.05],
            [0.20, 0.60, 0.20],
            [0.05, 0.25, 0.70],
        ],
        dtype=float,
    )

    for from_idx, scenario_from in enumerate(grid.scenarios):
        for to_idx, scenario_to in enumerate(grid.scenarios):
            scenario_from.transition_probabilities.add_object(scenario_to, float(trans_mat[from_idx, to_idx]))

    opts: gce.SddpOptions = gce.SddpOptions(
        time_grouping=gce.TimeGrouping.NoGrouping,
        stage_length=6,
        max_iterations=8,
        n_forward_samples=4,
        convergence_tol=1e-3,
        terminal_water_value=1e-4,
        terminal_battery_value=35.0,
        cyclic_horizon=True,
        prune_cuts=True,
        max_cuts_per_stage=6,
        cut_selection=cut_selection,
        random_seed=7,
    )
    res: gce.SddpResults = gce.sddp(grid=grid, options=opts)

    assert len(res.stage_cuts[0]) > 0
    # Under persistent Markov transitions, Dry scenario (0) has higher future cost than Wet scenario (2)
    fcf_dry, wv_dry, _ = res.evaluate_storage_values(
        stage_idx=0,
        battery_energy_mwh=np.array([30.0], dtype=float),
        fluid_level_m3=np.array([1.8e6, 5.0e6], dtype=float),
        scn_idx=0,
    )
    fcf_wet, wv_wet, _ = res.evaluate_storage_values(
        stage_idx=0,
        battery_energy_mwh=np.array([30.0], dtype=float),
        fluid_level_m3=np.array([1.8e6, 5.0e6], dtype=float),
        scn_idx=2,
    )
    assert fcf_dry > fcf_wet
    assert wv_dry[0] >= wv_wet[0] - 1e-9

    # Terminal stage S-1 has non-zero water/battery valuation due to salvage + cyclic cuts
    fcf_term, wv_term, bv_term = res.evaluate_storage_values(
        stage_idx=res.n_stages - 1,
        battery_energy_mwh=np.array([20.0], dtype=float),
        fluid_level_m3=np.array([1.5e6, 5.0e6], dtype=float),
    )
    assert fcf_term > 0.0
    assert wv_term[0] > 0.0
    assert bv_term[0] > 0.0

    # Verify create_driver supports SimulationTypes.SDDP_run
    drv = create_driver(
        grid=grid,
        driver_tpe=gce.SimulationTypes.SDDP_run,
        time_indices=grid.get_all_time_indices(),
        scn_idx=0,
    )
    assert isinstance(drv, gce.SddpDriver)


def test_sddp_disables_discrete_options() -> None:
    """Disable discrete formulations before solving SDDP stages.

    :return: None.
    """
    grid: gce.MultiCircuit = _build_sddp_test_grid(n_hours=2)
    for mode in (gce.OpfDispatchMode.UnitCommitment, gce.OpfDispatchMode.GenerationExpansionPlanning):
        opf_options: gce.OptimalPowerFlowOptions = gce.OptimalPowerFlowOptions(
            add_losses_approximation=True, consider_time_up_down=True, dispatch_mode=mode)
        options: gce.SddpOptions = gce.SddpOptions(
            dispatch_mode=mode, opf_options=opf_options, max_iterations=1, n_forward_samples=1)
        driver: gce.SddpDriver = gce.SddpDriver(grid=grid, options=options)
        assert options.dispatch_mode == gce.OpfDispatchMode.Normal
        assert options.opf_options.dispatch_mode == gce.OpfDispatchMode.Normal
        assert not options.opf_options.add_losses_approximation
        assert not options.opf_options.consider_time_up_down
        assert "disabled" in str(driver.logger)
        driver.run()
        assert np.all(driver.results.converged)


def test_sddp_clustering_results_reach_driver_and_results() -> None:
    """Run SDDP on clustered indices and preserve the clustering metadata.

    :return: None.
    """
    grid: gce.MultiCircuit = _build_sddp_test_grid(n_hours=4)
    clusters: ClusteringResults = ClusteringResults(
        time_indices=np.array([0, 2], dtype=int),
        sampled_probabilities=np.array([0.5, 0.5]),
        time_array=grid.time_profile,
        original_sample_idx=np.array([0, 0, 1, 1], dtype=int),
    )
    driver: gce.SddpDriver = gce.SddpDriver(
        grid=grid,
        options=gce.SddpOptions(max_iterations=1, n_forward_samples=1),
        clustering_results=clusters,
    )
    driver.run()
    assert driver.clustering_results is clusters
    assert driver.results.clustering_results is clusters
    assert np.array_equal(driver.time_indices, clusters.time_indices)
    assert driver.results.generator_power.shape[0] == 2
    assert np.all(driver.results.converged)

    factory_driver = create_driver(grid=grid, driver_tpe=gce.SimulationTypes.SDDP_run,
                                   time_indices=grid.get_all_time_indices(), scn_idx=0,
                                   clustering_results=clusters)
    assert isinstance(factory_driver, gce.SddpDriver)
    assert factory_driver.clustering_results is clusters
    assert np.array_equal(factory_driver.time_indices, clusters.time_indices)


def test_sddp_stops_on_device_defined_integer_controls() -> None:
    """Do not produce SDDP cuts from an integer stage caused by an HVDC device.

    :return: None.
    """
    grid: gce.MultiCircuit = _build_sddp_test_grid(n_hours=2)
    grid.add_hvdc(gce.HvdcLine(bus_from=grid.buses[0], bus_to=grid.buses[1],
                               control_mode=gce.HvdcControlType.type_0_free, rate=50.0, angle_droop=1.0))
    driver: gce.SddpDriver = gce.SddpDriver(
        grid=grid, options=gce.SddpOptions(max_iterations=1, n_forward_samples=1))
    driver.run()
    assert not np.any(driver.results.converged)
    assert "device settings introduced integer variables" in str(driver.logger)


def test_sddp_warns_when_delayed_flow_crosses_stage_boundaries() -> None:
    """Make the missing in-transit state explicit for multi-stage runs.

    :return: None.
    """
    grid: gce.MultiCircuit = _build_sddp_test_grid(n_hours=4)
    options: gce.SddpOptions = gce.SddpOptions(stage_length=2, max_iterations=3,
                                                n_forward_samples=1, path_delay_steps={0: 1})
    driver: SddpDriver = SddpDriver(grid=grid, options=options)
    driver.run()
    assert any("do not carry in-transit flow" in entry.msg for entry in driver.logger.entries)


def test_sddp_scenario_statistics_keep_multiple_asset_columns() -> None:
    """Keep percentiles separate and aligned with each asset across scenarios.

    :return: None.
    """
    empty: np.ndarray = np.array([], dtype=str)
    res: gce.SddpResults = gce.SddpResults(
        bus_names=empty, branch_names=empty, load_names=empty, generator_names=empty,
        battery_names=np.array(['Battery A', 'Battery B']), shunt_like_names=empty,
        hvdc_names=empty, vsc_names=empty, fuel_names=empty, emission_names=empty,
        technology_names=empty, fluid_node_names=np.array(['Reservoir A', 'Reservoir B']),
        fluid_path_names=empty, fluid_injection_names=empty, nt=2, n_scenarios=3,
        time_array=np.array(['2026-01-01', '2026-01-02'], dtype='datetime64[D]'))
    res.scenario_fluid_level[:] = np.array([[[1, 2, 3], [10, 20, 30]],
                                            [[4, 5, 6], [40, 50, 60]]]) * 1e6
    res.scenario_battery_energy[:] = res.scenario_fluid_level / 1e6
    p50 = res.mdl(gce.ResultTypes.SddpScenarioFluidLevelP50)
    assert list(p50.cols_c) == ['Reservoir A', 'Reservoir B']
    np.testing.assert_allclose(p50.data_c, [[2, 20], [5, 50]])
    p90 = res.mdl(gce.ResultTypes.SddpScenarioBatteryEnergyP90)
    assert list(p90.cols_c) == ['Battery A', 'Battery B']
    np.testing.assert_allclose(p90.data_c, [[2.8, 28], [5.8, 58]])


def test_sddp_par_inflow_generator_delays_and_cut_persistence(tmp_path) -> None:
    """
    Verify Periodic Autoregressive PAR(p) inflow scenario generation, cascaded river
    transport delay (`path_delay_steps`), JSON cut persistence (`save_cuts_json` /
    `load_cuts_json`), warm-starting via `SddpOptions(initial_cuts=...)`, and
    scenario quantile fan result tables (`P10`, `P50`, `P90`, `Mean`).
    """
    grid: gce.MultiCircuit = _build_sddp_test_grid(n_hours=24, n_scenarios=1)

    # 1. Fit PAR(2) model to baseline inflows and generate 3 synthetic scenarios + Markov matrix
    trans_mat: np.ndarray = gce.fit_and_generate_par_inflow_scenarios(
        grid=grid,
        n_scenarios=3,
        ar_order=2,
        period=6,
        cv=0.30,
        persistence=0.65,
        random_seed=99,
    )
    assert len(grid.scenarios) == 3
    assert trans_mat.shape == (3, 3)
    assert np.allclose(np.sum(trans_mat, axis=1), 1.0)
    assert grid.fluid_nodes[0].inflow_prof.shape == (24, 3)

    # 2. Run SDDP with a 2-step river travel time delay on the spillway path (index 0)
    opts: gce.SddpOptions = gce.SddpOptions(
        time_grouping=gce.TimeGrouping.NoGrouping,
        stage_length=6,
        max_iterations=8,
        n_forward_samples=3,
        convergence_tol=1e-3,
        path_delay_steps={0: 2},
        random_seed=99,
    )
    res: gce.SddpResults = gce.sddp(grid=grid, options=opts)
    assert len(res.stage_cuts) == 4
    assert len(res.stage_cuts[0]) > 0

    # 3. Check each statistic independently against the underlying scenarios.
    for values, scale, names, group, device_type, statistics in (
        (res.scenario_fluid_level, 1e-6, res.fluid_node_names, gce.ResultTypes.FluidNodeResults,
         gce.DeviceType.FluidNodeDevice, (gce.ResultTypes.SddpScenarioFluidLevelP10,
         gce.ResultTypes.SddpScenarioFluidLevelP50, gce.ResultTypes.SddpScenarioFluidLevelP90,
         gce.ResultTypes.SddpScenarioFluidLevelMean)),
        (res.scenario_fluid_value, 1.0, res.fluid_node_names, gce.ResultTypes.FluidNodeResults,
         gce.DeviceType.FluidNodeDevice, (gce.ResultTypes.SddpScenarioWaterValueP10,
         gce.ResultTypes.SddpScenarioWaterValueP50, gce.ResultTypes.SddpScenarioWaterValueP90,
         gce.ResultTypes.SddpScenarioWaterValueMean)),
        (res.scenario_battery_energy, 1.0, res.battery_names, gce.ResultTypes.BatteryResults,
         gce.DeviceType.BatteryDevice, (gce.ResultTypes.SddpScenarioBatteryEnergyP10,
         gce.ResultTypes.SddpScenarioBatteryEnergyP50, gce.ResultTypes.SddpScenarioBatteryEnergyP90,
         gce.ResultTypes.SddpScenarioBatteryEnergyMean)),
    ):
        for offset, statistic in enumerate(statistics):
            table = res.mdl(statistic)
            assert statistic in res.available_results[group]
            assert table.cols_device_type == device_type
            np.testing.assert_array_equal(table.cols_c, names)
            assert 'unweighted scenario means' in table.title
            if offset == 3:
                expected = np.mean(values, axis=2) * scale
            else:
                expected = np.percentile(values, (10, 50, 90)[offset], axis=2) * scale
            np.testing.assert_allclose(table.data_c, expected)

    # 4. Save cuts to JSON and warm-start a new SDDP run from loaded cuts
    cuts_json_path: str = str(tmp_path / "sddp_cuts.json")
    res.save_cuts_json(cuts_json_path)
    loaded_cuts = gce.load_cuts_from_json(cuts_json_path)
    assert len(loaded_cuts) == len(res.stage_cuts)
    assert len(loaded_cuts[0]) == len(res.stage_cuts[0])

    warm_opts: gce.SddpOptions = gce.SddpOptions(
        time_grouping=gce.TimeGrouping.NoGrouping,
        stage_length=6,
        max_iterations=2,
        n_forward_samples=3,
        convergence_tol=1e-3,
        path_delay_steps={0: 2},
        initial_cuts=loaded_cuts,
        random_seed=99,
    )
    warm_res: gce.SddpResults = gce.sddp(grid=grid, options=warm_opts)
    assert len(warm_res.stage_cuts[0]) >= len(loaded_cuts[0])
    assert warm_res.lower_bounds[0] >= res.lower_bounds[0] - 1e-6

    # 5. Verify session persistence declarations in SddpResults.data_variables
    for prop_name in ("lower_bounds", "upper_bounds", "stage_water_values", "stage_battery_values"):
        assert prop_name in warm_res.data_variables



def test_sddp_transitions_follow_circuit() -> None:
    """Keep transition associations and their scenario references across copy and load.

    :return: None.
    """
    grid: gce.MultiCircuit = _build_sddp_test_grid(n_hours=24)
    matrix: np.ndarray = gce.fit_and_generate_par_inflow_scenarios(grid=grid, n_scenarios=3, period=6)
    assert np.allclose(build_scenario_transition_matrix(grid), matrix)
    replacements: list[gce.StochasticScenario] = [scenario.copy() for scenario in grid.scenarios]
    grid.scenarios = replacements
    assert np.allclose(build_scenario_transition_matrix(grid), matrix)
    assert grid.scenarios[0].transition_probabilities.at_key(grid.scenarios[1].idtag).api_object is grid.scenarios[1]
    copied: gce.MultiCircuit = grid.copy()
    assert np.allclose(build_scenario_transition_matrix(copied), matrix)
    assert copied.scenarios[0].transition_probabilities.at_key(copied.scenarios[0].idtag).api_object is copied.scenarios[0]
    restored: gce.MultiCircuit = parse_veragrid_data(gather_model_as_jsons(grid), logger=DataLogger())
    assert np.allclose(build_scenario_transition_matrix(restored), matrix)
    assert restored.scenarios[0].transition_probabilities.at_key(restored.scenarios[0].idtag).api_object is restored.scenarios[0]
    restored.scenarios[0].transition_probabilities.at_key(restored.scenarios[0].idtag).value = 2.0
    with pytest.raises(ValueError, match="probability"):
        build_scenario_transition_matrix(restored)
    removed_id: str = restored.scenarios[1].idtag
    restored.remove_scenario(removed_id)
    assert all(scenario.transition_probabilities.at_key(removed_id) is None for scenario in restored.scenarios)


def test_legacy_sddp_transitions_are_migrated() -> None:
    """Load old transition device records into scenario associations.

    :return: None.
    """
    grid: gce.MultiCircuit = _build_sddp_test_grid(n_hours=2, n_scenarios=3)
    payload = gather_model_as_jsons(grid)
    payload["model_data"]["scenario_transition"] = [
        {"scenario_from": scenario.idtag, "scenario_to": scenario.idtag, "probability": 1.0}
        for scenario in grid.scenarios
    ]
    restored: gce.MultiCircuit = parse_veragrid_data(payload, logger=DataLogger())
    assert np.array_equal(build_scenario_transition_matrix(restored), np.eye(3))

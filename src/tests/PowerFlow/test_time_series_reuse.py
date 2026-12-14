# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Compare time-series power flow with and without numerical circuit updates."""
from pathlib import Path
import numpy as np
import pytest
import VeraGridEngine.api as vge

from VeraGridEngine.Simulations.PowerFlow.power_flow_ts_results import PowerFlowTimeSeriesResults
from VeraGridEngine.Simulations.OPF.opf_ts_results import OptimalPowerFlowTimeSeriesResults


def run_power_flow(grid: vge.MultiCircuit,
                   time_indices: np.ndarray,
                   use_update: bool,
                   scn_idx: int,
                   opf_results: OptimalPowerFlowTimeSeriesResults | None = None) -> PowerFlowTimeSeriesResults:
    """Run one power-flow time series using the requested compilation strategy.

    :param grid: Profiled grid.
    :param time_indices: Ordered time indices.
    :param use_update: Whether to reuse numerical data.
    :param scn_idx: Profile scenario.
    :param opf_results: Optional time-series OPF dispatch.
    :return: Power-flow results.
    """
    options: vge.PowerFlowOptions = vge.PowerFlowOptions(
        solver_type=vge.SolverType.NR, tolerance=1e-8, use_numerical_circuit_update=use_update)
    driver: vge.PowerFlowTimeSeriesDriver = vge.PowerFlowTimeSeriesDriver(
        grid=grid, options=options, time_indices=time_indices, scn_idx=scn_idx,
        opf_time_series_results=opf_results)
    driver.run()
    return driver.results


def assert_same_power_flow(actual: PowerFlowTimeSeriesResults,
                           expected: PowerFlowTimeSeriesResults) -> None:
    """Compare the time-dependent electrical outputs and convergence state.

    :param actual: Results using numerical updates.
    :param expected: Results using full compilation.
    :return: None.
    """
    np.testing.assert_array_equal(actual.converged_values, expected.converged_values)
    for actual_values, expected_values in (
            (actual.voltage, expected.voltage), (actual.S, expected.S),
            (actual.Sf, expected.Sf), (actual.St, expected.St),
            (actual.If, expected.If), (actual.It, expected.It),
            (actual.tap_module, expected.tap_module), (actual.tap_angle, expected.tap_angle),
            (actual.loading, expected.loading), (actual.losses, expected.losses),
            (actual.hvdc_Pf, expected.hvdc_Pf), (actual.hvdc_Pt, expected.hvdc_Pt),
            (actual.Pf_vsc, expected.Pf_vsc), (actual.St_vsc, expected.St_vsc),
            (actual.gen_p, expected.gen_p), (actual.gen_q, expected.gen_q),
            (actual.battery_p, expected.battery_p), (actual.battery_q, expected.battery_q),
            (actual.shunt_q, expected.shunt_q)):
        np.testing.assert_allclose(actual_values, expected_values, rtol=1e-9, atol=1e-9)


@pytest.mark.parametrize("use_stored_guess", (False, True))
def test_power_flow_reuse_matches_full_compilation(use_stored_guess: bool) -> None:
    """Vary demand, temperature and controls over reordered scenario steps.

    :param use_stored_guess: Select stored bus voltage profiles.
    :return: None.
    """
    path: Path = Path(__file__).resolve().parents[1] / "data" / "grids" / "case14.gridcal"
    grid: vge.MultiCircuit = vge.open_file(str(path))
    grid.create_profiles(steps=3, step_length=1, step_unit="h")
    grid.add_scenario(vge.StochasticScenario(name="alternative"))
    for load in grid.get_loads():
        for t_idx, factor in enumerate((1.0, 0.9, 1.1)):
            load.P_prof.set_at(time_index=t_idx, scn_idx=1, value=load.P * factor)
            load.Q_prof.set_at(time_index=t_idx, scn_idx=1, value=load.Q * factor)
    for line in grid.lines:
        for t_idx, temperature in enumerate((20.0, 30.0, 40.0)):
            line.temp_oper_prof.set_at(time_index=t_idx, scn_idx=1, value=temperature)
    indices: np.ndarray = np.array([2, 0, 1, 1], dtype=int)
    full_options: vge.PowerFlowOptions = vge.PowerFlowOptions(
        tolerance=1e-8, use_stored_guess=use_stored_guess, use_numerical_circuit_update=False)
    update_options: vge.PowerFlowOptions = vge.PowerFlowOptions(
        tolerance=1e-8, use_stored_guess=use_stored_guess, use_numerical_circuit_update=True)
    full = vge.PowerFlowTimeSeriesDriver(grid=grid, options=full_options, time_indices=indices, scn_idx=1)
    updated = vge.PowerFlowTimeSeriesDriver(grid=grid, options=update_options, time_indices=indices, scn_idx=1)
    full.run()
    updated.run()
    assert np.all(full.results.converged_values)
    assert_same_power_flow(updated.results, full.results)


def test_power_flow_recompiles_after_switch_reduction() -> None:
    """Closed ideal switches recover their flows and do not contaminate later steps.

    :return: None.
    """
    path: Path = Path(__file__).resolve().parents[1] / "data" / "grids" / "switch_try.gridcal"
    grid: vge.MultiCircuit = vge.open_file(str(path))
    grid.switch_devices[0].reducible = True
    indices: np.ndarray = np.arange(len(grid.time_profile), dtype=int)
    actual: PowerFlowTimeSeriesResults = run_power_flow(grid, indices, True, 0)
    expected: PowerFlowTimeSeriesResults = run_power_flow(grid, indices, False, 0)
    assert_same_power_flow(actual, expected)


def test_power_flow_reuse_with_opf_dispatch() -> None:
    """Time-indexed OPF setpoints produce the same power-flow results in both modes.

    :return: None.
    """
    path: Path = Path(__file__).resolve().parents[1] / "data" / "grids" / "case14.gridcal"
    grid: vge.MultiCircuit = vge.open_file(str(path))
    grid.create_profiles(steps=3, step_length=1, step_unit="h")
    for load in grid.get_loads():
        load.P_prof.set(arr=load.P * np.array([1.0, 0.95, 1.05]))
        load.Q_prof.set(arr=load.Q * np.array([1.0, 0.95, 1.05]))
    indices: np.ndarray = np.arange(3, dtype=int)
    opf = vge.OptimalPowerFlowTimeSeriesDriver(
        grid=grid, options=vge.OptimalPowerFlowOptions(), time_indices=indices, scn_idx=0)
    opf.run()
    assert np.all(opf.results.converged)
    actual: PowerFlowTimeSeriesResults = run_power_flow(grid, indices, True, 0, opf.results)
    expected: PowerFlowTimeSeriesResults = run_power_flow(grid, indices, False, 0, opf.results)
    assert_same_power_flow(actual, expected)

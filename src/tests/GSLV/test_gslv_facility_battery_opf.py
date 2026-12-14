"""Compare facility battery dispatch through the public OPF drivers."""

import numpy as np
import pytest

import VeraGridEngine.api as vg
from VeraGridEngine.Compilers.Gslv.activation import GSLV_AVAILABLE
from VeraGridEngine.enumerations import BatteryDispatchMode
from tests.LinearOPF.test_battery_facility_dispatch import make_facility_grid


@pytest.mark.skipif(not GSLV_AVAILABLE, reason="Licensed pygslv is required")
@pytest.mark.parametrize("scenario", (0, 1))
@pytest.mark.parametrize("selected", (False, True))
@pytest.mark.parametrize("charging", (False, True))
def test_facility_battery_profiles_across_engines(scenario: int, selected: bool, charging: bool) -> None:
    """Preserve facility budgets and time/scenario policy selection end to end.

    :param scenario: Selected source scenario column.
    :param selected: Solve only the second source time when true.
    :param charging: Encourage charging instead of discharging.
    :return: None.
    """
    # The reference fixture gives the facility 3 MW generation and 4 MW demand.
    grid: vg.MultiCircuit = make_facility_grid(BatteryDispatchMode.Grid, charging)
    grid.add_scenario(vg.StochasticScenario(name="alternative"))
    modes: np.ndarray = np.array([[BatteryDispatchMode.Grid, BatteryDispatchMode.PlantChargeAndDisCharge],
                                  [BatteryDispatchMode.PlantChargeAndDisCharge, BatteryDispatchMode.Grid]],
                                 dtype=object)
    grid.get_batteries()[0].dispatch_mode_prof = modes
    if selected:
        indices: np.ndarray = np.array([1], dtype=int)
    else:
        indices = np.array([0, 1], dtype=int)
    expected: np.ndarray = np.empty(indices.size, dtype=float)
    for row, time_index in enumerate(indices):
        if modes[time_index, scenario] == BatteryDispatchMode.Grid:
            expected[row] = -10.0 if charging else 10.0
        else:
            expected[row] = -3.0 if charging else 4.0
    # Each engine is checked against the physical allowance, not only each other.
    for engine in (vg.EngineType.VeraGrid, vg.EngineType.GSLV):
        driver: vg.OptimalPowerFlowTimeSeriesDriver = vg.OptimalPowerFlowTimeSeriesDriver(
            grid=grid, time_indices=indices, engine=engine, scn_idx=scenario)
        driver.run()
        assert driver.engine == engine
        assert np.all(driver.results.converged)
        np.testing.assert_allclose(driver.results.battery_power[:, 0], expected, atol=1e-6, rtol=0.0)
        np.testing.assert_array_equal(driver.results.load_names, grid.get_load_like_devices_names())
        np.testing.assert_allclose(driver.results.load_power,
                                   np.broadcast_to(np.array([4.0, 30.0, -3.0]), (indices.size, 3)),
                                   atol=1e-6, rtol=0.0)


@pytest.mark.skipif(not GSLV_AVAILABLE, reason="Licensed pygslv is required")
def test_facility_battery_snapshot_load_like_results() -> None:
    """Keep snapshot result names aligned with load-like device values.

    :return: None.
    """
    grid: vg.MultiCircuit = make_facility_grid(BatteryDispatchMode.Grid, True)
    for engine in (vg.EngineType.VeraGrid, vg.EngineType.GSLV):
        driver: vg.OptimalPowerFlowDriver = vg.OptimalPowerFlowDriver(grid=grid, engine=engine)
        driver.run()
        np.testing.assert_array_equal(driver.results.load_names, grid.get_load_like_devices_names())
        np.testing.assert_allclose(driver.results.load_power, [4.0, 30.0, -3.0], atol=1e-6, rtol=0.0)


def test_greedy_dispatch_keeps_load_only_results() -> None:
    """Keep the greedy solver's load-only data aligned with its names.

    :return: None.
    """
    grid: vg.MultiCircuit = make_facility_grid(BatteryDispatchMode.Grid, True)
    options: vg.OptimalPowerFlowOptions = vg.OptimalPowerFlowOptions(solver=vg.SolverType.GREEDY_DISPATCH_OPF)
    snapshot: vg.OptimalPowerFlowDriver = vg.OptimalPowerFlowDriver(grid=grid, options=options)
    snapshot.run()
    np.testing.assert_array_equal(snapshot.results.load_names, grid.get_load_names())
    assert snapshot.results.load_shedding.size == 2
    series: vg.OptimalPowerFlowTimeSeriesDriver = vg.OptimalPowerFlowTimeSeriesDriver(
        grid=grid, options=options, time_indices=np.array([0, 1], dtype=int), scn_idx=0)
    series.run()
    np.testing.assert_array_equal(series.results.load_names, grid.get_load_names())
    assert series.results.load_power.shape == (2, 2)

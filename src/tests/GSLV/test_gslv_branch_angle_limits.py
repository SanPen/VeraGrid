"""Branch-angle limits across the public linear OPF boundary."""
from pathlib import Path

import numpy as np
import pytest

import VeraGridEngine.api as vg
from VeraGridEngine.Compilers.Gslv.activation import GSLV_AVAILABLE, pg


def build_branch_angle_grid(bounds: tuple[float, float], reverse: bool, active: bool) -> vg.MultiCircuit:
    """Build the reference two-bus 50 MW economic-dispatch fixture.

    :param bounds: Signed branch-angle bounds.
    :param reverse: Put cheap generation at the receiving terminal.
    :param active: Energized state.
    :return: Circuit with a monitored-independent angle constraint.
    """
    grid: vg.MultiCircuit = vg.MultiCircuit()
    first: vg.Bus = grid.add_bus(vg.Bus(name="first", Vnom=110., is_slack=True))
    second: vg.Bus = grid.add_bus(vg.Bus(name="second", Vnom=110.))
    grid.add_line(vg.Line(bus_from=first, bus_to=second, r=.01, x=.2, rate=200.,
                         angle_min=bounds[0], angle_max=bounds[1], active=active, monitor_loading=False))
    grid.add_generator(first, vg.Generator(Pmin=0., Pmax=200., Cost=50. if reverse else 10.))
    grid.add_generator(second, vg.Generator(Pmin=0., Pmax=200., Cost=10. if reverse else 50.))
    grid.add_load(first if reverse else second, vg.Load(P=50., Cost=1000.))
    return grid


@pytest.mark.skipif(not GSLV_AVAILABLE, reason="Licensed pygslv is required")
@pytest.mark.parametrize("bounds", ((-.05, .05), (-.03, .07), (-6.28, .05), (-.05, 6.28)))
@pytest.mark.parametrize("reverse", (False, True))
@pytest.mark.parametrize("consider", (False, True))
@pytest.mark.parametrize("active", (False, True))
def test_branch_angle_dispatch(bounds: tuple[float, float], reverse: bool, consider: bool, active: bool) -> None:
    """Verify signed angle bounds independently of thermal monitoring.

    :param bounds: Lower and upper angle differences in radians.
    :param reverse: Put cheap generation at the receiving terminal.
    :param consider: Enable branch-angle constraints.
    :param active: Energized branch state.
    :return: None.
    """
    grid: vg.MultiCircuit = build_branch_angle_grid(bounds, reverse, active)
    # X=.2 and Sbase=100 give 500 MW per radian; the lower bound controls reverse flow.
    cap: float = (-bounds[0] if reverse else bounds[1]) * 500. if consider else np.inf
    cheap: float = min(50., cap) if active else 0.
    expected: np.ndarray = np.array([50. - cheap, cheap] if reverse else [cheap, 50. - cheap])
    options: vg.OptimalPowerFlowOptions = vg.OptimalPowerFlowOptions(consider_branch_angle_limits=consider)
    engine: vg.EngineType
    for engine in (vg.EngineType.VeraGrid, vg.EngineType.GSLV):
        driver: vg.OptimalPowerFlowDriver = vg.OptimalPowerFlowDriver(grid, options, engine=engine)
        driver.run()
        assert driver.engine == engine and driver.results.converged
        np.testing.assert_allclose(driver.results.generator_power, expected, atol=1e-6)
        np.testing.assert_allclose(driver.results.Sf[0].real, -cheap if reverse else cheap, atol=1e-6)
        if active:
            angles: np.ndarray = np.angle(driver.results.voltage)
            np.testing.assert_allclose(angles[0] - angles[1], (-cheap if reverse else cheap) / 500., atol=1e-9)
        else:
            pass
        np.testing.assert_allclose(driver.results.load_shedding, 0., atol=1e-6)

    grid.format_profiles(index=np.array([0, 1, 2]))
    grid.add_scenario(vg.StochasticScenario(name="alternative"))
    demands: np.ndarray = np.array([[50., 30.], [20., 10.], [60., 40.]])
    grid.loads[0].P_prof = demands
    selected: np.ndarray = np.array([2, 0, 2, 1], dtype=int)
    scenario: int
    for scenario in (0, 1):
        selected_load: np.ndarray = demands[selected, scenario]
        cheap_time: np.ndarray = np.minimum(selected_load, cap) if active else np.zeros(4)
        expected_time: np.ndarray = (np.column_stack((selected_load - cheap_time, cheap_time))
            if reverse else np.column_stack((cheap_time, selected_load - cheap_time)))
        for engine in (vg.EngineType.VeraGrid, vg.EngineType.GSLV):
            series: vg.OptimalPowerFlowTimeSeriesDriver = vg.OptimalPowerFlowTimeSeriesDriver(
                grid=grid, options=options, time_indices=selected, engine=engine, scn_idx=scenario)
            series.run()
            assert series.engine == engine and np.all(series.results.converged)
            np.testing.assert_allclose(series.results.generator_power, expected_time, atol=1e-6)
            np.testing.assert_allclose(series.results.Sf.real[:, 0], -cheap_time if reverse else cheap_time, atol=1e-6)
            np.testing.assert_allclose(series.results.load_shedding, 0., atol=1e-6)


@pytest.mark.skipif(not GSLV_AVAILABLE, reason="Licensed pygslv is required")
@pytest.mark.parametrize("bounds", ((-.05, .05), (-.03, .07), (-6.28, .05), (-.05, 6.28)))
def test_branch_angle_archive(bounds: tuple[float, float], tmp_path: Path) -> None:
    """Preserve device limits through source archive export and native import.

    :param bounds: Stored angle limits.
    :param tmp_path: Temporary archive directory.
    :return: None.
    """
    grid: vg.MultiCircuit = build_branch_angle_grid(bounds, False, True)
    path: Path = tmp_path / 'branch_angles.veragrid'
    vg.save_file(grid, str(path))
    native: pg.MultiCircuit | None = pg.read_file(str(path))
    assert native is not None
    assert native.lines[0].angle_min == bounds[0] and native.lines[0].angle_max == bounds[1]
    circuit: pg.NumericalCircuit = pg.compile(native)
    np.testing.assert_array_equal(circuit.passive_branch_data.angle_min, [bounds[0]])
    np.testing.assert_array_equal(circuit.passive_branch_data.angle_max, [bounds[1]])
    options: pg.OptimalPowerFlowOptions = pg.OptimalPowerFlowOptions(consider_branch_angle_limits=True)
    result: pg.OptimalPowerFlowResults = pg.optimal_power_flow(native, options)
    cheap: float = min(50., bounds[1] * 500.)
    assert np.all(result.converged)
    np.testing.assert_allclose(result.generator_power[0], [cheap, 50. - cheap], atol=1e-6)


@pytest.mark.skipif(not GSLV_AVAILABLE, reason="Licensed pygslv is required")
@pytest.mark.parametrize("consider", (False, True))
def test_branch_angle_infeasibility(consider: bool) -> None:
    """Report contradictory enabled bounds as infeasible without changing engines.

    :param consider: Whether the contradictory angle interval is enforced.
    :return: None.
    """
    grid: vg.MultiCircuit = build_branch_angle_grid((.1, -.1), False, True)
    options: vg.OptimalPowerFlowOptions = vg.OptimalPowerFlowOptions(consider_branch_angle_limits=consider)
    engine: vg.EngineType
    for engine in (vg.EngineType.VeraGrid, vg.EngineType.GSLV):
        driver: vg.OptimalPowerFlowDriver = vg.OptimalPowerFlowDriver(grid, options, engine=engine)
        driver.run()
        assert driver.engine == engine
        assert bool(driver.results.converged) == (not consider)
        if consider:
            pass
        else:
            np.testing.assert_allclose(driver.results.generator_power, [50., 0.], atol=1e-6)

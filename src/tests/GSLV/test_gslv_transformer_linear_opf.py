"""Transformer LP coefficients, phase signs and option parity."""
import numpy as np
import pytest

import VeraGridEngine.api as vg
from VeraGridEngine.Compilers.Gslv.activation import GSLV_AVAILABLE
from tests.LinearOPF.test_opf_tap_module import build_tap_dispatch_grid


@pytest.mark.skipif(not GSLV_AVAILABLE, reason="Licensed pygslv is required")
@pytest.mark.parametrize("tap", (0.9, 1.0, 1.1))
@pytest.mark.parametrize("update", (False, True))
def test_transformer_tap_linear_opf(tap: float, update: bool) -> None:
    """Pair the exact reference tap-dispatch fixture and its analytical optimum.

    :param tap: Stored transformer ratio.
    :param update: Reference incremental-compilation option.
    :return: None.
    """
    grid: vg.MultiCircuit = build_tap_dispatch_grid(tap)
    options: vg.OptimalPowerFlowOptions = vg.OptimalPowerFlowOptions(use_numerical_circuit_update=update)
    cheap: float = 40.0 * (tap + 2.0) / (tap + 1.0)
    driver: vg.OptimalPowerFlowDriver = vg.OptimalPowerFlowDriver(grid, options, engine=vg.EngineType.GSLV)
    driver.run()
    assert driver.engine == vg.EngineType.GSLV and driver.results.converged
    np.testing.assert_allclose(driver.results.generator_power, [cheap, 100.0 - cheap], atol=1e-6)
    np.testing.assert_allclose(driver.results.Sf.real, [40.0, cheap - 40.0, cheap - 40.0], atol=1e-6)
    angles: np.ndarray = np.angle(driver.results.voltage)
    np.testing.assert_allclose(angles[0] - angles[1], (cheap - 40.0) * .001 * tap, atol=1e-8)
    series: vg.OptimalPowerFlowTimeSeriesDriver = vg.OptimalPowerFlowTimeSeriesDriver(
        grid=grid, options=options, engine=vg.EngineType.GSLV)
    series.run()
    assert np.all(series.results.converged)
    np.testing.assert_allclose(series.results.generator_power[:, 0], cheap, atol=1e-6)
    np.testing.assert_allclose(series.results.generator_power[:, 1], np.array([100., 110.]) - cheap, atol=1e-6)
    assert grid.transformers2w[0].tap_module == tap


@pytest.mark.skipif(not GSLV_AVAILABLE, reason="Licensed pygslv is required")
@pytest.mark.parametrize("mode", (vg.TapPhaseControl.fixed, vg.TapPhaseControl.Pf, vg.TapPhaseControl.Pt))
@pytest.mark.parametrize("phase", (-0.015, 0.015))
@pytest.mark.parametrize("tap", (0.9, 1.1))
def test_transformer_phase_linear_opf(mode: vg.TapPhaseControl, phase: float, tap: float) -> None:
    """Check fixed shifts and Pf/Pt optimization using an independent flow law.

    :param mode: Phase control mode.
    :param phase: Stored phase in radians.
    :param tap: Fixed off-nominal magnitude.
    :return: None.
    """
    grid: vg.MultiCircuit = build_tap_dispatch_grid(tap)
    transformer: vg.Transformer2W = grid.transformers2w[0]
    transformer.tap_phase_control_mode = mode
    transformer.tap_phase = phase
    transformer.tap_phase_min = -0.02
    transformer.tap_phase_max = 0.03
    chosen: float = phase if mode == vg.TapPhaseControl.fixed else -0.02
    transfer: float = (40.0 - 1000.0 * chosen) / (tap + 1.0)
    cheap: float = 40.0 + transfer
    engine: vg.EngineType
    for engine in (vg.EngineType.VeraGrid, vg.EngineType.GSLV):
        driver: vg.OptimalPowerFlowDriver = vg.OptimalPowerFlowDriver(grid, engine=engine)
        driver.run()
        assert driver.engine == engine and driver.results.converged
        np.testing.assert_allclose(driver.results.generator_power, [cheap, 100.0 - cheap], atol=1e-6)
        np.testing.assert_allclose(driver.results.Sf.real, [40.0, transfer, transfer], atol=1e-6)
        np.testing.assert_allclose(driver.results.phase_shift[2], chosen, atol=1e-9)
        angles: np.ndarray = np.angle(driver.results.voltage)
        np.testing.assert_allclose(driver.results.Sf[2].real,
            100.0 * (angles[0] - angles[1] - chosen) / (0.1 * tap), atol=1e-6)


@pytest.mark.skipif(not GSLV_AVAILABLE, reason="Licensed pygslv is required")
@pytest.mark.parametrize("mode", (vg.TapPhaseControl.fixed, vg.TapPhaseControl.Pf, vg.TapPhaseControl.Pt))
@pytest.mark.parametrize("scenario", (0, 1))
def test_transformer_phase_selected_profiles(mode: vg.TapPhaseControl, scenario: int) -> None:
    """Keep selected magnitude/phase profiles consistent in flow and result rows.

    :param mode: Fixed or optimized phase.
    :param scenario: Selected profile column.
    :return: None.
    """
    grid: vg.MultiCircuit = build_tap_dispatch_grid(1.0)
    grid.format_profiles(index=np.array([0, 1, 2]))
    grid.add_scenario(vg.StochasticScenario(name="alternative"))
    transformer: vg.Transformer2W = grid.transformers2w[0]
    transformer.tap_phase_min = -0.02
    transformer.tap_phase_max = 0.03
    transformer.tap_phase_control_mode = mode
    transformer.tap_phase_control_mode_prof.fill(mode)
    phases: np.ndarray = np.array([[.015, -.015], [.02, -.02], [-.015, .015]])
    taps: np.ndarray = np.array([[.9, 1.1], [1., 1.], [1.1, .9]])
    transformer.tap_phase_prof = phases
    transformer.tap_module_prof = taps
    grid.loads[0].P_prof = np.full((3, 2), 100.0)
    selected: np.ndarray = np.array([2, 0, 2], dtype=int)
    chosen: np.ndarray = phases[selected, scenario] if mode == vg.TapPhaseControl.fixed else np.full(3, -.02)
    effective: np.ndarray = taps[selected, scenario]
    transfer: np.ndarray = (40.0 - 1000.0 * chosen) / (effective + 1.0)
    options: vg.OptimalPowerFlowOptions = vg.OptimalPowerFlowOptions()
    engine: vg.EngineType
    for engine in (vg.EngineType.VeraGrid, vg.EngineType.GSLV):
        driver: vg.OptimalPowerFlowTimeSeriesDriver = vg.OptimalPowerFlowTimeSeriesDriver(
            grid=grid, options=options, time_indices=selected, engine=engine, scn_idx=scenario)
        driver.run()
        assert driver.engine == engine and np.all(driver.results.converged)
        np.testing.assert_allclose(driver.results.generator_power[:, 0], 40.0 + transfer, atol=1e-6)
        np.testing.assert_allclose(driver.results.generator_power[:, 1], 60.0 - transfer, atol=1e-6)
        np.testing.assert_allclose(driver.results.phase_shift[:, 2], chosen, atol=1e-9)
        np.testing.assert_allclose(driver.results.Sf.real[:, 2], transfer, atol=1e-6)
    np.testing.assert_array_equal(transformer.tap_module_prof.toarray(), taps)
    np.testing.assert_array_equal(transformer.tap_phase_prof.toarray(), phases)

"""UPFC workflows through VeraGrid's production pygslv adapter."""

from pathlib import Path

import numpy as np
import pytest

import VeraGridEngine.api as vg
from VeraGridEngine.Compilers.Gslv.activation import GSLV_AVAILABLE, pg
from VeraGridEngine.enumerations import UpfcControlMode
from tests.PowerFlow.test_upfc_power_flow import _build_meshed_upfc_grid


@pytest.mark.skipif(not GSLV_AVAILABLE, reason="Licensed pygslv is required")
@pytest.mark.parametrize("solver", (vg.SolverType.NR, vg.SolverType.LM, vg.SolverType.PowellDogLeg, vg.SolverType.Linear))
@pytest.mark.parametrize("series_voltage", (False, True))
def test_upfc_power_flow_bridge(solver: vg.SolverType, series_voltage: bool) -> None:
    """Preserve UPFC equations and terminal ordering through public drivers.

    :param solver: Solver used by both engines.
    :param series_voltage: Whether the fixed series-voltage mode is selected.
    :return: None.
    """
    grid: vg.MultiCircuit
    upfc: vg.UPFC
    grid, _, _, upfc = _build_meshed_upfc_grid()
    if series_voltage:
        upfc.control_mode = UpfcControlMode.SeriesVoltage
        upfc.Vcr_mag = 0.08
        upfc.Vcr_angle = 45.0
    else:
        pass
    options: vg.PowerFlowOptions = vg.PowerFlowOptions(
        solver_type=solver, retry_with_other_methods=False, tolerance=1e-9, max_iter=40)
    reference: vg.PowerFlowDriver = vg.PowerFlowDriver(grid, options, engine=vg.EngineType.VeraGrid)
    external: vg.PowerFlowDriver = vg.PowerFlowDriver(grid, options, engine=vg.EngineType.GSLV)
    reference.run()
    external.run()
    assert external.engine == vg.EngineType.GSLV
    assert reference.results.converged and external.results.converged
    np.testing.assert_array_equal(external.results.branch_names, reference.results.branch_names)
    np.testing.assert_allclose(external.results.voltage, reference.results.voltage, atol=1e-7)
    np.testing.assert_allclose(external.results.Sf, reference.results.Sf, atol=1e-5)
    np.testing.assert_allclose(external.results.St, reference.results.St, atol=1e-5)


@pytest.mark.skipif(not GSLV_AVAILABLE, reason="Licensed pygslv is required")
def test_upfc_reactive_limit_bridge() -> None:
    """Release the exported voltage target when its shunt reaches Qmax.

    :return: None.
    """
    grid: vg.MultiCircuit
    upfc: vg.UPFC
    grid, _, _, upfc = _build_meshed_upfc_grid(vsh=1.08, pfset=50.0, qfset=15.0)
    upfc.Qsh_min = -10.0
    upfc.Qsh_max = 10.0
    options: vg.PowerFlowOptions = vg.PowerFlowOptions(
        solver_type=vg.SolverType.NR, retry_with_other_methods=False,
        tolerance=1e-9, max_iter=40, control_q=True)
    reference: vg.PowerFlowDriver = vg.PowerFlowDriver(grid, options, engine=vg.EngineType.VeraGrid)
    external: vg.PowerFlowDriver = vg.PowerFlowDriver(grid, options, engine=vg.EngineType.GSLV)
    reference.run()
    external.run()
    assert external.engine == vg.EngineType.GSLV
    assert reference.results.converged and external.results.converged
    np.testing.assert_allclose(external.results.voltage, reference.results.voltage, atol=1e-7)
    np.testing.assert_allclose(external.results.Sf, reference.results.Sf, atol=1e-5)
    assert abs(external.results.voltage[1]) < 1.08 - 1e-4


@pytest.mark.skipif(not GSLV_AVAILABLE, reason="Licensed pygslv is required")
@pytest.mark.parametrize("scenario", (0, 1))
def test_upfc_selected_profile_bridge(scenario: int) -> None:
    """Retain selected times and scenario orders in the batched public path.

    :param scenario: Selected source profile column.
    :return: None.
    """
    grid: vg.MultiCircuit
    upfc: vg.UPFC
    grid, _, _, upfc = _build_meshed_upfc_grid()
    grid.format_profiles(index=np.array([0, 1, 2]))
    grid.add_scenario(vg.StochasticScenario(name="alternative"))
    upfc.Vsh_prof = np.array([[1.01, 1.02], [1.04, 1.05], [1.03, 1.06]])
    upfc.Pfset_prof = np.array([[30.0, 35.0], [65.0, 70.0], [40.0, 45.0]])
    upfc.Qfset_prof = np.array([[5.0, 10.0], [20.0, 25.0], [12.0, 15.0]])
    selected: np.ndarray = np.array([2, 0], dtype=int)
    options: vg.PowerFlowOptions = vg.PowerFlowOptions(
        retry_with_other_methods=False, tolerance=1e-9, max_iter=40)
    reference: vg.PowerFlowTimeSeriesDriver = vg.PowerFlowTimeSeriesDriver(
        grid=grid, options=options, time_indices=selected, engine=vg.EngineType.VeraGrid, scn_idx=scenario)
    external: vg.PowerFlowTimeSeriesDriver = vg.PowerFlowTimeSeriesDriver(
        grid=grid, options=options, time_indices=selected, engine=vg.EngineType.GSLV, scn_idx=scenario)
    reference.run()
    external.run()
    assert external.engine == vg.EngineType.GSLV
    np.testing.assert_allclose(external.results.voltage, reference.results.voltage, atol=1e-7)
    np.testing.assert_allclose(external.results.Sf, reference.results.Sf, atol=1e-5)
    np.testing.assert_allclose(external.results.St, reference.results.St, atol=1e-5)
    np.testing.assert_allclose(-external.results.St[:, 3].real, [40.0 + 5.0 * scenario, 30.0 + 5.0 * scenario])


@pytest.mark.skipif(not GSLV_AVAILABLE, reason="Licensed pygslv is required")
def test_upfc_linear_analysis_bridge() -> None:
    """Preserve reference sensitivities and the scheduled affine transfer.

    :return: None.
    """
    grid: vg.MultiCircuit
    grid, _, _, _ = _build_meshed_upfc_grid(pfset=50.0, qfset=15.0)
    reference: vg.LinearAnalysisDriver = vg.LinearAnalysisDriver(grid, engine=vg.EngineType.VeraGrid)
    external: vg.LinearAnalysisDriver = vg.LinearAnalysisDriver(grid, engine=vg.EngineType.GSLV)
    reference.run()
    external.run()
    assert external.engine == vg.EngineType.GSLV and external.all_solved
    np.testing.assert_allclose(external.results.PTDF, reference.results.PTDF, atol=1e-8)
    # The reference omits the affine transfer from its base flows; verify physical balance instead.
    np.testing.assert_allclose(external.results.Sf.real, [50.0, 70.0, 30.0, 50.0], atol=0.1)


@pytest.mark.skipif(not GSLV_AVAILABLE, reason="Licensed pygslv is required")
def test_upfc_linear_opf_bridge() -> None:
    """Dispatch the exported controller within its rating and serve demand.

    :return: None.
    """
    grid: vg.MultiCircuit
    upfc: vg.UPFC
    grid, _, _, upfc = _build_meshed_upfc_grid(pfset=50.0, qfset=15.0)
    upfc.rate = 10.0
    engine: vg.EngineType
    for engine in (vg.EngineType.VeraGrid, vg.EngineType.GSLV):
        driver: vg.OptimalPowerFlowDriver = vg.OptimalPowerFlowDriver(grid, engine=engine)
        driver.run()
        assert driver.engine == engine
        assert driver.results.converged
        assert abs(driver.results.Sf[3]) <= 10.0 + 1e-6
        np.testing.assert_allclose(driver.results.generator_power, [120.0], atol=1e-6)
        np.testing.assert_allclose(driver.results.load_shedding, 0.0, atol=1e-6)


@pytest.mark.skipif(not GSLV_AVAILABLE, reason="Licensed pygslv is required")
def test_upfc_parallel_bridge_reactive_balance() -> None:
    """Keep terminal orders and physical bus balance for parallel controllers.

    :return: None.
    """
    grid: vg.MultiCircuit
    sending: vg.Bus
    receiving: vg.Bus
    grid, sending, receiving, _ = _build_meshed_upfc_grid(pfset=35.0, qfset=12.0)
    grid.add_upfc(vg.UPFC(bus_from=sending, bus_to=receiving, rs=0.02, xs=0.05,
                          vp=1.03, Pset=25.0, Qset=8.0, rate=200.0))
    options: vg.PowerFlowOptions = vg.PowerFlowOptions(
        retry_with_other_methods=False, tolerance=1e-9, max_iter=40)
    external: vg.PowerFlowDriver = vg.PowerFlowDriver(grid, options, engine=vg.EngineType.GSLV)
    external.run()
    assert external.engine == vg.EngineType.GSLV and external.results.converged
    np.testing.assert_allclose(-external.results.St[3:], [35.0 + 12.0j, 25.0 + 8.0j], atol=1e-6)
    np.testing.assert_allclose(external.results.Sbus[1:3], [0.0, -80.0 - 30.0j], atol=1e-6)
    np.testing.assert_allclose(abs(external.results.voltage[1]), 1.03, atol=1e-7)


@pytest.mark.skipif(not GSLV_AVAILABLE, reason="Licensed pygslv is required")
def test_upfc_fixed_shunt_bridge_reactive_balance() -> None:
    """Enforce sending-bus Q balance when the UPFC has no voltage target.

    :return: None.
    """
    grid: vg.MultiCircuit
    grid, _, _, _ = _build_meshed_upfc_grid(vsh=0.0, pfset=50.0, qfset=15.0)
    options: vg.PowerFlowOptions = vg.PowerFlowOptions(
        retry_with_other_methods=False, tolerance=1e-9, max_iter=40)
    external: vg.PowerFlowDriver = vg.PowerFlowDriver(grid, options, engine=vg.EngineType.GSLV)
    external.run()
    assert external.engine == vg.EngineType.GSLV and external.results.converged
    np.testing.assert_allclose(external.results.Sbus[1:3], [0.0, -80.0 - 30.0j], atol=1e-6)
    current: complex = np.conj((0.5 + 0.15j) / external.results.voltage[2])
    np.testing.assert_allclose(external.results.Sf[3].imag,
                               (external.results.voltage[1] * np.conj(current)).imag * grid.Sbase, atol=1e-6)


@pytest.mark.skipif(not GSLV_AVAILABLE, reason="Licensed pygslv is required")
@pytest.mark.parametrize("series_voltage", (False, True))
@pytest.mark.parametrize("linear", (False, True))
def test_upfc_raw_export_native_import(tmp_path: Path, series_voltage: bool, linear: bool) -> None:
    """Solve VeraGrid-exported RAW controllers after native and reference import.

    :param tmp_path: Isolated test directory.
    :param series_voltage: Whether the MODE 4 injected-voltage workflow is used.
    :param linear: Whether to verify the promoted-reference linear solver.
    :return: None.
    """
    grid: vg.MultiCircuit
    sending: vg.Bus
    receiving: vg.Bus
    upfc: vg.UPFC
    grid, sending, receiving, upfc = _build_meshed_upfc_grid(pfset=50.0, qfset=15.0)
    upfc.Qsh_min = -40.0
    upfc.Qsh_max = 40.0
    upfc.Vcr_max = 0.25
    if series_voltage:
        upfc.control_mode = UpfcControlMode.SeriesVoltage
        upfc.Vcr_mag = 0.08
        upfc.Vcr_angle = 45.0
    else:
        grid.add_upfc(vg.UPFC(bus_from=sending, bus_to=receiving, name="UPFC_OFF",
                              active=False, rs=0.02, xs=0.06, vp=1.01, Pset=10.0, Qset=5.0, rate=150.0))
    filename: Path = tmp_path / "upfc_roundtrip.raw"
    vg.save_file(grid, str(filename))
    reference_grid: vg.MultiCircuit = vg.open_file(str(filename))
    native_grid: pg.MultiCircuit = pg.read_file(str(filename))
    native_upfc: pg.Upfc = native_grid.upfcs[0]
    np.testing.assert_allclose([native_upfc.Vsh, native_upfc.Pfset, native_upfc.Qfset,
                               native_upfc.Qsh_min, native_upfc.Qsh_max, native_upfc.Vcr_max],
                              [1.03, 50.0, 15.0, -40.0, 40.0, 0.25])
    if series_voltage:
        assert native_upfc.control_mode == pg.UpfcControlMode.SeriesVoltage
        np.testing.assert_allclose([native_upfc.Vcr_mag, native_upfc.Vcr_angle], [0.08, 45.0])
    else:
        np.testing.assert_allclose([native_upfc.R, native_upfc.X], [0.01, 0.05])
        assert not native_grid.upfcs[1].active.get(0)
    reference: vg.PowerFlowResults = vg.power_flow(reference_grid, vg.PowerFlowOptions(
        solver_type=vg.SolverType.Linear if linear else vg.SolverType.NR,
        retry_with_other_methods=False, tolerance=1e-9, max_iter=40))
    native: pg.NumericPowerFlowResults = pg.multi_island_pf_nc(pg.compile(native_grid), pg.PowerFlowOptions(
        solver_type=pg.SolverType.Linear if linear else pg.SolverType.NR,
        retry_with_other_methods=False, tolerance=1e-9, max_iter=40))
    assert reference.converged and native.converged
    np.testing.assert_allclose(np.asarray(native.V).reshape(-1), reference.voltage, atol=1e-7)
    np.testing.assert_allclose(np.asarray(native.Sf).reshape(-1), reference.Sf, atol=1e-5)
    np.testing.assert_allclose(np.asarray(native.St).reshape(-1), reference.St, atol=1e-5)

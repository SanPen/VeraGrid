"""Exercise exponential three-phase loads through the GSLV bridge."""

from __future__ import annotations

import numpy as np
import pytest

import VeraGridEngine.api as vg
from VeraGridEngine.Compilers.Gslv.activation import GSLV_AVAILABLE, pg
from VeraGridEngine.Compilers.Gslv.conversion import to_gslv
from VeraGridEngine.Compilers.Gslv.Simulations.power_flow import get_gslv_pf_options
from VeraGridEngine.Compilers.Gslv.Simulations.power_flow_3ph import gslv_pf_3ph, translate_gslv_pf_3ph_results
from VeraGridEngine.enumerations import ShuntFilterLayout, ShuntFilterInput
from VeraGridEngine.Simulations.PowerFlow3ph.power_flow_results_3ph import PowerFlowResults3Ph
from VeraGridEngine.Simulations.PowerFlow3ph.power_flow_ts_results_3ph import PowerFlowTimeSeriesResults3Ph
from VeraGridEngine.Simulations.PowerFlow3ph.power_flow_ts_driver_3ph import PowerFlowTimeSeriesDriver3Ph
from tests.GSLV.test_gslv_power_flow_3ph import _build_3ph_options, _build_unbalanced_3ph_grid


@pytest.mark.skipif(not GSLV_AVAILABLE, reason="Licensed pygslv is required")
@pytest.mark.parametrize("connection", (vg.ShuntConnectionType.GroundedStar, vg.ShuntConnectionType.Delta))
def test_exponential_3ph_matches_frozen_zip(connection: vg.ShuntConnectionType) -> None:
    """Freeze phase powers at solved voltages and obtain the same solution.

    :param connection: Grounded-star or delta load connection.
    :return: None.
    """
    grid: vg.MultiCircuit = _build_unbalanced_3ph_grid()
    load: vg.Load = grid.loads[0]
    load.conn = connection
    load.load_model = vg.LoadModelType.EXPONENTIAL
    load.alpha = 1.2
    load.beta = 2.0
    load.Pa, load.Pb, load.Pc = 18.0, 12.0, 6.0
    load.Qa, load.Qb, load.Qc = 9.0, 6.0, 3.0
    options: vg.PowerFlowOptions = _build_3ph_options()
    exponential: PowerFlowResults3Ph = vg.power_flow3ph(grid, scn_idx=0, options=options, engine=vg.EngineType.GSLV)
    assert exponential.converged
    voltage: np.ndarray = np.array([exponential.voltage_A[1], exponential.voltage_B[1], exponential.voltage_C[1]])
    if connection == vg.ShuntConnectionType.Delta:
        magnitude: np.ndarray = np.abs(voltage - np.roll(voltage, -1)) / np.sqrt(3.0)
    else:
        magnitude = np.abs(voltage)
    p: np.ndarray = np.array([18.0, 12.0, 6.0]) * magnitude ** load.alpha
    q: np.ndarray = np.array([9.0, 6.0, 3.0]) * magnitude ** load.beta
    load.load_model = vg.LoadModelType.ZIP
    load.Pa, load.Pb, load.Pc = p
    load.Qa, load.Qb, load.Qc = q
    frozen: PowerFlowResults3Ph = vg.power_flow3ph(grid, scn_idx=0, options=options, engine=vg.EngineType.GSLV)
    assert frozen.converged
    np.testing.assert_allclose([frozen.voltage_A[1], frozen.voltage_B[1], frozen.voltage_C[1]],
                               voltage, atol=1e-7, rtol=0.0)


@pytest.mark.skipif(not GSLV_AVAILABLE, reason="Licensed pygslv is required")
@pytest.mark.parametrize("scenario", (0, 1))
def test_exponential_3ph_selected_profiles(scenario: int) -> None:
    """Check selected exponential phase powers and repeated time rows.

    :param scenario: Selected scenario column.
    :return: None.
    """
    grid: vg.MultiCircuit = _build_unbalanced_3ph_grid()
    grid.add_scenario(vg.StochasticScenario(name="alternative"))
    load: vg.Load = grid.loads[0]
    load.load_model = vg.LoadModelType.EXPONENTIAL
    load.alpha = 1.2
    load.beta = 2.0
    powers: np.ndarray = np.array([[10.0, 15.0], [12.0, 17.0], [14.0, 19.0]])
    load.Pa_prof = powers
    selected: np.ndarray = np.array([2, 0, 2], dtype=int)
    options: vg.PowerFlowOptions = _build_3ph_options()
    result: PowerFlowTimeSeriesResults3Ph = vg.power_flow3ph_ts(
        grid, scn_idx=scenario, options=options, time_indices=selected, engine=vg.EngineType.GSLV)
    assert np.all(result.converged_values)
    expected: np.ndarray = powers[selected, scenario] * np.abs(result.voltage_A[:, 1]) ** load.alpha
    np.testing.assert_allclose(-result.St_A[:, 0].real, expected, atol=1e-5, rtol=0.0)
    np.testing.assert_allclose(result.voltage_A[0], result.voltage_A[2], atol=1e-8, rtol=0.0)


@pytest.mark.skipif(not GSLV_AVAILABLE, reason="Licensed pygslv is required")
@pytest.mark.parametrize("scenario", (0, 1))
@pytest.mark.parametrize("sparse", (False, True))
def test_three_phase_conversion_preserves_selected_profiles(scenario: int, sparse: bool) -> None:
    """Export reordered and repeated phase profiles for native batch studies.

    :param scenario: Selected scenario column.
    :param sparse: Store the phase-A load and shunt profiles sparsely.
    :return: None.
    """
    grid: vg.MultiCircuit = _build_unbalanced_3ph_grid()
    shunt: vg.Shunt = grid.add_shunt(grid.buses[1], vg.Shunt(name="profiled shunt"))
    controlled: vg.ControllableShunt = grid.add_controllable_shunt(
        grid.buses[1], vg.ControllableShunt(name="profiled controlled shunt"))
    grid.add_scenario(vg.StochasticScenario(name="alternative"))
    load: vg.Load = grid.loads[0]
    load.load_model = vg.LoadModelType.EXPONENTIAL
    load.alpha = 1.2
    load.beta = 2.0
    values: np.ndarray = np.array([[10.0, 15.0], [12.0, 17.0], [14.0, 19.0]])
    load.Pa_prof = values
    load.Qc_prof = values + 1.0
    load.Ir1_prof = values + 2.0
    load.G2_prof = values + 3.0
    load.B3_prof = values + 4.0
    shunt.Ga_prof = values + 5.0
    shunt.Bc_prof = values + 6.0
    controlled.Gb_prof = values + 7.0
    controlled.Ba_prof = values + 8.0
    if sparse:
        load.Pa_prof.create_sparse(size=3, default_value=0.0)
        shunt.Ga_prof.create_sparse(size=3, default_value=0.0)
        for time_index in range(3):
            for column in range(2):
                load.Pa_prof.set_at(time_index, column, values[time_index, column])
                shunt.Ga_prof.set_at(time_index, column, values[time_index, column] + 5.0)
    else:
        pass
    selected: np.ndarray = np.array([2, 0, 2], dtype=int)
    converted, _ = to_gslv(grid, use_time_series=True, time_indices=selected,
                            add_three_phase_data=True, scn_idx=scenario)
    np.testing.assert_allclose(converted.loads[0].P1.to_list(), values[selected, scenario], atol=0.0, rtol=0.0)
    np.testing.assert_allclose(converted.loads[0].Q3.to_list(), (values + 1.0)[selected, scenario], atol=0.0)
    np.testing.assert_allclose(converted.loads[0].Ir1.to_list(), (values + 2.0)[selected, scenario], atol=0.0)
    np.testing.assert_allclose(converted.loads[0].G2.to_list(), (values + 3.0)[selected, scenario], atol=0.0)
    np.testing.assert_allclose(converted.loads[0].B3.to_list(), (values + 4.0)[selected, scenario], atol=0.0)
    np.testing.assert_allclose(converted.shunts[0].Ga.to_list(), (values + 5.0)[selected, scenario], atol=0.0)
    np.testing.assert_allclose(converted.shunts[0].Bc.to_list(), (values + 6.0)[selected, scenario], atol=0.0)
    np.testing.assert_allclose(converted.controllable_shunts[0].Gb.to_list(),
                               (values + 7.0)[selected, scenario], atol=0.0)
    np.testing.assert_allclose(converted.controllable_shunts[0].Ba.to_list(),
                               (values + 8.0)[selected, scenario], atol=0.0)
    assert converted.loads[0].load_model == pg.LoadModelType.EXPONENTIAL


@pytest.mark.skipif(not GSLV_AVAILABLE, reason="Licensed pygslv is required")
def test_three_phase_filter_uses_derived_values_in_batch_export() -> None:
    """Use a filter's derived admittance instead of stale phase profiles.

    :return: None.
    """
    grid: vg.MultiCircuit = _build_unbalanced_3ph_grid()
    shunt: vg.Shunt = grid.add_shunt(grid.buses[1], vg.Shunt(name="filter"))
    shunt.filter_layout = ShuntFilterLayout.C
    shunt.filter_input = ShuntFilterInput.Design
    shunt.filter_Q = 3.0
    shunt.Ba_prof = np.array([10.0, 20.0, 30.0])
    selected: np.ndarray = np.array([2, 0, 2], dtype=int)
    converted, _ = to_gslv(grid, use_time_series=True, time_indices=selected,
                            add_three_phase_data=True, scn_idx=0)
    expected: float = shunt.get_Ba_at(2, 0)
    assert not np.isclose(expected, 30.0)
    np.testing.assert_allclose(converted.shunts[0].Ba.to_list(), np.full(3, expected), atol=1e-12, rtol=0.0)


@pytest.mark.skipif(not GSLV_AVAILABLE, reason="Licensed pygslv is required")
def test_three_phase_single_time_export_uses_profile_values() -> None:
    """Use the selected scenario even when no explicit time slice is supplied.

    :return: None.
    """
    grid: vg.MultiCircuit = _build_unbalanced_3ph_grid()
    shunt: vg.Shunt = grid.add_shunt(grid.buses[1], vg.Shunt(name="profiled shunt"))
    grid.format_profiles(index=np.array([0], dtype=int))
    grid.add_scenario(vg.StochasticScenario(name="alternative"))
    grid.loads[0].Pa_prof = np.array([[7.0, 9.0]])
    shunt.Ba_prof = np.array([[0.2, 0.4]])
    converted, _ = to_gslv(grid, use_time_series=True, time_indices=None,
                            add_three_phase_data=True, scn_idx=1)
    np.testing.assert_allclose(converted.loads[0].P1.to_list(), [9.0], atol=0.0, rtol=0.0)
    np.testing.assert_allclose(converted.shunts[0].Ba.to_list(), [0.4], atol=0.0, rtol=0.0)


@pytest.mark.skipif(not GSLV_AVAILABLE, reason="Licensed pygslv is required")
@pytest.mark.parametrize("scenario", (0, 1))
def test_native_three_phase_batch_matches_exported_snapshots(scenario: int) -> None:
    """Compare a single multi-profile export with independent snapshot exports.

    :param scenario: Selected scenario column.
    :return: None.
    """
    grid: vg.MultiCircuit = _build_unbalanced_3ph_grid()
    shunt: vg.Shunt = grid.add_shunt(grid.buses[1], vg.Shunt(name="profiled shunt"))
    grid.add_scenario(vg.StochasticScenario(name="alternative"))
    load: vg.Load = grid.loads[0]
    load.load_model = vg.LoadModelType.EXPONENTIAL
    load.alpha = 1.2
    load.beta = 2.0
    load.Pa_prof = np.array([[1.0, 1.5], [1.2, 1.7], [1.4, 1.9]])
    shunt.Ba_prof = np.array([[0.1, 0.2], [0.2, 0.3], [0.3, 0.4]])
    selected: np.ndarray = np.array([2, 0, 2], dtype=int)
    options: vg.PowerFlowOptions = _build_3ph_options()
    converted, _ = to_gslv(grid, use_time_series=True, time_indices=selected,
                            add_three_phase_data=True, scn_idx=scenario)
    batch: pg.PowerFlowTimeSeries3PhResults = pg.power_flow_3ph_time_series(
        grid=converted, options=get_gslv_pf_options(options), time_indices=[0, 1, 2])
    for row, time_index in enumerate(selected):
        snapshot: pg.NumericPowerFlowResults = gslv_pf_3ph(grid, options, scn_idx=scenario, t_idx=int(time_index))
        assert snapshot.converged and batch.snapshots[row].converged
        np.testing.assert_allclose(batch.snapshots[row].V, snapshot.V, atol=1e-8, rtol=0.0)
        np.testing.assert_allclose(batch.snapshots[row].Sf, snapshot.Sf, atol=1e-7, rtol=0.0)


@pytest.mark.skipif(not GSLV_AVAILABLE, reason="Licensed pygslv is required")
@pytest.mark.parametrize("scenario", (0, 1))
def test_three_phase_batches_match_snapshots_across_boundary(scenario: int) -> None:
    """Preserve results and profiles across two batches and repeated times.

    :param scenario: Selected scenario column.
    :return: None.
    """
    grid: vg.MultiCircuit = _build_unbalanced_3ph_grid()
    shunt: vg.Shunt = grid.add_shunt(grid.buses[1], vg.Shunt(name="profiled shunt"))
    grid.add_scenario(vg.StochasticScenario(name="alternative"))
    load: vg.Load = grid.loads[0]
    load.load_model = vg.LoadModelType.EXPONENTIAL
    load.alpha = 1.2
    load.beta = 2.0
    load.Pa_prof = np.array([[1.0, 1.5], [1.2, 1.7], [1.4, 1.9]])
    shunt.Ba_prof = np.array([[0.1, 0.2], [0.2, 0.3], [0.3, 0.4]])
    selected: np.ndarray = np.resize(np.array([2, 0, 1], dtype=int), 19)
    options: vg.PowerFlowOptions = _build_3ph_options()
    series: PowerFlowTimeSeriesResults3Ph = vg.power_flow3ph_ts(
        grid, scn_idx=scenario, options=options, time_indices=selected, engine=vg.EngineType.GSLV)
    assert np.all(series.converged_values)
    for row, time_index in enumerate(selected):
        native: pg.NumericPowerFlowResults = gslv_pf_3ph(grid, options, scn_idx=scenario, t_idx=int(time_index))
        snapshot: PowerFlowResults3Ph = translate_gslv_pf_3ph_results(grid, native)
        np.testing.assert_allclose(series.voltage_A[row], snapshot.voltage_A, atol=1e-8, rtol=0.0)
        np.testing.assert_allclose(series.voltage_B[row], snapshot.voltage_B, atol=1e-8, rtol=0.0)
        np.testing.assert_allclose(series.voltage_C[row], snapshot.voltage_C, atol=1e-8, rtol=0.0)
        np.testing.assert_allclose(series.Sf_A[row], snapshot.Sf_A, atol=1e-7, rtol=0.0)
        np.testing.assert_allclose(series.St_B[row], snapshot.St_B, atol=1e-7, rtol=0.0)


class CancelAfterFirstBatch:
    """Cancel a driver when it reports the second batch."""

    __slots__ = ("driver", "calls")

    def __init__(self, driver: PowerFlowTimeSeriesDriver3Ph) -> None:
        """Store the driver to cancel.

        :param driver: Running three-phase driver.
        :return: None.
        """
        self.driver: PowerFlowTimeSeriesDriver3Ph = driver
        self.calls: int = 0

    def emit(self, value: float | str = "") -> None:
        """Cancel as the second batch is announced.

        :param value: Progress value.
        :return: None.
        """
        self.calls += 1
        if self.calls == 2:
            self.driver.cancel()
        else:
            pass


class ProgressRecorder:
    """Record the last reported progress value."""

    __slots__ = ("last",)

    def __init__(self) -> None:
        """Initialize an empty progress value.

        :return: None.
        """
        self.last: float = 0.0

    def emit(self, value: float | str = "") -> None:
        """Record a numeric progress value.

        :param value: Progress value.
        :return: None.
        """
        self.last = float(value)


@pytest.mark.skipif(not GSLV_AVAILABLE, reason="Licensed pygslv is required")
def test_three_phase_batch_cancellation_preserves_completed_rows() -> None:
    """Stop before a second batch while retaining the first batch's results.

    :return: None.
    """
    grid: vg.MultiCircuit = _build_unbalanced_3ph_grid()
    selected: np.ndarray = np.resize(np.array([2, 0, 1], dtype=int), 19)
    driver: PowerFlowTimeSeriesDriver3Ph = PowerFlowTimeSeriesDriver3Ph(
        grid=grid, scn_idx=0, options=_build_3ph_options(), time_indices=selected, engine=vg.EngineType.GSLV)
    driver.progress_signal = CancelAfterFirstBatch(driver)
    driver.run()
    assert np.all(driver.results.converged_values[:16])
    assert not np.any(driver.results.converged_values[16:])


@pytest.mark.skipif(not GSLV_AVAILABLE, reason="Licensed pygslv is required")
def test_three_phase_batch_reports_completion() -> None:
    """Reach 100 percent after the final partial batch.

    :return: None.
    """
    grid: vg.MultiCircuit = _build_unbalanced_3ph_grid()
    selected: np.ndarray = np.resize(np.array([2, 0, 1], dtype=int), 19)
    driver: PowerFlowTimeSeriesDriver3Ph = PowerFlowTimeSeriesDriver3Ph(
        grid=grid, scn_idx=0, options=_build_3ph_options(), time_indices=selected, engine=vg.EngineType.GSLV)
    progress: ProgressRecorder = ProgressRecorder()
    driver.progress_signal = progress
    driver.run()
    assert np.all(driver.results.converged_values)
    assert progress.last == 100.0

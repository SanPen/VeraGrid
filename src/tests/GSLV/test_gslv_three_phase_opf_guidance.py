"""Compare three-phase power flow using OPF dispatch through both engines."""

import numpy as np
import pytest

import VeraGridEngine.api as vg
from VeraGridEngine.Compilers.Gslv.activation import GSLV_AVAILABLE
from VeraGridEngine.Simulations.PowerFlow3ph.power_flow_driver_3ph import PowerFlowDriver3Ph
from VeraGridEngine.Simulations.PowerFlow3ph.power_flow_ts_driver_3ph import PowerFlowTimeSeriesDriver3Ph
from tests.GSLV.test_gslv_power_flow_3ph import _build_3ph_options, _build_unbalanced_3ph_grid


@pytest.mark.skipif(not GSLV_AVAILABLE, reason="Licensed pygslv is required")
def test_snapshot_generator_dispatch_from_opf() -> None:
    """Use OPF generator dispatch and shedding in the subsequent phase flow."""
    grid: vg.MultiCircuit = _build_unbalanced_3ph_grid()
    grid.add_generator(grid.buses[1], vg.Generator(name="dispatch", P=0.0, Q=0.0,
                                                    control_mode=vg.GeneratorControlMode.Q))
    opf: vg.OptimalPowerFlowResults = vg.OptimalPowerFlowDriver(grid).results
    opf.generator_power[1] = 0.9
    opf.generator_shedding[1] = 0.2
    options: vg.PowerFlowOptions = _build_3ph_options()
    reference: PowerFlowDriver3Ph = PowerFlowDriver3Ph(grid, options, opf, vg.EngineType.VeraGrid)
    native: PowerFlowDriver3Ph = PowerFlowDriver3Ph(grid, options, opf, vg.EngineType.GSLV)
    baseline: PowerFlowDriver3Ph = PowerFlowDriver3Ph(grid, options, None, vg.EngineType.VeraGrid)
    reference.run()
    native.run()
    baseline.run()
    assert reference.results.converged and native.results.converged and baseline.results.converged
    assert np.max(np.abs(reference.results.Sf_A - baseline.results.Sf_A)) > 0.1
    np.testing.assert_allclose(native.results.Sf_A, reference.results.Sf_A, atol=1e-5, rtol=0.0)
    np.testing.assert_allclose(native.results.voltage_A, reference.results.voltage_A, atol=1e-7, rtol=0.0)


@pytest.mark.skipif(not GSLV_AVAILABLE, reason="Licensed pygslv is required")
@pytest.mark.parametrize("scenario", (0, 1))
def test_time_series_dispatch_uses_source_time_indices(scenario: int) -> None:
    """Reorder OPF rows independently of scenario-selected power-flow times.

    :param scenario: Selected profile scenario.
    :return: None.
    """
    grid: vg.MultiCircuit = _build_unbalanced_3ph_grid()
    grid.add_generator(grid.buses[1], vg.Generator(name="dispatch", P=0.0, Q=0.0,
                                                    control_mode=vg.GeneratorControlMode.Q))
    grid.add_scenario(vg.StochasticScenario(name="alternative"))
    grid.loads[0].Pa_prof = np.array([[1.2, 1.4], [1.0, 1.5], [1.35, 1.6]])
    opf_times: np.ndarray = np.array([2, 0, 1], dtype=int)
    opf: vg.OptimalPowerFlowTimeSeriesResults = vg.OptimalPowerFlowTimeSeriesDriver(
        grid, time_indices=opf_times).results
    opf.generator_power[:, 1] = np.array([0.3, 0.6, 0.9])
    opf.generator_shedding[:, 1] = np.array([0.1, 0.2, 0.3])
    selected: np.ndarray = np.array([1, 2, 0, 1], dtype=int)
    options: vg.PowerFlowOptions = _build_3ph_options()
    reference: PowerFlowTimeSeriesDriver3Ph = PowerFlowTimeSeriesDriver3Ph(
        grid, scenario, options, selected, opf, engine=vg.EngineType.VeraGrid)
    native: PowerFlowTimeSeriesDriver3Ph = PowerFlowTimeSeriesDriver3Ph(
        grid, scenario, options, selected, opf, engine=vg.EngineType.GSLV)
    reference.run()
    native.run()
    assert np.all(reference.results.converged_values) and np.all(native.results.converged_values)
    np.testing.assert_allclose(native.results.Sf_A, reference.results.Sf_A, atol=1e-5, rtol=0.0)
    np.testing.assert_allclose(native.results.voltage_A, reference.results.voltage_A, atol=1e-7, rtol=0.0)
    np.testing.assert_allclose(native.results.Sf_A[0], native.results.Sf_A[3], atol=1e-10, rtol=0.0)


@pytest.mark.skipif(not GSLV_AVAILABLE, reason="Licensed pygslv is required")
def test_snapshot_battery_and_transformer_dispatch() -> None:
    """Apply battery dispatch and fix both transformer controls at OPF angles."""
    grid: vg.MultiCircuit = _build_unbalanced_3ph_grid()
    grid.delete_line(grid.lines[0])
    grid.add_transformer2w(vg.Transformer2W(
        bus_from=grid.buses[0], bus_to=grid.buses[1], r=0.01, x=0.05, r0=0.01, x0=0.05,
        r2=0.01, x2=0.05, rate=100.0, tap_module=1.02,
        tap_module_control_mode=vg.TapModuleControl.Vm, tap_phase_control_mode=vg.TapPhaseControl.Pf))
    grid.add_battery(grid.buses[1], vg.Battery(name="battery", P=0.0, Q=0.0,
                                               control_mode=vg.GeneratorControlMode.Q))
    opf: vg.OptimalPowerFlowResults = vg.OptimalPowerFlowDriver(grid).results
    opf.battery_power[0] = 0.6
    opf.tap_angle[0] = 0.04
    options: vg.PowerFlowOptions = _build_3ph_options()
    reference: PowerFlowDriver3Ph = PowerFlowDriver3Ph(grid, options, opf, vg.EngineType.VeraGrid)
    native: PowerFlowDriver3Ph = PowerFlowDriver3Ph(grid, options, opf, vg.EngineType.GSLV)
    reference.run()
    native.run()
    assert reference.results.converged and native.results.converged
    np.testing.assert_allclose(native.results.Sf_A, reference.results.Sf_A, atol=1e-5, rtol=0.0)
    np.testing.assert_allclose(native.results.voltage_A, reference.results.voltage_A, atol=1e-7, rtol=0.0)
    opf.battery_power[0] = 0.0
    no_battery: PowerFlowDriver3Ph = PowerFlowDriver3Ph(grid, options, opf, vg.EngineType.VeraGrid)
    no_battery.run()
    assert np.max(np.abs(reference.results.Sf_A - no_battery.results.Sf_A)) > 0.1


@pytest.mark.skipif(not GSLV_AVAILABLE, reason="Licensed pygslv is required")
@pytest.mark.parametrize("engine", (vg.EngineType.VeraGrid, vg.EngineType.GSLV))
@pytest.mark.parametrize("clock", (0, 1, 11))
def test_opf_phase_shift_matches_fixed_transformer(engine: vg.EngineType, clock: int) -> None:
    """Apply an OPF phase angle to the actual phase-domain transformer stamp.

    :param engine: Backend under test.
    :param clock: Fixed transformer vector-group clock.
    :return: None.
    """
    grid: vg.MultiCircuit = _build_unbalanced_3ph_grid()
    grid.delete_line(grid.lines[0])
    transformer: vg.Transformer2W = grid.add_transformer2w(vg.Transformer2W(
        bus_from=grid.buses[0], bus_to=grid.buses[1], r=0.01, x=0.05, r0=0.01, x0=0.05,
        r2=0.01, x2=0.05, rate=100.0, tap_module=1.02, tap_phase=-0.02))
    transformer.conn_f = vg.WindingType.Delta
    transformer.conn_t = vg.WindingType.GroundedStar
    transformer.vector_group_number = clock
    opf: vg.OptimalPowerFlowResults = vg.OptimalPowerFlowDriver(grid).results
    opf.tap_angle[0] = 0.04
    options: vg.PowerFlowOptions = _build_3ph_options()
    guided: PowerFlowDriver3Ph = PowerFlowDriver3Ph(grid, options, opf, engine)
    guided.run()
    transformer.tap_phase = 0.04
    expected: PowerFlowDriver3Ph = PowerFlowDriver3Ph(grid, options, None, engine)
    expected.run()
    assert guided.results.converged and expected.results.converged
    np.testing.assert_allclose(guided.results.voltage_A, expected.results.voltage_A, atol=1e-7, rtol=0.0)
    np.testing.assert_allclose(guided.results.Sf_A, expected.results.Sf_A, atol=1e-5, rtol=0.0)
    np.testing.assert_allclose(guided.results.tap_module, [1.02], atol=1e-12, rtol=0.0)
    np.testing.assert_allclose(guided.results.tap_angle, [0.04], atol=1e-12, rtol=0.0)


@pytest.mark.skipif(not GSLV_AVAILABLE, reason="Licensed pygslv is required")
@pytest.mark.parametrize("engine", (vg.EngineType.VeraGrid, vg.EngineType.GSLV))
@pytest.mark.parametrize("scenario", (0, 1))
@pytest.mark.parametrize("guided", (False, True))
def test_transformer_profile_matches_independent_snapshots(engine: vg.EngineType, scenario: int,
                                                            guided: bool) -> None:
    """Use selected transformer profiles and optional reordered OPF phases.

    :param engine: Backend under test.
    :param scenario: Selected scenario column.
    :param guided: Apply separate OPF phase-angle orders.
    :return: None.
    """
    grid: vg.MultiCircuit = _build_unbalanced_3ph_grid()
    grid.delete_line(grid.lines[0])
    transformer: vg.Transformer2W = grid.add_transformer2w(vg.Transformer2W(
        bus_from=grid.buses[0], bus_to=grid.buses[1], r=0.01, x=0.05, r0=0.01, x0=0.05,
        r2=0.01, x2=0.05, rate=100.0, tap_module=1.0, tap_phase=0.0))
    grid.add_scenario(vg.StochasticScenario(name="alternative"))
    module: np.ndarray = np.array([[1.0, 1.02], [1.05, 0.97], [0.98, 1.04]])
    angle: np.ndarray = np.array([[0.01, -0.02], [0.03, -0.04], [-0.05, 0.06]])
    transformer.tap_module_prof = module
    transformer.tap_phase_prof = angle
    grid.loads[0].Pa_prof = np.full((3, 2), grid.loads[0].Pa)
    grid.loads[0].Pb_prof = np.full((3, 2), grid.loads[0].Pb)
    grid.loads[0].Pc_prof = np.full((3, 2), grid.loads[0].Pc)
    grid.loads[0].Qa_prof = np.full((3, 2), grid.loads[0].Qa)
    grid.loads[0].Qb_prof = np.full((3, 2), grid.loads[0].Qb)
    grid.loads[0].Qc_prof = np.full((3, 2), grid.loads[0].Qc)
    selected: np.ndarray = np.array([2, 0, 1, 2], dtype=int)
    opf: vg.OptimalPowerFlowTimeSeriesResults | None
    orders: np.ndarray = np.array([0.04, -0.03, 0.07])
    if guided:
        opf = vg.OptimalPowerFlowTimeSeriesDriver(grid, time_indices=np.array([2, 0, 1], dtype=int)).results
        opf.tap_angle[:, 0] = orders[[2, 0, 1]]
    else:
        opf = None
    options: vg.PowerFlowOptions = _build_3ph_options()
    series: PowerFlowTimeSeriesDriver3Ph = PowerFlowTimeSeriesDriver3Ph(
        grid, scenario, options, selected, opf, engine=engine)
    series.run()
    assert np.all(series.results.converged_values)
    for row, time_index in enumerate(selected):
        transformer.tap_module = module[time_index, scenario]
        if guided:
            transformer.tap_phase = orders[time_index]
        else:
            transformer.tap_phase = angle[time_index, scenario]
        snapshot: PowerFlowDriver3Ph = PowerFlowDriver3Ph(grid, options, None, engine)
        snapshot.run()
        assert snapshot.results.converged
        actual_v: np.ndarray = series.results.voltage_A[row]
        expected_v: np.ndarray = snapshot.results.voltage_A
        np.testing.assert_allclose(actual_v, expected_v, atol=1e-7, rtol=0.0)
        np.testing.assert_allclose(series.results.Sf_A[row], snapshot.results.Sf_A, atol=1e-5, rtol=0.0)
        np.testing.assert_allclose(series.results.tap_module[row], [module[time_index, scenario]], atol=1e-12)
        np.testing.assert_allclose(series.results.tap_angle[row], [transformer.tap_phase], atol=1e-12)


@pytest.mark.skipif(not GSLV_AVAILABLE, reason="Licensed pygslv is required")
def test_time_series_rejects_missing_opf_time() -> None:
    """Reject a requested time that is absent from the OPF result."""
    grid: vg.MultiCircuit = _build_unbalanced_3ph_grid()
    opf: vg.OptimalPowerFlowTimeSeriesResults = vg.OptimalPowerFlowTimeSeriesDriver(
        grid, time_indices=np.array([2, 0], dtype=int)).results
    native: PowerFlowTimeSeriesDriver3Ph = PowerFlowTimeSeriesDriver3Ph(
        grid, 0, _build_3ph_options(), np.array([1], dtype=int), opf, engine=vg.EngineType.GSLV)
    with pytest.raises(ValueError, match="do not contain the requested time"):
        native.run()


@pytest.mark.skipif(not GSLV_AVAILABLE, reason="Licensed pygslv is required")
@pytest.mark.parametrize("connection", (vg.ShuntConnectionType.GroundedStar,
                                         vg.ShuntConnectionType.Delta,
                                         vg.ShuntConnectionType.FloatingStar,
                                         vg.ShuntConnectionType.NeutralStar))
@pytest.mark.parametrize("engine", (vg.EngineType.VeraGrid, vg.EngineType.GSLV))
def test_load_shedding_matches_reduced_phase_powers(connection: vg.ShuntConnectionType,
                                                    engine: vg.EngineType) -> None:
    """Apply an OPF active-power reduction proportionally to phase demand.

    :param connection: Load connection.
    :param engine: Backend under test.
    :return: None.
    """
    grid: vg.MultiCircuit = _build_unbalanced_3ph_grid()
    grid.loads[0].conn = connection
    opf: vg.OptimalPowerFlowResults = vg.OptimalPowerFlowDriver(grid).results
    opf.load_shedding[0] = 0.62
    options: vg.PowerFlowOptions = _build_3ph_options()
    guided: PowerFlowDriver3Ph = PowerFlowDriver3Ph(grid, options, opf, engine)
    guided.run()
    grid.loads[0].Pa *= 0.8
    grid.loads[0].Pb *= 0.8
    grid.loads[0].Pc *= 0.8
    expected: PowerFlowDriver3Ph = PowerFlowDriver3Ph(grid, options, None, engine)
    expected.run()
    assert guided.results.converged and expected.results.converged
    np.testing.assert_allclose(guided.results.voltage_A, expected.results.voltage_A, atol=1e-7, rtol=0.0)
    np.testing.assert_allclose(guided.results.Sf_A, expected.results.Sf_A, atol=1e-5, rtol=0.0)


@pytest.mark.skipif(not GSLV_AVAILABLE, reason="Licensed pygslv is required")
@pytest.mark.parametrize("engine", (vg.EngineType.VeraGrid, vg.EngineType.GSLV))
def test_time_series_load_shedding_matches_reduced_profiles(engine: vg.EngineType) -> None:
    """Apply reordered and repeated shedding to unequal phase profiles.

    :param engine: Backend under test.
    :return: None.
    """
    grid: vg.MultiCircuit = _build_unbalanced_3ph_grid()
    opf: vg.OptimalPowerFlowTimeSeriesResults = vg.OptimalPowerFlowTimeSeriesDriver(
        grid, time_indices=np.array([2, 0, 1], dtype=int)).results
    opf.load_shedding[:, 0] = np.array([0.3, 0.6, 0.9])
    selected: np.ndarray = np.array([1, 2, 0, 1], dtype=int)
    options: vg.PowerFlowOptions = _build_3ph_options()
    guided: PowerFlowTimeSeriesDriver3Ph = PowerFlowTimeSeriesDriver3Ph(
        grid, 0, options, selected, opf, engine=engine)
    guided.run()
    phase_a: np.ndarray = grid.loads[0].Pa_prof.toarray()
    phase_b: np.ndarray = grid.loads[0].Pb_prof.toarray()
    phase_c: np.ndarray = grid.loads[0].Pc_prof.toarray()
    factor: np.ndarray = 1.0 - np.array([0.6, 0.9, 0.3]) / (phase_a + phase_b + phase_c)
    grid.loads[0].Pa_prof = phase_a * factor
    grid.loads[0].Pb_prof = phase_b * factor
    grid.loads[0].Pc_prof = phase_c * factor
    expected: PowerFlowTimeSeriesDriver3Ph = PowerFlowTimeSeriesDriver3Ph(
        grid, 0, options, selected, engine=engine)
    expected.run()
    assert np.all(guided.results.converged_values) and np.all(expected.results.converged_values)
    np.testing.assert_allclose(guided.results.voltage_A, expected.results.voltage_A, atol=1e-7, rtol=0.0)
    np.testing.assert_allclose(guided.results.Sf_A, expected.results.Sf_A, atol=1e-5, rtol=0.0)


@pytest.mark.skipif(not GSLV_AVAILABLE, reason="Licensed pygslv is required")
@pytest.mark.parametrize("engine", (vg.EngineType.VeraGrid, vg.EngineType.GSLV))
def test_shedding_leaves_negative_phase_power_unchanged(engine: vg.EngineType) -> None:
    """Allocate shedding to consumption, leaving a generating phase untouched.

    :param engine: Backend under test.
    :return: None.
    """
    grid: vg.MultiCircuit = _build_unbalanced_3ph_grid()
    grid.loads[0].Pb = -0.1
    grid.loads[0].Pc = 0.9
    opf: vg.OptimalPowerFlowResults = vg.OptimalPowerFlowDriver(grid).results
    opf.load_shedding[0] = 0.42
    options: vg.PowerFlowOptions = _build_3ph_options()
    guided: PowerFlowDriver3Ph = PowerFlowDriver3Ph(grid, options, opf, engine)
    guided.run()
    grid.loads[0].Pa *= 0.8
    grid.loads[0].Pc *= 0.8
    expected: PowerFlowDriver3Ph = PowerFlowDriver3Ph(grid, options, None, engine)
    expected.run()
    assert guided.results.converged and expected.results.converged
    np.testing.assert_allclose(guided.results.voltage_A, expected.results.voltage_A, atol=1e-7, rtol=0.0)
    np.testing.assert_allclose(guided.results.Sf_B, expected.results.Sf_B, atol=1e-5, rtol=0.0)


@pytest.mark.skipif(not GSLV_AVAILABLE, reason="Licensed pygslv is required")
def test_shedding_scales_exponential_phase_reference_power() -> None:
    """Keep voltage exponents while reducing the active reference powers."""
    grid: vg.MultiCircuit = _build_unbalanced_3ph_grid()
    grid.loads[0].load_model = vg.LoadModelType.EXPONENTIAL
    grid.loads[0].alpha = 1.3
    grid.loads[0].beta = 1.7
    opf: vg.OptimalPowerFlowResults = vg.OptimalPowerFlowDriver(grid).results
    opf.load_shedding[0] = 0.62
    options: vg.PowerFlowOptions = _build_3ph_options()
    guided: PowerFlowDriver3Ph = PowerFlowDriver3Ph(grid, options, opf, vg.EngineType.GSLV)
    guided.run()
    grid.loads[0].Pa *= 0.8
    grid.loads[0].Pb *= 0.8
    grid.loads[0].Pc *= 0.8
    expected: PowerFlowDriver3Ph = PowerFlowDriver3Ph(grid, options, None, vg.EngineType.GSLV)
    expected.run()
    assert guided.results.converged and expected.results.converged
    np.testing.assert_allclose(guided.results.voltage_A, expected.results.voltage_A, atol=1e-7, rtol=0.0)
    np.testing.assert_allclose(guided.results.Sf_A, expected.results.Sf_A, atol=1e-5, rtol=0.0)


@pytest.mark.skipif(not GSLV_AVAILABLE, reason="Licensed pygslv is required")
@pytest.mark.parametrize("engine", (vg.EngineType.VeraGrid, vg.EngineType.GSLV))
@pytest.mark.parametrize("flow", (0.6, -0.6))
@pytest.mark.parametrize("resistance", (0.0, 0.2))
def test_hvdc_opf_flow_matches_balanced_terminal_injections(engine: vg.EngineType, flow: float,
                                                            resistance: float) -> None:
    """Apply an OPF HVDC transfer to the AC buses and report per-phase flow.

    :param engine: Backend under test.
    :param flow: Optimized transfer in MW, positive from slack to load.
    :param resistance: DC link resistance in ohms.
    :return: None.
    """
    grid: vg.MultiCircuit = _build_unbalanced_3ph_grid()
    link: vg.HvdcLine = vg.HvdcLine(bus_from=grid.buses[0], bus_to=grid.buses[1],
                                    Pset=0.0, rate=100.0, r=resistance)
    grid.add_hvdc(link)
    opf: vg.OptimalPowerFlowResults = vg.OptimalPowerFlowDriver(grid).results
    opf.hvdc_Pf[0] = flow
    options: vg.PowerFlowOptions = _build_3ph_options()
    guided: PowerFlowDriver3Ph = PowerFlowDriver3Ph(grid, options, opf, engine)
    guided.run()
    losses: float = resistance * (flow / 10.0) ** 2
    from_demand: float = flow + (losses if flow < 0.0 else 0.0)
    to_demand: float = -flow + (losses if flow > 0.0 else 0.0)
    grid.add_load(grid.buses[0], vg.Load(P=from_demand, P1=from_demand / 3.0,
                                         P2=from_demand / 3.0, P3=from_demand / 3.0))
    grid.add_load(grid.buses[1], vg.Load(P=to_demand, P1=to_demand / 3.0,
                                         P2=to_demand / 3.0, P3=to_demand / 3.0))
    expected: PowerFlowDriver3Ph = PowerFlowDriver3Ph(grid, options, None, engine)
    expected.run()
    assert guided.results.converged and expected.results.converged
    np.testing.assert_allclose(guided.results.voltage_A, expected.results.voltage_A, atol=1e-7, rtol=0.0)
    np.testing.assert_allclose(guided.results.Sf_A, expected.results.Sf_A, atol=1e-5, rtol=0.0)
    np.testing.assert_allclose(guided.results.Pf_hvdc_A, [from_demand / 3.0], atol=1e-8, rtol=0.0)
    np.testing.assert_allclose(guided.results.Pf_hvdc_B, guided.results.Pf_hvdc_A, atol=1e-12, rtol=0.0)
    np.testing.assert_allclose(guided.results.Pf_hvdc_C, guided.results.Pf_hvdc_A, atol=1e-12, rtol=0.0)
    np.testing.assert_allclose(guided.results.Pt_hvdc_A, [to_demand / 3.0], atol=1e-8, rtol=0.0)
    np.testing.assert_allclose(guided.results.Pt_hvdc_B, guided.results.Pt_hvdc_A, atol=1e-12, rtol=0.0)
    np.testing.assert_allclose(guided.results.Pt_hvdc_C, guided.results.Pt_hvdc_A, atol=1e-12, rtol=0.0)
    np.testing.assert_allclose(guided.results.losses_hvdc, [losses], atol=1e-8, rtol=0.0)


@pytest.mark.skipif(not GSLV_AVAILABLE, reason="Licensed pygslv is required")
@pytest.mark.parametrize("engine", (vg.EngineType.VeraGrid, vg.EngineType.GSLV))
@pytest.mark.parametrize("scenario", (0, 1))
def test_hvdc_opf_time_series_uses_requested_rows(engine: vg.EngineType, scenario: int) -> None:
    """Use OPF HVDC flow rows independently of selected circuit times.

    :param engine: Backend under test.
    :param scenario: Selected scenario column.
    :return: None.
    """
    grid: vg.MultiCircuit = _build_unbalanced_3ph_grid()
    link: vg.HvdcLine = vg.HvdcLine(bus_from=grid.buses[0], bus_to=grid.buses[1],
                                    Pset=0.0, rate=100.0, r=0.2)
    grid.add_hvdc(link)
    grid.add_scenario(vg.StochasticScenario(name="alternative"))
    link.Pset_prof = np.array([[0.1, 0.2], [0.2, 0.3], [0.3, 0.4]])
    opf: vg.OptimalPowerFlowTimeSeriesResults = vg.OptimalPowerFlowTimeSeriesDriver(
        grid, time_indices=np.array([2, 0, 1], dtype=int)).results
    orders: np.ndarray = np.array([-0.5, 0.7, 0.3])
    opf.hvdc_Pf[:, 0] = orders[[2, 0, 1]]
    selected: np.ndarray = np.array([1, 2, 0, 1], dtype=int)
    options: vg.PowerFlowOptions = _build_3ph_options()
    guided: PowerFlowTimeSeriesDriver3Ph = PowerFlowTimeSeriesDriver3Ph(
        grid, scenario, options, selected, opf, engine=engine)
    guided.run()
    link.Pset_prof = np.repeat(orders[:, None], 2, axis=1)
    expected: PowerFlowTimeSeriesDriver3Ph = PowerFlowTimeSeriesDriver3Ph(
        grid, scenario, options, selected, engine=engine)
    expected.run()
    assert np.all(guided.results.converged_values) and np.all(expected.results.converged_values)
    np.testing.assert_allclose(guided.results.voltage_A, expected.results.voltage_A, atol=1e-7, rtol=0.0)
    np.testing.assert_allclose(guided.results.Sf_A, expected.results.Sf_A, atol=1e-5, rtol=0.0)
    np.testing.assert_allclose(guided.results.Pf_hvdc_A, expected.results.Pf_hvdc_A, atol=1e-8, rtol=0.0)
    np.testing.assert_allclose(guided.results.losses_hvdc, expected.results.losses_hvdc, atol=1e-8, rtol=0.0)


@pytest.mark.skipif(not GSLV_AVAILABLE, reason="Licensed pygslv is required")
@pytest.mark.parametrize("engine", (vg.EngineType.VeraGrid, vg.EngineType.GSLV))
def test_hvdc_opf_flows_between_separate_ac_islands(engine: vg.EngineType) -> None:
    """Scatter HVDC terminal injections to their respective AC islands.

    :param engine: Backend under test.
    :return: None.
    """
    grid: vg.MultiCircuit = _build_unbalanced_3ph_grid()
    slack: vg.Bus = grid.add_bus(vg.Bus(name="other slack", Vnom=10.0, is_slack=True))
    load_bus: vg.Bus = grid.add_bus(vg.Bus(name="other load", Vnom=10.0))
    grid.add_generator(slack, vg.Generator(name="other generator", r0=0.01, x0=0.05, r2=0.01, x2=0.05))
    grid.add_line(vg.Line(bus_from=slack, bus_to=load_bus, r=0.01, x=0.05,
                          r0=0.01, x0=0.05, r2=0.01, x2=0.05, rate=100.0))
    grid.add_load(load_bus, vg.Load(P1=1.0, P2=0.8, P3=0.9, Q1=0.2, Q2=0.3, Q3=0.25))
    link: vg.HvdcLine = vg.HvdcLine(bus_from=grid.buses[1], bus_to=load_bus, rate=100.0, r=0.0)
    grid.add_hvdc(link)
    opf: vg.OptimalPowerFlowResults = vg.OptimalPowerFlowDriver(grid).results
    opf.hvdc_Pf[0] = 0.6
    options: vg.PowerFlowOptions = _build_3ph_options()
    guided: PowerFlowDriver3Ph = PowerFlowDriver3Ph(grid, options, opf, engine)
    guided.run()
    grid.add_load(grid.buses[1], vg.Load(P=0.6, P1=0.2, P2=0.2, P3=0.2))
    grid.add_load(load_bus, vg.Load(P=-0.6, P1=-0.2, P2=-0.2, P3=-0.2))
    expected: PowerFlowDriver3Ph = PowerFlowDriver3Ph(grid, options, None, engine)
    expected.run()
    assert guided.results.converged and expected.results.converged
    np.testing.assert_allclose(guided.results.voltage_A, expected.results.voltage_A, atol=1e-7, rtol=0.0)
    np.testing.assert_allclose(guided.results.Sf_A, expected.results.Sf_A, atol=1e-5, rtol=0.0)
    np.testing.assert_allclose(guided.results.Pf_hvdc_A, [0.2], atol=1e-8, rtol=0.0)


@pytest.mark.skipif(not GSLV_AVAILABLE, reason="Licensed pygslv is required")
@pytest.mark.parametrize("engine", (vg.EngineType.VeraGrid, vg.EngineType.GSLV))
@pytest.mark.parametrize("active", (False, True))
def test_three_phase_vsc_status_is_explicit(engine: vg.EngineType, active: bool) -> None:
    """Reject unsupported active converters and retain inactive result columns.

    :param engine: Backend under test.
    :param active: Whether the converter is energized.
    :return: None.
    """
    grid: vg.MultiCircuit = _build_unbalanced_3ph_grid()
    dc: vg.Bus = grid.add_bus(vg.Bus(name="DC", Vnom=10.0, is_dc=True))
    grid.add_vsc(vg.VSC(bus_from=dc, bus_to=grid.buses[1], active=active))
    driver: PowerFlowDriver3Ph = PowerFlowDriver3Ph(grid, _build_3ph_options(), None, engine)
    if active:
        driver.run()
        assert driver.results.converged
    else:
        driver.run()
        assert driver.results.converged
        np.testing.assert_allclose(driver.results.St_vsc_A, [0.0], atol=0.0, rtol=0.0)
        np.testing.assert_allclose(driver.results.St_vsc_C, [0.0], atol=0.0, rtol=0.0)

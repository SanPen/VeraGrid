"""FACTS shunts retain their actual dispatch through the production pygslv path."""

import numpy as np
import pytest

import VeraGridEngine.api as vg
from VeraGridEngine.Compilers.Gslv.activation import GSLV_AVAILABLE, pg
from VeraGridEngine.Compilers.Gslv.conversion import to_gslv
from VeraGridEngine.enumerations import DeviceType
from VeraGridEngine.Simulations.OPF.opf_ts_results import OptimalPowerFlowTimeSeriesResults
from tests.NonLinearOPF.test_facts_shunt_dispatch import build_facts_support_grid, check_facts_support_balance


@pytest.mark.skipif(not GSLV_AVAILABLE, reason="Licensed pygslv is required")
@pytest.mark.parametrize("kind", (DeviceType.StatcomDevice, DeviceType.SvcDevice,
                                 DeviceType.SynchronousCompensatorDevice))
@pytest.mark.parametrize("controlled", (False, True))
def test_gslv_facts_linear_studies(kind: DeviceType, controlled: bool) -> None:
    """Retain pure-Q devices while both DC studies solve their active network.

    :param kind: FACTS device type.
    :param controlled: Source voltage-control mode.
    :return: None.
    """
    grid: vg.MultiCircuit = build_facts_support_grid(kind, 10.0, controlled, active=True)
    if kind == DeviceType.StatcomDevice:
        grid.statcoms[0].Vset = 0.999
    elif kind == DeviceType.SvcDevice:
        grid.svcs[0].Vset = 0.999
    else:
        grid.synchronous_compensators[0].Vset = 0.999
    options: vg.OptimalPowerFlowOptions = vg.OptimalPowerFlowOptions(solver=vg.SolverType.LINEAR_OPF)
    reference_opf: vg.OptimalPowerFlowDriver = vg.OptimalPowerFlowDriver(grid, options, engine=vg.EngineType.VeraGrid)
    external_opf: vg.OptimalPowerFlowDriver = vg.OptimalPowerFlowDriver(grid, options, engine=vg.EngineType.GSLV)
    reference_opf.run()
    external_opf.run()
    assert external_opf.engine == vg.EngineType.GSLV
    assert reference_opf.results.converged and external_opf.results.converged
    np.testing.assert_allclose(external_opf.results.generator_power, [20.0], atol=1e-6)
    np.testing.assert_allclose(external_opf.results.generator_power, reference_opf.results.generator_power, atol=1e-6)
    np.testing.assert_allclose(external_opf.results.Sf.real, reference_opf.results.Sf.real, atol=1e-6)
    reference_linear: vg.LinearAnalysisDriver = vg.LinearAnalysisDriver(grid=grid, engine=vg.EngineType.VeraGrid)
    external_linear: vg.LinearAnalysisDriver = vg.LinearAnalysisDriver(grid=grid, engine=vg.EngineType.GSLV)
    reference_linear.run()
    external_linear.run()
    assert external_linear.engine == vg.EngineType.GSLV
    np.testing.assert_allclose(external_linear.results.PTDF, reference_linear.results.PTDF, atol=1e-10)
    np.testing.assert_allclose(external_linear.results.Sf, reference_linear.results.Sf, atol=1e-6)


@pytest.mark.skipif(not GSLV_AVAILABLE, reason="Licensed pygslv is required")
@pytest.mark.parametrize("kind", (DeviceType.StatcomDevice, DeviceType.SvcDevice,
                                 DeviceType.SynchronousCompensatorDevice))
@pytest.mark.parametrize("controlled", (False, True))
def test_gslv_facts_balanced_power_flow(kind: DeviceType, controlled: bool) -> None:
    """Preserve fixed and voltage-controlled FACTS operation in public balanced PF.

    :param kind: FACTS device type.
    :param controlled: Voltage regulation when true, fixed output otherwise.
    :return: None.
    """
    grid: vg.MultiCircuit = build_facts_support_grid(kind, 10.0, controlled, active=True)
    if kind == DeviceType.StatcomDevice:
        grid.statcoms[0].Vset = 0.999
    elif kind == DeviceType.SvcDevice:
        grid.svcs[0].Vset = 0.999
    else:
        grid.synchronous_compensators[0].Vset = 0.999
    options: vg.PowerFlowOptions = vg.PowerFlowOptions(
        solver_type=vg.SolverType.NR, tolerance=1e-9, control_q=True, retry_with_other_methods=False)
    reference: vg.PowerFlowDriver = vg.PowerFlowDriver(grid, options, engine=vg.EngineType.VeraGrid)
    external: vg.PowerFlowDriver = vg.PowerFlowDriver(grid, options, engine=vg.EngineType.GSLV)
    reference.run()
    external.run()
    assert external.engine == vg.EngineType.GSLV
    assert reference.results.converged and external.results.converged
    np.testing.assert_allclose(external.results.voltage, reference.results.voltage, atol=1e-6)
    np.testing.assert_allclose(external.results.Sf, reference.results.Sf, atol=1e-4)
    np.testing.assert_allclose(external.results.St, reference.results.St, atol=1e-4)
    np.testing.assert_allclose(external.results.shunt_q, reference.results.shunt_q, atol=1e-4)
    if controlled:
        np.testing.assert_allclose(abs(external.results.voltage[1]), 0.999, atol=1e-6)
    else:
        pass


@pytest.mark.skipif(not GSLV_AVAILABLE, reason="Licensed pygslv is required")
@pytest.mark.parametrize("kind", (DeviceType.StatcomDevice, DeviceType.SvcDevice,
                                 DeviceType.SynchronousCompensatorDevice))
def test_gslv_facts_balanced_limit_release(kind: DeviceType) -> None:
    """Release the target voltage at the exported current, B or Q capability.

    :param kind: FACTS device type.
    :return: None.
    """
    grid: vg.MultiCircuit = build_facts_support_grid(kind, 10.0, controlled=True, active=True)
    grid.generators[0].Qmin, grid.generators[0].Qmax = -100.0, 100.0
    if kind == DeviceType.StatcomDevice:
        grid.statcoms[0].Snom = 3.0
    elif kind == DeviceType.SvcDevice:
        grid.svcs[0].Bmax = 10.0
    else:
        grid.synchronous_compensators[0].Qmax = 3.0
    options: vg.PowerFlowOptions = vg.PowerFlowOptions(
        solver_type=vg.SolverType.NR, tolerance=1e-9, control_q=True, retry_with_other_methods=False)
    reference: vg.PowerFlowDriver = vg.PowerFlowDriver(grid, options, engine=vg.EngineType.VeraGrid)
    external: vg.PowerFlowDriver = vg.PowerFlowDriver(grid, options, engine=vg.EngineType.GSLV)
    reference.run()
    external.run()
    assert external.engine == vg.EngineType.GSLV
    assert reference.results.converged and external.results.converged
    np.testing.assert_allclose(external.results.voltage, reference.results.voltage, atol=1e-6)
    np.testing.assert_allclose(external.results.shunt_q, reference.results.shunt_q, atol=1e-4)
    voltage: float = float(abs(external.results.voltage[1]))
    assert voltage < 1.0 - 1e-4
    if kind == DeviceType.StatcomDevice:
        # Both balanced solvers latch the current-derived Q bound at the
        # pre-release voltage, then solve a constant-Q (PQ) operating point.
        np.testing.assert_allclose(-external.results.shunt_q[0], 3.0 * grid.statcoms[0].Vset, atol=1e-4)
    elif kind == DeviceType.SvcDevice:
        np.testing.assert_allclose(-external.results.shunt_q[0], 10.0 * voltage ** 2, atol=1e-4)
    else:
        np.testing.assert_allclose(-external.results.shunt_q[0], 3.0, atol=1e-4)


@pytest.mark.skipif(not GSLV_AVAILABLE, reason="Licensed pygslv is required")
@pytest.mark.parametrize("kind", (DeviceType.StatcomDevice, DeviceType.SvcDevice,
                                 DeviceType.SynchronousCompensatorDevice))
@pytest.mark.parametrize("load_q", (-10.0, 10.0))
@pytest.mark.parametrize("controlled", (False, True))
@pytest.mark.parametrize("active", (False, True))
def test_gslv_facts_opf_dispatch(kind: DeviceType, load_q: float, controlled: bool,
                                active: bool) -> None:
    """Compare both public engines and independently verify terminal balances.

    :param kind: FACTS device type.
    :param load_q: Reactive demand in MVAr.
    :param controlled: Optimize output when true.
    :param active: Compensator availability.
    :return: None.
    """
    grid: vg.MultiCircuit = build_facts_support_grid(kind, load_q, controlled, active)
    options: vg.OptimalPowerFlowOptions = vg.OptimalPowerFlowOptions(
        solver=vg.SolverType.NONLINEAR_OPF, ips_init_with_pf=False,
        ips_tolerance=1e-8, ips_iterations=200)
    reference: vg.OptimalPowerFlowDriver = vg.OptimalPowerFlowDriver(grid, options, engine=vg.EngineType.VeraGrid)
    external: vg.OptimalPowerFlowDriver = vg.OptimalPowerFlowDriver(grid, options, engine=vg.EngineType.GSLV)
    reference.run()
    external.run()
    assert external.engine == vg.EngineType.GSLV
    if active:
        check_facts_support_balance(reference.results, load_q, controlled)
        check_facts_support_balance(external.results, load_q, controlled)
        np.testing.assert_allclose(external.results.voltage, reference.results.voltage, atol=1e-4)
        np.testing.assert_allclose(external.results.generator_reactive_power,
                                   reference.results.generator_reactive_power, atol=1e-3)
        np.testing.assert_allclose(external.results.shunt_like_reactive_power,
                                   reference.results.shunt_like_reactive_power, atol=1e-3)
    else:
        assert not reference.results.converged
        assert not external.results.converged


@pytest.mark.skipif(not GSLV_AVAILABLE, reason="Licensed pygslv is required")
@pytest.mark.parametrize("kind", (DeviceType.StatcomDevice, DeviceType.SvcDevice,
                                 DeviceType.SynchronousCompensatorDevice))
@pytest.mark.parametrize("scenario", (0, 1))
def test_gslv_facts_opf_selected_profiles(kind: DeviceType, scenario: int) -> None:
    """Preserve fixed/controlled modes and orders over selected times/scenarios.

    :param kind: FACTS device type.
    :param scenario: Selected source scenario column.
    :return: None.
    """
    grid: vg.MultiCircuit = build_facts_support_grid(kind, 10.0, controlled=False, active=True)
    grid.format_profiles(index=np.array([0, 1, 2]))
    grid.add_scenario(vg.StochasticScenario(name="alternative"))
    elm: vg.SVC | vg.STATCOM | vg.SynchronousCompensator
    orders: np.ndarray = np.array([[6.0, 7.0], [8.0, 9.0], [10.0, 11.0]])
    if kind == DeviceType.SvcDevice:
        elm = grid.svcs[0]
        elm.Bset_prof = orders
    elif kind == DeviceType.StatcomDevice:
        elm = grid.statcoms[0]
        elm.Qset_prof = orders
    else:
        elm = grid.synchronous_compensators[0]
        elm.Qset_prof = orders
    elm.active_prof = np.array([[True, True], [False, False], [True, True]])
    elm.is_controlled_prof = np.array([[False, False], [True, True], [False, True]])
    elm.Vset_prof = np.array([[1.0, 1.005], [0.99, 1.0], [1.01, 1.015]])
    elm.Cost_prof = np.array([[2.0, 3.0], [4.0, 5.0], [6.0, 7.0]])
    selected: np.ndarray = np.array([2, 0], dtype=int)
    native_grid: pg.MultiCircuit
    native_grid, _ = to_gslv(grid, use_time_series=True, scn_idx=scenario, time_indices=selected)
    local_index: int
    source_index: np.int64
    for local_index, source_index in enumerate(selected):
        native_circuit: pg.NumericalCircuit = pg.compile(
            native_grid, t_idx=local_index, allow_facts_shunt_controls=True)
        np.testing.assert_allclose(native_circuit.shunt_data.vset[0],
                                   elm.Vset_prof.toarray()[source_index, scenario], atol=1e-12)
        np.testing.assert_allclose(native_circuit.shunt_data.cost[0],
                                   elm.Cost_prof.toarray()[source_index, scenario], atol=1e-12)
    options: vg.OptimalPowerFlowOptions = vg.OptimalPowerFlowOptions(
        solver=vg.SolverType.NONLINEAR_OPF, ips_init_with_pf=False,
        ips_tolerance=1e-8, ips_iterations=200)
    engine: vg.EngineType
    reference_results: OptimalPowerFlowTimeSeriesResults | None = None
    for engine in (vg.EngineType.VeraGrid, vg.EngineType.GSLV):
        driver: vg.OptimalPowerFlowTimeSeriesDriver = vg.OptimalPowerFlowTimeSeriesDriver(
            grid=grid, options=options, time_indices=selected, engine=engine, scn_idx=scenario)
        driver.run()
        assert driver.engine == engine
        assert np.all(driver.results.converged)
        assert np.all(np.isfinite(driver.results.error_values))
        current: np.ndarray = (driver.results.voltage[:, 0] - driver.results.voltage[:, 1]) / complex(0.01, 0.05)
        np.testing.assert_allclose(driver.results.generator_reactive_power[:, 0]
                                   + driver.results.shunt_like_reactive_power[:, 0],
                                   10.0 + 0.05 * abs(current) ** 2 * 100.0, atol=1e-4)
        np.testing.assert_allclose(driver.results.Sf[:, 0],
                                   driver.results.voltage[:, 0] * np.conj(current) * 100.0, atol=1e-4)
        fixed: np.ndarray = ~elm.is_controlled_prof.toarray()[selected, scenario]
        np.testing.assert_allclose(driver.results.shunt_like_reactive_power[fixed, 0],
                                   orders[selected, scenario][fixed], atol=1e-8)
        if engine == vg.EngineType.VeraGrid:
            reference_results = driver.results
        else:
            assert reference_results is not None
            np.testing.assert_allclose(driver.results.voltage, reference_results.voltage, atol=1e-4)
            np.testing.assert_allclose(driver.results.generator_reactive_power,
                                       reference_results.generator_reactive_power, atol=1e-3)
            np.testing.assert_allclose(driver.results.shunt_like_reactive_power,
                                       reference_results.shunt_like_reactive_power, atol=1e-3)


@pytest.mark.skipif(not GSLV_AVAILABLE, reason="Licensed pygslv is required")
@pytest.mark.parametrize("kind", (DeviceType.StatcomDevice, DeviceType.SvcDevice,
                                 DeviceType.SynchronousCompensatorDevice))
def test_gslv_nonlinear_opf_continues_after_unavailable_support(kind: DeviceType) -> None:
    """Keep the failed middle row and solve a later time without engine fallback.

    :param kind: FACTS device type.
    :return: None.
    """
    grid: vg.MultiCircuit = build_facts_support_grid(kind, 10.0, controlled=False, active=True)
    grid.format_profiles(index=np.array([0, 1, 2]))
    elm: vg.SVC | vg.STATCOM | vg.SynchronousCompensator
    if kind == DeviceType.SvcDevice:
        elm = grid.svcs[0]
    elif kind == DeviceType.StatcomDevice:
        elm = grid.statcoms[0]
    else:
        elm = grid.synchronous_compensators[0]
    elm.active_prof = np.array([True, False, True])
    options: vg.OptimalPowerFlowOptions = vg.OptimalPowerFlowOptions(
        solver=vg.SolverType.NONLINEAR_OPF, ips_init_with_pf=False,
        ips_tolerance=1e-8, ips_iterations=200)
    driver: vg.OptimalPowerFlowTimeSeriesDriver = vg.OptimalPowerFlowTimeSeriesDriver(
        grid=grid, options=options, time_indices=np.array([2, 1, 0, 2]), engine=vg.EngineType.GSLV)
    driver.run()
    assert driver.engine == vg.EngineType.GSLV
    np.testing.assert_array_equal(driver.results.converged, [True, False, True, True])
    np.testing.assert_allclose(driver.results.shunt_like_reactive_power[[0, 2, 3], 0], 10.0, atol=1e-8)
    assert np.all(np.isfinite(driver.results.error_values[[0, 2, 3]]))
    np.testing.assert_allclose(driver.results.voltage[0], driver.results.voltage[3], atol=1e-10)

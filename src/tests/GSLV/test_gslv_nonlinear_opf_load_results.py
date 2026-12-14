"""Check nonlinear OPF load-like reporting across both engines."""

import numpy as np
import pytest

import VeraGridEngine.api as vg
from VeraGridEngine.Compilers.Gslv.activation import GSLV_AVAILABLE
from VeraGridEngine.Simulations.OPF.Formulations.NonLinear.ac_opf_problem import NonLinearOptimalPfProblem


@pytest.mark.skipif(not GSLV_AVAILABLE, reason="Licensed pygslv is required")
@pytest.mark.parametrize("scenario", (0, 1))
@pytest.mark.parametrize("model", (vg.LoadModelType.ZIP, vg.LoadModelType.EXPONENTIAL))
def test_nonlinear_opf_load_results_follow_profiles(scenario: int, model: vg.LoadModelType) -> None:
    """Report active constant-power loads and static generation in source order.

    :param scenario: Selected scenario column.
    :param model: Constant-power ZIP or exponential power term.
    :return: None.
    """
    grid: vg.MultiCircuit = vg.MultiCircuit()
    slack: vg.Bus = grid.add_bus(vg.Bus(name="slack", is_slack=True, Vnom=110.0))
    demand_bus: vg.Bus = grid.add_bus(vg.Bus(name="demand", Vnom=110.0))
    grid.add_line(vg.Line(bus_from=slack, bus_to=demand_bus, r=0.01, x=0.1, rate=100.0))
    grid.add_generator(slack, vg.Generator(P=30.0, Pmin=0.0, Pmax=100.0, Qmin=-100.0, Qmax=100.0))
    demand: vg.Load = grid.add_load(demand_bus, vg.Load(name="demand", P=20.0, Q=5.0))
    demand.load_model = model
    demand.alpha = 1.6
    demand.beta = 1.8
    grid.add_load(None, vg.Load(name="disconnected", P=99.0, Q=5.0))
    solar: vg.StaticGenerator = grid.add_static_generator(demand_bus, vg.StaticGenerator(name="solar", P=3.0))
    grid.create_profiles(steps=2, step_length=1, step_unit="h")
    grid.add_scenario(vg.StochasticScenario(name="alternative"))
    demand.P_prof = np.array([[20.0, 30.0], [25.0, 35.0]])
    conductance: np.ndarray = np.array([[2.0, 4.0], [6.0, 8.0]])
    demand.G_prof = conductance
    current: np.ndarray = np.array([[1.0 + 0.5j, 2.0 - 0.5j], [3.0 + 1.0j, 4.0 - 1.0j]])
    demand.Ir_prof = current.real
    demand.Ii_prof = current.imag
    solar.active_prof = np.array([[True, False], [False, True]])
    selected: np.ndarray = np.array([1, 0, 1], dtype=int)
    expected: np.ndarray = np.zeros((3, 3), dtype=float)
    expected[:, 0] = np.array([[20.0, 30.0], [25.0, 35.0]])[selected, scenario]
    expected[:, 2] = -3.0 * np.array([[True, False], [False, True]])[selected, scenario]
    options: vg.OptimalPowerFlowOptions = vg.OptimalPowerFlowOptions(solver=vg.SolverType.NONLINEAR_OPF,
                                                                      ips_init_with_pf=False)
    reference_voltage: np.ndarray | None = None
    for engine in (vg.EngineType.VeraGrid, vg.EngineType.GSLV):
        driver: vg.OptimalPowerFlowTimeSeriesDriver = vg.OptimalPowerFlowTimeSeriesDriver(
            grid=grid, options=options, time_indices=selected, engine=engine, scn_idx=scenario)
        driver.run()
        assert np.all(driver.results.converged)
        np.testing.assert_array_equal(driver.results.load_names, grid.get_load_like_devices_names())
        expected_at_voltage: np.ndarray = expected.copy()
        if model == vg.LoadModelType.EXPONENTIAL:
            expected_at_voltage[:, 0] *= np.abs(driver.results.voltage[:, 1]) ** demand.alpha
        else:
            pass
        expected_at_voltage[:, 0] += conductance[selected, scenario] * np.abs(driver.results.voltage[:, 1]) ** 2
        expected_at_voltage[:, 0] += (driver.results.voltage[:, 1] * np.conj(current[selected, scenario])).real
        np.testing.assert_allclose(driver.results.load_power, expected_at_voltage, atol=1e-8, rtol=0.0)
        if reference_voltage is None:
            reference_voltage = driver.results.voltage.copy()
        else:
            np.testing.assert_allclose(driver.results.voltage, reference_voltage, atol=1e-6, rtol=0.0)


@pytest.mark.skipif(not GSLV_AVAILABLE, reason="Licensed pygslv is required")
def test_nonlinear_snapshot_load_results_across_islands() -> None:
    """Scatter solved island loads into circuit order and omit an unsupplied island.

    :return: None.
    """
    grid: vg.MultiCircuit = vg.MultiCircuit()
    slack_a: vg.Bus = grid.add_bus(vg.Bus(name="slack A", is_slack=True, Vnom=110.0))
    load_a: vg.Bus = grid.add_bus(vg.Bus(name="load A", Vnom=110.0))
    slack_b: vg.Bus = grid.add_bus(vg.Bus(name="slack B", is_slack=True, Vnom=110.0))
    load_b: vg.Bus = grid.add_bus(vg.Bus(name="load B", Vnom=110.0))
    isolated: vg.Bus = grid.add_bus(vg.Bus(name="isolated", Vnom=110.0))
    for source, target in ((slack_a, load_a), (slack_b, load_b)):
        grid.add_line(vg.Line(bus_from=source, bus_to=target, r=0.01, x=0.1, rate=100.0))
        grid.add_generator(source, vg.Generator(P=30.0, Pmin=0.0, Pmax=100.0, Qmin=-100.0, Qmax=100.0))
    grid.add_load(load_a, vg.Load(name="A", P=10.0, Q=2.0))
    grid.add_load(load_b, vg.Load(name="B", P=20.0, Q=3.0))
    grid.add_load(isolated, vg.Load(name="unsupplied", P=99.0, Q=5.0))
    grid.add_static_generator(load_b, vg.StaticGenerator(name="solar", P=3.0))
    options: vg.OptimalPowerFlowOptions = vg.OptimalPowerFlowOptions(solver=vg.SolverType.NONLINEAR_OPF,
                                                                      ips_init_with_pf=False)
    for engine in (vg.EngineType.VeraGrid, vg.EngineType.GSLV):
        driver: vg.OptimalPowerFlowDriver = vg.OptimalPowerFlowDriver(grid=grid, options=options, engine=engine)
        driver.run()
        np.testing.assert_array_equal(driver.results.load_names, grid.get_load_like_devices_names())
        np.testing.assert_allclose(driver.results.load_power, [10.0, 20.0, 0.0, -3.0], atol=1e-8, rtol=0.0)


def build_admittance_load_grid(load_admittance: bool, controlled_transformer: bool = False) -> vg.MultiCircuit:
    """Build equivalent load-admittance and fixed-shunt networks.

    :param load_admittance: Put the 10-4j MVA admittance on the load.
    :param controlled_transformer: Use an optimized transformer tap instead of a line.
    :return: Two-bus circuit.
    """
    grid: vg.MultiCircuit = vg.MultiCircuit()
    slack: vg.Bus = grid.add_bus(vg.Bus(name="slack", is_slack=True, Vnom=110.0))
    demand_bus: vg.Bus = grid.add_bus(vg.Bus(name="demand", Vnom=110.0))
    if controlled_transformer:
        grid.add_transformer2w(vg.Transformer2W(bus_from=slack, bus_to=demand_bus, r=0.01, x=0.1,
                                                rate=100.0, tap_module_control_mode=vg.TapModuleControl.Vm))
    else:
        grid.add_line(vg.Line(bus_from=slack, bus_to=demand_bus, r=0.01, x=0.1, rate=100.0))
    grid.add_generator(slack, vg.Generator(P=30.0, Pmin=0.0, Pmax=100.0, Qmin=-100.0, Qmax=100.0, Cost=10.0))
    if load_admittance:
        grid.add_load(demand_bus, vg.Load(P=20.0, Q=5.0, G=10.0, B=-4.0))
    else:
        grid.add_load(demand_bus, vg.Load(P=20.0, Q=5.0))
        grid.add_shunt(demand_bus, vg.Shunt(G=10.0, B=-4.0))
    return grid


@pytest.mark.skipif(not GSLV_AVAILABLE, reason="Licensed pygslv is required")
@pytest.mark.parametrize("engine", (vg.EngineType.VeraGrid, vg.EngineType.GSLV))
@pytest.mark.parametrize("controlled_transformer", (False, True))
def test_nonlinear_opf_load_admittance_matches_shunt(engine: vg.EngineType, controlled_transformer: bool) -> None:
    """Match a physically equivalent shunt and report voltage-dependent demand.

    :param engine: Solver backend.
    :param controlled_transformer: Exercise admittance updates with a variable tap.
    :return: None.
    """
    options: vg.OptimalPowerFlowOptions = vg.OptimalPowerFlowOptions(solver=vg.SolverType.NONLINEAR_OPF,
                                                                      ips_init_with_pf=False)
    load_driver: vg.OptimalPowerFlowDriver = vg.OptimalPowerFlowDriver(
        grid=build_admittance_load_grid(True, controlled_transformer), options=options, engine=engine)
    shunt_driver: vg.OptimalPowerFlowDriver = vg.OptimalPowerFlowDriver(
        grid=build_admittance_load_grid(False, controlled_transformer), options=options, engine=engine)
    load_driver.run()
    shunt_driver.run()
    assert load_driver.results.converged and shunt_driver.results.converged
    np.testing.assert_allclose(load_driver.results.voltage, shunt_driver.results.voltage, atol=1e-7, rtol=0.0)
    np.testing.assert_allclose(load_driver.results.generator_power, shunt_driver.results.generator_power,
                               atol=1e-6, rtol=0.0)
    expected: float = 20.0 + 10.0 * abs(load_driver.results.voltage[1]) ** 2
    np.testing.assert_allclose(load_driver.results.load_power[0], expected, atol=1e-7, rtol=0.0)


@pytest.mark.parametrize("exponential", (False, True))
def test_nonlinear_opf_load_admittance_derivatives(exponential: bool) -> None:
    """Check ZIP load equality Jacobian and Hessian numerically.

    :param exponential: Include the voltage-dependent exponential power term.
    :return: None.
    """
    grid: vg.MultiCircuit = build_admittance_load_grid(True)
    grid.loads[0].Ir = 4.0
    grid.loads[0].Ii = 2.0
    if exponential:
        grid.loads[0].load_model = vg.LoadModelType.EXPONENTIAL
        grid.loads[0].alpha = 1.6
        grid.loads[0].beta = 1.8
    else:
        pass
    nc: vg.NumericalCircuit = vg.compile_numerical_circuit_at(grid, scn_idx=0)
    problem: NonLinearOptimalPfProblem = NonLinearOptimalPfProblem(
        nc=nc, options=vg.OptimalPowerFlowOptions(solver=vg.SolverType.NONLINEAR_OPF),
        pf_init=False, Sbus_pf=nc.bus_data.installed_power, voltage_pf=nc.bus_data.Vbus, logger=vg.Logger())
    x: np.ndarray = problem.x0.copy()
    lam: np.ndarray = np.linspace(0.1, 0.1 * problem.neq, problem.neq)
    mu: np.ndarray = np.zeros(problem.nineq)
    problem.update(x)
    _, jacobian, _, _, hessian, _ = problem.get_jacobians_and_hessians(mu=mu, lam=lam, compute_hessians=True)
    numerical_jacobian: np.ndarray = np.zeros((problem.neq, problem.NV))
    numerical_hessian: np.ndarray = np.zeros((problem.NV, problem.NV))
    step: float = 1e-6
    for column in range(problem.NV):
        xp: np.ndarray = x.copy()
        xm: np.ndarray = x.copy()
        xp[column] += step
        xm[column] -= step
        _, gp, _ = problem.update(xp)
        _, jp, _, _, _, _ = problem.get_jacobians_and_hessians(mu=mu, lam=lam, compute_hessians=False)
        _, gm, _ = problem.update(xm)
        _, jm, _, _, _, _ = problem.get_jacobians_and_hessians(mu=mu, lam=lam, compute_hessians=False)
        numerical_jacobian[:, column] = (gp - gm) / (2.0 * step)
        numerical_hessian[:, column] = (jp.T @ lam - jm.T @ lam) / (2.0 * step)
    np.testing.assert_allclose(jacobian.toarray(), numerical_jacobian, atol=1e-6, rtol=0.0)
    np.testing.assert_allclose(hessian.toarray(), numerical_hessian, atol=1e-5, rtol=0.0)


@pytest.mark.skipif(not GSLV_AVAILABLE, reason="Licensed pygslv is required")
@pytest.mark.parametrize("engine", (vg.EngineType.VeraGrid, vg.EngineType.GSLV))
def test_nonlinear_opf_constant_current_balance(engine: vg.EngineType) -> None:
    """Check the complex ZIP demand against the solved branch terminal power.

    :param engine: Solver backend.
    :return: None.
    """
    grid: vg.MultiCircuit = build_admittance_load_grid(True)
    grid.loads[0].Ir = 4.0
    grid.loads[0].Ii = 2.0
    options: vg.OptimalPowerFlowOptions = vg.OptimalPowerFlowOptions(solver=vg.SolverType.NONLINEAR_OPF,
                                                                      ips_init_with_pf=False, ips_tolerance=1e-9)
    driver: vg.OptimalPowerFlowDriver = vg.OptimalPowerFlowDriver(grid=grid, options=options, engine=engine)
    driver.run()
    assert driver.results.converged
    voltage: complex = driver.results.voltage[1]
    expected: complex = 20.0 + 5.0j + voltage * np.conj(4.0 + 2.0j) + (10.0 + 4.0j) * abs(voltage) ** 2
    np.testing.assert_allclose(-driver.results.St[0], expected, atol=1e-6, rtol=0.0)
    np.testing.assert_allclose(driver.results.load_power[0], expected.real, atol=1e-6, rtol=0.0)
    np.testing.assert_allclose(driver.results.Sbus[1], -(20.0 + 5.0j + voltage * np.conj(4.0 + 2.0j)),
                               atol=1e-6, rtol=0.0)


@pytest.mark.skipif(not GSLV_AVAILABLE, reason="Licensed pygslv is required")
@pytest.mark.parametrize("engine", (vg.EngineType.VeraGrid, vg.EngineType.GSLV))
@pytest.mark.parametrize("alpha,beta", ((0.0, 0.0), (1.0, 1.0), (2.0, 2.0), (1.6, 1.8), (-0.5, 0.3)))
def test_nonlinear_opf_exponential_load_balance(engine: vg.EngineType, alpha: float, beta: float) -> None:
    """Check exponential demand against independent terminal power balance.

    :param engine: Solver backend.
    :param alpha: Active-power voltage exponent.
    :param beta: Reactive-power voltage exponent.
    :return: None.
    """
    grid: vg.MultiCircuit = build_admittance_load_grid(True)
    load: vg.Load = grid.loads[0]
    load.load_model = vg.LoadModelType.EXPONENTIAL
    load.alpha = alpha
    load.beta = beta
    options: vg.OptimalPowerFlowOptions = vg.OptimalPowerFlowOptions(solver=vg.SolverType.NONLINEAR_OPF,
                                                                      ips_init_with_pf=False, ips_tolerance=1e-9)
    driver: vg.OptimalPowerFlowDriver = vg.OptimalPowerFlowDriver(grid=grid, options=options, engine=engine)
    driver.run()
    assert driver.results.converged
    vm: float = abs(driver.results.voltage[1])
    expected: complex = 20.0 * vm ** alpha + 5.0j * vm ** beta + (10.0 + 4.0j) * vm ** 2
    np.testing.assert_allclose(-driver.results.St[0], expected, atol=1e-6, rtol=0.0)
    np.testing.assert_allclose(driver.results.load_power[0], expected.real, atol=1e-6, rtol=0.0)
    np.testing.assert_allclose(driver.results.Sbus[1], -(20.0 * vm ** alpha + 5.0j * vm ** beta),
                               atol=1e-6, rtol=0.0)


def test_exponential_load_derivatives_below_voltage_floor() -> None:
    """The clamped power law has zero derivatives below its voltage floor.

    :return: None.
    """
    grid: vg.MultiCircuit = build_admittance_load_grid(True)
    grid.loads[0].load_model = vg.LoadModelType.EXPONENTIAL
    grid.loads[0].alpha = 1.6
    grid.loads[0].beta = 1.8
    nc: vg.NumericalCircuit = vg.compile_numerical_circuit_at(grid, scn_idx=0)
    voltage_a: np.ndarray = np.array([1.0, 0.3e-6])
    voltage_b: np.ndarray = np.array([1.0, 0.7e-6])
    np.testing.assert_allclose(nc.load_data.get_exponential_power_injections_per_bus(voltage_a),
                               nc.load_data.get_exponential_power_injections_per_bus(voltage_b), atol=0.0, rtol=0.0)
    np.testing.assert_array_equal(nc.load_data.get_exponential_power_dS_dVm_per_bus(voltage_a), [0.0, 0.0])
    np.testing.assert_array_equal(nc.load_data.get_exponential_power_d2S_dVm2_per_bus(voltage_a), [0.0, 0.0])


@pytest.mark.skipif(not GSLV_AVAILABLE, reason="Licensed pygslv is required")
def test_nonlinear_opf_colocated_exponential_loads() -> None:
    """Sum different exponents at one bus and exclude inactive devices.

    :return: None.
    """
    grid: vg.MultiCircuit = build_admittance_load_grid(True)
    first: vg.Load = grid.loads[0]
    first.load_model = vg.LoadModelType.EXPONENTIAL
    first.alpha = 1.6
    first.beta = 1.8
    second: vg.Load = grid.add_load(grid.buses[1], vg.Load(P=5.0, Q=2.0,
        load_model=vg.LoadModelType.EXPONENTIAL, alpha=0.0, beta=2.0))
    grid.add_load(grid.buses[1], vg.Load(P=100.0, Q=20.0, active=False,
        load_model=vg.LoadModelType.EXPONENTIAL, alpha=1.3, beta=1.5))
    options: vg.OptimalPowerFlowOptions = vg.OptimalPowerFlowOptions(solver=vg.SolverType.NONLINEAR_OPF,
                                                                      ips_init_with_pf=False, ips_tolerance=1e-9)
    reference_voltage: np.ndarray | None = None
    for engine in (vg.EngineType.VeraGrid, vg.EngineType.GSLV):
        driver: vg.OptimalPowerFlowDriver = vg.OptimalPowerFlowDriver(grid=grid, options=options, engine=engine)
        driver.run()
        assert driver.results.converged
        vm: float = abs(driver.results.voltage[1])
        expected_first: float = first.P * vm ** first.alpha + first.G * vm ** 2
        expected_second: float = second.P * vm ** second.alpha
        expected_reactive: float = first.Q * vm ** first.beta - first.B * vm ** 2 + second.Q * vm ** second.beta
        np.testing.assert_allclose(driver.results.load_power, [expected_first, expected_second, 0.0], atol=1e-7)
        np.testing.assert_allclose(-driver.results.St[0], expected_first + expected_second + 1j * expected_reactive,
                                   atol=1e-6, rtol=0.0)
        if reference_voltage is None:
            reference_voltage = driver.results.voltage.copy()
        else:
            np.testing.assert_allclose(driver.results.voltage, reference_voltage, atol=1e-6, rtol=0.0)


@pytest.mark.skipif(not GSLV_AVAILABLE, reason="Licensed pygslv is required")
@pytest.mark.parametrize("scenario", (0, 1))
def test_exponential_load_power_flow_bridge(scenario: int) -> None:
    """Export exponential models and selected profiles to the native PF engine.

    :param scenario: Selected scenario column.
    :return: None.
    """
    grid: vg.MultiCircuit = build_admittance_load_grid(True)
    load: vg.Load = grid.loads[0]
    load.load_model = vg.LoadModelType.EXPONENTIAL
    load.alpha = 1.6
    load.beta = 1.8
    grid.create_profiles(steps=2, step_length=1, step_unit="h")
    grid.add_scenario(vg.StochasticScenario(name="alternative"))
    load.P_prof = np.array([[20.0, 30.0], [25.0, 35.0]])
    selected: np.ndarray = np.array([1, 0, 1], dtype=int)
    options: vg.PowerFlowOptions = vg.PowerFlowOptions(control_q=False, retry_with_other_methods=False,
                                                        tolerance=1e-10)
    reference: vg.PowerFlowTimeSeriesDriver = vg.PowerFlowTimeSeriesDriver(
        grid=grid, options=options, time_indices=selected, engine=vg.EngineType.VeraGrid, scn_idx=scenario)
    native: vg.PowerFlowTimeSeriesDriver = vg.PowerFlowTimeSeriesDriver(
        grid=grid, options=options, time_indices=selected, engine=vg.EngineType.GSLV, scn_idx=scenario)
    reference.run()
    native.run()
    np.testing.assert_allclose(native.results.voltage, reference.results.voltage, atol=1e-7, rtol=0.0)
    np.testing.assert_allclose(native.results.Sf, reference.results.Sf, atol=2e-5, rtol=0.0)


@pytest.mark.skipif(not GSLV_AVAILABLE, reason="Licensed pygslv is required")
def test_linear_opf_exponential_nominal_load() -> None:
    """Use nominal exponential demand in the linear OPF approximation.

    :return: None.
    """
    grid: vg.MultiCircuit = build_admittance_load_grid(True)
    grid.loads[0].load_model = vg.LoadModelType.EXPONENTIAL
    grid.loads[0].alpha = 1.6
    grid.loads[0].beta = 1.8
    for engine in (vg.EngineType.VeraGrid, vg.EngineType.GSLV):
        driver: vg.OptimalPowerFlowDriver = vg.OptimalPowerFlowDriver(grid=grid, engine=engine)
        driver.run()
        assert driver.results.converged
        np.testing.assert_allclose(driver.results.load_power, [20.0], atol=1e-6, rtol=0.0)
        np.testing.assert_allclose(driver.results.generator_power, [20.0], atol=1e-6, rtol=0.0)


@pytest.mark.skipif(not GSLV_AVAILABLE, reason="Licensed pygslv is required")
@pytest.mark.parametrize("scenario", (0, 1))
def test_linear_opf_exponential_selected_profiles(scenario: int) -> None:
    """Use selected nominal load values in linear OPF time series.

    :param scenario: Selected scenario column.
    :return: None.
    """
    grid: vg.MultiCircuit = build_admittance_load_grid(True)
    grid.loads[0].load_model = vg.LoadModelType.EXPONENTIAL
    grid.loads[0].alpha = 1.6
    grid.loads[0].beta = 1.8
    grid.create_profiles(steps=2, step_length=1, step_unit="h")
    grid.add_scenario(vg.StochasticScenario(name="alternative"))
    powers: np.ndarray = np.array([[20.0, 30.0], [25.0, 35.0]])
    grid.loads[0].P_prof = powers
    selected: np.ndarray = np.array([1, 0, 1], dtype=int)
    for engine in (vg.EngineType.VeraGrid, vg.EngineType.GSLV):
        driver: vg.OptimalPowerFlowTimeSeriesDriver = vg.OptimalPowerFlowTimeSeriesDriver(
            grid=grid, time_indices=selected, engine=engine, scn_idx=scenario)
        driver.run()
        assert np.all(driver.results.converged)
        np.testing.assert_allclose(driver.results.load_power[:, 0], powers[selected, scenario], atol=1e-6, rtol=0.0)


@pytest.mark.skipif(not GSLV_AVAILABLE, reason="Licensed pygslv is required")
def test_linear_analysis_exponential_nominal_load() -> None:
    """Compare linear factors and flows with an exponential load at nominal voltage.

    :return: None.
    """
    grid: vg.MultiCircuit = build_admittance_load_grid(True)
    grid.loads[0].load_model = vg.LoadModelType.EXPONENTIAL
    grid.loads[0].alpha = 1.6
    grid.loads[0].beta = 1.8
    reference: vg.LinearAnalysisDriver = vg.LinearAnalysisDriver(grid=grid, engine=vg.EngineType.VeraGrid)
    native: vg.LinearAnalysisDriver = vg.LinearAnalysisDriver(grid=grid, engine=vg.EngineType.GSLV)
    reference.run()
    native.run()
    np.testing.assert_allclose(native.results.PTDF, reference.results.PTDF, atol=1e-8, rtol=0.0)
    np.testing.assert_allclose(native.results.Sf, reference.results.Sf, atol=1e-6, rtol=0.0)

"""Linear OPF series-controller dispatch and selected-profile parity."""
from enum import Enum

import numpy as np
import pytest

import VeraGridEngine.api as vg
from VeraGridEngine.Compilers.Gslv.activation import GSLV_AVAILABLE
from VeraGridEngine.enumerations import TcscControlMode, UpfcControlMode


class DispatchCase(Enum):
    """Reference linear OPF series-branch approximations."""
    TCSC = 0
    TCSC_FIXED = 1
    SSSC = 2
    IPFC = 3
    IPFC_VOLTAGE = 4


def build_series_dispatch_grid(case: DispatchCase, active: bool) -> vg.MultiCircuit:
    """Build a mesh with a binding feeder limit and unique economic dispatch.

    :param case: Series device and its PF control mode.
    :param active: Whether the series branch is energized.
    :return: Three-bus dispatch circuit.
    """
    grid: vg.MultiCircuit = vg.MultiCircuit(Sbase=100.0)
    slack: vg.Bus = vg.Bus(name="cheap", is_slack=True, Vnom=110.0)
    middle: vg.Bus = vg.Bus(name="transit", Vnom=110.0)
    demand: vg.Bus = vg.Bus(name="demand", Vnom=110.0)
    grid.add_bus(slack)
    grid.add_bus(middle)
    grid.add_bus(demand)
    grid.add_generator(slack, vg.Generator(name="cheap", Pmin=0.0, Pmax=100.0, Cost=1.0))
    grid.add_generator(demand, vg.Generator(name="local", Pmin=0.0, Pmax=100.0, Cost=20.0))
    grid.add_load(demand, vg.Load(P=100.0))
    grid.add_line(vg.Line(bus_from=slack, bus_to=middle, name="feed", r=0.0, x=0.1, rate=1000.0))
    grid.add_line(vg.Line(bus_from=slack, bus_to=demand, name="limited", r=0.0, x=0.1, rate=10.0))
    if case in (DispatchCase.TCSC, DispatchCase.TCSC_FIXED):
        mode: TcscControlMode = (TcscControlMode.FixedReactance
            if case == DispatchCase.TCSC_FIXED else TcscControlMode.ActivePower)
        grid.add_tcsc(vg.TCSC(bus_from=middle, bus_to=demand, name="series", x=0.1,
                             x_min=0.01, x_max=0.2, Pfset=3.0, active=active, rate=50.0, control_mode=mode))
    elif case == DispatchCase.SSSC:
        grid.add_sssc(vg.SSSC(bus_from=middle, bus_to=demand, name="series", x=0.1,
                             Pfset=3.0, active=active, rate=50.0))
    else:
        ipfc_mode: UpfcControlMode = (UpfcControlMode.SeriesVoltage
            if case == DispatchCase.IPFC_VOLTAGE else UpfcControlMode.PowerFlow)
        grid.add_ipfc(vg.IPFC(bus_from=middle, bus_to=demand, name="series", x=0.1,
                             Pfset=3.0, Qfset=2.0, active=active, rate=50.0, control_mode=ipfc_mode,
                             Vcr_mag=0.01, Vcr_angle=0.3))
    return grid


@pytest.mark.skipif(not GSLV_AVAILABLE, reason="Licensed pygslv is required")
@pytest.mark.parametrize("case", tuple(DispatchCase))
@pytest.mark.parametrize("active", (False, True))
def test_series_linear_opf_dispatch(case: DispatchCase, active: bool) -> None:
    """Match the reference free-flow or passive model and economic optimum.

    :param case: Controller family and mode.
    :param active: Energized state.
    :return: None.
    """
    grid: vg.MultiCircuit = build_series_dispatch_grid(case, active)
    expected_transfer: float = 0.0 if not active else 5.0 if case == DispatchCase.TCSC_FIXED else 50.0
    expected_generation: np.ndarray = np.array([10.0 + expected_transfer, 90.0 - expected_transfer])
    engine: vg.EngineType
    for engine in (vg.EngineType.VeraGrid, vg.EngineType.GSLV):
        driver: vg.OptimalPowerFlowDriver = vg.OptimalPowerFlowDriver(grid, engine=engine)
        driver.run()
        assert driver.engine == engine
        assert driver.results.converged
        np.testing.assert_allclose(driver.results.generator_power, expected_generation, atol=1e-6)
        np.testing.assert_allclose(driver.results.Sf.real, [expected_transfer, 10.0, expected_transfer], atol=1e-6)
        np.testing.assert_allclose(driver.results.load_shedding, 0.0, atol=1e-6)
        # Independent nodal balance and economic cost, not solver status alone.
        assert np.isclose(np.sum(driver.results.generator_power), 100.0, atol=1e-6)
        assert np.isclose(driver.results.generator_power @ np.array([1.0, 20.0]),
                          expected_generation @ np.array([1.0, 20.0]), atol=1e-6)


@pytest.mark.skipif(not GSLV_AVAILABLE, reason="Licensed pygslv is required")
@pytest.mark.parametrize("case", tuple(DispatchCase))
@pytest.mark.parametrize("scenario", (0, 1))
def test_series_linear_opf_selected_profiles(case: DispatchCase, scenario: int) -> None:
    """Preserve outages, mode changes, ratings and reordered duplicate times.

    :param case: Series controller family.
    :param scenario: Selected scenario column.
    :return: None.
    """
    grid: vg.MultiCircuit = build_series_dispatch_grid(case, True)
    grid.format_profiles(index=np.array([0, 1, 2]))
    grid.add_scenario(vg.StochasticScenario(name="alternative"))
    source: vg.TCSC | vg.SSSC | vg.IPFC
    if case in (DispatchCase.TCSC, DispatchCase.TCSC_FIXED):
        source = grid.tcsc_devices[0]
        # The time-series mode overrides the scalar mode in both directions.
        source.control_mode_prof = np.array([
            [TcscControlMode.FixedReactance, TcscControlMode.ActivePower],
            [TcscControlMode.ActivePower, TcscControlMode.FixedReactance],
            [TcscControlMode.ActivePower, TcscControlMode.FixedReactance]], dtype=object)
    elif case == DispatchCase.SSSC:
        source = grid.sssc_devices[0]
    else:
        source = grid.ipfc_devices[0]
    rates: np.ndarray = np.array([[20., 30.], [50., 40.], [10., 15.]])
    active: np.ndarray = np.array([[True, False], [False, True], [True, True]])
    source.rate_prof = rates
    source.active_prof = active
    source.Pfset_prof = np.array([[1., 2.], [3., 4.], [5., 6.]])
    selected: np.ndarray = np.array([2, 0, 2, 1], dtype=int)
    transfer: np.ndarray = rates[selected, scenario].copy()
    if case in (DispatchCase.TCSC, DispatchCase.TCSC_FIXED):
        fixed: np.ndarray = (source.control_mode_prof.toarray()[selected, scenario] == TcscControlMode.FixedReactance)
        transfer[fixed] = 5.0
    else:
        pass
    transfer[~active[selected, scenario]] = 0.0
    expected_generation: np.ndarray = np.column_stack((10.0 + transfer, 90.0 - transfer))
    expected_flows: np.ndarray = np.column_stack((transfer, np.full(4, 10.0), transfer))
    engine: vg.EngineType
    for engine in (vg.EngineType.VeraGrid, vg.EngineType.GSLV):
        driver: vg.OptimalPowerFlowTimeSeriesDriver = vg.OptimalPowerFlowTimeSeriesDriver(
            grid=grid, time_indices=selected, engine=engine, scn_idx=scenario)
        driver.run()
        assert driver.engine == engine
        assert np.all(driver.results.converged)
        np.testing.assert_allclose(driver.results.generator_power, expected_generation, atol=1e-6)
        np.testing.assert_allclose(driver.results.Sf.real, expected_flows, atol=1e-6)
        np.testing.assert_allclose(driver.results.load_shedding, 0.0, atol=1e-6)

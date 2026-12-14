"""End-to-end regression coverage for fixed tap magnitudes in linear OPF."""

import numpy as np
import pytest

from VeraGridEngine.Devices.Branches.line import Line
from VeraGridEngine.Devices.Branches.transformer import Transformer2W
from VeraGridEngine.Devices.Injections.generator import Generator
from VeraGridEngine.Devices.Injections.load import Load
from VeraGridEngine.Devices.Substation.bus import Bus
from VeraGridEngine.Devices.multi_circuit import MultiCircuit
from VeraGridEngine.Simulations.OPF.opf_driver import OptimalPowerFlowDriver
from VeraGridEngine.Simulations.OPF.opf_options import OptimalPowerFlowOptions
from VeraGridEngine.Simulations.OPF.opf_ts_driver import OptimalPowerFlowTimeSeriesDriver


def build_tap_dispatch_grid(tap_module: float) -> MultiCircuit:
    """Build a meshed network whose congestion and dispatch depend on the tap.

    :param tap_module: Fixed off-nominal ratio on the indirect supply path.
    :return: Three-bus circuit with two hourly load levels.
    """
    grid: MultiCircuit = MultiCircuit()
    source: Bus = grid.add_bus(Bus(name="source", Vnom=100.0, is_slack=True))
    intermediate: Bus = grid.add_bus(Bus(name="intermediate", Vnom=100.0))
    demand: Bus = grid.add_bus(Bus(name="demand", Vnom=100.0))
    # The direct line binds; the transformer changes sharing between the two paths.
    grid.add_line(Line(bus_from=source, bus_to=demand, x=0.1, rate=40.0, cost=100000.0))
    grid.add_line(Line(bus_from=intermediate, bus_to=demand, x=0.1, rate=200.0, cost=100000.0))
    grid.add_transformer2w(Transformer2W(bus_from=source, bus_to=intermediate,
        HV=100.0, LV=100.0, x=0.1, rate=200.0, tap_module=tap_module, cost=100000.0))
    grid.add_generator(source, Generator(name="cheap", Pmax=200.0, Cost=10.0, enabled_dispatch=True))
    grid.add_generator(demand, Generator(name="local", Pmax=200.0, Cost=50.0, enabled_dispatch=True))
    load: Load = grid.add_load(demand, Load(name="demand", P=100.0, Cost=10000.0))
    # Both hours remain congested; profiles exercise incremental and full compilation.
    grid.create_profiles(steps=2, step_length=1, step_unit="h")
    load.P_prof = np.array([100.0, 110.0])
    return grid


@pytest.mark.parametrize("tap_module", (0.9, 1.0, 1.1))
@pytest.mark.parametrize("use_numerical_circuit_update", (True, False))
def test_linear_opf_tap_dispatch(tap_module: float, use_numerical_circuit_update: bool) -> None:
    """Verify analytical congestion, generation and angles for both driver workflows.

    :param tap_module: Transformer ratio, including the nominal control case.
    :param use_numerical_circuit_update: Reuse or rebuild time-series numerical data.
    :return: None.
    """
    grid: MultiCircuit = build_tap_dispatch_grid(tap_module)
    options: OptimalPowerFlowOptions = OptimalPowerFlowOptions(
        use_numerical_circuit_update=use_numerical_circuit_update)
    # Parallel-path sharing gives F_direct = P_cheap * (tap + 1) / (tap + 2).
    cheap_power: float = 40.0 * (tap_module + 2.0) / (tap_module + 1.0)
    snapshot: OptimalPowerFlowDriver = OptimalPowerFlowDriver(grid=grid, options=options)
    snapshot.run()
    assert snapshot.results.converged
    np.testing.assert_allclose(snapshot.results.generator_power, [cheap_power, 100.0 - cheap_power], atol=1e-6)
    np.testing.assert_allclose(snapshot.results.Sf.real, [40.0, cheap_power - 40.0, cheap_power - 40.0], atol=1e-6)
    # Check the transformer angle drop independently of the dispatch allocation.
    angles: np.ndarray = np.angle(snapshot.results.voltage)
    np.testing.assert_allclose(angles[0] - angles[1], (cheap_power - 40.0) * 0.1 * tap_module / grid.Sbase, atol=1e-8)
    series: OptimalPowerFlowTimeSeriesDriver = OptimalPowerFlowTimeSeriesDriver(grid=grid, options=options, scn_idx=0)
    series.run()
    assert np.all(series.results.converged)
    np.testing.assert_allclose(series.results.generator_power[:, 0], cheap_power, atol=1e-6)
    np.testing.assert_allclose(series.results.generator_power[:, 1], np.array([100.0, 110.0]) - cheap_power, atol=1e-6)
    np.testing.assert_allclose(series.results.Sf.real[:, 0], 40.0, atol=1e-6)
    np.testing.assert_allclose(series.results.load_shedding, 0.0, atol=1e-6)
    # Disabling the formulation option must not alter the stored transformer setting.
    assert grid.transformers2w[0].tap_module == tap_module

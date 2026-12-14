"""Transformer monitoring must preserve the feasible OPF dispatch across engines."""

import numpy as np
import pytest

import VeraGridEngine.api as vg
from VeraGridEngine.Compilers.Gslv.activation import GSLV_AVAILABLE


@pytest.mark.skipif(not GSLV_AVAILABLE, reason="Licensed pygslv is required")
@pytest.mark.parametrize("monitored", (False, True))
def test_transformer_monitoring_preserves_opf_dispatch(monitored: bool) -> None:
    """Apply a transformer rating only when the user enables monitoring.

    :param monitored: Whether the transformer rating constrains dispatch.
    :return: None.
    """
    grid: vg.MultiCircuit = vg.MultiCircuit()
    slack: vg.Bus = vg.Bus(name="Supply", Vnom=110.0, is_slack=True)
    demand: vg.Bus = vg.Bus(name="Demand", Vnom=110.0)
    grid.add_bus(slack)
    grid.add_bus(demand)
    grid.add_generator(slack, vg.Generator(P=100.0, Pmin=0.0, Pmax=200.0, Cost=1.0))
    grid.add_load(demand, vg.Load(P=100.0, Cost=1000.0))
    transformer: vg.Transformer2W = vg.Transformer2W(
        bus_from=slack, bus_to=demand, r=0.01, x=0.1, rate=10.0,
        monitor_loading=monitored, cost=10000.0)
    grid.add_transformer2w(transformer)
    options: vg.OptimalPowerFlowOptions = vg.OptimalPowerFlowOptions()
    expected: float = 10.0 if monitored else 100.0
    engine: vg.EngineType
    for engine in (vg.EngineType.VeraGrid, vg.EngineType.GSLV):
        driver: vg.OptimalPowerFlowDriver = vg.OptimalPowerFlowDriver(grid=grid, options=options, engine=engine)
        driver.run()
        assert driver.results.converged
        np.testing.assert_allclose(driver.results.generator_power, [expected], atol=1e-6)
        np.testing.assert_allclose(driver.results.load_shedding, [100.0 - expected], atol=1e-6)

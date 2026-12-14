"""Selected HVDC profile orders pass through the production GSLV adapter."""

import numpy as np
import pytest

import VeraGridEngine.api as vg
from VeraGridEngine.Compilers.Gslv.activation import GSLV_AVAILABLE
from tests.NonLinearOPF.test_hvdc_units import build_hvdc_dispatch_grid


@pytest.mark.skipif(not GSLV_AVAILABLE, reason="Licensed pygslv is required")
@pytest.mark.parametrize("scenario", (0, 1))
def test_fixed_hvdc_orders_in_selected_opf_times(scenario: int) -> None:
    """Preserve fixed dispatchability and selected MW orders in both engines.

    :param scenario: Selected source scenario column.
    :return: None.
    """
    grid: vg.MultiCircuit = build_hvdc_dispatch_grid(dispatchable=False)
    grid.format_profiles(index=np.array([0, 1, 2]))
    grid.add_scenario(vg.StochasticScenario(name="alternative"))
    grid.hvdc_lines[0].Pset_prof = np.array([[10.0, 15.0], [20.0, 25.0], [30.0, 35.0]])
    selected: np.ndarray = np.array([2, 0], dtype=int)
    expected: np.ndarray = np.array([30.0, 10.0]) + 5.0 * scenario
    options: vg.OptimalPowerFlowOptions = vg.OptimalPowerFlowOptions()
    engine: vg.EngineType
    for engine in (vg.EngineType.VeraGrid, vg.EngineType.GSLV):
        driver: vg.OptimalPowerFlowTimeSeriesDriver = vg.OptimalPowerFlowTimeSeriesDriver(
            grid=grid, options=options, time_indices=selected, engine=engine, scn_idx=scenario)
        driver.run()
        assert driver.engine == engine
        assert np.all(driver.results.converged)
        np.testing.assert_allclose(driver.results.hvdc_Pf[:, 0], expected, atol=1e-6)
        np.testing.assert_allclose(driver.results.generator_power[:, 0], expected, atol=1e-6)
        np.testing.assert_allclose(driver.results.generator_power[:, 1], 100.0 - expected, atol=1e-6)

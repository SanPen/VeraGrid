"""Public LCC nonlinear OPF parity on the original reference archives."""
from pathlib import Path

import numpy as np
import pytest
import VeraGridEngine.api as vg
from VeraGridEngine.Compilers.Gslv.activation import GSLV_AVAILABLE
from VeraGridEngine.Compilers.Gslv.conversion import to_gslv


@pytest.mark.skipif(not GSLV_AVAILABLE, reason="Licensed pygslv is required")
@pytest.mark.parametrize("filename", ("01_6_pulse.veragrid", "02_12_pulse.veragrid",
                                     "03_hybrid_lcc_vsc.veragrid", "04_6_pulse_no_neg_pole.veragrid"))
def test_lcc_nonlinear_opf_public_parity(filename: str) -> None:
    """Compare converged public results and shared converter ordering.

    :param filename: Original VeraGrid LCC example.
    :return: None.
    """
    path: Path = Path(__file__).resolve().parents[3] / "Grids_and_profiles/grids/LCC examples" / filename
    grid: vg.MultiCircuit = vg.open_file(str(path))
    options: vg.OptimalPowerFlowOptions = vg.OptimalPowerFlowOptions(solver=vg.SolverType.NONLINEAR_OPF)
    reference: vg.OptimalPowerFlowDriver = vg.OptimalPowerFlowDriver(grid, options, engine=vg.EngineType.VeraGrid)
    native: vg.OptimalPowerFlowDriver = vg.OptimalPowerFlowDriver(grid, options, engine=vg.EngineType.GSLV)
    reference.run()
    native.run()
    assert reference.results.converged and native.results.converged
    np.testing.assert_allclose(native.results.voltage, reference.results.voltage, atol=1e-7, rtol=0.)
    np.testing.assert_allclose(native.results.generator_power, reference.results.generator_power, atol=1e-6, rtol=0.)
    np.testing.assert_allclose(native.results.vsc_Pf, reference.results.vsc_Pf, atol=1e-6, rtol=0.)
    assert len(native.results.vsc_Pf) == grid.get_converter_number()


@pytest.mark.skipif(not GSLV_AVAILABLE, reason="Licensed pygslv is required")
@pytest.mark.parametrize("filename", ("01_6_pulse.veragrid", "02_12_pulse.veragrid",
                                     "03_hybrid_lcc_vsc.veragrid", "04_6_pulse_no_neg_pole.veragrid"))
def test_lcc_power_flow_public_parity(filename: str) -> None:
    """Preserve converter ordering and physical results through the public driver.

    :param filename: Original VeraGrid LCC example.
    :return: None.
    """
    path: Path = Path(__file__).resolve().parents[3] / "Grids_and_profiles/grids/LCC examples" / filename
    grid: vg.MultiCircuit = vg.open_file(str(path))
    options: vg.PowerFlowOptions = vg.PowerFlowOptions(control_q=False, retry_with_other_methods=False, max_iter=100)
    reference: vg.PowerFlowDriver = vg.PowerFlowDriver(grid, options, engine=vg.EngineType.VeraGrid)
    native: vg.PowerFlowDriver = vg.PowerFlowDriver(grid, options, engine=vg.EngineType.GSLV)
    reference.run()
    native.run()
    assert reference.results.converged and native.results.converged
    np.testing.assert_allclose(native.results.voltage, reference.results.voltage, atol=1e-5, rtol=0.)
    np.testing.assert_allclose(native.results.Pfp_vsc, reference.results.Pfp_vsc, atol=1e-3, rtol=0.)
    np.testing.assert_array_equal(native.results.converter_is_lcc, reference.results.converter_is_lcc)


@pytest.mark.skipif(not GSLV_AVAILABLE, reason="Licensed pygslv is required")
def test_lcc_linear_opf_dispatch_public_parity() -> None:
    """Dispatch the original two-station reference case through both engines.

    :return: None.
    """
    path: Path = Path(__file__).resolve().parents[3] / "Grids_and_profiles/grids/LCC examples/02_12_pulse.veragrid"
    grid: vg.MultiCircuit = vg.open_file(str(path))
    for generator in grid.generators:
        generator.active = False
    for load in grid.loads:
        load.active = False
    grid.add_generator(grid.buses[0], vg.Generator(name="Cheap", Pmax=250., Pmin=0., Cost=1., enabled_dispatch=True))
    grid.add_generator(grid.buses[3], vg.Generator(name="Expensive", Pmax=250., Pmin=0., Cost=100., enabled_dispatch=True))
    grid.add_load(grid.buses[3], vg.Load(name="Demand", P=100., Q=0.))
    options: vg.OptimalPowerFlowOptions = vg.OptimalPowerFlowOptions()
    reference: vg.OptimalPowerFlowDriver = vg.OptimalPowerFlowDriver(grid, options, engine=vg.EngineType.VeraGrid)
    native: vg.OptimalPowerFlowDriver = vg.OptimalPowerFlowDriver(grid, options, engine=vg.EngineType.GSLV)
    reference.run()
    native.run()
    assert reference.results.converged and native.results.converged
    np.testing.assert_allclose(reference.results.vsc_Pf, [-100., 100.], atol=1e-5, rtol=0.)
    np.testing.assert_allclose(native.results.vsc_Pf, reference.results.vsc_Pf, atol=1e-5, rtol=0.)


@pytest.mark.skipif(not GSLV_AVAILABLE, reason="Licensed pygslv is required")
@pytest.mark.parametrize("scenario", (0, 1))
@pytest.mark.parametrize("switch_active", (False, True))
def test_lcc_power_flow_selected_times_and_scenarios(scenario: int, switch_active: bool) -> None:
    """Export selected converter profiles and retain their result ordering.

    :param scenario: Selected source scenario.
    :param switch_active: Deactivate the LCC at selected source times.
    :return: None.
    """
    path: Path = Path(__file__).resolve().parents[3] / "Grids_and_profiles/grids/LCC examples/03_hybrid_lcc_vsc.veragrid"
    grid: vg.MultiCircuit = vg.open_file(str(path))
    grid.format_profiles(index=np.array([0, 1, 2]))
    grid.add_scenario(vg.StochasticScenario(name="alternative"))
    grid.lcc_devices[0].rate_prof = np.array([[300., 280.], [290., 270.], [280., 260.]])
    if switch_active:
        grid.lcc_devices[0].active_prof = np.array([[True, False], [True, True], [False, True]])
    else:
        pass
    selected: np.ndarray = np.array([2, 0, 2], dtype=int)
    options: vg.PowerFlowOptions = vg.PowerFlowOptions(control_q=False, retry_with_other_methods=False, max_iter=100)
    reference: vg.PowerFlowTimeSeriesDriver = vg.PowerFlowTimeSeriesDriver(
        grid=grid, options=options, time_indices=selected, engine=vg.EngineType.VeraGrid, scn_idx=scenario)
    native: vg.PowerFlowTimeSeriesDriver = vg.PowerFlowTimeSeriesDriver(
        grid=grid, options=options, time_indices=selected, engine=vg.EngineType.GSLV, scn_idx=scenario)
    reference.run()
    native.run()
    np.testing.assert_allclose(native.results.voltage, reference.results.voltage, atol=1e-5, rtol=0.)
    np.testing.assert_allclose(native.results.Pf_vsc, reference.results.Pf_vsc, atol=1e-3, rtol=0.)
    np.testing.assert_array_equal(native.results.converter_is_lcc, reference.results.converter_is_lcc)


@pytest.mark.skipif(not GSLV_AVAILABLE, reason="Licensed pygslv is required")
def test_lcc_linear_analysis_converter_order() -> None:
    """Keep hybrid converter names and sensitivity columns aligned.

    :return: None.
    """
    path: Path = Path(__file__).resolve().parents[3] / "Grids_and_profiles/grids/LCC examples/03_hybrid_lcc_vsc.veragrid"
    grid: vg.MultiCircuit = vg.open_file(str(path))
    reference: vg.LinearAnalysisDriver = vg.LinearAnalysisDriver(grid=grid, engine=vg.EngineType.VeraGrid)
    native: vg.LinearAnalysisDriver = vg.LinearAnalysisDriver(grid=grid, engine=vg.EngineType.GSLV)
    reference.run()
    native.run()
    np.testing.assert_array_equal(native.results.vsc_names, grid.get_converter_names())
    assert native.results.VscDF.shape[1] == grid.get_converter_number()
    assert native.results.VscODF.shape == (grid.get_branch_number(add_switch=True, add_vsc=False, add_hvdc=False),
                                           grid.get_converter_number())
    np.testing.assert_allclose(native.results.PTDF, reference.results.PTDF, atol=1e-8, rtol=0.)
    np.testing.assert_allclose(native.results.Sf, reference.results.Sf, atol=1e-5, rtol=0.)
    np.testing.assert_allclose(native.results.VscDF, reference.results.VscDF, atol=1e-8, rtol=0.)


@pytest.mark.skipif(not GSLV_AVAILABLE, reason="Licensed pygslv is required")
def test_lcc_contingency_targets_converted_device() -> None:
    """Resolve an LCC contingency to the exported station.

    :return: None.
    """
    path: Path = Path(__file__).resolve().parents[3] / "Grids_and_profiles/grids/LCC examples/03_hybrid_lcc_vsc.veragrid"
    grid: vg.MultiCircuit = vg.open_file(str(path))
    group: vg.ContingencyGroup = vg.ContingencyGroup(name="LCC outage")
    grid.add_contingency_group(group)
    grid.add_contingency(vg.Contingency(device=grid.lcc_devices[0], group=group))
    converted, _ = to_gslv(grid, use_time_series=False, scn_idx=0)
    assert converted.contingencies[0].device.get_idtag() == converted.lccs[0].get_idtag()


@pytest.mark.skipif(not GSLV_AVAILABLE, reason="Licensed pygslv is required")
def test_inactive_lcc_public_power_flow() -> None:
    """Keep an inactive LCC result row without injecting its scheduled power.

    :return: None.
    """
    path: Path = Path(__file__).resolve().parents[3] / "Grids_and_profiles/grids/LCC examples/03_hybrid_lcc_vsc.veragrid"
    grid: vg.MultiCircuit = vg.open_file(str(path))
    grid.lcc_devices[0].active = False
    options: vg.PowerFlowOptions = vg.PowerFlowOptions(control_q=False, retry_with_other_methods=False, max_iter=100)
    reference: vg.PowerFlowDriver = vg.PowerFlowDriver(grid, options, engine=vg.EngineType.VeraGrid)
    native: vg.PowerFlowDriver = vg.PowerFlowDriver(grid, options, engine=vg.EngineType.GSLV)
    reference.run()
    native.run()
    np.testing.assert_array_equal(native.results.converter_is_lcc, reference.results.converter_is_lcc)
    assert len(native.results.Pfp_vsc) == grid.get_converter_number()
    assert abs(native.results.Pfp_vsc[-1]) < 1e-10
    np.testing.assert_allclose(native.results.Pfp_vsc, reference.results.Pfp_vsc, atol=1e-3, rtol=0.)


@pytest.mark.skipif(not GSLV_AVAILABLE, reason="Licensed pygslv is required")
@pytest.mark.parametrize("solver", (vg.SolverType.LINEAR_OPF, vg.SolverType.NONLINEAR_OPF))
def test_inactive_lcc_public_opf(solver: vg.SolverType) -> None:
    """Retain an inactive station's zero result in both OPF formulations.

    :param solver: Linear or nonlinear OPF formulation.
    :return: None.
    """
    path: Path = Path(__file__).resolve().parents[3] / "Grids_and_profiles/grids/LCC examples/03_hybrid_lcc_vsc.veragrid"
    grid: vg.MultiCircuit = vg.open_file(str(path))
    grid.lcc_devices[0].active = False
    options: vg.OptimalPowerFlowOptions = vg.OptimalPowerFlowOptions(solver=solver)
    reference: vg.OptimalPowerFlowDriver = vg.OptimalPowerFlowDriver(grid, options, engine=vg.EngineType.VeraGrid)
    native: vg.OptimalPowerFlowDriver = vg.OptimalPowerFlowDriver(grid, options, engine=vg.EngineType.GSLV)
    reference.run()
    native.run()
    assert len(native.results.vsc_Pf) == grid.get_converter_number()
    assert abs(native.results.vsc_Pf[-1]) < 1e-10
    np.testing.assert_allclose(native.results.vsc_Pf, reference.results.vsc_Pf, atol=1e-4, rtol=0.)


@pytest.mark.skipif(not GSLV_AVAILABLE, reason="Licensed pygslv is required")
@pytest.mark.parametrize("solver", (vg.SolverType.LINEAR_OPF, vg.SolverType.NONLINEAR_OPF))
@pytest.mark.parametrize("scenario", (0, 1))
@pytest.mark.parametrize("switch_active", (False, True))
def test_lcc_opf_selected_times(solver: vg.SolverType, scenario: int, switch_active: bool) -> None:
    """Compare repeated selected hybrid OPF time rows and converter ordering.

    :param solver: Linear or nonlinear OPF formulation.
    :param scenario: Selected source scenario.
    :param switch_active: Deactivate the LCC at selected source times.
    :return: None.
    """
    path: Path = Path(__file__).resolve().parents[3] / "Grids_and_profiles/grids/LCC examples/03_hybrid_lcc_vsc.veragrid"
    grid: vg.MultiCircuit = vg.open_file(str(path))
    grid.format_profiles(index=np.array([0, 1, 2]))
    grid.add_scenario(vg.StochasticScenario(name="alternative"))
    grid.lcc_devices[0].rate_prof = np.array([[300., 280.], [290., 270.], [280., 260.]])
    if switch_active:
        grid.lcc_devices[0].active_prof = np.array([[True, False], [True, True], [False, True]])
    else:
        pass
    selected: np.ndarray = np.array([2, 0, 2], dtype=int)
    options: vg.OptimalPowerFlowOptions = vg.OptimalPowerFlowOptions(solver=solver)
    reference: vg.OptimalPowerFlowTimeSeriesDriver = vg.OptimalPowerFlowTimeSeriesDriver(
        grid=grid, options=options, time_indices=selected, engine=vg.EngineType.VeraGrid, scn_idx=scenario)
    native: vg.OptimalPowerFlowTimeSeriesDriver = vg.OptimalPowerFlowTimeSeriesDriver(
        grid=grid, options=options, time_indices=selected, engine=vg.EngineType.GSLV, scn_idx=scenario)
    reference.run()
    native.run()
    np.testing.assert_array_equal(native.results.converged, reference.results.converged)
    assert np.all(native.results.converged)
    np.testing.assert_allclose(native.results.vsc_Pf, reference.results.vsc_Pf, atol=1e-4, rtol=0.)
    np.testing.assert_array_equal(native.results.converter_is_lcc, reference.results.converter_is_lcc)

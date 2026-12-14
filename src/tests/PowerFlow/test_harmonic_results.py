import numpy as np

from VeraGridEngine.Devices.multi_circuit import MultiCircuit
from VeraGridEngine.enumerations import ResultTypes, SimulationTypes
from VeraGridEngine.Simulations.driver_handler import create_driver
from VeraGridEngine.Simulations.Harmonics3phase.harmonic_driver import Harmonics3phaseDriver
from VeraGridEngine.Simulations.Harmonics3phase.harmonic_results import Harmonics3phaseResults


def test_harmonic_result_tables_and_thd() -> None:
    """Show per-phase harmonic values and exclude the neutral from THD.

    :return: None.
    """
    results: Harmonics3phaseResults = Harmonics3phaseResults(np.array([5.0, 7.0]), np.array(['B']), np.array(['L']))
    results.fundamental[0, :] = [0.0, 1.0, 2.0, 0.0]
    results.voltage[:, :] = [[0.3j, 0.03j, 0.04j, 0.01j], [0.4j, 0.04j, 0.0j, 0.0j]]
    thd: np.ndarray = results.mdl(ResultTypes.HarmonicVoltageTHD).data_c
    np.testing.assert_allclose(thd[0, :2], [5.0, 2.0])
    assert np.isnan(thd[0, 2])
    voltage_table = results.mdl(ResultTypes.HarmonicVoltageMagnitude)
    np.testing.assert_allclose(voltage_table.data_c, np.abs(results.voltage))
    assert list(voltage_table.cols_c) == ['B N', 'B A', 'B B', 'B C']


def test_harmonic_driver_can_be_created_for_saved_results() -> None:
    """The session loader can instantiate the harmonic results owner.

    :return: None.
    """
    driver = create_driver(grid=MultiCircuit(), driver_tpe=SimulationTypes.Harmonics3phase_run,
                           time_indices=None, scn_idx=0)
    assert isinstance(driver, Harmonics3phaseDriver)
    assert ResultTypes.HarmonicVoltageTHDA in driver.results.get_results_type_dict()
    assert ResultTypes.HarmonicVoltageTHDA in driver.results.available_results[ResultTypes.BusResults]
    assert ResultTypes.HarmonicCurrentFromMagnitudeA in driver.results.available_results[ResultTypes.BranchResults]
    assert ResultTypes.HarmonicVoltageTHDA not in driver.results.available_results[ResultTypes.BranchResults]


def test_phase_tables_use_asset_columns() -> None:
    """Phase tables preserve asset order and slice the correct conductors.

    :return: None.
    """
    results: Harmonics3phaseResults = Harmonics3phaseResults(
        np.array([5.0, 7.0]), np.array(['B1', 'B2']), np.array(['L1', 'L2']))
    results.voltage[:, :] = [[0, 1, 2, 3, 4, 5, 6, 7], [8, 9, 10, 11, 12, 13, 14, 15]]
    results.current_from[:, :] = 1j * results.voltage
    results.fundamental[:, :] = 1.0
    results.fundamental_current_from[:, :] = 1.0
    voltage = results.mdl(ResultTypes.HarmonicVoltageMagnitudeB)
    assert list(voltage.cols_c) == ['B1', 'B2']
    np.testing.assert_array_equal(voltage.data_c, [[2, 6], [10, 14]])
    current = results.mdl(ResultTypes.HarmonicCurrentFromAngleC)
    assert list(current.cols_c) == ['L1', 'L2']
    np.testing.assert_allclose(current.data_c, 90.0)
    thd = results.mdl(ResultTypes.HarmonicVoltageTHDA)
    assert list(thd.cols_c) == ['B1', 'B2']
    np.testing.assert_allclose(thd.data_c, [[100 * np.hypot(1, 9), 100 * np.hypot(5, 13)]])
    neutral = results.mdl(ResultTypes.HarmonicCurrentFromTHDN)
    assert list(neutral.cols_c) == ['L1', 'L2']
    np.testing.assert_allclose(neutral.data_c, [[800, 100 * np.hypot(4, 12)]])


def test_thd_excludes_interharmonics() -> None:
    """Interharmonic components remain visible but do not increase harmonic THD.

    :return: None.
    """
    results: Harmonics3phaseResults = Harmonics3phaseResults(np.array([2.5, 5.0]), np.array(['B']), np.array([]))
    results.fundamental[0, :] = [0.0, 1.0, 1.0, 1.0]
    results.voltage[:, :] = [[0.0, 0.4, 0.4, 0.4], [0.0, 0.03, 0.04, 0.05]]
    np.testing.assert_allclose(results.mdl(ResultTypes.HarmonicVoltageTHD).data_c, [[3.0, 4.0, 5.0]])
    np.testing.assert_allclose(results.mdl(ResultTypes.HarmonicVoltageMagnitude).data_c[0, 1:4], [0.4, 0.4, 0.4])
    interharmonic_only: Harmonics3phaseResults = Harmonics3phaseResults(np.array([2.5]), np.array(['B']), np.array([]))
    interharmonic_only.fundamental[0, :] = [0.0, 1.0, 1.0, 1.0]
    interharmonic_only.voltage[0, :] = [0.0, 0.4, 0.4, 0.4]
    assert np.all(np.isnan(interharmonic_only.mdl(ResultTypes.HarmonicVoltageTHD).data_c))


def test_branch_current_angles_and_thd() -> None:
    """Calculate terminal current THD from the matching fundamental currents.

    :return: None.
    """
    results: Harmonics3phaseResults = Harmonics3phaseResults(np.array([5.0, 7.0, 7.5]), np.array(['B']), np.array(['L']))
    results.fundamental_current_from[0, :] = [0.0, 1.0, 2.0, 1.0]
    results.fundamental_current_to[0, :] = [0.0, 2.0, 1.0, 1.0]
    results.current_from[:, :] = [[0.0, 0.03j, 0.04j, 0.0], [0.0, 0.04j, 0.0, 0.05j], [0.0, 1.0, 1.0, 1.0]]
    results.current_to[:, :] = results.current_from
    from_thd: np.ndarray = results.mdl(ResultTypes.HarmonicCurrentFromTHD).data_c
    to_thd: np.ndarray = results.mdl(ResultTypes.HarmonicCurrentToTHD).data_c
    assert np.isnan(from_thd[0, 0])
    np.testing.assert_allclose(from_thd[0, 1:4], [5.0, 2.0, 5.0])
    np.testing.assert_allclose(to_thd[0, 1:4], [2.5, 4.0, 5.0])
    np.testing.assert_allclose(results.mdl(ResultTypes.HarmonicCurrentFromAngle).data_c[0, 1], 90.0)
    np.testing.assert_allclose(results.mdl(ResultTypes.HarmonicCurrentToAngle).data_c[0, 1], 90.0)

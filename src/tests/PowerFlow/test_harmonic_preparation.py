import numpy as np
import pytest
from pathlib import Path

from VeraGrid.Session.session import SimulationSession
from VeraGridEngine.api import save_file
from VeraGridEngine.basic_structures import Logger
from VeraGridEngine.Compilers.circuit_to_data import compile_numerical_circuit_at
from VeraGridEngine.Devices import Bus, CurrentInjection, Generator, HarmonicSpectrum, Line, Load, MultiCircuit, StaticGenerator, Switch
from VeraGridEngine.IO.file_open import FileOpen
from VeraGridEngine.IO.veragrid.zip_interface import load_session_driver_objects
from VeraGridEngine.Simulations.Harmonics3phase.harmonic_worker import (
    prepare_harmonic_study, load_harmonic_sources, solve_harmonic_study)
from VeraGridEngine.Simulations.Harmonics3phase.harmonic_driver import Harmonics3phaseDriver
from VeraGridEngine.Simulations.PowerFlow.power_flow_options import PowerFlowOptions
from VeraGridEngine.enumerations import GeneratorControlMode, ResultTypes, ShuntConnectionType
from tests.ThreePhasePowerFlow.test_3ph_load_grounding import grounding_grid
from tests.ThreePhasePowerFlow.test_3ph_tower_coupling import tower_grid


def test_harmonic_preparation_runs_power_flow_and_collects_device_spectra(tmp_path: Path) -> None:
    """Initialize from the current grid without requiring a supplied power flow.

    :param tmp_path: Directory for the saved study.
    :return: None.
    """
    grid: MultiCircuit = MultiCircuit(Sbase=100.0)
    source: Bus = grid.add_bus(Bus(name='source', Vnom=20.0, is_slack=True))
    target: Bus = grid.add_bus(Bus(name='target', Vnom=20.0))
    grid.add_line(Line(bus_from=source, bus_to=target, r=0.01, x=0.05))
    grid.add_generator(bus=source, api_obj=Generator(vset=1.0))
    spectrum: HarmonicSpectrum = HarmonicSpectrum(entries='7,0.1,0;5,0.2,30')
    grid.add_element(spectrum)
    load: Load = Load(P=3.0, Q=0.3, P1=1.0, P2=1.0, P3=1.0, Q1=0.1, Q2=0.1, Q3=0.1)
    load.harmonic_spectrum = spectrum
    grid.add_load(bus=target, api_obj=load)
    fundamental, numerical, orders = prepare_harmonic_study(grid, PowerFlowOptions(), Logger())
    assert fundamental.converged
    assert abs(fundamental.voltage_A[1]) > 0.9
    assert numerical.nbus == 2
    np.testing.assert_array_equal(orders, [5.0, 7.0])
    injections: np.ndarray = load_harmonic_sources(grid, numerical, fundamental, orders)
    absorbed_a: complex = np.conj((1.0 + 0.1j) / fundamental.voltage_A[1]) / (grid.Sbase / 3.0)
    expected_a: complex = -abs(absorbed_a) * np.exp(5j * np.angle(absorbed_a)) * 0.2 * np.exp(1j * np.pi / 6)
    np.testing.assert_allclose(injections[0, 5], expected_a)
    np.testing.assert_allclose(injections[:, :4], 0.0)
    results = solve_harmonic_study(grid, numerical, fundamental, orders, Logger())
    base_z: np.ndarray = np.linalg.inv(grid.lines[0].ys.values[1:4, 1:4])
    fifth_z: np.ndarray = base_z.real + 5j * base_z.imag
    np.testing.assert_allclose(results.voltage[0, 5:8], fifth_z @ injections[0, 5:8], rtol=1e-9, atol=1e-12)
    np.testing.assert_allclose(results.current_to[0, 1:4], injections[0, 5:8], rtol=1e-9, atol=1e-12)
    driver: Harmonics3phaseDriver = Harmonics3phaseDriver(grid)
    driver.run()
    assert driver.fundamental_results is not None
    np.testing.assert_allclose(driver.results.voltage, results.voltage, equal_nan=True)
    filename: str = str(tmp_path / 'harmonic_results.veragrid')
    save_file(grid, filename, drivers_to_save=[driver.get_save_data()])
    opener: FileOpen = FileOpen(filename)
    restored: MultiCircuit = opener.open()
    assert not opener.logger.has_errors(), str(opener.logger)
    data = load_session_driver_objects(file_name_zip=filename, session_name=driver.name, study_name=driver.tpe.value)
    session: SimulationSession = SimulationSession()
    logger: Logger = session.register_driver_from_disk_data(restored, driver.tpe.value, data)
    assert not logger.has_errors(), str(logger)
    loaded = session.get_driver(driver.tpe)
    np.testing.assert_array_equal(loaded.results.orders, driver.results.orders)
    np.testing.assert_allclose(loaded.results.voltage, driver.results.voltage, equal_nan=True)
    np.testing.assert_allclose(loaded.results.current_to, driver.results.current_to, equal_nan=True)
    np.testing.assert_allclose(loaded.results.fundamental, driver.results.fundamental, equal_nan=True)
    np.testing.assert_allclose(loaded.results.fundamental_current_from, driver.results.fundamental_current_from, equal_nan=True)
    np.testing.assert_allclose(loaded.results.fundamental_current_to, driver.results.fundamental_current_to, equal_nan=True)
    for result_type in (ResultTypes.HarmonicVoltageMagnitude, ResultTypes.HarmonicVoltageAngle,
                        ResultTypes.HarmonicCurrentFromMagnitude, ResultTypes.HarmonicCurrentToMagnitude,
                        ResultTypes.HarmonicVoltageTHD, ResultTypes.HarmonicCurrentFromAngle,
                        ResultTypes.HarmonicCurrentToAngle, ResultTypes.HarmonicCurrentFromTHD,
                        ResultTypes.HarmonicCurrentToTHD):
        np.testing.assert_allclose(loaded.results.mdl(result_type).data_c, driver.results.mdl(result_type).data_c,
                                   equal_nan=True)


def test_delta_spectrum_uses_branch_currents() -> None:
    """A balanced delta traps triplen currents and sends fifth harmonics to the grid.

    :return: None.
    """
    grid: MultiCircuit = MultiCircuit(Sbase=100.0)
    source: Bus = grid.add_bus(Bus(Vnom=20.0, is_slack=True))
    target: Bus = grid.add_bus(Bus(Vnom=20.0))
    grid.add_line(Line(bus_from=source, bus_to=target, r=0.01, x=0.05))
    grid.add_generator(bus=source, api_obj=Generator(vset=1.0))
    spectrum: HarmonicSpectrum = HarmonicSpectrum(entries='3,0.2,0;5,0.1,0')
    grid.add_element(spectrum)
    load: Load = Load(P=3.0, Q=0.3, P1=1.0, P2=1.0, P3=1.0, Q1=0.1, Q2=0.1, Q3=0.1)
    load.conn = ShuntConnectionType.Delta
    load.harmonic_spectrum = spectrum
    grid.add_load(bus=target, api_obj=load)
    fundamental, numerical, orders = prepare_harmonic_study(grid, PowerFlowOptions(), Logger())
    injections: np.ndarray = load_harmonic_sources(grid, numerical, fundamental, orders)
    np.testing.assert_allclose(injections[0, 5:8], 0.0, atol=1e-12)
    np.testing.assert_allclose(np.sum(injections[1, 5:8]), 0.0, atol=1e-12)
    assert np.linalg.norm(injections[1, 5:8]) > 1e-5
    result = solve_harmonic_study(grid, numerical, fundamental, orders, Logger())
    np.testing.assert_allclose(result.current_to[1, 1:4], injections[1, 5:8], atol=1e-12)


def test_neutral_star_spectrum_conserves_current() -> None:
    """Third harmonic currents return through the load neutral.

    :return: None.
    """
    grid: MultiCircuit = MultiCircuit(Sbase=100.0)
    source: Bus = grid.add_bus(Bus(Vnom=20.0, is_slack=True))
    target: Bus = grid.add_bus(Bus(Vnom=20.0))
    grid.add_line(Line(bus_from=source, bus_to=target, r=0.01, x=0.05))
    grid.add_generator(bus=source, api_obj=Generator(vset=1.0))
    spectrum: HarmonicSpectrum = HarmonicSpectrum(entries='3,0.2,0')
    grid.add_element(spectrum)
    load: Load = Load(P=3.0, Q=0.3, P1=1.0, P2=1.0, P3=1.0, Q1=0.1, Q2=0.1, Q3=0.1)
    load.harmonic_spectrum = spectrum
    grid.add_load(bus=target, api_obj=load)
    fundamental, _, orders = prepare_harmonic_study(grid, PowerFlowOptions(), Logger())
    load.conn = ShuntConnectionType.NeutralStar
    numerical = compile_numerical_circuit_at(grid, fill_three_phase=True)
    injections: np.ndarray = load_harmonic_sources(grid, numerical, fundamental, orders)
    np.testing.assert_allclose(np.sum(injections[0, 4:8]), 0.0, atol=1e-12)
    assert abs(injections[0, 4]) > 1e-5
    with pytest.raises(ValueError, match='neutral conductor'):
        solve_harmonic_study(grid, numerical, fundamental, orders, Logger())


def test_four_wire_neutral_harmonics() -> None:
    """Solve a four-wire neutral load and compare against its full impedance matrix.

    :return: None.
    """
    grid, load = grounding_grid()
    load.conn = ShuntConnectionType.NeutralStar
    load.phN = True
    spectrum: HarmonicSpectrum = HarmonicSpectrum(entries='3,0.2,0;5,0.1,0')
    grid.add_element(spectrum)
    load.harmonic_spectrum = spectrum
    fundamental, numerical, orders = prepare_harmonic_study(grid, PowerFlowOptions(), Logger())
    injections: np.ndarray = load_harmonic_sources(grid, numerical, fundamental, orders)
    result = solve_harmonic_study(grid, numerical, fundamental, orders, Logger())
    impedance: np.ndarray = np.linalg.inv(grid.lines[0].ys.values)
    for index, order in enumerate(orders):
        harmonic_impedance: np.ndarray = impedance.real + 1j * order * impedance.imag
        shunt: np.ndarray = numerical.load_data.Y3_star[0:4, :] / (grid.Sbase / 3.0)
        expected: np.ndarray = np.linalg.solve(np.linalg.inv(harmonic_impedance) + shunt, injections[index, 4:8])
        np.testing.assert_allclose(result.voltage[index, 4:8], expected, atol=1e-10, rtol=1e-8)
        np.testing.assert_allclose(result.current_to[index, 0:4], np.linalg.solve(harmonic_impedance, expected),
                                   atol=1e-10, rtol=1e-8)
    assert abs(result.voltage[0, 4]) > 1e-6


def test_current_injection_spectrum_after_load() -> None:
    """Keep NABC slots separate and use the current injection's own spectrum.

    :return: None.
    """
    grid: MultiCircuit = MultiCircuit(Sbase=100.0)
    source: Bus = grid.add_bus(Bus(Vnom=20.0, is_slack=True))
    target: Bus = grid.add_bus(Bus(Vnom=20.0))
    grid.add_line(Line(bus_from=source, bus_to=target, r=0.01, x=0.05))
    grid.add_generator(bus=source, api_obj=Generator(vset=1.0))
    grid.add_load(bus=target, api_obj=Load(P1=1.0, P2=1.0, P3=1.0))
    spectrum: HarmonicSpectrum = HarmonicSpectrum(entries='5,0.2,0')
    grid.add_element(spectrum)
    current: CurrentInjection = CurrentInjection(Ir1=0.5, Ir2=0.5, Ir3=0.5)
    current.harmonic_spectrum = spectrum
    grid.add_current_injection(bus=target, api_obj=current)
    fundamental, numerical, orders = prepare_harmonic_study(grid, PowerFlowOptions(), Logger())
    np.testing.assert_allclose(numerical.load_data.I3_star[5:8], [0.5, 0.5, 0.5])
    np.testing.assert_allclose(numerical.load_data.I3_star[1:4], 0.0)
    injections: np.ndarray = load_harmonic_sources(grid, numerical, fundamental, orders)
    expected: complex = -0.2 * 0.5 / (grid.Sbase / 3.0) * np.exp(5j * np.angle(fundamental.voltage_A[1]))
    np.testing.assert_allclose(injections[0, 5], expected)
    result = solve_harmonic_study(grid, numerical, fundamental, orders, Logger())
    np.testing.assert_allclose(result.current_to[0, 1:4], injections[0, 5:8], atol=1e-12)


def test_static_generator_spectrum_is_referenced_to_export_current() -> None:
    """Initialize even and odd harmonic generator currents from exported power.

    :return: None.
    """
    grid: MultiCircuit = MultiCircuit(Sbase=100.0)
    source: Bus = grid.add_bus(Bus(Vnom=20.0, is_slack=True))
    target: Bus = grid.add_bus(Bus(Vnom=20.0))
    grid.add_line(Line(bus_from=source, bus_to=target, r=0.01, x=0.05))
    grid.add_generator(bus=source, api_obj=Generator(vset=1.0))
    spectrum: HarmonicSpectrum = HarmonicSpectrum(entries='2,0.1,0;5,0.2,0')
    grid.add_element(spectrum)
    generator: StaticGenerator = StaticGenerator(P=3.0, Q=0.3)
    generator.harmonic_spectrum = spectrum
    grid.add_static_generator(bus=target, api_obj=generator)
    fundamental, numerical, orders = prepare_harmonic_study(grid, PowerFlowOptions(), Logger())
    injections: np.ndarray = load_harmonic_sources(grid, numerical, fundamental, orders)
    current_a: complex = np.conj((1.0 + 0.1j) / fundamental.voltage_A[1]) / (grid.Sbase / 3.0)
    for index, order in enumerate(orders):
        multiplier: float = 0.1 if order == 2.0 else 0.2
        np.testing.assert_allclose(injections[index, 5], abs(current_a) * multiplier * np.exp(1j * order * np.angle(current_a)))
    result = solve_harmonic_study(grid, numerical, fundamental, orders, Logger())
    np.testing.assert_allclose(result.current_to[:, 1:4], injections[:, 5:8], atol=1e-12)


def test_synchronous_generator_spectrum_and_passive_admittance() -> None:
    """Combine a fixed-Q generator spectrum with its frequency-dependent impedance.

    :return: None.
    """
    grid: MultiCircuit = MultiCircuit(Sbase=100.0)
    source: Bus = grid.add_bus(Bus(Vnom=20.0, is_slack=True))
    target: Bus = grid.add_bus(Bus(Vnom=20.0))
    grid.add_line(Line(bus_from=source, bus_to=target, r=0.01, x=0.05, r0=0.01, x0=0.05,
                       r2=0.01, x2=0.05))
    grid.add_generator(bus=source, api_obj=Generator(vset=1.0))
    spectrum: HarmonicSpectrum = HarmonicSpectrum(entries='7,0.2,0')
    grid.add_element(spectrum)
    generator: Generator = Generator(P=3.0, Q=0.3, control_mode=GeneratorControlMode.Q,
                                      r0=0.04, x0=0.2, r1=0.01, x1=0.1, r2=0.02, x2=0.12)
    generator.harmonic_spectrum = spectrum
    grid.add_generator(bus=target, api_obj=generator)
    driver: Harmonics3phaseDriver = Harmonics3phaseDriver(grid)
    driver.run()
    voltage: complex = driver.fundamental_results.voltage_A[1]
    fundamental_current: complex = np.conj((3.0 + 0.3j) / (100.0 * voltage))
    harmonic_source: complex = 0.2 * abs(fundamental_current) * np.exp(7j * np.angle(fundamental_current))
    expected: complex = harmonic_source / (1.0 / (0.01 + 0.35j) + 1.0 / (0.01 + 0.7j))
    np.testing.assert_allclose(driver.results.voltage[0, 5], expected, rtol=1e-8, atol=1e-10)


def test_voltage_controlled_generator_spectrum_uses_solved_q() -> None:
    """Initialize a PV generator spectrum from its solved reactive power.

    :return: None.
    """
    grid: MultiCircuit = MultiCircuit(Sbase=100.0)
    source: Bus = grid.add_bus(Bus(Vnom=20.0, is_slack=True))
    target: Bus = grid.add_bus(Bus(Vnom=20.0))
    grid.add_line(Line(bus_from=source, bus_to=target, r=0.01, x=0.05, r0=0.01, x0=0.05,
                       r2=0.01, x2=0.05))
    grid.add_generator(bus=source, api_obj=Generator(vset=1.0))
    spectrum: HarmonicSpectrum = HarmonicSpectrum(entries='7,0.2,0')
    grid.add_element(spectrum)
    generator: Generator = Generator(P=3.0, vset=1.02, control_mode=GeneratorControlMode.V,
                                      r0=0.04, x0=0.2, r1=0.01, x1=0.1, r2=0.02, x2=0.12)
    generator.harmonic_spectrum = spectrum
    grid.add_generator(bus=target, api_obj=generator)
    driver: Harmonics3phaseDriver = Harmonics3phaseDriver(grid)
    driver.run()
    fundamental = driver.fundamental_results
    assert fundamental is not None
    reactive: float = fundamental.gen_q_total[1]
    assert abs(reactive) > 0.01
    np.testing.assert_allclose(reactive, (fundamental.Sbus_A[1] + fundamental.Sbus_B[1] + fundamental.Sbus_C[1]).imag,
                               atol=1e-7)
    current: complex = np.conj(complex(3.0, reactive) / (grid.Sbase * fundamental.voltage_A[1]))
    source_current: complex = 0.2 * abs(current) * np.exp(7j * np.angle(current))
    expected: complex = source_current / (1.0 / (0.01 + 0.35j) + 1.0 / (0.01 + 0.7j))
    np.testing.assert_allclose(driver.results.voltage[0, 5], expected, rtol=1e-8, atol=1e-10)


def test_harmonic_source_behind_ideal_switch() -> None:
    """Preserve source current and voltage when ideal switches merge buses.

    :return: None.
    """
    grid: MultiCircuit = MultiCircuit(Sbase=100.0)
    source: Bus = grid.add_bus(Bus(Vnom=20.0, is_slack=True))
    junction: Bus = grid.add_bus(Bus(Vnom=20.0))
    target: Bus = grid.add_bus(Bus(Vnom=20.0))
    grid.add_line(Line(bus_from=source, bus_to=junction, r=0.01, x=0.05))
    grid.add_switch(Switch(bus_from=junction, bus_to=target))
    grid.add_generator(bus=source, api_obj=Generator(vset=1.0))
    spectrum: HarmonicSpectrum = HarmonicSpectrum(entries='5,0.2,0')
    grid.add_element(spectrum)
    load: Load = Load(P=3.0, Q=0.3)
    load.harmonic_spectrum = spectrum
    grid.add_load(bus=target, api_obj=load)
    driver: Harmonics3phaseDriver = Harmonics3phaseDriver(grid)
    driver.run()
    result = driver.results
    np.testing.assert_allclose(result.voltage[0, 4:8], result.voltage[0, 8:12], equal_nan=True)
    assert abs(result.voltage[0, 5]) > 1e-6
    numerical = compile_numerical_circuit_at(grid, fill_three_phase=True)
    source_current: np.ndarray = load_harmonic_sources(grid, numerical, driver.fundamental_results, result.orders)
    np.testing.assert_allclose(result.current_to[0, 1:4], source_current[0, 9:12], atol=1e-12)
    assert np.all(np.isnan(result.current_from[0, 4:8]))
    assert np.all(np.isnan(result.current_to[0, 4:8]))


def test_harmonic_study_requires_a_spectrum() -> None:
    """An empty spectrum catalogue cannot be reported as zero distortion.

    :return: None.
    """
    grid: MultiCircuit = MultiCircuit()
    source: Bus = grid.add_bus(Bus(Vnom=20.0, is_slack=True))
    target: Bus = grid.add_bus(Bus(Vnom=20.0))
    grid.add_line(Line(bus_from=source, bus_to=target, r=0.01, x=0.05))
    grid.add_generator(bus=source, api_obj=Generator(vset=1.0))
    grid.add_load(bus=target, api_obj=Load(P=1.0))
    with pytest.raises(ValueError, match='No harmonic orders'):
        Harmonics3phaseDriver(grid).run()


@pytest.mark.parametrize('use_switch', [False, True])
def test_isolated_slack_absorbs_harmonic_current(use_switch: bool) -> None:
    """An ideal slack fixes harmonic voltage even after complete topology reduction.

    :param use_switch: Add an ideal switch and place the load behind it.
    :return: None.
    """
    grid: MultiCircuit = MultiCircuit()
    source: Bus = grid.add_bus(Bus(Vnom=20.0, is_slack=True))
    grid.add_generator(bus=source, api_obj=Generator(vset=1.0))
    if use_switch:
        target: Bus = grid.add_bus(Bus(Vnom=20.0))
        grid.add_switch(Switch(bus_from=source, bus_to=target))
    else:
        target = source
    spectrum: HarmonicSpectrum = HarmonicSpectrum(entries='5,0.2,0')
    grid.add_element(spectrum)
    load: Load = Load(P=1.0, Q=0.1)
    load.harmonic_spectrum = spectrum
    grid.add_load(bus=target, api_obj=load)
    driver: Harmonics3phaseDriver = Harmonics3phaseDriver(grid)
    driver.run()
    np.testing.assert_allclose(driver.results.voltage, 0.0)
    if use_switch:
        assert np.all(np.isnan(driver.results.current_from))
    else:
        assert driver.results.current_from.size == 0


def test_disconnected_load_does_not_create_fabricated_current() -> None:
    """A load without a solved fundamental voltage cannot initialize a spectrum.

    :return: None.
    """
    grid: MultiCircuit = MultiCircuit()
    source: Bus = grid.add_bus(Bus(Vnom=20.0, is_slack=True))
    target: Bus = grid.add_bus(Bus(Vnom=20.0))
    grid.add_generator(bus=source, api_obj=Generator(vset=1.0))
    spectrum: HarmonicSpectrum = HarmonicSpectrum(entries='5,0.2,0')
    grid.add_element(spectrum)
    load: Load = Load(P=1.0, Q=0.1)
    load.harmonic_spectrum = spectrum
    grid.add_load(bus=target, api_obj=load)
    with pytest.raises(ValueError, match='no solved fundamental voltage'):
        Harmonics3phaseDriver(grid).run()


@pytest.mark.parametrize('reverse', [False, True])
def test_coupled_tower_harmonics(reverse: bool) -> None:
    """Solve both coupled circuits against a full six-conductor reference.

    :param reverse: Reverse the second line's public orientation.
    :return: None.
    """
    grid: MultiCircuit = tower_grid(reverse)
    spectrum: HarmonicSpectrum = HarmonicSpectrum(entries='5,0.2,0')
    grid.add_element(spectrum)
    grid.loads[0].harmonic_spectrum = spectrum
    fundamental, numerical, orders = prepare_harmonic_study(grid, PowerFlowOptions(), Logger())
    injections: np.ndarray = load_harmonic_sources(grid, numerical, fundamental, orders)
    results = solve_harmonic_study(grid, numerical, fundamental, orders, Logger())
    tower = grid.lines[0].template
    base_z: np.ndarray = tower.z_abc * 35.0
    base_y: np.ndarray = tower.y_abc * 35.0
    zbase: float = 132.0 ** 2 / grid.Sbase
    series: np.ndarray = np.linalg.inv(base_z.real + 5j * base_z.imag) * zbase
    shunt: np.ndarray = (base_y.real + 5j * base_y.imag) * zbase
    source_current: np.ndarray = np.r_[injections[0, 5:8], injections[0, 13:16]]
    expected: np.ndarray = np.linalg.solve(series + shunt / 2.0, source_current)
    actual: np.ndarray = np.r_[results.voltage[0, 5:8], results.voltage[0, 13:16]]
    np.testing.assert_allclose(actual, expected, rtol=1e-8, atol=1e-10)
    assert np.linalg.norm(actual[3:]) > 1e-8

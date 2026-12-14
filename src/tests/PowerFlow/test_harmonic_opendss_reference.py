import numpy as np

from VeraGridEngine.Compilers.circuit_to_data import compile_numerical_circuit_at
from VeraGridEngine.Devices import Bus, Generator, HarmonicSpectrum, Line, Load, MultiCircuit
from VeraGridEngine.Simulations.Harmonics3phase.harmonic_driver import Harmonics3phaseDriver
from VeraGridEngine.Simulations.Harmonics3phase.harmonic_network import (
    solve_harmonic_network, update_line_stamps_at_frequency)
from VeraGridEngine.Simulations.PowerFlow3ph.Formulations.pf_basic_formulation_3ph import compute_ybus


def test_fifth_harmonic_voltage_matches_opendss_direct_solution() -> None:
    """Compare the phase-domain fifth-frequency network against OpenDSS-C 10.0.0.1.

    The reference used a 20 kV line with R1=R0=0.1 ohm, X1=X0=0.5 ohm at
    50 Hz, no shunt, a 1 A positive-sequence source at 250 Hz, and a nearly
    ideal supply. OpenDSS exported 2.502 V at 87.7 degrees on phase A.

    :return: None.
    """
    grid: MultiCircuit = MultiCircuit(Sbase=100.0)
    source: Bus = grid.add_bus(Bus(Vnom=20.0, is_slack=True))
    target: Bus = grid.add_bus(Bus(Vnom=20.0))
    grid.add_line(Line(bus_from=source, bus_to=target, r=0.025, x=0.125, r0=0.025, x0=0.125,
                       r2=0.025, x2=0.125))
    numerical = compile_numerical_circuit_at(grid, fill_three_phase=True)
    update_line_stamps_at_frequency(numerical, 1, 5.0)
    island = numerical.split_into_islands()[0]
    ybus, _, yt, _, mask, lookup, _ = compute_ybus(island)
    current_base_a: float = grid.Sbase * 1000.0 / (np.sqrt(3.0) * 20.0)
    injection: np.ndarray = np.zeros(island.nbus * 4, dtype=complex)
    injection[5:8] = np.exp(2j * np.pi * np.array([0.0, -1.0, 1.0]) / 3.0) / current_base_a
    fixed: np.ndarray = lookup[np.array([1, 2, 3])]
    voltage: np.ndarray = solve_harmonic_network(ybus, injection[mask], fixed, np.zeros(3, dtype=complex))
    load_a: complex = voltage[lookup[5]]
    opendss_voltage_pu: float = 2.502 * np.sqrt(3.0) / 20000.0
    np.testing.assert_allclose(abs(load_a), opendss_voltage_pu, rtol=5e-4)
    np.testing.assert_allclose(np.angle(load_a, deg=True), 87.7, atol=0.1)
    np.testing.assert_allclose((yt @ voltage)[0:3], injection[5:8], atol=1e-12)


def test_load_spectrum_matches_opendss_harmonic_flow() -> None:
    """Match the complete fifth-harmonic load case exported by OpenDSS-C 10.0.0.1.

    The companion harmonic_load_reference.dss file documents the reference setup.
    Its nearly ideal upstream supply and neglected load admittance correspond to
    this circuit's ideal slack and constant-power load harmonic model.

    :return: None.
    """
    grid: MultiCircuit = MultiCircuit(Sbase=100.0)
    grid.fBase = 50.0
    source: Bus = grid.add_bus(Bus(Vnom=20.0, is_slack=True))
    target: Bus = grid.add_bus(Bus(Vnom=20.0))
    grid.add_line(Line(bus_from=source, bus_to=target, r=0.01, x=0.05, r0=0.01, x0=0.05,
                       r2=0.01, x2=0.05))
    grid.add_generator(bus=source, api_obj=Generator(vset=1.0))
    spectrum: HarmonicSpectrum = HarmonicSpectrum(entries='5,0.2,30')
    grid.add_element(spectrum)
    load: Load = Load(P=3.0, Q=0.3)
    load.harmonic_spectrum = spectrum
    grid.add_load(bus=target, api_obj=load)
    driver: Harmonics3phaseDriver = Harmonics3phaseDriver(grid)
    driver.run()
    voltage: complex = driver.results.voltage[0, 5]
    current: complex = driver.results.current_to[0, 1]
    np.testing.assert_allclose(abs(voltage) * 20000.0 / np.sqrt(3.0), 17.4288, rtol=1e-4)
    np.testing.assert_allclose(np.angle(voltage, deg=True), -91.2649, atol=0.01)
    np.testing.assert_allclose(abs(current) * 100000.0 / (np.sqrt(3.0) * 20.0), 17.4148, rtol=1e-4)
    np.testing.assert_allclose(np.angle(current, deg=True), -178.9743, atol=0.01)

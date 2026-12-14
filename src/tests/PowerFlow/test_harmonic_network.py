import numpy as np
import pytest
from scipy.sparse import csc_matrix

from VeraGridEngine.Compilers.circuit_to_data import compile_numerical_circuit_at
from VeraGridEngine.Devices.Branches.line import Line
from VeraGridEngine.Devices.Branches.sequence_line_type import SequenceLineType
from VeraGridEngine.Devices.Branches.series_reactance import SeriesReactance
from VeraGridEngine.Devices.Branches.switch import Switch
from VeraGridEngine.Devices.Branches.transformer import Transformer2W
from VeraGridEngine.Devices.Injections.shunt import Shunt
from VeraGridEngine.Devices.Injections.generator import Generator
from VeraGridEngine.Devices.multi_circuit import MultiCircuit
from VeraGridEngine.Devices.Substation.bus import Bus
from VeraGridEngine.basic_structures import Logger
from VeraGridEngine.Simulations.Harmonics3phase.harmonic_network import (
    add_generator_admittances, line_series_admittance_at_frequency, solve_harmonic_network, update_line_stamps_at_frequency,
    update_series_stamps_at_frequency, update_shunt_stamps_at_frequency, update_transformer_stamps_at_frequency)
from VeraGridEngine.Simulations.PowerFlow3ph.Formulations.pf_basic_formulation_3ph import compute_ybus
from VeraGridEngine.Utils.NumericalMethods.common import fortescue_012_to_abc


def test_generator_harmonic_admittance_uses_sequence_impedances() -> None:
    """Add the frequency-scaled machine sequences at the non-slack bus.

    :return: None.
    """
    grid: MultiCircuit = MultiCircuit()
    source: Bus = grid.add_bus(Bus(Vnom=20.0, is_slack=True))
    target: Bus = grid.add_bus(Bus(Vnom=20.0))
    grid.add_line(Line(bus_from=source, bus_to=target, r=0.01, x=0.05))
    grid.add_generator(bus=source, api_obj=Generator())
    grid.add_generator(bus=target, api_obj=Generator(r0=0.04, x0=0.2, r1=0.01, x1=0.1, r2=0.02, x2=0.12))
    nc = compile_numerical_circuit_at(grid, fill_three_phase=True)
    island = nc.split_into_islands()[0]
    ybus, _, _, _, _, lookup, _ = compute_ybus(island)
    augmented = add_generator_admittances(island, ybus, lookup, 5.0)
    indices: np.ndarray = lookup[np.array([5, 6, 7])]
    expected: np.ndarray = fortescue_012_to_abc(1 / (0.04 + 1j), 1 / (0.01 + 0.5j), 1 / (0.02 + 0.6j))
    np.testing.assert_allclose((augmented - ybus)[indices, :][:, indices].toarray(), expected)


@pytest.mark.parametrize('reactance,expected', [(0.2, 1.0), (-0.2, -0.04)])
def test_series_devices_at_harmonic_frequency(reactance: float, expected: float) -> None:
    """Scale inductive and capacitive reactors and retain open switch poles.

    :param reactance: Fundamental series reactance.
    :param expected: Expected reactance at the fifth harmonic.
    :return: None.
    """
    grid: MultiCircuit = MultiCircuit()
    source: Bus = grid.add_bus(Bus(Vnom=20.0))
    target: Bus = grid.add_bus(Bus(Vnom=20.0))
    grid.add_series_reactance(SeriesReactance(bus_from=source, bus_to=target, r=0.1, x=reactance))
    grid.add_switch(Switch(bus_from=source, bus_to=target, r=0.01, x=0.02, phase_b_closed=False))
    nc = compile_numerical_circuit_at(circuit=grid, fill_three_phase=True)
    update_series_stamps_at_frequency(grid, nc, 5.0)
    np.testing.assert_allclose(nc.passive_branch_data.Yff3[1, 1], 1.0 / (0.1 + 1j * expected))
    np.testing.assert_allclose(nc.passive_branch_data.Yff3[5, 1], 1.0 / (0.01 + 0.1j))
    np.testing.assert_allclose(nc.passive_branch_data.Yff3[6, :], 0.0)


def test_shunt_scaling_follows_element_reactance() -> None:
    """Scale capacitive and inductive shunt stamps without changing conductance.

    :return: None.
    """
    grid: MultiCircuit = MultiCircuit(Sbase=100.0)
    bus: Bus = grid.add_bus(Bus(Vnom=20.0))
    grid.add_shunt(bus=bus, api_obj=Shunt(G=1.0, B=2.0))
    grid.add_shunt(bus=bus, api_obj=Shunt(G=1.0, B=-2.0))
    nc = compile_numerical_circuit_at(circuit=grid, fill_three_phase=True)
    before: np.ndarray = nc.shunt_data.Y3_star.copy()
    update_shunt_stamps_at_frequency(nc, 5.0)
    np.testing.assert_allclose(nc.shunt_data.Y3_star[0:4, :],
                               before[0:4, :].real + 5j * before[0:4, :].imag)
    np.testing.assert_allclose(nc.shunt_data.Y3_star[4:8, :],
                               before[4:8, :].real + 0.2j * before[4:8, :].imag)


def test_compiled_transformer_frequency_stamps() -> None:
    """Scale transformer leakage and magnetization without changing its terminals.

    :return: None.
    """
    grid: MultiCircuit = MultiCircuit(Sbase=100.0)
    source: Bus = grid.add_bus(Bus(Vnom=132.0))
    target: Bus = grid.add_bus(Bus(Vnom=33.0))
    transformer: Transformer2W = Transformer2W(bus_from=source, bus_to=target, r=0.01, x=0.1,
                                                g=0.002, b=-0.01)
    grid.add_transformer2w(transformer)
    nc = compile_numerical_circuit_at(circuit=grid, fill_three_phase=True)
    update_transformer_stamps_at_frequency(grid, nc, 5.0, Logger())
    data = nc.passive_branch_data
    tap_f: float = data.virtual_tap_f[0]
    tap_t: float = data.virtual_tap_t[0]
    ys: complex = 1.0 / (0.01 + 0.5j)
    ysh: complex = 0.002 - 0.002j
    np.testing.assert_allclose(data.Yff3[1, 1], (ys + ysh / 2.0) / tap_f ** 2)
    np.testing.assert_allclose(data.Yft3[1, 1], -ys / (tap_f * tap_t))


def test_compiled_line_frequency_stamps() -> None:
    """Scale a compiled line's phase coupling and virtual taps at the fifth harmonic.

    :return: None.
    """
    grid: MultiCircuit = MultiCircuit(Sbase=100.0)
    source: Bus = grid.add_bus(Bus(Vnom=132.0))
    target: Bus = grid.add_bus(Bus(Vnom=128.04))
    provider: SequenceLineType = SequenceLineType(Vnom=132.0, R=0.6, X=1.1, R0=1.8, X0=3.3,
                                                 B=120.0, B0=60.0, G=2.0, G0=1.0)
    line: Line = grid.add_line(Line(bus_from=source, bus_to=target, length=3.7))
    line.apply_template(provider, grid.Sbase, grid.fBase, decimals_rounding=16)
    nc = compile_numerical_circuit_at(circuit=grid, fill_three_phase=True)
    update_line_stamps_at_frequency(nc, 1, 5.0)
    zero: np.ndarray = np.ones((3, 3), dtype=complex) / 3.0
    positive: np.ndarray = np.eye(3) - zero
    ys: np.ndarray = positive / (2.22 + 5j * 4.07) + zero / (6.66 + 5j * 12.21)
    ysh: np.ndarray = 3.7e-6 * (positive * complex(2.0, 600.0) + zero * complex(1.0, 300.0))
    np.testing.assert_allclose(nc.passive_branch_data.Yff3[1:4, 1:4],
                               (ys + ysh / 2.0) * source.Vnom ** 2 / grid.Sbase, rtol=1e-10)
    np.testing.assert_allclose(nc.passive_branch_data.Yft3[1:4, 1:4],
                               -ys * source.Vnom * target.Vnom / grid.Sbase, rtol=1e-10)


def test_line_frequency_scaling_preserves_mutual_impedance() -> None:
    """Scale the coupled impedance before calculating phase admittances.

    :return: None.
    """
    impedance: np.ndarray = np.array([[0.2 + 0.8j, 0.05 + 0.2j],
                                     [0.05 + 0.2j, 0.3 + 0.9j]])
    base: np.ndarray = np.zeros((3, 3), dtype=complex)
    base[1:, 1:] = np.linalg.inv(impedance)
    result: np.ndarray = line_series_admittance_at_frequency(base, np.array([False, True, True]), 5.0)
    np.testing.assert_allclose(result[1:, 1:], np.linalg.inv(impedance.real + 5j * impedance.imag))
    np.testing.assert_array_equal(result[0, :], np.zeros(3))
    np.testing.assert_allclose(base[1:, 1:], np.linalg.inv(impedance))


def test_harmonic_network_with_source_boundary() -> None:
    """Solve two coupled conductors and preserve the prescribed source voltage.

    :return: None.
    """
    impedance: complex = 0.2 + 0.8j
    admittance: complex = 1.0 / impedance
    ybus: csc_matrix = csc_matrix(np.array([[admittance, -admittance],
                                           [-admittance, admittance]]))
    injections: np.ndarray = np.array([0.0j, 0.1 + 0.05j])
    voltage: np.ndarray = solve_harmonic_network(ybus, injections, np.array([0]), np.array([0.01j]))
    np.testing.assert_allclose(voltage[0], 0.01j)
    np.testing.assert_allclose(voltage[1], 0.01j + impedance * injections[1])


def test_singular_harmonic_network_is_not_silently_regularized() -> None:
    """Reject an unreferenced network rather than returning a fabricated voltage.

    :return: None.
    """
    ybus: csc_matrix = csc_matrix(np.array([[1.0, -1.0], [-1.0, 1.0]], dtype=complex))
    with pytest.raises(RuntimeError):
        solve_harmonic_network(ybus, np.zeros(2, dtype=complex), np.array([], dtype=int),
                               np.array([], dtype=complex))

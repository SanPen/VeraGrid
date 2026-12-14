import numpy as np
import pytest

from VeraGridEngine.Simulations.PowerFlow3ph.Formulations.pf_full_acdc_3ph import (
    converter_positive_sequence_currents, converter_positive_sequence_current_derivative,
    add_converter_phase_currents)


def test_converter_positive_sequence_preserves_total_power_and_shared_vectorization() -> None:
    """Balanced converter currents preserve total power at unbalanced voltages."""
    rotation: np.ndarray = np.exp(-2j * np.pi / 3.0 * np.arange(3))
    voltage: np.ndarray = np.array([[1.03, 0.96, 1.01], [0.98, 1.04, 0.94]]) * rotation
    power: np.ndarray = np.array([0.5 + 0.2j, -0.3 - 0.1j])
    current: np.ndarray = converter_positive_sequence_currents(voltage, power)
    np.testing.assert_allclose(np.sum(voltage * current.conj(), axis=1) / 3.0, power, atol=1e-14)
    np.testing.assert_allclose(current, current[:, :1] * rotation, atol=1e-14)


def test_converter_rejects_zero_positive_sequence_voltage() -> None:
    """Undefined constant-power current must not silently produce infinities."""
    with pytest.raises(ValueError, match="positive-sequence voltage"):
        converter_positive_sequence_currents(np.zeros((1, 3), dtype=complex), np.ones(1, dtype=complex))


def test_converter_current_directional_derivative() -> None:
    """The complete voltage and power derivative matches independent differences."""
    rotation: np.ndarray = np.exp(-2j * np.pi / 3.0 * np.arange(3))
    voltage: np.ndarray = np.array([[1.03, 0.96, 1.01], [0.98, 1.04, 0.94]]) * rotation
    power: np.ndarray = np.array([0.5 + 0.2j, -0.3 - 0.1j])
    dv: np.ndarray = np.array([[0.1 + 0.2j, -0.1j, 0.05], [0.2j, 0.03, -0.04j]])
    ds: np.ndarray = np.array([0.12 - 0.1j, -0.07 + 0.02j])
    step: float = 1e-6
    finite_difference: np.ndarray = (converter_positive_sequence_currents(voltage + step * dv, power + step * ds)
                                     - converter_positive_sequence_currents(voltage - step * dv, power - step * ds)) / (2 * step)
    np.testing.assert_allclose(converter_positive_sequence_current_derivative(voltage, power, dv, ds),
                               finite_difference, rtol=1e-8, atol=1e-10)


def test_converters_on_shared_bus_accumulate_current() -> None:
    """Converters connected to the same bus contribute their combined power."""
    rotation: np.ndarray = np.exp(-2j * np.pi / 3.0 * np.arange(3))
    currents: np.ndarray = np.zeros(3, dtype=complex)
    lookup: np.ndarray = np.array([-1, 0, 1, 2])
    powers: np.ndarray = np.array([0.3 + 0.1j, -0.1 + 0.05j])
    add_converter_phase_currents(currents, lookup, np.array([0, 0]), rotation, powers)
    np.testing.assert_allclose(currents, np.conj(powers.sum()) * rotation, atol=1e-14)

"""Independent checks of the reciprocal phase-domain ULM terminal equivalent."""

import numpy as np

from VeraGridEngine.Simulations.EMT.ULM_Sim.ulm_model_data import UlmModelData, UlmPoleResidueGroup
from VeraGridEngine.Simulations.EMT.ULM_Sim.ulm_runtime import UlmHistoryRuntime


def _make_model(step_s: float) -> UlmModelData:
    """Use noncommuting matrices and a propagation delay inside the first step.

    :param step_s: Discrete step in seconds.
    :return: Model with two phases and one pole in each filter.
    """
    characteristic: UlmPoleResidueGroup = UlmPoleResidueGroup(
        np.array([-2.0]), np.array([[[0.8, 0.1], [0.2, 0.4]]]), 0.0)
    propagation: UlmPoleResidueGroup = UlmPoleResidueGroup(
        np.array([-1.0]), np.array([[[0.08, 0.02], [0.13, 0.12]]]), 0.5 * step_s)
    return UlmModelData(('C', 'A'), (characteristic,), np.array([[1.0, 0.3], [0.05, 0.7]]), (propagation,))


def _filter_factor(group: UlmPoleResidueGroup, step_s: float, omega: float | None) -> complex:
    """Integrate the interpolated input for an independent scalar reference.

    :param group: One-pole group with either zero or half-step delay.
    :param step_s: Discrete step in seconds.
    :param omega: Angular frequency, or None for the first sample after zero history.
    :return: Factor multiplying the group's residue matrix.
    """
    nodes: np.ndarray
    weights: np.ndarray
    nodes, weights = np.polynomial.legendre.leggauss(16)
    pole: complex = complex(group.poles_s[0])
    knot: float = -step_s + group.delay_s
    integral: complex = 0j
    for left, right in ((-step_s, knot), (knot, 0.0)):
        tau: np.ndarray = 0.5 * (right + left + (right - left) * nodes)
        position: np.ndarray = (tau - group.delay_s) / step_s
        if omega is None:
            samples: np.ndarray = np.maximum(1.0 + position, 0.0)
        else:
            lower: np.ndarray = np.floor(position)
            mix: np.ndarray = position - lower
            samples = (1.0 - mix) * np.exp(1j * omega * step_s * lower) + mix * np.exp(1j * omega * step_s * (lower + 1.0))
        integral += complex(0.5 * (right - left) * (weights @ (np.exp(-tau * pole) * samples)))
    if omega is None:
        return integral
    else:
        return integral / -np.expm1((pole - 1j * omega) * step_s)


def _terminal_admittance(model: UlmModelData, step_s: float, omega: float | None) -> np.ndarray:
    """Solve the independent inward-current terminal equations, then symmetrize.

    :param model: Continuous two-phase benchmark input.
    :param step_s: Discrete step in seconds.
    :param omega: Angular frequency, or None for the first zero-history stamp.
    :return: Reciprocal terminal admittance in from/to order.
    """
    characteristic: UlmPoleResidueGroup = model.characteristic_groups[0]
    propagation: UlmPoleResidueGroup = model.propagation_groups[0]
    yc: np.ndarray = model.characteristic_direct_s + _filter_factor(characteristic, step_s, omega) * characteristic.residues[0]
    h: np.ndarray = _filter_factor(propagation, step_s, omega) * propagation.residues[0]
    identity: np.ndarray = np.eye(h.shape[0])
    matrix: np.ndarray = np.linalg.solve(np.block([[identity, h], [h, identity]]),
                                        np.block([[yc, -h @ yc], [-h @ yc, yc]]))
    return 0.5 * (matrix + matrix.T)


def test_ulm_runtime_reciprocal_stamp_includes_short_delay() -> None:
    """The instantaneous stamp matches the coupled reference at zero prehistory.

    :return: None.
    """
    step_s: float = 0.25
    model: UlmModelData = _make_model(step_s)
    runtime: UlmHistoryRuntime = UlmHistoryRuntime(model, step_s)
    expected: np.ndarray = _terminal_admittance(model, step_s, omega=None)
    np.testing.assert_array_equal(runtime.history_current(), np.zeros(4))
    np.testing.assert_allclose(runtime.instantaneous_admittance, expected.real, rtol=2e-14, atol=1e-15)
    np.testing.assert_array_equal(runtime.instantaneous_admittance, runtime.instantaneous_admittance.T)
    assert np.linalg.norm(runtime.instantaneous_admittance[:2, 2:]) > 1e-4
    runtime.accept(np.array([1.0, 0.3, -0.5, 0.8]))
    first_history: np.ndarray = runtime.history_current()
    assert np.linalg.norm(first_history) > 1e-4
    np.testing.assert_array_equal(runtime.history_current(), first_history)


def test_ulm_runtime_initializes_reciprocal_periodic_currents() -> None:
    """Initialize both terminal orientations on the independent discrete orbit.

    :return: None.
    """
    step_s: float = 0.25
    omega: float = 1.7
    model: UlmModelData = _make_model(step_s)
    runtime: UlmHistoryRuntime = UlmHistoryRuntime(model, step_s)
    phasor: np.ndarray = np.array([1.0 + 0.3j, 0.3 - 0.7j, -0.5 + 0.6j, 0.8 + 0.2j])
    expected: np.ndarray = _terminal_admittance(model, step_s, omega) @ phasor
    initial_history: np.ndarray = runtime.initialize_periodic(phasor, omega)
    initial_current: np.ndarray = runtime.instantaneous_admittance @ phasor.real + initial_history
    np.testing.assert_allclose(initial_current, expected.real, rtol=3e-14, atol=2e-15)
    assert np.linalg.norm(initial_history - runtime.history_current()) > 1e-4
    for index in range(1, 10):
        rotation: complex = complex(np.exp(1j * omega * step_s * index))
        voltages: np.ndarray = (rotation * phasor).real
        actual: np.ndarray = runtime.instantaneous_admittance @ voltages + runtime.history_current()
        np.testing.assert_allclose(actual, (rotation * expected).real, rtol=3e-14, atol=2e-15)
        runtime.accept(voltages)

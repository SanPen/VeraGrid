"""Verify accepted-state and periodic initialization of a ULM matrix filter."""

import numpy as np
import pytest

from VeraGridEngine.Simulations.EMT.ULM_Sim.ulm_filter_history import UlmFilterHistory
from VeraGridEngine.Simulations.EMT.ULM_Sim.ulm_model_data import UlmPoleResidueGroup


@pytest.mark.parametrize('delay_s', (0.0, 0.125, 0.5))
def test_ulm_filter_changes_history_only_after_accept(delay_s: float) -> None:
    """Only accepted samples enter later steps, including within-step deferred taps.

    :param delay_s: Delay in seconds, spanning zero, fractional and whole steps.
    :return: None.
    """
    step_s: float = 0.25
    matrix: np.ndarray = np.array([[0.5, 0.1], [0.2, 0.3]])
    group: UlmPoleResidueGroup = UlmPoleResidueGroup(np.array([-2.0]), matrix[None, :, :], delay_s)
    history: UlmFilterHistory = UlmFilterHistory((group,), np.zeros_like(matrix), step_s, transpose=False)
    drive: np.ndarray = np.array([3.0, -1.0])
    decay: float = float(np.exp(-2.0 * step_s))
    area: float = (1.0 - decay) / 2.0
    ending_weight: float = (1.0 - area / step_s) / 2.0
    for index in range(1, 6):
        free: np.ndarray = history.history_output()
        trial: np.ndarray = free + history.instantaneous @ drive
        np.testing.assert_array_equal(history.history_output(), free)
        # A step from zero to a held value gives a delayed linear ramp. Its
        # continuous analytic integral also describes the discrete interpolant.
        elapsed: float = index * step_s - delay_s
        if elapsed <= 0.0:
            gain: float = 0.0
        elif elapsed < step_s:
            gain = (elapsed + np.expm1(-2.0 * elapsed) / 2.0) / (2.0 * step_s)
        else:
            gain = 0.5 + (ending_weight - 0.5) * np.exp(-2.0 * (elapsed - step_s))
        np.testing.assert_allclose(trial, gain * (matrix @ drive), rtol=2e-14, atol=1e-15)
        history.accept(drive)


def test_ulm_filter_starts_on_discrete_periodic_orbit() -> None:
    """A transposed complex-pole filter reproduces its real harmonic orbit.

    :return: None.
    """
    step_s: float = 0.25
    delay_s: float = 0.375
    omega: float = 1.7
    poles: np.ndarray = np.array([-1.0 + 2.0j, -1.0 - 2.0j])
    matrix: np.ndarray = np.array([[0.5 + 0.25j, 0.1], [0.2j, 0.3]])
    residues: np.ndarray = np.array([matrix, matrix.conj()])
    direct: np.ndarray = np.array([[1.0, 0.2], [0.3, 0.8]])
    group: UlmPoleResidueGroup = UlmPoleResidueGroup(poles, residues, delay_s)
    history: UlmFilterHistory = UlmFilterHistory((group,), direct, step_s, transpose=True)
    phasor: np.ndarray = np.array([1.0 + 0.3j, 0.3 - 0.7j])
    history.initialize_periodic(phasor, omega)
    nodes: np.ndarray
    weights: np.ndarray
    nodes, weights = np.polynomial.legendre.leggauss(16)
    numerator: np.ndarray = np.zeros_like(poles)
    for left, right in ((0.0, step_s / 2.0), (step_s / 2.0, step_s)):
        tau: np.ndarray = 0.5 * (right + left + (right - left) * nodes)
        steps: np.ndarray = (-step_s - delay_s + tau) / step_s
        lower: np.ndarray = np.floor(steps)
        frac: np.ndarray = steps - lower
        interpolated: np.ndarray = np.exp(1j * omega * step_s * lower) * (1.0 - frac + frac * np.exp(1j * omega * step_s))
        exponential: np.ndarray = np.exp((step_s - tau[:, None]) * poles)
        numerator += 0.5 * (right - left) * ((weights * interpolated) @ exponential)
    gain: np.ndarray = numerator / -np.expm1((poles - 1j * omega) * step_s)
    response: np.ndarray = direct.T + np.einsum('p,pij->ji', gain, residues)
    for index in range(1, 8):
        rotation: complex = complex(np.exp(1j * omega * step_s * index))
        drive: np.ndarray = (rotation * phasor).real
        actual: np.ndarray = history.history_output() + history.instantaneous @ drive
        np.testing.assert_allclose(actual, (rotation * (response @ phasor)).real, rtol=4e-14, atol=2e-15)
        history.accept(drive)

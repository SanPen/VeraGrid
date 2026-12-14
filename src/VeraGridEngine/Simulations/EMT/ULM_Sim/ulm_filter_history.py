"""Private accepted history for a discrete ULM matrix filter."""

import math

import numpy as np

from VeraGridEngine.Simulations.EMT.ULM_Sim.ulm_discretization import UlmDelayedPoleStep, build_ulm_delayed_pole_step
from VeraGridEngine.Simulations.EMT.ULM_Sim.ulm_model_data import UlmPoleResidueGroup


class UlmFilterHistory:
    """Keep trial output affine in the next sample without changing accepted state."""

    __slots__ = ('_poles', '_residues', '_steps', '_states', '_samples', '_cursor', '_step_s', '_instantaneous')

    def __init__(self, groups: tuple[UlmPoleResidueGroup, ...], direct: np.ndarray,
                 time_step_s: float, transpose: bool) -> None:
        """Prepare private states and a shared input ring with zero prehistory.

        :param groups: Validated pole/residue groups in the model's phase order.
        :param direct: Validated real feedthrough, including zero for propagation.
        :param time_step_s: Positive, finite simulation step in seconds.
        :param transpose: Transpose all phase matrices without conjugating poles.
        :return: None.
        """
        if not math.isfinite(time_step_s) or time_step_s <= 0.0:
            raise ValueError('ULM history requires a positive finite simulation step')
        else:
            pass
        self._step_s: float = time_step_s
        self._poles: tuple[np.ndarray, ...] = tuple(group.poles_s for group in groups)
        if transpose:
            self._residues: tuple[np.ndarray, ...] = tuple(group.residues.transpose(0, 2, 1) for group in groups)
            instantaneous: np.ndarray = direct.T.copy()
        else:
            self._residues = tuple(group.residues for group in groups)
            instantaneous = direct.copy()
        self._steps: tuple[UlmDelayedPoleStep, ...] = tuple(
            build_ulm_delayed_pole_step(poles, time_step_s, group.delay_s) for poles, group in zip(self._poles, groups)
        )
        width: int = direct.shape[0]
        self._states: tuple[np.ndarray, ...] = tuple(np.zeros((poles.size, width), dtype=np.complex128)
                                                   for poles in self._poles)
        # A step at n uses the accepted samples n-d through n-d-2, excluding
        # the trial input at n when d is zero. Keep even the oldest possible tap.
        max_delay: int = max((step.delay_steps for step in self._steps), default=0)
        self._samples: np.ndarray = np.zeros((max_delay + 2, width), dtype=float)
        self._cursor: int = 0
        for step, residues in zip(self._steps, self._residues):
            if step.delay_steps == 0:
                instantaneous += np.einsum('p,pij->ij', step.input_weights[0], residues).real
            else:
                pass
        instantaneous.flags.writeable = False
        self._instantaneous: np.ndarray = instantaneous

    @property
    def instantaneous(self) -> np.ndarray:
        """Return the read-only matrix multiplying the next input sample."""
        return self._instantaneous.view()

    def _next_group_state(self, step: UlmDelayedPoleStep, state: np.ndarray, sample: np.ndarray | None) -> np.ndarray:
        """Evaluate one state update without changing the state or ring.

        :param step: Prepared coefficients for this pole group.
        :param state: Its accepted pole states, one input vector per pole.
        :param sample: Trial input, or None to omit the instantaneous contribution.
        :return: The candidate state for each pole.
        """
        next_state: np.ndarray = step.pole_multipliers[:, None] * state
        for tap in range(step.input_weights.shape[0]):
            offset: int = step.delay_steps + tap
            if offset == 0:
                if sample is not None:
                    next_state += step.input_weights[tap, :, None] * sample
                else:
                    pass
            else:
                next_state += step.input_weights[tap, :, None] * self._samples[(self._cursor + 1 - offset) % len(self._samples)]
        return next_state

    def history_output(self) -> np.ndarray:
        """Return the next output due only to previously accepted inputs."""
        output: np.ndarray = np.zeros(self._samples.shape[1], dtype=float)
        for step, state, residues in zip(self._steps, self._states, self._residues):
            next_state: np.ndarray = self._next_group_state(step, state, sample=None)
            output += np.einsum('pij,pj->i', residues, next_state).real
        return output

    def accept(self, sample: np.ndarray) -> None:
        """Advance each pole state and the input ring by one accepted step.

        :param sample: Real input in model phase order at the accepted boundary.
        :return: None.
        """
        # Each group reads the old ring. Write the new sample only after all
        # groups finish so that the last delayed tap cannot be overwritten.
        for step, state in zip(self._steps, self._states):
            state[:] = self._next_group_state(step, state, sample)
        self._cursor = (self._cursor + 1) % len(self._samples)
        self._samples[self._cursor] = sample

    def _harmonic_gain(self, poles: np.ndarray, step: UlmDelayedPoleStep, angle: float) -> np.ndarray:
        """Evaluate a pole bank on a signed discrete harmonic.

        :param poles: Continuous poles corresponding to the prepared step.
        :param step: Prepared delayed-pole coefficients.
        :param angle: Signed phase advance in radians per step.
        :return: Complex gain per pole, before applying matrix residues.
        """
        taps: np.ndarray = step.delay_steps + np.arange(step.input_weights.shape[0])
        rotation: np.ndarray = np.exp(-1j * angle * taps)
        return (rotation @ step.input_weights) / -np.expm1(poles * self._step_s - 1j * angle)

    def frequency_response(self, omega_rad_s: float) -> np.ndarray:
        """Evaluate the complete discrete filter for periodic initialization.

        :param omega_rad_s: Angular frequency in radians per second.
        :return: Complex response including the direct term exactly once.
        """
        response: np.ndarray = self._instantaneous.astype(complex)
        angle: float = omega_rad_s * self._step_s
        for poles, step, residues in zip(self._poles, self._steps, self._residues):
            gain: np.ndarray = self._harmonic_gain(poles, step, angle)
            # The instantaneous matrix already includes tap zero for short delays.
            if step.delay_steps == 0:
                gain -= step.input_weights[0]
            else:
                pass
            response += np.einsum('p,pij->ij', gain, residues)
        return response

    def initialize_periodic(self, phasor: np.ndarray, omega_rad_s: float) -> None:
        """Set accepted state at t=0 for the real discrete harmonic input.

        :param phasor: Complex input amplitude at t=0 in model phase order.
        :param omega_rad_s: Fundamental angular frequency in radians per second.
        :return: None.
        """
        angle: float = omega_rad_s * self._step_s
        self._cursor = 0
        # A ring row k represents offset k - ring_size except row zero, the
        # accepted boundary itself. Seed with the same samples the taps read.
        offsets: np.ndarray = np.arange(1 - len(self._samples), 1)
        self._samples[offsets] = (np.exp(1j * angle * offsets[:, None]) * phasor).real
        for poles, step, state in zip(self._poles, self._steps, self._states):
            # Complex poles do not admit a per-state real-part shortcut. Seed
            # both signed harmonics and take the real output after residue summation.
            positive: np.ndarray = self._harmonic_gain(poles, step, angle)
            negative: np.ndarray = self._harmonic_gain(poles, step, -angle)
            state[:] = 0.5 * (positive[:, None] * phasor + negative[:, None] * phasor.conj())

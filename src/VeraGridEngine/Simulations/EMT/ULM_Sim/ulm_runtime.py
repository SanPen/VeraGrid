"""Reciprocal phase-domain ULM Norton equivalent with accepted-step state."""

import numpy as np

from VeraGridEngine.Simulations.EMT.ULM_Sim.ulm_filter_history import UlmFilterHistory
from VeraGridEngine.Simulations.EMT.ULM_Sim.ulm_model_data import UlmModelData


class _UlmReciprocalMode:
    """One terminal parity block: average its forward and transpose realizations."""

    __slots__ = ('_sign', '_identity', '_yc', '_h', '_yc_t', '_h_t', '_solve', 'instantaneous')

    def __init__(self, model: UlmModelData, time_step_s: float, sign: int) -> None:
        """Prepare two independent state paths and their fixed algebraic coupling.

        :param model: Continuous ULM coefficients in terminal phase order.
        :param time_step_s: Fixed integration step in seconds.
        :param sign: +1 for even terminal excitation, -1 for odd.
        :return: None.
        """
        self._sign: int = sign
        direct: np.ndarray = model.characteristic_direct_s
        zero: np.ndarray = np.zeros_like(direct)
        self._identity: np.ndarray = np.eye(direct.shape[0])
        self._yc: UlmFilterHistory = UlmFilterHistory(model.characteristic_groups, direct, time_step_s, transpose=False)
        self._h: UlmFilterHistory = UlmFilterHistory(model.propagation_groups, zero, time_step_s, transpose=False)
        self._yc_t: UlmFilterHistory = UlmFilterHistory(model.characteristic_groups, direct, time_step_s, transpose=True)
        self._h_t: UlmFilterHistory = UlmFilterHistory(model.propagation_groups, zero, time_step_s, transpose=True)
        # Short delays can contribute at tap zero. Solve the fixed phase-size
        # system at preparation, then use its map during accepted steps.
        self._solve: np.ndarray = np.linalg.solve(self._identity + sign * self._h.instantaneous, self._identity)
        forward: np.ndarray = (2.0 * self._solve - self._identity) @ self._yc.instantaneous
        self.instantaneous: np.ndarray = 0.5 * (forward + forward.T)

    def evaluate(self, voltage: np.ndarray, accept_sample: bool) -> np.ndarray:
        """Evaluate this parity current, optionally accepting the input and updating states.

        :param voltage: Real parity voltage in model phase order.
        :param accept_sample: Whether the step has been accepted by the caller.
        :return: Reciprocal parity current in the same phase order.
        """
        characteristic: np.ndarray = self._yc.instantaneous @ voltage + self._yc.history_output()
        forward_wave: np.ndarray = self._solve @ (characteristic - self._sign * self._h.history_output())
        forward: np.ndarray = 2.0 * forward_wave - characteristic
        # Transposing the forward transfer reverses the order of its factors.
        # The transposed characteristic filter is thus driven AFTER the solve.
        transpose_wave: np.ndarray = self._solve.T @ (voltage - self._sign * self._h_t.history_output())
        transpose_input: np.ndarray = 2.0 * transpose_wave - voltage
        transpose: np.ndarray = self._yc_t.instantaneous @ transpose_input + self._yc_t.history_output()
        if accept_sample:
            self._yc.accept(voltage)
            self._h.accept(forward_wave)
            self._h_t.accept(transpose_wave)
            self._yc_t.accept(transpose_input)
        else:
            pass
        return 0.5 * (forward + transpose)

    def initialize_periodic(self, phasor: np.ndarray, omega_rad_s: float) -> np.ndarray:
        """Seed each internal input on the discrete periodic orbit.

        :param phasor: Parity voltage amplitude at the accepted boundary.
        :param omega_rad_s: Fundamental angular frequency in radians per second.
        :return: Reciprocal parity current at the accepted boundary, in amperes.
        """
        admittance: np.ndarray = self._yc.frequency_response(omega_rad_s)
        characteristic: np.ndarray = admittance @ phasor
        coupled: np.ndarray = self._identity + self._sign * self._h.frequency_response(omega_rad_s)
        forward_wave: np.ndarray = np.linalg.solve(coupled, characteristic)
        transpose_wave: np.ndarray = np.linalg.solve(coupled.T, phasor)
        self._yc.initialize_periodic(phasor, omega_rad_s)
        self._h.initialize_periodic(forward_wave, omega_rad_s)
        self._h_t.initialize_periodic(transpose_wave, omega_rad_s)
        transpose_input: np.ndarray = 2.0 * transpose_wave - phasor
        self._yc_t.initialize_periodic(transpose_input, omega_rad_s)
        forward: np.ndarray = 2.0 * forward_wave - characteristic
        transpose: np.ndarray = admittance.T @ transpose_input
        return 0.5 * (forward + transpose).real


class UlmHistoryRuntime:
    """Norton companion for one line, with inward currents at both terminals.

    Terminal vectors contain all from-end phases followed by all to-end phases.
    The simulation owns this state; the input model remains continuous and fixed.
    """

    __slots__ = ('_width', '_even', '_odd', '_zero', '_instantaneous_admittance')

    def __init__(self, model: UlmModelData, time_step_s: float) -> None:
        """Prepare a fixed-step companion with zero prehistory.

        :param model: Continuous ULM coefficients in model phase order.
        :param time_step_s: Simulation step in seconds.
        :return: None.
        """
        self._width: int = len(model.phase_labels)
        self._even: _UlmReciprocalMode = _UlmReciprocalMode(model, time_step_s, sign=1)
        self._odd: _UlmReciprocalMode = _UlmReciprocalMode(model, time_step_s, sign=-1)
        self._zero: np.ndarray = np.zeros(self._width, dtype=float)
        self_term: np.ndarray = 0.5 * (self._even.instantaneous + self._odd.instantaneous)
        mutual_term: np.ndarray = 0.5 * (self._even.instantaneous - self._odd.instantaneous)
        self._instantaneous_admittance: np.ndarray = np.block([[self_term, mutual_term], [mutual_term, self_term]])
        self._instantaneous_admittance.flags.writeable = False

    @property
    def instantaneous_admittance(self) -> np.ndarray:
        """Return the read-only, real terminal Norton stamp in siemens."""
        return self._instantaneous_admittance.view()

    def history_current(self) -> np.ndarray:
        """Return the inward Norton history currents at the next trial boundary."""
        even: np.ndarray = self._even.evaluate(self._zero, accept_sample=False)
        odd: np.ndarray = self._odd.evaluate(self._zero, accept_sample=False)
        return np.concatenate((even + odd, even - odd))

    def accept(self, voltage: np.ndarray) -> None:
        """Update private histories using the accepted terminal voltages.

        :param voltage: Real terminal voltage vector in from/to phase order.
        :return: None.
        """
        if voltage.shape != (2 * self._width,) or np.iscomplexobj(voltage) or not np.all(np.isfinite(voltage)):
            raise ValueError('ULM requires a finite real voltage for each terminal phase')
        else:
            pass
        from_voltage: np.ndarray = voltage[:self._width]
        to_voltage: np.ndarray = voltage[self._width:]
        self._even.evaluate(0.5 * (from_voltage + to_voltage), accept_sample=True)
        self._odd.evaluate(0.5 * (from_voltage - to_voltage), accept_sample=True)

    def initialize_periodic(self, phasor: np.ndarray, omega_rad_s: float) -> np.ndarray:
        """Replace the accepted state with the discrete steady-state orbit at t=0.

        :param phasor: Terminal voltage amplitude in from/to phase order.
        :param omega_rad_s: Fundamental angular frequency in radians per second.
        :return: Inward Norton history currents at t=0 in amperes, not the next trial.
        """
        if phasor.shape != (2 * self._width,) or not np.all(np.isfinite(phasor)) or not np.isfinite(omega_rad_s):
            raise ValueError('ULM requires finite terminal phasors and angular frequency')
        else:
            pass
        from_phasor: np.ndarray = phasor[:self._width]
        to_phasor: np.ndarray = phasor[self._width:]
        even: np.ndarray = self._even.initialize_periodic(0.5 * (from_phasor + to_phasor), omega_rad_s)
        odd: np.ndarray = self._odd.initialize_periodic(0.5 * (from_phasor - to_phasor), omega_rad_s)
        # The initialized states are already at t=0. Subtract the stamp from
        # the harmonic current here rather than advancing them to read history.
        initial_current: np.ndarray = np.concatenate((even + odd, even - odd))
        return initial_current - self._instantaneous_admittance @ phasor.real

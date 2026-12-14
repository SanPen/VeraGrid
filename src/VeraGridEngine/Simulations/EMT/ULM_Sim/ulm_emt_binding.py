"""Bind one SI ULM companion to the problem's per-unit EMT boundary."""

import math
from collections.abc import Mapping

import numpy as np

from VeraGridEngine.Simulations.EMT.ULM_Sim.ulm_model_data import UlmModelData
from VeraGridEngine.Simulations.EMT.ULM_Sim.ulm_runtime import UlmHistoryRuntime
from VeraGridEngine.Utils.Symbolic.symbolic import Var


class UlmEmtBinding:
    """Keep the line's fixed-step state and parameter indices inside its EMT problem."""

    __slots__ = ('voltage_vars', 'history_vars', 'stamp_pu', '_runtime', '_voltage_base', '_inverse_current_base',
                 '_initial_phasor', '_omega', '_step_s', '_accepted_steps', '_boundary_current',
                 '_voltage_indices', '_history_indices')

    def __init__(self, model: UlmModelData, step_s: float, voltage_vars: tuple[Var, ...],
                 history_vars: list[Var], voltage_base: np.ndarray, inverse_current_base: np.ndarray,
                 rms_voltage_pu: np.ndarray, omega_rad_s: float) -> None:
        """Prepare the SI companion with both ends in model phase order.

        :param model: Continuous fit, with admittance in siemens.
        :param step_s: Effective step required by the fixed-step companion.
        :param voltage_vars: From and to bus voltage variables.
        :param history_vars: Retained Norton current parameters in the same order.
        :param voltage_base: Phase voltage bases in volts.
        :param inverse_current_base: Reciprocals of each terminal current base, in inverse amperes.
        :param rms_voltage_pu: Initial RMS sine voltage phasors in per unit.
        :param omega_rad_s: Initial fundamental angular frequency.
        :return: None.
        """
        self.voltage_vars: tuple[Var, ...] = voltage_vars
        self.history_vars: list[Var] = history_vars
        self._runtime: UlmHistoryRuntime = UlmHistoryRuntime(model, step_s)
        self._voltage_base: np.ndarray = voltage_base
        self._inverse_current_base: np.ndarray = inverse_current_base
        self._initial_phasor: np.ndarray = -1j * np.sqrt(2.0) * rms_voltage_pu * voltage_base
        self._omega: float = omega_rad_s
        self._step_s: float = step_s
        self._accepted_steps: int = 0
        self._boundary_current: np.ndarray = np.zeros(len(voltage_vars), dtype=float)
        self._voltage_indices: np.ndarray = np.empty(len(voltage_vars), dtype=np.intp)
        self._history_indices: np.ndarray = np.empty(len(history_vars), dtype=np.intp)
        self.stamp_pu: np.ndarray = inverse_current_base[:, None] * self._runtime.instantaneous_admittance * voltage_base

    def setup_indices(self, uid2idx_vars: Mapping[int, int], uid2idx_event_params: Mapping[int, int]) -> None:
        """Resolve indices after the problem has registered and partitioned all variables.

        :param uid2idx_vars: Final solver indices of state variables by UID.
        :param uid2idx_event_params: Final indices of retained runtime parameters by UID.
        :return: None.
        """
        for index, variable in enumerate(self.voltage_vars):
            self._voltage_indices[index] = uid2idx_vars[variable.uid]
        for index, variable in enumerate(self.history_vars):
            self._history_indices[index] = uid2idx_event_params[variable.uid]

    def reset(self) -> np.ndarray:
        """Return to the original t=0 orbit, or to zero if no phasors were given.

        :return: Inward Norton source at t=0, in per unit.
        """
        self._accepted_steps = 0
        self._boundary_current[:] = self._inverse_current_base * self._runtime.initialize_periodic(self._initial_phasor, self._omega)
        return self._boundary_current

    def publish(self, time_s: float, params: np.ndarray) -> None:
        """Publish the current for a trial without advancing the accepted state.

        :param time_s: Current accepted boundary or next nominal boundary time.
        :param params: Full runtime parameter vector of the solver.
        :return: None.
        """
        accepted_time: float = self._accepted_steps * self._step_s
        if math.isclose(time_s, accepted_time, rel_tol=1e-12, abs_tol=1e-8 * self._step_s):
            # Startup and a repeated evaluation of the accepted boundary use
            # the history which belonged to that boundary, not the next one.
            params[self._history_indices] = self._boundary_current
        elif math.isclose(time_s, accepted_time + self._step_s, rel_tol=1e-12, abs_tol=1e-8 * self._step_s):
            params[self._history_indices] = self._inverse_current_base * self._runtime.history_current()
        else:
            raise ValueError('ULM requires fixed EMT steps; the trial boundary is off the ULM time grid')

    def accept(self, time_s: float, state: np.ndarray, params: np.ndarray) -> None:
        """Advance exactly once for a converged new boundary.

        :param time_s: Converged boundary time.
        :param state: Accepted state vector of the solver.
        :param params: Full runtime parameter vector of the solver.
        :return: None.
        """
        self.publish(time_s, params)
        if math.isclose(time_s, self._accepted_steps * self._step_s, rel_tol=1e-12, abs_tol=1e-8 * self._step_s):
            # Right-limit evaluations at an already accepted boundary cannot
            # create another history sample with the same time.
            pass
        else:
            self._runtime.accept(self._voltage_base * state[self._voltage_indices])
            self._boundary_current[:] = params[self._history_indices]
            self._accepted_steps += 1

# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from VeraGridEngine.Simulations.Rms.problems.rms_problem_template import RmsProblemTemplate
from VeraGridEngine.basic_structures import Vec


class FmuStepCoordinator:
    """
    Drive the FMI devices of an RMS problem through the steps of a fixed-step solver.

    Model Exchange (ME) devices are advanced before the network is solved and refreshed at every Newton
    candidate; a state event inside the step makes the solver retry a shortened step. Co-Simulation (CS)
    devices advance once per step, only when no ME state event retry follows, because a CS device cannot
    repeat a step it has already taken. A problem without adapters makes every call a no-op.
    """

    __slots__ = ("_problem", "_has_me", "_has_cs", "_co_simulation_advanced")

    def __init__(self, problem: RmsProblemTemplate) -> None:
        """
        Detect the FMI devices of the problem.

        :param problem: RMS problem owning the FMI adapters.
        :return: None.
        """
        self._problem: RmsProblemTemplate = problem
        self._has_me: bool = len(problem.fmu_me_adapters) > 0
        self._has_cs: bool = len(problem.fmu_cs_adapters) > 0
        self._co_simulation_advanced: bool = False

    def has_external_devices(self) -> bool:
        """
        Tell whether any FMI device takes part.

        External devices carry state beyond the numerical snapshot, so a solver must not reuse Newton factors
        or evaluate equations before its finite-candidate guards when this is True.

        :return: True when the problem has ME or CS adapters.
        """
        return self._has_me or self._has_cs

    def has_model_exchange(self) -> bool:
        """
        Tell whether ME devices take part.

        :return: True when the problem has ME adapters.
        """
        return self._has_me

    def initialize(self, x0: Vec, t0: float) -> None:
        """
        Initialize the FMI devices at the start point.

        :param x0: Initial solution.
        :param t0: Initial time (s).
        :return: None.
        """
        if self._has_cs:
            self._problem.initialize_fmu_cs_devices(x0, t0)
        else:
            pass
        if self._has_me:
            self._problem.initialize_fmu_me_devices(x0, t0)
        else:
            pass

    def begin_step(self, t_prev: float, x_prev: Vec, h: float) -> float | None:
        """
        Advance the FMI devices over a step before the network is solved.

        An ME state event inside the step is localized first; CS devices only advance on a step that will
        not be retried.

        :param t_prev: Time of the accepted point (s).
        :param x_prev: Accepted solution.
        :param h: Step size (s).
        :return: Time of the ME state event the step must be shortened to, or None.
        """
        retry_time: float | None = None
        if self._has_me:
            self._problem.advance_fmu_me_devices(t=t_prev, x_snapshot=x_prev, h=h)
            retry_time = self._problem.prepare_fmu_me_state_event_retry()
        else:
            pass
        self._co_simulation_advanced = False
        if self._has_cs and retry_time is None:
            self._co_simulation_advanced = self._problem.advance_fmu_cs_devices(t=t_prev, x_snapshot=x_prev, h=h)
        else:
            pass
        return retry_time

    def refresh_candidate(self, t_prev: float, x_candidate: Vec, h: float, t_curr: float) -> float | None:
        """
        Re-evaluate the ME devices at a corrected Newton candidate.

        The ME outputs then match the network iterate before the next residual is formed.

        :param t_prev: Time of the accepted point (s).
        :param x_candidate: Corrected Newton candidate.
        :param h: Step size (s).
        :param t_curr: End time of the step (s), for the error message.
        :return: Time of an ME state event found at the candidate, or None.
        """
        if self._has_me:
            self._problem.advance_fmu_me_devices(t=t_prev, x_snapshot=x_candidate, h=h)
            retry_time: float | None = self._problem.prepare_fmu_me_state_event_retry()
            if retry_time is not None and self._co_simulation_advanced:
                raise RuntimeError(f"RMS FMI ME state event cannot retry after Co-Simulation devices "
                                   f"advanced at {t_curr:g} s")
            else:
                return retry_time
        else:
            return None

    def resolve(self, accepted: bool) -> None:
        """
        Commit (accepted) or discard the ME step candidates.

        :param accepted: Whether the solver accepted the step.
        :return: None.
        """
        if self._has_me:
            self._problem.resolve_fmu_me_devices(accepted=accepted)
        else:
            pass

    def close(self) -> None:
        """
        Release the FMI devices at the end of the run.

        :return: None.
        """
        if self._has_cs:
            self._problem.close_fmu_cs_devices()
        else:
            pass
        if self._has_me:
            self._problem.close_fmu_me_devices()
        else:
            pass

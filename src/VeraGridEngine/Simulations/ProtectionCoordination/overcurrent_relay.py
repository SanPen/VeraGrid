# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Overcurrent relay settings for a monitored branch terminal."""

import math
from enum import Enum

from VeraGridEngine.Simulations.ProtectionCoordination.overcurrent import OvercurrentElement
from VeraGridEngine.Simulations.ProtectionCoordination.negative_sequence import NegativeSequenceElement


class BranchTerminal(Enum):
    """Terminal of the monitored branch."""

    FROM = 1
    TO = 2


class OvercurrentRelay:
    """Settings for phase and residual overcurrent at one branch terminal."""

    __slots__ = ("_name", "_branch_index", "_terminal", "_current_base_a", "_phase", "_ground", "_breaker_time", "_negative", "_measurement_terms", "_invert_measurement", "_measurement_available")

    def __init__(self, name: str, branch_index: int, terminal: BranchTerminal, current_base_a: float,
                 phase: OvercurrentElement | None, ground: OvercurrentElement | None,
                 breaker_time: float = 0.0, negative: NegativeSequenceElement | None = None,
                 measurement_terms: tuple[tuple[int, BranchTerminal], ...] | None = None,
                 allow_no_current: bool = False, invert_measurement: bool = False,
                 measurement_available: bool = True) -> None:
        """Identify the monitored terminal and the elements that can trip.

        :param name: Relay identifier for study results.
        :param branch_index: Row of the branch in the short-circuit results.
        :param terminal: Monitored branch terminal.
        :param current_base_a: Terminal current base in amperes.
        :param phase: Phase overcurrent element, if enabled.
        :param ground: Residual overcurrent element, if enabled.
        :param breaker_time: Breaker clearing time in seconds.
        :param negative: Negative-sequence element, if enabled.
        :param measurement_terms: Optional branch terminals whose phasor currents are summed.
        :param allow_no_current: Permit voltage- or power-only relay measurements.
        :param invert_measurement: Reverse a reconstructed terminal current.
        :param measurement_available: Whether monitored terminal current is available.
        :return: None.
        """
        if (branch_index < 0 or not isinstance(terminal, BranchTerminal) or not math.isfinite(current_base_a)
                or current_base_a <= 0.0 or not math.isfinite(breaker_time) or breaker_time < 0.0
                or (phase is None and ground is None and negative is None and not allow_no_current)):
            raise ValueError("Invalid relay terminal, current base, timing, or elements")
        else:
            self.name: str = name
            self.branch_index: int = branch_index
            self.terminal: BranchTerminal = terminal
            self.current_base_a: float = current_base_a
            self.phase: OvercurrentElement | None = phase
            self.ground: OvercurrentElement | None = ground
            self.breaker_time: float = breaker_time
            self.negative = negative
            self.measurement_terms = measurement_terms
            self.invert_measurement = invert_measurement
            self.measurement_available = measurement_available

    @property
    def measurement_available(self) -> bool:
        """Return whether the monitored terminal current is available.

        :return: Current availability.
        """
        return self._measurement_available

    @measurement_available.setter
    def measurement_available(self, value: bool) -> None:
        """Set current availability for a mapped voltage-only relay.

        :param value: Current availability.
        :return: None.
        """
        if isinstance(value, bool):
            self._measurement_available = value
        else:
            raise ValueError('Current availability must be a boolean')

    @property
    def invert_measurement(self) -> bool:
        """Return whether reconstructed current polarity is reversed.

        :return: True if current phasors must be negated.
        """
        return self._invert_measurement

    @invert_measurement.setter
    def invert_measurement(self, value: bool) -> None:
        """Set the polarity of a reconstructed terminal current.

        :param value: True if current phasors must be negated.
        :return: None.
        """
        if isinstance(value, bool):
            self._invert_measurement = value
        else:
            raise ValueError('Measurement polarity must be a boolean')

    @property
    def measurement_terms(self) -> tuple[tuple[int, BranchTerminal], ...]:
        """Return the terminals contributing to the measured current.

        :return: Branch index and terminal pairs.
        """
        return ((self.branch_index, self.terminal),) if self._measurement_terms is None else self._measurement_terms

    @measurement_terms.setter
    def measurement_terms(self, value: tuple[tuple[int, BranchTerminal], ...] | None) -> None:
        """Set optional terminals for Kirchhoff current reconstruction.

        :param value: Nonempty distinct index and terminal pairs, or None for the monitored terminal.
        :return: None.
        """
        if value is None:
            self._measurement_terms = None
        elif (isinstance(value, tuple) and len(value) > 0
              and all(isinstance(term, tuple) and len(term) == 2 and isinstance(term[0], int)
                      and not isinstance(term[0], bool) and term[0] >= 0
                      and isinstance(term[1], BranchTerminal) for term in value)
              and len(set(value)) == len(value)):
            self._measurement_terms = value
        else:
            raise ValueError('Invalid measurement terminals')

    @property
    def negative(self) -> NegativeSequenceElement | None:
        """Return the negative-sequence element.

        :return: Element or None.
        """
        return self._negative

    @negative.setter
    def negative(self, value: NegativeSequenceElement | None) -> None:
        """Set the negative-sequence element.

        :param value: Element or None.
        :return: None.
        """
        if value is None or isinstance(value, NegativeSequenceElement):
            self._negative = value
        else:
            raise ValueError('Invalid negative-sequence element')

    @property
    def name(self) -> str:
        """Return name.

        :return: Current value.
        """
        return self._name

    @name.setter
    def name(self, value: str) -> None:
        """Validate and set name.

        :param value: New value.
        :return: None.
        """
        if isinstance(value, str):
            self._name = value
        else:
            raise ValueError("Invalid name")

    @property
    def branch_index(self) -> int:
        """Return branch index.

        :return: Current value.
        """
        return self._branch_index

    @branch_index.setter
    def branch_index(self, value: int) -> None:
        """Validate and set branch index.

        :param value: New value.
        :return: None.
        """
        if isinstance(value, int) and not isinstance(value, bool) and value >= 0:
            self._branch_index = value
        else:
            raise ValueError("Invalid branch index")

    @property
    def terminal(self) -> BranchTerminal:
        """Return terminal.

        :return: Current value.
        """
        return self._terminal

    @terminal.setter
    def terminal(self, value: BranchTerminal) -> None:
        """Validate and set terminal.

        :param value: New value.
        :return: None.
        """
        if isinstance(value, BranchTerminal):
            self._terminal = value
        else:
            raise ValueError("Invalid terminal")

    @property
    def current_base_a(self) -> float:
        """Return current base a.

        :return: Current value.
        """
        return self._current_base_a

    @current_base_a.setter
    def current_base_a(self, value: float) -> None:
        """Validate and set current base a.

        :param value: New value.
        :return: None.
        """
        if isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value) and value > 0.0:
            self._current_base_a = float(value)
        else:
            raise ValueError("Invalid current base a")

    @property
    def phase(self) -> OvercurrentElement | None:
        """Return phase.

        :return: Current value.
        """
        return self._phase

    @phase.setter
    def phase(self, value: OvercurrentElement | None) -> None:
        """Validate and set phase.

        :param value: New value.
        :return: None.
        """
        if value is None or isinstance(value, OvercurrentElement):
            self._phase = value
        else:
            raise ValueError("Invalid phase")

    @property
    def ground(self) -> OvercurrentElement | None:
        """Return ground.

        :return: Current value.
        """
        return self._ground

    @ground.setter
    def ground(self, value: OvercurrentElement | None) -> None:
        """Validate and set ground.

        :param value: New value.
        :return: None.
        """
        if value is None or isinstance(value, OvercurrentElement):
            self._ground = value
        else:
            raise ValueError("Invalid ground")

    @property
    def breaker_time(self) -> float:
        """Return breaker time.

        :return: Current value.
        """
        return self._breaker_time

    @breaker_time.setter
    def breaker_time(self, value: float) -> None:
        """Validate and set breaker time.

        :param value: New value.
        :return: None.
        """
        if isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value) and value >= 0.0:
            self._breaker_time = float(value)
        else:
            raise ValueError("Invalid breaker time")

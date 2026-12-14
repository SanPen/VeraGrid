# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Negative-sequence current element with a definite or I-squared-t characteristic."""

import math


class NegativeSequenceElement:
    """Protect equipment against negative-sequence current (ANSI 46)."""

    __slots__ = ('_pickup', '_base_current', '_i2t', '_delay')

    def __init__(self, pickup: float, base_current: float, i2t: float, delay: float) -> None:
        """Set primary current values and timing parameters.

        :param pickup: Negative-sequence pickup in amperes.
        :param base_current: Current base for the I-squared-t characteristic in amperes.
        :param i2t: I-squared-t limit in per-unit squared seconds.
        :param delay: Fixed delay in seconds, or zero to use the I-squared-t characteristic.
        :return: None.
        """
        self.pickup = pickup
        self.base_current = base_current
        self.i2t = i2t
        self.delay = delay

    @property
    def pickup(self) -> float:
        """Return the pickup current in amperes.

        :return: Pickup current.
        """
        return self._pickup

    @pickup.setter
    def pickup(self, value: float) -> None:
        """Validate the pickup current.

        :param value: Positive finite current in amperes.
        :return: None.
        """
        if isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value) and value > 0.0:
            self._pickup = float(value)
        else:
            raise ValueError('Negative-sequence pickup must be positive and finite')

    @property
    def base_current(self) -> float:
        """Return the I-squared-t base current.

        :return: Base current in amperes.
        """
        return self._base_current

    @base_current.setter
    def base_current(self, value: float) -> None:
        """Validate the characteristic base current.

        :param value: Positive finite current in amperes.
        :return: None.
        """
        if isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value) and value > 0.0:
            self._base_current = float(value)
        else:
            raise ValueError('Negative-sequence base current must be positive and finite')

    @property
    def i2t(self) -> float:
        """Return the I-squared-t limit.

        :return: Per-unit squared seconds.
        """
        return self._i2t

    @i2t.setter
    def i2t(self, value: float) -> None:
        """Validate the I-squared-t limit.

        :param value: Positive finite limit.
        :return: None.
        """
        if isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value) and value > 0.0:
            self._i2t = float(value)
        else:
            raise ValueError('Negative-sequence I-squared-t limit must be positive and finite')

    @property
    def delay(self) -> float:
        """Return the fixed operating delay.

        :return: Seconds, or zero when I-squared-t timing is selected.
        """
        return self._delay

    @delay.setter
    def delay(self, value: float) -> None:
        """Validate the fixed operating delay.

        :param value: Nonnegative finite seconds.
        :return: None.
        """
        if isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value) and value >= 0.0:
            self._delay = float(value)
        else:
            raise ValueError('Negative-sequence delay must be nonnegative and finite')

    def operating_time(self, current: float) -> float | None:
        """Calculate the time to trip at a constant negative-sequence current.

        :param current: Negative-sequence current magnitude in amperes.
        :return: Operating time in seconds, or None below pickup.
        """
        if not math.isfinite(current) or current < 0.0:
            raise ValueError('Negative-sequence current must be nonnegative and finite')
        elif current < self.pickup:
            return None
        elif self.delay > 0.0:
            return self.delay
        else:
            return self.i2t * (self.base_current / current) ** 2

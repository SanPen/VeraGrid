# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Overcurrent protection settings and their operating characteristic."""

import numpy as np

from VeraGridEngine.Devices.Protection.time_current_curve import TimeCurrentCurve
from VeraGridEngine.enumerations import ProtectionTimeMode


def current_curve_operating_time(curve: TimeCurrentCurve, current_multiple: float) -> float | None:
    """Evaluate a tabulated characteristic using logarithmic interpolation.

    :param curve: Persistent current and time points.
    :param current_multiple: Current divided by pickup.
    :return: Operating time in seconds, or None below the first point.
    """
    points: np.ndarray = curve.points
    if not np.isfinite(current_multiple) or current_multiple < 0.0:
        raise ValueError('Current multiple must be finite and nonnegative')
    elif len(points) == 0:
        raise ValueError('Time-current curve has no points')
    elif current_multiple < points[0, 0]:
        return None
    else:
        return float(np.exp(np.interp(np.log(current_multiple), np.log(points[:, 0]), np.log(points[:, 1]))))


def inverse_operating_time(mode: ProtectionTimeMode, current: float, pickup: float,
                           time_multiplier: float) -> float | None:
    """Evaluate an IEC or IEEE analytical inverse-time characteristic.

    The coefficients follow the published SEL IEC and IEEE function-block
    equations. The time multiplier is the IEC time multiplier or IEEE time dial.

    :param mode: Analytical characteristic type.
    :param current: Measured current in amperes.
    :param pickup: Pickup current in amperes.
    :param time_multiplier: Time dial or multiplier.
    :return: Operating time, or None at or below pickup.
    """
    if mode == ProtectionTimeMode.IECStandard:
        coefficient, exponent, offset = 0.14, 0.02, 0.0
    elif mode == ProtectionTimeMode.IECVery:
        coefficient, exponent, offset = 13.5, 1.0, 0.0
    elif mode == ProtectionTimeMode.IECExtreme:
        coefficient, exponent, offset = 80.0, 2.0, 0.0
    elif mode == ProtectionTimeMode.IECLong:
        coefficient, exponent, offset = 120.0, 1.0, 0.0
    elif mode == ProtectionTimeMode.IECShort:
        coefficient, exponent, offset = 0.05, 0.04, 0.0
    elif mode == ProtectionTimeMode.IEEEModerate:
        coefficient, exponent, offset = 0.0515, 0.02, 0.114
    elif mode == ProtectionTimeMode.IEEEVery:
        coefficient, exponent, offset = 19.61, 2.0, 0.491
    elif mode == ProtectionTimeMode.IEEEExtreme:
        coefficient, exponent, offset = 28.2, 2.0, 0.1217
    else:
        raise ValueError('Unknown analytical inverse characteristic')
    if current <= pickup:
        return None
    else:
        # log1p and expm1 retain precision immediately above pickup.
        with np.errstate(over='ignore'):
            denominator: float = float(np.expm1(exponent * np.log1p((current - pickup) / pickup)))
        return time_multiplier * (coefficient / denominator + offset)


def inverse_reset_time(mode: ProtectionTimeMode, current: float, pickup: float,
                       time_multiplier: float) -> float:
    """Return the full-travel electromechanical reset time for an inverse curve.

    :param mode: Analytical IEC or IEEE inverse characteristic.
    :param current: Measured current in amperes.
    :param pickup: Pickup current in amperes.
    :param time_multiplier: Time dial or multiplier.
    :return: Full-travel reset time in seconds; infinity at or above pickup.
    """
    if mode == ProtectionTimeMode.IECStandard:
        coefficient: float = 13.5
    elif mode == ProtectionTimeMode.IECVery:
        coefficient = 47.3
    elif mode == ProtectionTimeMode.IECExtreme:
        coefficient = 80.0
    elif mode == ProtectionTimeMode.IECLong:
        coefficient = 120.0
    elif mode == ProtectionTimeMode.IECShort or mode == ProtectionTimeMode.IEEEModerate:
        coefficient = 4.85
    elif mode == ProtectionTimeMode.IEEEVery:
        coefficient = 21.6
    elif mode == ProtectionTimeMode.IEEEExtreme:
        coefficient = 29.1
    else:
        raise ValueError('Electromechanical reset requires an analytical inverse characteristic')
    if current >= pickup:
        return float('inf')
    else:
        ratio: float = current / pickup
        return time_multiplier * coefficient / (((pickup - current) / pickup) * (1.0 + ratio))


def validate_reset_curve(curve: TimeCurrentCurve) -> None:
    """Validate a full-travel reset curve expressed in pickup multiples.

    :param curve: Reset characteristic, which may be empty.
    :return: None.
    """
    points: list[list[float]] = curve.to_list()
    if points and points[-1][0] >= 1.0:
        raise ValueError('Reset curve current multiples must be below pickup')
    else:
        pass


class OvercurrentElement:
    """One independently set phase or residual overcurrent element."""

    __slots__ = ("_pickup", "_curve", "_time_multiplier", "_definite_time", "_instantaneous_pickup",
                 "_instantaneous_time", "_inverse_type")

    def __init__(self, pickup: float, curve: TimeCurrentCurve | None = None,
                 time_multiplier: float = 1.0, definite_time: float | None = None,
                 instantaneous_pickup: float | None = None, instantaneous_time: float = 0.01,
                 inverse_type: ProtectionTimeMode | None = None) -> None:
        """Store pickup and timing settings, with all currents in the same units.

        :param pickup: Current scaling the curve, or pickup for definite-time operation.
        :param curve: Characteristic for inverse-time operation.
        :param time_multiplier: Multiplier applied to the curve's time axis.
        :param definite_time: Operating time above pickup, if used instead of a curve.
        :param instantaneous_pickup: Optional instantaneous-stage pickup.
        :param instantaneous_time: Instantaneous-stage operating time in seconds.
        :param inverse_type: Optional analytical IEC or IEEE inverse characteristic.
        :return: None.
        """
        # Invalid settings must be rejected before a study can silently miscoordinate.
        if not np.isfinite(pickup) or pickup <= 0.0:
            raise ValueError("Pickup must be finite and positive")
        elif not np.isfinite(time_multiplier) or time_multiplier <= 0.0:
            raise ValueError("Time multiplier must be finite and positive")
        elif definite_time is not None and (not np.isfinite(definite_time) or definite_time <= 0.0):
            raise ValueError("Definite time must be finite and positive")
        elif instantaneous_pickup is not None and (not np.isfinite(instantaneous_pickup)
                                                    or instantaneous_pickup <= 0.0):
            raise ValueError("Instantaneous pickup must be finite and positive")
        elif not np.isfinite(instantaneous_time) or instantaneous_time < 0.0:
            raise ValueError("Instantaneous time must be finite and nonnegative")
        elif inverse_type is not None and (not isinstance(inverse_type, ProtectionTimeMode)
                                               or inverse_type in (ProtectionTimeMode.Definite, ProtectionTimeMode.Inverse)):
            raise ValueError('Invalid analytical inverse characteristic')
        elif curve is None and definite_time is None and instantaneous_pickup is None and inverse_type is None:
            raise ValueError("At least one operating characteristic is required")
        else:
            self.pickup: float = pickup
            self.curve: TimeCurrentCurve | None = curve
            self.time_multiplier: float = time_multiplier
            self.definite_time: float | None = definite_time
            self.instantaneous_pickup: float | None = instantaneous_pickup
            self.instantaneous_time: float = instantaneous_time
            self.inverse_type: ProtectionTimeMode | None = inverse_type

    def operating_time(self, current: float, instantaneous_enabled: bool = True) -> float | None:
        """Calculate relay operating time for a steady current magnitude.

        :param current: Measured current magnitude, on the same base as pickup.
        :param instantaneous_enabled: Whether the instantaneous stage is enabled on this shot.
        :return: Operating time in seconds, or None if no stage picks up.
        """
        # The definite-time characteristic replaces the inverse curve when configured.
        if not np.isfinite(current) or current < 0.0:
            raise ValueError("Current must be finite and nonnegative")
        else:
            if self.definite_time is not None:
                time: float | None = self.definite_time if current >= self.pickup else None
            elif self.inverse_type is not None:
                time = inverse_operating_time(self.inverse_type, current, self.pickup, self.time_multiplier)
            elif self.curve is not None:
                curve_time: float | None = current_curve_operating_time(self.curve, current / self.pickup)
                time = None if curve_time is None else curve_time * self.time_multiplier
            else:
                time = None
            if instantaneous_enabled and self.instantaneous_pickup is not None and current >= self.instantaneous_pickup:
                return self.instantaneous_time if time is None else min(time, self.instantaneous_time)
            else:
                return time

    def reset_time(self, current: float, zero_current_time: float,
                   reset_curve: TimeCurrentCurve | None = None) -> float:
        """Evaluate full-travel electromechanical reset for this element.

        :param current: Measured current in amperes.
        :param zero_current_time: User-specified reset time at zero current, or zero for the IEC/IEEE default.
        :param reset_curve: Optional full-travel reset times versus current multiple.
        :return: Full-travel reset time, or infinity at or above pickup.
        """
        if not np.isfinite(current) or current < 0.0 or not np.isfinite(zero_current_time) or zero_current_time < 0.0:
            raise ValueError('Invalid electromechanical reset inputs')
        elif reset_curve is not None and reset_curve.to_list():
            points: list[list[float]] = reset_curve.to_list()
            validate_reset_curve(reset_curve)
            if current >= self.pickup:
                return float('inf')
            else:
                multiple: float = max(current / self.pickup, points[0][0])
                time: float | None = current_curve_operating_time(reset_curve, multiple)
                if time is None:
                    raise ValueError('Reset curve does not cover the requested current')
                else:
                    return time
        elif zero_current_time > 0.0:
            # A single reset time uses the standard IEC/IEEE current dependence.
            if current >= self.pickup:
                return float('inf')
            else:
                ratio: float = current / self.pickup
                return zero_current_time / (((self.pickup - current) / self.pickup) * (1.0 + ratio))
        elif self.inverse_type is not None:
            return inverse_reset_time(self.inverse_type, current, self.pickup, self.time_multiplier)
        else:
            raise ValueError('Tabulated inverse curves need a positive zero-current reset time')

    @property
    def inverse_type(self) -> ProtectionTimeMode | None:
        """Return the analytical inverse characteristic, if selected.

        :return: Characteristic type or None.
        """
        return self._inverse_type

    @inverse_type.setter
    def inverse_type(self, value: ProtectionTimeMode | None) -> None:
        """Set an analytical inverse characteristic.

        :param value: IEC or IEEE characteristic, or None.
        :return: None.
        """
        if value is None or (isinstance(value, ProtectionTimeMode)
                             and value not in (ProtectionTimeMode.Definite, ProtectionTimeMode.Inverse)):
            self._inverse_type = value
        else:
            raise ValueError('Invalid analytical inverse characteristic')

    @property
    def pickup(self) -> float:
        """Return pickup.

        :return: Current value.
        """
        return self._pickup

    @pickup.setter
    def pickup(self, value: float) -> None:
        """Validate and set pickup.

        :param value: New value.
        :return: None.
        """
        if isinstance(value, (int, float)) and not isinstance(value, bool) and np.isfinite(value) and value > 0.0:
            self._pickup = float(value)
        else:
            raise ValueError("Invalid pickup")

    @property
    def curve(self) -> TimeCurrentCurve | None:
        """Return curve.

        :return: Current value.
        """
        return self._curve

    @curve.setter
    def curve(self, value: TimeCurrentCurve | None) -> None:
        """Validate and set curve.

        :param value: New value.
        :return: None.
        """
        if value is None or isinstance(value, TimeCurrentCurve):
            self._curve = value
        else:
            raise ValueError("Invalid curve")

    @property
    def time_multiplier(self) -> float:
        """Return time multiplier.

        :return: Current value.
        """
        return self._time_multiplier

    @time_multiplier.setter
    def time_multiplier(self, value: float) -> None:
        """Validate and set time multiplier.

        :param value: New value.
        :return: None.
        """
        if isinstance(value, (int, float)) and not isinstance(value, bool) and np.isfinite(value) and value > 0.0:
            self._time_multiplier = float(value)
        else:
            raise ValueError("Invalid time multiplier")

    @property
    def definite_time(self) -> float | None:
        """Return definite time.

        :return: Current value.
        """
        return self._definite_time

    @definite_time.setter
    def definite_time(self, value: float | None) -> None:
        """Validate and set definite time.

        :param value: New value.
        :return: None.
        """
        if value is None or (isinstance(value, (int, float)) and not isinstance(value, bool) and np.isfinite(value) and value > 0.0):
            self._definite_time = None if value is None else float(value)
        else:
            raise ValueError("Invalid definite time")

    @property
    def instantaneous_pickup(self) -> float | None:
        """Return instantaneous pickup.

        :return: Current value.
        """
        return self._instantaneous_pickup

    @instantaneous_pickup.setter
    def instantaneous_pickup(self, value: float | None) -> None:
        """Validate and set instantaneous pickup.

        :param value: New value.
        :return: None.
        """
        if value is None or (isinstance(value, (int, float)) and not isinstance(value, bool) and np.isfinite(value) and value > 0.0):
            self._instantaneous_pickup = None if value is None else float(value)
        else:
            raise ValueError("Invalid instantaneous pickup")

    @property
    def instantaneous_time(self) -> float:
        """Return instantaneous time.

        :return: Current value.
        """
        return self._instantaneous_time

    @instantaneous_time.setter
    def instantaneous_time(self, value: float) -> None:
        """Validate and set instantaneous time.

        :param value: New value.
        :return: None.
        """
        if isinstance(value, (int, float)) and not isinstance(value, bool) and np.isfinite(value) and value >= 0.0:
            self._instantaneous_time = float(value)
        else:
            raise ValueError("Invalid instantaneous time")

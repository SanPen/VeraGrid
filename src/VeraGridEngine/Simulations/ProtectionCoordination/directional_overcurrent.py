# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Directional phase-overcurrent operating regions."""

import math
import numpy as np

from VeraGridEngine.Devices.Protection.relay_device import OvercurrentRelayDevice
from VeraGridEngine.Devices.Protection.recloser import RecloserDevice
from VeraGridEngine.Devices.Protection.time_current_curve import TimeCurrentCurve
from VeraGridEngine.Simulations.ProtectionCoordination.overcurrent import current_curve_operating_time


def directional_line_reached(current: complex, angle: float, setting: float, inclusive: bool) -> bool:
    """Check the operating side of an OpenDSS-style tilted current line.

    :param current: Phase current rotated into the phase-voltage reference, in amperes.
    :param angle: Line tilt in degrees.
    :param setting: Resistive offset in amperes.
    :param inclusive: Include the boundary for the low-current line.
    :return: True on the operating side.
    """
    if angle == 90.0 or angle == 270.0:
        return current.real <= -setting if inclusive else current.real < -setting
    else:
        return current.imag < math.tan(math.radians(angle)) * (current.real + setting)


def directional_phase_times(device: OvercurrentRelayDevice, voltages: tuple[complex, ...],
                            currents: tuple[complex, ...], current_base: float, shot_index: int
                            ) -> tuple[float | None, ...]:
    """Evaluate each directional phase element from terminal phasors.

    :param device: Relay with directional settings.
    :param voltages: Phase voltage phasors in per unit.
    :param currents: Phase current phasors in per unit, entering the terminal.
    :param current_base: Terminal current base in amperes.
    :param shot_index: Recloser shot index.
    :return: Phase A, B and C operating times, or None where blocked.
    """
    if device.directional_high_current > 0.0 and device.directional_high_current <= device.directional_low_current:
        raise ValueError('The directional high-current setting must exceed the low-current setting')
    else:
        pass
    a: complex = complex(-0.5, math.sqrt(3.0) / 2.0)
    voltage1: complex = (voltages[0] + a * voltages[1] + a * a * voltages[2]) / 3.0
    current1: complex = (currents[0] + a * currents[1] + a * a * currents[2]) / 3.0
    if device.directional_power_blocking and (voltage1 * np.conj(current1)).real >= 0.0:
        return None, None, None
    else:
        pass
    curve: TimeCurrentCurve = device.phase_curve
    multiplier: float = device.phase_time_multiplier
    if isinstance(device, RecloserDevice) and shot_index >= device.fast_shots:
        curve = device.phase_delayed_curve
        multiplier = device.phase_delayed_multiplier
    else:
        pass
    times: list[float | None] = [None, None, None]
    for index, (voltage, current) in enumerate(zip(voltages, currents)):
        # A directional element cannot polarize a phase whose voltage has collapsed.
        if abs(voltage) <= 1e-10:
            pass
        else:
            relative: complex = current * np.conj(voltage) / abs(voltage) * current_base
            magnitude: float = float(abs(relative))
            if directional_line_reached(relative, device.directional_low_angle, device.directional_low_current, True):
                outer: bool = (device.directional_high_current == 0.0 and device.directional_magnitude == 0.0)
                if device.directional_high_current > 0.0:
                    outer = outer or directional_line_reached(relative, device.directional_high_angle,
                                                              device.directional_high_current, False)
                else:
                    pass
                if device.directional_magnitude > 0.0:
                    outer = outer or magnitude > device.directional_magnitude
                else:
                    pass
                if outer:
                    if device.directional_delay > 0.0:
                        times[index] = device.directional_delay
                    elif curve.to_list():
                        curve_time: float | None = current_curve_operating_time(curve, magnitude / device.phase_pickup)
                        times[index] = None if curve_time is None else curve_time * multiplier
                    else:
                        times[index] = 0.0
                elif device.directional_inner_delay > 0.0:
                    times[index] = device.directional_inner_delay
                elif device.directional_inner_curve.to_list():
                    inner_time: float | None = current_curve_operating_time(
                        device.directional_inner_curve, magnitude / device.directional_inner_pickup)
                    times[index] = None if inner_time is None else inner_time * device.directional_inner_multiplier
                elif device.directional_inner_delay == 0.0:
                    times[index] = 0.0
                else:
                    pass
            else:
                pass
    return tuple(times)

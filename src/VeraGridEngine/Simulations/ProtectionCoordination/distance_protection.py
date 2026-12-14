# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Steady-state phase and ground distance relay loops."""

import cmath
import math

from VeraGridEngine.Devices.Protection.relay_device import OvercurrentRelayDevice
from VeraGridEngine.enumerations import DistanceCharacteristic


def distance_characteristic_contains(impedance: complex, reach: complex,
                                     characteristic: DistanceCharacteristic) -> bool:
    """Determine whether a loop impedance lies within a zone reach.

    :param impedance: Oriented apparent impedance in primary ohms.
    :param reach: Complex reach impedance in primary ohms.
    :param characteristic: Rectangular or self-polarized mho characteristic.
    :return: True when the impedance is inside or on the operating boundary.
    """
    if characteristic == DistanceCharacteristic.Rectangle:
        return 0.0 <= impedance.real <= reach.real and -1e-8 <= impedance.imag <= reach.imag
    elif characteristic == DistanceCharacteristic.Mho:
        return abs(impedance - reach / 2.0) <= abs(reach) / 2.0
    else:
        raise ValueError('Unknown distance characteristic')


def distance_loop_results(device: OvercurrentRelayDevice, voltages: tuple[complex, ...],
                          currents: tuple[complex, ...], impedance_base: float, current_base: float
                          ) -> tuple[tuple[complex | None, ...], tuple[float | None, ...]]:
    """Evaluate six compensated distance loops against the zone-one reach.

    :param device: Relay and primary-ohm reach settings.
    :param voltages: Phase-to-neutral voltages in per unit.
    :param currents: Terminal phase currents in per unit, entering the branch.
    :param impedance_base: Terminal impedance base in primary ohms.
    :param current_base: Terminal current base in amperes.
    :return: Apparent impedances and trip times for AG, BG, CG, AB, BC and CA loops.
    """
    z1: complex = cmath.rect(device.distance_z1_magnitude, math.radians(device.distance_z1_angle))
    z0: complex = cmath.rect(device.distance_z0_magnitude, math.radians(device.distance_z0_angle))
    compensation: complex = (z0 - z1) / (3.0 * z1)
    signed: tuple[complex, ...] = tuple(-current for current in currents) if device.distance_reverse else currents
    residual: complex = sum(signed)
    impedances: list[complex | None] = [None, None, None, None, None, None]
    times: list[float | None] = [None, None, None, None, None, None]
    loops: tuple[tuple[int, int], ...] = ((0, 0), (1, 1), (2, 2), (0, 1), (1, 2), (2, 0))
    for index, (first, second) in enumerate(loops):
        if first == second:
            loop_voltage: complex = voltages[first]
            loop_current: complex = signed[first] + compensation * residual
            reach: complex = z1 * device.distance_ground_reach
        else:
            loop_voltage = voltages[first] - voltages[second]
            loop_current = signed[first] - signed[second]
            reach = z1 * device.distance_phase_reach
        # OpenDSS rejects loop currents below sqrt(0.1) amperes to avoid division noise.
        if abs(loop_current) * current_base > math.sqrt(0.1):
            impedance: complex = loop_voltage / loop_current * impedance_base
            impedances[index] = impedance
            if distance_characteristic_contains(impedance, reach, device.distance_characteristic):
                times[index] = device.distance_delay
            else:
                pass
        else:
            pass
    return tuple(impedances), tuple(times)


def distance_zone_times(device: OvercurrentRelayDevice, impedances: tuple[complex | None, ...],
                        enabled: bool, phase_reach: float, ground_reach: float,
                        reverse: bool, delay: float, characteristic: DistanceCharacteristic
                        ) -> tuple[float | None, ...]:
    """Evaluate a separate distance zone against previously calculated loops.

    :param device: Relay providing base impedance and zone-one direction.
    :param impedances: Six apparent impedances oriented to zone one.
    :param enabled: Whether this zone is enabled.
    :param phase_reach: Phase-loop reach multiplier.
    :param ground_reach: Ground-loop reach multiplier.
    :param reverse: Whether this zone measures in reverse.
    :param delay: Zone operating time in seconds.
    :param characteristic: Zone reach characteristic.
    :return: Trip time or None for each loop.
    """
    times: list[float | None] = [None, None, None, None, None, None]
    if enabled:
        z1: complex = cmath.rect(device.distance_z1_magnitude, math.radians(device.distance_z1_angle))
        for index, impedance in enumerate(impedances):
            if impedance is not None:
                oriented: complex = -impedance if reverse != device.distance_reverse else impedance
                reach: complex = z1 * (ground_reach if index < 3 else phase_reach)
                if distance_characteristic_contains(oriented, reach, characteristic):
                    times[index] = delay
                else:
                    pass
            else:
                pass
    else:
        pass
    return tuple(times)

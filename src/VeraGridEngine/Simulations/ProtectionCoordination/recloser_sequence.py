# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Calculate a recloser sequence from independently supplied shot currents."""

from enum import Enum
import math

from VeraGridEngine.Simulations.ProtectionCoordination.overcurrent import OvercurrentElement, validate_reset_curve
from VeraGridEngine.Simulations.ProtectionCoordination.negative_sequence import NegativeSequenceElement
from VeraGridEngine.Devices.Protection.recloser import RecloserDevice
from VeraGridEngine.Devices.Protection.time_current_curve import TimeCurrentCurve
from VeraGridEngine.enumerations import ProtectionTimeMode, ProtectionResetMode


class RecloserAction(Enum):
    """Switching action in a recloser sequence."""
    OPEN = 'open'
    CLOSE = 'close'
    LOCKOUT = 'lockout'


class RecloserEvent:
    """One timed switching action."""

    __slots__ = ('time', 'shot', 'action')

    def __init__(self, time: float, shot: int, action: RecloserAction) -> None:
        """Store the event time, shot number, and action.

        :param time: Seconds since the sequence began.
        :param shot: One-based shot number.
        :param action: Switching action.
        :return: None.
        """
        self.time: float = time
        self.shot: int = shot
        self.action: RecloserAction = action


def calculate_recloser_sequence(phase_currents: list[float], ground_currents: list[float],
                                phase_fast: OvercurrentElement | None, phase_delayed: OvercurrentElement | None,
                                ground_fast: OvercurrentElement | None, ground_delayed: OvercurrentElement | None,
                                fast_shots: int, intervals: list[float], breaker_time: float,
                                negative_currents: list[float] | None = None,
                                negative: NegativeSequenceElement | None = None,
                                phase_reset: ProtectionResetMode = ProtectionResetMode.Instantaneous,
                                ground_reset: ProtectionResetMode = ProtectionResetMode.Instantaneous,
                                phase_reset_time: float = 0.0, ground_reset_time: float = 0.0,
                                phase_reset_curve: TimeCurrentCurve | None = None,
                                ground_reset_curve: TimeCurrentCurve | None = None) -> list[RecloserEvent]:
    """Calculate trips and recloses from the current seen on each closed shot.

    Currents are assumed constant during each shot. They must be supplied from
    an appropriate network solution; this function does not change the grid or
    recompute currents after switching. A shot with no pickup ends the sequence.

    :param phase_currents: Maximum phase current in amperes for every possible shot.
    :param ground_currents: Residual current in amperes for every possible shot.
    :param phase_fast: Fast phase element, or None.
    :param phase_delayed: Delayed phase element, or None.
    :param ground_fast: Fast ground element, or None.
    :param ground_delayed: Delayed ground element, or None.
    :param fast_shots: Number of initial shots using fast curves.
    :param intervals: Open intervals in seconds before each reclose.
    :param breaker_time: Time from relay operation to breaker opening, in seconds.
    :param negative_currents: Negative-sequence current for each shot when enabled.
    :param negative: Negative-sequence element, or None.
    :param phase_reset: Phase inverse-time reset behavior.
    :param ground_reset: Ground inverse-time reset behavior.
    :param phase_reset_time: Phase full-travel reset seconds at zero current, or zero for the analytical default.
    :param ground_reset_time: Ground full-travel reset seconds at zero current, or zero for the analytical default.
    :param phase_reset_curve: Optional phase full-travel reset characteristic.
    :param ground_reset_curve: Optional ground full-travel reset characteristic.
    :return: Ordered switching events; lockout follows the final opening.
    """
    shots: int = len(intervals) + 1
    # Reject incomplete scenarios rather than assume current after an unprovided reclose.
    if len(phase_currents) != shots or len(ground_currents) != shots or not 0 <= fast_shots <= shots:
        raise ValueError('Shot currents and fast-shot count do not match the reclose intervals')
    elif not isinstance(phase_reset, ProtectionResetMode) or not isinstance(ground_reset, ProtectionResetMode):
        raise ValueError('Invalid inverse-time reset mode')
    elif not math.isfinite(phase_reset_time) or phase_reset_time < 0.0 or not math.isfinite(ground_reset_time) or ground_reset_time < 0.0:
        raise ValueError('Reset times must be finite and nonnegative')
    elif (phase_reset == ProtectionResetMode.Electromechanical
          and any(element is not None and (element.definite_time is not None or
                  (element.inverse_type is None and phase_reset_time <= 0.0
                   and (phase_reset_curve is None or not phase_reset_curve.to_list()))) for element in (phase_fast, phase_delayed))):
        raise ValueError('Phase electromechanical reset requires an analytical curve or a tabulated curve with positive reset time or a reset curve')
    elif (ground_reset == ProtectionResetMode.Electromechanical
          and any(element is not None and (element.definite_time is not None or
                  (element.inverse_type is None and ground_reset_time <= 0.0
                   and (ground_reset_curve is None or not ground_reset_curve.to_list()))) for element in (ground_fast, ground_delayed))):
        raise ValueError('Ground electromechanical reset requires an analytical curve or a tabulated curve with positive reset time or a reset curve')
    elif not math.isfinite(breaker_time) or breaker_time < 0.0:
        raise ValueError('Breaker time must be finite and nonnegative')
    elif any(not math.isfinite(interval) or interval < 0.0 for interval in intervals):
        raise ValueError('Reclose intervals must be finite and nonnegative')
    elif any(not math.isfinite(current) or current < 0.0 for current in phase_currents):
        raise ValueError('Phase currents must be finite and nonnegative')
    elif any(not math.isfinite(current) or current < 0.0 for current in ground_currents):
        raise ValueError('Ground currents must be finite and nonnegative')
    elif negative is not None and (negative_currents is None or len(negative_currents) != shots
                                   or any(not math.isfinite(current) or current < 0.0
                                          for current in negative_currents)):
        raise ValueError('Negative-sequence currents must be provided for every shot')
    else:
        if phase_reset == ProtectionResetMode.Electromechanical and phase_reset_curve is not None:
            validate_reset_curve(phase_reset_curve)
        else:
            pass
        if ground_reset == ProtectionResetMode.Electromechanical and ground_reset_curve is not None:
            validate_reset_curve(ground_reset_curve)
        else:
            pass
        events: list[RecloserEvent] = list()
        phase_fraction: float = 0.0
        ground_fraction: float = 0.0
        elapsed: float = 0.0
        running: bool = True
        for shot_index in range(shots):
            if running:
                # Select fast or delayed characteristics; instantaneous is first-shot only.
                phase: OvercurrentElement | None = phase_fast if shot_index < fast_shots else phase_delayed
                ground: OvercurrentElement | None = ground_fast if shot_index < fast_shots else ground_delayed
                phase_time: float | None = (phase.operating_time(phase_currents[shot_index], False)
                                             if phase is not None else None)
                ground_time: float | None = (ground.operating_time(ground_currents[shot_index], False)
                                              if ground is not None else None)
                operating: list[float] = list()
                if phase_time is not None:
                    operating.append(max(0.0, 1.0 - phase_fraction) * phase_time)
                else:
                    pass
                if ground_time is not None:
                    operating.append(max(0.0, 1.0 - ground_fraction) * ground_time)
                else:
                    pass
                if (shot_index == 0 and phase is not None and phase.instantaneous_pickup is not None
                        and phase_currents[shot_index] >= phase.instantaneous_pickup):
                    operating.append(phase.instantaneous_time)
                else:
                    pass
                if (shot_index == 0 and ground is not None and ground.instantaneous_pickup is not None
                        and ground_currents[shot_index] >= ground.instantaneous_pickup):
                    operating.append(ground.instantaneous_time)
                else:
                    pass
                trip_time: float | None = min(operating) if operating else None
                if negative is not None and negative_currents is not None:
                    negative_time: float | None = negative.operating_time(negative_currents[shot_index])
                    if negative_time is not None:
                        trip_time = negative_time if trip_time is None else min(trip_time, negative_time)
                    else:
                        pass
                else:
                    pass
                if trip_time is None:
                    running = False
                else:
                    closed_duration: float = trip_time + breaker_time
                    if phase_time is not None:
                        phase_fraction = min(1.0, phase_fraction + closed_duration / phase_time)
                    elif phase is not None and phase_reset == ProtectionResetMode.Electromechanical:
                        phase_fraction = max(0.0, phase_fraction - closed_duration / phase.reset_time(
                            phase_currents[shot_index], phase_reset_time, phase_reset_curve))
                    else:
                        phase_fraction = 0.0
                    if ground_time is not None:
                        ground_fraction = min(1.0, ground_fraction + closed_duration / ground_time)
                    elif ground is not None and ground_reset == ProtectionResetMode.Electromechanical:
                        ground_fraction = max(0.0, ground_fraction - closed_duration / ground.reset_time(
                            ground_currents[shot_index], ground_reset_time, ground_reset_curve))
                    else:
                        ground_fraction = 0.0
                    elapsed += closed_duration
                    events.append(RecloserEvent(elapsed, shot_index + 1, RecloserAction.OPEN))
                    if shot_index < len(intervals):
                        interval: float = intervals[shot_index]
                        if phase is not None and phase_reset == ProtectionResetMode.Electromechanical:
                            phase_fraction = max(0.0, phase_fraction - interval / phase.reset_time(0.0, phase_reset_time, phase_reset_curve))
                        else:
                            phase_fraction = 0.0
                        if ground is not None and ground_reset == ProtectionResetMode.Electromechanical:
                            ground_fraction = max(0.0, ground_fraction - interval / ground.reset_time(0.0, ground_reset_time, ground_reset_curve))
                        else:
                            ground_fraction = 0.0
                        elapsed += interval
                        events.append(RecloserEvent(elapsed, shot_index + 1, RecloserAction.CLOSE))
                    else:
                        events.append(RecloserEvent(elapsed, shot_index + 1, RecloserAction.LOCKOUT))
            else:
                pass
        return events


def calculate_device_recloser_sequence(device: RecloserDevice, phase_currents: list[float],
                                       ground_currents: list[float],
                                       negative_currents: list[float] | None = None) -> list[RecloserEvent]:
    """Evaluate a saved recloser configuration for independently supplied shot currents.

    :param device: Active recloser with configured characteristics.
    :param phase_currents: Maximum phase current for each shot, in amperes.
    :param ground_currents: Residual current for each shot, in amperes.
    :param negative_currents: Negative-sequence current for each shot when enabled.
    :return: Ordered switching events.
    """
    shots: int = device.reclose_count + 1
    if not device.active:
        raise ValueError('The recloser is disabled')
    elif device.voltage_reclose_enabled:
        raise ValueError('Voltage-supervised reclosing requires the network switching sequence')
    elif (device.undervoltage_enabled or device.overvoltage_enabled or device.reverse_power_enabled
          or device.negative_voltage_enabled or device.directional_enabled or device.distance_enabled):
        raise ValueError('Distance, directional, voltage and power protection require the network switching sequence')
    elif (device.phase_enabled and device.phase_reset_mode == ProtectionResetMode.Electromechanical
          and (device.phase_mode == ProtectionTimeMode.Definite or
               (device.phase_mode == ProtectionTimeMode.Inverse and device.phase_reset_time <= 0.0
                and not device.phase_reset_curve.to_list()))):
        raise ValueError('Phase electromechanical reset requires an analytical curve or a tabulated curve with positive reset time or a reset curve')
    elif (device.ground_enabled and device.ground_reset_mode == ProtectionResetMode.Electromechanical
          and (device.ground_mode == ProtectionTimeMode.Definite or
               (device.ground_mode == ProtectionTimeMode.Inverse and device.ground_reset_time <= 0.0
                and not device.ground_reset_curve.to_list()))):
        raise ValueError('Ground electromechanical reset requires an analytical curve or a tabulated curve with positive reset time or a reset curve')
    elif ((device.phase_reset_mode == ProtectionResetMode.Electromechanical
           or device.ground_reset_mode == ProtectionResetMode.Electromechanical)
          and device.breaker is not None and device.device is not device.breaker):
        raise ValueError('Electromechanical reset with a remote monitored branch requires the network switching sequence')
    elif device.fast_shots > shots:
        raise ValueError('Fast shots cannot exceed the total number of shots')
    elif not device.phase_enabled and not device.ground_enabled and not device.negative_enabled:
        raise ValueError('At least one recloser element must be enabled')
    elif (device.phase_enabled and device.phase_mode == ProtectionTimeMode.Inverse
          and ((device.fast_shots > 0 and not device.phase_curve.to_list())
               or (device.fast_shots < shots and not device.phase_delayed_curve.to_list()))):
        raise ValueError('Enabled phase characteristics require populated curves')
    elif (device.ground_enabled and device.ground_mode == ProtectionTimeMode.Inverse
          and ((device.fast_shots > 0 and not device.ground_curve.to_list())
               or (device.fast_shots < shots and not device.ground_delayed_curve.to_list()))):
        raise ValueError('Enabled ground characteristics require populated curves')
    else:
        # Build fast and delayed stages from the same primary pickup settings.
        phase_fast: OvercurrentElement | None = None
        phase_delayed: OvercurrentElement | None = None
        ground_fast: OvercurrentElement | None = None
        ground_delayed: OvercurrentElement | None = None
        if device.phase_enabled:
            phase_fast = OvercurrentElement(device.phase_pickup,
                                            curve=device.phase_curve if device.phase_mode == ProtectionTimeMode.Inverse else None,
                                            time_multiplier=device.phase_time_multiplier,
                                            definite_time=device.phase_delay if device.phase_mode == ProtectionTimeMode.Definite else None,
                                            instantaneous_pickup=device.phase_instantaneous if device.phase_instantaneous > 0.0 else None,
                                            inverse_type=(device.phase_mode if device.phase_mode not in
                                                          (ProtectionTimeMode.Definite, ProtectionTimeMode.Inverse) else None))
            phase_delayed = OvercurrentElement(device.phase_pickup,
                                               curve=device.phase_delayed_curve if device.phase_mode == ProtectionTimeMode.Inverse else None,
                                               time_multiplier=device.phase_delayed_multiplier,
                                               definite_time=device.phase_delay if device.phase_mode == ProtectionTimeMode.Definite else None,
                                               instantaneous_pickup=device.phase_instantaneous if device.phase_instantaneous > 0.0 else None,
                                            inverse_type=(device.phase_mode if device.phase_mode not in
                                                          (ProtectionTimeMode.Definite, ProtectionTimeMode.Inverse) else None))
        else:
            pass
        if device.ground_enabled:
            ground_fast = OvercurrentElement(device.ground_pickup,
                                             curve=device.ground_curve if device.ground_mode == ProtectionTimeMode.Inverse else None,
                                             time_multiplier=device.ground_time_multiplier,
                                             definite_time=device.ground_delay if device.ground_mode == ProtectionTimeMode.Definite else None,
                                             instantaneous_pickup=device.ground_instantaneous if device.ground_instantaneous > 0.0 else None,
                                             inverse_type=(device.ground_mode if device.ground_mode not in
                                                           (ProtectionTimeMode.Definite, ProtectionTimeMode.Inverse) else None))
            ground_delayed = OvercurrentElement(device.ground_pickup,
                                                curve=device.ground_delayed_curve if device.ground_mode == ProtectionTimeMode.Inverse else None,
                                                time_multiplier=device.ground_delayed_multiplier,
                                                definite_time=device.ground_delay if device.ground_mode == ProtectionTimeMode.Definite else None,
                                                instantaneous_pickup=device.ground_instantaneous if device.ground_instantaneous > 0.0 else None,
                                             inverse_type=(device.ground_mode if device.ground_mode not in
                                                           (ProtectionTimeMode.Definite, ProtectionTimeMode.Inverse) else None))
        else:
            pass
        intervals: list[float] = [device.interval_1, device.interval_2, device.interval_3, device.interval_4]
        negative: NegativeSequenceElement | None = (NegativeSequenceElement(
            device.negative_pickup, device.negative_base_current, device.negative_i2t, device.negative_delay)
            if device.negative_enabled else None)
        return calculate_recloser_sequence(phase_currents, ground_currents, phase_fast, phase_delayed,
                                           ground_fast, ground_delayed, device.fast_shots,
                                           intervals[:device.reclose_count], device.breaker_time,
                                           negative_currents, negative, device.phase_reset_mode, device.ground_reset_mode,
                                           device.phase_reset_time, device.ground_reset_time,
                                           device.phase_reset_curve, device.ground_reset_curve)

# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Time-current characteristics referred to one network voltage level."""

import numpy as np

from VeraGridEngine.Devices.Parents.branch_parent import BranchParent
from VeraGridEngine.Devices.Protection.fuse import FuseDevice
from VeraGridEngine.Simulations.ProtectionCoordination.overcurrent import OvercurrentElement
from VeraGridEngine.Simulations.ProtectionCoordination.fuse_protection import validate_fuse_curves
from VeraGridEngine.Simulations.ProtectionCoordination.negative_sequence import NegativeSequenceElement
from VeraGridEngine.Devices.Protection.recloser import RecloserDevice
from VeraGridEngine.Devices.Protection.relay_device import OvercurrentRelayDevice
from VeraGridEngine.Simulations.ProtectionCoordination.protection_coordination import (
    FuseFaultResult, RelayFaultResult, device_overcurrent_elements, device_negative_element,
    evaluate_device_fault, evaluate_fuse_fault,
)
from VeraGridEngine.Simulations.ShortCircuitStudies.short_circuit_driver import ShortCircuitDriver


class ProtectionCharacteristic:
    """A protection element with its current referred to a common voltage."""

    __slots__ = ('label', 'element', 'current_scale', 'delay', 'pickup_element', 'primary')

    def __init__(self, label: str, element: OvercurrentElement | NegativeSequenceElement,
                 current_scale: float, delay: float, pickup_element: OvercurrentElement | None = None,
                 primary: bool = False) -> None:
        """Record the element and its current and time conversions.

        :param label: Identification for the graph legend.
        :param element: Actual protection element used by the fault study.
        :param current_scale: Device current divided by reference-side current.
        :param delay: Breaker or fuse clearing time to add to the operating time.
        :param pickup_element: Optional melting element that gates clearing.
        :param primary: Whether the element belongs to the primary device.
        :return: None.
        """
        self.label: str = label
        self.element: OvercurrentElement | NegativeSequenceElement = element
        self.current_scale: float = current_scale
        self.delay: float = delay
        self.pickup_element: OvercurrentElement | None = pickup_element
        self.primary: bool = primary

    def operating_time(self, reference_current: float) -> float | None:
        """Evaluate a current on the reference side using the study algorithm.

        :param reference_current: Current in amperes at the reference voltage.
        :return: Operating or clearing time in seconds, or None below pickup.
        """
        if (self.pickup_element is not None
                and self.pickup_element.operating_time(reference_current * self.current_scale) is None):
            return None
        else:
            pass
        time: float | None = self.element.operating_time(reference_current * self.current_scale)
        if time is None:
            return None
        else:
            return time + self.delay

    def current_points(self) -> list[float]:
        """Return reference-side currents at characteristic discontinuities and points.

        :return: Positive currents in amperes.
        """
        points: list[float] = [self.element.pickup / self.current_scale]
        if isinstance(self.element, OvercurrentElement) and self.element.instantaneous_pickup is not None:
            points.append(self.element.instantaneous_pickup / self.current_scale)
        else:
            pass
        if isinstance(self.element, OvercurrentElement) and self.element.curve is not None:
            for point in self.element.curve.to_list():
                points.append(point[0] * self.element.pickup / self.current_scale)
        else:
            pass
        if self.pickup_element is not None:
            points.append(self.pickup_element.pickup / self.current_scale)
            if self.pickup_element.curve is not None:
                for point in self.pickup_element.curve.to_list():
                    points.append(point[0] * self.pickup_element.pickup / self.current_scale)
            else:
                pass
        else:
            pass
        return points


class ProtectionFaultPoint:
    """One device-stage operation on a solved fault, referred to the plot voltage."""

    __slots__ = ('label', 'current', 'time', 'fault_index')

    def __init__(self, label: str, current: float, time: float, fault_index: int) -> None:
        """Record an operating point.

        :param label: Fault, device, and protection stage.
        :param current: Referred current magnitude in amperes.
        :param time: Trip or clearing time in seconds.
        :param fault_index: Index of the corresponding short-circuit event.
        :return: None.
        """
        self.label: str = label
        self.current: float = current
        self.time: float = time
        self.fault_index: int = fault_index


def coordination_fault_points(driver: ShortCircuitDriver, primary: OvercurrentRelayDevice | FuseDevice,
                              backup: OvercurrentRelayDevice | FuseDevice,
                              reference_voltage: float) -> list[ProtectionFaultPoint]:
    """Evaluate each fault for both devices and refer the currents to the plot base.

    Fuse phases are recorded separately; relay phase and ground elements are
    recorded separately. Recloser points correspond to their first shot.

    :param driver: Completed short-circuit study.
    :param primary: Primary protection device.
    :param backup: Backup protection device.
    :param reference_voltage: Plot reference voltage in kV.
    :return: Points for stages which operate at positive current and time.
    """
    if not np.isfinite(reference_voltage) or reference_voltage <= 0.0:
        raise ValueError('The plot requires a positive reference voltage')
    else:
        points: list[ProtectionFaultPoint] = list()
        for device, clearing in ((primary, True), (backup, False)):
            if not isinstance(device.device, BranchParent):
                raise ValueError('Both protection devices need a monitored branch')
            else:
                bus = device.device.bus_to if device.terminal_to else device.device.bus_from
                if bus is None or not np.isfinite(bus.Vnom) or bus.Vnom <= 0.0:
                    raise ValueError('Both monitored terminals need a positive nominal voltage')
                else:
                    ratio: float = bus.Vnom / reference_voltage
                    role: str = 'clearing' if clearing else 'trip'
                    for fault_index, fault in enumerate(driver.grid.short_circuit_event):
                        if isinstance(device, FuseDevice):
                            fuse_result: FuseFaultResult = evaluate_fuse_fault(driver, device, fault_index)
                            times: tuple[float | None, ...] = (fuse_result.clearing_times if clearing
                                                               else fuse_result.melting_times)
                            for phase, label in enumerate(('A', 'B', 'C')):
                                current: float = fuse_result.phase_currents_a[phase] * ratio
                                time: float | None = times[phase]
                                if time is not None and time > 0.0 and current > 0.0:
                                    points.append(ProtectionFaultPoint(
                                        f'{fault.name} | {device.name} phase {label} {role}', current, time,
                                        fault_index))
                                else:
                                    pass
                                if device.clearing_curve.to_list():
                                    other_time: float | None = (fuse_result.melting_times[phase] if clearing
                                                                else fuse_result.clearing_times[phase])
                                    other_role: str = 'minimum melting' if clearing else 'total clearing'
                                    if other_time is not None and other_time > 0.0 and current > 0.0:
                                        points.append(ProtectionFaultPoint(
                                            f'{fault.name} | {device.name} phase {label} {other_role}',
                                            current, other_time, fault_index))
                                    else:
                                        pass
                                else:
                                    pass
                        else:
                            relay_result: RelayFaultResult = evaluate_device_fault(driver, device, fault_index)
                            extra: float = device.breaker_time if clearing else 0.0
                            for label, current, time in (('phase', relay_result.phase_current_a, relay_result.phase_time),
                                                         ('ground', relay_result.ground_current_a, relay_result.ground_time),
                                                         ('negative sequence', relay_result.negative_current_a,
                                                          relay_result.negative_time)):
                                if time is not None and time + extra > 0.0 and current > 0.0:
                                    points.append(ProtectionFaultPoint(f'{fault.name} | {device.name} {label} {role}',
                                                                       current * ratio, time + extra, fault_index))
                                else:
                                    pass
        return points


def coordination_characteristics(primary: OvercurrentRelayDevice | FuseDevice,
                                 backup: OvercurrentRelayDevice | FuseDevice
                                 ) -> tuple[float, list[ProtectionCharacteristic]]:
    """Build trip and clearing curves on the primary device's voltage base.

    Current is referred by nominal voltage, preserving equal three-phase MVA.
    Phase and ground stages use their respective measured current magnitudes;
    the graph does not assume a relationship between them during a fault.

    :param primary: Primary device; its clearing time is shown.
    :param backup: Backup device; its trip time is shown.
    :return: Reference voltage in kV and graph characteristics.
    """
    if not isinstance(primary.device, BranchParent) or not isinstance(backup.device, BranchParent):
        raise ValueError('Both protection devices need a monitored branch')
    else:
        primary_bus = primary.device.bus_to if primary.terminal_to else primary.device.bus_from
        backup_bus = backup.device.bus_to if backup.terminal_to else backup.device.bus_from
        if (primary_bus is None or backup_bus is None or not np.isfinite(primary_bus.Vnom)
                or not np.isfinite(backup_bus.Vnom) or primary_bus.Vnom <= 0.0 or backup_bus.Vnom <= 0.0):
            raise ValueError('Both monitored terminals need a positive nominal voltage')
        else:
            reference: float = primary_bus.Vnom
            characteristics: list[ProtectionCharacteristic] = list()
            for device, voltage, clearing in ((primary, primary_bus.Vnom, True),
                                               (backup, backup_bus.Vnom, False)):
                current_scale: float = reference / voltage
                role: str = 'primary clearing' if clearing else 'backup trip'
                if isinstance(device, FuseDevice):
                    if len(device.curve.to_list()) == 0:
                        raise ValueError('Fuse time-current curve has no points: ' + device.name)
                    else:
                        validate_fuse_curves(device.curve, device.clearing_curve)
                        fuse_curve = (device.clearing_curve if clearing and device.clearing_curve.to_list()
                                      else device.curve)
                        fuse_element: OvercurrentElement = OvercurrentElement(device.rated_current, curve=fuse_curve)
                        pickup_element: OvercurrentElement | None = (OvercurrentElement(device.rated_current, curve=device.curve)
                                                                    if clearing and device.clearing_curve.to_list() else None)
                        characteristics.append(ProtectionCharacteristic(
                            f'{device.name} {role}', fuse_element, current_scale, device.delay if clearing else 0.0,
                            pickup_element, primary=clearing))
                        if device.clearing_curve.to_list():
                            other_curve = device.curve if clearing else device.clearing_curve
                            other_element: OvercurrentElement = OvercurrentElement(device.rated_current, curve=other_curve)
                            other_pickup: OvercurrentElement | None = (None if clearing else
                                OvercurrentElement(device.rated_current, curve=device.curve))
                            other_role: str = 'minimum melting' if clearing else 'total clearing'
                            characteristics.append(ProtectionCharacteristic(
                                f'{device.name} {other_role}', other_element, current_scale,
                                0.0 if clearing else device.delay, other_pickup, primary=clearing))
                        else:
                            pass
                else:
                    shots: list[tuple[int, str]] = [(0, '')]
                    if isinstance(device, RecloserDevice) and device.fast_shots == 0:
                        shots = [(0, ' delayed')]
                    elif isinstance(device, RecloserDevice):
                        shots = [(0, ' fast')]
                        if (device.fast_shots > 1 and device.fast_shots <= device.reclose_count + 1
                                and (device.phase_instantaneous > 0.0 or device.ground_instantaneous > 0.0)):
                            shots.append((1, ' fast, later shots'))
                        else:
                            pass
                        if device.fast_shots <= device.reclose_count:
                            shots.append((device.fast_shots, ' delayed'))
                        else:
                            pass
                    else:
                        pass
                    for shot, suffix in shots:
                        phase, ground = device_overcurrent_elements(device, shot)
                        for stage, element in (('phase', phase), ('ground', ground)):
                            if element is not None:
                                characteristics.append(ProtectionCharacteristic(
                                    f'{device.name} {stage}{suffix} {role}', element, current_scale,
                                    device.breaker_time if clearing else 0.0, primary=clearing))
                            else:
                                pass
                    negative: NegativeSequenceElement | None = device_negative_element(device)
                    if negative is not None:
                        characteristics.append(ProtectionCharacteristic(
                            f'{device.name} negative sequence {role}', negative, current_scale,
                            device.breaker_time if clearing else 0.0, primary=clearing))
                    else:
                        pass
            if len(characteristics) == 0:
                raise ValueError('Neither protection device has an enabled current characteristic; use Plot voltage for voltage elements')
            else:
                return reference, characteristics


def characteristic_currents(characteristics: list[ProtectionCharacteristic]) -> np.ndarray:
    """Generate logarithmic currents including both sides of every pickup step.

    :param characteristics: Curves to include in the graph.
    :return: Ascending positive reference-side currents in amperes.
    """
    points: list[float] = list()
    for characteristic in characteristics:
        points.extend(characteristic.current_points())
    if len(points) == 0:
        raise ValueError('No characteristic currents are available')
    else:
        minimum: float = min(points) / 10.0
        maximum: float = max(points) * 100.0
        samples: np.ndarray = np.geomspace(minimum, maximum, 400)
        boundaries: np.ndarray = np.asarray(points, dtype=float)
        # A point immediately before each pickup preserves the instantaneous step.
        return np.unique(np.concatenate((samples, boundaries, np.nextafter(boundaries, 0.0))))

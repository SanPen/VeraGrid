# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Evaluate overcurrent coordination from sequence short-circuit results."""

from __future__ import annotations

from collections import deque
import numpy as np

from VeraGridEngine.Simulations.ProtectionCoordination.overcurrent_relay import BranchTerminal, OvercurrentRelay
from VeraGridEngine.Simulations.ProtectionCoordination.overcurrent import OvercurrentElement, validate_reset_curve
from VeraGridEngine.Simulations.ProtectionCoordination.negative_sequence import NegativeSequenceElement
from VeraGridEngine.Simulations.ProtectionCoordination.directional_overcurrent import directional_phase_times
from VeraGridEngine.Simulations.ProtectionCoordination.distance_protection import distance_loop_results, distance_zone_times
from VeraGridEngine.Simulations.ProtectionCoordination.fuse_protection import validate_fuse_curves, fuse_total_clearing_time
from VeraGridEngine.Devices.Protection.relay_device import OvercurrentRelayDevice
from VeraGridEngine.Devices.Protection.time_voltage_curve import TimeVoltageCurve
from VeraGridEngine.Devices.Protection.fuse import FuseDevice
from VeraGridEngine.Devices.Protection.recloser import RecloserDevice
from VeraGridEngine.Devices.Branches.switch import Switch
from VeraGridEngine.Devices.Branches.line import Line
from VeraGridEngine.Devices.Branches.transformer import Transformer2W
from VeraGridEngine.Devices.Branches.winding import Winding
from VeraGridEngine.Devices.Branches.series_reactance import SeriesReactance
from VeraGridEngine.Devices.Branches.overhead_line_type import OverheadLineType
from VeraGridEngine.Devices.Branches.underground_line_type import UndergroundLineType
from VeraGridEngine.Devices.Parents.branch_parent import BranchParent
from VeraGridEngine.Devices.Substation.bus import Bus
from VeraGridEngine.enumerations import MethodShortCircuit, ProtectionTimeMode, ProtectionResetMode
from VeraGridEngine.Simulations.ShortCircuitStudies.short_circuit_driver import ShortCircuitDriver
from VeraGridEngine.Simulations.ShortCircuitStudies.short_circuit_results import ShortCircuitResults
from VeraGridEngine.Simulations.ShortCircuitStudies.study_signature import short_circuit_snapshot_signature


def sum_terminal_currents(relay: OvercurrentRelay, from_currents: tuple[np.ndarray, ...],
                          to_currents: tuple[np.ndarray, ...], fault_index: int | None = None
                          ) -> tuple[complex, ...]:
    """Sum branch terminal phasors for a direct or reconstructed measurement.

    :param relay: Mapped protection measurement.
    :param from_currents: From-terminal component arrays in per unit.
    :param to_currents: To-terminal component arrays in per unit.
    :param fault_index: Fault column, or None for a power-flow vector.
    :return: Summed component phasors in per unit.
    """
    if len(from_currents) != len(to_currents):
        raise ValueError('Terminal current components are inconsistent')
    elif fault_index is not None and fault_index < 0:
        raise ValueError('Fault index is outside the short-circuit results')
    elif not relay.measurement_available:
        return (0j,) * len(from_currents)
    else:
        sums: list[complex] = [0j] * len(from_currents)
        for index, terminal in relay.measurement_terms:
            components: tuple[np.ndarray, ...] = from_currents if terminal == BranchTerminal.FROM else to_currents
            for component, values in enumerate(components):
                if index >= values.shape[0] or (fault_index is not None and fault_index >= values.shape[1]):
                    raise ValueError('Relay branch or fault index is outside the results')
                else:
                    sums[component] += values[index] if fault_index is None else values[index, fault_index]
        if relay.invert_measurement:
            return tuple(-current for current in sums)
        else:
            return tuple(sums)


def evaluate_fuse_fault(driver: ShortCircuitDriver, fuse: FuseDevice, fault_index: int) -> FuseFaultResult:
    """Evaluate each fuse phase independently for a solved fault snapshot.

    :param driver: Completed short-circuit study.
    :param fuse: Configured fuse monitoring a branch terminal.
    :param fault_index: Fault event index.
    :return: Per-phase currents, melting and clearing times, and earliest operation.
    """
    if not fuse.active or not isinstance(fuse.device, BranchParent):
        raise ValueError('An active fuse with a monitored branch is required')
    elif not fuse.curve.to_list():
        raise ValueError('The fuse time-current curve has no points')
    else:
        validate_fuse_curves(fuse.curve, fuse.clearing_curve)
        element: OvercurrentElement = OvercurrentElement(pickup=fuse.rated_current, curve=fuse.curve)
        terminal: BranchTerminal = BranchTerminal.TO if fuse.terminal_to else BranchTerminal.FROM
        relay: OvercurrentRelay = relay_for_branch(driver, fuse.device, terminal, element, None, fuse.delay)
        measured: RelayFaultResult = evaluate_study_fault(driver, relay, fault_index)
        if driver.grid.short_circuit_event[fault_index].method == MethodShortCircuit.sequences:
            i0, i1, i2 = sum_terminal_currents(relay, (driver.results.If0, driver.results.If1, driver.results.If2),
                                               (driver.results.It0, driver.results.It1, driver.results.It2), fault_index)
            a: complex = complex(-0.5, np.sqrt(3.0) / 2.0)
            currents: tuple[complex, complex, complex] = (i0 + i1 + i2, i0 + a * a * i1 + a * i2,
                                                          i0 + a * i1 + a * a * i2)
        else:
            currents = sum_terminal_currents(relay, (driver.results.IfA, driver.results.IfB, driver.results.IfC),
                                             (driver.results.ItA, driver.results.ItB, driver.results.ItC), fault_index)
        # Fuse phases operate independently, including for nonmonotonic manufacturer curves.
        phase_currents: list[float] = list()
        phase_times: list[float | None] = list()
        clearing_times: list[float | None] = list()
        for current in currents:
            current_a: float = float(abs(current) * relay.current_base_a)
            operating_time: float | None = element.operating_time(current_a)
            phase_currents.append(current_a)
            phase_times.append(operating_time)
            clearing_times.append(fuse_total_clearing_time(fuse, current_a, operating_time))
        return FuseFaultResult(measured.phase_current_a, measured.ground_current_a,
                               tuple(phase_currents), tuple(phase_times), tuple(clearing_times), measured.current_available)


def evaluate_device_fault(driver: ShortCircuitDriver, device: OvercurrentRelayDevice,
                          fault_index: int, shot_index: int = 0) -> RelayFaultResult:
    """Evaluate a persistent definite-time relay on a solved fault.

    :param driver: Completed short-circuit study.
    :param device: Relay configured on a monitored branch.
    :param fault_index: Fault event index.
    :param shot_index: Zero-based recloser shot; ordinary relays require zero.
    :return: Relay operating result.
    """
    if not device.active or not isinstance(device.device, BranchParent):
        raise ValueError("An active relay with a monitored branch is required")
    else:
        phase: OvercurrentElement | None
        ground: OvercurrentElement | None
        phase, ground = device_overcurrent_elements(device, shot_index)
        terminal: BranchTerminal = BranchTerminal.TO if device.terminal_to else BranchTerminal.FROM
        relay: OvercurrentRelay = relay_for_branch(driver, device.device, terminal, phase, ground, device.breaker_time,
                                                   device_negative_element(device),
                                                   device.undervoltage_enabled or device.overvoltage_enabled or device.reverse_power_enabled
                                                   or device.negative_voltage_enabled or device.directional_enabled or device.distance_enabled,
                                                   require_current=(phase is not None or ground is not None or device.negative_enabled
                                                                    or device.reverse_power_enabled or device.directional_enabled
                                                                    or device.distance_enabled))
        measured: RelayFaultResult = evaluate_study_fault(driver, relay, fault_index)
        measured = apply_voltage_protection(driver, device, measured, fault_index)
        measured = apply_reverse_power_protection(driver, device, relay, measured, fault_index)
        measured = apply_directional_protection(driver, device, relay, measured, fault_index, shot_index)
        return apply_distance_protection(driver, device, relay, measured, fault_index)


def evaluate_prefault_device(driver: ShortCircuitDriver, device: OvercurrentRelayDevice | FuseDevice,
                             shot_index: int = 0) -> RelayFaultResult | FuseFaultResult:
    """Evaluate protection against the power flow of a switched, fault-free state.

    :param driver: Scenario with a converged power flow and compiled branch identities.
    :param device: Protection device in the scenario circuit.
    :param shot_index: Zero-based recloser shot.
    :return: Current magnitudes and stage times for the fault-free state.
    """
    if not device.active or not isinstance(device.device, BranchParent):
        raise ValueError('An active protection device with a monitored branch is required')
    else:
        if isinstance(device, FuseDevice):
            if not device.curve.to_list():
                raise ValueError('The fuse time-current curve has no points')
            else:
                validate_fuse_curves(device.curve, device.clearing_curve)
                phase: OvercurrentElement | None = OvercurrentElement(device.rated_current, curve=device.curve)
                ground: OvercurrentElement | None = None
                breaker_time: float = device.delay
                negative: NegativeSequenceElement | None = None
        else:
            phase, ground = device_overcurrent_elements(device, shot_index)
            breaker_time = device.breaker_time
            negative = device_negative_element(device)
        terminal: BranchTerminal = BranchTerminal.TO if device.terminal_to else BranchTerminal.FROM
        relay: OvercurrentRelay = relay_for_branch(driver, device.device, terminal, phase, ground, breaker_time, negative,
                                                   isinstance(device, OvercurrentRelayDevice) and
                                                   (device.undervoltage_enabled or device.overvoltage_enabled or device.reverse_power_enabled
                                                    or device.negative_voltage_enabled or device.directional_enabled or device.distance_enabled),
                                                   require_current=(isinstance(device, FuseDevice) or phase is not None
                                                                    or ground is not None or negative is not None
                                                                    or (isinstance(device, OvercurrentRelayDevice) and
                                                                        (device.reverse_power_enabled or device.directional_enabled
                                                                         or device.distance_enabled))))
        if driver.pf_results3ph is not None:
            currents: tuple[complex, ...] = sum_terminal_currents(
                relay, (driver.pf_results3ph.If_A, driver.pf_results3ph.If_B, driver.pf_results3ph.If_C),
                (driver.pf_results3ph.It_A, driver.pf_results3ph.It_B, driver.pf_results3ph.It_C))
        elif driver.pf_results is not None:
            current: complex = sum_terminal_currents(relay, (driver.pf_results.If,), (driver.pf_results.It,))[0]
            a: complex = complex(-0.5, np.sqrt(3.0) / 2.0)
            currents = (current, a * a * current, a * current)
        else:
            raise ValueError('The scenario does not contain a power-flow solution')
        phase_currents: tuple[float, ...] = tuple(float(abs(current) * relay.current_base_a) for current in currents)
        a = complex(-0.5, np.sqrt(3.0) / 2.0)
        negative_current: float = float(abs((currents[0] + a * a * currents[1] + a * currents[2]) / 3.0)
                                        * relay.current_base_a)
        measured: RelayFaultResult = evaluate_currents(
            relay, max(phase_currents), float(abs(sum(currents)) * relay.current_base_a), negative_current)
        if isinstance(device, FuseDevice) and phase is not None:
            melting: list[float | None] = [phase.operating_time(current) for current in phase_currents]
            clearing: list[float | None] = [fuse_total_clearing_time(device, current, time)
                                            for current, time in zip(phase_currents, melting)]
            return FuseFaultResult(measured.phase_current_a, measured.ground_current_a,
                                   phase_currents, tuple(melting), tuple(clearing), measured.current_available)
        elif isinstance(device, OvercurrentRelayDevice):
            measured = apply_voltage_protection(driver, device, measured, None)
            measured = apply_reverse_power_protection(driver, device, relay, measured, None)
            measured = apply_directional_protection(driver, device, relay, measured, None, shot_index)
            return apply_distance_protection(driver, device, relay, measured, None)
        else:
            return measured


def voltage_operating_time(curve: TimeVoltageCurve, voltage: float, undervoltage: bool,
                           pickup: float, delay: float) -> float | None:
    """Evaluate a stepped voltage characteristic or its definite-time fallback.

    :param curve: Ordered voltage thresholds and operating times.
    :param voltage: Minimum or maximum monitored phase voltage in per unit.
    :param undervoltage: True for undervoltage; False for overvoltage.
    :param pickup: Definite-time threshold when the curve is empty.
    :param delay: Definite-time delay in seconds.
    :return: Operating time, or None when the element is below pickup.
    """
    points: list[list[float]] = curve.to_list()
    if len(points) == 0:
        if (undervoltage and voltage < pickup) or (not undervoltage and voltage > pickup):
            return delay
        else:
            return None
    else:
        thresholds: list[float] = [point[0] for point in points]
        # OpenDSS selects the first threshold strictly beyond the measured voltage.
        index: int = int(np.searchsorted(thresholds, voltage, side='right' if undervoltage else 'left'))
        if undervoltage and index < len(points):
            return points[index][1]
        elif not undervoltage and index > 0:
            return points[index - 1][1]
        else:
            return None


def apply_voltage_protection(driver: ShortCircuitDriver, device: OvercurrentRelayDevice,
                             measured: RelayFaultResult, fault_index: int | None) -> RelayFaultResult:
    """Evaluate definite-time voltage elements at the monitored branch terminal.

    :param driver: Solved study or switched prefault scenario.
    :param device: Relay and voltage settings.
    :param measured: Existing current-element results.
    :param fault_index: Fault column, or None for prefault voltages.
    :return: Updated relay result.
    """
    if not device.undervoltage_enabled and not device.overvoltage_enabled and not device.negative_voltage_enabled:
        return measured
    elif not isinstance(device.device, BranchParent):
        raise ValueError("The relay requires a monitored branch")
    else:
        bus: Bus | None = device.device.bus_to if device.terminal_to else device.device.bus_from
        if bus not in driver.grid.buses:
            raise ValueError("The monitored terminal must belong to the studied grid")
        else:
            index: int = driver.grid.buses.index(bus)
            a: complex = complex(-0.5, np.sqrt(3.0) / 2.0)
            if fault_index is None and driver.pf_results3ph is not None:
                voltages: tuple[complex, ...] = (driver.pf_results3ph.voltage_A[index],
                                                  driver.pf_results3ph.voltage_B[index],
                                                  driver.pf_results3ph.voltage_C[index])
            elif fault_index is None and driver.pf_results is not None:
                v1: complex = driver.pf_results.voltage[index]
                voltages = (v1, a * a * v1, a * v1)
            elif fault_index is not None and driver.grid.short_circuit_event[fault_index].method == MethodShortCircuit.phases:
                voltages = (driver.results.voltageA[index, fault_index], driver.results.voltageB[index, fault_index],
                            driver.results.voltageC[index, fault_index])
            elif fault_index is not None:
                v0: complex = driver.results.voltage0[index, fault_index]
                v1 = driver.results.voltage1[index, fault_index]
                v2: complex = driver.results.voltage2[index, fault_index]
                voltages = (v0 + v1 + v2, v0 + a * a * v1 + a * v2, v0 + a * v1 + a * a * v2)
            else:
                raise ValueError("The scenario does not contain a power-flow solution")
            if not all(np.isfinite(voltage) for voltage in voltages):
                raise ValueError("The monitored terminal has non-finite voltages")
            else:
                measured.minimum_voltage_pu = float(min(abs(voltage) for voltage in voltages))
                measured.maximum_voltage_pu = float(max(abs(voltage) for voltage in voltages))
                if device.negative_voltage_enabled:
                    measured.negative_voltage_pu = float(abs((voltages[0] + a * a * voltages[1]
                                                              + a * voltages[2]) / 3.0))
                    measured.negative_voltage_time = (device.negative_voltage_delay
                                                       if measured.negative_voltage_pu >= device.negative_voltage_pickup
                                                       else None)
                else:
                    pass
                measured.undervoltage_time = (voltage_operating_time(
                    device.undervoltage_curve, measured.minimum_voltage_pu, True,
                    device.undervoltage_pickup, device.undervoltage_delay) if device.undervoltage_enabled else None)
                measured.overvoltage_time = (voltage_operating_time(
                    device.overvoltage_curve, measured.maximum_voltage_pu, False,
                    device.overvoltage_pickup, device.overvoltage_delay) if device.overvoltage_enabled else None)
                times: list[float] = [time for time in (measured.phase_time, measured.ground_time,
                                      measured.negative_time, measured.undervoltage_time, measured.overvoltage_time,
                                      measured.negative_voltage_time)
                                      if time is not None]
                measured.clearing_time = min(times) + device.breaker_time if times else None
                return measured


def terminal_phase_phasors(driver: ShortCircuitDriver, device: OvercurrentRelayDevice,
                           relay: OvercurrentRelay, fault_index: int | None
                           ) -> tuple[tuple[complex, ...], tuple[complex, ...]]:
    """Return monitored terminal voltage and current phasors in per unit.

    :param driver: Solved short-circuit or power-flow scenario.
    :param device: Relay and monitored terminal.
    :param relay: Study branch mapping and current polarity.
    :param fault_index: Fault column, or None for power-flow phasors.
    :return: Phase voltage and current phasor tuples.
    """
    if not isinstance(device.device, BranchParent):
        raise ValueError('The relay requires a monitored branch')
    elif not relay.measurement_available:
        raise ValueError('The monitored terminal current is unavailable')
    else:
        pass
    bus: Bus | None = device.device.bus_to if device.terminal_to else device.device.bus_from
    if bus not in driver.grid.buses:
        raise ValueError('The monitored terminal must belong to the studied grid')
    else:
        bus_index: int = driver.grid.buses.index(bus)
        a: complex = complex(-0.5, np.sqrt(3.0) / 2.0)
        if fault_index is None and driver.pf_results3ph is not None:
            voltages: tuple[complex, ...] = (driver.pf_results3ph.voltage_A[bus_index],
                                              driver.pf_results3ph.voltage_B[bus_index],
                                              driver.pf_results3ph.voltage_C[bus_index])
            currents: tuple[complex, ...] = sum_terminal_currents(
                relay, (driver.pf_results3ph.If_A, driver.pf_results3ph.If_B, driver.pf_results3ph.If_C),
                (driver.pf_results3ph.It_A, driver.pf_results3ph.It_B, driver.pf_results3ph.It_C))
        elif fault_index is None and driver.pf_results is not None:
            v1: complex = driver.pf_results.voltage[bus_index]
            i1: complex = sum_terminal_currents(relay, (driver.pf_results.If,), (driver.pf_results.It,))[0]
            voltages = (v1, a * a * v1, a * v1)
            currents = (i1, a * a * i1, a * i1)
        elif fault_index is not None and driver.grid.short_circuit_event[fault_index].method == MethodShortCircuit.phases:
            voltages = (driver.results.voltageA[bus_index, fault_index], driver.results.voltageB[bus_index, fault_index],
                        driver.results.voltageC[bus_index, fault_index])
            currents = sum_terminal_currents(relay, (driver.results.IfA, driver.results.IfB, driver.results.IfC),
                                              (driver.results.ItA, driver.results.ItB, driver.results.ItC), fault_index)
        elif fault_index is not None:
            v0: complex = driver.results.voltage0[bus_index, fault_index]
            v1 = driver.results.voltage1[bus_index, fault_index]
            v2: complex = driver.results.voltage2[bus_index, fault_index]
            voltages = (v0 + v1 + v2, v0 + a * a * v1 + a * v2, v0 + a * v1 + a * a * v2)
            i0, i1, i2 = sum_terminal_currents(
                relay, (driver.results.If0, driver.results.If1, driver.results.If2),
                (driver.results.It0, driver.results.It1, driver.results.It2), fault_index)
            currents = (i0 + i1 + i2, i0 + a * a * i1 + a * i2, i0 + a * i1 + a * a * i2)
        else:
            raise ValueError('The scenario does not contain a power-flow solution')
        if not all(np.isfinite(value) for value in voltages + currents):
            raise ValueError('The monitored terminal has non-finite phasors')
        else:
            return voltages, currents


def apply_reverse_power_protection(driver: ShortCircuitDriver, device: OvercurrentRelayDevice,
                                   relay: OvercurrentRelay, measured: RelayFaultResult,
                                   fault_index: int | None) -> RelayFaultResult:
    """Evaluate terminal active power flowing out of the monitored equipment.

    :param driver: Solved fault or switched power-flow scenario.
    :param device: Relay settings and original monitored terminal.
    :param relay: Study branch mapping.
    :param measured: Existing operating result.
    :param fault_index: Fault column, or None for the power-flow state.
    :return: Result including power and reverse-power timing.
    """
    if not device.reverse_power_enabled:
        return measured
    else:
        voltages: tuple[complex, ...]
        currents: tuple[complex, ...]
        voltages, currents = terminal_phase_phasors(driver, device, relay, fault_index)
        measured.active_power_kw = float(sum((voltage * np.conj(current)).real
                                             for voltage, current in zip(voltages, currents))
                                         * driver.grid.Sbase * 1000.0 / 3.0)
        measured.reverse_power_time = (device.reverse_power_delay
                                       if measured.active_power_kw < -device.reverse_power_pickup else None)
        if measured.reverse_power_time is not None:
            clearing: float = measured.reverse_power_time + device.breaker_time
            measured.clearing_time = (clearing if measured.clearing_time is None
                                      else min(measured.clearing_time, clearing))
        else:
            pass
        return measured


def apply_directional_protection(driver: ShortCircuitDriver, device: OvercurrentRelayDevice,
                                 relay: OvercurrentRelay, measured: RelayFaultResult,
                                 fault_index: int | None, shot_index: int) -> RelayFaultResult:
    """Evaluate independent directional phase elements on the solved terminal.

    :param driver: Solved fault or power-flow scenario.
    :param device: Relay settings.
    :param relay: Study terminal mapping.
    :param measured: Other evaluated relay elements.
    :param fault_index: Fault column, or None for power flow.
    :param shot_index: Current recloser shot.
    :return: Result including directional phase currents and times.
    """
    if not device.directional_enabled:
        return measured
    else:
        voltages: tuple[complex, ...]
        currents: tuple[complex, ...]
        voltages, currents = terminal_phase_phasors(driver, device, relay, fault_index)
        measured.directional_currents_a = tuple(float(abs(current) * relay.current_base_a) for current in currents)
        measured.directional_times = directional_phase_times(device, voltages, currents, relay.current_base_a, shot_index)
        times: list[float] = [time for time in measured.directional_times if time is not None]
        if times:
            clearing: float = min(times) + device.breaker_time
            measured.clearing_time = clearing if measured.clearing_time is None else min(clearing, measured.clearing_time)
        else:
            pass
        return measured


def apply_distance_protection(driver: ShortCircuitDriver, device: OvercurrentRelayDevice,
                              relay: OvercurrentRelay, measured: RelayFaultResult,
                              fault_index: int | None) -> RelayFaultResult:
    """Evaluate ground and phase distance loops on the monitored terminal.

    :param driver: Solved fault or power-flow scenario.
    :param device: Relay settings.
    :param relay: Study terminal mapping.
    :param measured: Other evaluated relay elements.
    :param fault_index: Fault column, or None for power flow.
    :return: Result including distance loop impedances and trip times.
    """
    if not device.distance_enabled:
        return measured
    elif not isinstance(device.device, BranchParent):
        raise ValueError('The relay requires a monitored branch')
    else:
        bus: Bus | None = device.device.bus_to if device.terminal_to else device.device.bus_from
        if bus is None or bus.Vnom <= 0.0 or driver.grid.Sbase <= 0.0:
            raise ValueError('Distance protection needs positive terminal voltage and power bases')
        else:
            voltages: tuple[complex, ...]
            currents: tuple[complex, ...]
            voltages, currents = terminal_phase_phasors(driver, device, relay, fault_index)
            measured.distance_impedances, measured.distance_times = distance_loop_results(
                device, voltages, currents, bus.Vnom * bus.Vnom / driver.grid.Sbase, relay.current_base_a)
            measured.distance_zone2_times = distance_zone_times(
                device, measured.distance_impedances, device.distance_zone2_enabled, device.distance_zone2_phase_reach,
                device.distance_zone2_ground_reach, device.distance_zone2_reverse, device.distance_zone2_delay,
                device.distance_zone2_characteristic)
            measured.distance_zone3_times = distance_zone_times(
                device, measured.distance_impedances, device.distance_zone3_enabled, device.distance_zone3_phase_reach,
                device.distance_zone3_ground_reach, device.distance_zone3_reverse, device.distance_zone3_delay,
                device.distance_zone3_characteristic)
            times: list[float] = [time for zone in (measured.distance_times, measured.distance_zone2_times,
                                                   measured.distance_zone3_times) for time in zone if time is not None]
            if times:
                clearing: float = min(times) + device.breaker_time
                measured.clearing_time = clearing if measured.clearing_time is None else min(clearing, measured.clearing_time)
            else:
                pass
            return measured


def device_negative_element(device: OvercurrentRelayDevice) -> NegativeSequenceElement | None:
    """Build an enabled negative-sequence element from a persistent relay.

    :param device: Relay settings.
    :return: Element or None when disabled.
    """
    if device.negative_enabled:
        return NegativeSequenceElement(device.negative_pickup, device.negative_base_current,
                                       device.negative_i2t, device.negative_delay)
    else:
        return None


def device_overcurrent_elements(device: OvercurrentRelayDevice, shot_index: int = 0
                                 ) -> tuple[OvercurrentElement | None, OvercurrentElement | None]:
    """Build the configured phase and ground elements for one operating shot.

    :param device: Relay or recloser whose settings are used.
    :param shot_index: Zero-based operating shot.
    :return: Phase and ground elements, or None for disabled stages.
    """
    if shot_index < 0 or (not isinstance(device, RecloserDevice) and shot_index != 0):
        raise ValueError('Invalid relay shot index')
    elif isinstance(device, RecloserDevice) and shot_index > device.reclose_count:
        raise ValueError('Recloser shot index exceeds the configured shot count')
    else:
        if isinstance(device, RecloserDevice) and device.fast_shots > device.reclose_count + 1:
            raise ValueError('Fast shots cannot exceed the total number of shots')
        else:
            pass
        if isinstance(device, RecloserDevice) and shot_index >= device.fast_shots:
            phase_curve = device.phase_delayed_curve
            ground_curve = device.ground_delayed_curve
            phase_multiplier: float = device.phase_delayed_multiplier
            ground_multiplier: float = device.ground_delayed_multiplier
        else:
            phase_curve = device.phase_curve
            ground_curve = device.ground_curve
            phase_multiplier = device.phase_time_multiplier
            ground_multiplier = device.ground_time_multiplier
        if (not np.isfinite(device.phase_instantaneous) or not np.isfinite(device.ground_instantaneous)
                or device.phase_instantaneous < 0.0 or device.ground_instantaneous < 0.0):
            raise ValueError("Instantaneous pickup must be nonnegative")
        elif device.phase_enabled and device.phase_mode == ProtectionTimeMode.Inverse and not phase_curve.to_list():
            raise ValueError("Phase inverse-time curve has no points")
        elif device.ground_enabled and device.ground_mode == ProtectionTimeMode.Inverse and not ground_curve.to_list():
            raise ValueError("Ground inverse-time curve has no points")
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
        else:
            pass
        if device.phase_enabled and device.phase_reset_mode == ProtectionResetMode.Electromechanical:
            validate_reset_curve(device.phase_reset_curve)
        else:
            pass
        if device.ground_enabled and device.ground_reset_mode == ProtectionResetMode.Electromechanical:
            validate_reset_curve(device.ground_reset_curve)
        else:
            pass
        phase: OvercurrentElement | None = (OvercurrentElement(
            device.phase_pickup, curve=phase_curve if device.phase_mode == ProtectionTimeMode.Inverse else None,
            time_multiplier=phase_multiplier,
            definite_time=device.phase_delay if device.phase_mode == ProtectionTimeMode.Definite else None,
            instantaneous_pickup=device.phase_instantaneous if device.phase_instantaneous > 0.0 and shot_index == 0 else None,
            inverse_type=(device.phase_mode if device.phase_mode not in (ProtectionTimeMode.Definite, ProtectionTimeMode.Inverse) else None))
                                             if device.phase_enabled else None)
        ground: OvercurrentElement | None = (OvercurrentElement(
            device.ground_pickup, curve=ground_curve if device.ground_mode == ProtectionTimeMode.Inverse else None,
            time_multiplier=ground_multiplier,
            definite_time=device.ground_delay if device.ground_mode == ProtectionTimeMode.Definite else None,
            instantaneous_pickup=device.ground_instantaneous if device.ground_instantaneous > 0.0 and shot_index == 0 else None,
            inverse_type=(device.ground_mode if device.ground_mode not in (ProtectionTimeMode.Definite, ProtectionTimeMode.Inverse) else None))
                                              if device.ground_enabled else None)
        return phase, ground


def is_reduced_protection_branch(branch: BranchParent) -> bool:
    """Determine whether compilation collapses an active monitored branch.

    :param branch: Branch from the studied snapshot.
    :return: True when its own current cannot be recovered from the branch result.
    """
    if isinstance(branch, Switch) and not all((branch.phase_a_closed, branch.phase_b_closed, branch.phase_c_closed)):
        return False
    elif branch.reducible:
        return True
    elif isinstance(branch, Line) and isinstance(branch.template, (OverheadLineType, UndergroundLineType)):
        return False
    elif isinstance(branch, (Line, Transformer2W, Winding, SeriesReactance, Switch)):
        return branch.R == 0.0 and branch.X == 0.0
    else:
        return False


def reduced_switch_monitor(driver: ShortCircuitDriver, switch: Switch
                           ) -> tuple[tuple[tuple[BranchParent, BranchTerminal], ...], BranchTerminal] | None:
    """Find boundary terminals whose currents sum to the ideal switch current.

    Removing the switch must separate the reduced-branch graph. Kirchhoff's law
    then applies to either resulting component without injections or faults,
    provided every non-reduced boundary current is available.

    :param driver: Fault study on the current circuit.
    :param switch: Closed, reduced switch to monitor.
    :return: Boundary terminals and the switch side they surround, or None when ambiguous.
    """
    measured_branches: set[BranchParent] = set(driver.grid.get_branches(add_hvdc=False, add_vsc=False, add_switch=True))
    connected_branches = driver.grid.get_branches(add_hvdc=True, add_vsc=True, add_switch=True)
    if (switch.bus_from is None or switch.bus_to is None or switch.bus_from is switch.bus_to
            or not np.isclose(switch.bus_from.Vnom, switch.bus_to.Vnom, rtol=1e-9, atol=0.0)):
        return None
    else:
        pass
    # Index connections once so an ideal chain does not scan the entire grid at every bus.
    incident: dict[Bus, list[BranchParent]] = dict()
    for branch in connected_branches:
        if branch.active and branch is not switch:
            for endpoint in (branch.bus_from, branch.bus_to):
                if endpoint is not None:
                    neighbors: list[BranchParent] | None = incident.get(endpoint, None)
                    if neighbors is None:
                        incident[endpoint] = list((branch,))
                    else:
                        neighbors.append(branch)
                else:
                    pass
        else:
            pass
    injected_buses: set[Bus] = set()
    for group in driver.grid.get_injection_devices_lists():
        for injection in group:
            if injection.active and injection.bus is not None:
                injected_buses.add(injection.bus)
            else:
                pass
    fault_buses: set[Bus] = set(event.device for event in driver.grid.short_circuit_event
                                 if isinstance(event.device, Bus))
    for start, opposite in ((switch.bus_from, switch.bus_to), (switch.bus_to, switch.bus_from)):
        visited: set[Bus] = {start}
        pending: deque[Bus] = deque([start])
        boundary: list[tuple[BranchParent, BranchTerminal]] = list()
        valid: bool = True
        while pending and valid:
            bus: Bus = pending.popleft()
            if (bus is opposite or bus.is_slack or not np.isclose(bus.Vnom, start.Vnom, rtol=1e-9, atol=0.0)
                    or bus in fault_buses or bus in injected_buses):
                valid = False
            else:
                pass
            # Sum currents at every non-reduced terminal in this ideal component.
            for branch in incident.get(bus, list()):
                if (branch not in measured_branches
                      or not isinstance(branch, (Line, Transformer2W, Winding, SeriesReactance, Switch))
                      or branch.bus_from is branch.bus_to):
                    valid = False
                elif is_reduced_protection_branch(branch):
                    other: Bus | None = branch.bus_to if branch.bus_from is bus else branch.bus_from
                    if other is None:
                        valid = False
                    elif other not in visited:
                        visited.add(other)
                        pending.append(other)
                    else:
                        pass
                else:
                    boundary.append((branch, BranchTerminal.FROM if branch.bus_from is bus else BranchTerminal.TO))
        if valid and any(branch.bus_from in visited and branch.bus_to in visited for branch, terminal in boundary):
            # Results for finite branches collapsed onto one bus are not reliable terminal currents.
            valid = False
        else:
            pass
        if valid and boundary:
            return tuple(boundary), BranchTerminal.FROM if start is switch.bus_from else BranchTerminal.TO
        else:
            pass
    return None


def relay_for_branch(driver: ShortCircuitDriver, branch: BranchParent, terminal: BranchTerminal,
                     phase: OvercurrentElement | None, ground: OvercurrentElement | None,
                     breaker_time: float = 0.0, negative: NegativeSequenceElement | None = None,
                     allow_no_current: bool = False, require_current: bool = True) -> OvercurrentRelay:
    """Map a branch object to a completed short-circuit study and its current base.

    :param driver: Completed sequence short-circuit driver.
    :param branch: Monitored branch belonging to the studied circuit.
    :param terminal: Terminal where the current is measured.
    :param phase: Phase element, if enabled.
    :param ground: Ground element, if enabled.
    :param breaker_time: Breaker clearing time in seconds.
    :param negative: Negative-sequence element, if enabled.
    :param allow_no_current: Permit a voltage- or power-only relay.
    :param require_current: Whether a valid current measurement is required.
    :return: Relay mapped to the study's branch ordering.
    """
    # A modified network or failed study cannot be mapped safely to the original circuit.
    if (driver.logger.has_errors() or len(driver.results.bus_fault_study) != 1
            or driver.results.bus_fault_study[0] != 1):
        raise ValueError("A successful bus-fault short-circuit study is required")
    else:
        branches: list[BranchParent] = driver.grid.get_branches(add_hvdc=False, add_vsc=False, add_switch=True)
        branch_ids: list[str] = [item.idtag for item in branches]
        if list(driver.results.branch_idtags) != branch_ids or len(set(branch_ids)) != len(branch_ids):
            raise ValueError("Short-circuit branch ordering cannot be established unambiguously")
        elif branch not in branches or not branch.active:
            raise ValueError("The monitored branch must be active and belong to the studied grid")
        elif not isinstance(terminal, BranchTerminal):
            raise ValueError("A valid branch terminal is required")
        elif not require_current and (phase is not None or ground is not None or negative is not None):
            raise ValueError('Current protection requires an available current measurement')
        else:
            bus = branch.bus_from if terminal == BranchTerminal.FROM else branch.bus_to
            if bus is None or not np.isfinite(bus.Vnom) or bus.Vnom <= 0.0:
                raise ValueError("The monitored terminal requires a positive nominal voltage")
            else:
                measured_branch: BranchParent = branch
                measured_terminal: BranchTerminal = terminal
                measurement_terms: tuple[tuple[int, BranchTerminal], ...] | None = None
                invert_measurement: bool = False
                measurement_available: bool = True
                if isinstance(branch, Switch) and is_reduced_protection_branch(branch):
                    equivalent = reduced_switch_monitor(driver, branch)
                    if equivalent is None and require_current:
                        raise ValueError('Cannot determine current through a reduced switch; monitor an '
                                         'unambiguous branch or use a finite-impedance non-reduced switch')
                    elif equivalent is None:
                        measurement_available = False
                    else:
                        boundary, boundary_side = equivalent
                        measured_branch, measured_terminal = boundary[0]
                        measurement_terms = tuple((branches.index(neighbor), end) for neighbor, end in boundary)
                        # KCL negates the boundary sum at the same switch terminal.
                        invert_measurement = boundary_side == terminal
                elif is_reduced_protection_branch(branch) and require_current:
                    raise ValueError('Cannot determine current through a reduced branch')
                elif is_reduced_protection_branch(branch):
                    measurement_available = False
                else:
                    pass
                base_a: float = driver.grid.Sbase * 1000.0 / (np.sqrt(3.0) * bus.Vnom)
                return OvercurrentRelay(branch.name, branches.index(measured_branch), measured_terminal, base_a,
                                        phase, ground, breaker_time, negative, measurement_terms, allow_no_current,
                                        invert_measurement, measurement_available)


def evaluate_study_fault(driver: ShortCircuitDriver, relay: OvercurrentRelay, fault_index: int) -> RelayFaultResult:
    """Evaluate a mapped relay against a fault from a completed study.

    :param driver: Completed short-circuit study.
    :param relay: Relay mapped to this study.
    :param fault_index: Fault event index.
    :return: Relay operating result.
    """
    # The VSC sequence solver does not provide all sequence components.
    if (driver.logger.has_errors() or len(driver.results.bus_fault_study) != 1
            or driver.results.bus_fault_study[0] != 1):
        raise ValueError("A successful bus-fault short-circuit study is required")
    elif (len(driver.results.snapshot_signature) != 1 or not driver.results.snapshot_signature[0]
          or driver.results.snapshot_signature[0] != short_circuit_snapshot_signature(driver.grid)):
        raise ValueError("Electrical snapshot changed since the short-circuit study; run the study again")
    elif fault_index < 0 or fault_index >= len(driver.grid.short_circuit_event):
        raise ValueError("Fault index is outside the study")
    elif list(driver.results.fault_idtags) != [event.idtag for event in driver.grid.short_circuit_event]:
        raise ValueError("Fault events changed since the short-circuit study")
    elif driver.grid.short_circuit_event[fault_index].device not in driver.grid.buses:
        raise ValueError("The fault must refer to a bus in the studied circuit")
    elif (len(driver.results.fault_solved) != len(driver.grid.short_circuit_event)
          or driver.results.fault_solved[fault_index] != 1):
        raise ValueError("The fault does not contain a verified solved result")
    elif driver.grid.short_circuit_event[fault_index].method == MethodShortCircuit.sequences:
        if (len(driver.results.sequence_prefault_signature) != 1
                or driver.results.sequence_prefault_signature[0] != short_circuit_snapshot_signature(
                    driver.grid, include_faults=False)):
            raise ValueError('Prefault power flow is missing or stale; rerun power flow and short circuit')
        else:
            return evaluate_sequence_fault(relay, driver.results, fault_index)
    elif driver.grid.short_circuit_event[fault_index].method == MethodShortCircuit.phases:
        if (len(driver.results.phase_prefault_signature) != 1
                or driver.results.phase_prefault_signature[0] != short_circuit_snapshot_signature(
                    driver.grid, include_faults=False)):
            raise ValueError('Prefault power flow is missing or stale; rerun power flow and short circuit')
        else:
            return evaluate_phase_fault(relay, driver.results, fault_index)
    else:
        raise ValueError("The selected short-circuit method does not provide all required currents")


class RelayFaultResult:
    """Currents and earliest clearing time for one relay and one fault."""

    __slots__ = ("phase_current_a", "ground_current_a", "phase_time", "ground_time", "clearing_time",
                 "negative_current_a", "negative_time", "minimum_voltage_pu", "maximum_voltage_pu",
                 "undervoltage_time", "overvoltage_time", "active_power_kw", "reverse_power_time",
                 "negative_voltage_pu", "negative_voltage_time", "directional_currents_a", "directional_times",
                 "distance_impedances", "distance_times", "distance_zone2_times", "distance_zone3_times", "current_available")

    def __init__(self, phase_current_a: float, ground_current_a: float, phase_time: float | None,
                 ground_time: float | None, clearing_time: float | None,
                 negative_current_a: float = 0.0, negative_time: float | None = None,
                 current_available: bool = True) -> None:
        """Store evaluated currents and times.

        :param phase_current_a: Largest phase current in amperes.
        :param ground_current_a: Residual current in amperes.
        :param phase_time: Phase operating time in seconds, or None.
        :param ground_time: Ground operating time in seconds, or None.
        :param clearing_time: Earliest operating time plus breaker time, or None.
        :param negative_current_a: Negative-sequence current in amperes.
        :param negative_time: Negative-sequence operating time, or None.
        :param current_available: Whether current measurements are available.
        :return: None.
        """
        self.current_available: bool = current_available
        self.phase_current_a: float = phase_current_a
        self.ground_current_a: float = ground_current_a
        self.phase_time: float | None = phase_time
        self.ground_time: float | None = ground_time
        self.clearing_time: float | None = clearing_time
        self.negative_current_a: float = negative_current_a
        self.negative_time: float | None = negative_time
        self.minimum_voltage_pu: float | None = None
        self.maximum_voltage_pu: float | None = None
        self.undervoltage_time: float | None = None
        self.overvoltage_time: float | None = None
        self.active_power_kw: float | None = None
        self.reverse_power_time: float | None = None
        self.negative_voltage_pu: float | None = None
        self.negative_voltage_time: float | None = None
        self.directional_currents_a: tuple[float, ...] = tuple()
        self.directional_times: tuple[float | None, ...] = (None, None, None)
        self.distance_impedances: tuple[complex | None, ...] = (None, None, None, None, None, None)
        self.distance_times: tuple[float | None, ...] = (None, None, None, None, None, None)
        self.distance_zone2_times: tuple[float | None, ...] = (None, None, None, None, None, None)
        self.distance_zone3_times: tuple[float | None, ...] = (None, None, None, None, None, None)


class FuseFaultResult(RelayFaultResult):
    """Independent phase operations for a single, unchanged fault snapshot."""

    __slots__ = ('phase_currents_a', 'melting_times', 'clearing_times')

    def __init__(self, phase_current_a: float, ground_current_a: float,
                 phase_currents_a: tuple[float, ...], melting_times: tuple[float | None, ...],
                 clearing_times: tuple[float | None, ...], current_available: bool = True) -> None:
        """Record all three phase predictions and the first operation.

        :param phase_current_a: Largest phase current in amperes.
        :param ground_current_a: Residual current in amperes.
        :param phase_currents_a: Phase A, B and C currents in amperes.
        :param melting_times: Phase melting times, or None below pickup.
        :param clearing_times: Phase clearing times, including additional delay.
        :param current_available: Whether current measurements are available.
        :return: None.
        """
        operating: list[float] = [time for time in melting_times if time is not None]
        clearing: list[float] = [time for time in clearing_times if time is not None]
        RelayFaultResult.__init__(self, phase_current_a, ground_current_a,
                                  min(operating) if operating else None, None,
                                  min(clearing) if clearing else None, current_available=current_available)
        self.phase_currents_a: tuple[float, ...] = phase_currents_a
        self.melting_times: tuple[float | None, ...] = melting_times
        self.clearing_times: tuple[float | None, ...] = clearing_times


def evaluate_sequence_fault(relay: OvercurrentRelay, results: ShortCircuitResults,
                            fault_index: int) -> RelayFaultResult:
    """Evaluate a relay using sequence currents from one solved fault.

    The caller must provide a successfully solved sequence-domain fault and a branch
    index in the results' compiled ordering. Phase-domain faults are not supported.

    :param relay: Relay settings and terminal mapping.
    :param results: Sequence-domain short-circuit results in per unit.
    :param fault_index: Column of the fault in the results.
    :return: Currents and operating and clearing times.
    """
    # Reject out-of-range columns explicitly; negative indices would select the wrong fault.
    i0, i1, i2 = sum_terminal_currents(relay, (results.If0, results.If1, results.If2),
                                       (results.It0, results.It1, results.It2), fault_index)

    # Convert sequence phasors to phase currents before comparing phase elements.
    a: complex = complex(-0.5, np.sqrt(3.0) / 2.0)
    phase_current: float = float(max(abs(i0 + i1 + i2), abs(i0 + a * a * i1 + a * i2),
                                     abs(i0 + a * i1 + a * a * i2)) * relay.current_base_a)
    ground_current: float = float(abs(3.0 * i0) * relay.current_base_a)
    return evaluate_currents(relay, phase_current, ground_current, float(abs(i2) * relay.current_base_a))


def evaluate_phase_fault(relay: OvercurrentRelay, results: ShortCircuitResults,
                         fault_index: int) -> RelayFaultResult:
    """Evaluate phase and residual currents from a phase-domain fault.

    :param relay: Relay settings and terminal mapping.
    :param results: Phase-domain short-circuit results in per unit.
    :param fault_index: Fault column in the results.
    :return: Currents and operating and clearing times.
    """
    ia, ib, ic = sum_terminal_currents(relay, (results.IfA, results.IfB, results.IfC),
                                       (results.ItA, results.ItB, results.ItC), fault_index)
    # Sum phase phasors, not magnitudes, to obtain the residual current.
    phase_current: float = float(max(abs(ia), abs(ib), abs(ic)) * relay.current_base_a)
    ground_current: float = float(abs(ia + ib + ic) * relay.current_base_a)
    a: complex = complex(-0.5, np.sqrt(3.0) / 2.0)
    negative_current: float = float(abs((ia + a * a * ib + a * ic) / 3.0) * relay.current_base_a)
    return evaluate_currents(relay, phase_current, ground_current, negative_current)


def evaluate_currents(relay: OvercurrentRelay, phase_current: float, ground_current: float,
                      negative_current: float = 0.0) -> RelayFaultResult:
    """Evaluate the configured elements at measured current magnitudes.

    :param relay: Relay settings.
    :param phase_current: Largest phase current in amperes.
    :param ground_current: Residual current in amperes.
    :param negative_current: Negative-sequence current in amperes.
    :return: Operating and clearing result.
    """
    phase_time: float | None = relay.phase.operating_time(phase_current) if relay.phase is not None else None
    ground_time: float | None = relay.ground.operating_time(ground_current) if relay.ground is not None else None
    negative_time: float | None = (relay.negative.operating_time(negative_current)
                                   if relay.negative is not None else None)

    # Only actual operations contribute to the earliest breaker clearing time.
    if phase_time is None:
        operation_time: float | None = ground_time
    elif ground_time is None:
        operation_time = phase_time
    else:
        operation_time = min(phase_time, ground_time)
    if negative_time is not None:
        operation_time = negative_time if operation_time is None else min(operation_time, negative_time)
    else:
        pass
    clearing_time: float | None = None if operation_time is None else operation_time + relay.breaker_time
    if relay.measurement_available:
        return RelayFaultResult(phase_current, ground_current, phase_time, ground_time, clearing_time,
                                negative_current, negative_time)
    else:
        return RelayFaultResult(0.0, 0.0, phase_time, ground_time, clearing_time,
                                0.0, negative_time, current_available=False)


def coordination_primary_clearing_time(primary: RelayFaultResult) -> float | None:
    """Return the conservative primary clearing time for an unchanged fault.

    A fuse can have different clearing times on its individual poles. The
    last predicted pole clearing provides a conservative cross-phase fallback.

    :param primary: Primary protection result.
    :return: Last predicted fuse-pole clearing or relay breaker clearing time.
    """
    if isinstance(primary, FuseFaultResult):
        clearing_times: list[float] = [time for time in primary.clearing_times if time is not None]
        return max(clearing_times) if clearing_times else None
    else:
        return primary.clearing_time


def coordination_backup_operating_time(backup: RelayFaultResult) -> float | None:
    """Return the earliest backup relay trip or fuse melting time.

    :param backup: Backup protection result.
    :return: Earliest operating time, or None below pickup.
    """
    if backup.phase_time is None:
        backup_time: float | None = backup.ground_time
    elif backup.ground_time is None:
        backup_time = backup.phase_time
    else:
        backup_time = min(backup.phase_time, backup.ground_time)
    if backup.negative_time is not None:
        backup_time = backup.negative_time if backup_time is None else min(backup_time, backup.negative_time)
    else:
        pass
    for other_time in (backup.undervoltage_time, backup.overvoltage_time, backup.reverse_power_time,
                       backup.negative_voltage_time):
        if other_time is not None:
            backup_time = other_time if backup_time is None else min(backup_time, other_time)
        else:
            pass
    for directional_time in backup.directional_times:
        if directional_time is not None:
            backup_time = directional_time if backup_time is None else min(backup_time, directional_time)
        else:
            pass
    for zone in (backup.distance_times, backup.distance_zone2_times, backup.distance_zone3_times):
        for distance_time in zone:
            if distance_time is not None:
                backup_time = distance_time if backup_time is None else min(backup_time, distance_time)
            else:
                pass
    return backup_time


def coordination_margin(primary: RelayFaultResult, backup: RelayFaultResult) -> float | None:
    """Return backup operation time minus conservative primary clearing time.

    This is a conservative cross-phase comparison; matching fuse-pole
    grading is performed by the coordination driver when phase identity is
    known. Fuse poles are evaluated against the original, unchanged fault. A
    network-aware sequence is required to account for current redistribution
    as individual poles open.

    :param primary: Primary relay result.
    :param backup: Backup relay result.
    :return: Margin in seconds, or None if either relay did not operate.
    """
    backup_time: float | None = coordination_backup_operating_time(backup)
    primary_time: float | None = coordination_primary_clearing_time(primary)
    if primary_time is None or backup_time is None:
        return None
    else:
        return backup_time - primary_time

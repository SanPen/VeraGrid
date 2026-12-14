# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Event-driven relay trips with steady-state fault recalculation."""

from enum import Enum
import math

from VeraGridEngine.Devices.Branches.switch import Switch
from VeraGridEngine.Devices.Parents.branch_parent import BranchParent
from VeraGridEngine.Devices.Substation.bus import Bus
from VeraGridEngine.Devices.multi_circuit import MultiCircuit
from VeraGridEngine.Devices.Protection.relay_device import OvercurrentRelayDevice
from VeraGridEngine.Devices.Protection.recloser import RecloserDevice
from VeraGridEngine.Devices.Protection.fuse import FuseDevice
from VeraGridEngine.Simulations.ProtectionCoordination.overcurrent import OvercurrentElement
from VeraGridEngine.enumerations import DeviceType, MethodShortCircuit, ProtectionResetMode, RecloseVoltageMode
from VeraGridEngine.Simulations.ShortCircuitStudies.short_circuit_driver import ShortCircuitDriver
from VeraGridEngine.Simulations.PowerFlow.power_flow_results import PowerFlowResults
from VeraGridEngine.Simulations.PowerFlow3ph.power_flow_results_3ph import PowerFlowResults3Ph
from VeraGridEngine.Simulations.ProtectionCoordination.protection_coordination import (
    RelayFaultResult, FuseFaultResult, evaluate_device_fault, evaluate_fuse_fault, evaluate_prefault_device,
    device_overcurrent_elements,
)
from VeraGridEngine.Simulations.ProtectionCoordination.switching_study import (recalculate_after_opening,
                                                                              recalculate_after_pole_switching,
                                                                              fault_is_deenergized)


class RelayTripAction(Enum):
    """Events in the relay and breaker sequence."""
    TRIP = 'trip'
    TARGET = 'target'
    OPEN = 'open'
    CLOSE = 'close'
    LOCKOUT = 'lockout'
    RESET = 'reset'
    FUSE_A = 'fuse phase A open'
    FUSE_B = 'fuse phase B open'
    FUSE_C = 'fuse phase C open'
    FAULT_CLEAR = 'fault clears'
    WAIT_FOR_VOLTAGE = 'waiting for voltage'
    VOLTAGE_RESTORED = 'voltage restored'


class RelayTripTarget(Enum):
    """Protection elements which can issue a relay trip."""
    PHASE_TIME = 'phase time'
    GROUND_TIME = 'ground time'
    PHASE_INSTANTANEOUS = 'phase instantaneous'
    GROUND_INSTANTANEOUS = 'ground instantaneous'
    NEGATIVE_SEQUENCE = 'negative sequence (46)'
    UNDERVOLTAGE = 'undervoltage (27)'
    OVERVOLTAGE = 'overvoltage (59)'
    REVERSE_POWER = 'reverse power (32R)'
    NEGATIVE_VOLTAGE = 'negative-sequence voltage (47)'
    DIRECTIONAL_A = 'directional phase A (67)'
    DIRECTIONAL_B = 'directional phase B (67)'
    DIRECTIONAL_C = 'directional phase C (67)'
    DISTANCE_AG = 'distance AG (21)'
    DISTANCE_BG = 'distance BG (21)'
    DISTANCE_CG = 'distance CG (21)'
    DISTANCE_AB = 'distance AB (21)'
    DISTANCE_BC = 'distance BC (21)'
    DISTANCE_CA = 'distance CA (21)'
    DISTANCE_Z2_AG = 'distance zone 2 AG (21)'
    DISTANCE_Z2_BG = 'distance zone 2 BG (21)'
    DISTANCE_Z2_CG = 'distance zone 2 CG (21)'
    DISTANCE_Z2_AB = 'distance zone 2 AB (21)'
    DISTANCE_Z2_BC = 'distance zone 2 BC (21)'
    DISTANCE_Z2_CA = 'distance zone 2 CA (21)'
    DISTANCE_Z3_AG = 'distance zone 3 AG (21)'
    DISTANCE_Z3_BG = 'distance zone 3 BG (21)'
    DISTANCE_Z3_CG = 'distance zone 3 CG (21)'
    DISTANCE_Z3_AB = 'distance zone 3 AB (21)'
    DISTANCE_Z3_BC = 'distance zone 3 BC (21)'
    DISTANCE_Z3_CA = 'distance zone 3 CA (21)'


class RelayTripEvent:
    """A relay trip command or breaker opening at a study time."""

    __slots__ = ('time', 'relay', 'breaker', 'action', 'targets')

    def __init__(self, time: float, relay: OvercurrentRelayDevice | FuseDevice | None,
                 breaker: BranchParent | None, action: RelayTripAction,
                 targets: tuple[RelayTripTarget, ...] = ()) -> None:
        """Record the device and time of an event.

        :param time: Seconds from fault inception.
        :param relay: Relay that issued the trip.
        :param breaker: Controlled breaker in the original circuit.
        :param action: Trip command or breaker opening.
        :param targets: Elements which completed at the event instant.
        :return: None.
        """
        self.time: float = time
        self.relay: OvercurrentRelayDevice | FuseDevice | None = relay
        self.breaker: BranchParent | None = breaker
        self.action: RelayTripAction = action
        self.targets: tuple[RelayTripTarget, ...] = targets


class RelayTripSequence:
    """Trip events, the unchanged source model and the final numerical state."""

    __slots__ = ('events', 'final_fault', 'final_power_flow', 'source_grid', 'final_numerical_circuit', 'fault_active', 'fault_energized')

    def __init__(self, events: list[RelayTripEvent], final_fault: ShortCircuitDriver,
                 fault_active: bool = True, fault_energized: bool = True) -> None:
        """Store the ordered event trace and final scenario.

        :param events: Trip and breaker opening events.
        :param final_fault: Latest scenario calculation, including its power flow.
        :param fault_active: Whether the fault remains present at the end.
        :param fault_energized: Whether the remaining fault is supplied by the network.
        :return: None.
        """
        self.events: list[RelayTripEvent] = events
        self.source_grid: MultiCircuit = final_fault.grid
        self.final_numerical_circuit = final_fault.numerical_circuit
        self.fault_active: bool = fault_active
        self.fault_energized: bool = fault_energized
        if fault_active and fault_energized:
            self.final_fault: ShortCircuitDriver | None = final_fault
            self.final_power_flow: PowerFlowResults | PowerFlowResults3Ph | None = None
        else:
            # Do not expose the hypothetical fault calculation as the cleared final state.
            self.final_fault = None
            self.final_power_flow = (final_fault.pf_results3ph if final_fault.pf_results3ph is not None
                                     else final_fault.pf_results)


class RelayTimer:
    """Runtime state for a relay's phase, ground, and breaker timers."""

    __slots__ = ('relay', 'fractions', 'reported', 'open_time', 'close_time', 'shot_index',
                 'reset_deadline', 'waiting_reclose', 'voltage_blocked')

    def __init__(self, relay: OvercurrentRelayDevice) -> None:
        """Create a reset timer for an original-circuit relay.

        :param relay: Relay to track.
        :return: None.
        """
        self.relay: OvercurrentRelayDevice = relay
        self.fractions: list[float] = [0.0] * 30
        self.reported: list[bool] = [False] * 30
        self.open_time: float | None = None
        self.close_time: float | None = None
        self.shot_index: int = 0
        self.reset_deadline: float | None = None
        self.waiting_reclose: bool = False
        self.voltage_blocked: bool = False


def relay_stage_times(timer: RelayTimer, result: RelayFaultResult) -> tuple[float | None, ...]:
    """Evaluate inverse and instantaneous phase and ground stages independently.

    :param timer: Relay and current recloser shot.
    :param result: Measured phase and ground currents.
    :return: Phase, ground, negative-sequence, voltage and reverse-power stage times.
    """
    phase: OvercurrentElement | None
    ground: OvercurrentElement | None
    phase, ground = device_overcurrent_elements(timer.relay, timer.shot_index)
    phase_inverse: float | None = None if phase is None else phase.operating_time(result.phase_current_a, False)
    ground_inverse: float | None = None if ground is None else ground.operating_time(result.ground_current_a, False)
    phase_instant: float | None = (phase.instantaneous_time if phase is not None
                                   and phase.instantaneous_pickup is not None
                                   and result.phase_current_a >= phase.instantaneous_pickup else None)
    ground_instant: float | None = (ground.instantaneous_time if ground is not None
                                    and ground.instantaneous_pickup is not None
                                    and result.ground_current_a >= ground.instantaneous_pickup else None)
    return (phase_inverse, ground_inverse, phase_instant, ground_instant, result.negative_time,
            result.undervoltage_time, result.overvoltage_time, result.reverse_power_time,
            result.negative_voltage_time, result.directional_times[0], result.directional_times[1],
            result.directional_times[2], result.distance_times[0], result.distance_times[1],
            result.distance_times[2], result.distance_times[3], result.distance_times[4], result.distance_times[5],
            result.distance_zone2_times[0], result.distance_zone2_times[1], result.distance_zone2_times[2],
            result.distance_zone2_times[3], result.distance_zone2_times[4], result.distance_zone2_times[5],
            result.distance_zone3_times[0], result.distance_zone3_times[1], result.distance_zone3_times[2],
            result.distance_zone3_times[3], result.distance_zone3_times[4], result.distance_zone3_times[5])


def validate_reclose_voltage(relay: OvercurrentRelayDevice, grid: MultiCircuit) -> None:
    """Validate voltage-supervised reclose settings before running a sequence.

    :param relay: Selected relay or recloser.
    :param grid: Studied circuit.
    :return: None.
    """
    if isinstance(relay, RecloserDevice) and relay.voltage_reclose_enabled:
        bus: Bus | None = relay.voltage_reclose_bus
        if bus is None and isinstance(relay.device, BranchParent):
            bus = relay.device.bus_to if relay.terminal_to else relay.device.bus_from
        else:
            pass
        if bus not in grid.buses:
            raise ValueError('Voltage supervision bus must belong to the studied grid')
        else:
            pass
    else:
        pass


def schedule_voltage_reclose(timer: RelayTimer, driver: ShortCircuitDriver, fault_index: int,
                             fault_energized: bool, now: float, events: list[RelayTripEvent]) -> None:
    """Arm or cancel a reclose interval based on supervised bus voltage.

    :param timer: Open recloser waiting for its next shot.
    :param driver: Current switched-network study.
    :param fault_index: Fault being simulated.
    :param fault_energized: Whether fault voltages are applicable.
    :param now: Current sequence time in seconds.
    :param events: Sequence trace receiving supervision transitions.
    :return: None.
    """
    if not isinstance(timer.relay, RecloserDevice) or not timer.waiting_reclose:
        pass
    elif not isinstance(timer.relay.device, BranchParent) or timer.relay.breaker is None:
        raise ValueError('Voltage-supervised reclosing needs a monitored branch and breaker')
    else:
        monitored: Bus | None = timer.relay.voltage_reclose_bus
        if monitored is None:
            monitored = timer.relay.device.bus_to if timer.relay.terminal_to else timer.relay.device.bus_from
        else:
            pass
        bus_indices: list[int] = [index for index, bus in enumerate(driver.grid.buses)
                                  if monitored is not None and bus.idtag == monitored.idtag]
        if len(bus_indices) != 1:
            raise ValueError('Voltage supervision bus must belong to the studied grid')
        else:
            index: int = bus_indices[0]
            a: complex = complex(-0.5, math.sqrt(3.0) / 2.0)
            if fault_energized and driver.grid.short_circuit_event[fault_index].method == MethodShortCircuit.phases:
                voltages: tuple[complex, ...] = (driver.results.voltageA[index, fault_index],
                                                  driver.results.voltageB[index, fault_index],
                                                  driver.results.voltageC[index, fault_index])
            elif fault_energized:
                v0: complex = driver.results.voltage0[index, fault_index]
                v1: complex = driver.results.voltage1[index, fault_index]
                v2: complex = driver.results.voltage2[index, fault_index]
                voltages = (v0 + v1 + v2, v0 + a * a * v1 + a * v2, v0 + a * v1 + a * a * v2)
            elif driver.pf_results3ph is not None:
                voltages = (driver.pf_results3ph.voltage_A[index], driver.pf_results3ph.voltage_B[index],
                            driver.pf_results3ph.voltage_C[index])
            elif driver.pf_results is not None:
                v1 = driver.pf_results.voltage[index]
                voltages = (v1, a * a * v1, a * v1)
            else:
                raise ValueError('Voltage supervision requires a solved network state')
            if not all(math.isfinite(abs(voltage)) for voltage in voltages):
                raise ValueError('Voltage supervision found a non-finite bus voltage')
            else:
                magnitudes: tuple[float, ...] = tuple(abs(voltage) for voltage in voltages)
                voltage: float = (max(magnitudes) if timer.relay.voltage_reclose_mode == RecloseVoltageMode.AnyPhase
                                  else min(magnitudes))
                if voltage >= timer.relay.voltage_reclose_threshold:
                    if timer.voltage_blocked:
                        events.append(RelayTripEvent(now, timer.relay, timer.relay.breaker,
                                                     RelayTripAction.VOLTAGE_RESTORED))
                        timer.voltage_blocked = False
                    else:
                        pass
                    if timer.close_time is None:
                        intervals: tuple[float, ...] = (timer.relay.interval_1, timer.relay.interval_2,
                                                        timer.relay.interval_3, timer.relay.interval_4)
                        timer.close_time = now + intervals[timer.shot_index]
                    else:
                        pass
                else:
                    timer.close_time = None
                    if not timer.voltage_blocked:
                        events.append(RelayTripEvent(now, timer.relay, timer.relay.breaker,
                                                     RelayTripAction.WAIT_FOR_VOLTAGE))
                        timer.voltage_blocked = True
                    else:
                        pass


def relay_reset_times(timer: RelayTimer, result: RelayFaultResult | None) -> tuple[float | None, float | None]:
    """Evaluate full-travel disk reset times for the current operating interval.

    :param timer: Relay and current recloser shot.
    :param result: Measured currents, or None while the breaker is open.
    :return: Phase and ground reset times; None denotes instantaneous reset.
    """
    phase: OvercurrentElement | None
    ground: OvercurrentElement | None
    phase, ground = device_overcurrent_elements(timer.relay, timer.shot_index)
    phase_current: float = 0.0 if result is None else result.phase_current_a
    ground_current: float = 0.0 if result is None else result.ground_current_a
    phase_reset: float | None = None
    ground_reset: float | None = None
    if phase is not None and timer.relay.phase_reset_mode == ProtectionResetMode.Electromechanical:
        phase_reset = phase.reset_time(phase_current, timer.relay.phase_reset_time, timer.relay.phase_reset_curve)
    else:
        pass
    if ground is not None and timer.relay.ground_reset_mode == ProtectionResetMode.Electromechanical:
        ground_reset = ground.reset_time(ground_current, timer.relay.ground_reset_time, timer.relay.ground_reset_curve)
    else:
        pass
    return phase_reset, ground_reset


def open_relay_reset_times(timer: RelayTimer, objects: dict[str, object], driver: ShortCircuitDriver,
                           fault_index: int, fault_energized: bool) -> tuple[float | None, float | None]:
    """Evaluate disk reset while the controlled breaker is open.

    :param timer: Runtime relay with an open controlled switch.
    :param objects: Device identities in the switched network copy.
    :param driver: Current switched-network study.
    :param fault_index: Fault being simulated.
    :param fault_energized: Whether the fault remains energized.
    :return: Phase and ground full-travel reset times.
    """
    if (timer.relay.phase_reset_mode != ProtectionResetMode.Electromechanical
            and timer.relay.ground_reset_mode != ProtectionResetMode.Electromechanical):
        return None, None
    elif timer.relay.device is timer.relay.breaker:
        return relay_reset_times(timer, None)
    else:
        copied = objects.get(timer.relay.idtag, None)
        if not isinstance(copied, OvercurrentRelayDevice) or not isinstance(copied.device, BranchParent):
            raise ValueError('Cannot map the monitored relay to the switched circuit')
        elif driver.numerical_circuit is not None and copied.device.idtag in driver.numerical_circuit.passive_branch_data.idtag and not driver.numerical_circuit.passive_branch_data.active[list(driver.numerical_circuit.passive_branch_data.idtag).index(copied.device.idtag)]:
            return relay_reset_times(timer, None)
        elif not copied.device.active:
            return relay_reset_times(timer, None)
        elif (isinstance(copied.device, Switch) and not any((copied.device.phase_a_closed,
                                                             copied.device.phase_b_closed,
                                                             copied.device.phase_c_closed))):
            return relay_reset_times(timer, None)
        else:
            if fault_energized:
                measured: RelayFaultResult = evaluate_device_fault(driver, copied, fault_index, timer.shot_index)
            else:
                measured = evaluate_prefault_device(driver, copied, timer.shot_index)
            return relay_reset_times(timer, measured)


def schedule_relay_stages(timer: RelayTimer, times: tuple[float | None, ...], now: float,
                          next_time: float, reset_times: tuple[float | None, float | None]) -> float:
    """Find the next trip while resetting stages that have dropped below pickup.

    :param timer: Runtime state for the relay.
    :param times: Independently evaluated stage times.
    :param now: Current simulation time.
    :param next_time: Earliest event already scheduled.
    :param reset_times: Phase and ground full-travel reset times, or None for instantaneous reset.
    :return: Earliest event including this relay's stages.
    """
    for index, time in enumerate(times):
        if timer.reported[index]:
            pass
        elif time is None and (index >= 2 or reset_times[index] is None):
            timer.fractions[index] = 0.0
        elif time is None:
            pass
        else:
            next_time = min(next_time, now + max(0.0, 1.0 - timer.fractions[index]) * time)
    return next_time


def advance_relay_stages(timer: RelayTimer, times: tuple[float | None, ...],
                         elapsed: float, reset_times: tuple[float | None, float | None]) -> tuple[RelayTripTarget, ...]:
    """Advance independent operating elements for a constant-current interval.

    :param timer: Runtime state for the relay.
    :param times: Independently evaluated stage times.
    :param elapsed: Interval duration in seconds.
    :param reset_times: Phase and ground full-travel reset times, or None for instantaneous reset.
    :return: The active elements which completed their operation.
    """
    targets: tuple[RelayTripTarget, ...] = (RelayTripTarget.PHASE_TIME, RelayTripTarget.GROUND_TIME,
                                            RelayTripTarget.PHASE_INSTANTANEOUS, RelayTripTarget.GROUND_INSTANTANEOUS,
                                            RelayTripTarget.NEGATIVE_SEQUENCE, RelayTripTarget.UNDERVOLTAGE,
                                            RelayTripTarget.OVERVOLTAGE, RelayTripTarget.REVERSE_POWER,
                                            RelayTripTarget.NEGATIVE_VOLTAGE, RelayTripTarget.DIRECTIONAL_A,
                                            RelayTripTarget.DIRECTIONAL_B, RelayTripTarget.DIRECTIONAL_C,
                                            RelayTripTarget.DISTANCE_AG, RelayTripTarget.DISTANCE_BG,
                                            RelayTripTarget.DISTANCE_CG, RelayTripTarget.DISTANCE_AB,
                                            RelayTripTarget.DISTANCE_BC, RelayTripTarget.DISTANCE_CA,
                                            RelayTripTarget.DISTANCE_Z2_AG, RelayTripTarget.DISTANCE_Z2_BG,
                                            RelayTripTarget.DISTANCE_Z2_CG, RelayTripTarget.DISTANCE_Z2_AB,
                                            RelayTripTarget.DISTANCE_Z2_BC, RelayTripTarget.DISTANCE_Z2_CA,
                                            RelayTripTarget.DISTANCE_Z3_AG, RelayTripTarget.DISTANCE_Z3_BG,
                                            RelayTripTarget.DISTANCE_Z3_CG, RelayTripTarget.DISTANCE_Z3_AB,
                                            RelayTripTarget.DISTANCE_Z3_BC, RelayTripTarget.DISTANCE_Z3_CA)
    completed: list[RelayTripTarget] = list()
    for index, time in enumerate(times):
        if time is not None and not timer.reported[index]:
            timer.fractions[index] = (1.0 if time == 0.0 else min(1.0, timer.fractions[index] + elapsed / time))
            if timer.fractions[index] >= 1.0 - 1e-12:
                timer.reported[index] = True
                completed.append(targets[index])
            else:
                pass
        elif time is None and index < 2:
            reset_time: float | None = reset_times[index]
            if reset_time is None:
                timer.fractions[index] = 0.0
            else:
                timer.fractions[index] = max(0.0, timer.fractions[index] - elapsed / reset_time)
        else:
            pass
    return tuple(completed)


def update_reset_deadline(timer: RelayTimer, phase_time: float | None, ground_time: float | None,
                          negative_time: float | None, now: float, other_picked_up: bool = False) -> float | None:
    """Schedule a recloser reset after uninterrupted closed time below pickup.

    :param timer: Runtime relay state with a closed breaker.
    :param phase_time: Phase stage time, or None below pickup.
    :param ground_time: Ground stage time, or None below pickup.
    :param negative_time: Negative-sequence stage time, or None below pickup.
    :param now: Current simulation time in seconds.
    :param other_picked_up: Whether a voltage or power element is picked up.
    :return: Reset deadline, or None when no reset is pending.
    """
    if (isinstance(timer.relay, RecloserDevice) and timer.shot_index > 0
            and phase_time is None and ground_time is None and negative_time is None and not other_picked_up):
        if timer.reset_deadline is None:
            timer.reset_deadline = now + timer.relay.reset_time
        else:
            pass
    else:
        timer.reset_deadline = None
    return timer.reset_deadline


class FuseTimer:
    """Independent melting and clearing state for the three fuse poles."""

    __slots__ = ('fuse', 'fractions', 'clear_times', 'closed')

    def __init__(self, fuse: FuseDevice) -> None:
        """Create a fresh timer for a three-phase fuse.

        :param fuse: Fuse in the original circuit.
        :return: None.
        """
        self.fuse: FuseDevice = fuse
        self.fractions: list[float] = [0.0, 0.0, 0.0]
        self.clear_times: list[float | None] = [None, None, None]
        self.closed: list[bool] = [True, True, True]


def simulate_phase_trips(driver: ShortCircuitDriver, fuses: list[FuseDevice], fault_index: int,
                         relays: list[OvercurrentRelayDevice] | None = None,
                         fault_clear_time: float | None = None) -> RelayTripSequence:
    """Simulate protection operations with a phase-domain fault after each event.

    Melting progresses at the instantaneous inverse operating time between
    events and resets below pickup. Once melting finishes, the clearing delay
    is latched. The permanent fault and all source settings remain unchanged.

    :param driver: Completed phase-domain fault study.
    :param fuses: Active fuses with distinct, initially closed controlled switches.
    :param fault_index: Index of the fault event to simulate.
    :param relays: Optional relays and reclosers. Reclosers require dedicated switches.
    :param fault_clear_time: Time at which the fault disappears, or None for a permanent fault.
    :return: Ordered operations and the last recalculated fault.
    """
    registered: list[FuseDevice] = driver.grid.get_elements_by_type(DeviceType.FuseDevice)
    relay_devices: list[OvercurrentRelayDevice] = list() if relays is None else relays
    registered_relays: list[OvercurrentRelayDevice] = list(
        driver.grid.get_elements_by_type(DeviceType.OvercurrentRelayDevice))
    registered_relays.extend(driver.grid.get_elements_by_type(DeviceType.RecloserDevice))
    if fault_index < 0 or fault_index >= len(driver.grid.short_circuit_event):
        raise ValueError('Fault index is outside the study')
    elif fault_clear_time is not None and (not math.isfinite(fault_clear_time) or fault_clear_time < 0.0):
        raise ValueError('Fault clearing time must be finite and nonnegative')
    elif driver.grid.short_circuit_event[fault_index].method != MethodShortCircuit.phases:
        raise ValueError('Fuse pole sequencing requires a phase-domain fault')
    elif (len(fuses) + len(relay_devices) == 0 or len({fuse.idtag for fuse in fuses}) != len(fuses)
          or len({relay.idtag for relay in relay_devices}) != len(relay_devices)):
        raise ValueError('Choose distinct protection devices to simulate')
    elif any(fuse not in registered or not fuse.active for fuse in fuses):
        raise ValueError('All sequence fuses must be active and registered')
    elif any(fuse.breaker is None or fuse.breaker not in driver.grid.switch_devices
             or not fuse.breaker.active or fuse.breaker.reducible
             or not math.isfinite(fuse.breaker.R) or not math.isfinite(fuse.breaker.X)
             or abs(complex(fuse.breaker.R, fuse.breaker.X)) < 1e-10
             or not all((fuse.breaker.phase_a_closed, fuse.breaker.phase_b_closed, fuse.breaker.phase_c_closed))
             for fuse in fuses):
        raise ValueError('Each fuse requires a closed, non-reduced switch with finite impedance')
    elif len({fuse.breaker.idtag for fuse in fuses}) != len(fuses):
        raise ValueError('Each fuse requires a distinct controlled switch')
    elif any(relay not in registered_relays or not relay.active for relay in relay_devices):
        raise ValueError('All sequence relays and reclosers must be active and registered')
    elif any(relay.breaker is None or relay.breaker not in driver.grid.get_branches(add_hvdc=False, add_vsc=False, add_switch=True)
             or not relay.breaker.active
             or (isinstance(relay.breaker, Switch) and
                 (not math.isfinite(relay.breaker.R) or not math.isfinite(relay.breaker.X)
                  or not all((relay.breaker.phase_a_closed, relay.breaker.phase_b_closed, relay.breaker.phase_c_closed))))
             for relay in relay_devices):
        raise ValueError('Each relay requires a closed switch with finite impedance values')
    elif (any(relay.breaker is fuse.breaker for relay in relay_devices for fuse in fuses)
          or any(isinstance(relay, RecloserDevice) and any(other is not relay and other.breaker is relay.breaker
                                                           for other in relay_devices) for relay in relay_devices)):
        raise ValueError('Fuses and reclosers require dedicated controlled switches')
    else:
        for fuse in fuses:
            evaluate_fuse_fault(driver, fuse, fault_index)
        for relay in relay_devices:
            validate_reclose_voltage(relay, driver.grid)
            evaluate_device_fault(driver, relay, fault_index)
        timers: list[FuseTimer] = [FuseTimer(fuse) for fuse in fuses]
        relay_timers: list[RelayTimer] = [RelayTimer(relay) for relay in relay_devices]
        opened: list[BranchParent] = list()
        events: list[RelayTripEvent] = list()
        current_fault: ShortCircuitDriver = driver
        now: float = 0.0
        fault_active: bool = True
        running: bool = True
        actions: tuple[RelayTripAction, RelayTripAction, RelayTripAction] = (
            RelayTripAction.FUSE_A, RelayTripAction.FUSE_B, RelayTripAction.FUSE_C)
        objects, valid_ids = driver.grid.get_all_elements_dict()
        if not valid_ids:
            raise ValueError('The circuit contains duplicate device identifiers')
        else:
            pass
        while running:
            fault_energized: bool = fault_active and not fault_is_deenergized(current_fault, fault_index)
            operating: list[tuple[float | None, ...]] = list()
            clearing_operating: list[tuple[float | None, ...]] = list()
            next_time: float = fault_clear_time if fault_active and fault_clear_time is not None else math.inf
            for timer in timers:
                copied_fuse = objects.get(timer.fuse.idtag, None)
                if not isinstance(copied_fuse, FuseDevice):
                    raise ValueError('Cannot map a fuse to the switched circuit')
                elif any(timer.closed):
                    if fault_energized:
                        result: FuseFaultResult = evaluate_fuse_fault(current_fault, copied_fuse, fault_index)
                    else:
                        prefault_result = evaluate_prefault_device(current_fault, copied_fuse)
                        if isinstance(prefault_result, FuseFaultResult):
                            result = prefault_result
                        else:
                            raise ValueError('Cannot evaluate fuse load current')
                    operating.append(result.melting_times)
                    clearing_operating.append(result.clearing_times)
                    for phase in range(3):
                        if not timer.closed[phase]:
                            pass
                        elif timer.clear_times[phase] is not None:
                            next_time = min(next_time, timer.clear_times[phase])
                        elif result.melting_times[phase] is None:
                            timer.fractions[phase] = 0.0
                        else:
                            next_time = min(next_time, now + (1.0 - timer.fractions[phase])
                                            * result.melting_times[phase])
                else:
                    operating.append((None, None, None))
                    clearing_operating.append((None, None, None))
            relay_operating: list[tuple[float | None, ...]] = list()
            relay_resetting: list[tuple[float | None, float | None]] = list()
            for relay_timer in relay_timers:
                if relay_timer.relay.breaker in opened:
                    relay_operating.append((None,) * 30)
                    schedule_voltage_reclose(relay_timer, current_fault, fault_index, fault_energized, now, events)
                    relay_resetting.append(open_relay_reset_times(relay_timer, objects, current_fault,
                                                                  fault_index, fault_energized))
                    if relay_timer.close_time is not None:
                        next_time = min(next_time, relay_timer.close_time)
                    else:
                        pass
                else:
                    if relay_timer.open_time is not None:
                        next_time = min(next_time, relay_timer.open_time)
                    else:
                        pass
                    copied_relay = objects.get(relay_timer.relay.idtag, None)
                    if isinstance(copied_relay, OvercurrentRelayDevice):
                        if fault_energized:
                            relay_result: RelayFaultResult = evaluate_device_fault(
                                current_fault, copied_relay, fault_index, shot_index=relay_timer.shot_index)
                        else:
                            relay_result = evaluate_prefault_device(current_fault, copied_relay, relay_timer.shot_index)
                        phase_time: float | None = relay_result.phase_time
                        ground_time: float | None = relay_result.ground_time
                        stage_times: tuple[float | None, ...] = relay_stage_times(relay_timer, relay_result)
                        relay_operating.append(stage_times)
                        reset_times: tuple[float | None, float | None] = relay_reset_times(relay_timer, relay_result)
                        relay_resetting.append(reset_times)
                        next_time = schedule_relay_stages(relay_timer, stage_times, now, next_time, reset_times)
                        reset_deadline: float | None = (update_reset_deadline(relay_timer, phase_time, ground_time,
                                                                              relay_result.negative_time, now,
                                                                              relay_result.undervoltage_time is not None or
                                                                              relay_result.overvoltage_time is not None or
                                                                              relay_result.reverse_power_time is not None or
                                                                              relay_result.negative_voltage_time is not None or
                                                                              any(time is not None for time in relay_result.directional_times) or
                                                                              any(time is not None for zone in (relay_result.distance_times,
                                                                                                               relay_result.distance_zone2_times,
                                                                                                               relay_result.distance_zone3_times)
                                                                                  for time in zone))
                                                        if relay_timer.open_time is None else None)
                        if reset_deadline is not None:
                            next_time = min(next_time, reset_deadline)
                        else:
                            pass
                    else:
                        raise ValueError('Cannot map a relay to the switched circuit')
            if not math.isfinite(next_time):
                running = False
            else:
                elapsed: float = max(0.0, next_time - now)
                now = next_time
                changed: bool = False
                for index, relay_timer in enumerate(relay_timers):
                    targets: tuple[RelayTripTarget, ...] = advance_relay_stages(relay_timer, relay_operating[index], elapsed, relay_resetting[index])
                    if relay_timer.relay.breaker not in opened and targets:
                        relay_breaker: BranchParent | None = relay_timer.relay.breaker
                        if relay_breaker is None:
                            raise ValueError('Relay switch is missing')
                        elif relay_timer.open_time is None:
                            relay_timer.reset_deadline = None
                            relay_timer.open_time = now + relay_timer.relay.breaker_time
                            events.append(RelayTripEvent(now, relay_timer.relay, relay_breaker, RelayTripAction.TRIP, targets))
                        else:
                            events.append(RelayTripEvent(now, relay_timer.relay, relay_breaker, RelayTripAction.TARGET, targets))
                    else:
                        pass
                    if relay_timer.reset_deadline is not None and relay_timer.reset_deadline <= now + 1e-12:
                        relay_breaker = relay_timer.relay.breaker
                        if relay_breaker is None:
                            raise ValueError('Relay switch is missing')
                        else:
                            relay_timer.shot_index = 0
                            relay_timer.reset_deadline = None
                            events.append(RelayTripEvent(now, relay_timer.relay, relay_breaker, RelayTripAction.RESET))
                    else:
                        pass
                if fault_active and fault_clear_time is not None and fault_clear_time <= now + 1e-12:
                    fault_active = False
                    events.append(RelayTripEvent(now, None, None, RelayTripAction.FAULT_CLEAR))
                else:
                    pass
                for index, timer in enumerate(timers):
                    breaker: BranchParent | None = timer.fuse.breaker
                    if breaker is None:
                        raise ValueError('Fuse switch is missing')
                    else:
                        for phase in range(3):
                            melting: float | None = operating[index][phase]
                            if timer.closed[phase] and timer.clear_times[phase] is None and melting is not None:
                                timer.fractions[phase] = min(1.0, timer.fractions[phase] + elapsed / melting)
                                if timer.fractions[phase] >= 1.0 - 1e-12:
                                    # shortcut: arc duration is fixed at melting current; use an arc model for transients.
                                    clearing_time: float | None = clearing_operating[index][phase]
                                    if clearing_time is None:
                                        raise ValueError('Fuse clearing time is unavailable after melting')
                                    else:
                                        timer.clear_times[phase] = now + max(0.0, clearing_time - melting)
                                else:
                                    pass
                            else:
                                pass
                            if (timer.closed[phase] and timer.clear_times[phase] is not None
                                    and timer.clear_times[phase] <= now + 1e-12):
                                timer.closed[phase] = False
                                timer.clear_times[phase] = None
                                events.append(RelayTripEvent(now, timer.fuse, breaker, actions[phase]))
                                changed = True
                            else:
                                pass
                # Apply all breaker movements at this instant before solving the changed network.
                for relay_timer in relay_timers:
                    relay_breaker = relay_timer.relay.breaker
                    if (relay_timer.open_time is not None and relay_timer.open_time <= now + 1e-12
                            and relay_breaker not in opened):
                        if relay_breaker is None:
                            raise ValueError('Relay switch is missing')
                        else:
                            opened.append(relay_breaker)
                            events.append(RelayTripEvent(now, relay_timer.relay, relay_breaker, RelayTripAction.OPEN))
                            relay_timer.open_time = None
                            if isinstance(relay_timer.relay, RecloserDevice):
                                if relay_timer.shot_index < relay_timer.relay.reclose_count and not relay_timer.reported[7] and not relay_timer.reported[8]:
                                    intervals: list[float] = [relay_timer.relay.interval_1, relay_timer.relay.interval_2,
                                                              relay_timer.relay.interval_3, relay_timer.relay.interval_4]
                                    if relay_timer.relay.voltage_reclose_enabled:
                                        relay_timer.waiting_reclose = True
                                        relay_timer.close_time = None
                                    else:
                                        relay_timer.close_time = now + intervals[relay_timer.shot_index]
                                else:
                                    events.append(RelayTripEvent(now, relay_timer.relay, relay_breaker,
                                                                 RelayTripAction.LOCKOUT))
                            else:
                                pass
                            changed = True
                    else:
                        pass
                opening_changed: bool = changed
                for relay_timer in relay_timers:
                    relay_breaker = relay_timer.relay.breaker
                    if (not opening_changed and relay_timer.close_time is not None
                            and relay_timer.close_time <= now + 1e-12):
                        if relay_breaker is None or relay_breaker not in opened:
                            raise ValueError('Cannot reclose a switch that is not open')
                        else:
                            opened.remove(relay_breaker)
                            relay_timer.close_time = None
                            relay_timer.waiting_reclose = False
                            relay_timer.voltage_blocked = False
                            relay_timer.shot_index += 1
                            phase_fraction: float = relay_timer.fractions[0]
                            ground_fraction: float = relay_timer.fractions[1]
                            relay_timer.fractions = [phase_fraction, ground_fraction] + [0.0] * 28
                            relay_timer.reported = [False] * 30
                            events.append(RelayTripEvent(now, relay_timer.relay, relay_breaker, RelayTripAction.CLOSE))
                            changed = True
                    else:
                        pass
                if changed:
                    states: list[tuple[BranchParent, tuple[bool, bool, bool]]] = list()
                    for timer in timers:
                        breaker = timer.fuse.breaker
                        if breaker is None:
                            raise ValueError('Fuse switch is missing')
                        else:
                            states.append((breaker, (timer.closed[0], timer.closed[1], timer.closed[2])))
                    relay_switches: set[str] = set()
                    for relay_timer in relay_timers:
                        relay_breaker = relay_timer.relay.breaker
                        if relay_breaker is None:
                            raise ValueError('Relay switch is missing')
                        elif relay_breaker.idtag in relay_switches:
                            pass
                        else:
                            relay_switches.add(relay_breaker.idtag)
                            closed: bool = relay_breaker not in opened
                            states.append((relay_breaker, (closed, closed, closed)))
                    current_fault = recalculate_after_pole_switching(driver, states, solve_fault=fault_active,
                                                                     fault_index=fault_index)
                else:
                    pass
        return RelayTripSequence(events, current_fault, fault_active,
                                 fault_active and not fault_is_deenergized(current_fault, fault_index))


def simulate_relay_trips(driver: ShortCircuitDriver, relays: list[OvercurrentRelayDevice],
                         fault_index: int, fault_clear_time: float | None = None) -> RelayTripSequence:
    """Simulate relay trips and recalculate the network after breaker openings.

    Currents are constant between events. Inverse-time stages integrate the
    fraction of their operating time; dropping below pickup resets that stage.
    Breaker trips latch once issued. Reclosers repeat their configured shots
    against the permanent fault. Single-pole fuse operation is not modeled.

    :param driver: Completed base fault study.
    :param relays: Active relays to simulate, with closed controlled breakers.
    :param fault_index: Fault event index.
    :param fault_clear_time: Time at which the fault disappears, or None for a permanent fault.
    :return: Ordered events and the final recalculated fault state.
    """
    registered: list[OvercurrentRelayDevice] = list(driver.grid.get_elements_by_type(DeviceType.OvercurrentRelayDevice))
    registered.extend(driver.grid.get_elements_by_type(DeviceType.RecloserDevice))
    if fault_index < 0 or fault_index >= len(driver.grid.short_circuit_event):
        raise ValueError('Fault index is outside the study')
    elif fault_clear_time is not None and (not math.isfinite(fault_clear_time) or fault_clear_time < 0.0):
        raise ValueError('Fault clearing time must be finite and nonnegative')
    elif driver.grid.short_circuit_event[fault_index].method != MethodShortCircuit.sequences:
        raise ValueError('Trip sequencing currently supports sequence faults only')
    elif len(relays) == 0 or len({relay.idtag for relay in relays}) != len(relays):
        raise ValueError('Choose distinct relays to simulate')
    elif any(relay not in registered or not relay.active for relay in relays):
        raise ValueError('All sequence devices must be active, registered relays or reclosers')
    elif any(relay.breaker is None or relay.breaker not in driver.grid.get_branches(add_hvdc=False, add_vsc=False, add_switch=True) or not relay.breaker.active
             for relay in relays):
        raise ValueError('Each relay requires a closed breaker in the studied circuit')
    elif any(isinstance(relay, RecloserDevice) and any(other is not relay and other.breaker is relay.breaker
                                                       for other in relays) for relay in relays):
        raise ValueError('A recloser cannot share its breaker with another sequence device')
    else:
        # The base study itself must be valid before any switching is simulated.
        for relay in relays:
            validate_reclose_voltage(relay, driver.grid)
            evaluate_device_fault(driver, relay, fault_index)
        timers: list[RelayTimer] = [RelayTimer(relay) for relay in relays]
        opened: list[BranchParent] = list()
        events: list[RelayTripEvent] = list()
        current_fault: ShortCircuitDriver = driver
        now: float = 0.0
        fault_active: bool = True
        running: bool = True
        objects, valid_ids = driver.grid.get_all_elements_dict()
        if not valid_ids:
            raise ValueError('The circuit contains duplicate device identifiers')
        else:
            pass
        while running:
            fault_energized: bool = fault_active and not fault_is_deenergized(current_fault, fault_index)
            stage_times: list[tuple[float | None, ...]] = list()
            resetting: list[tuple[float | None, float | None]] = list()
            next_time: float = fault_clear_time if fault_active and fault_clear_time is not None else math.inf
            for timer in timers:
                if timer.relay.breaker in opened:
                    stage_times.append((None,) * 30)
                    schedule_voltage_reclose(timer, current_fault, fault_index, fault_energized, now, events)
                    resetting.append(open_relay_reset_times(timer, objects, current_fault,
                                                           fault_index, fault_energized))
                    if timer.close_time is not None:
                        next_time = min(next_time, timer.close_time)
                    else:
                        pass
                else:
                    if timer.open_time is not None:
                        next_time = min(next_time, timer.open_time)
                    else:
                        pass
                    copied_relay = objects.get(timer.relay.idtag, None)
                    if isinstance(copied_relay, OvercurrentRelayDevice):
                        if fault_energized:
                            result: RelayFaultResult = evaluate_device_fault(current_fault, copied_relay, fault_index,
                                                                             shot_index=timer.shot_index)
                        else:
                            result = evaluate_prefault_device(current_fault, copied_relay, timer.shot_index)
                        phase_time: float | None = result.phase_time
                        ground_time: float | None = result.ground_time
                        relay_times: tuple[float | None, ...] = relay_stage_times(timer, result)
                        stage_times.append(relay_times)
                        reset_times = relay_reset_times(timer, result)
                        resetting.append(reset_times)
                        next_time = schedule_relay_stages(timer, relay_times, now, next_time, reset_times)
                        reset_deadline = (update_reset_deadline(timer, phase_time, ground_time, result.negative_time, now,
                                                          result.undervoltage_time is not None or
                                                          result.overvoltage_time is not None or
                                                          result.reverse_power_time is not None or
                                                          result.negative_voltage_time is not None or
                                                          any(time is not None for time in result.directional_times) or
                                                          any(time is not None for zone in (result.distance_times, result.distance_zone2_times,
                                                                                           result.distance_zone3_times)
                                                              for time in zone))
                                          if timer.open_time is None else None)
                        if reset_deadline is not None:
                            next_time = min(next_time, reset_deadline)
                        else:
                            pass
                    else:
                        raise ValueError('Cannot map a relay to the switched circuit')
            if not math.isfinite(next_time):
                running = False
            else:
                # Advance all operating stages to the next trip or breaker event.
                elapsed: float = max(0.0, next_time - now)
                now = next_time
                for index, timer in enumerate(timers):
                    targets = advance_relay_stages(timer, stage_times[index], elapsed, resetting[index])
                    if timer.relay.breaker not in opened and targets:
                        breaker: BranchParent | None = timer.relay.breaker
                        if breaker is None:
                            raise ValueError('Relay breaker is missing')
                        elif timer.open_time is None:
                            timer.reset_deadline = None
                            timer.open_time = now + timer.relay.breaker_time
                            events.append(RelayTripEvent(now, timer.relay, breaker, RelayTripAction.TRIP, targets))
                        else:
                            events.append(RelayTripEvent(now, timer.relay, breaker, RelayTripAction.TARGET, targets))
                    else:
                        pass
                    if timer.reset_deadline is not None and timer.reset_deadline <= now + 1e-12:
                        breaker = timer.relay.breaker
                        if breaker is None:
                            raise ValueError('Relay breaker is missing')
                        else:
                            timer.shot_index = 0
                            timer.reset_deadline = None
                            events.append(RelayTripEvent(now, timer.relay, breaker, RelayTripAction.RESET))
                    else:
                        pass
                if fault_active and fault_clear_time is not None and fault_clear_time <= now + 1e-12:
                    fault_active = False
                    events.append(RelayTripEvent(now, None, None, RelayTripAction.FAULT_CLEAR))
                else:
                    pass
                # Open all breakers due at the same instant before recalculating.
                changed: bool = False
                for timer in timers:
                    breaker = timer.relay.breaker
                    if timer.open_time is not None and timer.open_time <= now + 1e-12 and breaker not in opened:
                        if breaker is None:
                            raise ValueError('Relay breaker is missing')
                        else:
                            opened.append(breaker)
                            events.append(RelayTripEvent(now, timer.relay, breaker, RelayTripAction.OPEN))
                            timer.open_time = None
                            if isinstance(timer.relay, RecloserDevice):
                                if timer.shot_index < timer.relay.reclose_count and not timer.reported[7] and not timer.reported[8]:
                                    intervals: list[float] = [timer.relay.interval_1, timer.relay.interval_2,
                                                              timer.relay.interval_3, timer.relay.interval_4]
                                    if timer.relay.voltage_reclose_enabled:
                                        timer.waiting_reclose = True
                                        timer.close_time = None
                                    else:
                                        timer.close_time = now + intervals[timer.shot_index]
                                else:
                                    events.append(RelayTripEvent(now, timer.relay, breaker, RelayTripAction.LOCKOUT))
                            else:
                                pass
                            changed = True
                    else:
                        pass
                # Recalculate openings first so simultaneous recloses see the updated voltage.
                opening_changed: bool = changed
                # Reclosing starts a new shot with reset operating fractions.
                for timer in timers:
                    breaker = timer.relay.breaker
                    if not opening_changed and timer.close_time is not None and timer.close_time <= now + 1e-12:
                        if breaker is None or breaker not in opened:
                            raise ValueError('Cannot reclose a breaker that is not open')
                        else:
                            opened.remove(breaker)
                            timer.close_time = None
                            timer.waiting_reclose = False
                            timer.voltage_blocked = False
                            timer.shot_index += 1
                            phase_fraction = timer.fractions[0]
                            ground_fraction = timer.fractions[1]
                            timer.fractions = [phase_fraction, ground_fraction] + [0.0] * 28
                            timer.reported = [False] * 30
                            events.append(RelayTripEvent(now, timer.relay, breaker, RelayTripAction.CLOSE))
                            changed = True
                    else:
                        pass
                if changed:
                    current_fault = recalculate_after_opening(driver, opened, solve_fault=fault_active,
                                                              fault_index=fault_index)
                else:
                    pass
        return RelayTripSequence(events, current_fault, fault_active,
                                 fault_active and not fault_is_deenergized(current_fault, fault_index))

# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Checks for protection time-current curve behaviour."""

import numpy as np
import pytest
from pathlib import Path

from VeraGridEngine.Devices.Protection.time_current_curve import TimeCurrentCurve
from VeraGridEngine.Simulations.ProtectionCoordination.overcurrent import OvercurrentElement, current_curve_operating_time
from VeraGridEngine.Simulations.ProtectionCoordination.overcurrent_relay import BranchTerminal, OvercurrentRelay
from VeraGridEngine.Devices.Protection.relay_device import OvercurrentRelayDevice
from VeraGridEngine.Devices.Protection.coordination_pair import ProtectionCoordinationPair
from VeraGridEngine.Devices.Protection.fuse import FuseDevice
from VeraGridEngine.Devices.Protection.recloser import RecloserDevice
from VeraGridEngine.Devices.Branches.transformer3w import Transformer3W
from VeraGridEngine.Devices.Branches.transformerNw import TransformerNW
from VeraGridEngine.Devices.Injections.shunt import Shunt
from VeraGridEngine.Simulations.ProtectionCoordination.protection_coordination import (evaluate_sequence_fault,
    evaluate_phase_fault, coordination_margin, relay_for_branch, evaluate_study_fault, evaluate_device_fault,
    evaluate_fuse_fault, evaluate_prefault_device)
from VeraGridEngine.Simulations.ShortCircuitStudies.short_circuit_results import ShortCircuitResults
from VeraGridEngine.Simulations.ShortCircuitStudies.study_signature import short_circuit_snapshot_signature
from VeraGridEngine.api import (FileOpen, FileSave, PowerFlowOptions, PowerFlowDriver, ShortCircuitDriver,
                                ShortCircuitOptions, ShortCircuitEvent, FaultType, MethodShortCircuit, DeviceType, Switch,
                                MultiCircuit, Bus, Generator, Line, Load, Transformer2W, ControllableShunt)
from VeraGridEngine.enumerations import ProtectionTimeMode, ProtectionCurvePreset, ResultTypes, ShuntControlMode, DistanceCharacteristic, ProtectionResetMode, RecloseVoltageMode
from VeraGridEngine.Simulations.ProtectionCoordination.protection_coordination_driver import (CoordinationPair,
                                                                                           ProtectionCoordinationDriver)
from VeraGridEngine.Simulations.ProtectionCoordination.protection_sequence_driver import ProtectionSequenceDriver
from VeraGridEngine.Simulations.ProtectionCoordination.time_current_characteristics import (
    ProtectionCharacteristic, ProtectionFaultPoint, coordination_characteristics, characteristic_currents,
    coordination_fault_points,
)
from VeraGridEngine.Simulations.ProtectionCoordination.curve_presets import protection_curve_preset
from VeraGridEngine.Simulations.PowerFlow3ph.power_flow_driver_3ph import PowerFlowDriver3Ph
from VeraGridEngine.enumerations import PhasesShortCircuit
from VeraGridEngine.Simulations.ProtectionCoordination.recloser_sequence import (RecloserAction,
    calculate_recloser_sequence, calculate_device_recloser_sequence)
from VeraGridEngine.Compilers.circuit_to_data import compile_numerical_circuit_at
from VeraGridEngine.Simulations.ProtectionCoordination.switching_study import (recalculate_after_opening,
                                                                              recalculate_after_pole_switching)
from VeraGridEngine.Simulations.ProtectionCoordination.relay_trip_sequence import (RelayTripAction, RelayTripTarget,
                                                                                   simulate_relay_trips)


@pytest.mark.parametrize('multiwinding', (False, True))
def test_transformer_and_terminal_deletion_preserves_protection(multiwinding: bool) -> None:
    """Protect all windings when deleting a transformer or any of its terminals.

    :param multiwinding: Use the general N-winding transformer.
    :return: None.
    """
    grid: MultiCircuit = MultiCircuit()
    buses: list[Bus] = [grid.add_bus(Bus(name=f'bus {index}', Vnom=10.0)) for index in range(3)]
    if multiwinding:
        transformer: Transformer3W | TransformerNW = TransformerNW(buses=buses)
        grid.add_transformer_nw(transformer)
        winding = transformer.windings[1]
    else:
        transformer = Transformer3W(bus1=buses[0], bus2=buses[1], bus3=buses[2])
        grid.add_transformer3w(transformer)
        winding = transformer.winding2
    relay: OvercurrentRelayDevice = OvercurrentRelayDevice(device=winding, name='winding protection')
    grid.add_element(relay)
    assert relay in grid.get_element_deletion_blockers(transformer)
    assert relay in grid.get_element_deletion_blockers(buses[0])
    grid.delete_winding(winding)
    grid.delete_element(transformer)
    grid.delete_bus(buses[0], delete_associated=True)
    assert winding in grid.windings and buses[0] in grid.buses
    assert transformer in (grid.transformers_nw if multiwinding else grid.transformers3w)
    grid.delete_element(relay)
    grid.delete_bus(buses[0], delete_associated=True)
    assert buses[0] not in grid.buses and winding not in grid.windings
    assert transformer not in (grid.transformers_nw if multiwinding else grid.transformers3w)


@pytest.mark.parametrize('delete_associated', (False, True))
def test_voltage_supervision_bus_deletion_preserves_recloser(delete_associated: bool, tmp_path: Path) -> None:
    """Keep a separately monitored voltage bus until its recloser is reassigned.

    :param delete_associated: Request deletion of the bus's connected equipment.
    :param tmp_path: Directory for the project round trip.
    :return: None.
    """
    grid: MultiCircuit = MultiCircuit()
    source: Bus = grid.add_bus(Bus(name='source', Vnom=10.0))
    target: Bus = grid.add_bus(Bus(name='target', Vnom=10.0))
    monitored: Bus = grid.add_bus(Bus(name='supervision', Vnom=10.0))
    branch: Line = Line(bus_from=source, bus_to=target, r=0.01, x=0.1)
    grid.add_line(branch)
    recloser: RecloserDevice = RecloserDevice(device=branch)
    recloser.voltage_reclose_bus = monitored
    grid.add_element(recloser)
    assert recloser in grid.get_element_deletion_blockers(monitored)
    grid.delete_bus(monitored, delete_associated=delete_associated)
    assert monitored in grid.buses and recloser.voltage_reclose_bus is monitored
    grid.delete_buses([monitored], delete_associated=delete_associated)
    assert monitored in grid.buses and recloser.voltage_reclose_bus is monitored
    output: Path = tmp_path / 'supervision.veragrid'
    assert not FileSave(grid, str(output)).save().has_errors()
    restored: MultiCircuit = FileOpen(str(output)).open()
    restored_recloser: RecloserDevice = restored.get_elements_by_type(DeviceType.RecloserDevice)[0]
    assert restored_recloser.voltage_reclose_bus.idtag == monitored.idtag
    recloser.voltage_reclose_bus = None
    grid.delete_buses([monitored], delete_associated=delete_associated)
    assert monitored not in grid.buses


@pytest.mark.parametrize('method', (MethodShortCircuit.sequences, MethodShortCircuit.phases))
def test_negative_sequence_protection_coordination_and_operation(method: MethodShortCircuit, tmp_path: Path) -> None:
    """Evaluate and operate a persisted 46 element on a solved unbalanced fault.

    :param method: Sequence or phase-domain fault calculation.
    :param tmp_path: Directory for the project round trip.
    :return: None.
    """
    grid: MultiCircuit = MultiCircuit(Sbase=100.0)
    source: Bus = grid.add_bus(Bus(name='source', Vnom=10.0, is_slack=True))
    target: Bus = grid.add_bus(Bus(name='target', Vnom=10.0))
    grid.add_generator(source, Generator(r0=0.01, x0=0.2, r1=0.01, x1=0.2, r2=0.01, x2=0.2))
    line: Line = Line(bus_from=source, bus_to=target, r=0.01, x=0.1,
                      r0=0.01, x0=0.1, r2=0.01, x2=0.1)
    grid.add_line(line)
    breaker: Switch = Switch(bus_from=source, bus_to=target, r=0.02, x=0.2)
    breaker.reducible = False
    grid.add_switch(breaker)
    grid.add_short_circuit_event(ShortCircuitEvent(device=target, method=method, fault_type=FaultType.LG,
                                                   phases=PhasesShortCircuit.a, r_fault=0.05))
    grid.add_short_circuit_event(ShortCircuitEvent(device=target, method=method, fault_type=FaultType.LLLG,
                                                   phases=PhasesShortCircuit.abc, r_fault=0.05))
    options: PowerFlowOptions = PowerFlowOptions(control_q=False)
    flow: PowerFlowDriver | None = None
    flow3: PowerFlowDriver3Ph | None = None
    if method == MethodShortCircuit.phases:
        flow3 = PowerFlowDriver3Ph(grid, options)
        flow3.run()
        assert flow3.results.converged
    else:
        flow = PowerFlowDriver(grid, options)
        flow.run()
        assert flow.results.converged
    fault: ShortCircuitDriver = ShortCircuitDriver(grid, ShortCircuitOptions(), options,
                                                   None if flow is None else flow.results,
                                                   None if flow3 is None else flow3.results)
    fault.run()
    assert not fault.logger.has_errors(), str(fault.logger)
    a: complex = complex(-0.5, np.sqrt(3.0) / 2.0)
    if method == MethodShortCircuit.phases:
        i2: complex = (fault.results.IfA[1, 0] + a * a * fault.results.IfB[1, 0]
                       + a * fault.results.IfC[1, 0]) / 3.0
    else:
        i2 = fault.results.If2[1, 0]
    current: float = abs(i2) * grid.Sbase * 1000.0 / (np.sqrt(3.0) * source.Vnom)
    assert current > 1.0
    source_z: complex = 0.01 + 0.2j
    line_z: complex = 0.01 + 0.1j
    breaker_z: complex = 0.02 + 0.2j
    equivalent: complex = line_z * breaker_z / (line_z + breaker_z)
    source_voltage: complex = flow.results.voltage[0] if flow is not None else flow3.results.voltage_A[0]
    expected_i2: complex = source_voltage / (3.0 * (source_z + equivalent + 0.05)) * line_z / (line_z + breaker_z)
    assert i2 == pytest.approx(expected_i2, rel=1e-6, abs=1e-7)
    primary: OvercurrentRelayDevice = OvercurrentRelayDevice(device=breaker, breaker=breaker,
                                                              phase_enabled=False, breaker_time=0.05, name='46')
    primary.negative_enabled = True
    primary.negative_pickup = 1.0
    primary.negative_base_current = 100.0
    primary.negative_i2t = 0.2 * (current / 100.0) ** 2
    backup: OvercurrentRelayDevice = OvercurrentRelayDevice(device=line, phase_pickup=1.0, phase_delay=0.8,
                                                             name='backup')
    grid.add_element(primary)
    grid.add_element(backup)
    measured = evaluate_device_fault(fault, primary, 0)
    assert measured.negative_current_a == pytest.approx(current)
    assert measured.negative_time == pytest.approx(0.2)
    assert measured.clearing_time == pytest.approx(0.25)
    primary.terminal_to = True
    assert evaluate_device_fault(fault, primary, 0).negative_current_a == pytest.approx(current)
    primary.terminal_to = False
    primary.negative_pickup = current * 1.01
    assert evaluate_device_fault(fault, primary, 0).negative_time is None
    primary.negative_pickup = 1.0
    balanced = evaluate_device_fault(fault, primary, 1)
    assert balanced.negative_current_a < 1.0 and balanced.negative_time is None
    pair: CoordinationPair = CoordinationPair(primary, backup, 0.3)
    reverse: CoordinationPair = CoordinationPair(backup, primary, 0.3)
    study: ProtectionCoordinationDriver = ProtectionCoordinationDriver(fault, [pair, reverse])
    study.run()
    assert not study.logger.has_errors(), str(study.logger)
    assert study.coordination_results[0].margin == pytest.approx(0.55)
    report = study.results.mdl(ResultTypes.ProtectionNegativeSequenceReport)
    assert report.data[0, 0] == pytest.approx(current)
    assert report.data[0, 1] == pytest.approx(0.2)
    assert report.data[2, 2] == pytest.approx(current)
    assert report.data[2, 3] == pytest.approx(0.2)
    assert study.coordination_results[2].margin == pytest.approx(-0.6)
    assert study.results.mdl(ResultTypes.ProtectionCoordinationReport).data[2, 5] == pytest.approx(0.2)
    voltage, curves = coordination_characteristics(primary, backup)
    assert voltage == pytest.approx(10.0)
    assert any('negative sequence' in curve.label and curve.operating_time(current) == pytest.approx(0.25)
               for curve in curves)
    assert any('negative sequence' in point.label and point.time == pytest.approx(0.25)
               for point in coordination_fault_points(fault, primary, backup, voltage))
    sequence: ProtectionSequenceDriver = ProtectionSequenceDriver(fault, [primary], 0)
    sequence.run()
    assert sequence.sequence is not None
    assert [event.action for event in sequence.sequence.events] == [RelayTripAction.TRIP, RelayTripAction.OPEN]
    assert [event.time for event in sequence.sequence.events] == pytest.approx([0.2, 0.25])
    assert sequence.sequence.events[0].targets == (RelayTripTarget.NEGATIVE_SEQUENCE,)
    assert 'negative sequence (46)' in sequence.results.mdl(ResultTypes.ProtectionSequenceReport).index_c[0]
    direct: OvercurrentRelayDevice = OvercurrentRelayDevice(device=line, breaker=line, phase_pickup=1.0,
                                                            phase_delay=0.1, name='direct line trip')
    grid.add_element(direct)
    direct_sequence: ProtectionSequenceDriver = ProtectionSequenceDriver(fault, [direct], 0)
    direct_sequence.run()
    assert direct_sequence.sequence is not None
    assert [event.action for event in direct_sequence.sequence.events] == [RelayTripAction.TRIP, RelayTripAction.OPEN]
    assert line.active
    assert not direct_sequence.sequence.final_numerical_circuit.passive_branch_data.active[0]
    assert direct_sequence.results.switch_states.tolist() == [[0.0, 0.0, 0.0]]
    grid.delete_element(direct)
    primary.phase_enabled = True
    primary.phase_pickup = 1.0
    primary.phase_delay = 0.2
    primary.ground_enabled = True
    primary.ground_pickup = 1.0
    primary.ground_delay = 0.2
    together = evaluate_device_fault(fault, primary, 0)
    assert together.phase_time == pytest.approx(0.2)
    assert together.ground_time == pytest.approx(0.2)
    assert together.negative_time == pytest.approx(0.2)
    assert together.negative_time is not None
    primary.phase_delay = together.negative_time
    primary.ground_delay = together.negative_time
    simultaneous: ProtectionSequenceDriver = ProtectionSequenceDriver(fault, [primary], 0)
    simultaneous.run()
    assert simultaneous.sequence is not None
    assert simultaneous.sequence.events[0].targets == (RelayTripTarget.PHASE_TIME, RelayTripTarget.GROUND_TIME,
                                                        RelayTripTarget.NEGATIVE_SEQUENCE)
    primary.negative_delay = 0.1
    primary.phase_delay = 0.15
    primary.ground_delay = 0.18
    primary.breaker_time = 0.1
    later_targets: ProtectionSequenceDriver = ProtectionSequenceDriver(fault, [primary], 0)
    later_targets.run()
    assert later_targets.sequence is not None
    assert [event.action for event in later_targets.sequence.events] == [RelayTripAction.TRIP, RelayTripAction.TARGET,
                                                                          RelayTripAction.TARGET, RelayTripAction.OPEN]
    assert [event.time for event in later_targets.sequence.events] == pytest.approx([0.1, 0.15, 0.18, 0.2])
    assert [event.targets for event in later_targets.sequence.events] == [(RelayTripTarget.NEGATIVE_SEQUENCE,),
        (RelayTripTarget.PHASE_TIME,), (RelayTripTarget.GROUND_TIME,), ()]
    trace = later_targets.results.mdl(ResultTypes.ProtectionSequenceReport)
    assert 'target' in trace.index_c[1] and 'phase time' in trace.index_c[1]
    cleared: ProtectionSequenceDriver = ProtectionSequenceDriver(fault, [primary], 0, fault_clear_time=0.12)
    cleared.run()
    assert cleared.sequence is not None
    assert [event.action for event in cleared.sequence.events] == [RelayTripAction.TRIP, RelayTripAction.FAULT_CLEAR,
                                                                   RelayTripAction.OPEN]
    assert [event.time for event in cleared.sequence.events] == pytest.approx([0.1, 0.12, 0.2])
    primary.phase_enabled = False
    primary.ground_enabled = False
    primary.breaker_time = 0.05
    primary.negative_delay = 0.3
    assert evaluate_device_fault(fault, primary, 0).negative_time == pytest.approx(0.3)
    path: Path = tmp_path / 'negative_sequence.veragrid'
    assert not FileSave(grid, str(path)).save().has_errors()
    restored: MultiCircuit = FileOpen(str(path)).open()
    loaded: OvercurrentRelayDevice = restored.get_elements_by_type(DeviceType.OvercurrentRelayDevice)[0]
    assert loaded.negative_enabled and not loaded.phase_enabled
    assert loaded.negative_pickup == pytest.approx(1.0)
    assert loaded.negative_base_current == pytest.approx(100.0)
    assert loaded.negative_i2t == pytest.approx(primary.negative_i2t)
    assert loaded.negative_delay == pytest.approx(0.3)


@pytest.mark.parametrize('method', (MethodShortCircuit.sequences, MethodShortCircuit.phases))
def test_instantaneous_element_starts_its_own_timer_after_switching(method: MethodShortCircuit) -> None:
    """A newly picked-up high-set element must not inherit inverse-time progress.

    :param method: Sequence or phase-domain fault calculation.
    :return: None.
    """
    grid: MultiCircuit = MultiCircuit(Sbase=100.0)
    source: Bus = grid.add_bus(Bus(name='source', Vnom=10.0, is_slack=True))
    target: Bus = grid.add_bus(Bus(name='fault', Vnom=10.0))
    grid.add_generator(source, Generator(r0=0.01, x0=0.2, r1=0.01, x1=0.2, r2=0.01, x2=0.2))
    grid.add_line(Line(bus_from=source, bus_to=target, r=0.01, x=0.1,
                       r0=0.01, x0=0.1, r2=0.01, x2=0.1))
    first: Switch = Switch(bus_from=source, bus_to=target, r=0.02, x=0.2)
    second: Switch = Switch(bus_from=source, bus_to=target, r=0.02, x=0.2)
    first.reducible = False
    second.reducible = False
    grid.add_switch(first)
    grid.add_switch(second)
    grid.add_short_circuit_event(ShortCircuitEvent(device=target, method=method, fault_type=FaultType.LLLG,
                                                   phases=PhasesShortCircuit.abc, r_fault=0.05))
    options: PowerFlowOptions = PowerFlowOptions(control_q=False)
    flow: PowerFlowDriver | None = None
    flow3: PowerFlowDriver3Ph | None = None
    if method == MethodShortCircuit.phases:
        flow3 = PowerFlowDriver3Ph(grid, options)
        flow3.run()
        assert flow3.results.converged
    else:
        flow = PowerFlowDriver(grid, options)
        flow.run()
        assert flow.results.converged
    fault: ShortCircuitDriver = ShortCircuitDriver(grid, ShortCircuitOptions(), options,
                                                   None if flow is None else flow.results,
                                                   None if flow3 is None else flow3.results)
    fault.run()
    assert not fault.logger.has_errors(), str(fault.logger)
    if method == MethodShortCircuit.phases:
        switched: ShortCircuitDriver = recalculate_after_pole_switching(fault, [(first, (False, False, False))])
        before: float = abs(fault.results.IfA[2, 0])
        after: float = abs(switched.results.IfA[2, 0])
    else:
        switched = recalculate_after_opening(fault, [first])
        before = abs(fault.results.If1[2, 0])
        after = abs(switched.results.If1[2, 0])
    assert after > before > 0.0
    base: float = grid.Sbase * 1000.0 / (np.sqrt(3.0) * source.Vnom)
    primary: OvercurrentRelayDevice = OvercurrentRelayDevice(device=first, breaker=first, phase_pickup=1.0,
                                                              phase_delay=0.2)
    backup: OvercurrentRelayDevice = OvercurrentRelayDevice(device=second, breaker=second, phase_pickup=1.0)
    backup.phase_mode = ProtectionTimeMode.Inverse
    backup.phase_curve.parse([[1.0, 0.4]])
    backup.phase_instantaneous = (before + after) * base / 2.0
    grid.add_element(primary)
    grid.add_element(backup)
    sequence: ProtectionSequenceDriver = ProtectionSequenceDriver(fault, [primary, backup], 0)
    sequence.run()
    assert sequence.sequence is not None
    assert [event.action for event in sequence.sequence.events] == [RelayTripAction.TRIP, RelayTripAction.OPEN,
                                                                    RelayTripAction.TRIP, RelayTripAction.OPEN]
    assert [event.time for event in sequence.sequence.events] == pytest.approx([0.2, 0.2, 0.21, 0.21])
    assert sequence.sequence.events[0].targets == (RelayTripTarget.PHASE_TIME,)
    assert sequence.sequence.events[2].targets == (RelayTripTarget.PHASE_INSTANTANEOUS,)
    assert 'phase instantaneous' in sequence.results.mdl(ResultTypes.ProtectionSequenceReport).index_c[2]


@pytest.mark.parametrize('method', (MethodShortCircuit.sequences, MethodShortCircuit.phases))
def test_fault_study_preserves_current_in_healthy_island(method: MethodShortCircuit) -> None:
    """Protection on a separate supplied island must see its normal load current.

    :param method: Sequence or phase-domain fault calculation.
    :return: None.
    """
    grid: MultiCircuit = MultiCircuit(Sbase=100.0)
    fault_source: Bus = grid.add_bus(Bus(name='fault source', Vnom=10.0, is_slack=True))
    fault_bus: Bus = grid.add_bus(Bus(name='fault bus', Vnom=10.0))
    healthy_source: Bus = grid.add_bus(Bus(name='healthy source', Vnom=10.0, is_slack=True))
    healthy_bus: Bus = grid.add_bus(Bus(name='healthy load', Vnom=10.0))
    load_bus: Bus = grid.add_bus(Bus(name='load', Vnom=10.0))
    for bus in (fault_source, healthy_source):
        grid.add_generator(bus, Generator(r0=0.01, x0=0.2, r1=0.01, x1=0.2, r2=0.01, x2=0.2))
    grid.add_line(Line(bus_from=fault_source, bus_to=fault_bus, r=0.01, x=0.1,
                       r0=0.01, x0=0.1, r2=0.01, x2=0.1))
    healthy_line: Line = Line(bus_from=healthy_source, bus_to=healthy_bus, r=0.01, x=0.1,
                              r0=0.01, x0=0.1, r2=0.01, x2=0.1)
    grid.add_line(healthy_line)
    breaker: Switch = Switch(bus_from=healthy_bus, bus_to=load_bus)
    breaker.reducible = False
    breaker.R = 0.001
    breaker.X = 0.001
    grid.add_switch(breaker)
    grid.add_load(load_bus, Load(P=2.0, Q=0.5))
    grid.add_short_circuit_event(ShortCircuitEvent(device=fault_bus, method=method, fault_type=FaultType.LG,
                                                   phases=PhasesShortCircuit.a, r_fault=0.05))
    options: PowerFlowOptions = PowerFlowOptions(control_q=False)
    flow: PowerFlowDriver | None = None
    flow3: PowerFlowDriver3Ph | None = None
    if method == MethodShortCircuit.sequences:
        flow = PowerFlowDriver(grid, options)
        flow.run()
        assert flow.results.converged
        current: complex = flow.results.If[1]
    else:
        flow3 = PowerFlowDriver3Ph(grid, options)
        flow3.run()
        assert flow3.results.converged
        current = flow3.results.If_A[1]
    fault: ShortCircuitDriver = ShortCircuitDriver(grid, ShortCircuitOptions(), options,
                                                   None if flow is None else flow.results,
                                                   None if flow3 is None else flow3.results)
    fault.run()
    assert not fault.logger.has_errors(), str(fault.logger)
    assert fault.results.fault_solved.tolist() == [1]
    if flow is not None:
        assert fault.results.voltage1[2:, 0] == pytest.approx(flow.results.voltage[2:])
        assert fault.results.Sbus1[2:, 0] == pytest.approx(flow.results.Sbus[2:])
        assert fault.results.Sf1[1, 0] == pytest.approx(flow.results.Sf[1])
        assert fault.results.St1[1, 0] == pytest.approx(flow.results.St[1])
        assert fault.results.loading1[1, 0] == pytest.approx(flow.results.loading[1])
    else:
        assert flow3 is not None
        assert fault.results.voltageA[2:, 0] == pytest.approx(flow3.results.voltage_A[2:])
        assert fault.results.voltageB[2:, 0] == pytest.approx(flow3.results.voltage_B[2:])
        assert fault.results.voltageC[2:, 0] == pytest.approx(flow3.results.voltage_C[2:])
        assert fault.results.SbusA[2:, 0] == pytest.approx(flow3.results.Sbus_A[2:])
        assert fault.results.SfA[1, 0] == pytest.approx(flow3.results.Sf_A[1])
        assert fault.results.StA[1, 0] == pytest.approx(flow3.results.St_A[1])
        assert fault.results.loadingA[1, 0] == pytest.approx(flow3.results.loading_A[1])
    relay: OvercurrentRelayDevice = OvercurrentRelayDevice(device=healthy_line, breaker=breaker,
                                                           phase_pickup=1.0, phase_delay=0.2)
    grid.add_element(relay)
    actual = evaluate_device_fault(fault, relay, 0)
    assert actual.phase_current_a == pytest.approx(abs(current) * 100000.0 / (np.sqrt(3.0) * 10.0), rel=1e-5)
    assert actual.phase_time is not None
    fault.results.fault_solved[0] = 0
    with pytest.raises(ValueError, match='verified solved result'):
        evaluate_device_fault(fault, relay, 0)
    fault.results.fault_solved[0] = 1
    fuse: FuseDevice = FuseDevice(device=healthy_line, rated_current=1.0)
    fuse.curve.parse([[1.0, 0.2]])
    assert evaluate_fuse_fault(fault, fuse, 0).phase_currents_a[0] == pytest.approx(actual.phase_current_a, rel=1e-5)
    sequence: ProtectionSequenceDriver = ProtectionSequenceDriver(fault, [relay], 0)
    sequence.run()
    assert sequence.sequence is not None
    assert [event.action for event in sequence.sequence.events] == [RelayTripAction.TRIP, RelayTripAction.OPEN]
    assert [event.time for event in sequence.sequence.events] == pytest.approx([0.2, 0.2])


@pytest.mark.parametrize('method', (MethodShortCircuit.sequences, MethodShortCircuit.phases))
def test_reduced_switch_monitor_sums_junction_currents(method: MethodShortCircuit) -> None:
    """Recover switch phasors through an ideal chain and a branched junction.

    :param method: Sequence or phase-domain fault calculation.
    :return: None.
    """
    grid: MultiCircuit = MultiCircuit(Sbase=100.0)
    source: Bus = grid.add_bus(Bus(name='source', Vnom=10.0, is_slack=True))
    middle: Bus = grid.add_bus(Bus(name='middle', Vnom=10.0))
    junction: Bus = grid.add_bus(Bus(name='junction', Vnom=10.0))
    fault_bus: Bus = grid.add_bus(Bus(name='fault', Vnom=10.0))
    load_bus: Bus = grid.add_bus(Bus(name='load', Vnom=10.0))
    grid.add_generator(source, Generator(r0=0.01, x0=0.2, r1=0.01, x1=0.2, r2=0.01, x2=0.2))
    switch: Switch = Switch(name='feeder switch', bus_from=source, bus_to=middle)
    grid.add_switch(switch)
    grid.add_switch(Switch(name='second ideal switch', bus_from=middle, bus_to=junction))
    first: Line = Line(bus_from=junction, bus_to=fault_bus, r=0.01, x=0.1,
                       r0=0.01, x0=0.1, r2=0.01, x2=0.1)
    second: Line = Line(bus_from=load_bus, bus_to=junction, r=0.02, x=0.15,
                        r0=0.02, x0=0.15, r2=0.02, x2=0.15)
    grid.add_line(first)
    grid.add_line(second)
    grid.add_line(Line(bus_from=source, bus_to=fault_bus, r=0.1, x=0.4,
                       r0=0.1, x0=0.4, r2=0.1, x2=0.4))
    grid.add_load(load_bus, Load(P=1.5, Q=0.2))
    grid.add_short_circuit_event(ShortCircuitEvent(device=fault_bus, method=method, fault_type=FaultType.LG,
                                                   phases=PhasesShortCircuit.a, r_fault=0.05))
    options: PowerFlowOptions = PowerFlowOptions(control_q=False)
    flow: PowerFlowDriver | None = None
    flow3: PowerFlowDriver3Ph | None = None
    if method == MethodShortCircuit.phases:
        flow3 = PowerFlowDriver3Ph(grid, options)
        flow3.run()
        assert flow3.results.converged
    else:
        flow = PowerFlowDriver(grid, options)
        flow.run()
        assert flow.results.converged
    fault: ShortCircuitDriver = ShortCircuitDriver(grid, ShortCircuitOptions(), options,
                                                   None if flow is None else flow.results,
                                                   None if flow3 is None else flow3.results)
    fault.run()
    assert not fault.logger.has_errors(), str(fault.logger)
    a: complex = complex(-0.5, np.sqrt(3.0) / 2.0)
    if method == MethodShortCircuit.sequences:
        i0: complex = fault.results.If0[0, 0] + fault.results.It0[1, 0]
        i1: complex = fault.results.If1[0, 0] + fault.results.It1[1, 0]
        i2: complex = fault.results.If2[0, 0] + fault.results.It2[1, 0]
        phases: tuple[complex, ...] = (i0 + i1 + i2, i0 + a * a * i1 + a * i2,
                                       i0 + a * i1 + a * a * i2)
        assert flow is not None
        prefault: tuple[complex, ...] = (flow.results.If[0] + flow.results.It[1],)
    else:
        phases = (fault.results.IfA[0, 0] + fault.results.ItA[1, 0],
                  fault.results.IfB[0, 0] + fault.results.ItB[1, 0],
                  fault.results.IfC[0, 0] + fault.results.ItC[1, 0])
        assert flow3 is not None
        prefault = (flow3.results.If_A[0] + flow3.results.It_A[1],
                    flow3.results.If_B[0] + flow3.results.It_B[1],
                    flow3.results.If_C[0] + flow3.results.It_C[1])
    base: float = grid.Sbase * 1000.0 / (np.sqrt(3.0) * source.Vnom)
    relay: OvercurrentRelayDevice = OvercurrentRelayDevice(device=switch, phase_pickup=1.0)
    relay.negative_enabled = True
    relay.reverse_power_enabled = True
    relay.reverse_power_pickup = 1.0
    relay.negative_pickup = 1.0
    fuse: FuseDevice = FuseDevice(device=switch, rated_current=1.0)
    fuse.curve.parse([[1.0, 0.2]])
    for terminal_to in (False, True):
        relay.terminal_to = terminal_to
        fuse.terminal_to = terminal_to
        measured = evaluate_device_fault(fault, relay, 0)
        assert measured.phase_current_a == pytest.approx(max(abs(value) for value in phases) * base)
        assert measured.active_power_kw is not None
        assert (measured.active_power_kw < 0.0) == terminal_to
        assert (measured.reverse_power_time is not None) == terminal_to
        prefault_result = evaluate_prefault_device(fault, relay)
        assert prefault_result.active_power_kw is not None
        assert (prefault_result.active_power_kw < 0.0) == terminal_to
        assert measured.ground_current_a == pytest.approx(abs(sum(phases)) * base)
        assert measured.negative_current_a == pytest.approx(abs((phases[0] + a * a * phases[1] + a * phases[2]) / 3) * base)
        assert evaluate_fuse_fault(fault, fuse, 0).phase_currents_a == pytest.approx(tuple(abs(value) * base for value in phases))
        assert evaluate_prefault_device(fault, relay).phase_current_a == pytest.approx(max(abs(value) for value in prefault) * base)
    grid.add_element(fuse)
    grid.add_element(relay)
    relay.breaker = switch
    relay.phase_enabled = False
    relay.negative_enabled = False
    relay.reverse_power_delay = 0.1
    relay.breaker_time = 0.05
    reverse_sequence: ProtectionSequenceDriver = ProtectionSequenceDriver(fault, [relay], 0)
    reverse_sequence.run()
    assert reverse_sequence.sequence is not None, str(reverse_sequence.logger)
    assert [event.action for event in reverse_sequence.sequence.events] == [RelayTripAction.TRIP, RelayTripAction.OPEN]
    assert reverse_sequence.sequence.events[0].targets == (RelayTripTarget.REVERSE_POWER,)
    assert [event.time for event in reverse_sequence.sequence.events] == pytest.approx([0.1, 0.15])
    relay.phase_enabled = True
    relay.negative_enabled = True
    relay.breaker_time = 0.0
    recloser: RecloserDevice = RecloserDevice(device=switch, name='ideal-switch recloser')
    recloser.breaker = switch
    recloser.phase_pickup = 1.0
    recloser.phase_delay = 0.2
    recloser.reclose_count = 1
    grid.add_element(recloser)
    reclose_sequence: ProtectionSequenceDriver = ProtectionSequenceDriver(fault, [recloser], 0)
    reclose_sequence.run()
    assert reclose_sequence.sequence is not None, str(reclose_sequence.logger)
    assert [event.action for event in reclose_sequence.sequence.events] == [
        RelayTripAction.TRIP, RelayTripAction.OPEN, RelayTripAction.CLOSE, RelayTripAction.TRIP,
        RelayTripAction.OPEN, RelayTripAction.LOCKOUT]
    assert [event.time for event in reclose_sequence.sequence.events] == pytest.approx([0.2, 0.2, 0.7, 0.9, 0.9, 0.9])
    if method == MethodShortCircuit.phases:
        with pytest.raises(ValueError, match='Individual-pole switching requires'):
            recalculate_after_pole_switching(fault, [(switch, (False, True, True))])
    else:
        pass
    study: ProtectionCoordinationDriver = ProtectionCoordinationDriver(fault, [CoordinationPair(fuse, relay, 0.0)])
    study.run()
    assert not study.logger.has_errors(), str(study.logger)
    assert study.coordination_results[0].primary.phase_current_a == pytest.approx(max(abs(value) for value in phases) * base)
    # A separately solved low-impedance switch converges to the reconstructed current.
    reference_grid: MultiCircuit = grid.copy()
    reference_switch: Switch = reference_grid.switch_devices[0]
    reference_switch.reducible = False
    reference_switch.R = 1e-5
    reference_switch.X = 1e-5
    reference_flow: PowerFlowDriver | None = None
    reference_flow3: PowerFlowDriver3Ph | None = None
    if method == MethodShortCircuit.phases:
        reference_flow3 = PowerFlowDriver3Ph(reference_grid, options)
        reference_flow3.run()
        assert reference_flow3.results.converged
    else:
        reference_flow = PowerFlowDriver(reference_grid, options)
        reference_flow.run()
        assert reference_flow.results.converged
    reference_fault: ShortCircuitDriver = ShortCircuitDriver(
        reference_grid, ShortCircuitOptions(), options,
        None if reference_flow is None else reference_flow.results,
        None if reference_flow3 is None else reference_flow3.results)
    reference_fault.run()
    assert not reference_fault.logger.has_errors(), str(reference_fault.logger)
    reference_relay: OvercurrentRelayDevice = reference_grid.get_elements_by_type(DeviceType.OvercurrentRelayDevice)[0]
    reference = evaluate_device_fault(reference_fault, reference_relay, 0)
    assert measured.phase_current_a == pytest.approx(reference.phase_current_a, rel=5e-4)
    assert measured.ground_current_a == pytest.approx(reference.ground_current_a, rel=5e-4)
    assert measured.negative_current_a == pytest.approx(reference.negative_current_a, rel=5e-4)
    assert measured.active_power_kw == pytest.approx(reference.active_power_kw, rel=5e-4)
    relay.terminal_to = False
    reference_relay.terminal_to = False
    assert evaluate_device_fault(fault, relay, 0).active_power_kw == pytest.approx(
        evaluate_device_fault(reference_fault, reference_relay, 0).active_power_kw, rel=5e-4)
    # Finite branches collapsed inside the ideal component cannot supply reliable terminal currents.
    internal_grid: MultiCircuit = grid.copy()
    internal_grid.add_line(Line(bus_from=internal_grid.buses[1], bus_to=internal_grid.buses[2],
                                r=0.02, x=0.1, r0=0.02, x0=0.1, r2=0.02, x2=0.1))
    if method == MethodShortCircuit.phases:
        internal_flow3: PowerFlowDriver3Ph = PowerFlowDriver3Ph(internal_grid, options)
        internal_flow3.run()
        internal_fault: ShortCircuitDriver = ShortCircuitDriver(internal_grid, ShortCircuitOptions(), options,
                                                                None, internal_flow3.results)
    else:
        internal_flow: PowerFlowDriver = PowerFlowDriver(internal_grid, options)
        internal_flow.run()
        internal_fault = ShortCircuitDriver(internal_grid, ShortCircuitOptions(), options, internal_flow.results, None)
    internal_fault.run()
    assert not internal_fault.logger.has_errors(), str(internal_fault.logger)
    internal_relay: OvercurrentRelayDevice = internal_grid.get_elements_by_type(DeviceType.OvercurrentRelayDevice)[0]
    with pytest.raises(ValueError, match='Cannot determine current through a reduced switch'):
        evaluate_device_fault(internal_fault, internal_relay, 0)
    # A parallel ideal path leaves the individual switch currents indeterminate.
    grid.add_switch(Switch(name='ideal bypass', bus_from=source, bus_to=junction))
    if method == MethodShortCircuit.phases:
        assert flow3 is not None
        flow3.run()
        loop_fault: ShortCircuitDriver = ShortCircuitDriver(grid, ShortCircuitOptions(), options, None, flow3.results)
    else:
        assert flow is not None
        flow.run()
        loop_fault = ShortCircuitDriver(grid, ShortCircuitOptions(), options, flow.results, None)
    loop_fault.run()
    assert not loop_fault.logger.has_errors(), str(loop_fault.logger)
    with pytest.raises(ValueError, match='Cannot determine current through a reduced switch'):
        evaluate_device_fault(loop_fault, relay, 0)
    voltage_relay: OvercurrentRelayDevice = OvercurrentRelayDevice(device=switch, breaker=switch,
                                                                    phase_enabled=False, breaker_time=0.05,
                                                                    name='voltage only')
    voltage_relay.terminal_to = True
    voltage_relay.undervoltage_enabled = True
    voltage_relay.undervoltage_pickup = 2.0
    voltage_relay.undervoltage_delay = 0.1
    voltage_relay.negative_voltage_enabled = True
    voltage_relay.negative_voltage_pickup = 1.0
    grid.add_element(voltage_relay)
    backup: OvercurrentRelayDevice = OvercurrentRelayDevice(device=first, phase_pickup=1.0, phase_delay=0.8)
    grid.add_element(backup)
    voltage_result = evaluate_device_fault(loop_fault, voltage_relay, 0)
    assert voltage_result.undervoltage_time == pytest.approx(0.1)
    assert voltage_result.minimum_voltage_pu is not None
    assert voltage_result.phase_current_a == 0.0 and voltage_result.ground_current_a == 0.0
    assert voltage_result.negative_current_a == 0.0 and not voltage_result.current_available
    normal_voltage = evaluate_prefault_device(loop_fault, voltage_relay)
    assert normal_voltage.undervoltage_time == pytest.approx(0.1)
    assert normal_voltage.phase_current_a == 0.0 and not normal_voltage.current_available
    voltage_study: ProtectionCoordinationDriver = ProtectionCoordinationDriver(
        loop_fault, [CoordinationPair(voltage_relay, backup, 0.3)])
    voltage_study.run()
    assert not voltage_study.logger.has_errors(), str(voltage_study.logger)
    assert voltage_study.results.mdl(ResultTypes.ProtectionCoordinationReport).data[0, 0] == 0.0
    assert not voltage_study.results.values_valid[0, 0]
    assert voltage_study.coordination_results[0].margin == pytest.approx(0.65)
    voltage_sequence: ProtectionSequenceDriver = ProtectionSequenceDriver(loop_fault, [voltage_relay], 0)
    voltage_sequence.run()
    assert voltage_sequence.sequence is not None, str(voltage_sequence.logger)
    assert [event.action for event in voltage_sequence.sequence.events] == [RelayTripAction.TRIP, RelayTripAction.OPEN]
    assert voltage_sequence.sequence.events[0].targets == (RelayTripTarget.UNDERVOLTAGE,)
    voltage_relay.directional_enabled = True
    with pytest.raises(ValueError, match='Cannot determine current through a reduced switch'):
        evaluate_device_fault(loop_fault, voltage_relay, 0)


@pytest.mark.parametrize('method', (MethodShortCircuit.sequences, MethodShortCircuit.phases))
def test_reduced_switch_monitor_uses_only_unambiguous_series_current(method: MethodShortCircuit) -> None:
    """Measure an ideal radial switch from its adjacent branch and reject ambiguity.

    :param method: Sequence or phase-domain fault study.
    :return: None.
    """
    grid: MultiCircuit = MultiCircuit(Sbase=100.0)
    source: Bus = grid.add_bus(Bus(name='source', Vnom=10.0, is_slack=True))
    upstream: Bus = grid.add_bus(Bus(name='upstream', Vnom=10.0))
    junction: Bus = grid.add_bus(Bus(name='junction', Vnom=10.0))
    target: Bus = grid.add_bus(Bus(name='downstream', Vnom=10.0))
    fault_bus: Bus = grid.add_bus(Bus(name='fault', Vnom=10.0))
    grid.add_generator(source, Generator(r0=0.01, x0=0.2, r1=0.01, x1=0.2, r2=0.01, x2=0.2))
    backup_switch: Switch = Switch(name='backup switch', bus_from=source, bus_to=upstream)
    grid.add_switch(backup_switch)
    line: Line = Line(bus_from=upstream, bus_to=junction, r=0.01, x=0.1,
                      r0=0.01, x0=0.1, r2=0.01, x2=0.1)
    grid.add_line(line)
    switch: Switch = Switch(name='ideal switch', bus_from=junction, bus_to=target)
    grid.add_switch(switch)
    grid.add_line(Line(bus_from=target, bus_to=fault_bus, r=0.01, x=0.1,
                       r0=0.01, x0=0.1, r2=0.01, x2=0.1))
    grid.add_load(target, Load(P=0.1, Q=0.01))
    grid.add_short_circuit_event(ShortCircuitEvent(device=fault_bus, method=method, fault_type=FaultType.LG,
                                                   phases=PhasesShortCircuit.a, r_fault=0.05))
    options: PowerFlowOptions = PowerFlowOptions(control_q=False)
    if method == MethodShortCircuit.phases:
        flow3: PowerFlowDriver3Ph | None = PowerFlowDriver3Ph(grid, options)
        flow3.run()
        assert flow3.results.converged
        flow: PowerFlowDriver | None = None
    else:
        flow = PowerFlowDriver(grid, options)
        flow.run()
        assert flow.results.converged
        flow3 = None
    fault: ShortCircuitDriver = ShortCircuitDriver(grid, ShortCircuitOptions(), options,
                                                   None if flow is None else flow.results,
                                                   None if flow3 is None else flow3.results)
    fault.run()
    assert not fault.logger.has_errors(), str(fault.logger)
    if method == MethodShortCircuit.phases:
        for voltage in (fault.results.voltageA, fault.results.voltageB, fault.results.voltageC):
            assert voltage[2, 0] == pytest.approx(voltage[3, 0])
    else:
        pass
    switch_relay: OvercurrentRelayDevice = OvercurrentRelayDevice(device=switch, phase_pickup=1.0)
    line_relay: OvercurrentRelayDevice = OvercurrentRelayDevice(device=line, terminal_to=True, phase_pickup=1.0)
    switch_relay.reverse_power_enabled = True
    line_relay.reverse_power_enabled = True
    switch_result = evaluate_device_fault(fault, switch_relay, 0)
    line_result = evaluate_device_fault(fault, line_relay, 0)
    assert switch_result.phase_current_a == pytest.approx(line_result.phase_current_a)
    assert switch_result.ground_current_a == pytest.approx(line_result.ground_current_a)
    assert switch_result.active_power_kw == pytest.approx(-line_result.active_power_kw)
    assert switch_result.reverse_power_time is None
    switch_relay.terminal_to = True
    assert evaluate_device_fault(fault, switch_relay, 0).active_power_kw == pytest.approx(line_result.active_power_kw)
    assert evaluate_prefault_device(fault, switch_relay).active_power_kw == pytest.approx(
        evaluate_prefault_device(fault, line_relay).active_power_kw)
    switch_relay.terminal_to = False
    switch_relay.reverse_power_enabled = False
    line_relay.reverse_power_enabled = False
    assert switch_result.phase_current_a > 1.0
    fuse: FuseDevice = FuseDevice(device=switch, rated_current=1.0, terminal_to=False)
    fuse.curve.parse([[1.0, 0.2]])
    assert evaluate_fuse_fault(fault, fuse, 0).phase_currents_a[0] == pytest.approx(switch_result.phase_current_a)
    fuse.terminal_to = True
    assert evaluate_fuse_fault(fault, fuse, 0).phase_currents_a[0] == pytest.approx(switch_result.phase_current_a)
    grid.add_element(fuse)
    grid.add_element(line_relay)
    study: ProtectionCoordinationDriver = ProtectionCoordinationDriver(fault, [CoordinationPair(fuse, line_relay, 0.0)])
    study.run()
    assert not study.logger.has_errors(), str(study.logger)
    assert study.coordination_results[0].primary.phase_current_a == pytest.approx(switch_result.phase_current_a)
    assert study.coordination_results[0].coordinated is True
    if method == MethodShortCircuit.sequences:
        switch_relay.breaker = switch
        line_relay.breaker = backup_switch
        line_relay.phase_delay = 0.6
        grid.add_element(switch_relay)
        sequence_driver: ProtectionSequenceDriver = ProtectionSequenceDriver(fault, [switch_relay, line_relay], 0)
        sequence_driver.run()
        operation = sequence_driver.sequence
        assert operation is not None
        assert [event.action for event in operation.events] == [RelayTripAction.TRIP, RelayTripAction.OPEN]
        assert [event.time for event in operation.events] == pytest.approx([0.2, 0.2])
        assert switch.active
        assert operation.final_fault is None
        assert operation.fault_active and not operation.fault_energized
        assert sequence_driver.results.mdl(ResultTypes.ProtectionSequenceFinalState).data[:, 0].tolist() == [1.0, 0.0]
        assert not operation.final_numerical_circuit.passive_branch_data.active[-1]
        recloser: RecloserDevice = RecloserDevice(device=switch)
        recloser.breaker = switch
        recloser.phase_pickup = 1.0
        recloser.phase_delay = 0.2
        recloser.reclose_count = 1
        grid.add_element(recloser)
        reclosing = simulate_relay_trips(fault, [recloser, line_relay], 0)
        assert [event.action for event in reclosing.events] == [RelayTripAction.TRIP, RelayTripAction.OPEN,
            RelayTripAction.CLOSE, RelayTripAction.TRIP, RelayTripAction.OPEN, RelayTripAction.LOCKOUT]
        assert [event.time for event in reclosing.events] == pytest.approx([0.2, 0.2, 0.7, 0.9, 0.9, 0.9])
    else:
        pass
    # An injection at the shared bus makes the line and switch currents different.
    grid.add_load(junction, Load(P=0.1, Q=0.01))
    if flow3 is not None:
        flow3.run()
        ambiguous: ShortCircuitDriver = ShortCircuitDriver(grid, ShortCircuitOptions(), options, None, flow3.results)
    else:
        assert flow is not None
        flow.run()
        ambiguous = ShortCircuitDriver(grid, ShortCircuitOptions(), options, flow.results, None)
    ambiguous.run()
    assert not ambiguous.logger.has_errors(), str(ambiguous.logger)
    with pytest.raises(ValueError, match='Cannot determine current through a reduced switch'):
        evaluate_device_fault(ambiguous, switch_relay, 0)


@pytest.mark.parametrize('method', (MethodShortCircuit.sequences, MethodShortCircuit.phases))
def test_protection_rejects_fault_study_with_stale_prefault_flow(method: MethodShortCircuit) -> None:
    """Do not coordinate against a fault solved with an outdated power flow.

    :param method: Fault and power-flow domain to exercise.
    :return: None.
    """
    grid: MultiCircuit = MultiCircuit(Sbase=100.0)
    source: Bus = grid.add_bus(Bus(name='source', Vnom=10.0, is_slack=True))
    target: Bus = grid.add_bus(Bus(name='fault', Vnom=10.0))
    grid.add_generator(source, Generator(r0=0.01, x0=0.2, r1=0.01, x1=0.2, r2=0.01, x2=0.2))
    line: Line = Line(bus_from=source, bus_to=target, r=0.01, x=0.1,
                      r0=0.01, x0=0.1, r2=0.01, x2=0.1)
    grid.add_line(line)
    options: PowerFlowOptions = PowerFlowOptions(control_q=False)
    if method == MethodShortCircuit.phases:
        flow3: PowerFlowDriver3Ph | None = PowerFlowDriver3Ph(grid, options)
        flow3.run()
        assert flow3.results.converged
        flow: PowerFlowDriver | None = None
    else:
        flow = PowerFlowDriver(grid, options)
        flow.run()
        assert flow.results.converged
        flow3 = None
    grid.add_short_circuit_event(ShortCircuitEvent(device=target, method=method, fault_type=FaultType.LLLG,
                                                   phases=PhasesShortCircuit.abc, r_fault=0.05))
    line.R = 0.02
    fault: ShortCircuitDriver = ShortCircuitDriver(grid, ShortCircuitOptions(), options,
                                                   None if flow is None else flow.results,
                                                   None if flow3 is None else flow3.results)
    fault.run()
    assert not fault.logger.has_errors(), str(fault.logger)
    relay: OvercurrentRelayDevice = OvercurrentRelayDevice(device=line, phase_pickup=1.0)
    with pytest.raises(ValueError, match='Prefault power flow is missing or stale'):
        evaluate_device_fault(fault, relay, 0)
    if flow3 is not None:
        flow3.run()
        updated: ShortCircuitDriver = ShortCircuitDriver(grid, ShortCircuitOptions(), options, None, flow3.results)
    else:
        assert flow is not None
        flow.run()
        updated = ShortCircuitDriver(grid, ShortCircuitOptions(), options, flow.results, None)
    updated.run()
    assert not updated.logger.has_errors(), str(updated.logger)
    assert evaluate_device_fault(updated, relay, 0).phase_current_a > 1.0


def test_electrical_subobject_changes_invalidate_fault_study(tmp_path: Path) -> None:
    """Reject fault results after changes to transformer or generator subobjects.

    :param tmp_path: Directory used for the circuit round trip.
    :return: None.
    """
    grid: MultiCircuit = MultiCircuit(Sbase=100.0)
    source: Bus = grid.add_bus(Bus(name='source', Vnom=20.0, is_slack=True))
    target: Bus = grid.add_bus(Bus(name='fault', Vnom=10.0))
    generator: Generator = Generator(r0=0.01, x0=0.2, r1=0.01, x1=0.2, r2=0.01, x2=0.2,
                                      use_reactive_power_curve=True)
    generator.q_curve.parse([(0.0, -50.0, 50.0), (100.0, -20.0, 20.0)])
    grid.add_generator(source, generator)
    transformer: Transformer2W = Transformer2W(bus_from=source, bus_to=target, HV=20.0, LV=10.0,
                                                 r=0.01, x=0.1, r0=0.01, x0=0.1, r2=0.01, x2=0.1)
    grid.add_transformer2w(transformer)
    shunt: ControllableShunt = ControllableShunt(number_of_steps=2, b_per_step=1.0, step=1,
                                                   control_mode=ShuntControlMode.Discrete)
    grid.add_controllable_shunt(target, shunt)
    grid.add_short_circuit_event(ShortCircuitEvent(device=target, fault_type=FaultType.LLLG, r_fault=0.01))
    options: PowerFlowOptions = PowerFlowOptions()
    flow: PowerFlowDriver = PowerFlowDriver(grid, options)
    flow.run()
    assert flow.results.converged
    fault: ShortCircuitDriver = ShortCircuitDriver(grid, ShortCircuitOptions(), options, flow.results, None)
    fault.run()
    assert not fault.logger.has_errors(), str(fault.logger)
    relay: OvercurrentRelayDevice = OvercurrentRelayDevice(device=transformer, phase_pickup=1.0)
    original = evaluate_device_fault(fault, relay, 0)
    count: int = transformer.tap_changer.total_positions
    assert transformer.tap_changer.set_impedance_correction_values(np.ones(count), np.full(count, 2.0))
    with pytest.raises(ValueError, match='snapshot changed'):
        evaluate_device_fault(fault, relay, 0)
    new_flow: PowerFlowDriver = PowerFlowDriver(grid, options)
    new_flow.run()
    assert new_flow.results.converged
    new_fault: ShortCircuitDriver = ShortCircuitDriver(grid, ShortCircuitOptions(), options, new_flow.results, None)
    new_fault.run()
    assert not new_fault.logger.has_errors(), str(new_fault.logger)
    assert evaluate_device_fault(new_fault, relay, 0).phase_current_a < original.phase_current_a
    output: Path = tmp_path / 'electrical_subobjects.veragrid'
    assert not FileSave(grid, str(output)).save().has_errors()
    restored: MultiCircuit = FileOpen(str(output)).open()
    assert short_circuit_snapshot_signature(restored) == short_circuit_snapshot_signature(grid)
    generator.q_curve.parse([(0.0, -40.0, 40.0), (100.0, -15.0, 15.0)])
    with pytest.raises(ValueError, match='snapshot changed'):
        evaluate_device_fault(new_fault, relay, 0)
    generator.q_curve.parse([(0.0, -50.0, 50.0), (100.0, -20.0, 20.0)])
    assert evaluate_device_fault(new_fault, relay, 0).phase_current_a > 0.0
    before_shunt: complex = compile_numerical_circuit_at(grid).shunt_data.Y[0]
    shunt.b_steps[0] *= 2.0
    assert compile_numerical_circuit_at(grid).shunt_data.Y[0] != before_shunt
    with pytest.raises(ValueError, match='snapshot changed'):
        evaluate_device_fault(new_fault, relay, 0)


def test_current_curve_interpolation_and_boundaries() -> None:
    """Check pickup, logarithmic interpolation, and the high-current limit.

    :return: None.
    """
    curve: TimeCurrentCurve = TimeCurrentCurve(currents=np.array([1.0, 10.0]),
                                               times=np.array([100.0, 1.0]))
    assert current_curve_operating_time(curve, 0.99) is None
    assert current_curve_operating_time(curve, 1.0) == pytest.approx(100.0)
    assert current_curve_operating_time(curve, np.sqrt(10.0)) == pytest.approx(10.0)
    assert current_curve_operating_time(curve, 20.0) == pytest.approx(1.0)


def test_current_curve_rejects_invalid_points() -> None:
    """Reject invalid curves before taking logarithms.

    :return: None.
    """
    with pytest.raises(ValueError):
        TimeCurrentCurve(currents=np.array([1.0, 1.0]), times=np.array([2.0, 1.0]))


@pytest.mark.parametrize('preset,multiple,expected', (
    (ProtectionCurvePreset.Fast, 4.5, 0.05),
    (ProtectionCurvePreset.Delayed, 4.5, 0.2),
    (ProtectionCurvePreset.FuseT, 4.0, 4.0),
    (ProtectionCurvePreset.FuseK, 4.0, 1.3),
    (ProtectionCurvePreset.ModerateInverse, 2.0, 3.8032),
    (ProtectionCurvePreset.VeryInverse, 2.0, 7.0277),
    (ProtectionCurvePreset.ExtremelyInverse, 2.0, 9.5217),
    (ProtectionCurvePreset.Definite, 1.001, 1.0),
))
def test_tabulated_protection_presets(preset: ProtectionCurvePreset, multiple: float, expected: float) -> None:
    """Verify reference points, boundaries, interpolation and independent edits.

    :param preset: Selected reference curve.
    :param multiple: A tabulated current multiple.
    :param expected: Reference operating time in seconds.
    :return: None.
    """
    curve: TimeCurrentCurve = protection_curve_preset(preset)
    points: list[list[float]] = curve.to_list()
    assert current_curve_operating_time(curve, multiple) == pytest.approx(expected)
    assert current_curve_operating_time(curve, points[0][0] * 0.99) is None
    assert current_curve_operating_time(curve, points[-1][0] * 2.0) == pytest.approx(points[-1][1])
    midpoint: float = float(np.sqrt(points[0][0] * points[1][0]))
    assert current_curve_operating_time(curve, midpoint) == pytest.approx(np.sqrt(points[0][1] * points[1][1]))
    curve.parse([[1.0, 999.0]])
    assert current_curve_operating_time(protection_curve_preset(preset), multiple) == pytest.approx(expected)


def test_overcurrent_element_stages() -> None:
    """Check pickup, time dial, and first-shot instantaneous operation.

    :return: None.
    """
    curve: TimeCurrentCurve = TimeCurrentCurve(np.array([1.0, 10.0]), np.array([10.0, 1.0]))
    element: OvercurrentElement = OvercurrentElement(pickup=100.0, curve=curve, time_multiplier=0.5,
                                                     instantaneous_pickup=1000.0)
    assert element.operating_time(99.0) is None
    assert element.operating_time(1000.0) == pytest.approx(0.01)
    assert element.operating_time(1000.0, instantaneous_enabled=False) == pytest.approx(0.5)
    element.instantaneous_time = 1.0
    assert element.operating_time(1000.0) == pytest.approx(0.5)


def test_fault_coordination_from_sequence_results() -> None:
    """Evaluate terminal currents and grading for a single line-to-ground fault.

    :return: None.
    """
    results: ShortCircuitResults = ShortCircuitResults(nsc=1, n=2, m=1, n_hvdc=0, n_vsc=0,
                                                        bus_names=np.array(['a', 'b']),
                                                        branch_names=np.array(['line']),
                                                        hvdc_names=np.array([]), vsc_names=np.array([]),
                                                        sc_names=np.array(['fault']), bus_types=np.ones(2, dtype=int))
    results.If0[0, 0] = 1.0
    results.If1[0, 0] = 1.0
    results.If2[0, 0] = 1.0
    primary: OvercurrentRelay = OvercurrentRelay('primary', 0, BranchTerminal.FROM, 100.0,
                                                  OvercurrentElement(200.0, definite_time=0.2), None, 0.05)
    backup: OvercurrentRelay = OvercurrentRelay('backup', 0, BranchTerminal.FROM, 100.0,
                                                 None, OvercurrentElement(200.0, definite_time=0.6), 1.0)
    primary_result = evaluate_sequence_fault(primary, results, 0)
    backup_result = evaluate_sequence_fault(backup, results, 0)
    assert primary_result.phase_current_a == pytest.approx(300.0)
    assert backup_result.ground_current_a == pytest.approx(300.0)
    assert coordination_margin(primary_result, backup_result) == pytest.approx(0.35)
    results.IfA[0, 0] = 3.0
    results.IfB[0, 0] = 0.0
    results.IfC[0, 0] = 0.0
    phase_result = evaluate_phase_fault(primary, results, 0)
    assert phase_result.phase_current_a == pytest.approx(primary_result.phase_current_a)
    assert phase_result.ground_current_a == pytest.approx(primary_result.ground_current_a)
    assert phase_result.clearing_time == pytest.approx(primary_result.clearing_time)
    results.ItA[0, 0] = 1.0
    results.ItB[0, 0] = -0.5 + 0.5j
    results.ItC[0, 0] = -0.5 - 0.5j
    to_relay: OvercurrentRelay = OvercurrentRelay('to', 0, BranchTerminal.TO, 100.0,
                                                   OvercurrentElement(50.0, definite_time=0.2), None)
    assert evaluate_phase_fault(to_relay, results, 0).ground_current_a == pytest.approx(0.0)


def test_relay_on_solved_grid(tmp_path: Path) -> None:
    """Run a real power flow and fault, then evaluate a connected relay.

    :return: None.
    """
    path: Path = Path(__file__).resolve().parents[1] / 'data' / 'grids' / 'IEEE39_1W.gridcal'
    grid = FileOpen(str(path)).open()
    options: PowerFlowOptions = PowerFlowOptions()
    power_flow: PowerFlowDriver = PowerFlowDriver(grid, options)
    power_flow.run()
    grid.add_short_circuit_event(ShortCircuitEvent(device=grid.buses[16], fault_type=FaultType.LLLG,
                                                   method=MethodShortCircuit.sequences))
    driver: ShortCircuitDriver = ShortCircuitDriver(grid, ShortCircuitOptions(), options, power_flow.results, None)
    driver.run()
    assert not driver.logger.has_errors(), str(driver.logger)
    branch_index: int = int(np.argmax(np.abs(driver.results.If1[:, 0])))
    branch = grid.get_branches(add_hvdc=False, add_vsc=False, add_switch=True)[branch_index]
    other_branch = grid.get_branches(add_hvdc=False, add_vsc=False, add_switch=True)[(branch_index + 1)
                                                                                    % len(driver.results.branch_names)]
    other_branch.name = branch.name
    relay: OvercurrentRelay = relay_for_branch(driver, branch, BranchTerminal.FROM,
                                               OvercurrentElement(1.0, definite_time=0.2), None, 0.05)
    result = evaluate_study_fault(driver, relay, 0)
    assert result.phase_current_a > 1.0
    assert result.clearing_time == pytest.approx(0.25)
    extra_fault: ShortCircuitEvent = ShortCircuitEvent(device=grid.buses[0])
    grid.add_short_circuit_event(extra_fault)
    with pytest.raises(ValueError, match='snapshot changed'):
        evaluate_study_fault(driver, relay, 0)
    grid.delete_short_circuit_event(extra_fault)
    resistance: float = branch.R
    branch.R = resistance + 0.01
    with pytest.raises(ValueError, match='snapshot changed'):
        evaluate_study_fault(driver, relay, 0)
    branch.R = resistance
    assert evaluate_study_fault(driver, relay, 0).clearing_time == pytest.approx(0.25)
    assert evaluate_device_fault(driver, OvercurrentRelayDevice(device=branch, phase_pickup=1.0,
                                                                breaker_time=0.05), 0).clearing_time == pytest.approx(0.25)
    inverse: OvercurrentRelayDevice = OvercurrentRelayDevice(device=branch, phase_pickup=1.0, breaker_time=0.05)
    inverse.phase_mode = ProtectionTimeMode.Inverse
    inverse.phase_curve.parse([[1.0, 10.0], [2.0, 1.0]])
    inverse.phase_time_multiplier = 0.5
    with pytest.raises(ValueError):
        inverse.phase_pickup = -1.0
    with pytest.raises(ValueError):
        inverse.phase_time_multiplier = float('nan')
    with pytest.raises(ValueError):
        inverse.device = grid.buses[0]
    assert inverse.device is branch
    assert inverse.phase_pickup == 1.0
    assert evaluate_device_fault(driver, inverse, 0).clearing_time == pytest.approx(0.55)
    inverse.phase_instantaneous = 2.0
    assert evaluate_device_fault(driver, inverse, 0).clearing_time == pytest.approx(0.06)
    fuse: FuseDevice = FuseDevice(device=branch, name='fuse', rated_current=1.0, delay=0.1)
    fuse.curve.parse([[1.0, 10.0], [2.0, 1.0]])
    grid.add_element(fuse)
    fuse_result = evaluate_fuse_fault(driver, fuse, 0)
    assert fuse_result.clearing_time == pytest.approx(1.1)
    fuse_backup: OvercurrentRelayDevice = OvercurrentRelayDevice(device=branch, phase_pickup=1.0, phase_delay=2.0)
    assert coordination_margin(fuse_result, evaluate_device_fault(driver, fuse_backup, 0)) == pytest.approx(0.9)
    grid.add_element(fuse_backup)
    fuse_study: ProtectionCoordinationDriver = ProtectionCoordinationDriver(
        driver, [CoordinationPair(fuse, fuse_backup, 0.5)])
    fuse_study.run()
    assert not fuse_study.logger.has_errors(), str(fuse_study.logger)
    assert fuse_study.coordination_results[0].margin == pytest.approx(0.9)
    grid.delete_element(fuse_backup)
    primary_device: OvercurrentRelayDevice = OvercurrentRelayDevice(device=branch, name='primary',
                                                                     phase_pickup=1.0, phase_delay=0.2, breaker_time=0.05)
    backup_device: OvercurrentRelayDevice = OvercurrentRelayDevice(device=branch, name='backup',
                                                                    phase_pickup=1.0, phase_delay=0.6)
    grid.add_element(primary_device)
    grid.add_element(backup_device)
    study: ProtectionCoordinationDriver = ProtectionCoordinationDriver(
        driver, [CoordinationPair(primary_device, backup_device, 0.3)])
    study.run()
    assert not study.logger.has_errors(), str(study.logger)
    assert len(study.coordination_results) == 1
    assert study.coordination_results[0].margin == pytest.approx(0.35)
    assert study.coordination_results[0].coordinated is True
    table = study.results.mdl(ResultTypes.ProtectionCoordinationReport)
    assert table.data.shape == (1, 10)
    assert table.data[0, 6] == pytest.approx(0.35)
    assert table.data[0, 8] == 1.0
    grid.delete_element(primary_device)
    grid.delete_element(backup_device)
    switch: Switch = Switch(name='breaker', bus_from=grid.buses[0], bus_to=grid.buses[1], active=False)
    grid.add_switch(switch)
    device: OvercurrentRelayDevice = OvercurrentRelayDevice(device=branch, name='relay', phase_pickup=1.0,
                                                            breaker=switch, breaker_time=0.05)
    device.phase_mode = ProtectionTimeMode.Inverse
    device.phase_curve.parse([[1.0, 10.0], [2.0, 1.0]])
    device.phase_time_multiplier = 0.5
    grid.add_element(device)
    recloser: RecloserDevice = RecloserDevice(device=branch, name='recloser')
    recloser.phase_mode = ProtectionTimeMode.Inverse
    recloser.phase_curve.parse([[1.0, 0.2]])
    recloser.phase_delayed_curve.parse([[1.0, 0.6]])
    recloser.phase_instantaneous = 500.0
    recloser.breaker = branch
    fuse.breaker = branch
    recloser.breaker_time = 0.05
    recloser.reclose_count = 1
    recloser.reset_time = 7.5
    with pytest.raises(ValueError):
        recloser.reset_time = -1.0
    grid.add_element(recloser)
    recloser_events = calculate_device_recloser_sequence(recloser, [600.0, 600.0], [0.0, 0.0])
    assert [event.time for event in recloser_events] == pytest.approx([0.06, 0.56, 1.21, 1.21])
    other_device: OvercurrentRelayDevice = OvercurrentRelayDevice(device=branch, name='backup relay')
    other_device.breaker = branch
    grid.add_element(other_device)
    pair_device: ProtectionCoordinationPair = ProtectionCoordinationPair(device, other_device, 0.35)
    grid.add_element(pair_device)
    fuse_pair: ProtectionCoordinationPair = ProtectionCoordinationPair(fuse, other_device, 0.5, name='fuse backup')
    grid.add_element(fuse_pair)
    assert pair_device in grid.get_element_deletion_blockers(device)
    assert fuse_pair in grid.get_element_deletion_blockers(fuse)
    assert device in grid.get_element_deletion_blockers(branch)
    assert fuse in grid.get_element_deletion_blockers(branch)
    assert recloser in grid.get_element_deletion_blockers(branch)
    assert device in grid.get_element_deletion_blockers(switch)
    copied = grid.copy()
    copied_relay = copied.get_elements_by_type(DeviceType.OvercurrentRelayDevice)[0]
    assert copied_relay.device.idtag == branch.idtag
    assert copied_relay.device is not branch
    assert copied_relay.breaker is not switch
    copied_pair = copied.get_elements_by_type(DeviceType.ProtectionCoordinationPairDevice)[0]
    assert copied_pair.primary is copied_relay
    assert copied_pair.backup.idtag == other_device.idtag
    output: Path = tmp_path / 'protection.veragrid'
    assert not FileSave(grid, str(output)).save().has_errors()
    loaded = FileOpen(str(output)).open()
    loaded_relay = loaded.get_elements_by_type(DeviceType.OvercurrentRelayDevice)[0]
    assert loaded_relay.device.idtag == branch.idtag
    assert loaded_relay.breaker.idtag == switch.idtag
    assert loaded.get_elements_by_type(DeviceType.OvercurrentRelayDevice)[1].breaker.idtag == branch.idtag
    assert loaded_relay.phase_pickup == pytest.approx(1.0)
    assert loaded_relay.phase_mode == ProtectionTimeMode.Inverse
    assert loaded_relay.phase_curve.to_list() == [[1.0, 10.0], [2.0, 1.0]]
    assert loaded_relay.phase_time_multiplier == pytest.approx(0.5)
    loaded_pair = loaded.get_elements_by_type(DeviceType.ProtectionCoordinationPairDevice)[0]
    assert loaded_pair.primary is loaded_relay
    assert loaded_pair.backup.idtag == other_device.idtag
    assert loaded_pair.minimum_margin == pytest.approx(0.35)
    loaded_fuse = loaded.get_elements_by_type(DeviceType.FuseDevice)[0]
    assert loaded_fuse.device.idtag == branch.idtag
    assert loaded_fuse.breaker.idtag == branch.idtag
    assert loaded_fuse.curve.to_list() == [[1.0, 10.0], [2.0, 1.0]]
    loaded_fuse_pair = loaded.get_elements_by_type(DeviceType.ProtectionCoordinationPairDevice)[1]
    assert loaded_fuse_pair.primary is loaded_fuse
    loaded_recloser = loaded.get_elements_by_type(DeviceType.RecloserDevice)[0]
    assert loaded_recloser.device.idtag == branch.idtag
    assert loaded_recloser.breaker.idtag == branch.idtag
    assert loaded_recloser.reset_time == pytest.approx(7.5)
    assert loaded_recloser.phase_delayed_curve.to_list() == [[1.0, 0.6]]
    loaded_events = calculate_device_recloser_sequence(loaded_recloser, [600.0, 600.0], [0.0, 0.0])
    assert [event.time for event in loaded_events] == pytest.approx([0.06, 0.56, 1.21, 1.21])
    loaded_power_flow: PowerFlowDriver = PowerFlowDriver(loaded, options)
    loaded_power_flow.run()
    loaded_study: ShortCircuitDriver = ShortCircuitDriver(loaded, ShortCircuitOptions(), options,
                                                           loaded_power_flow.results, None)
    loaded_study.run()
    assert not loaded_study.logger.has_errors(), str(loaded_study.logger)
    assert evaluate_device_fault(loaded_study, loaded_relay, 0).clearing_time == pytest.approx(0.55)
    assert evaluate_fuse_fault(loaded_study, loaded_fuse, 0).clearing_time == pytest.approx(1.1)
    loaded_recloser.phase_instantaneous = 0.0
    loaded_recloser.phase_pickup = 1.0
    assert evaluate_device_fault(loaded_study, loaded_recloser, 0).clearing_time == pytest.approx(0.25)
    loaded_recloser.fast_shots = 0
    assert evaluate_device_fault(loaded_study, loaded_recloser, 0).clearing_time == pytest.approx(0.65)


def test_phase_domain_study() -> None:
    """Evaluate a relay from a solved phase-domain short-circuit study.

    :return: None.
    """
    path: Path = Path(__file__).resolve().parents[3] / 'Grids_and_profiles' / 'grids' / 'IEEE 9 Bus.gridcal'
    grid = FileOpen(str(path)).open()
    for generator in grid.generators:
        generator.R0, generator.X0 = 0.01, 0.08
        generator.R2, generator.X2 = 0.02, 0.10
    options: PowerFlowOptions = PowerFlowOptions()
    power_flow: PowerFlowDriver3Ph = PowerFlowDriver3Ph(grid, options)
    power_flow.run()
    grid.add_short_circuit_event(ShortCircuitEvent(device=grid.buses[4], fault_type=FaultType.LG,
                                                   method=MethodShortCircuit.phases, phases=PhasesShortCircuit.a))
    driver: ShortCircuitDriver = ShortCircuitDriver(grid, ShortCircuitOptions(), options, None, power_flow.results)
    driver.run()
    assert not driver.logger.has_errors(), str(driver.logger)
    branch_index: int = int(np.argmax(np.abs(driver.results.IfA[:, 0])))
    branch = grid.get_branches(add_hvdc=False, add_vsc=False, add_switch=True)[branch_index]
    device: OvercurrentRelayDevice = OvercurrentRelayDevice(device=branch, phase_pickup=1.0)
    result = evaluate_device_fault(driver, device, 0)
    assert result.phase_current_a > 1.0
    assert result.clearing_time == pytest.approx(0.2)


def test_recloser_fast_delayed_and_fault_clearance() -> None:
    """Verify first-shot instantaneous, delayed trip, lockout, and fault clearance.

    :return: None.
    """
    fast: OvercurrentElement = OvercurrentElement(100.0, definite_time=0.2, instantaneous_pickup=500.0)
    delayed: OvercurrentElement = OvercurrentElement(100.0, definite_time=0.6, instantaneous_pickup=500.0)
    events = calculate_recloser_sequence([600.0, 600.0], [0.0, 0.0], fast, delayed, None, None,
                                         1, [0.5], 0.05)
    assert [event.action for event in events] == [RecloserAction.OPEN, RecloserAction.CLOSE,
                                                  RecloserAction.OPEN, RecloserAction.LOCKOUT]
    assert [event.time for event in events] == pytest.approx([0.06, 0.56, 1.21, 1.21])
    cleared = calculate_recloser_sequence([600.0, 0.0], [0.0, 0.0], fast, delayed, None, None,
                                          1, [0.5], 0.05)
    assert [event.action for event in cleared] == [RecloserAction.OPEN, RecloserAction.CLOSE]
    recloser: RecloserDevice = RecloserDevice()
    recloser.phase_enabled = False
    recloser.negative_enabled = True
    recloser.reclose_count = 1
    with pytest.raises(ValueError, match='Negative-sequence currents'):
        calculate_device_recloser_sequence(recloser, [0.0, 0.0], [0.0, 0.0])
    negative = calculate_device_recloser_sequence(recloser, [0.0, 0.0], [0.0, 0.0], [200.0, 0.0])
    assert [event.action for event in negative] == [RecloserAction.OPEN, RecloserAction.CLOSE]
    assert [event.time for event in negative] == pytest.approx([0.25, 0.75])


def test_partial_switch_poles_in_phase_fault_and_persistence(tmp_path: Path) -> None:
    """Compare a partially open parallel breaker with the phase circuit solution.

    :param tmp_path: Directory for a saved grid.
    :return: None.
    """
    grid: MultiCircuit = MultiCircuit(Sbase=100.0)
    source: Bus = grid.add_bus(Bus(name='source', Vnom=10.0, is_slack=True))
    target: Bus = grid.add_bus(Bus(name='fault', Vnom=10.0))
    grid.add_generator(source, Generator(r0=0.01, x0=0.2, r1=0.01, x1=0.2, r2=0.01, x2=0.2))
    line: Line = Line(bus_from=source, bus_to=target, r=0.01, x=0.1,
                      r0=0.01, x0=0.1, r2=0.01, x2=0.1)
    grid.add_line(line)
    switch: Switch = Switch(bus_from=source, bus_to=target, r=0.02, x=0.2, phase_a_closed=False)
    grid.add_switch(switch)
    options: PowerFlowOptions = PowerFlowOptions(control_q=False)
    flow: PowerFlowDriver3Ph = PowerFlowDriver3Ph(grid, options)
    flow.run()
    assert flow.results.converged, str(flow.logger)
    event: ShortCircuitEvent = ShortCircuitEvent(device=target, method=MethodShortCircuit.phases,
                                                  fault_type=FaultType.LLLG, phases=PhasesShortCircuit.abc,
                                                  r_fault=0.05)
    grid.add_short_circuit_event(event)
    fault: ShortCircuitDriver = ShortCircuitDriver(grid, ShortCircuitOptions(), options, None, flow.results)
    fault.run()
    assert not fault.logger.has_errors(), str(fault.logger)
    source_z: complex = 0.01 + 0.2j
    line_z: complex = 0.01 + 0.1j
    switch_z: complex = 0.02 + 0.2j
    parallel_z: complex = line_z * switch_z / (line_z + switch_z)
    switch_b: complex = flow.results.voltage_B[0] / (source_z + parallel_z + 0.05) * line_z / (line_z + switch_z)
    switch_c: complex = flow.results.voltage_C[0] / (source_z + parallel_z + 0.05) * line_z / (line_z + switch_z)
    assert abs(fault.results.IfA[1, 0]) < 1e-9
    assert fault.results.IfB[1, 0] == pytest.approx(switch_b, rel=1e-6, abs=1e-7)
    assert fault.results.IfC[1, 0] == pytest.approx(switch_c, rel=1e-6, abs=1e-7)
    switch.phase_a_closed = True
    switch.reducible = False
    initial_flow: PowerFlowDriver3Ph = PowerFlowDriver3Ph(grid, options)
    initial_flow.run()
    assert initial_flow.results.converged, str(initial_flow.logger)
    initial_fault: ShortCircuitDriver = ShortCircuitDriver(grid, ShortCircuitOptions(), options, None,
                                                            initial_flow.results)
    initial_fault.run()
    assert not initial_fault.logger.has_errors(), str(initial_fault.logger)
    assert abs(initial_fault.results.IfA[1, 0]) > 1.0
    scenario: ShortCircuitDriver = recalculate_after_pole_switching(initial_fault, [(switch, (False, True, True))])
    assert switch.phase_a_closed
    assert not scenario.numerical_circuit.passive_branch_data.phA[-1]
    assert scenario.results.IfA[1, 0] == pytest.approx(fault.results.IfA[1, 0], abs=1e-7)
    assert scenario.results.IfB[1, 0] == pytest.approx(fault.results.IfB[1, 0], abs=1e-7)
    assert scenario.results.IfC[1, 0] == pytest.approx(fault.results.IfC[1, 0], abs=1e-7)
    fuse: FuseDevice = FuseDevice(device=switch, breaker=switch, rated_current=1.0, delay=0.05)
    fuse.curve.parse([[1.0, 0.2]])
    grid.add_element(fuse)
    sequence_driver: ProtectionSequenceDriver = ProtectionSequenceDriver(initial_fault, [fuse], 0)
    sequence_driver.run()
    assert sequence_driver.sequence is not None
    assert [item.action for item in sequence_driver.sequence.events] == [RelayTripAction.FUSE_A,
        RelayTripAction.FUSE_B, RelayTripAction.FUSE_C]
    assert [item.time for item in sequence_driver.sequence.events] == pytest.approx([0.25, 0.25, 0.25])
    assert switch.phase_a_closed and switch.phase_b_closed and switch.phase_c_closed
    final_data = sequence_driver.sequence.final_numerical_circuit.passive_branch_data
    assert not final_data.phA[-1] and not final_data.phB[-1] and not final_data.phC[-1]
    trace = sequence_driver.results.mdl(ResultTypes.ProtectionSequenceReport)
    assert trace.data.shape == (3, 1)
    assert 'fuse phase A open' in trace.index_c[0]
    latched: ProtectionSequenceDriver = ProtectionSequenceDriver(initial_fault, [fuse], 0, fault_clear_time=0.22)
    latched.run()
    assert latched.sequence is not None
    assert [item.action for item in latched.sequence.events] == [RelayTripAction.FAULT_CLEAR, RelayTripAction.FUSE_A,
        RelayTripAction.FUSE_B, RelayTripAction.FUSE_C]
    assert [item.time for item in latched.sequence.events] == pytest.approx([0.22, 0.25, 0.25, 0.25])
    assert not latched.sequence.fault_active
    assert latched.sequence.final_fault is None
    assert latched.sequence.final_power_flow is not None
    assert not latched.sequence.final_numerical_circuit.passive_branch_data.phA[-1]
    event.fault_type = FaultType.LG
    event.phases = PhasesShortCircuit.a
    ground_fault: ShortCircuitDriver = ShortCircuitDriver(grid, ShortCircuitOptions(), options, None,
                                                           initial_flow.results)
    ground_fault.run()
    assert not ground_fault.logger.has_errors(), str(ground_fault.logger)
    ground_sequence: ProtectionSequenceDriver = ProtectionSequenceDriver(ground_fault, [fuse], 0)
    ground_sequence.run()
    assert ground_sequence.sequence is not None
    assert [item.action for item in ground_sequence.sequence.events] == [RelayTripAction.FUSE_A]
    assert ground_sequence.sequence.events[0].time == pytest.approx(0.25)
    final_data = ground_sequence.sequence.final_numerical_circuit.passive_branch_data
    assert not final_data.phA[-1] and final_data.phB[-1] and final_data.phC[-1]
    assert abs(ground_sequence.sequence.final_fault.results.IfA[1, 0]) < 1e-9
    assert abs(ground_sequence.sequence.final_fault.results.IfA[0, 0]) > 0.1
    switch.phase_a_closed = False
    event.method = MethodShortCircuit.sequences
    sequence: ShortCircuitDriver = ShortCircuitDriver(grid, ShortCircuitOptions(), options, None, flow.results)
    sequence.run()
    assert sequence.logger.has_errors()
    assert 'Partially open switches require phase-domain faults' in str(sequence.logger)
    output: Path = tmp_path / 'switch_poles.veragrid'
    assert not FileSave(grid, str(output)).save().has_errors()
    restored: MultiCircuit = FileOpen(str(output)).open()
    assert not restored.switch_devices[0].phase_a_closed
    assert restored.switch_devices[0].phase_b_closed and restored.switch_devices[0].phase_c_closed


def test_fuse_sequence_recalculates_before_backup_picks_up() -> None:
    """A fuse opening raises another fuse's current above pickup in a mesh.

    :return: None.
    """
    grid: MultiCircuit = MultiCircuit(Sbase=100.0)
    source: Bus = grid.add_bus(Bus(name='source', Vnom=10.0, is_slack=True))
    target: Bus = grid.add_bus(Bus(name='fault', Vnom=10.0))
    grid.add_generator(source, Generator(r0=0.01, x0=0.2, r1=0.01, x1=0.2, r2=0.01, x2=0.2))
    grid.add_line(Line(bus_from=source, bus_to=target, r=0.01, x=0.1,
                       r0=0.01, x0=0.1, r2=0.01, x2=0.1))
    first: Switch = Switch(name='first', bus_from=source, bus_to=target, r=0.02, x=0.2)
    second: Switch = Switch(name='second', bus_from=source, bus_to=target, r=0.02, x=0.2)
    first.reducible = False
    second.reducible = False
    grid.add_switch(first)
    grid.add_switch(second)
    grid.add_short_circuit_event(ShortCircuitEvent(device=target, method=MethodShortCircuit.phases,
                                                   fault_type=FaultType.LLLG, phases=PhasesShortCircuit.abc,
                                                   r_fault=0.05))
    options: PowerFlowOptions = PowerFlowOptions(control_q=False)
    flow: PowerFlowDriver3Ph = PowerFlowDriver3Ph(grid, options)
    flow.run()
    assert flow.results.converged
    fault: ShortCircuitDriver = ShortCircuitDriver(grid, ShortCircuitOptions(), options, None, flow.results)
    fault.run()
    assert not fault.logger.has_errors(), str(fault.logger)
    after_first: ShortCircuitDriver = recalculate_after_pole_switching(fault, [(first, (False, False, False))])
    base_a: float = grid.Sbase * 1000.0 / (np.sqrt(3.0) * source.Vnom)
    before_a: float = float(abs(fault.results.IfA[2, 0]) * base_a)
    after_a: float = float(abs(after_first.results.IfA[2, 0]) * base_a)
    assert after_a > before_a
    first_fuse: FuseDevice = FuseDevice(device=first, breaker=first, rated_current=1.0, name='first fuse')
    second_fuse: FuseDevice = FuseDevice(device=second, breaker=second, name='second fuse',
                                         rated_current=(before_a + after_a) / 2.0)
    first_fuse.curve.parse([[1.0, 0.2]])
    second_fuse.curve.parse([[1.0, 0.4]])
    grid.add_element(first_fuse)
    grid.add_element(second_fuse)
    first_fuse.clearing_curve.parse([[0.5, 0.35]])
    fuse_result = evaluate_fuse_fault(fault, first_fuse, 0)
    assert fuse_result.melting_times == pytest.approx((0.2, 0.2, 0.2))
    assert fuse_result.clearing_times == pytest.approx((0.35, 0.35, 0.35))
    reference, characteristics = coordination_characteristics(first_fuse, second_fuse)
    assert characteristics[0].operating_time(before_a) == pytest.approx(0.35)
    assert characteristics[1].operating_time(before_a) == pytest.approx(0.2)
    markers = coordination_fault_points(fault, first_fuse, second_fuse, reference)
    assert any('minimum melting' in point.label and point.time == pytest.approx(0.2) for point in markers)
    assert any('first fuse' in point.label and 'clearing' in point.label
               and point.time == pytest.approx(0.35) for point in markers)
    assert characteristics[0].operating_time(0.75) is None
    first_fuse.delay = 0.07
    assert evaluate_fuse_fault(fault, first_fuse, 0).clearing_times == pytest.approx((0.42, 0.42, 0.42))
    first_fuse.delay = 0.0
    rated_sequence: ProtectionSequenceDriver = ProtectionSequenceDriver(fault, [first_fuse, second_fuse], 0)
    rated_sequence.run()
    assert rated_sequence.sequence is not None, str(rated_sequence.logger)
    assert [event.time for event in rated_sequence.sequence.events] == pytest.approx([0.35] * 3 + [0.75] * 3)
    latched_sequence: ProtectionSequenceDriver = ProtectionSequenceDriver(
        fault, [first_fuse, second_fuse], 0, fault_clear_time=0.25)
    latched_sequence.run()
    assert latched_sequence.sequence is not None, str(latched_sequence.logger)
    assert [event.action for event in latched_sequence.sequence.events] == [RelayTripAction.FAULT_CLEAR,
        RelayTripAction.FUSE_A, RelayTripAction.FUSE_B, RelayTripAction.FUSE_C]
    assert [event.time for event in latched_sequence.sequence.events] == pytest.approx([0.25, 0.35, 0.35, 0.35])
    first_fuse.clearing_curve.parse([[1.0, 0.1]])
    with pytest.raises(ValueError, match='shorter than melting'):
        evaluate_fuse_fault(fault, first_fuse, 0)
    first_fuse.clearing_curve.parse([])
    sequence: ProtectionSequenceDriver = ProtectionSequenceDriver(fault, [first_fuse, second_fuse], 0)
    sequence.run()
    assert sequence.sequence is not None
    assert [event.relay for event in sequence.sequence.events] == [first_fuse] * 3 + [second_fuse] * 3
    assert [event.time for event in sequence.sequence.events] == pytest.approx([0.2] * 3 + [0.6] * 3)
    assert first.phase_a_closed and second.phase_a_closed
    grid.delete_element(second_fuse)
    relay: OvercurrentRelayDevice = OvercurrentRelayDevice(
        device=second, breaker=second, name='backup relay', phase_pickup=(before_a + after_a) / 2.0,
        phase_delay=0.4, breaker_time=0.05)
    relay_peer: OvercurrentRelayDevice = OvercurrentRelayDevice(
        device=second, breaker=second, name='parallel relay', phase_pickup=(before_a + after_a) / 2.0,
        phase_delay=0.41, breaker_time=0.05)
    grid.add_element(relay)
    grid.add_element(relay_peer)
    combined: ProtectionSequenceDriver = ProtectionSequenceDriver(fault, [first_fuse, relay, relay_peer], 0)
    combined.run()
    assert combined.sequence is not None
    assert [event.action for event in combined.sequence.events] == [RelayTripAction.FUSE_A, RelayTripAction.FUSE_B,
        RelayTripAction.FUSE_C, RelayTripAction.TRIP, RelayTripAction.TRIP, RelayTripAction.OPEN]
    assert [event.time for event in combined.sequence.events] == pytest.approx([0.2, 0.2, 0.2, 0.6, 0.61, 0.65])
    assert first.phase_a_closed and second.phase_a_closed
    grid.delete_element(relay)
    grid.delete_element(relay_peer)
    recloser: RecloserDevice = RecloserDevice(device=second, name='backup recloser')
    recloser.breaker = second
    recloser.phase_pickup = (before_a + after_a) / 2.0
    recloser.phase_delay = 0.4
    recloser.breaker_time = 0.05
    recloser.reclose_count = 1
    grid.add_element(recloser)
    combined_recloser: ProtectionSequenceDriver = ProtectionSequenceDriver(fault, [first_fuse, recloser], 0)
    combined_recloser.run()
    assert combined_recloser.sequence is not None
    assert [event.action for event in combined_recloser.sequence.events] == [RelayTripAction.FUSE_A,
        RelayTripAction.FUSE_B, RelayTripAction.FUSE_C, RelayTripAction.TRIP, RelayTripAction.OPEN,
        RelayTripAction.CLOSE, RelayTripAction.TRIP, RelayTripAction.OPEN, RelayTripAction.LOCKOUT]
    assert [event.time for event in combined_recloser.sequence.events] == pytest.approx(
        [0.2, 0.2, 0.2, 0.6, 0.65, 1.15, 1.55, 1.6, 1.6])
    # A fast recloser interrupts the fuse current twice before it can melt.
    first_fuse.device = second
    first_fuse.curve.parse([[1.0, 0.4]])
    recloser.phase_pickup = 1.0
    recloser.phase_delay = 0.2
    recloser.breaker_time = 0.0
    fuse_saving: ProtectionSequenceDriver = ProtectionSequenceDriver(fault, [first_fuse, recloser], 0)
    fuse_saving.run()
    assert fuse_saving.sequence is not None
    assert [event.action for event in fuse_saving.sequence.events] == [RelayTripAction.TRIP, RelayTripAction.OPEN,
        RelayTripAction.CLOSE, RelayTripAction.TRIP, RelayTripAction.OPEN, RelayTripAction.LOCKOUT]
    assert [event.time for event in fuse_saving.sequence.events] == pytest.approx([0.2, 0.2, 0.7, 0.9, 0.9, 0.9])
    recloser.reset_time = 2.0
    temporary: ProtectionSequenceDriver = ProtectionSequenceDriver(fault, [first_fuse, recloser], 0,
                                                                    fault_clear_time=0.3)
    temporary.run()
    assert temporary.sequence is not None
    assert not temporary.sequence.fault_active
    assert temporary.results.mdl(ResultTypes.ProtectionSequenceFinalState).data[:, 0].tolist() == [0.0, 0.0]
    assert temporary.sequence.final_fault is None
    assert temporary.sequence.final_power_flow is not None
    assert temporary.sequence.final_numerical_circuit.passive_branch_data.active[-1]
    assert [event.action for event in temporary.sequence.events] == [RelayTripAction.TRIP, RelayTripAction.OPEN,
        RelayTripAction.FAULT_CLEAR, RelayTripAction.CLOSE, RelayTripAction.RESET]
    assert [event.time for event in temporary.sequence.events] == pytest.approx([0.2, 0.2, 0.3, 0.7, 2.7])
    assert 'fault clears' in temporary.results.labels[2]
    assert first.phase_a_closed and second.phase_a_closed
    # A delayed fuse can interrupt the recloser's reset interval by raising load current.
    grid.add_load(target, Load(P=0.5, Q=0.1))
    loaded_flow: PowerFlowDriver3Ph = PowerFlowDriver3Ph(grid, options)
    loaded_flow.run()
    assert loaded_flow.results.converged
    loaded_fault: ShortCircuitDriver = ShortCircuitDriver(grid, ShortCircuitOptions(), options, None,
                                                           loaded_flow.results)
    loaded_fault.run()
    assert not loaded_fault.logger.has_errors(), str(loaded_fault.logger)
    opened: ShortCircuitDriver = recalculate_after_pole_switching(
        loaded_fault, [(first, (False, False, False))], solve_fault=False)
    assert opened.pf_results3ph is not None
    before_load: float = float(abs(loaded_flow.results.If_A[2]) * base_a)
    after_load: float = float(abs(opened.pf_results3ph.If_A[2]) * base_a)
    assert after_load > before_load > 0.0
    first_fuse.device = first
    first_fuse.curve.parse([[1.0, 0.1]])
    first_fuse.delay = 0.8
    recloser.phase_pickup = (before_load + after_load) / 2.0
    recloser.phase_delay = 0.2
    recloser.reset_time = 0.5
    interrupted: ProtectionSequenceDriver = ProtectionSequenceDriver(loaded_fault, [first_fuse, recloser], 0,
                                                                      fault_clear_time=0.3)
    interrupted.run()
    assert interrupted.sequence is not None
    assert [event.action for event in interrupted.sequence.events] == [RelayTripAction.TRIP, RelayTripAction.OPEN,
        RelayTripAction.FAULT_CLEAR, RelayTripAction.CLOSE, RelayTripAction.FUSE_A, RelayTripAction.FUSE_B,
        RelayTripAction.FUSE_C, RelayTripAction.TRIP, RelayTripAction.OPEN, RelayTripAction.LOCKOUT]
    assert [event.time for event in interrupted.sequence.events] == pytest.approx(
        [0.2, 0.2, 0.3, 0.7, 0.9, 0.9, 0.9, 1.1, 1.1, 1.1])


def test_coordination_curves_use_device_settings_and_common_voltage() -> None:
    """Compare clearing and fast/delayed trip curves across voltage levels.

    :return: None.
    """
    high_from: Bus = Bus(name='high source', Vnom=20.0)
    high_to: Bus = Bus(name='high load', Vnom=20.0)
    low_from: Bus = Bus(name='low source', Vnom=10.0)
    low_to: Bus = Bus(name='low load', Vnom=10.0)
    fuse: FuseDevice = FuseDevice(device=Line(bus_from=high_from, bus_to=high_to), name='primary',
                                  rated_current=100.0, delay=0.05)
    fuse.curve.parse([[1.0, 10.0], [10.0, 1.0]])
    recloser: RecloserDevice = RecloserDevice(device=Line(bus_from=low_from, bus_to=low_to), name='backup')
    recloser.phase_pickup = 100.0
    recloser.phase_mode = ProtectionTimeMode.Inverse
    recloser.phase_curve.parse([[1.0, 4.0], [2.0, 2.0]])
    recloser.phase_delayed_curve.parse([[1.0, 8.0], [2.0, 4.0]])
    recloser.phase_instantaneous = 500.0
    recloser.reclose_count = 1
    reference: float
    curves: list[ProtectionCharacteristic]
    reference, curves = coordination_characteristics(fuse, recloser)
    assert reference == 20.0
    assert len(curves) == 3
    assert curves[0].operating_time(100.0) == pytest.approx(10.05)
    assert curves[1].operating_time(100.0) == pytest.approx(2.0)
    assert curves[2].operating_time(100.0) == pytest.approx(4.0)
    assert curves[1].operating_time(250.0) == pytest.approx(0.01)
    assert curves[2].operating_time(250.0) == pytest.approx(4.0)
    samples: np.ndarray = characteristic_currents(curves)
    assert 250.0 in samples
    assert np.nextafter(250.0, 0.0) in samples
    recloser.fast_shots = 2
    recloser.reclose_count = 2
    reference, curves = coordination_characteristics(fuse, recloser)
    assert len(curves) == 4
    assert curves[1].operating_time(250.0) == pytest.approx(0.01)
    assert curves[2].operating_time(250.0) == pytest.approx(2.0)
    assert curves[3].operating_time(250.0) == pytest.approx(4.0)


def test_fuse_phase_predictions_for_balanced_and_unbalanced_faults() -> None:
    """Report each fuse phase for two faults without duplicating shared fuses.

    :return: None.
    """
    path: Path = Path(__file__).resolve().parents[1] / 'data' / 'grids' / 'IEEE39_1W.gridcal'
    grid = FileOpen(str(path)).open()
    options: PowerFlowOptions = PowerFlowOptions()
    flow: PowerFlowDriver = PowerFlowDriver(grid, options)
    flow.run()
    assert flow.results.converged
    grid.add_short_circuit_event(ShortCircuitEvent(name='ground', device=grid.buses[16], fault_type=FaultType.LG))
    grid.add_short_circuit_event(ShortCircuitEvent(name='three phase', device=grid.buses[16], fault_type=FaultType.LLLG))
    fault: ShortCircuitDriver = ShortCircuitDriver(grid, ShortCircuitOptions(), options, flow.results, None)
    fault.run()
    assert not fault.logger.has_errors(), str(fault.logger)
    index: int = int(np.argmax(np.abs(fault.results.If1[:, 0])))
    branch = grid.get_branches(add_hvdc=False, add_vsc=False, add_switch=True)[index]
    a: complex = complex(-0.5, np.sqrt(3.0) / 2.0)
    i0: complex = fault.results.If0[index, 0]
    i1: complex = fault.results.If1[index, 0]
    i2: complex = fault.results.If2[index, 0]
    current_base: float = grid.Sbase * 1000.0 / (np.sqrt(3.0) * branch.bus_from.Vnom)
    expected: np.ndarray = np.abs(np.array([i0 + i1 + i2, i0 + a * a * i1 + a * i2,
                                           i0 + a * i1 + a * a * i2])) * current_base
    assert max(expected) > min(expected) * 1.01
    fuse: FuseDevice = FuseDevice(device=branch, name='fuse', rated_current=float((max(expected) + min(expected)) / 2),
                                  delay=0.07)
    fuse.curve.parse([[1.0, 10.0], [2.0, 1.0]])
    primary: OvercurrentRelayDevice = OvercurrentRelayDevice(device=branch, name='primary', phase_pickup=1.0)
    backup: OvercurrentRelayDevice = OvercurrentRelayDevice(device=branch, name='backup', phase_pickup=1.0)
    grid.add_element(fuse)
    grid.add_element(primary)
    grid.add_element(backup)
    study: ProtectionCoordinationDriver = ProtectionCoordinationDriver(
        fault, [CoordinationPair(fuse, backup, 0.3), CoordinationPair(primary, fuse, 0.3)])
    study.run()
    assert not study.logger.has_errors(), str(study.logger)
    report = study.results.mdl(ResultTypes.ProtectionFusePhaseReport)
    assert report.data.shape == (2, 9)
    assert np.allclose(report.data[0, [0, 3, 6]], expected)
    for phase in range(3):
        expected_time: float | None = current_curve_operating_time(fuse.curve, expected[phase] / fuse.rated_current)
        if expected_time is None:
            assert np.all(report.data[0, 3 * phase + 1:3 * phase + 3] == 0.0)
            assert not study.results.fuse_values_valid[0, 3 * phase + 1:3 * phase + 3].any()
        else:
            assert report.data[0, 3 * phase + 1] == pytest.approx(expected_time)
            assert report.data[0, 3 * phase + 2] == pytest.approx(expected_time + fuse.delay)
    assert not study.results.fuse_values_valid[0, [1, 4, 7]].all()
    assert study.results.fuse_values_valid[0, [1, 4, 7]].any()
    assert np.allclose(report.data[1, [0, 3, 6]], report.data[1, 0])
    backup.ground_enabled = True
    backup.ground_pickup = 0.01
    backup.ground_delay = 0.9
    reference_voltage: float = 2.0 * branch.bus_from.Vnom
    points: list[ProtectionFaultPoint] = coordination_fault_points(fault, fuse, backup, reference_voltage)
    ground_result = evaluate_device_fault(fault, backup, 0)
    ground_points: list[ProtectionFaultPoint] = [point for point in points
                                                 if point.label == 'ground | backup ground trip']
    assert len(ground_points) == 1
    assert ground_points[0].current == pytest.approx(ground_result.ground_current_a / 2.0)
    assert ground_points[0].time == pytest.approx(0.9)
    for phase, name in enumerate(('A', 'B', 'C')):
        phase_points: list[ProtectionFaultPoint] = [point for point in points
                                                    if point.label == f'ground | fuse phase {name} clearing']
        if not study.results.fuse_values_valid[0, 3 * phase + 1]:
            assert len(phase_points) == 0
        else:
            assert len(phase_points) == 1
            assert phase_points[0].current == pytest.approx(report.data[0, 3 * phase] / 2.0)
            assert phase_points[0].time == pytest.approx(report.data[0, 3 * phase + 2])
    fuse.terminal_to = True
    to_result = evaluate_fuse_fault(fault, fuse, 0)
    i0 = fault.results.It0[index, 0]
    i1 = fault.results.It1[index, 0]
    i2 = fault.results.It2[index, 0]
    to_base: float = grid.Sbase * 1000.0 / (np.sqrt(3.0) * branch.bus_to.Vnom)
    expected_to: np.ndarray = np.abs(np.array([i0 + i1 + i2, i0 + a * a * i1 + a * i2,
                                              i0 + a * i1 + a * a * i2])) * to_base
    assert np.allclose(to_result.phase_currents_a, expected_to)
    # An unbalanced fault can clear one fuse pole before another; grading must use the last one.
    fuse.terminal_to = False
    positive: np.ndarray = expected[expected > 1e-6]
    assert len(positive) >= 2 and max(positive) > min(positive) * 1.01
    fuse.rated_current = float(min(positive) * 0.9)
    fuse.curve.parse([[1.0, 10.0], [float(max(positive) / fuse.rated_current * 1.01), 0.1]])
    fuse_result = evaluate_fuse_fault(fault, fuse, 0)
    clearing: list[float] = [value for value in fuse_result.clearing_times if value is not None]
    assert len(clearing) >= 2
    earliest: float = min(clearing)
    latest: float = max(clearing)
    assert latest > earliest
    backup.ground_enabled = False
    backup.phase_delay = (earliest + latest) / 2.0
    backup_fuse: FuseDevice = FuseDevice(device=branch, name='backup fuse', rated_current=fuse.rated_current)
    backup_fuse.curve.parse([[1.0, backup.phase_delay]])
    grid.add_element(backup_fuse)
    grading: ProtectionCoordinationDriver = ProtectionCoordinationDriver(
        fault, [CoordinationPair(fuse, backup, 0.0), CoordinationPair(fuse, backup_fuse, 0.0)])
    grading.run()
    assert not grading.logger.has_errors(), str(grading.logger)
    assert grading.coordination_results[0].primary.clearing_time == pytest.approx(earliest)
    assert grading.coordination_results[0].primary_grading_clearing_time == pytest.approx(latest)
    grading_report = grading.results.mdl(ResultTypes.ProtectionCoordinationReport)
    for row in (0, 2):
        assert grading_report.data[row, 4] == pytest.approx(latest)
        assert grading_report.data[row, 5] == pytest.approx(backup.phase_delay)
        assert grading_report.data[row, 6] == pytest.approx(backup.phase_delay - latest)
        assert grading_report.data[row, 8] == 0.0
    # Same-terminal fuses are graded by matching poles, not across different phases.
    margin: float = (latest - earliest) / 4.0
    backup_points: list[list[float]] = sorted([[float(current / fuse.rated_current), float(time + margin)]
                                               for current, time in zip(fuse_result.phase_currents_a,
                                                                        fuse_result.clearing_times)
                                               if time is not None])
    by_phase: FuseDevice = FuseDevice(device=branch, name='phase graded fuse', rated_current=fuse.rated_current)
    by_phase.curve.parse(backup_points)
    grid.add_element(by_phase)
    phase_study: ProtectionCoordinationDriver = ProtectionCoordinationDriver(
        fault, [CoordinationPair(fuse, by_phase, margin / 2.0)])
    phase_study.run()
    assert not phase_study.logger.has_errors(), str(phase_study.logger)
    phase_result = phase_study.coordination_results[0]
    assert phase_result.margin == pytest.approx(margin)
    assert phase_result.coordinated is True
    assert min(time for time in phase_result.backup.melting_times if time is not None) - latest < 0.0
    phase_report = phase_study.results.mdl(ResultTypes.ProtectionFusePairReport)
    assert phase_report.data.shape == (6, 8)
    paired_rows: np.ndarray = np.isfinite(phase_report.data[:3, 2])
    assert np.allclose(phase_report.data[:3, 2][paired_rows], margin)
    assert np.all(phase_report.data[:3, 4][paired_rows] == 1.0)
    # A different terminal has no guaranteed phase mapping, so keep conservative grading.
    by_phase.terminal_to = True
    conservative: ProtectionCoordinationDriver = ProtectionCoordinationDriver(
        fault, [CoordinationPair(fuse, by_phase, margin / 2.0)])
    conservative.run()
    assert not conservative.logger.has_errors(), str(conservative.logger)
    assert conservative.coordination_results[0].phase_margins is None
    assert conservative.coordination_results[0].margin == pytest.approx(
        coordination_margin(conservative.coordination_results[0].primary, conservative.coordination_results[0].backup))
    assert conservative.results.mdl(ResultTypes.ProtectionFusePairReport).data.shape == (0, 8)
    by_phase.terminal_to = False
    unmatched: FuseDevice = FuseDevice(device=branch, name='unmatched fuse', rated_current=float(max(expected) * 10))
    unmatched.curve.parse([[1.0, 1.0]])
    grid.add_element(unmatched)
    mismatch: ProtectionCoordinationDriver = ProtectionCoordinationDriver(
        fault, [CoordinationPair(fuse, unmatched, 0.0), CoordinationPair(unmatched, fuse, 0.0)])
    mismatch.run()
    assert not mismatch.logger.has_errors(), str(mismatch.logger)
    assert mismatch.coordination_results[0].margin is None and mismatch.coordination_results[0].coordinated is None
    mismatch_report = mismatch.results.mdl(ResultTypes.ProtectionFusePairReport)
    assert np.any((mismatch_report.data[:3, 5] == 1.0) & (mismatch_report.data[:3, 6] == 0.0))
    assert mismatch.coordination_results[2].margin is None and mismatch.coordination_results[2].coordinated is None
    assert np.any((mismatch_report.data[6:9, 5] == 0.0) & (mismatch_report.data[6:9, 6] == 1.0))
    assert grading.results.mdl(ResultTypes.ProtectionSensitivityReport).data[0].tolist() == [1.0, 1.0]
    no_primary: FuseDevice = FuseDevice(device=branch, name='no primary pickup', rated_current=float(max(expected) * 10))
    no_primary.curve.parse([[1.0, 1.0]])
    no_backup: OvercurrentRelayDevice = OvercurrentRelayDevice(device=branch, name='no backup pickup',
                                                               phase_pickup=float(max(expected) * 10))
    grid.add_element(no_primary)
    grid.add_element(no_backup)
    sensitivity: ProtectionCoordinationDriver = ProtectionCoordinationDriver(fault, [
        CoordinationPair(fuse, no_backup, 0.0), CoordinationPair(no_primary, backup, 0.0),
        CoordinationPair(no_primary, no_backup, 0.0)])
    sensitivity.run()
    assert not sensitivity.logger.has_errors(), str(sensitivity.logger)
    pickup_report = sensitivity.results.mdl(ResultTypes.ProtectionSensitivityReport)
    assert pickup_report.data[[0, 2, 4]].tolist() == [[1.0, 0.0], [0.0, 1.0], [0.0, 0.0]]
    assert np.all(sensitivity.results.values[[0, 2, 4], 6] == 0.0)
    assert np.all(sensitivity.results.values[[0, 2, 4], 8] == 0.0)
    assert not sensitivity.results.values_valid[[0, 2, 4], 6].any()
    assert not sensitivity.results.values_valid[[0, 2, 4], 8].any()


def test_switching_scenario_recalculates_without_mutating_original() -> None:
    """Open a breaker in a copied meshed network and recalculate its fault currents.

    :return: None.
    """
    path: Path = Path(__file__).resolve().parents[1] / 'data' / 'grids' / 'IEEE39_1W.gridcal'
    grid = FileOpen(str(path)).open()
    switch: Switch = Switch(name='scenario breaker', bus_from=grid.buses[0], bus_to=grid.buses[1])
    grid.add_switch(switch)
    options: PowerFlowOptions = PowerFlowOptions()
    flow: PowerFlowDriver = PowerFlowDriver(grid, options)
    flow.run()
    assert flow.results.converged
    grid.add_short_circuit_event(ShortCircuitEvent(device=grid.buses[16], fault_type=FaultType.LLLG))
    base: ShortCircuitDriver = ShortCircuitDriver(grid, ShortCircuitOptions(), options, flow.results, None)
    base.run()
    assert not base.logger.has_errors(), str(base.logger)
    scenario: ShortCircuitDriver = recalculate_after_opening(base, [switch])
    assert scenario.grid is grid
    assert switch.active
    assert not scenario.numerical_circuit.passive_branch_data.active[-1]
    assert scenario.grid.short_circuit_event[0].device is scenario.grid.buses[16]
    assert scenario.results.voltage1.shape == base.results.voltage1.shape
    assert not np.allclose(scenario.results.If1, base.results.If1)
    with pytest.raises(ValueError, match='only once'):
        recalculate_after_opening(base, [switch, switch])
    assert switch.active
    monitor_index: int = int(np.argmax(np.abs(base.results.If1[:, 0])))
    monitored = grid.get_branches(add_hvdc=False, add_vsc=False, add_switch=True)[monitor_index]
    primary: OvercurrentRelayDevice = OvercurrentRelayDevice(device=monitored, name='primary',
                                                              phase_pickup=0.001, phase_delay=0.2,
                                                              breaker=switch, breaker_time=0.05)
    backup: OvercurrentRelayDevice = OvercurrentRelayDevice(device=monitored, name='backup',
                                                             phase_pickup=0.001, phase_delay=0.6,
                                                             breaker=switch, breaker_time=0.05)
    grid.add_element(primary)
    grid.add_element(backup)
    sequence = simulate_relay_trips(base, [primary, backup], 0)
    assert [event.action for event in sequence.events] == [RelayTripAction.TRIP, RelayTripAction.OPEN]
    assert [event.time for event in sequence.events] == pytest.approx([0.2, 0.25])
    assert sequence.events[0].relay is primary
    assert not sequence.final_numerical_circuit.passive_branch_data.active[-1]
    assert switch.active
    direct: OvercurrentRelayDevice = OvercurrentRelayDevice(device=monitored, name='direct branch trip',
                                                            phase_pickup=0.001, phase_delay=0.2,
                                                            breaker=monitored, breaker_time=0.05)
    grid.add_element(direct)
    direct_sequence = simulate_relay_trips(base, [direct], 0)
    direct_data = direct_sequence.final_numerical_circuit.passive_branch_data
    assert [event.action for event in direct_sequence.events] == [RelayTripAction.TRIP, RelayTripAction.OPEN]
    assert monitored.active
    assert not direct_data.active[list(direct_data.idtag).index(monitored.idtag)]
    grid.delete_element(direct)
    backup.phase_delay = 0.21
    overlapping = simulate_relay_trips(base, [primary, backup], 0)
    assert [event.action for event in overlapping.events] == [RelayTripAction.TRIP, RelayTripAction.TRIP,
                                                              RelayTripAction.OPEN]
    assert [event.time for event in overlapping.events] == pytest.approx([0.2, 0.21, 0.25])
    recloser: RecloserDevice = RecloserDevice(device=monitored, name='automatic recloser')
    recloser.breaker = switch
    recloser.phase_pickup = 0.001
    recloser.phase_mode = ProtectionTimeMode.Inverse
    recloser.phase_curve.parse([[1.0, 0.2]])
    recloser.phase_delayed_curve.parse([[1.0, 0.6]])
    recloser.breaker_time = 0.05
    recloser.reclose_count = 1
    grid.add_element(recloser)
    automatic = simulate_relay_trips(base, [recloser], 0)
    assert len(grid.get_elements_by_type(DeviceType.OvercurrentRelayDevice)) == 2
    assert len(grid.get_elements_by_type(DeviceType.RecloserDevice)) == 1
    assert [event.action for event in automatic.events] == [RelayTripAction.TRIP, RelayTripAction.OPEN,
        RelayTripAction.CLOSE, RelayTripAction.TRIP, RelayTripAction.OPEN, RelayTripAction.LOCKOUT]
    assert [event.time for event in automatic.events] == pytest.approx([0.2, 0.25, 0.75, 1.35, 1.4, 1.4])
    assert switch.active
    assert not automatic.final_numerical_circuit.passive_branch_data.active[-1]
    monitored_base: float = grid.Sbase * 1000.0 / (np.sqrt(3.0) * monitored.bus_from.Vnom)
    load_current: float = float(abs(flow.results.If[monitor_index]) * monitored_base)
    fault_current: float = evaluate_device_fault(base, recloser, 0).phase_current_a
    assert fault_current > load_current
    recloser.phase_pickup = (fault_current + load_current) / 2.0
    recloser.reset_time = 2.0
    temporary: ProtectionSequenceDriver = ProtectionSequenceDriver(base, [recloser], 0, fault_clear_time=0.5)
    temporary.run()
    assert temporary.sequence is not None
    assert [event.action for event in temporary.sequence.events] == [RelayTripAction.TRIP, RelayTripAction.OPEN,
        RelayTripAction.FAULT_CLEAR, RelayTripAction.CLOSE, RelayTripAction.RESET]
    assert [event.time for event in temporary.sequence.events] == pytest.approx([0.2, 0.25, 0.5, 0.75, 2.75])
    assert not temporary.sequence.fault_active
    assert switch.active
    immediate: ProtectionSequenceDriver = ProtectionSequenceDriver(base, [recloser], 0, fault_clear_time=0.1)
    immediate.run()
    assert immediate.sequence is not None
    assert [event.action for event in immediate.sequence.events] == [RelayTripAction.FAULT_CLEAR]
    assert immediate.sequence.events[0].time == pytest.approx(0.1)
    assert load_current > 0.01
    recloser.phase_pickup = load_current / 2.0
    load_pickup: ProtectionSequenceDriver = ProtectionSequenceDriver(base, [recloser], 0, fault_clear_time=0.1)
    load_pickup.run()
    assert load_pickup.sequence is not None
    assert [event.action for event in load_pickup.sequence.events[:3]] == [RelayTripAction.FAULT_CLEAR,
        RelayTripAction.TRIP, RelayTripAction.OPEN]
    assert [event.time for event in load_pickup.sequence.events[:3]] == pytest.approx([0.1, 0.2, 0.25])


@pytest.mark.parametrize('method', (MethodShortCircuit.sequences, MethodShortCircuit.phases))
def test_voltage_protection_fault_coordination_and_switching(method: MethodShortCircuit, tmp_path: Path) -> None:
    """Evaluate and operate voltage elements on a solved unbalanced fault.

    :param method: Sequence or phase-domain fault calculation.
    :param tmp_path: Project round-trip directory.
    :return: None.
    """
    grid: MultiCircuit = MultiCircuit(Sbase=100.0)
    source: Bus = grid.add_bus(Bus(name='source', Vnom=10.0, is_slack=True))
    target: Bus = grid.add_bus(Bus(name='target', Vnom=10.0))
    grid.add_generator(source, Generator(r0=0.01, x0=0.2, r1=0.01, x1=0.2, r2=0.01, x2=0.2))
    line: Line = Line(bus_from=source, bus_to=target, r=0.01, x=0.1,
                      r0=0.01, x0=0.1, r2=0.01, x2=0.1)
    grid.add_line(line)
    breaker: Switch = Switch(bus_from=source, bus_to=target, r=0.02, x=0.2)
    breaker.reducible = False
    grid.add_switch(breaker)
    grid.add_short_circuit_event(ShortCircuitEvent(device=target, method=method, fault_type=FaultType.LG,
                                                   phases=PhasesShortCircuit.a, r_fault=0.05))
    options: PowerFlowOptions = PowerFlowOptions(control_q=False)
    flow: PowerFlowDriver | None = None
    flow3: PowerFlowDriver3Ph | None = None
    if method == MethodShortCircuit.phases:
        flow3 = PowerFlowDriver3Ph(grid, options)
        flow3.run()
        assert flow3.results.converged
    else:
        flow = PowerFlowDriver(grid, options)
        flow.run()
        assert flow.results.converged
    fault: ShortCircuitDriver = ShortCircuitDriver(grid, ShortCircuitOptions(), options,
                                                   None if flow is None else flow.results,
                                                   None if flow3 is None else flow3.results)
    fault.run()
    assert not fault.logger.has_errors(), str(fault.logger)
    primary: OvercurrentRelayDevice = OvercurrentRelayDevice(device=breaker, breaker=breaker,
                                                              phase_enabled=False, breaker_time=0.2)
    primary.terminal_to = True
    primary.undervoltage_enabled = True
    primary.undervoltage_pickup = 0.9
    primary.undervoltage_delay = 0.1
    primary.overvoltage_enabled = True
    primary.overvoltage_pickup = 0.5
    primary.overvoltage_delay = 0.2
    backup: OvercurrentRelayDevice = OvercurrentRelayDevice(device=line, phase_pickup=1.0, phase_delay=0.8)
    grid.add_element(primary)
    grid.add_element(backup)
    measured = evaluate_device_fault(fault, primary, 0)
    assert measured.minimum_voltage_pu < 0.9
    assert measured.maximum_voltage_pu > 0.5
    assert measured.undervoltage_time == pytest.approx(0.1)
    assert measured.overvoltage_time == pytest.approx(0.2)
    assert measured.clearing_time == pytest.approx(0.3)
    minimum: float = measured.minimum_voltage_pu
    maximum: float = measured.maximum_voltage_pu
    primary.undervoltage_curve.parse([[minimum / 2.0, 0.05], [minimum, 0.1], [minimum + 0.2, 0.4]])
    primary.overvoltage_curve.parse([[maximum / 2.0, 0.2], [maximum, 0.05], [maximum + 0.2, 0.01]])
    boundary = evaluate_device_fault(fault, primary, 0)
    assert boundary.undervoltage_time == pytest.approx(0.4)
    assert boundary.overvoltage_time == pytest.approx(0.2)
    primary.undervoltage_curve.parse([[minimum / 2.0, 0.05], [(minimum + maximum) / 2.0, 0.1],
                                      [maximum + 0.2, 0.4]])
    primary.overvoltage_curve.parse([[maximum / 2.0, 0.2], [maximum + 0.2, 0.05]])
    primary.undervoltage_pickup = 0.01
    primary.overvoltage_pickup = 2.0
    measured = evaluate_device_fault(fault, primary, 0)
    assert measured.undervoltage_time == pytest.approx(0.1)
    assert measured.overvoltage_time == pytest.approx(0.2)
    study: ProtectionCoordinationDriver = ProtectionCoordinationDriver(fault, [CoordinationPair(primary, backup, 0.3)])
    study.run()
    assert not study.logger.has_errors(), str(study.logger)
    assert study.coordination_results[0].margin == pytest.approx(0.5)
    report = study.results.mdl(ResultTypes.ProtectionVoltageReport)
    assert report.data[0, :4] == pytest.approx([measured.minimum_voltage_pu, measured.maximum_voltage_pu, 0.1, 0.2])
    sequence: ProtectionSequenceDriver = ProtectionSequenceDriver(fault, [primary], 0)
    sequence.run()
    assert sequence.sequence is not None, str(sequence.logger)
    assert [event.action for event in sequence.sequence.events] == [RelayTripAction.TRIP, RelayTripAction.TARGET,
                                                                    RelayTripAction.OPEN]
    assert [event.time for event in sequence.sequence.events] == pytest.approx([0.1, 0.2, 0.3])
    assert sequence.sequence.events[0].targets == (RelayTripTarget.UNDERVOLTAGE,)
    assert sequence.sequence.events[1].targets == (RelayTripTarget.OVERVOLTAGE,)
    primary.overvoltage_enabled = False
    primary.undervoltage_curve.parse([])
    primary.undervoltage_pickup = 0.9
    cleared: ProtectionSequenceDriver = ProtectionSequenceDriver(fault, [primary], 0, fault_clear_time=0.05)
    cleared.run()
    assert cleared.sequence is not None, str(cleared.logger)
    assert [event.action for event in cleared.sequence.events] == [RelayTripAction.FAULT_CLEAR]
    primary.overvoltage_enabled = True
    path: Path = tmp_path / 'voltage_protection.veragrid'
    assert not FileSave(grid, str(path)).save().has_errors()
    restored: MultiCircuit = FileOpen(str(path)).open()
    loaded: OvercurrentRelayDevice = restored.get_elements_by_type(DeviceType.OvercurrentRelayDevice)[0]
    assert loaded.undervoltage_enabled and loaded.overvoltage_enabled
    assert loaded.undervoltage_pickup == pytest.approx(0.9)
    assert loaded.overvoltage_delay == pytest.approx(0.2)
    assert loaded.overvoltage_curve.to_list() == primary.overvoltage_curve.to_list()


@pytest.mark.parametrize('method', (MethodShortCircuit.sequences, MethodShortCircuit.phases))
def test_reverse_power_relay_coordination_and_lockout(method: MethodShortCircuit, tmp_path: Path) -> None:
    """Evaluate terminal power direction and operate a reverse-power recloser.

    :param method: Sequence or phase-domain fault calculation.
    :param tmp_path: Project round-trip directory.
    :return: None.
    """
    grid: MultiCircuit = MultiCircuit(Sbase=100.0)
    source: Bus = grid.add_bus(Bus(name='source', Vnom=10.0, is_slack=True))
    target: Bus = grid.add_bus(Bus(name='target', Vnom=10.0))
    grid.add_generator(source, Generator(r0=0.01, x0=0.2, r1=0.01, x1=0.2, r2=0.01, x2=0.2))
    grid.add_load(target, Load(P=10.0, Q=2.0))
    line: Line = Line(bus_from=source, bus_to=target, r=0.01, x=0.1,
                      r0=0.01, x0=0.1, r2=0.01, x2=0.1)
    grid.add_line(line)
    breaker: Switch = Switch(bus_from=source, bus_to=target, r=0.02, x=0.2)
    breaker.reducible = False
    grid.add_switch(breaker)
    grid.add_short_circuit_event(ShortCircuitEvent(device=target, method=method, fault_type=FaultType.LG,
                                                   phases=PhasesShortCircuit.a, r_fault=0.05))
    options: PowerFlowOptions = PowerFlowOptions(control_q=False)
    flow: PowerFlowDriver | None = None
    flow3: PowerFlowDriver3Ph | None = None
    if method == MethodShortCircuit.phases:
        flow3 = PowerFlowDriver3Ph(grid, options)
        flow3.run()
        assert flow3.results.converged
    else:
        flow = PowerFlowDriver(grid, options)
        flow.run()
        assert flow.results.converged
    fault: ShortCircuitDriver = ShortCircuitDriver(grid, ShortCircuitOptions(), options,
                                                   None if flow is None else flow.results,
                                                   None if flow3 is None else flow3.results)
    fault.run()
    assert not fault.logger.has_errors(), str(fault.logger)
    primary: RecloserDevice = RecloserDevice(device=breaker, name='reverse power')
    primary.breaker = breaker
    primary.phase_enabled = False
    primary.breaker_time = 0.05
    primary.terminal_to = True
    primary.reverse_power_enabled = True
    primary.reverse_power_pickup = 1.0
    primary.reverse_power_delay = 0.1
    backup: OvercurrentRelayDevice = OvercurrentRelayDevice(device=line, phase_pickup=1.0, phase_delay=0.8)
    grid.add_element(primary)
    grid.add_element(backup)
    prefault = evaluate_prefault_device(fault, primary)
    assert prefault.active_power_kw == pytest.approx(-10000.0 / 3.0, rel=1e-5)
    assert prefault.reverse_power_time == pytest.approx(0.1)
    measured = evaluate_device_fault(fault, primary, 0)
    assert measured.active_power_kw < -1.0
    assert measured.reverse_power_time == pytest.approx(0.1)
    assert measured.clearing_time == pytest.approx(0.15)
    if method == MethodShortCircuit.phases:
        expected: float = float(sum((voltage[1, 0] * np.conj(current[1, 0])).real for voltage, current in
                                     ((fault.results.voltageA, fault.results.ItA),
                                      (fault.results.voltageB, fault.results.ItB),
                                      (fault.results.voltageC, fault.results.ItC))) * grid.Sbase * 1000 / 3)
        assert measured.active_power_kw == pytest.approx(expected)
    else:
        pass
    primary.terminal_to = False
    prefault_forward = evaluate_prefault_device(fault, primary)
    assert prefault_forward.active_power_kw > 10000.0 / 3.0 and prefault_forward.reverse_power_time is None
    forward = evaluate_device_fault(fault, primary, 0)
    assert forward.active_power_kw > 0.0 and forward.reverse_power_time is None
    primary.terminal_to = True
    primary.reverse_power_pickup = -measured.active_power_kw * 1.01
    assert evaluate_device_fault(fault, primary, 0).reverse_power_time is None
    primary.reverse_power_pickup = 1.0
    study: ProtectionCoordinationDriver = ProtectionCoordinationDriver(fault, [CoordinationPair(primary, backup, 0.3)])
    study.run()
    assert not study.logger.has_errors(), str(study.logger)
    assert study.coordination_results[0].margin == pytest.approx(0.65)
    report = study.results.mdl(ResultTypes.ProtectionPowerReport)
    assert report.data[0, :2] == pytest.approx([measured.active_power_kw, 0.1])
    sequence: ProtectionSequenceDriver = ProtectionSequenceDriver(fault, [primary], 0)
    sequence.run()
    assert sequence.sequence is not None, str(sequence.logger)
    assert [event.action for event in sequence.sequence.events] == [RelayTripAction.TRIP, RelayTripAction.OPEN,
                                                                    RelayTripAction.LOCKOUT]
    assert [event.time for event in sequence.sequence.events] == pytest.approx([0.1, 0.15, 0.15])
    assert sequence.sequence.events[0].targets == (RelayTripTarget.REVERSE_POWER,)
    path: Path = tmp_path / 'reverse_power.veragrid'
    assert not FileSave(grid, str(path)).save().has_errors()
    restored: MultiCircuit = FileOpen(str(path)).open()
    loaded: RecloserDevice = restored.get_elements_by_type(DeviceType.RecloserDevice)[0]
    assert loaded.reverse_power_enabled and loaded.reverse_power_pickup == pytest.approx(1.0)
    assert loaded.reverse_power_delay == pytest.approx(0.1)


@pytest.mark.parametrize('method', (MethodShortCircuit.sequences, MethodShortCircuit.phases))
def test_negative_voltage_protection_coordination_and_lockout(method: MethodShortCircuit, tmp_path: Path) -> None:
    """Operate a persisted 47 element for unbalanced but not balanced faults.

    :param method: Sequence or phase-domain fault calculation.
    :param tmp_path: Project round-trip directory.
    :return: None.
    """
    grid: MultiCircuit = MultiCircuit(Sbase=100.0)
    source: Bus = grid.add_bus(Bus(name='source', Vnom=10.0, is_slack=True))
    target: Bus = grid.add_bus(Bus(name='target', Vnom=10.0))
    grid.add_generator(source, Generator(r0=0.01, x0=0.2, r1=0.01, x1=0.2, r2=0.01, x2=0.2))
    line: Line = Line(bus_from=source, bus_to=target, r=0.01, x=0.1,
                      r0=0.01, x0=0.1, r2=0.01, x2=0.1)
    grid.add_line(line)
    breaker: Switch = Switch(bus_from=source, bus_to=target, r=0.02, x=0.2)
    breaker.reducible = False
    grid.add_switch(breaker)
    grid.add_short_circuit_event(ShortCircuitEvent(device=target, method=method, fault_type=FaultType.LG,
                                                   phases=PhasesShortCircuit.a, r_fault=0.05))
    grid.add_short_circuit_event(ShortCircuitEvent(device=target, method=method, fault_type=FaultType.LLLG,
                                                   phases=PhasesShortCircuit.abc, r_fault=0.05))
    options: PowerFlowOptions = PowerFlowOptions(control_q=False)
    flow: PowerFlowDriver | None = None
    flow3: PowerFlowDriver3Ph | None = None
    if method == MethodShortCircuit.phases:
        flow3 = PowerFlowDriver3Ph(grid, options)
        flow3.run()
        assert flow3.results.converged
    else:
        flow = PowerFlowDriver(grid, options)
        flow.run()
        assert flow.results.converged
    fault: ShortCircuitDriver = ShortCircuitDriver(grid, ShortCircuitOptions(), options,
                                                   None if flow is None else flow.results,
                                                   None if flow3 is None else flow3.results)
    fault.run()
    assert not fault.logger.has_errors(), str(fault.logger)
    a: complex = complex(-0.5, np.sqrt(3.0) / 2.0)
    if method == MethodShortCircuit.phases:
        v2: complex = (fault.results.voltageA[1, 0] + a * a * fault.results.voltageB[1, 0]
                       + a * fault.results.voltageC[1, 0]) / 3.0
    else:
        v2 = fault.results.voltage2[1, 0]
    assert abs(v2) > 0.01
    primary: RecloserDevice = RecloserDevice(device=breaker, name='negative voltage')
    primary.breaker = breaker
    primary.phase_enabled = False
    primary.terminal_to = True
    primary.breaker_time = 0.05
    primary.negative_voltage_enabled = True
    primary.negative_voltage_pickup = float(abs(v2) / 2.0)
    primary.negative_voltage_delay = 0.1
    backup: OvercurrentRelayDevice = OvercurrentRelayDevice(device=line, phase_pickup=1.0, phase_delay=0.8)
    grid.add_element(primary)
    grid.add_element(backup)
    measured = evaluate_device_fault(fault, primary, 0)
    assert measured.negative_voltage_pu == pytest.approx(abs(v2))
    assert measured.negative_voltage_time == pytest.approx(0.1)
    assert measured.clearing_time == pytest.approx(0.15)
    assert evaluate_device_fault(fault, primary, 1).negative_voltage_time is None
    assert evaluate_prefault_device(fault, primary).negative_voltage_time is None
    primary.negative_voltage_pickup = float(abs(v2) * 1.01)
    assert evaluate_device_fault(fault, primary, 0).negative_voltage_time is None
    primary.negative_voltage_pickup = float(abs(v2) / 2.0)
    study: ProtectionCoordinationDriver = ProtectionCoordinationDriver(fault, [CoordinationPair(primary, backup, 0.3)])
    study.run()
    assert not study.logger.has_errors(), str(study.logger)
    assert study.coordination_results[0].margin == pytest.approx(0.65)
    report = study.results.mdl(ResultTypes.ProtectionNegativeVoltageReport)
    assert report.data[0, :2] == pytest.approx([abs(v2), 0.1])
    sequence: ProtectionSequenceDriver = ProtectionSequenceDriver(fault, [primary], 0)
    sequence.run()
    assert sequence.sequence is not None, str(sequence.logger)
    assert [event.action for event in sequence.sequence.events] == [RelayTripAction.TRIP, RelayTripAction.OPEN,
                                                                    RelayTripAction.LOCKOUT]
    assert [event.time for event in sequence.sequence.events] == pytest.approx([0.1, 0.15, 0.15])
    assert sequence.sequence.events[0].targets == (RelayTripTarget.NEGATIVE_VOLTAGE,)
    path: Path = tmp_path / 'negative_voltage.veragrid'
    assert not FileSave(grid, str(path)).save().has_errors()
    restored: MultiCircuit = FileOpen(str(path)).open()
    loaded: RecloserDevice = restored.get_elements_by_type(DeviceType.RecloserDevice)[0]
    assert loaded.negative_voltage_enabled
    assert loaded.negative_voltage_pickup == pytest.approx(primary.negative_voltage_pickup)
    assert loaded.negative_voltage_delay == pytest.approx(0.1)


@pytest.mark.parametrize('method', (MethodShortCircuit.sequences, MethodShortCircuit.phases))
def test_directional_overcurrent_regions_and_operation(method: MethodShortCircuit, tmp_path: Path) -> None:
    """Exercise directional regions, time curves and trips on a solved fault.

    :param method: Sequence or phase-domain fault calculation.
    :param tmp_path: Project round-trip directory.
    :return: None.
    """
    grid: MultiCircuit = MultiCircuit(Sbase=100.0)
    source: Bus = grid.add_bus(Bus(name='source', Vnom=10.0, is_slack=True))
    target: Bus = grid.add_bus(Bus(name='target', Vnom=10.0))
    grid.add_generator(source, Generator(r0=0.01, x0=0.2, r1=0.01, x1=0.2, r2=0.01, x2=0.2))
    line: Line = Line(bus_from=source, bus_to=target, r=0.01, x=0.1,
                      r0=0.01, x0=0.1, r2=0.01, x2=0.1)
    grid.add_line(line)
    breaker: Switch = Switch(bus_from=source, bus_to=target, r=0.02, x=0.2)
    breaker.reducible = False
    grid.add_switch(breaker)
    grid.add_short_circuit_event(ShortCircuitEvent(device=target, method=method, fault_type=FaultType.LG,
                                                   phases=PhasesShortCircuit.a, r_fault=0.05))
    options: PowerFlowOptions = PowerFlowOptions(control_q=False)
    flow: PowerFlowDriver | None = None
    flow3: PowerFlowDriver3Ph | None = None
    if method == MethodShortCircuit.phases:
        flow3 = PowerFlowDriver3Ph(grid, options)
        flow3.run()
        assert flow3.results.converged
    else:
        flow = PowerFlowDriver(grid, options)
        flow.run()
        assert flow.results.converged
    fault: ShortCircuitDriver = ShortCircuitDriver(grid, ShortCircuitOptions(), options,
                                                   None if flow is None else flow.results,
                                                   None if flow3 is None else flow3.results)
    fault.run()
    assert not fault.logger.has_errors(), str(fault.logger)
    primary: OvercurrentRelayDevice = OvercurrentRelayDevice(device=breaker, breaker=breaker, phase_enabled=False,
                                                              breaker_time=0.05, name='directional')
    primary.terminal_to = True
    primary.directional_enabled = True
    primary.directional_low_current = 1.0
    primary.directional_delay = 0.1
    backup: OvercurrentRelayDevice = OvercurrentRelayDevice(device=line, phase_pickup=1.0, phase_delay=0.8)
    grid.add_element(primary)
    grid.add_element(backup)
    measured = evaluate_device_fault(fault, primary, 0)
    assert measured.directional_times[0] == pytest.approx(0.1)
    assert measured.clearing_time == pytest.approx(0.15)
    primary.terminal_to = False
    assert all(time is None for time in evaluate_device_fault(fault, primary, 0).directional_times)
    primary.terminal_to = True
    primary.directional_high_current = 1e9
    assert all(time is None for time in evaluate_device_fault(fault, primary, 0).directional_times)
    primary.directional_inner_delay = 0.2
    assert evaluate_device_fault(fault, primary, 0).directional_times[0] == pytest.approx(0.2)
    primary.directional_magnitude = 1.0
    assert evaluate_device_fault(fault, primary, 0).directional_times[0] == pytest.approx(0.1)
    primary.directional_magnitude = 0.0
    primary.directional_inner_delay = -1.0
    primary.directional_inner_curve.parse([[1.0, 0.3], [1e9, 0.3]])
    primary.directional_inner_multiplier = 2.0
    assert evaluate_device_fault(fault, primary, 0).directional_times[0] == pytest.approx(0.6)
    primary.directional_high_current = 0.0
    primary.directional_delay = 0.0
    primary.phase_curve.parse([[1.0, 0.3], [1e9, 0.3]])
    primary.phase_pickup = 1.0
    assert evaluate_device_fault(fault, primary, 0).directional_times[0] == pytest.approx(0.3)
    primary.directional_delay = 0.1
    study: ProtectionCoordinationDriver = ProtectionCoordinationDriver(fault, [CoordinationPair(primary, backup, 0.3)])
    study.run()
    assert not study.logger.has_errors(), str(study.logger)
    assert study.coordination_results[0].margin == pytest.approx(0.65)
    report = study.results.mdl(ResultTypes.ProtectionDirectionalReport)
    assert report.data[0, 0] == pytest.approx(measured.directional_currents_a[0])
    assert report.data[0, 1] == pytest.approx(0.1)
    sequence: ProtectionSequenceDriver = ProtectionSequenceDriver(fault, [primary], 0)
    sequence.run()
    assert sequence.sequence is not None, str(sequence.logger)
    assert [event.action for event in sequence.sequence.events] == [RelayTripAction.TRIP, RelayTripAction.OPEN]
    assert [event.time for event in sequence.sequence.events] == pytest.approx([0.1, 0.15])
    assert RelayTripTarget.DIRECTIONAL_A in sequence.sequence.events[0].targets
    path: Path = tmp_path / 'directional.veragrid'
    assert not FileSave(grid, str(path)).save().has_errors()
    restored: MultiCircuit = FileOpen(str(path)).open()
    loaded: OvercurrentRelayDevice = restored.get_elements_by_type(DeviceType.OvercurrentRelayDevice)[0]
    assert loaded.directional_enabled and loaded.directional_low_current == pytest.approx(1.0)
    assert loaded.directional_inner_curve.to_list() == primary.directional_inner_curve.to_list()


@pytest.mark.parametrize('method', (MethodShortCircuit.sequences, MethodShortCircuit.phases))
def test_distance_protection_fault_loops_and_operation(method: MethodShortCircuit, tmp_path: Path) -> None:
    """Operate compensated distance loops on solved unbalanced and balanced faults.

    :param method: Sequence or phase-domain fault calculation.
    :param tmp_path: Project round-trip directory.
    :return: None.
    """
    grid: MultiCircuit = MultiCircuit(Sbase=100.0)
    source: Bus = grid.add_bus(Bus(name='source', Vnom=10.0, is_slack=True))
    target: Bus = grid.add_bus(Bus(name='target', Vnom=10.0))
    grid.add_generator(source, Generator(r0=0.01, x0=0.2, r1=0.01, x1=0.2, r2=0.01, x2=0.2))
    line: Line = Line(bus_from=source, bus_to=target, r=0.01, x=0.1,
                      r0=0.01, x0=0.1, r2=0.01, x2=0.1)
    grid.add_line(line)
    breaker: Switch = Switch(bus_from=source, bus_to=target, r=0.02, x=0.2)
    breaker.reducible = False
    grid.add_switch(breaker)
    grid.add_short_circuit_event(ShortCircuitEvent(device=target, method=method, fault_type=FaultType.LG,
                                                   phases=PhasesShortCircuit.a, r_fault=0.05))
    grid.add_short_circuit_event(ShortCircuitEvent(device=target, method=method, fault_type=FaultType.LLLG,
                                                   phases=PhasesShortCircuit.abc, r_fault=0.05))
    options: PowerFlowOptions = PowerFlowOptions(control_q=False)
    flow: PowerFlowDriver | None = None
    flow3: PowerFlowDriver3Ph | None = None
    if method == MethodShortCircuit.phases:
        flow3 = PowerFlowDriver3Ph(grid, options)
        flow3.run()
        assert flow3.results.converged
    else:
        flow = PowerFlowDriver(grid, options)
        flow.run()
        assert flow.results.converged
    fault: ShortCircuitDriver = ShortCircuitDriver(grid, ShortCircuitOptions(), options,
                                                   None if flow is None else flow.results,
                                                   None if flow3 is None else flow3.results)
    fault.run()
    assert not fault.logger.has_errors(), str(fault.logger)
    primary: OvercurrentRelayDevice = OvercurrentRelayDevice(device=breaker, breaker=breaker, phase_enabled=False,
                                                              breaker_time=0.05, name='distance')
    primary.distance_enabled = True
    primary.distance_z1_magnitude = 1.0
    primary.distance_z1_angle = 60.0
    primary.distance_z0_magnitude = 2.0
    primary.distance_z0_angle = 60.0
    primary.distance_ground_reach = 1.0
    primary.distance_phase_reach = 1.0
    primary.distance_delay = 0.1
    backup: OvercurrentRelayDevice = OvercurrentRelayDevice(device=line, phase_pickup=1.0, phase_delay=0.8)
    grid.add_element(primary)
    grid.add_element(backup)
    measured = evaluate_device_fault(fault, primary, 0)
    a: complex = complex(-0.5, np.sqrt(3.0) / 2.0)
    if method == MethodShortCircuit.phases:
        va: complex = fault.results.voltageA[0, 0]
        ia: complex = fault.results.IfA[1, 0]
        residual: complex = fault.results.IfA[1, 0] + fault.results.IfB[1, 0] + fault.results.IfC[1, 0]
    else:
        va = fault.results.voltage0[0, 0] + fault.results.voltage1[0, 0] + fault.results.voltage2[0, 0]
        ia = fault.results.If0[1, 0] + fault.results.If1[1, 0] + fault.results.If2[1, 0]
        residual = 3.0 * fault.results.If0[1, 0]
    expected: complex = va / (ia + residual / 3.0) * source.Vnom ** 2 / grid.Sbase
    assert measured.distance_impedances[0] == pytest.approx(expected)
    assert measured.distance_times[0] == pytest.approx(0.1)
    assert measured.clearing_time == pytest.approx(0.15)
    balanced = evaluate_device_fault(fault, primary, 1)
    assert all(balanced.distance_times[index] == pytest.approx(0.1) for index in (3, 4, 5))
    primary.distance_ground_reach = 0.01
    assert evaluate_device_fault(fault, primary, 0).distance_times[0] is None
    primary.distance_ground_reach = 1.0
    primary.distance_reverse = True
    assert all(time is None for time in evaluate_device_fault(fault, primary, 0).distance_times)
    primary.distance_reverse = False
    primary.distance_ground_reach = 0.01
    primary.distance_phase_reach = 0.01
    primary.distance_zone2_enabled = True
    primary.distance_zone2_ground_reach = 1.0
    primary.distance_zone2_phase_reach = 1.0
    primary.distance_zone2_delay = 0.25
    primary.distance_zone3_enabled = True
    primary.distance_zone3_ground_reach = 1.4
    primary.distance_zone3_phase_reach = 1.4
    primary.distance_zone3_delay = 0.4
    primary.breaker_time = 0.3
    zones = evaluate_device_fault(fault, primary, 0)
    assert all(time is None for time in zones.distance_times)
    assert zones.distance_zone2_times[0] == pytest.approx(0.25)
    assert zones.distance_zone3_times[0] == pytest.approx(0.4)
    assert zones.clearing_time == pytest.approx(0.55)
    primary.distance_zone3_reverse = True
    assert evaluate_device_fault(fault, primary, 0).distance_zone3_times[0] is None
    primary.distance_reverse = True
    reversed_reference = evaluate_device_fault(fault, primary, 0)
    assert reversed_reference.distance_zone2_times[0] == pytest.approx(0.25)
    assert reversed_reference.distance_zone3_times[0] is None
    primary.distance_reverse = False
    primary.distance_zone3_reverse = False
    zone_study: ProtectionCoordinationDriver = ProtectionCoordinationDriver(
        fault, [CoordinationPair(primary, backup, 0.2)])
    zone_study.run()
    assert not zone_study.logger.has_errors(), str(zone_study.logger)
    zone_report = zone_study.results.mdl(ResultTypes.ProtectionDistanceZonesReport)
    assert zone_report.data[0, 6] == pytest.approx(0.25)
    assert zone_report.data[0, 12] == pytest.approx(0.4)
    zone_sequence: ProtectionSequenceDriver = ProtectionSequenceDriver(fault, [primary], 0)
    zone_sequence.run()
    assert zone_sequence.sequence is not None, str(zone_sequence.logger)
    assert [event.action for event in zone_sequence.sequence.events] == [
        RelayTripAction.TRIP, RelayTripAction.TARGET, RelayTripAction.OPEN]
    assert [event.time for event in zone_sequence.sequence.events] == pytest.approx([0.25, 0.4, 0.55])
    assert RelayTripTarget.DISTANCE_Z2_AG in zone_sequence.sequence.events[0].targets
    assert RelayTripTarget.DISTANCE_Z3_AG in zone_sequence.sequence.events[1].targets
    primary.distance_characteristic = DistanceCharacteristic.Mho
    primary.distance_zone2_characteristic = DistanceCharacteristic.Mho
    primary.distance_z1_magnitude = float(abs(expected) * 2.0)
    primary.distance_z1_angle = float(np.angle(expected, deg=True))
    primary.distance_z0_magnitude = primary.distance_z1_magnitude * 2.0
    primary.distance_z0_angle = primary.distance_z1_angle
    primary.distance_ground_reach = 1.0
    mho = evaluate_device_fault(fault, primary, 0)
    assert mho.distance_times[0] == pytest.approx(0.1)
    assert mho.distance_zone2_times[0] == pytest.approx(0.25)
    primary.distance_z1_magnitude = float(abs(expected) * 0.25)
    primary.distance_z0_magnitude = primary.distance_z1_magnitude * 2.0
    assert evaluate_device_fault(fault, primary, 0).distance_times[0] is None
    primary.distance_characteristic = DistanceCharacteristic.Rectangle
    primary.distance_z1_magnitude = 1.0
    primary.distance_z1_angle = 60.0
    primary.distance_z0_magnitude = 2.0
    primary.distance_z0_angle = 60.0
    primary.distance_zone2_enabled = False
    primary.distance_zone3_enabled = False
    primary.distance_ground_reach = 1.0
    primary.distance_phase_reach = 1.0
    primary.breaker_time = 0.05
    study: ProtectionCoordinationDriver = ProtectionCoordinationDriver(fault, [CoordinationPair(primary, backup, 0.3)])
    study.run()
    assert not study.logger.has_errors(), str(study.logger)
    assert study.coordination_results[0].margin == pytest.approx(0.65)
    report = study.results.mdl(ResultTypes.ProtectionDistanceReport)
    assert report.data[0, :3] == pytest.approx([expected.real, expected.imag, 0.1])
    sequence: ProtectionSequenceDriver = ProtectionSequenceDriver(fault, [primary], 0)
    sequence.run()
    assert sequence.sequence is not None, str(sequence.logger)
    assert [event.action for event in sequence.sequence.events] == [RelayTripAction.TRIP, RelayTripAction.OPEN]
    assert [event.time for event in sequence.sequence.events] == pytest.approx([0.1, 0.15])
    assert RelayTripTarget.DISTANCE_AG in sequence.sequence.events[0].targets
    path: Path = tmp_path / 'distance.veragrid'
    assert not FileSave(grid, str(path)).save().has_errors()
    restored: MultiCircuit = FileOpen(str(path)).open()
    loaded: OvercurrentRelayDevice = restored.get_elements_by_type(DeviceType.OvercurrentRelayDevice)[0]
    assert loaded.distance_enabled and loaded.distance_z1_magnitude == pytest.approx(1.0)
    assert loaded.distance_ground_reach == pytest.approx(1.0)
    assert loaded.distance_zone2_characteristic == DistanceCharacteristic.Mho


@pytest.mark.parametrize('method', (MethodShortCircuit.sequences, MethodShortCircuit.phases))
def test_analytical_inverse_curves_in_coordination_and_reclosing(method: MethodShortCircuit, tmp_path: Path) -> None:
    """Use IEC and IEEE inverse functions on solved currents and recloser shots.

    :param method: Sequence or phase-domain short-circuit method.
    :param tmp_path: Project round-trip directory.
    :return: None.
    """
    grid: MultiCircuit = MultiCircuit(Sbase=100.0)
    source: Bus = grid.add_bus(Bus(name='source', Vnom=10.0, is_slack=True))
    target: Bus = grid.add_bus(Bus(name='target', Vnom=10.0))
    grid.add_generator(source, Generator(r0=0.01, x0=0.2, r1=0.01, x1=0.2, r2=0.01, x2=0.2))
    line: Line = Line(bus_from=source, bus_to=target, r=0.01, x=0.1,
                      r0=0.01, x0=0.1, r2=0.01, x2=0.1)
    grid.add_line(line)
    breaker: Switch = Switch(bus_from=source, bus_to=target, r=0.02, x=0.2)
    breaker.reducible = False
    grid.add_switch(breaker)
    grid.add_short_circuit_event(ShortCircuitEvent(device=target, method=method, fault_type=FaultType.LLLG,
                                                   phases=PhasesShortCircuit.abc, r_fault=0.05))
    grid.add_short_circuit_event(ShortCircuitEvent(device=target, method=method, fault_type=FaultType.LG,
                                                   phases=PhasesShortCircuit.a, r_fault=0.05))
    options: PowerFlowOptions = PowerFlowOptions(control_q=False)
    flow: PowerFlowDriver | None = None
    flow3: PowerFlowDriver3Ph | None = None
    if method == MethodShortCircuit.phases:
        flow3 = PowerFlowDriver3Ph(grid, options)
        flow3.run()
        assert flow3.results.converged
    else:
        flow = PowerFlowDriver(grid, options)
        flow.run()
        assert flow.results.converged
    fault: ShortCircuitDriver = ShortCircuitDriver(grid, ShortCircuitOptions(), options,
                                                   None if flow is None else flow.results,
                                                   None if flow3 is None else flow3.results)
    fault.run()
    assert not fault.logger.has_errors(), str(fault.logger)
    primary: RecloserDevice = RecloserDevice(device=breaker, name='analytical')
    primary.breaker = breaker
    primary.breaker_time = 0.05
    primary.reclose_count = 1
    primary.fast_shots = 1
    primary.phase_pickup = 1.0
    primary.phase_delay = 0.2
    measured = evaluate_device_fault(fault, primary, 0)
    primary.phase_pickup = measured.phase_current_a / 5.0
    primary.phase_time_multiplier = 0.25
    primary.phase_delayed_multiplier = 0.5
    backup: OvercurrentRelayDevice = OvercurrentRelayDevice(device=line, phase_pickup=1.0, phase_delay=10.0)
    grid.add_element(primary)
    grid.add_element(backup)
    for mode, coefficient, exponent, offset in (
            (ProtectionTimeMode.IECStandard, 0.14, 0.02, 0.0),
            (ProtectionTimeMode.IECVery, 13.5, 1.0, 0.0),
            (ProtectionTimeMode.IECExtreme, 80.0, 2.0, 0.0),
            (ProtectionTimeMode.IECLong, 120.0, 1.0, 0.0),
            (ProtectionTimeMode.IECShort, 0.05, 0.04, 0.0),
            (ProtectionTimeMode.IEEEModerate, 0.0515, 0.02, 0.114),
            (ProtectionTimeMode.IEEEVery, 19.61, 2.0, 0.491),
            (ProtectionTimeMode.IEEEExtreme, 28.2, 2.0, 0.1217)):
        primary.phase_mode = mode
        expected: float = 0.25 * (coefficient / (5.0 ** exponent - 1.0) + offset)
        assert evaluate_device_fault(fault, primary, 0).phase_time == pytest.approx(expected)
        assert evaluate_device_fault(fault, primary, 0, shot_index=1).phase_time == pytest.approx(expected * 2.0)
        assert OvercurrentElement(primary.phase_pickup, inverse_type=mode).operating_time(primary.phase_pickup) is None
        near_pickup = OvercurrentElement(100.0, inverse_type=mode).operating_time(np.nextafter(100.0, np.inf))
        assert near_pickup is not None and np.isfinite(near_pickup) and near_pickup > expected
    primary.phase_enabled = False
    primary.ground_enabled = True
    primary.ground_mode = ProtectionTimeMode.IECExtreme
    primary.ground_pickup = 1.0
    ground_current: float = evaluate_device_fault(fault, primary, 1).ground_current_a
    primary.ground_pickup = ground_current / 5.0
    primary.ground_time_multiplier = 0.4
    assert evaluate_device_fault(fault, primary, 1).ground_time == pytest.approx(0.4 * 80.0 / 24.0)
    primary.phase_enabled = True
    primary.ground_enabled = False
    primary.phase_mode = ProtectionTimeMode.IECVery
    first: float = 0.25 * 13.5 / 4.0
    second: float = 0.5 * 13.5 / 4.0
    study: ProtectionCoordinationDriver = ProtectionCoordinationDriver(fault, [CoordinationPair(primary, backup, 0.3)])
    study.run()
    assert not study.logger.has_errors(), str(study.logger)
    assert study.coordination_results[0].margin == pytest.approx(10.0 - first - 0.05)
    _, characteristics = coordination_characteristics(primary, backup)
    assert characteristics[0].operating_time(measured.phase_current_a) == pytest.approx(first + 0.05)
    assert characteristics[1].operating_time(measured.phase_current_a) == pytest.approx(second + 0.05)
    sequence: ProtectionSequenceDriver = ProtectionSequenceDriver(fault, [primary], 0)
    sequence.run()
    assert sequence.sequence is not None, str(sequence.logger)
    assert [event.action for event in sequence.sequence.events] == [RelayTripAction.TRIP, RelayTripAction.OPEN,
        RelayTripAction.CLOSE, RelayTripAction.TRIP, RelayTripAction.OPEN, RelayTripAction.LOCKOUT]
    assert [event.time for event in sequence.sequence.events] == pytest.approx(
        [first, first + 0.05, first + 0.55, first + 0.55 + second,
         first + 0.6 + second, first + 0.6 + second])
    simple = calculate_device_recloser_sequence(primary, [measured.phase_current_a] * 2, [0.0, 0.0])
    assert [event.time for event in simple] == pytest.approx([first + 0.05, first + 0.55,
                                                               first + 0.6 + second, first + 0.6 + second])
    primary.phase_reset_mode = ProtectionResetMode.Electromechanical
    disk_reset_time: float = 0.25 * 47.3
    second_with_memory: float = second * (primary.interval_1 / disk_reset_time)
    disk_sequence: ProtectionSequenceDriver = ProtectionSequenceDriver(fault, [primary], 0)
    disk_sequence.run()
    assert disk_sequence.sequence is not None, str(disk_sequence.logger)
    assert [event.action for event in disk_sequence.sequence.events] == [RelayTripAction.TRIP, RelayTripAction.OPEN,
        RelayTripAction.CLOSE, RelayTripAction.TRIP, RelayTripAction.OPEN, RelayTripAction.LOCKOUT]
    assert [event.time for event in disk_sequence.sequence.events] == pytest.approx(
        [first, first + 0.05, first + 0.55, first + 0.55 + second_with_memory,
         first + 0.6 + second_with_memory, first + 0.6 + second_with_memory])
    disk_simple = calculate_device_recloser_sequence(primary, [measured.phase_current_a] * 2, [0.0, 0.0])
    assert [event.time for event in disk_simple] == pytest.approx(
        [first + 0.05, first + 0.55, first + 0.6 + second_with_memory, first + 0.6 + second_with_memory])
    primary.device = line
    remote_current: float = evaluate_device_fault(fault, primary, 0).phase_current_a
    primary.phase_pickup = remote_current / 5.0
    remote_sequence: ProtectionSequenceDriver = ProtectionSequenceDriver(fault, [primary], 0)
    remote_sequence.run()
    assert remote_sequence.sequence is not None, str(remote_sequence.logger)
    assert [event.time for event in remote_sequence.sequence.events] == pytest.approx(
        [first, first + 0.05, first + 0.55, first + 0.55, first + 0.6, first + 0.6])
    with pytest.raises(ValueError, match='remote monitored branch'):
        calculate_device_recloser_sequence(primary, [remote_current] * 2, [0.0, 0.0])
    primary.device = breaker
    primary.phase_pickup = measured.phase_current_a / 5.0
    primary.phase_enabled = False
    primary.ground_enabled = True
    primary.ground_mode = ProtectionTimeMode.IECExtreme
    primary.ground_reset_mode = ProtectionResetMode.Electromechanical
    primary.ground_pickup = ground_current / 5.0
    primary.ground_time_multiplier = 0.25
    primary.ground_delayed_multiplier = 0.5
    ground_first: float = 0.25 * 80.0 / 24.0
    ground_second: float = (0.5 * 80.0 / 24.0) * (primary.interval_1 / (0.25 * 80.0))
    ground_sequence: ProtectionSequenceDriver = ProtectionSequenceDriver(fault, [primary], 1)
    ground_sequence.run()
    assert ground_sequence.sequence is not None, str(ground_sequence.logger)
    assert [event.time for event in ground_sequence.sequence.events] == pytest.approx(
        [ground_first, ground_first + 0.05, ground_first + 0.55, ground_first + 0.55 + ground_second,
         ground_first + 0.6 + ground_second, ground_first + 0.6 + ground_second])
    assert RelayTripTarget.GROUND_TIME in ground_sequence.sequence.events[0].targets
    ground_simple = calculate_device_recloser_sequence(primary, [0.0, 0.0], [ground_current] * 2)
    assert [event.time for event in ground_simple] == pytest.approx(
        [ground_first + 0.05, ground_first + 0.55,
         ground_first + 0.6 + ground_second, ground_first + 0.6 + ground_second])
    primary.phase_enabled = True
    primary.ground_enabled = False
    primary.phase_mode = ProtectionTimeMode.Inverse
    primary.phase_curve.parse([[1.0, 0.8]])
    primary.phase_delayed_curve.parse([[1.0, 1.2]])
    with pytest.raises(ValueError, match='positive reset time'):
        evaluate_device_fault(fault, primary, 0)
    primary.phase_reset_time = 2.0
    custom_first: float = 0.8 * 0.25
    custom_second: float = 1.2 * 0.5 * (primary.interval_1 / primary.phase_reset_time)
    custom_sequence: ProtectionSequenceDriver = ProtectionSequenceDriver(fault, [primary], 0)
    custom_sequence.run()
    assert custom_sequence.sequence is not None, str(custom_sequence.logger)
    assert [event.time for event in custom_sequence.sequence.events] == pytest.approx(
        [custom_first, custom_first + 0.05, custom_first + 0.55, custom_first + 0.55 + custom_second,
         custom_first + 0.6 + custom_second, custom_first + 0.6 + custom_second])
    custom_simple = calculate_device_recloser_sequence(primary, [measured.phase_current_a] * 2, [0.0, 0.0])
    assert [event.time for event in custom_simple] == pytest.approx(
        [custom_first + 0.05, custom_first + 0.55,
         custom_first + 0.6 + custom_second, custom_first + 0.6 + custom_second])
    primary.phase_reset_time = 0.25
    fully_reset: ProtectionSequenceDriver = ProtectionSequenceDriver(fault, [primary], 0)
    fully_reset.run()
    assert fully_reset.sequence is not None, str(fully_reset.logger)
    assert fully_reset.sequence.events[3].time == pytest.approx(custom_first + 0.55 + 0.6)
    primary.phase_reset_time = 0.0
    primary.phase_reset_curve.parse([[0.1, 2.0], [0.5, 4.0], [0.9, 20.0]])
    reset_element: OvercurrentElement = OvercurrentElement(primary.phase_pickup, curve=primary.phase_curve)
    assert reset_element.reset_time(0.0, 0.0, primary.phase_reset_curve) == pytest.approx(2.0)
    assert reset_element.reset_time(primary.phase_pickup * 0.5, 0.0, primary.phase_reset_curve) == pytest.approx(4.0)
    assert reset_element.reset_time(primary.phase_pickup * 0.95, 0.0, primary.phase_reset_curve) == pytest.approx(20.0)
    assert np.isinf(reset_element.reset_time(primary.phase_pickup, 0.0, primary.phase_reset_curve))
    reset_curve_sequence: ProtectionSequenceDriver = ProtectionSequenceDriver(fault, [primary], 0)
    reset_curve_sequence.run()
    assert reset_curve_sequence.sequence is not None, str(reset_curve_sequence.logger)
    assert [event.time for event in reset_curve_sequence.sequence.events] == pytest.approx(
        [custom_first, custom_first + 0.05, custom_first + 0.55, custom_first + 0.55 + custom_second,
         custom_first + 0.6 + custom_second, custom_first + 0.6 + custom_second])
    reset_curve_simple = calculate_device_recloser_sequence(primary, [measured.phase_current_a] * 2, [0.0, 0.0])
    assert [event.time for event in reset_curve_simple] == pytest.approx(
        [custom_first + 0.05, custom_first + 0.55,
         custom_first + 0.6 + custom_second, custom_first + 0.6 + custom_second])
    primary.phase_reset_curve.parse([[1.0, 2.0]])
    with pytest.raises(ValueError, match='below pickup'):
        evaluate_device_fault(fault, primary, 0)
    primary.phase_reset_curve.parse([[0.1, 2.0], [0.5, 4.0], [0.9, 20.0]])
    primary.phase_mode = ProtectionTimeMode.Definite
    with pytest.raises(ValueError, match='electromechanical reset requires an analytical'):
        evaluate_device_fault(fault, primary, 0)
    primary.phase_mode = ProtectionTimeMode.IECVery
    path: Path = tmp_path / 'analytical_recloser.veragrid'
    assert not FileSave(grid, str(path)).save().has_errors()
    restored: MultiCircuit = FileOpen(str(path)).open()
    loaded: RecloserDevice = restored.get_elements_by_type(DeviceType.RecloserDevice)[0]
    assert loaded.phase_mode == ProtectionTimeMode.IECVery
    assert loaded.phase_delayed_multiplier == pytest.approx(0.5)
    assert loaded.phase_reset_mode == ProtectionResetMode.Electromechanical
    assert loaded.phase_reset_curve.to_list() == [[0.1, 2.0], [0.5, 4.0], [0.9, 20.0]]


@pytest.mark.parametrize('method', (MethodShortCircuit.sequences, MethodShortCircuit.phases))
def test_recloser_waits_for_voltage_restoration(method: MethodShortCircuit, tmp_path: Path) -> None:
    """Wait for a supervised bus to recover before timing a reclose.

    :param method: Sequence or phase-domain fault calculation.
    :param tmp_path: Project round-trip directory.
    :return: None.
    """
    grid: MultiCircuit = MultiCircuit(Sbase=100.0)
    source: Bus = grid.add_bus(Bus(name='source', Vnom=10.0, is_slack=True))
    target: Bus = grid.add_bus(Bus(name='target', Vnom=10.0))
    grid.add_generator(source, Generator(r0=0.01, x0=0.2, r1=0.01, x1=0.2, r2=0.01, x2=0.2))
    grid.add_line(Line(bus_from=source, bus_to=target, r=0.01, x=0.1,
                       r0=0.01, x0=0.1, r2=0.01, x2=0.1))
    breaker: Switch = Switch(bus_from=source, bus_to=target, r=0.02, x=0.2)
    breaker.reducible = False
    grid.add_switch(breaker)
    grid.add_short_circuit_event(ShortCircuitEvent(device=target, method=method, fault_type=FaultType.LG,
                                                   phases=PhasesShortCircuit.a, r_fault=0.05))
    options: PowerFlowOptions = PowerFlowOptions(control_q=False)
    flow: PowerFlowDriver | None = None
    flow3: PowerFlowDriver3Ph | None = None
    if method == MethodShortCircuit.phases:
        flow3 = PowerFlowDriver3Ph(grid, options)
        flow3.run()
        assert flow3.results.converged
    else:
        flow = PowerFlowDriver(grid, options)
        flow.run()
        assert flow.results.converged
    fault: ShortCircuitDriver = ShortCircuitDriver(grid, ShortCircuitOptions(), options,
                                                   None if flow is None else flow.results,
                                                   None if flow3 is None else flow3.results)
    fault.run()
    assert not fault.logger.has_errors(), str(fault.logger)
    recloser: RecloserDevice = RecloserDevice(device=breaker, name='voltage supervised')
    recloser.breaker = breaker
    recloser.phase_enabled = False
    recloser.terminal_to = True
    recloser.undervoltage_enabled = True
    recloser.undervoltage_pickup = 0.9
    recloser.undervoltage_delay = 0.1
    recloser.breaker_time = 0.05
    recloser.reclose_count = 1
    recloser.interval_1 = 0.2
    recloser.reset_time = 2.0
    recloser.voltage_reclose_enabled = True
    recloser.voltage_reclose_bus = target
    recloser.voltage_reclose_mode = RecloseVoltageMode.AllPhases
    recloser.voltage_reclose_threshold = 0.9
    grid.add_element(recloser)
    waiting: ProtectionSequenceDriver = ProtectionSequenceDriver(fault, [recloser], 0)
    waiting.run()
    assert waiting.sequence is not None, str(waiting.logger)
    assert [event.action for event in waiting.sequence.events] == [RelayTripAction.TRIP, RelayTripAction.OPEN,
                                                                    RelayTripAction.WAIT_FOR_VOLTAGE]
    assert [event.time for event in waiting.sequence.events] == pytest.approx([0.1, 0.15, 0.15])
    restored: ProtectionSequenceDriver = ProtectionSequenceDriver(fault, [recloser], 0, fault_clear_time=0.5)
    restored.run()
    assert restored.sequence is not None, str(restored.logger)
    assert [event.action for event in restored.sequence.events] == [RelayTripAction.TRIP, RelayTripAction.OPEN,
        RelayTripAction.WAIT_FOR_VOLTAGE, RelayTripAction.FAULT_CLEAR, RelayTripAction.VOLTAGE_RESTORED,
        RelayTripAction.CLOSE, RelayTripAction.RESET]
    assert [event.time for event in restored.sequence.events] == pytest.approx([0.1, 0.15, 0.15, 0.5, 0.5, 0.7, 2.7])
    assert 'voltage restored' in restored.results.mdl(ResultTypes.ProtectionSequenceReport).index_c[4]
    recloser.voltage_reclose_mode = RecloseVoltageMode.AnyPhase
    any_phase: ProtectionSequenceDriver = ProtectionSequenceDriver(fault, [recloser], 0, fault_clear_time=0.5)
    any_phase.run()
    assert any_phase.sequence is not None, str(any_phase.logger)
    assert any_phase.sequence.events[2].action == RelayTripAction.CLOSE
    assert any_phase.sequence.events[2].time == pytest.approx(0.35)
    recloser.voltage_reclose_bus = Bus(name='foreign', Vnom=10.0)
    with pytest.raises(ValueError, match='Voltage supervision bus must belong'):
        ProtectionSequenceDriver(fault, [recloser], 0).run()
    recloser.voltage_reclose_bus = source
    recloser.voltage_reclose_mode = RecloseVoltageMode.AnyPhase
    live_source: ProtectionSequenceDriver = ProtectionSequenceDriver(fault, [recloser], 0, fault_clear_time=0.5)
    live_source.run()
    assert live_source.sequence is not None, str(live_source.logger)
    assert RelayTripAction.WAIT_FOR_VOLTAGE not in [event.action for event in live_source.sequence.events]
    assert live_source.sequence.events[2].action == RelayTripAction.CLOSE
    assert live_source.sequence.events[2].time == pytest.approx(0.35)
    recloser.voltage_reclose_bus = target
    recloser.voltage_reclose_mode = RecloseVoltageMode.AllPhases
    path: Path = tmp_path / 'voltage_reclose.veragrid'
    assert not FileSave(grid, str(path)).save().has_errors()
    loaded_grid: MultiCircuit = FileOpen(str(path)).open()
    loaded: RecloserDevice = loaded_grid.get_elements_by_type(DeviceType.RecloserDevice)[0]
    assert loaded.voltage_reclose_enabled and loaded.voltage_reclose_bus.idtag == target.idtag
    assert loaded.voltage_reclose_mode == RecloseVoltageMode.AllPhases
    assert loaded.voltage_reclose_threshold == pytest.approx(0.9)


@pytest.mark.parametrize('method', (MethodShortCircuit.sequences, MethodShortCircuit.phases))
@pytest.mark.parametrize('other_delay', [0.3, 0.35])
@pytest.mark.parametrize('weak_connection', [False, True])
@pytest.mark.parametrize('source_shunt', [False, True])
def test_voltage_reclose_cancels_when_supervision_drops(method: MethodShortCircuit, other_delay: float,
                                                      weak_connection: bool, source_shunt: bool) -> None:
    """Cancel an armed reclose when another operation removes bus voltage.

    :param method: Sequence or phase-domain fault calculation.
    :param other_delay: Time of the other breaker operation.
    :param weak_connection: Keep a high impedance path to the source when True.
    :param source_shunt: Connect a shunt to the source bus when True.
    :return: None.
    """
    grid: MultiCircuit = MultiCircuit(Sbase=100.0)
    source: Bus = grid.add_bus(Bus(name='source', Vnom=10.0, is_slack=True))
    bypass: Bus = grid.add_bus(Bus(name='bypass', Vnom=10.0))
    target: Bus = grid.add_bus(Bus(name='target', Vnom=10.0))
    grid.add_generator(source, Generator(vset=1.04, r0=0.01, x0=0.2, r1=0.01, x1=0.2, r2=0.01, x2=0.2))
    if source_shunt:
        grid.add_shunt(source, Shunt(G=0.3, B=0.6))
    else:
        pass
    grid.add_line(Line(bus_from=bypass, bus_to=target, r=0.01, x=0.1,
                       r0=0.01, x0=0.1, r2=0.01, x2=0.1))
    if weak_connection:
        grid.add_line(Line(bus_from=source, bus_to=target, r=0.5, x=5.0,
                           r0=0.5, x0=5.0, r2=0.5, x2=5.0))
    else:
        pass
    first: Switch = Switch(name='first', bus_from=source, bus_to=target, r=0.02, x=0.2)
    second: Switch = Switch(name='second', bus_from=source, bus_to=bypass, r=0.01, x=0.1)
    first.reducible = False
    second.reducible = False
    grid.add_switch(first)
    grid.add_switch(second)
    grid.add_short_circuit_event(ShortCircuitEvent(device=target, method=method, fault_type=FaultType.LG,
                                                   phases=PhasesShortCircuit.a, r_fault=0.05))
    options: PowerFlowOptions = PowerFlowOptions(control_q=False, ignore_single_node_islands=True)
    flow: PowerFlowDriver | None = None
    flow3: PowerFlowDriver3Ph | None = None
    if method == MethodShortCircuit.phases:
        flow3 = PowerFlowDriver3Ph(grid, options)
        flow3.run()
        assert flow3.results.converged
    else:
        flow = PowerFlowDriver(grid, options)
        flow.run()
        assert flow.results.converged
    fault: ShortCircuitDriver = ShortCircuitDriver(grid, ShortCircuitOptions(), options,
                                                   None if flow is None else flow.results,
                                                   None if flow3 is None else flow3.results)
    fault.run()
    assert not fault.logger.has_errors(), str(fault.logger)
    recloser: RecloserDevice = RecloserDevice(device=first, name='supervised')
    recloser.breaker = first
    recloser.phase_enabled = False
    recloser.terminal_to = True
    recloser.undervoltage_enabled = True
    recloser.undervoltage_pickup = 0.9
    recloser.undervoltage_delay = 0.1
    recloser.breaker_time = 0.05
    recloser.reclose_count = 1
    recloser.interval_1 = 0.2
    recloser.voltage_reclose_enabled = True
    recloser.voltage_reclose_bus = target
    recloser.voltage_reclose_mode = RecloseVoltageMode.AllPhases
    recloser.voltage_reclose_threshold = 0.1
    other: OvercurrentRelayDevice = OvercurrentRelayDevice(device=second, breaker=second, phase_pickup=1.0,
                                                            phase_delay=other_delay, name='other')
    grid.add_element(recloser)
    grid.add_element(other)
    sequence: ProtectionSequenceDriver = ProtectionSequenceDriver(fault, [recloser, other], 0)
    sequence.run()
    assert sequence.sequence is not None, str(sequence.logger)
    assert [event.action for event in sequence.sequence.events] == [RelayTripAction.TRIP, RelayTripAction.OPEN,
        RelayTripAction.TRIP, RelayTripAction.OPEN, RelayTripAction.WAIT_FOR_VOLTAGE]
    assert [event.time for event in sequence.sequence.events] == pytest.approx(
        [0.1, 0.15, other_delay, other_delay, other_delay])
    assert sequence.sequence.events[-1].relay is recloser
    if not weak_connection:
        final_flow = sequence.sequence.final_power_flow
        assert final_flow is not None
        if method == MethodShortCircuit.phases:
            assert abs(final_flow.voltage_A[0]) == pytest.approx(1.04)
            assert abs(final_flow.voltage_A[2]) == pytest.approx(0.0)
            if source_shunt:
                assert (final_flow.Sbus_A[0] + final_flow.Sbus_B[0] + final_flow.Sbus_C[0]) == pytest.approx(
                    complex(0.3, -0.6) * 1.04 ** 2)
            else:
                pass
        else:
            assert abs(final_flow.voltage[0]) == pytest.approx(1.04)
            assert abs(final_flow.voltage[2]) == pytest.approx(0.0)
            if source_shunt:
                assert final_flow.Sbus[0] == pytest.approx(complex(0.3, -0.6) * 1.04 ** 2)
            else:
                pass
    else:
        pass
    assert first.active and second.active

# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Build and solve the 60-bus protection tutorial project."""
from pathlib import Path
import csv

import numpy as np
from VeraGridEngine.api import (Bus, FaultType, FuseDevice, Generator, Line, Load, MultiCircuit,
                                OvercurrentRelayDevice, ProtectionCoordinationPair, ProtectionSequenceCase,
                                RecloserDevice, ShortCircuitEvent, Switch, save_file)
from VeraGridEngine.Devices.Diagrams.schematic_diagram import SchematicDiagram
from VeraGridEngine.enumerations import MethodShortCircuit, PhasesShortCircuit, ProtectionTimeMode
from VeraGridEngine.IO.file_open import FileOpen
from VeraGridEngine.Simulations.PowerFlow.power_flow_options import PowerFlowOptions
from VeraGridEngine.Simulations.ProtectionCoordination.protection_coordination_driver import ProtectionCoordinationDriver
from VeraGridEngine.Simulations.ProtectionCoordination.protection_sequence_driver import ProtectionSequenceDriver
from VeraGridEngine.Simulations.ShortCircuitStudies.short_circuit_driver import ShortCircuitDriver
from VeraGridEngine.Simulations.ShortCircuitStudies.short_circuit_options import ShortCircuitOptions


def add_line(grid: MultiCircuit, source: Bus, target: Bus, name: str) -> Line:
    """Add a 150 m line using the tutorial's per-kilometre impedances.

    :param grid: Circuit receiving the line.
    :param source: From bus.
    :param target: To bus.
    :param name: Line identifier.
    :return: Added line.
    """
    impedance_base: float = 11.0 * 11.0 / 100.0
    length: float = 0.15
    line: Line = Line(name=name, bus_from=source, bus_to=target,
                      r=0.20 * length / impedance_base, x=0.15 * length / impedance_base,
                      r2=0.20 * length / impedance_base, x2=0.15 * length / impedance_base,
                      r0=0.60 * length / impedance_base, x0=0.45 * length / impedance_base,
                      b=0.0, b0=0.0, b2=0.0, length=length, rate=8.0)
    grid.add_line(line)
    return line


def add_breaker(grid: MultiCircuit, source: Bus, target: Bus, name: str) -> Switch:
    """Add a finite non-reduced switch suitable for phase-domain operations.

    :param grid: Circuit receiving the switch.
    :param source: From bus.
    :param target: To bus.
    :param name: Switch name.
    :return: Added switch.
    """
    switch: Switch = Switch(name=name, bus_from=source, bus_to=target, r=0.0001, x=0.0002)
    switch.reducible = False
    grid.add_switch(switch)
    return switch


def configure_relay(relay: OvercurrentRelayDevice, phase_pickup: float, ground_pickup: float,
                    points: list[list[float]]) -> None:
    """Apply independent phase and residual inverse-time characteristics.

    :param relay: Relay or recloser to configure.
    :param phase_pickup: Phase current multiplier in amperes.
    :param ground_pickup: Residual current multiplier in amperes.
    :param points: Time-current points in pickup multiples and seconds.
    :return: None.
    """
    relay.phase_pickup = phase_pickup
    relay.phase_mode = ProtectionTimeMode.Inverse
    relay.phase_curve.parse(points)
    relay.ground_enabled = True
    relay.ground_pickup = ground_pickup
    relay.ground_mode = ProtectionTimeMode.Inverse
    relay.ground_curve.parse(points)
    relay.breaker_time = 0.05


def build_grid() -> MultiCircuit:
    """Construct a deterministic radial 60-bus feeder with declared protection cases.

    :return: Editable circuit with a saved schematic.
    """
    grid: MultiCircuit = MultiCircuit(name='Zero to hero - 60 bus distribution protection', Sbase=100.0)
    diagram: SchematicDiagram = SchematicDiagram(name='60-bus protected distribution feeder')
    trunk: list[Bus] = list()
    for index in range(30):
        bus: Bus = grid.add_bus(Bus(name=f'T{index:02d}', Vnom=11.0, is_slack=index == 0))
        trunk.append(bus)
        diagram.update_graphic_location(api_object=bus, x=190.0 * index, y=1550.0, w=100.0, h=20.0)
        if index > 0:
            load: Load = Load(name=f'Load T{index:02d}', G=0.035 + 0.005 * (index % 4), B=-0.012 - 0.002 * (index % 4))
            grid.add_load(bus, load)
            diagram.update_graphic_location(api_object=load)
        else:
            pass
    generator: Generator = Generator(name='Grid source', r1=0.004, x1=0.08, r2=0.004, x2=0.08,
                                     r0=0.012, x0=0.24)
    grid.add_generator(trunk[0], generator)
    diagram.update_graphic_location(api_object=generator)
    switches: dict[str, Switch] = dict()
    for index in range(1, len(trunk)):
        if index in (1, 9, 17):
            label: str = 'Head breaker' if index == 1 else 'Mid recloser switch' if index == 9 else 'Downstream breaker'
            switch: Switch = add_breaker(grid, trunk[index - 1], trunk[index], label)
            switches[label] = switch
            diagram.update_graphic_location(api_object=switch)
        else:
            line: Line = add_line(grid, trunk[index - 1], trunk[index], f'T{index-1:02d}-T{index:02d}')
            diagram.update_graphic_location(api_object=line)
    laterals: dict[str, list[Bus]] = dict()
    for tag, tap_index, direction in (('A', 6, 1), ('B', 13, -1), ('C', 20, 1)):
        buses: list[Bus] = list()
        previous: Bus = trunk[tap_index]
        for index in range(1, 11):
            bus = grid.add_bus(Bus(name=f'{tag}{index:02d}', Vnom=11.0))
            buses.append(bus)
            diagram.update_graphic_location(api_object=bus, x=190.0 * tap_index,
                                            y=1550.0 + direction * 135.0 * index, w=100.0, h=20.0)
            load = Load(name=f'Load {tag}{index:02d}', G=0.025 + 0.005 * (index % 3), B=-0.009 - 0.002 * (index % 3))
            grid.add_load(bus, load)
            diagram.update_graphic_location(api_object=load)
            if index == 1:
                switch = add_breaker(grid, previous, bus, f'Lateral {tag} fuse switch')
                switches[f'Lateral {tag} fuse switch'] = switch
                diagram.update_graphic_location(api_object=switch)
            else:
                line = add_line(grid, previous, bus, f'{tag}{index-1:02d}-{tag}{index:02d}')
                diagram.update_graphic_location(api_object=line)
            previous = bus
        laterals[tag] = buses
    head: OvercurrentRelayDevice = OvercurrentRelayDevice(name='Head relay', device=switches['Head breaker'],
                                                           breaker=switches['Head breaker'])
    configure_relay(head, 220.0, 80.0, [[1.0, 12.0], [2.0, 5.0], [5.0, 2.0], [10.0, 1.0], [20.0, 0.6]])
    mid: RecloserDevice = RecloserDevice(name='Mid recloser', device=switches['Mid recloser switch'])
    mid.breaker = switches['Mid recloser switch']
    configure_relay(mid, 100.0, 45.0, [[1.0, 6.0], [2.0, 2.0], [5.0, 0.5], [10.0, 0.2], [20.0, 0.1]])
    mid.phase_delayed_curve.parse([[1.0, 10.0], [2.0, 4.0], [5.0, 1.2], [10.0, 0.55], [20.0, 0.3]])
    mid.ground_delayed_curve.parse([[1.0, 10.0], [2.0, 4.0], [5.0, 1.2], [10.0, 0.55], [20.0, 0.3]])
    mid.fast_shots = 1
    mid.reclose_count = 2
    mid.interval_1 = 0.5
    mid.interval_2 = 1.5
    downstream: OvercurrentRelayDevice = OvercurrentRelayDevice(name='Downstream relay', device=switches['Downstream breaker'],
                                                                 breaker=switches['Downstream breaker'])
    configure_relay(downstream, 60.0, 30.0, [[1.0, 7.0], [2.0, 2.5], [5.0, 0.7], [10.0, 0.3], [20.0, 0.15]])
    for device in (head, mid, downstream):
        grid.add_element(device)
    fuses: dict[str, FuseDevice] = dict()
    for tag in ('A', 'B', 'C'):
        switch = switches[f'Lateral {tag} fuse switch']
        fuse: FuseDevice = FuseDevice(name=f'Lateral {tag} fuse', device=switch, breaker=switch,
                                      rated_current=35.0, delay=0.03)
        if tag == 'B':
            fuse.curve.parse([[1.0, 3.0], [2.0, 1.0], [5.0, 0.5], [10.0, 0.3], [20.0, 0.22]])
        else:
            fuse.curve.parse([[1.0, 3.0], [2.0, 1.0], [5.0, 0.32], [10.0, 0.16], [20.0, 0.09]])
        grid.add_element(fuse)
        fuses[tag] = fuse
    for name, primary, backup in (('A fuse / head', fuses['A'], head),
                                  ('B fuse / recloser', fuses['B'], mid),
                                  ('C fuse / downstream', fuses['C'], downstream),
                                  ('Downstream / recloser', downstream, mid),
                                  ('Recloser / head', mid, head)):
        grid.add_element(ProtectionCoordinationPair(name=name, primary=primary, backup=backup, minimum_margin=0.3))
    fault_specs: tuple[tuple[str, Bus, FaultType, PhasesShortCircuit], ...] = (
        ('A10 three-phase', laterals['A'][-1], FaultType.LLLG, PhasesShortCircuit.abc),
        ('B10 phase A-ground', laterals['B'][-1], FaultType.LG, PhasesShortCircuit.a),
        ('C10 phase A-ground', laterals['C'][-1], FaultType.LG, PhasesShortCircuit.a),
        ('T29 three-phase', trunk[-1], FaultType.LLLG, PhasesShortCircuit.abc),
    )
    for name, bus, fault_type, phases in fault_specs:
        fault: ShortCircuitEvent = ShortCircuitEvent(name=name, device=bus, fault_type=fault_type,
            method=MethodShortCircuit.phases, phases=phases, r_fault=0.005)
        grid.add_short_circuit_event(fault)
        grid.add_element(ProtectionSequenceCase(name=f'{name} permanent', fault=fault))
    grid.add_element(ProtectionSequenceCase(name='B10 temporary, clears at 0.30 s',
        fault=grid.short_circuit_event[1], temporary_fault=True, clearing_time=0.30))
    grid.add_diagram(diagram)
    return grid


def main() -> None:
    """Build, run and save the tutorial circuit and its study results.

    :return: None.
    """
    directory: Path = Path(__file__).resolve().parent
    output: Path = directory / 'zero_to_hero_60.veragrid'
    grid: MultiCircuit = build_grid()
    options: PowerFlowOptions = PowerFlowOptions(control_q=False)
    fault: ShortCircuitDriver = ShortCircuitDriver(grid, ShortCircuitOptions(), options, None, None)
    coordination: ProtectionCoordinationDriver = ProtectionCoordinationDriver(fault)
    coordination.run()
    sequence: ProtectionSequenceDriver = ProtectionSequenceDriver(coordination.short_circuit)
    sequence.run()
    if coordination.logger.has_errors() or sequence.logger.has_errors():
        raise RuntimeError(f'Protection study failed: {coordination.logger}\n{sequence.logger}')
    elif any(status != 'success' for status in coordination.results.case_status):
        raise RuntimeError('A coordination case did not execute successfully')
    elif any(status != 'success' for status in sequence.results.case_status):
        raise RuntimeError('A sequence case did not execute successfully')
    else:
        pass
    save_file(grid, str(output), drivers_to_save=[coordination.short_circuit.get_save_data(),
                                                   coordination.get_save_data(), sequence.get_save_data()])
    opener: FileOpen = FileOpen(str(output))
    restored: MultiCircuit = opener.open()
    if opener.logger.has_errors():
        raise RuntimeError(str(opener.logger))
    elif len(restored.buses) != 60:
        raise RuntimeError('The saved tutorial project does not contain 60 buses')
    else:
        pass
    print(f'Saved {output}; {len(grid.buses)} buses, {len(grid.lines)} lines, {len(grid.switch_devices)} switches')
    print('Coordination:')
    for index, label in enumerate(coordination.results.labels):
        row: np.ndarray = coordination.results.values[index]
        valid: bool = bool(coordination.results.values_valid[index, 8])
        print(f'{label}: primary={row[4]:.4f} s, backup={row[5]:.4f} s, margin={row[6]:.4f} s, '
              f'outcome={"coordinated" if row[8] else "not coordinated"}' if valid else f'{label}: indeterminate')
    print('Sequences:')
    for case_index, name in enumerate(sequence.results.case_names):
        print(f'{name}: {sequence.results.case_status[case_index]}')
        for event_index in np.flatnonzero(sequence.results.event_case_indices == case_index):
            print(f'  {sequence.results.times[event_index]:.4f} s  {sequence.results.labels[event_index]}')
    with (directory / 'zero_to_hero_60_coordination.csv').open('w', newline='') as file:
        writer = csv.writer(file, lineterminator='\n')
        writer.writerow(['fault', 'pair', 'fault_id', 'pair_id', 'primary_clear_s', 'primary_available', 'backup_operate_s', 'backup_available', 'margin_s', 'required_s', 'determined', 'coordinated'])
        devices, valid_ids = grid.get_all_elements_dict()
        if not valid_ids:
            raise RuntimeError('The tutorial contains duplicate device identifiers')
        else:
            pass
        for index, label in enumerate(coordination.results.labels):
            row = coordination.results.values[index]
            fault_id: str = coordination.results.fault_idtags[index]
            pair_id: str = coordination.results.pair_idtags[index]
            writer.writerow([devices[fault_id].name, devices[pair_id].name, fault_id, pair_id,
                             f'{row[4]:.6g}', int(coordination.results.values_valid[index, 4]),
                             f'{row[5]:.6g}', int(coordination.results.values_valid[index, 5]),
                             f'{row[6]:.6g}', f'{row[7]:.6g}', int(coordination.results.values_valid[index, 8]), int(row[8])])
    with (directory / 'zero_to_hero_60_events.csv').open('w', newline='') as file:
        writer = csv.writer(file, lineterminator='\n')
        writer.writerow(['case', 'case_id', 'fault', 'event', 'time_s', 'action', 'protection_device', 'switch'])
        counters: np.ndarray = np.zeros(len(sequence.results.case_names), dtype=int)
        event_numbers: np.ndarray = np.zeros(len(sequence.results.times), dtype=int)
        for index, time in enumerate(sequence.results.times):
            case_index: int = int(sequence.results.event_case_indices[index])
            counters[case_index] += 1
            event_numbers[index] = counters[case_index]
            device_id: str = sequence.results.event_device_idtags[index]
            switch_id: str = sequence.results.event_switch_idtags[index]
            device_name: str = devices[device_id].name if device_id else ''
            switch_name: str = devices[switch_id].name if switch_id else ''
            writer.writerow([sequence.results.case_names[case_index], sequence.results.case_idtags[case_index],
                             sequence.results.case_fault_names[case_index], event_numbers[index],
                             f'{time:.6g}', sequence.results.event_actions[index], device_name, switch_name])
    with (directory / 'zero_to_hero_60_event_targets.csv').open('w', newline='') as file:
        writer = csv.writer(file, lineterminator='\n')
        writer.writerow(['case', 'case_id', 'event', 'target'])
        for target_index, event_index in enumerate(sequence.results.target_event_indices):
            case_index = int(sequence.results.event_case_indices[event_index])
            writer.writerow([sequence.results.case_names[case_index], sequence.results.case_idtags[case_index],
                             event_numbers[event_index], sequence.results.target_values[target_index]])


if __name__ == '__main__':
    main()

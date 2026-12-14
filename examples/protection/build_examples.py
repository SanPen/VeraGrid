# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Build the native feeder examples used in the protection documentation."""

from pathlib import Path

from VeraGridEngine.api import (Bus, FaultType, FileSave, FuseDevice, Generator, Line, MultiCircuit,
                                OvercurrentRelayDevice, ProtectionCoordinationPair, RecloserDevice,
                                ShortCircuitEvent, Switch, ProtectionSequenceCase)
from VeraGridEngine.Devices.Diagrams.schematic_diagram import SchematicDiagram
from VeraGridEngine.enumerations import MethodShortCircuit, PhasesShortCircuit, ProtectionTimeMode


def add_schematic(grid: MultiCircuit, name: str) -> None:
    """Add a readable radial single-line layout to the example project.

    :param grid: Feeder with buses already ordered from source to load.
    :param name: Diagram title.
    :return: None.
    """
    diagram: SchematicDiagram = SchematicDiagram(name=name)
    for index, bus in enumerate(grid.buses):
        diagram.update_graphic_location(api_object=bus, x=220.0 * index, y=120.0, w=110.0, h=20.0)
    for branch in grid.get_branches(add_hvdc=False, add_vsc=False, add_switch=True):
        diagram.update_graphic_location(api_object=branch)
    grid.add_diagram(diagram)


def make_relay_feeder() -> MultiCircuit:
    """Build a feeder with two graded relays and several fault locations.

    :return: Native circuit ready for power flow and sequence short circuit.
    """
    grid: MultiCircuit = MultiCircuit(name='Protection - relay coordination', Sbase=100.0)
    source: Bus = grid.add_bus(Bus(name='Source', Vnom=10.0, is_slack=True))
    upstream: Bus = grid.add_bus(Bus(name='Upstream', Vnom=10.0))
    junction: Bus = grid.add_bus(Bus(name='Junction', Vnom=10.0))
    downstream: Bus = grid.add_bus(Bus(name='Downstream', Vnom=10.0))
    end: Bus = grid.add_bus(Bus(name='Feeder end', Vnom=10.0))
    grid.add_generator(source, Generator(name='Grid source', r0=0.01, x0=0.2,
                                         r1=0.01, x1=0.2, r2=0.01, x2=0.2))
    backup_switch: Switch = Switch(name='Backup breaker', bus_from=source, bus_to=upstream, r=0.001, x=0.01)
    primary_switch: Switch = Switch(name='Primary breaker', bus_from=junction, bus_to=downstream, r=0.001, x=0.01)
    backup_switch.reducible = False
    primary_switch.reducible = False
    grid.add_switch(backup_switch)
    grid.add_switch(primary_switch)
    grid.add_line(Line(name='Upstream feeder', bus_from=upstream, bus_to=junction,
                       r=0.01, x=0.1, r0=0.02, x0=0.2))
    grid.add_line(Line(name='Downstream feeder', bus_from=downstream, bus_to=end,
                       r=0.01, x=0.1, r0=0.02, x0=0.2))
    primary: OvercurrentRelayDevice = OvercurrentRelayDevice(
        name='Primary relay', device=primary_switch, breaker=primary_switch,
        phase_pickup=200.0, breaker_time=0.05)
    backup: OvercurrentRelayDevice = OvercurrentRelayDevice(
        name='Backup relay', device=backup_switch, breaker=backup_switch,
        phase_pickup=200.0, breaker_time=0.05)
    primary.phase_mode = ProtectionTimeMode.Inverse
    backup.phase_mode = ProtectionTimeMode.Inverse
    primary.phase_curve.parse([[1.1, 20.0], [2.0, 3.0], [10.0, 0.6], [100.0, 0.2]])
    backup.phase_curve.parse([[1.1, 40.0], [2.0, 8.0], [10.0, 1.6], [100.0, 0.6]])
    grid.add_element(primary)
    grid.add_element(backup)
    grid.add_element(ProtectionCoordinationPair(name='Primary and backup', primary=primary, backup=backup,
                                                 minimum_margin=0.3))
    grid.add_short_circuit_event(ShortCircuitEvent(name='End three-phase', device=end, fault_type=FaultType.LLLG))
    grid.add_short_circuit_event(ShortCircuitEvent(name='End phase-ground', device=end, fault_type=FaultType.LG,
                                                   r_fault=0.01))
    grid.add_short_circuit_event(ShortCircuitEvent(name='Junction phase-ground', device=junction,
                                                   fault_type=FaultType.LG, r_fault=0.01))
    for event in grid.short_circuit_event:
        grid.add_element(ProtectionSequenceCase(name=f'{event.name} permanent', fault=event))
    add_schematic(grid, 'Relay coordination feeder')
    return grid


def make_fuse_recloser_feeder() -> MultiCircuit:
    """Build a phase-domain feeder with a recloser and a downstream fuse.

    :return: Native circuit ready for three-phase power flow and phase faults.
    """
    grid: MultiCircuit = MultiCircuit(name='Protection - fuse and recloser', Sbase=100.0)
    source: Bus = grid.add_bus(Bus(name='Source', Vnom=10.0, is_slack=True))
    upstream: Bus = grid.add_bus(Bus(name='Recloser output', Vnom=10.0))
    junction: Bus = grid.add_bus(Bus(name='Fuse input', Vnom=10.0))
    downstream: Bus = grid.add_bus(Bus(name='Fuse output', Vnom=10.0))
    end: Bus = grid.add_bus(Bus(name='Feeder end', Vnom=10.0))
    grid.add_generator(source, Generator(name='Grid source', r0=0.01, x0=0.2,
                                         r1=0.01, x1=0.2, r2=0.01, x2=0.2))
    recloser_switch: Switch = Switch(name='Recloser switch', bus_from=source, bus_to=upstream, r=0.001, x=0.01)
    fuse_switch: Switch = Switch(name='Fuse switch', bus_from=junction, bus_to=downstream, r=0.001, x=0.01)
    recloser_switch.reducible = False
    fuse_switch.reducible = False
    grid.add_switch(recloser_switch)
    grid.add_switch(fuse_switch)
    grid.add_line(Line(name='Main feeder', bus_from=upstream, bus_to=junction,
                       r=0.01, x=0.1, r0=0.02, x0=0.2))
    grid.add_line(Line(name='Lateral', bus_from=downstream, bus_to=end,
                       r=0.01, x=0.1, r0=0.02, x0=0.2))
    recloser: RecloserDevice = RecloserDevice(name='Feeder recloser', device=recloser_switch)
    recloser.breaker = recloser_switch
    recloser.phase_pickup = 100.0
    recloser.phase_mode = ProtectionTimeMode.Inverse
    recloser.phase_curve.parse([[1.0, 0.08], [200.0, 0.08]])
    recloser.phase_delayed_curve.parse([[1.0, 0.6], [200.0, 0.6]])
    recloser.breaker_time = 0.03
    recloser.fast_shots = 1
    recloser.reclose_count = 2
    recloser.interval_1 = 0.5
    recloser.interval_2 = 2.0
    fuse: FuseDevice = FuseDevice(name='Lateral fuse', device=fuse_switch, breaker=fuse_switch,
                                  rated_current=100.0, delay=0.04)
    fuse.curve.parse([[1.0, 0.2], [200.0, 0.2]])
    grid.add_element(recloser)
    grid.add_element(fuse)
    grid.add_element(ProtectionCoordinationPair(name='Fuse and recloser', primary=fuse, backup=recloser,
                                                 minimum_margin=0.3))
    grid.add_short_circuit_event(ShortCircuitEvent(name='Phase A to ground', device=end, fault_type=FaultType.LG,
                                                   method=MethodShortCircuit.phases, phases=PhasesShortCircuit.a,
                                                   r_fault=0.01))
    grid.add_short_circuit_event(ShortCircuitEvent(name='Three-phase fault', device=end, fault_type=FaultType.LLLG,
                                                   method=MethodShortCircuit.phases, phases=PhasesShortCircuit.abc,
                                                   r_fault=0.01))
    for event in grid.short_circuit_event:
        grid.add_element(ProtectionSequenceCase(name=f'{event.name} permanent', fault=event))
    grid.add_element(ProtectionSequenceCase(name='Phase A temporary 0.30 s', fault=grid.short_circuit_event[0],
                                            temporary_fault=True, clearing_time=0.3))
    add_schematic(grid, 'Fuse and recloser feeder')
    return grid


def main() -> None:
    """Write both example projects beside this script.

    :return: None.
    """
    directory: Path = Path(__file__).resolve().parent
    examples: tuple[tuple[str, MultiCircuit], ...] = (
        ('relay_coordination.veragrid', make_relay_feeder()),
        ('fuse_recloser.veragrid', make_fuse_recloser_feeder()),
    )
    for filename, grid in examples:
        output: Path = directory / filename
        logger = FileSave(grid, str(output)).save()
        if logger.has_errors():
            raise RuntimeError(str(logger))
        else:
            print(f'Saved {output}')


if __name__ == '__main__':
    main()

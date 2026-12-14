# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Run protection coordination and a trip sequence on a radial feeder."""

from VeraGridEngine.api import (Bus, FaultType, Generator, Line, MultiCircuit, OvercurrentRelayDevice,
                                PowerFlowDriver, PowerFlowOptions, ResultTypes, ShortCircuitDriver,
                                ShortCircuitEvent, ShortCircuitOptions, Switch,
                                ProtectionCoordinationPair, ProtectionSequenceCase)
from VeraGridEngine.Simulations.ProtectionCoordination.protection_coordination_driver import (
    ProtectionCoordinationDriver)
from VeraGridEngine.Simulations.ProtectionCoordination.protection_sequence_driver import ProtectionSequenceDriver


def main() -> None:
    """Build the feeder, solve a fault and print both protection studies.

    :return: None.
    """
    grid: MultiCircuit = MultiCircuit(name='Protected feeder', Sbase=100.0)
    source: Bus = grid.add_bus(Bus(name='Source', Vnom=10.0, is_slack=True))
    upstream: Bus = grid.add_bus(Bus(name='Upstream', Vnom=10.0))
    junction: Bus = grid.add_bus(Bus(name='Junction', Vnom=10.0))
    downstream: Bus = grid.add_bus(Bus(name='Downstream', Vnom=10.0))
    fault_bus: Bus = grid.add_bus(Bus(name='Fault', Vnom=10.0))
    grid.add_generator(source, Generator(r0=0.01, x0=0.2, r1=0.01, x1=0.2, r2=0.01, x2=0.2))

    backup_switch: Switch = Switch(name='Backup breaker', bus_from=source, bus_to=upstream, r=0.001, x=0.01)
    primary_switch: Switch = Switch(name='Primary breaker', bus_from=junction, bus_to=downstream, r=0.001, x=0.01)
    backup_switch.reducible = False
    primary_switch.reducible = False
    grid.add_switch(backup_switch)
    grid.add_switch(primary_switch)
    grid.add_line(Line(bus_from=upstream, bus_to=junction, r=0.01, x=0.1, r0=0.02, x0=0.2))
    grid.add_line(Line(bus_from=downstream, bus_to=fault_bus, r=0.01, x=0.1, r0=0.02, x0=0.2))

    primary: OvercurrentRelayDevice = OvercurrentRelayDevice(
        name='Primary relay', device=primary_switch, breaker=primary_switch,
        phase_pickup=100.0, phase_delay=0.2, breaker_time=0.05)
    backup: OvercurrentRelayDevice = OvercurrentRelayDevice(
        name='Backup relay', device=backup_switch, breaker=backup_switch,
        phase_pickup=100.0, phase_delay=0.6, breaker_time=0.05)
    grid.add_element(primary)
    grid.add_element(backup)
    event: ShortCircuitEvent = ShortCircuitEvent(name='Feeder fault', device=fault_bus, fault_type=FaultType.LLLG)
    grid.add_short_circuit_event(event)
    grid.add_element(ProtectionCoordinationPair(name='Primary and backup', primary=primary, backup=backup,
                                                 minimum_margin=0.3))
    grid.add_element(ProtectionSequenceCase(name='Permanent fault', fault=event))
    grid.add_element(ProtectionSequenceCase(name='Temporary fault', fault=event,
                                            temporary_fault=True, clearing_time=0.1))

    options: PowerFlowOptions = PowerFlowOptions(control_q=False)
    power_flow: PowerFlowDriver = PowerFlowDriver(grid, options)
    power_flow.run()
    if not power_flow.results.converged or power_flow.logger.has_errors():
        raise RuntimeError(str(power_flow.logger))
    else:
        pass
    fault: ShortCircuitDriver = ShortCircuitDriver(grid, ShortCircuitOptions(), options, power_flow.results, None)
    fault.run()
    if fault.logger.has_errors():
        raise RuntimeError(str(fault.logger))
    else:
        pass

    coordination: ProtectionCoordinationDriver = ProtectionCoordinationDriver(fault)
    coordination.run()
    sequence: ProtectionSequenceDriver = ProtectionSequenceDriver(fault)
    sequence.run()
    print(coordination.results.mdl(ResultTypes.ProtectionCoordinationReport).to_df())
    print(sequence.results.mdl(ResultTypes.ProtectionSequenceReport).to_df())
    print(sequence.results.mdl(ResultTypes.ProtectionSequenceSwitchStates).to_df())


if __name__ == '__main__':
    main()

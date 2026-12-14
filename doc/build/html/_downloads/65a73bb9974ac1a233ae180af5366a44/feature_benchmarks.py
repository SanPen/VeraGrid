# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""OpenDSS comparisons for harmonic flow and protective device operation."""

import csv
import math
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure
import numpy as np

from VeraGridEngine.basic_structures import Logger
from VeraGridEngine.Devices import ShortCircuitEvent
from VeraGridEngine.enumerations import DeviceType, FaultType, MethodShortCircuit, PhasesShortCircuit
from VeraGridEngine.IO.opendss import native_opendss_to_veragrid
from VeraGridEngine.Simulations.Harmonics3phase.harmonic_driver import Harmonics3phaseDriver
from VeraGridEngine.Simulations.PowerFlow.power_flow_options import PowerFlowOptions
from VeraGridEngine.Simulations.PowerFlow3ph.power_flow_driver_3ph import PowerFlowDriver3Ph
from VeraGridEngine.Simulations.ProtectionCoordination.protection_coordination_driver import CoordinationPair, ProtectionCoordinationDriver
from VeraGridEngine.Simulations.ProtectionCoordination.protection_sequence_driver import ProtectionSequenceDriver
from VeraGridEngine.Simulations.ShortCircuitStudies.short_circuit_driver import ShortCircuitDriver
from VeraGridEngine.Simulations.ShortCircuitStudies.short_circuit_options import ShortCircuitOptions
from VeraGridEngine.Devices import Shunt, RmsEvent, RmsEventsGroup
from VeraGridEngine.enumerations import DynamicIntegrationMethod, ParamPowerFlowReferenceType, VarPowerFlowReferenceType
from VeraGridEngine.Simulations.PowerFlow.power_flow_driver import PowerFlowDriver
from VeraGridEngine.Simulations.Rms.rms_driver import RmsSimulationDriver
from VeraGridEngine.Simulations.Rms.rms_options import RmsOptions
from VeraGridEngine.Templates.Rms.buses.bus_rms_template import initialize_bus_rms
from VeraGridEngine.Templates.Rms.buses.shunt_template import get_shunt_template
from VeraGridEngine.Templates.Rms.line.line_rms_template import get_line_rms_template
from VeraGridEngine.Templates.Rms.synchronous_machines.gencls_rms_template import GenclsRmsParameters, configure_gencls_block, get_gencls_rms_template
from VeraGridEngine.Utils.Symbolic.templates_common_functions import set_rms_model


def write_table(path: Path, header: list[str], rows: list[list[object]]) -> None:
    """Write a comparison table.

    :param path: Destination CSV.
    :param header: Column names.
    :param rows: Comparison rows.
    :return: None.
    """
    with path.open('w', encoding='utf-8', newline='') as stream:
        writer = csv.writer(stream)
        writer.writerow(header)
        writer.writerows(rows)


def run_opendss(executable: Path, directory: Path, script: str) -> None:
    """Run an isolated reference script and reject failed reference calculations.

    :param executable: OpenDSS-C executable.
    :param directory: Temporary case directory.
    :param script: DSS commands.
    :return: None.
    """
    (directory / 'benchmark.dss').write_text(script, encoding='utf-8')
    process = subprocess.run([str(executable), 'compile benchmark.dss'], cwd=directory,
                             capture_output=True, text=True, timeout=60, check=False)
    if process.returncode != 0:
        raise RuntimeError(f'OpenDSS exited with status {process.returncode}: {process.stdout[-500:]}')
    elif re.search(r'(?im)^\d+\s+OpenDSS\s*$', process.stdout):
        raise RuntimeError('OpenDSS reported an error: ' + process.stdout[-500:])
    else:
        pass


def read_events(path: Path) -> list[tuple[str, str, float]]:
    """Read OpenDSS control events, retaining timestamps and device identity.

    :param path: Exported OpenDSS event log.
    :return: Device, event action and absolute time in seconds.
    """
    events: list[tuple[str, str, float]] = list()
    for line in path.read_text(encoding='utf-8-sig').splitlines():
        fields: dict[str, str] = dict()
        for field in line.split(','):
            if '=' in field:
                key, value = field.split('=', 1)
                fields[key.strip().lower()] = value.strip()
            elif 'action' in fields and field.strip():
                fields['action'] += ', ' + field.strip()
            else:
                pass
        if 'element' in fields and 'action' in fields and 'sec' in fields:
            events.append((fields['element'].lower(), fields['action'],
                           3600.0 * float(fields.get('hour', '0')) + float(fields['sec'])))
        else:
            pass
    return events


def protection_reference(executable: Path | None, master: Path, disabled: str, reference_dir: Path | None = None) -> list[tuple[str, str, float]]:
    """Run one protection scenario in a fresh OpenDSS process.

    :param executable: OpenDSS-C executable, or None when using saved references.
    :param master: Feeder file.
    :param disabled: Optional relay to disable.
    :param reference_dir: Optional saved OpenDSS reference directory.
    :return: Exported control events.
    """
    if reference_dir is not None:
        if disabled:
            with (reference_dir / 'coordination.csv').open(newline='', encoding='utf-8') as stream:
                rows: list[dict[str, str]] = list(csv.DictReader(stream))
            target: str = 'backup' if disabled == 'primary' else 'primary'
            time: float = float(next(row['opendss_seconds'] for row in rows if row['quantity'] == target + ' clearing'))
            return [(f'relay.{target}', 'OPENED', time)]
        else:
            with (reference_dir / 'opendss_events.csv').open(newline='', encoding='utf-8') as stream:
                return [(row['device'], row['action'], float(row['seconds'])) for row in csv.DictReader(stream)]
    elif executable is None:
        raise ValueError('OpenDSS executable or reference data is required')
    else:
        pass
    with tempfile.TemporaryDirectory(prefix='veragrid-protection-') as name:
        directory: Path = Path(name)
        shutil.copyfile(master, directory / 'master.dss')
        command: str = f'disable relay.{disabled}\n' if disabled else ''
        run_opendss(executable, directory, 'redirect master.dss\n' + command +
                    'set voltagebases=[12.47]\ncalcvoltagebases\n'
                    'set mode=duty stepsize=0.01s number=100 controlmode=time\nsolve\nexport eventlog\n')
        return read_events(directory / 'protection_EXP_EventLog.csv')


def event_time(events: list[tuple[str, str, float]], device: str) -> float | None:
    """Find the first OpenDSS opening event for a relay.

    :param events: OpenDSS event log.
    :param device: Relay name.
    :return: Opening time or None.
    """
    matches: list[float] = [time for name, action, time in events
                            if name == f'relay.{device}' and 'OPENED' in action.upper()]
    return min(matches) if matches else None


def run_protection(master: Path, executable: Path | None, reference_dir: Path | None = None) -> list[list[object]]:
    """Compare coordination and event sequencing on a small DSS feeder.

    :param master: DSS feeder.
    :param executable: OpenDSS-C executable, or None when using saved references.
    :param reference_dir: Optional saved OpenDSS reference directory.
    :return: Summary rows.
    """
    logger: Logger = Logger()
    grid = native_opendss_to_veragrid(str(master), logger)
    if grid is None or logger.has_errors():
        raise ValueError('Protection feeder import failed: ' + str(logger))
    else:
        pass
    bus = next(item for item in grid.buses if item.name == 'load')
    grid.add_short_circuit_event(ShortCircuitEvent(device=bus, method=MethodShortCircuit.phases,
        fault_type=FaultType.LLLG, phases=PhasesShortCircuit.abc, r_fault=0.01 / (12.47 ** 2 / grid.Sbase)))
    options: PowerFlowOptions = PowerFlowOptions()
    power_flow: PowerFlowDriver3Ph = PowerFlowDriver3Ph(grid, options)
    power_flow.run()
    if not power_flow.results.converged or power_flow.logger.has_errors():
        raise ValueError('Protection prefault power flow failed: ' + str(power_flow.logger))
    else:
        pass
    fault: ShortCircuitDriver = ShortCircuitDriver(grid, ShortCircuitOptions(), options, None, power_flow.results)
    fault.run()
    if fault.logger.has_errors():
        raise ValueError('Protection fault calculation failed: ' + str(fault.logger))
    else:
        pass
    relays = grid.get_elements_by_type(DeviceType.OvercurrentRelayDevice)
    primary = next(item for item in relays if item.name == 'primary')
    backup = next(item for item in relays if item.name == 'backup')
    coordination: ProtectionCoordinationDriver = ProtectionCoordinationDriver(fault, [CoordinationPair(primary, backup, 0.3)])
    coordination.run()
    if coordination.logger.has_errors() or not coordination.coordination_results:
        raise ValueError('Protection coordination failed: ' + str(coordination.logger))
    else:
        pass
    compared = coordination.coordination_results[0]
    primary_reference: float | None = event_time(protection_reference(executable, master, 'backup', reference_dir), 'primary')
    backup_reference: float | None = event_time(protection_reference(executable, master, 'primary', reference_dir), 'backup')
    if primary_reference is None or backup_reference is None:
        raise ValueError('OpenDSS did not report both isolated relay openings')
    else:
        pass
    coordination_rows: list[list[object]] = [
        ['primary clearing', primary_reference, compared.primary.clearing_time, compared.primary.clearing_time - primary_reference],
        ['backup clearing', backup_reference, compared.backup.clearing_time, compared.backup.clearing_time - backup_reference],
        ['coordination margin', backup_reference - primary_reference, compared.margin, compared.margin - (backup_reference - primary_reference)]]
    write_table(master.parent / 'coordination.csv', ['quantity', 'opendss_seconds', 'veragrid_seconds', 'difference_seconds'], coordination_rows)
    sequence: ProtectionSequenceDriver = ProtectionSequenceDriver(fault, [primary, backup], 0)
    sequence.run()
    if sequence.sequence is None or sequence.logger.has_errors():
        raise ValueError('Protection sequence failed: ' + str(sequence.logger))
    else:
        pass
    reference_events: list[tuple[str, str, float]] = protection_reference(executable, master, '', reference_dir)
    reference_open: list[tuple[str, float]] = [(name.removeprefix('relay.'), time) for name, action, time in reference_events
                                               if name.startswith('relay.') and 'OPENED' in action.upper()]
    actual_open: list[tuple[str, float]] = [(event.relay.name, event.time) for event in sequence.sequence.events
                                            if event.relay is not None and event.action.value == 'open']
    names: list[str] = ['primary', 'backup']
    sequence_rows: list[list[object]] = list()
    for name in names:
        reference: float | None = next((time for relay_name, time in reference_open if relay_name == name), None)
        actual: float | None = next((time for relay_name, time in actual_open if relay_name == name), None)
        sequence_rows.append([name, reference, actual, actual - reference if actual is not None and reference is not None else None])
    write_table(master.parent / 'sequence.csv', ['relay', 'opendss_open_seconds', 'veragrid_open_seconds', 'difference_seconds'], sequence_rows)
    write_table(master.parent / 'opendss_events.csv', ['device', 'action', 'seconds'], [list(event) for event in reference_events])
    write_table(master.parent / 'veragrid_events.csv', ['device', 'action', 'seconds'],
                [[event.relay.name if event.relay is not None else '', event.action.value, event.time] for event in sequence.sequence.events])
    fig: Figure = Figure(figsize=(7, 3))
    FigureCanvasAgg(fig)
    axis = fig.subplots()
    axis.bar(['primary', 'backup'], [primary_reference, backup_reference], label='OpenDSS', alpha=0.6)
    axis.scatter(['primary', 'backup'], [compared.primary.clearing_time, compared.backup.clearing_time], label='VeraGrid', color='black')
    axis.set_ylabel('Clearing time (s)')
    axis.legend()
    fig.tight_layout()
    fig.savefig(master.parent / 'coordination.png', dpi=120)
    fig = Figure(figsize=(7, 2))
    FigureCanvasAgg(fig)
    axis = fig.subplots()
    for name, time in reference_open:
        axis.scatter(time, 1, marker='o', label='OpenDSS' if name == 'primary' else None)
        axis.annotate(name, (time, 1))
    for name, time in actual_open:
        axis.scatter(time, 0, marker='x', label='VeraGrid' if name == 'primary' else None)
        axis.annotate(name, (time, 0))
    axis.set_yticks([0, 1], ['VeraGrid', 'OpenDSS'])
    axis.set_xlabel('Opening time (s)')
    fig.tight_layout()
    fig.savefig(master.parent / 'sequence.png', dpi=120)
    (master.parent / 'report.md').write_text('# Protection comparison\n\n'
        'The primary and backup times are measured in separate OpenDSS runs with the other relay disabled. '
        'The sequence run enables both relays and compares actual openings. OpenDSS duty steps are 0.01 s; '
        'VeraGrid uses continuous event times. Both use a three-phase fault of 0.01 ohm.\n\n'
        '[Input](master.dss) · [Coordination](coordination.csv) · [Sequence](sequence.csv) · '
        '[OpenDSS events](opendss_events.csv) · [VeraGrid events](veragrid_events.csv) · '
        '[Coordination plot](coordination.png) · [Sequence plot](sequence.png)\n', encoding='utf-8')
    return [['protection coordination', 'compared', len(coordination_rows)], ['protection sequence', 'compared', len(sequence_rows)]]


def run_harmonics(master: Path, executable: Path | None, reference_dir: Path | None = None) -> list[list[object]]:
    """Compare load-bus harmonic voltage and line current with OpenDSS.

    :param master: DSS harmonic feeder.
    :param executable: OpenDSS-C executable, or None when using saved references.
    :param reference_dir: Optional saved OpenDSS reference directory.
    :return: Summary rows.
    """
    if reference_dir is not None:
        with (reference_dir / 'harmonicload_Mon_loadvolt_1.csv').open(newline='', encoding='utf-8-sig') as stream:
            reference_rows = list(csv.DictReader(stream, skipinitialspace=True))
    elif executable is not None:
        with tempfile.TemporaryDirectory(prefix='veragrid-harmonics-') as name:
            directory: Path = Path(name)
            shutil.copyfile(master, directory / 'master.dss')
            run_opendss(executable, directory, 'redirect master.dss\n')
            with (directory / 'harmonicload_Mon_loadvolt_1.csv').open(newline='', encoding='utf-8-sig') as stream:
                reference_rows = list(csv.DictReader(stream, skipinitialspace=True))
    else:
        raise ValueError('OpenDSS executable or reference data is required')
    grid = native_opendss_to_veragrid(str(master))
    if grid is None:
        raise ValueError('Harmonic feeder import failed')
    else:
        pass
    orders: np.ndarray = np.asarray([float(row['Harmonic']) for row in reference_rows if float(row['Harmonic']) > 1], dtype=float)
    study: Harmonics3phaseDriver = Harmonics3phaseDriver(grid, selected_orders=orders)
    study.run()
    if study.logger.has_errors():
        raise ValueError('Harmonic study failed: ' + str(study.logger))
    else:
        pass
    bus_index: int = list(grid.get_bus_names()).index('load')
    branch_index: int = list(grid.get_branch_names(add_hvdc=False, add_vsc=False, add_switch=True)).index('feeder')
    rows: list[list[object]] = list()
    for index, order in enumerate(orders):
        reference = next(row for row in reference_rows if float(row['Harmonic']) == order)
        for phase in range(1, 4):
            voltage: complex = study.results.voltage[index, 4 * bus_index + phase] * 20000 / math.sqrt(3)
            current: complex = study.results.current_to[index, 4 * branch_index + phase] * grid.Sbase * 1000 / (math.sqrt(3) * 20)
            for quantity, result, ref_mag_key, ref_angle_key in (('voltage_V', voltage, f'V{phase}', f'VAngle{phase}'),
                                                                  ('current_A', current, f'I{phase}', f'IAngle{phase}')):
                magnitude: float = float(reference[ref_mag_key])
                angle: float = float(reference[ref_angle_key])
                angle_error: float = (float(np.angle(result, deg=True)) - angle + 180) % 360 - 180
                rows.append([order, phase, quantity, magnitude, abs(result), abs(result) - magnitude,
                             angle, float(np.angle(result, deg=True)), angle_error])
    write_table(master.parent / 'harmonics.csv', ['order', 'phase', 'quantity', 'opendss_magnitude', 'veragrid_magnitude',
        'magnitude_difference', 'opendss_angle_deg', 'veragrid_angle_deg', 'angle_difference_deg'], rows)
    voltage_rows = [row for row in rows if row[2] == 'voltage_V']
    fig: Figure = Figure(figsize=(7, 3))
    FigureCanvasAgg(fig)
    axis = fig.subplots()
    for order in orders:
        series = [row for row in voltage_rows if row[0] == order]
        axis.plot([row[1] for row in series], [row[3] for row in series], 'o-', label=f'OpenDSS h={order:g}')
        axis.plot([row[1] for row in series], [row[4] for row in series], 'x--', label=f'VeraGrid h={order:g}')
    axis.set_xlabel('Phase')
    axis.set_ylabel('Harmonic voltage (V)')
    axis.legend()
    fig.tight_layout()
    fig.savefig(master.parent / 'harmonics.png', dpi=120)
    third_rows = [row for row in voltage_rows if row[0] == 3 and row[1] == 1]
    third_detail: str = (f'For the third harmonic, phase A voltage is {third_rows[0][3]:.5g} V in OpenDSS '
                         f'and {third_rows[0][4]:.5g} V in VeraGrid; the magnitude difference is '
                         f'{third_rows[0][5]:.5g} V and the angle difference is {third_rows[0][8]:.5g} degrees. '
                         'The imported line includes the OpenDSS frequency-dependent earth-return correction.\n\n'
                         if third_rows else '')
    (master.parent / 'report.md').write_text('# Harmonic comparison\n\n'
        'Three-phase load-bus harmonic voltages and line terminal currents are compared by magnitude and angle. '
        'The OpenDSS case uses neglectloady=yes; see the input script.\n\n'
        + third_detail + '[Input](master.dss) · [Comparison](harmonics.csv) · [Plot](harmonics.png)\n', encoding='utf-8')
    return [['harmonics', 'compared', len(rows)]]


def run_recloser(master: Path, executable: Path | None, reference_dir: Path | None = None) -> list[list[object]]:
    """Compare a two-shot recloser operating against a permanent fault.

    :param master: DSS feeder.
    :param executable: OpenDSS-C executable, or None when using saved references.
    :param reference_dir: Optional saved OpenDSS reference directory.
    :return: Summary rows.
    """
    if reference_dir is not None:
        with (reference_dir / 'opendss_events.csv').open(newline='', encoding='utf-8') as stream:
            reference = [(row['device'], row['action'], float(row['seconds'])) for row in csv.DictReader(stream)]
    elif executable is not None:
        with tempfile.TemporaryDirectory(prefix='veragrid-recloser-') as name:
            directory: Path = Path(name)
            shutil.copyfile(master, directory / 'master.dss')
            run_opendss(executable, directory, 'redirect master.dss\nset voltagebases=[12.47]\ncalcvoltagebases\n'
                        'set mode=duty stepsize=0.01s number=200 controlmode=time\nsolve\nexport eventlog\n')
            reference = read_events(directory / 'protection_EXP_EventLog.csv')
    else:
        raise ValueError('OpenDSS executable or reference data is required')
    grid = native_opendss_to_veragrid(str(master))
    if grid is None:
        raise ValueError('Recloser feeder import failed')
    else:
        pass
    bus = next(item for item in grid.buses if item.name == 'load')
    grid.add_short_circuit_event(ShortCircuitEvent(device=bus, method=MethodShortCircuit.phases,
        fault_type=FaultType.LLLG, phases=PhasesShortCircuit.abc, r_fault=0.01 / (12.47 ** 2 / grid.Sbase)))
    options: PowerFlowOptions = PowerFlowOptions()
    flow: PowerFlowDriver3Ph = PowerFlowDriver3Ph(grid, options)
    flow.run()
    if not flow.results.converged or flow.logger.has_errors():
        raise ValueError('Recloser prefault power flow failed: ' + str(flow.logger))
    else:
        pass
    fault: ShortCircuitDriver = ShortCircuitDriver(grid, ShortCircuitOptions(), options, None, flow.results)
    fault.run()
    if fault.logger.has_errors():
        raise ValueError('Recloser fault calculation failed: ' + str(fault.logger))
    else:
        pass
    reclosers = grid.get_elements_by_type(DeviceType.RecloserDevice)
    sequence: ProtectionSequenceDriver = ProtectionSequenceDriver(fault, reclosers, 0)
    sequence.run()
    if sequence.sequence is None or sequence.logger.has_errors():
        raise ValueError('Recloser sequence failed: ' + str(sequence.logger))
    else:
        pass
    expected: list[tuple[str, float]] = list()
    for device, action, time in reference:
        if device == 'recloser.rec' and action.upper().startswith('OPENED'):
            expected.append(('open', time))
            if 'LOCKED OUT' in action.upper():
                expected.append(('lockout', time))
            else:
                pass
        elif device == 'recloser.rec' and action.upper().startswith('CLOSED'):
            expected.append(('close', time))
        else:
            pass
    actual: list[tuple[str, float]] = [(event.action.value, event.time) for event in sequence.sequence.events
                                       if event.action.value in ('open', 'close', 'lockout')]
    count: int = max(len(expected), len(actual))
    if count == 0:
        raise ValueError('Neither solver produced a recloser operation')
    else:
        pass
    rows: list[list[object]] = list()
    for index in range(count):
        reference_action, reference_time = expected[index] if index < len(expected) else ('', None)
        actual_action, actual_time = actual[index] if index < len(actual) else ('', None)
        rows.append([index + 1, reference_action, reference_time, actual_action, actual_time,
                     actual_time - reference_time if reference_time is not None and actual_time is not None else None])
    write_table(master.parent / 'sequence.csv', ['operation', 'opendss_action', 'opendss_seconds',
        'veragrid_action', 'veragrid_seconds', 'difference_seconds'], rows)
    write_table(master.parent / 'opendss_events.csv', ['device', 'action', 'seconds'], [list(event) for event in reference])
    write_table(master.parent / 'veragrid_events.csv', ['device', 'action', 'seconds'],
                [[event.relay.name if event.relay is not None else '', event.action.value, event.time] for event in sequence.sequence.events])
    fig: Figure = Figure(figsize=(7, 2))
    FigureCanvasAgg(fig)
    axis = fig.subplots()
    for action, time in expected:
        axis.scatter(time, 1, marker='o')
        axis.annotate(action, (time, 1))
    for action, time in actual:
        axis.scatter(time, 0, marker='x')
        axis.annotate(action, (time, 0))
    axis.set_yticks([0, 1], ['VeraGrid', 'OpenDSS'])
    axis.set_xlabel('Time (s)')
    fig.tight_layout()
    fig.savefig(master.parent / 'sequence.png', dpi=120)
    (master.parent / 'report.md').write_text('# Recloser sequence comparison\n\n'
        'A permanent three-phase fault causes a fast trip, reclose and delayed trip. '
        'OpenDSS uses 0.01-second duty steps; VeraGrid uses continuous event times.\n\n'
        '[Input](master.dss) · [Comparison](sequence.csv) · [OpenDSS events](opendss_events.csv) · '
        '[VeraGrid events](veragrid_events.csv) · [Plot](sequence.png)\n', encoding='utf-8')
    return [['recloser sequence', 'compared', len(rows)]]


def read_rms_reference(directory: Path) -> tuple[list[dict[str, str]], list[dict[str, str]], list[dict[str, str]]]:
    """Read the three OpenDSS monitor exports.

    :param directory: Directory containing the reference CSV files.
    :return: Machine state, terminal voltage and power samples.
    """
    with (directory / 'rmscase_Mon_states_1.csv').open(newline='', encoding='utf-8-sig') as stream:
        states: list[dict[str, str]] = list(csv.DictReader(stream, skipinitialspace=True))
    with (directory / 'rmscase_Mon_voltage_1.csv').open(newline='', encoding='utf-8-sig') as stream:
        volts: list[dict[str, str]] = list(csv.DictReader(stream, skipinitialspace=True))
    with (directory / 'rmscase_Mon_power_1.csv').open(newline='', encoding='utf-8-sig') as stream:
        powers: list[dict[str, str]] = list(csv.DictReader(stream, skipinitialspace=True))
    return states, volts, powers


def run_rms(master: Path, executable: Path | None, reference_dir: Path | None = None) -> list[list[object]]:
    """Compare a classical generator during a three-phase resistive fault.

    :param master: OpenDSS input.
    :param executable: OpenDSS executable, or None when using saved references.
    :param reference_dir: Optional saved OpenDSS reference directory.
    :return: Summary rows.
    """
    if reference_dir is not None:
        states, volts, powers = read_rms_reference(reference_dir)
    elif executable is not None:
        with tempfile.TemporaryDirectory(prefix='veragrid-rms-') as name:
            directory: Path = Path(name)
            shutil.copyfile(master, directory / 'master.dss')
            run_opendss(executable, directory, 'redirect master.dss\n')
            states, volts, powers = read_rms_reference(directory)
    else:
        raise ValueError('OpenDSS executable or reference data is required')
    logger: Logger = Logger()
    grid = native_opendss_to_veragrid(str(master), logger)
    if grid is None or logger.has_errors():
        raise ValueError('RMS feeder import failed: ' + str(logger))
    else:
        pass
    generator = next(item for item in grid.generators if item.name == 'g1')
    source = next(item for item in grid.generators if item.name == 'OpenDSS ideal source')
    bus = generator.bus
    fault: Shunt = Shunt(name='benchmark fault', G=0.0, B=0.0)
    grid.add_shunt(bus=bus, api_obj=fault)
    for network_bus in grid.buses:
        if network_bus.rms_model.empty():
            initialize_bus_rms(network_bus, vf=grid.var_factory)
        else:
            pass
    for line in grid.lines:
        set_rms_model(line, get_line_rms_template(grid.var_factory).block, grid.var_factory)
    source_template = get_gencls_rms_template(grid.var_factory)
    configure_gencls_block(source_template.block.children[0], GenclsRmsParameters(grid.fBase, 0.0, 0.0, 0.0, 1e-6), grid.var_factory)
    set_rms_model(source, source_template.block, grid.var_factory)
    fault_model = get_shunt_template(grid.var_factory, phasor=False).block
    g = fault_model.api_obj_mapping[ParamPowerFlowReferenceType.g]
    b = fault_model.api_obj_mapping[ParamPowerFlowReferenceType.b]
    vm = fault_model.E(VarPowerFlowReferenceType.Vm)
    fault_model.event_dict[g] = grid.var_factory.add_const(value=0.0, name='g')
    fault_model.event_dict[b] = grid.var_factory.add_const(value=0.0, name='b')
    fault_model.init_eqs[fault_model.E(VarPowerFlowReferenceType.P)] = -g * vm ** 2
    fault_model.init_eqs[fault_model.E(VarPowerFlowReferenceType.Q)] = b * vm ** 2
    set_rms_model(fault, fault_model, grid.var_factory)
    group: RmsEventsGroup = RmsEventsGroup(name='three-phase fault')
    grid.add_rms_events_group(group)
    grid.add_rms_event(RmsEvent(device=fault, parameter=g, time=0.1, value=12.47 ** 2 / (5.0 * grid.Sbase), group=group))
    grid.add_rms_event(RmsEvent(device=fault, parameter=g, time=0.2, value=0.0, group=group))
    flow: PowerFlowDriver = PowerFlowDriver(grid, PowerFlowOptions())
    flow.run()
    if not flow.results.converged:
        raise ValueError('RMS prefault power flow did not converge')
    else:
        pass
    rms: RmsSimulationDriver = RmsSimulationDriver(grid, RmsOptions(time_step=0.005, simulation_time=1.0,
        integration_method=DynamicIntegrationMethod.DaeTrapezoidal, use_block_string_cache=False), flow.results)
    rms.run()
    if rms.results is None or not rms.results.converged[0] or not rms.results.well_initialized[0]:
        raise ValueError('VeraGrid RMS simulation failed: ' + str(rms.logger))
    else:
        pass
    result = rms.results
    time: np.ndarray = np.asarray(result.time_array.astype('int64'), dtype=float) / 1e9
    variables: list[str] = ['Vmmachine', 'Pgg1', 'deltag1', 'omegag1']
    traces: list[np.ndarray] = list()
    for label in variables:
        uid: int = result.vars_glob_name2uid[label]
        traces.append(result.values[:, result.uid2idx[uid], 0])
    rows: list[list[object]] = list()
    for state, voltage, power in zip(states, volts, powers):
        t: float = float(state['t(sec)'])
        reference: list[float] = [float(voltage['V1']) / (12.47e3 / math.sqrt(3.0)),
            -sum(float(power[f'P{i} (kW)']) for i in (1, 2, 3)) / 1000.0,
            float(state['Theta (Deg)']), float(state['Frequency'])]
        actual: list[float] = [float(np.interp(t, time, trace)) for trace in traces]
        actual[1] *= grid.Sbase
        actual[2] = math.degrees(actual[2])
        actual[3] *= grid.fBase
        rows.append([t, reference[0], actual[0], actual[0] - reference[0], reference[1], actual[1], actual[1] - reference[1],
                     reference[2], actual[2], actual[2] - reference[2], reference[3], actual[3], actual[3] - reference[3]])
    write_table(master.parent / 'rms_comparison.csv', ['time_s', 'opendss_voltage_pu', 'veragrid_voltage_pu', 'voltage_difference_pu',
        'opendss_power_mw', 'veragrid_power_mw', 'power_difference_mw', 'opendss_angle_deg', 'veragrid_angle_deg', 'angle_difference_deg',
        'opendss_frequency_hz', 'veragrid_frequency_hz', 'frequency_difference_hz'], rows)
    fig: Figure = Figure(figsize=(9, 8))
    FigureCanvasAgg(fig)
    axes = fig.subplots(4, 1, sharex=True)
    array: np.ndarray = np.asarray(rows, dtype=float)
    labels: list[str] = ['Voltage (pu)', 'Power (MW)', 'Angle (deg)', 'Frequency (Hz)']
    for index, axis in enumerate(axes):
        axis.plot(array[:, 0], array[:, 1 + 3 * index], label='OpenDSS')
        axis.plot(array[:, 0], array[:, 2 + 3 * index], label='VeraGrid', linestyle='--')
        axis.set_ylabel(labels[index])
    axes[0].legend()
    axes[-1].set_xlabel('Time (s)')
    fig.tight_layout()
    fig.savefig(master.parent / 'rms_comparison.png', dpi=120)
    maxima: list[float] = [float(np.max(np.abs(array[:, index]))) for index in (3, 6, 9, 12)]
    (master.parent / 'report.md').write_text('# Classical generator RMS comparison\n\n'
        'A balanced 5 MVA generator feeds a source through an impedance. A 5 ohm three-phase fault is applied '
        'at 0.1 s and cleared at 0.2 s. OpenDSS uses predictor-corrector steps; VeraGrid uses implicit trapezoidal '
        'steps, both 5 ms. The benchmark constructs the fault events explicitly because OpenDSS scripting events '
        'are not imported. The source is approximated by a fixed-rotor classical machine behind 1e-6 pu.\n\n'
        f'Maximum absolute differences: voltage {maxima[0]:.6g} pu, power {maxima[1]:.6g} MW, '
        f'rotor angle {maxima[2]:.6g} degrees, frequency {maxima[3]:.6g} Hz.\n\n'
        '[Input](master.dss) · [Comparison](rms_comparison.csv) · [Plot](rms_comparison.png)\n', encoding='utf-8')
    return [['RMS generator', 'compared', len(states)]]


def run_case(case: Path, executable: Path | None, reference_dir: Path | None = None) -> list[list[object]]:
    """Run the selected case and save its local summary.

    :param case: Case directory.
    :param executable: OpenDSS-C executable, or None when using saved references.
    :param reference_dir: Optional saved OpenDSS reference directory.
    :return: Comparison summary.
    """
    if case.name == 'harmonic_load':
        rows: list[list[object]] = run_harmonics(case / 'master.dss', executable, reference_dir)
    elif case.name == 'protection_sequence':
        rows = run_protection(case / 'master.dss', executable, reference_dir)
    elif case.name == 'recloser_sequence':
        rows = run_recloser(case / 'master.dss', executable, reference_dir)
    elif case.name == 'rms_generator':
        rows = run_rms(case / 'master.dss', executable, reference_dir)
    else:
        raise ValueError('Unknown feature benchmark: ' + case.name)
    write_table(case / 'feature_summary.csv', ['feature', 'status', 'compared_rows'], rows)
    return rows


def run_feature_suite(base: Path, executable: Path) -> None:
    """Run every feature comparison and record failures without stopping the suite.

    :param base: Benchmark directory.
    :param executable: OpenDSS-C executable.
    :return: None.
    """
    root: Path = base / 'data' / 'feature_benchmarks'
    summary: list[list[object]] = list()
    for name in ('harmonic_load', 'protection_sequence', 'recloser_sequence', 'rms_generator'):
        case: Path = root / name
        try:
            rows: list[list[object]] = run_case(case, executable)
            for row in rows:
                summary.append([str(case.relative_to(base)), row[0], row[1], row[2], ''])
            print(f'Feature benchmark {name}: compared', flush=True)
        except Exception as error:
            detail: str = re.sub(r'/tmp/[^ ]+', 'reference-copy', str(error)).replace(str(base) + '/', '')
            summary.append([str(case.relative_to(base)), name, 'error', 0, detail])
            (case / 'report.md').write_text(f'# {name}\n\nStatus: error\n\n{detail}\n', encoding='utf-8')
            print(f'Feature benchmark {name}: {detail}', flush=True)
    write_table(base / 'feature_results.csv', ['case', 'feature', 'status', 'compared_rows', 'details'], summary)

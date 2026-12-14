# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Read the JSON data written by VeraGrid's Power Grid Model exporter."""

import json
import math
from typing import Any
import numpy as np
import pandas as pd
from VeraGridEngine.basic_structures import Logger
from VeraGridEngine.Devices import Bus, Line, Load, Shunt, StaticGenerator, Transformer2W
from VeraGridEngine.Devices.multi_circuit import MultiCircuit


def read_pgm_data(file_name: str) -> tuple[dict[str, list[dict[str, Any]]], dict[str, Any]]:
    """Normalize exported structured-array records into named fields.

    :param file_name: Path to the exported Power Grid Model JSON file.
    :return: Input records and time-series updates.
    :raises ValueError: If the input is not a supported VeraGrid PGM export.
    """
    # Structured NumPy arrays are serialized as positional records; keep the
    # field order identical to the exporter and accept named records as well.
    fields: dict[str, tuple[str, ...]] = {
        'node': ('id', 'u_rated'),
        'line': ('id', 'from_node', 'to_node', 'from_status', 'to_status', 'r1', 'x1', 'c1', 'tan1',
                 'r0', 'x0', 'c0', 'tan0', 'i_n'),
        'transformer': ('id', 'from_node', 'to_node', 'from_status', 'to_status', 'u1', 'u2', 'sn',
                        'uk', 'pk', 'i0', 'p0', 'winding_from', 'winding_to', 'clock', 'tap_side',
                        'tap_pos', 'tap_min', 'tap_max', 'tap_nom', 'tap_size', 'uk_min', 'uk_max',
                        'pk_min', 'pk_max', 'r_grounding_from', 'x_grounding_from',
                        'r_grounding_to', 'x_grounding_to'),
        'sym_load': ('id', 'node', 'status', 'type', 'p_specified', 'q_specified'),
        'sym_gen': ('id', 'node', 'status', 'type', 'p_specified', 'q_specified'),
        'source': ('id', 'node', 'status', 'u_ref', 'u_ref_angle', 'sk', 'rx_ratio', 'z01_ratio'),
        'shunt': ('id', 'node', 'status', 'g1', 'b1', 'g0', 'b0'),
    }
    with open(file_name, encoding='utf-8') as file:
        data: Any = json.load(file)
    if not isinstance(data, dict) or not isinstance(data.get('input_data'), dict):
        raise ValueError('Expected a VeraGrid Power Grid Model export with input_data')
    else:
        pass
    inputs: dict[str, Any] = data['input_data']
    updates: Any = data.get('mutation', dict())
    if not isinstance(updates, dict):
        raise ValueError('Power Grid Model mutation must be an object')
    else:
        pass
    normalized: dict[str, list[dict[str, Any]]] = dict()
    for component, records in inputs.items():
        names: tuple[str, ...] | None = fields.get(component, None)
        if names is None:
            if records:
                raise ValueError('Unsupported Power Grid Model component: ' + component)
            else:
                pass
        elif not isinstance(records, list):
            raise ValueError('Power Grid Model component must be a list: ' + component)
        else:
            normalized[component] = list()
            component_ids: set[int] = set()
            for record in records:
                if isinstance(record, dict):
                    named_record: dict[str, Any] = record
                elif isinstance(record, list) and len(record) == len(names):
                    named_record = dict(zip(names, record))
                else:
                    raise ValueError('Invalid Power Grid Model record: ' + component)
                component_id: int = int(named_record['id'])
                if component_id in component_ids:
                    raise ValueError('Duplicate Power Grid Model component ID: ' + str(component_id))
                else:
                    component_ids.add(component_id)
                    normalized[component].append(named_record)
    if not normalized.get('node'):
        raise ValueError('Power Grid Model input has no nodes')
    else:
        pass
    return normalized, updates


def convert_pgm_snapshot(inputs: dict[str, list[dict[str, Any]]], base_mva: float,
                         frequency_hz: float, logger: Logger) -> MultiCircuit:
    """Convert the static components of a VeraGrid-exported PGM model.

    :param inputs: Normalized PGM component records.
    :param base_mva: System base power in MVA.
    :param frequency_hz: System frequency in Hz.
    :param logger: Destination for conversion warnings.
    :return: Circuit containing the converted snapshot.
    """
    if not math.isfinite(base_mva) or not math.isfinite(frequency_hz) or base_mva <= 0.0 or frequency_hz <= 0.0:
        raise ValueError('Base power and frequency must be finite and positive')
    else:
        pass
    circuit: MultiCircuit = MultiCircuit(name='Power Grid Model', Sbase=base_mva, fbase=frequency_hz)
    logger.add_warning('PGM does not include system base power or frequency; selected values were used',
                       value=f'{base_mva} MVA, {frequency_hz} Hz')
    buses: dict[int, Bus] = dict()
    for row in inputs['node']:
        node_id: int = int(row['id'])
        voltage: float = float(row['u_rated']) / 1000.0
        if node_id in buses or not math.isfinite(voltage) or voltage <= 0.0:
            raise ValueError('Duplicate node ID or invalid node voltage')
        else:
            bus: Bus = Bus(name='Node ' + str(node_id), code=str(node_id), Vnom=voltage)
            buses[node_id] = bus
            circuit.add_bus(bus)

    # Check references before conversion so the import log identifies the bad component.
    for component, node_fields in (('source', ('node',)), ('sym_load', ('node',)),
                                   ('sym_gen', ('node',)), ('shunt', ('node',)),
                                   ('line', ('from_node', 'to_node')),
                                   ('transformer', ('from_node', 'to_node'))):
        for row in inputs.get(component, list()):
            for node_field in node_fields:
                if int(row[node_field]) not in buses:
                    raise ValueError(f"PGM {component} {row['id']} references unknown node {row[node_field]}")
                else:
                    pass

    for row in inputs.get('source', list()):
        source_bus: Bus = buses[int(row['node'])]
        if bool(row['status']):
            source_bus.is_slack = True
            source_bus.Vm0 = float(row['u_ref'])
            angle: Any = row.get('u_ref_angle', None)
            if angle is not None and math.isfinite(float(angle)):
                source_bus.Va0 = float(angle)
            else:
                pass
        else:
            pass
    if inputs.get('source'):
        logger.add_warning('PGM source impedance is not preserved in the slack-bus representation')
    else:
        pass

    for row in inputs.get('line', list()):
        first: Bus = buses[int(row['from_node'])]
        second: Bus = buses[int(row['to_node'])]
        if bool(row['from_status']) != bool(row['to_status']):
            logger.add_warning('A PGM line with one disconnected terminal was imported as inactive',
                               device=str(row['id']))
        else:
            pass
        zbase: float = first.Vnom ** 2 / base_mva
        omega: float = 2.0 * math.pi * frequency_hz
        line: Line = Line(bus_from=first, bus_to=second, name='Line ' + str(row['id']), code=str(row['id']),
                          active=bool(row['from_status']) and bool(row['to_status']),
                          r=float(row['r1']) / zbase, x=float(row['x1']) / zbase,
                          b=float(row['c1']) * omega * zbase,
                          g=float(row['c1']) * omega * zbase * float(row['tan1']),
                          r0=float(row['r0']) / zbase, x0=float(row['x0']) / zbase,
                          b0=float(row['c0']) * omega * zbase,
                          g0=float(row['c0']) * omega * zbase * float(row['tan0']),
                          rate=float(row['i_n']) * math.sqrt(3.0) * first.Vnom / 1000.0)
        transformer_count: int = len(circuit.transformers2w)
        circuit.add_line(line)
        if len(circuit.transformers2w) > transformer_count:
            logger.add_warning('A PGM line was converted to a transformer because terminal voltages differ',
                               device=str(row['id']))
        else:
            pass

    for row in inputs.get('transformer', list()):
        first = buses[int(row['from_node'])]
        second = buses[int(row['to_node'])]
        if bool(row['from_status']) != bool(row['to_status']):
            logger.add_warning('A PGM transformer with one disconnected terminal was imported as inactive',
                               device=str(row['id']))
        else:
            pass
        rating: float = float(row['sn']) / 1e6
        if not math.isfinite(rating) or rating <= 0.0:
            raise ValueError('Transformer rating must be finite and positive')
        else:
            pass
        resistance: float = float(row['pk']) / float(row['sn']) * base_mva / rating
        impedance: float = float(row['uk']) * base_mva / rating
        if abs(resistance) > abs(impedance):
            raise ValueError('Transformer copper loss exceeds short circuit impedance')
        else:
            pass
        transformer: Transformer2W = Transformer2W(
            bus_from=first, bus_to=second, name='Transformer ' + str(row['id']), code=str(row['id']),
            active=bool(row['from_status']) and bool(row['to_status']), rate=rating,
            r=resistance, x=math.sqrt(max(0.0, impedance ** 2 - resistance ** 2)),
            tap_phase=math.radians(float(row['clock']) * 30.0),
        )
        circuit.add_transformer2w(transformer)
    if inputs.get('transformer'):
        logger.add_warning('PGM transformer winding, tap and no-load details are not fully represented')
    else:
        pass

    if inputs.get('sym_load'):
        logger.add_warning('PGM ZIP load components are imported as separate loads; original grouping is unavailable')
    else:
        pass
    for row in inputs.get('sym_load', list()):
        component_id: str = str(row['id'])
        tpe: int = int(row['type'])
        p: float = float(row['p_specified']) / 1e6
        q: float = float(row['q_specified']) / 1e6
        load: Load = Load(name='Load ' + component_id, code=component_id, active=bool(row['status']))
        if tpe == 0:
            load.P, load.Q = p, q
        elif tpe == 1:
            load.Ir, load.Ii = p, q
        elif tpe == 2:
            load.G, load.B = p, q
        else:
            raise ValueError('Unsupported PGM load type: ' + str(tpe))
        circuit.add_load(bus=buses[int(row['node'])], api_obj=load)

    if inputs.get('sym_gen'):
        logger.add_warning('PGM generators are imported as static generators; original control and device type are unavailable')
    else:
        pass
    for row in inputs.get('sym_gen', list()):
        if int(row['type']) != 0:
            raise ValueError('Unsupported non-constant-power PGM generator')
        else:
            generator: StaticGenerator = StaticGenerator(
                name='Generator ' + str(row['id']), code=str(row['id']), active=bool(row['status']),
                P=float(row['p_specified']) / 1e6, Q=float(row['q_specified']) / 1e6,
            )
            circuit.add_static_generator(bus=buses[int(row['node'])], api_obj=generator)

    for row in inputs.get('shunt', list()):
        bus = buses[int(row['node'])]
        factor: float = bus.Vnom ** 2 / base_mva
        shunt: Shunt = Shunt(name='Shunt ' + str(row['id']), code=str(row['id']), active=bool(row['status']),
                             G=float(row['g1']) * factor, B=float(row['b1']) * factor,
                             G0=float(row['g0']) * factor, B0=float(row['b0']) * factor)
        circuit.add_shunt(bus=bus, api_obj=shunt)
    return circuit


def apply_pgm_profiles(circuit: MultiCircuit, inputs: dict[str, list[dict[str, Any]]],
                       updates: dict[str, Any], start_time: str, interval_minutes: int,
                       logger: Logger) -> None:
    """Apply batch updates using the user-provided profile time axis.

    :param circuit: Circuit containing the converted snapshot.
    :param inputs: Normalized input records.
    :param updates: PGM batch updates grouped by component.
    :param start_time: First profile timestamp.
    :param interval_minutes: Time between profile entries in minutes.
    :param logger: Destination for conversion warnings.
    :return: None.
    """
    if interval_minutes <= 0:
        raise ValueError('Profile interval must be positive')
    else:
        pass
    step_count: int = 0
    for component, steps in updates.items():
        if component not in ('sym_load', 'sym_gen') and steps:
            raise ValueError('Unsupported PGM update component: ' + component)
        elif not isinstance(steps, list):
            raise ValueError('PGM updates must be lists of time steps')
        elif len(steps) > 0:
            if step_count == 0:
                step_count = len(steps)
            elif step_count != len(steps):
                raise ValueError('PGM update components have different numbers of time steps')
            else:
                pass
        else:
            pass
    if step_count == 0:
        return
    else:
        circuit.time_profile = pd.date_range(start=pd.Timestamp(start_time), periods=step_count,
                                             freq=pd.Timedelta(minutes=interval_minutes))
        circuit.ensure_profiles_exist()
        logger.add_warning('PGM profile timestamps are not stored in the file; the selected start and interval were used',
                           value=f'{start_time}, {interval_minutes} minutes')

    for component in ('sym_load', 'sym_gen'):
        steps = updates.get(component, list())
        if not steps:
            continue
        else:
            pass
        devices = circuit.loads if component == 'sym_load' else circuit.static_generators
        records: dict[int, dict[str, Any]] = {int(row['id']): row for row in inputs.get(component, list())}
        devices_by_id: dict[int, Load | StaticGenerator] = {int(device.code): device for device in devices}
        values: dict[int, tuple[np.ndarray, np.ndarray, np.ndarray]] = dict()
        for component_id, record in records.items():
            values[component_id] = (
                np.full(step_count, float(record['p_specified']) / 1e6),
                np.full(step_count, float(record['q_specified']) / 1e6),
                np.full(step_count, bool(record['status']), dtype=bool),
            )
        for time_index, rows in enumerate(steps):
            if not isinstance(rows, list):
                raise ValueError('PGM update step must contain a list of records')
            else:
                pass
            updated_ids: set[int] = set()
            for row in rows:
                if isinstance(row, list) and len(row) == 4:
                    component_id = int(row[0])
                    status, p, q = row[1], row[2], row[3]
                elif isinstance(row, dict):
                    component_id = int(row['id'])
                    status, p, q = row.get('status'), row.get('p_specified'), row.get('q_specified')
                else:
                    raise ValueError('Invalid PGM update record for ' + component)
                if component_id in updated_ids:
                    raise ValueError('Duplicate PGM update ID in one time step: ' + str(component_id))
                elif component_id not in values:
                    raise ValueError('PGM update references an unknown component ID: ' + str(component_id))
                else:
                    updated_ids.add(component_id)
                    p_values, q_values, active_values = values[component_id]
                    if p is not None and math.isfinite(float(p)):
                        p_values[time_index] = float(p) / 1e6
                    else:
                        pass
                    if q is not None and math.isfinite(float(q)):
                        q_values[time_index] = float(q) / 1e6
                    else:
                        pass
                    if status is not None and int(status) not in (-128, 0, 1):
                        raise ValueError('Invalid PGM update status: ' + str(status))
                    elif status is not None and int(status) != -128:
                        active_values[time_index] = bool(int(status))
                    else:
                        pass
        for component_id, (p_values, q_values, active_values) in values.items():
            device = devices_by_id[component_id]
            tpe: int = int(records[component_id]['type'])
            if isinstance(device, Load) and tpe == 1:
                device.Ir_prof = p_values
                device.Ii_prof = q_values
            elif isinstance(device, Load) and tpe == 2:
                device.G_prof = p_values
                device.B_prof = q_values
            else:
                device.P_prof = p_values
                device.Q_prof = q_values
            device.active_prof = active_values

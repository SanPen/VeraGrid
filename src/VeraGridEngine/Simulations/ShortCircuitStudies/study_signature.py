# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Detect edits to the electrical snapshot used by a short-circuit study."""

from enum import Enum, EnumType
from hashlib import sha256
import numpy as np

from VeraGridEngine.Devices.admittance_matrix import AdmittanceMatrix
from VeraGridEngine.Devices.Branches.tap_changer import TapChanger
from VeraGridEngine.Devices.Branches.overhead_line_type import OverheadLineType
from VeraGridEngine.Devices.Injections.generator_q_curve import GeneratorQCurve
from VeraGridEngine.Devices.multi_circuit import MultiCircuit
from VeraGridEngine.Devices.Parents.editable_device import EditableDevice, GCProp
from VeraGridEngine.enumerations import DeviceType, SubObjectType


def short_circuit_snapshot_signature(grid: MultiCircuit, include_faults: bool = True) -> str:
    """Hash registered snapshot data for buses, branches, injections and faults.

    Protection settings are excluded because they can be edited after the fault
    calculation. Metadata such as names and comments is also excluded.

    :param grid: Studied circuit.
    :param include_faults: Include fault events; exclude them for prefault power flow.
    :return: SHA-256 digest of the electrical snapshot.
    """
    # Preserve device ordering because result arrays use the compiled ordering.
    groups: list[list[EditableDevice]] = [grid.buses]
    if include_faults:
        groups.append(grid.short_circuit_event)
    else:
        pass
    for branch_group in grid.get_branch_lists(add_vsc=True, add_hvdc=True, add_switch=True):
        groups.append(branch_group)
    for injection_group in grid.get_injection_devices_lists():
        groups.append(injection_group)
    records: list[object] = [grid.Sbase, grid.fBase]
    for group in groups:
        records.append(len(group))
        for device in group:
            records.append((device.device_type.value, device.idtag))
            prop: GCProp
            for prop in device.property_list:
                if prop.name in ('name', 'code', 'comment', 'rdfid', 'idtag', 'device_name'):
                    pass
                elif prop.tpe in (float, int, bool, str) or isinstance(prop.tpe, (EnumType, DeviceType)):
                    value = device.get_snapshot_value(prop)
                    if isinstance(value, EditableDevice):
                        records.append((prop.name, value.idtag))
                    elif isinstance(value, Enum):
                        records.append((prop.name, value.value))
                    elif value is not None and prop.tpe is float:
                        records.append((prop.name, float(value)))
                    elif value is not None and prop.tpe is int:
                        records.append((prop.name, int(value)))
                    else:
                        records.append((prop.name, value))
                elif prop.tpe == SubObjectType.AdmittanceMatrix:
                    matrix = device.get_snapshot_value(prop)
                    if isinstance(matrix, AdmittanceMatrix):
                        records.append((prop.name, matrix.to_dict()))
                    else:
                        records.append((prop.name, None))
                elif prop.tpe == SubObjectType.TapChanger:
                    tap = device.get_snapshot_value(prop)
                    if isinstance(tap, TapChanger):
                        records.append((prop.name, tap.to_dict()))
                    else:
                        records.append((prop.name, None))
                elif prop.tpe == SubObjectType.GeneratorQCurve:
                    curve = device.get_snapshot_value(prop)
                    if isinstance(curve, GeneratorQCurve):
                        records.append((prop.name, np.asarray(curve.get_data(), dtype=float).tolist()))
                    else:
                        records.append((prop.name, None))
                elif prop.tpe == SubObjectType.Array:
                    array = device.get_snapshot_value(prop)
                    if isinstance(array, np.ndarray):
                        records.append((prop.name, np.asarray(array, dtype=float).tolist()))
                    else:
                        records.append((prop.name, None))
                else:
                    pass
    # Coupled tower matrices are used directly by the phase-domain compiler.
    # Materialize an unloaded template exactly as the compiler does before hashing it.
    for line in grid.lines:
        if line.active and line.coupling_group and isinstance(line.template, OverheadLineType):
            tower: OverheadLineType = line.template
            if not tower.is_computed():
                tower.compute()
            else:
                pass
            records.append((line.idtag, 'coupled tower',
                            None if tower.z_abc is None else tower.z_abc.tolist(),
                            None if tower.y_abc is None else tower.y_abc.tolist(),
                            None if tower.z_phases_abc is None else tower.z_phases_abc.tolist()))
        else:
            pass
    return sha256(repr(records).encode('utf-8')).hexdigest()

# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from typing import TYPE_CHECKING
import json
from typing import List
from VeraGridEngine.Devices.Events.contingency import Contingency, ContingencyOperationTypes
from VeraGridEngine.Devices.Events.contingency_group import ContingencyGroup

if TYPE_CHECKING:
    from VeraGridEngine.Devices.multi_circuit import MultiCircuit


def parse_contingencies(data):
    """

    :param data:
    :return:
    """
    contingencies: List[Contingency] = list()

    for key, jentry in data.items():
        group = ContingencyGroup(
            idtag=key,
            name=str(jentry['name']) if 'name' in jentry.keys() else None,
            category=str(jentry['category']) if 'category' in jentry.keys() else None,
        )

        for elem in jentry['elements']:
            cnt = Contingency(
                idtag=elem.get('key', None),
                device=None,
                name=str(elem.get('name', "")),
                code=str(elem.get('code', "")),
                prop=ContingencyOperationTypes(str(elem['property'])) if 'property' in elem.keys() else ContingencyOperationTypes.Active,
                value=str(elem['value']) if 'value' in elem.keys() else 0,
                group=group
            )

            device_idtag: str = str(elem.get('device_idtag', ''))
            if device_idtag:
                cnt.device_idtag = device_idtag
            else:
                pass
            contingencies.append(cnt)

    return contingencies


def import_contingencies_from_json(file_name: str) -> List[Contingency]:
    """Read a supported contingency exchange file.

    :param file_name: Path to the JSON file.
    :return: Parsed contingencies.
    :raises ValueError: If the file is not a supported contingency exchange.
    """
    with open(file_name, encoding="utf-8") as file:
        data = json.load(file)

    if (not isinstance(data, dict)
            or data.get('file_type', data.get('type', '')) != 'Contingency Exchange Json File'
            or float(data.get('version', -1)) != 0.0
            or not isinstance(data.get('contingencies'), dict)):
        raise ValueError("Not a supported contingency exchange file")
    else:
        return parse_contingencies(data=data["contingencies"])


def get_contingencies_dict(circuit: MultiCircuit):
    """

    :param circuit:
    :return:
    """
    contingency_groups = dict()

    for contingency in circuit.contingencies:

        element = {
            "key": contingency.idtag,
            "name": contingency.name,
            "code": contingency.code,
            "device_idtag": contingency.device_idtag,
            "property": contingency.prop.value,
            "value": contingency.value,
        }

        if contingency.group.idtag not in contingency_groups.keys():
            contingency_groups[contingency.group.idtag] = {
                "name": contingency.group.name,
                "category": contingency.group.category,
                "elements": [element]
            }

        else:
            contingency_groups[contingency.group.idtag]['elements'].append(element)

    return contingency_groups


def export_contingencies_json_file(circuit: MultiCircuit, file_path):

    version = 0.0

    contingencies = get_contingencies_dict(circuit=circuit)

    data = {
        'file_type': 'Contingency Exchange Json File',
        'version': str(version),
        'contingencies': contingencies,
    }

    data_str = json.dumps(data, indent=True)

    # Save json to a text file
    text_file = open(file_path, "w")
    text_file.write(data_str)
    text_file.close()

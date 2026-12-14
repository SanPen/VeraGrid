# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty

from typing import Any, Dict, List


from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement
from VeraGridEngine.IO.dgs.devices._parsing import split_dgs_line



class IntGrfgroup(DGSElement):
    """Optional PowerFactory graphic grouping node."""
    element_type = 'IntGrfgroup'
    properties_list = [
        DgsProperty('ID', 'a:40', 'DGS field ID', py_name='ID'),
        DgsProperty('OP', 'a:1', 'DGS operation marker', py_name='OP'),
        DgsProperty('loc_name', 'a:80', 'Graphic group name', py_name='loc_name'),
        DgsProperty('fold_id', 'p', 'Parent graphic container', py_name='fold_id'),
    ]

    def __init__(self) -> None:
        self.ID: str = ""
        self.OP: str = ""
        self.loc_name: str = ""
        self.fold_id: str = ""
        self.raw_attributes: Dict[str, str] = dict()

    @classmethod
    def parse_line(cls, line: str, header_map: dict[str, int]) -> "IntGrfgroup":
        obj: IntGrfgroup = super().parse_line(line=line, header_map=header_map)
        parts: List[str] = split_dgs_line(line)
        known_names: set[str] = set(obj.properties)
        known_names.add("FID")
        for column_name, column_index in header_map.items():
            if column_name not in known_names and 0 <= column_index < len(parts):
                obj.raw_attributes[column_name] = parts[column_index]
        return obj

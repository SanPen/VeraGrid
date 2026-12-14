# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty

from typing import Any, Dict, List


from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement
from VeraGridEngine.IO.dgs.devices._parsing import dgs_get, parse_dgs_size, split_dgs_line



class IntMonsel(DGSElement):
    """PowerFactory IntMonsel selection or filtering object."""

    __slots__ = ('ID', 'loc_name', 'fold_id', 'root_id', 'chr_name', 'for_name', 'dat_src', 'gnrl_modby', 'iSchemeStatus', 'gnrl_modif', 'mon_ptrs')
    element_type = "IntMonsel"
    properties_list = [
        DgsProperty("ID", "a:40", "ID", py_name="ID"),
        DgsProperty("loc_name", "a:80", "loc_name", py_name="loc_name"),
        DgsProperty("fold_id", "p", "fold_id", py_name="fold_id"),
        DgsProperty("root_id", "p", "root_id", py_name="root_id"),
        DgsProperty("chr_name", "a:40", "chr_name", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "for_name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "dat_src", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "gnrl_modby", py_name="gnrl_modby"),
        DgsProperty("iSchemeStatus", "i", "iSchemeStatus", py_name="iSchemeStatus"),
        DgsProperty("gnrl_modif", "i", "gnrl_modif", py_name="gnrl_modif"),
    ]

    def __init__(self) -> None:
        """Initialize IntMonsel fields.

        :return: None.
        """
        self.ID: str = ""
        self.loc_name: str = ""
        self.fold_id: str | None = None
        self.root_id: str | None = None
        self.chr_name: str = ""
        self.for_name: str = ""
        self.dat_src: str = ""
        self.gnrl_modby: str = ""
        self.iSchemeStatus: int = 0
        self.gnrl_modif: int = 0
        self.mon_ptrs: List[str | None] = list()

    @classmethod
    def parse_line(cls, line: str, header_map: dict[str, int]) -> IntMonsel:
        """Parse the variable fields alongside scalar properties.

        :param line: DGS record.
        :param header_map: Column names and their indices.
        :return: Parsed selection or filter.
        """
        parts: List[str] = split_dgs_line(line)
        obj: IntMonsel = super().parse_line(line, header_map)
        size: int = parse_dgs_size(dgs_get(parts, header_map, "mon_ptrs:SIZEROW"))
        if size <= len(header_map):
            for index in range(size):
                value: str | None = dgs_get(parts, header_map, f"mon_ptrs:{index}")
                if value is not None and value.strip() not in {"", "*"}:
                    obj.mon_ptrs.append(value.strip())
                else:
                    obj.mon_ptrs.append(None)
        else:
            pass
        return obj

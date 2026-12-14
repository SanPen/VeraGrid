# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty

from typing import Any, Dict, List


from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement
from VeraGridEngine.IO.dgs.devices._parsing import dgs_get, infer_dgs_vector_size, parse_dgs_size, split_dgs_line



class IntMon(DGSElement):
    """PowerFactory monitor and its selected variables."""

    __slots__ = ("ID", "loc_name", "fold_id", "chr_name", "for_name", "dat_src", "gnrl_modby", "classnm",
                 "filtvar", "filtbus", "iSchemeStatus", "iopt_out", "iopt_all", "iopt_var", "iopt_loc",
                 "iopt_rec", "gnrl_modif", "obj_id", "setFilt", "vars")
    element_type = "IntMon"
    properties_list = [
        DgsProperty("ID", "a:40", "Object ID", py_name="ID"),
        DgsProperty("loc_name", "a:80", "Name", py_name="loc_name"),
        DgsProperty("fold_id", "p", "Parent", py_name="fold_id"),
        DgsProperty("chr_name", "a:40", "Description", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "Foreign name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "Data source", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "Last modifying user", py_name="gnrl_modby"),
        DgsProperty("classnm", "a:15", "Monitored class", py_name="classnm"),
        DgsProperty("filtvar", "a:80", "Variable filter", py_name="filtvar"),
        DgsProperty("filtbus", "a:80", "Bus filter", py_name="filtbus"),
        DgsProperty("iSchemeStatus", "i", "Scheme status", py_name="iSchemeStatus"),
        DgsProperty("iopt_out", "i", "Output option", py_name="iopt_out"),
        DgsProperty("iopt_all", "i", "All-object option", py_name="iopt_all"),
        DgsProperty("iopt_var", "i", "Variable option", py_name="iopt_var"),
        DgsProperty("iopt_loc", "i", "Location option", py_name="iopt_loc"),
        DgsProperty("iopt_rec", "i", "Recording option", py_name="iopt_rec"),
        DgsProperty("gnrl_modif", "i", "Modification timestamp", py_name="gnrl_modif"),
        DgsProperty("obj_id", "p", "Monitored object", py_name="obj_id"),
        DgsProperty("setFilt", "p", "Object filter", py_name="setFilt"),
    ]

    def __init__(self) -> None:
        """Initialize the monitor fields.

        :return: None.
        """
        self.ID: str = ""
        self.loc_name: str = ""
        self.fold_id: str = ""
        self.chr_name: str = ""
        self.for_name: str = ""
        self.dat_src: str = ""
        self.gnrl_modby: str = ""
        self.classnm: str = ""
        self.filtvar: str = ""
        self.filtbus: str = ""
        self.iSchemeStatus: int = 0
        self.iopt_out: int = 0
        self.iopt_all: int = 0
        self.iopt_var: int = 0
        self.iopt_loc: int = 0
        self.iopt_rec: int = 0
        self.gnrl_modif: int = 0
        self.obj_id: str = ""
        self.setFilt: str = ""
        self.vars: List[str] = list()

    @classmethod
    def parse_line(cls, line: str, header_map: dict[str, int]) -> IntMon:
        """Parse the monitored-variable vector, preserving its slots.

        :param line: Complete DGS record.
        :param header_map: Column names and indices.
        :return: Parsed monitor.
        """
        parts: List[str] = split_dgs_line(line)
        obj: IntMon = super().parse_line(line, header_map)
        # A star is a monitor filter wildcard, not a missing-value placeholder.
        class_filter: str | None = dgs_get(parts, header_map, "classnm")
        variable_filter: str | None = dgs_get(parts, header_map, "filtvar")
        bus_filter: str | None = dgs_get(parts, header_map, "filtbus")
        if class_filter is not None:
            obj.classnm = class_filter.strip()
        else:
            pass
        if variable_filter is not None:
            obj.filtvar = variable_filter.strip()
        else:
            pass
        if bus_filter is not None:
            obj.filtbus = bus_filter.strip()
        else:
            pass
        raw_size: str | None = dgs_get(parts, header_map, "vars:SIZEROW")
        if raw_size is None or raw_size.strip() in {"", "*"}:
            size: int = infer_dgs_vector_size(header_map, "vars")
        else:
            size = parse_dgs_size(raw_size)
        if size <= len(header_map) and infer_dgs_vector_size(header_map, "vars") <= len(header_map):
            for index in range(size):
                value: str | None = dgs_get(parts, header_map, f"vars:{index}")
                obj.vars.append(value if value is not None else "")
        else:
            pass
        return obj

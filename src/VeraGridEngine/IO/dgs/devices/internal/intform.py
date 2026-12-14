# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty

from typing import Any, Dict, List


from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement
from VeraGridEngine.IO.dgs.devices._parsing import dgs_get, parse_dgs_size, split_dgs_line



class IntForm(DGSElement):
    """PowerFactory diagram result-format definition."""

    __slots__ = ("ID", "loc_name", "fold_id", "chr_name", "for_name", "dat_src", "gnrl_modby", "otarget",
                 "module", "subtar", "scriptname", "formName", "usercalc", "iSchemeStatus", "extLstr",
                 "gnrl_modif", "modulesym", "modulerst", "modulesymEx1", "modulerstEx1", "lstr")
    element_type = "IntForm"
    properties_list = [
        DgsProperty("ID", "a:40", "Object ID", py_name="ID"),
        DgsProperty("loc_name", "a:80", "Name", py_name="loc_name"),
        DgsProperty("fold_id", "p", "Parent", py_name="fold_id"),
        DgsProperty("chr_name", "a:40", "Description", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "Foreign name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "Data source", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "Last modifying user", py_name="gnrl_modby"),
        DgsProperty("otarget", "a:15", "Target", py_name="otarget"),
        DgsProperty("module", "a:160", "Module", py_name="module"),
        DgsProperty("subtar", "a:80", "Subtarget", py_name="subtar"),
        DgsProperty("scriptname", "a:80", "Script name", py_name="scriptname"),
        DgsProperty("formName", "a:80", "Format name", py_name="formName"),
        DgsProperty("usercalc", "a:30", "User calculation", py_name="usercalc"),
        DgsProperty("iSchemeStatus", "i", "Scheme status", py_name="iSchemeStatus"),
        DgsProperty("extLstr", "i", "External format option", py_name="extLstr"),
        DgsProperty("gnrl_modif", "i", "Modification timestamp", py_name="gnrl_modif"),
        DgsProperty("modulesym", "i", "Symmetric module flags", py_name="modulesym"),
        DgsProperty("modulerst", "i", "Result module flags", py_name="modulerst"),
        DgsProperty("modulesymEx1", "i", "Extended symmetric module flags", py_name="modulesymEx1"),
        DgsProperty("modulerstEx1", "i", "Extended result module flags", py_name="modulerstEx1"),
    ]

    def __init__(self) -> None:
        """Initialize the format definition fields.

        :return: None.
        """
        self.ID: str = ""
        self.loc_name: str = ""
        self.fold_id: str = ""
        self.chr_name: str = ""
        self.for_name: str = ""
        self.dat_src: str = ""
        self.gnrl_modby: str = ""
        self.otarget: str = ""
        self.module: str = ""
        self.subtar: str = ""
        self.scriptname: str = ""
        self.formName: str = ""
        self.usercalc: str = ""
        self.iSchemeStatus: int = 0
        self.extLstr: int = 0
        self.gnrl_modif: int = 0
        self.modulesym: int = 0
        self.modulerst: int = 0
        self.modulesymEx1: int = 0
        self.modulerstEx1: int = 0
        self.lstr: str = ""

    @classmethod
    def parse_line(cls, line: str, header_map: dict[str, int]) -> IntForm:
        """Read scalar or row-vector format text without stripping its spacing.

        :param line: Complete DGS record.
        :param header_map: Column names and indices.
        :return: Parsed format definition.
        """
        parts: List[str] = split_dgs_line(line)
        obj: IntForm = super().parse_line(line, header_map)
        scalar: str | None = dgs_get(parts, header_map, "lstr")
        if scalar is not None:
            obj.lstr = scalar
        else:
            raw_size: str | None = dgs_get(parts, header_map, "lstr:SIZEROW")
            size: int = parse_dgs_size(raw_size)
            if size <= len(header_map):
                lines: List[str] = list()
                for index in range(size):
                    value: str | None = dgs_get(parts, header_map, f"lstr:{index}")
                    lines.append(value if value is not None else "")
                obj.lstr = "\n".join(lines)
            else:
                pass
        return obj

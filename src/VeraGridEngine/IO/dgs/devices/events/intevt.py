# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty

from typing import Any, Dict, List


from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement
from VeraGridEngine.IO.dgs.devices._parsing import parse_dgs_string_vector, split_dgs_line



class IntEvt(DGSElement):
    """PowerFactory event folder and its simulation options."""

    __slots__ = ("ID", "loc_name", "fold_id", "chr_name", "for_name", "dat_src", "gnrl_modby", "iSchemeStatus",
                 "calTp", "mod_sim", "mod_shc", "mod_cnt", "iContOrder", "iOrder", "shcEvts", "gnrl_modif", "desc")
    element_type = "IntEvt"
    properties_list = [
        DgsProperty("ID", "a:40", "Object ID", py_name="ID"),
        DgsProperty("loc_name", "a:80", "Name", py_name="loc_name"),
        DgsProperty("fold_id", "p", "Parent", py_name="fold_id"),
        DgsProperty("chr_name", "a:40", "Description", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "Foreign name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "Data source", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "Last modifying user", py_name="gnrl_modby"),
        DgsProperty("iSchemeStatus", "i", "Scheme status", py_name="iSchemeStatus"),
        DgsProperty("calTp", "i", "Calculation type", py_name="calTp"),
        DgsProperty("mod_sim", "i", "Simulation mode", py_name="mod_sim"),
        DgsProperty("mod_shc", "i", "Short-circuit mode", py_name="mod_shc"),
        DgsProperty("mod_cnt", "i", "Contingency mode", py_name="mod_cnt"),
        DgsProperty("iContOrder", "i", "Contingency order", py_name="iContOrder"),
        DgsProperty("iOrder", "i", "Event order", py_name="iOrder"),
        DgsProperty("shcEvts", "i", "Short-circuit events", py_name="shcEvts"),
        DgsProperty("gnrl_modif", "i", "Modification timestamp", py_name="gnrl_modif"),
    ]

    def __init__(self) -> None:
        """Initialize event-folder fields.

        :return: None.
        """
        self.ID: str = ""
        self.loc_name: str = ""
        self.fold_id: str | None = None
        self.chr_name: str = ""
        self.for_name: str = ""
        self.dat_src: str = ""
        self.gnrl_modby: str = ""
        self.iSchemeStatus: int = 0
        self.calTp: int = 0
        self.mod_sim: int = 0
        self.mod_shc: int = 0
        self.mod_cnt: int = 0
        self.iContOrder: int = 0
        self.iOrder: int = 0
        self.shcEvts: int = 0
        self.gnrl_modif: int = 0
        self.desc: str = ""

    @classmethod
    def parse_line(cls, line: str, header_map: dict[str, int]) -> IntEvt:
        """Read the event folder and its description lines.

        :param line: Complete DGS record.
        :param header_map: Column names and indices.
        :return: Parsed event folder.
        """
        parts: List[str] = split_dgs_line(line)
        obj: IntEvt = super().parse_line(line, header_map)
        desc: str | None = parse_dgs_string_vector(parts, header_map, "desc")
        if desc is not None:
            obj.desc = desc
        else:
            pass
        return obj

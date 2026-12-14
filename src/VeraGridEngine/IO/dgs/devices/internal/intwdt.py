# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty

from typing import Any, Dict, List


from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement
from VeraGridEngine.IO.dgs.devices._parsing import dgs_get, split_dgs_line



class IntWdt(DGSElement):
    """PowerFactory window and docking settings."""

    __slots__ = ("ID", "loc_name", "fold_id", "chr_name", "for_name", "dat_src", "gnrl_modby", "wintype",
                 "iSchemeStatus", "iXPos", "iYPos", "idX", "idY", "flag", "wdepth", "show", "dockingFlags",
                 "isplit", "gnrl_modif", "f_name")
    element_type = "IntWdt"
    properties_list = [
        DgsProperty("ID", "a:40", "Object ID", py_name="ID"),
        DgsProperty("loc_name", "a:80", "Name", py_name="loc_name"),
        DgsProperty("fold_id", "p", "Parent", py_name="fold_id"),
        DgsProperty("chr_name", "a:40", "Description", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "Foreign name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "Data source", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "Last modifying user", py_name="gnrl_modby"),
        DgsProperty("wintype", "a:20", "Window type", py_name="wintype"),
        DgsProperty("iSchemeStatus", "i", "Scheme status", py_name="iSchemeStatus"),
        DgsProperty("iXPos", "i", "Horizontal position", py_name="iXPos"),
        DgsProperty("iYPos", "i", "Vertical position", py_name="iYPos"),
        DgsProperty("idX", "i", "Width", py_name="idX"),
        DgsProperty("idY", "i", "Height", py_name="idY"),
        DgsProperty("flag", "i", "Window flags", py_name="flag"),
        DgsProperty("wdepth", "i", "Window depth", py_name="wdepth"),
        DgsProperty("show", "i", "Visibility", py_name="show"),
        DgsProperty("dockingFlags", "i", "Docking flags", py_name="dockingFlags"),
        DgsProperty("isplit", "r", "Split position", py_name="isplit"),
        DgsProperty("gnrl_modif", "i", "Modification timestamp", py_name="gnrl_modif"),
        DgsProperty("f_name", "a", "Window file path", py_name="f_name"),
    ]

    def __init__(self) -> None:
        """Initialize window settings.

        :return: None.
        """
        self.ID: str = ""
        self.loc_name: str = ""
        self.fold_id: str | None = None
        self.chr_name: str = ""
        self.for_name: str = ""
        self.dat_src: str = ""
        self.gnrl_modby: str = ""
        self.wintype: str = ""
        self.iSchemeStatus: int = 0
        self.iXPos: int = 0
        self.iYPos: int = 0
        self.idX: int = 0
        self.idY: int = 0
        self.flag: int = 0
        self.wdepth: int = 0
        self.show: int = 0
        self.dockingFlags: int = 0
        self.isplit: float = 0.0
        self.gnrl_modif: int = 0
        self.f_name: str = ""

    @classmethod
    def parse_line(cls, line: str, header_map: dict[str, int]) -> IntWdt:
        """Read window settings and preserve the path's spacing.

        :param line: Complete DGS record.
        :param header_map: Column names and indices.
        :return: Parsed window settings.
        """
        parts: List[str] = split_dgs_line(line)
        obj: IntWdt = super().parse_line(line, header_map)
        path: str | None = dgs_get(parts, header_map, "f_name")
        if path is not None:
            obj.f_name = path
        else:
            pass
        return obj

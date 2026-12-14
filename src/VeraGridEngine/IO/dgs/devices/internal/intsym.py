# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty

from typing import Any, Dict, List


from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement
from VeraGridEngine.IO.dgs.devices._parsing import dgs_get, parse_dgs_float_vector, parse_dgs_string_vector, split_dgs_line



class IntSym(DGSElement):
    """PowerFactory diagram symbol with its drawing and connection geometry."""

    __slots__ = ("ID", "loc_name", "fold_id", "chr_name", "for_name", "dat_src", "gnrl_modby", "sSymNam",
                 "sClassTyp", "sVals", "iSchemeStatus", "iGrfTyp", "isNonConNode", "iShowVlA", "iFloatID",
                 "iMirror", "iInsRef", "resizeMod", "maxCons", "iCompSwt", "iCompGroup", "rBoundSzX",
                 "rBoundSzY", "gnrl_modif", "root_id", "sFileName", "sFileName90", "sFileName180",
                 "sFileName270", "sFileClos", "sFileClos90", "sFileClos180", "sFileClos270", "rX", "rY",
                 "sGeos", "raw_pfd_payload")
    element_type = "IntSym"
    properties_list = [
        DgsProperty("ID", "a:40", "Object identifier", py_name="ID"),
        DgsProperty("loc_name", "a:80", "Name", py_name="loc_name"),
        DgsProperty("fold_id", "p", "Parent", py_name="fold_id"),
        DgsProperty("chr_name", "a:40", "Description", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "Foreign name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "Data source", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "Last modifying user", py_name="gnrl_modby"),
        DgsProperty("sSymNam", "a:512", "Symbol name", py_name="sSymNam"),
        DgsProperty("sClassTyp", "a:40", "Symbol class", py_name="sClassTyp"),
        DgsProperty("sVals", "a:512", "Symbol values", py_name="sVals"),
        DgsProperty("iSchemeStatus", "i", "Scheme status", py_name="iSchemeStatus"),
        DgsProperty("iGrfTyp", "i", "Graphic type", py_name="iGrfTyp"),
        DgsProperty("isNonConNode", "i", "Non-connecting node", py_name="isNonConNode"),
        DgsProperty("iShowVlA", "i", "Value display", py_name="iShowVlA"),
        DgsProperty("iFloatID", "i", "Floating identifier option", py_name="iFloatID"),
        DgsProperty("iMirror", "i", "Mirror option", py_name="iMirror"),
        DgsProperty("iInsRef", "i", "Reference insertion option", py_name="iInsRef"),
        DgsProperty("resizeMod", "i", "Resize mode", py_name="resizeMod"),
        DgsProperty("maxCons", "i", "Maximum connections", py_name="maxCons"),
        DgsProperty("iCompSwt", "i", "Switch component option", py_name="iCompSwt"),
        DgsProperty("iCompGroup", "i", "Component group option", py_name="iCompGroup"),
        DgsProperty("rBoundSzX", "r", "Bounding width", py_name="rBoundSzX"),
        DgsProperty("rBoundSzY", "r", "Bounding height", py_name="rBoundSzY"),
        DgsProperty("gnrl_modif", "i", "Modification timestamp", py_name="gnrl_modif"),
        DgsProperty("root_id", "p", "Source root", py_name="root_id"),
        DgsProperty("sFileName", "a", "Image path", py_name="sFileName"),
        DgsProperty("sFileName90", "a", "Image path at 90 degrees", py_name="sFileName90"),
        DgsProperty("sFileName180", "a", "Image path at 180 degrees", py_name="sFileName180"),
        DgsProperty("sFileName270", "a", "Image path at 270 degrees", py_name="sFileName270"),
        DgsProperty("sFileClos", "a", "Closed-state image path", py_name="sFileClos"),
        DgsProperty("sFileClos90", "a", "Closed-state image path at 90 degrees", py_name="sFileClos90"),
        DgsProperty("sFileClos180", "a", "Closed-state image path at 180 degrees", py_name="sFileClos180"),
        DgsProperty("sFileClos270", "a", "Closed-state image path at 270 degrees", py_name="sFileClos270"),
    ]

    def __init__(self) -> None:
        """Initialize symbol data.

        :return: None.
        """
        self.ID: str = ""
        self.loc_name: str = ""
        self.fold_id: str | None = None
        self.chr_name: str = ""
        self.for_name: str = ""
        self.dat_src: str = ""
        self.gnrl_modby: str = ""
        self.sSymNam: str = ""
        self.sClassTyp: str = ""
        self.sVals: str = ""
        self.iSchemeStatus: int = 0
        self.iGrfTyp: int = 0
        self.isNonConNode: int = 0
        self.iShowVlA: int = 0
        self.iFloatID: int = 0
        self.iMirror: int = 0
        self.iInsRef: int = 0
        self.resizeMod: int = 0
        self.maxCons: int = 0
        self.iCompSwt: int = 0
        self.iCompGroup: int = 0
        self.rBoundSzX: float = 0.0
        self.rBoundSzY: float = 0.0
        self.gnrl_modif: int = 0
        self.root_id: str | None = None
        self.sFileName: str = ""
        self.sFileName90: str = ""
        self.sFileName180: str = ""
        self.sFileName270: str = ""
        self.sFileClos: str = ""
        self.sFileClos90: str = ""
        self.sFileClos180: str = ""
        self.sFileClos270: str = ""
        self.rX: List[float | None] = list()
        self.rY: List[float | None] = list()
        self.sGeos: str = ""
        self.raw_pfd_payload: bytes | None = None

    @classmethod
    def parse_line(cls, line: str, header_map: dict[str, int]) -> IntSym:
        """Read coordinates and drawing text.

        :param line: Complete DGS record.
        :param header_map: Column names and indices.
        :return: Parsed symbol.
        """
        parts: List[str] = split_dgs_line(line)
        obj: IntSym = super().parse_line(line, header_map)
        obj.rX = parse_dgs_float_vector(parts, header_map, "rX")
        obj.rY = parse_dgs_float_vector(parts, header_map, "rY")
        obj.sGeos = parse_dgs_string_vector(parts, header_map, "sGeos") or ""
        obj.sSymNam = dgs_get(parts, header_map, "sSymNam") or ""
        obj.sClassTyp = dgs_get(parts, header_map, "sClassTyp") or ""
        obj.sVals = dgs_get(parts, header_map, "sVals") or ""
        obj.sFileName = dgs_get(parts, header_map, "sFileName") or ""
        obj.sFileName90 = dgs_get(parts, header_map, "sFileName90") or ""
        obj.sFileName180 = dgs_get(parts, header_map, "sFileName180") or ""
        obj.sFileName270 = dgs_get(parts, header_map, "sFileName270") or ""
        obj.sFileClos = dgs_get(parts, header_map, "sFileClos") or ""
        obj.sFileClos90 = dgs_get(parts, header_map, "sFileClos90") or ""
        obj.sFileClos180 = dgs_get(parts, header_map, "sFileClos180") or ""
        obj.sFileClos270 = dgs_get(parts, header_map, "sFileClos270") or ""
        return obj

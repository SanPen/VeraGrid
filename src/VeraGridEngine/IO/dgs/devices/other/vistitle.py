# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty

from typing import Any, Dict, List


from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement
from VeraGridEngine.IO.dgs.devices._parsing import dgs_get, infer_dgs_vector_size, parse_dgs_float_vector, parse_dgs_size, split_dgs_line



class VisTitle(DGSElement):
    """PowerFactory graphic title, its position and title-block reference."""

    __slots__ = ("ID", "loc_name", "fold_id", "chr_name", "for_name", "dat_src", "gnrl_modby", "iSchemeStatus",
                 "FrmVis", "Depth", "iBordFont", "iFont", "iSize", "iPosInd", "Stack", "gnrl_modif", "SetTit",
                 "Position")
    element_type = "VisTitle"
    properties_list = [
        DgsProperty("ID", "a:40", "Object ID", py_name="ID"),
        DgsProperty("loc_name", "a:80", "Name", py_name="loc_name"),
        DgsProperty("fold_id", "p", "Parent", py_name="fold_id"),
        DgsProperty("chr_name", "a:40", "Description", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "Foreign name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "Data source", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "Last modifying user", py_name="gnrl_modby"),
        DgsProperty("iSchemeStatus", "i", "Scheme status", py_name="iSchemeStatus"),
        DgsProperty("FrmVis", "i", "Frame visibility", py_name="FrmVis"),
        DgsProperty("Depth", "i", "Depth", py_name="Depth"),
        DgsProperty("iBordFont", "i", "Border font", py_name="iBordFont"),
        DgsProperty("iFont", "i", "Font", py_name="iFont"),
        DgsProperty("iSize", "i", "Font size", py_name="iSize"),
        DgsProperty("iPosInd", "i", "Position option", py_name="iPosInd"),
        DgsProperty("Stack", "r", "Stack position", py_name="Stack"),
        DgsProperty("gnrl_modif", "i", "Modification timestamp", py_name="gnrl_modif"),
        DgsProperty("SetTit", "p", "Title settings", py_name="SetTit"),
    ]

    def __init__(self) -> None:
        """Initialize title appearance, position and reference.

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
        self.FrmVis: int = 0
        self.Depth: int = 0
        self.iBordFont: int = 0
        self.iFont: int = 0
        self.iSize: int = 0
        self.iPosInd: int = 0
        self.Stack: float = 0.0
        self.gnrl_modif: int = 0
        self.SetTit: str | None = None
        self.Position: List[float | None] = list()

    @classmethod
    def parse_line(cls, line: str, header_map: dict[str, int]) -> VisTitle:
        """Read fixed-position coordinates without losing missing slots.

        :param line: Complete DGS record.
        :param header_map: Column names and indices.
        :return: Parsed graphic title.
        """
        parts: List[str] = split_dgs_line(line)
        obj: VisTitle = super().parse_line(line, header_map)
        count: int = infer_dgs_vector_size(header_map, "Position")
        raw_size: str | None = dgs_get(parts, header_map, "Position:SIZEROW")
        if raw_size is not None and raw_size.strip() not in {"", "*"}:
            count = max(count, parse_dgs_size(raw_size))
        else:
            pass
        if count <= 4:
            obj.Position = parse_dgs_float_vector(parts, header_map, "Position")
        else:
            pass
        return obj

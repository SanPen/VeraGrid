# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty

from typing import Any, Dict, List


from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement
from VeraGridEngine.IO.dgs.devices._parsing import dgs_get, infer_dgs_vector_size, parse_dgs_float_vector, parse_dgs_size, split_dgs_line



class VisButton(DGSElement):
    """PowerFactory diagram button, including its action and target."""

    __slots__ = ("ID", "loc_name", "fold_id", "chr_name", "for_name", "dat_src", "gnrl_modby", "Variable",
                 "aleg", "caption", "iSchemeStatus", "FrmVis", "Depth", "iBordFont", "ishort", "ileg",
                 "show_cap", "action", "Font", "color", "inv", "iedit", "temp", "iFreeze", "iExecMode",
                 "Stack", "gnrl_modif", "pObj", "pCmd", "Position", "raw_pfd_payload")
    element_type = "VisButton"
    properties_list = [
        DgsProperty("ID", "a:40", "Object identifier", py_name="ID"),
        DgsProperty("loc_name", "a:80", "Name", py_name="loc_name"),
        DgsProperty("fold_id", "p", "Parent", py_name="fold_id"),
        DgsProperty("chr_name", "a:40", "Description", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "Foreign name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "Data source", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "Last modifying user", py_name="gnrl_modby"),
        DgsProperty("Variable", "a:512", "Variable", py_name="Variable"),
        DgsProperty("aleg", "a:512", "Legend", py_name="aleg"),
        DgsProperty("caption", "a:80", "Caption", py_name="caption"),
        DgsProperty("iSchemeStatus", "i", "Scheme status", py_name="iSchemeStatus"),
        DgsProperty("FrmVis", "i", "Frame visibility", py_name="FrmVis"),
        DgsProperty("Depth", "i", "Depth", py_name="Depth"),
        DgsProperty("iBordFont", "i", "Border font", py_name="iBordFont"),
        DgsProperty("ishort", "i", "Short display", py_name="ishort"),
        DgsProperty("ileg", "i", "Legend display", py_name="ileg"),
        DgsProperty("show_cap", "i", "Caption display", py_name="show_cap"),
        DgsProperty("action", "i", "Button action", py_name="action"),
        DgsProperty("Font", "i", "Font", py_name="Font"),
        DgsProperty("color", "i", "Colour", py_name="color"),
        DgsProperty("inv", "i", "Invert display", py_name="inv"),
        DgsProperty("iedit", "i", "Editing option", py_name="iedit"),
        DgsProperty("temp", "i", "Temporary flag", py_name="temp"),
        DgsProperty("iFreeze", "i", "Freeze option", py_name="iFreeze"),
        DgsProperty("iExecMode", "i", "Execution mode", py_name="iExecMode"),
        DgsProperty("Stack", "r", "Stack position", py_name="Stack"),
        DgsProperty("gnrl_modif", "i", "Modification timestamp", py_name="gnrl_modif"),
        DgsProperty("pObj", "p", "Target object", py_name="pObj"),
        DgsProperty("pCmd", "p", "Command", py_name="pCmd"),
    ]

    def __init__(self) -> None:
        """Initialize button data.

        :return: None.
        """
        self.ID: str = ""
        self.loc_name: str = ""
        self.fold_id: str | None = None
        self.chr_name: str = ""
        self.for_name: str = ""
        self.dat_src: str = ""
        self.gnrl_modby: str = ""
        self.Variable: str = ""
        self.aleg: str = ""
        self.caption: str = ""
        self.iSchemeStatus: int = 0
        self.FrmVis: int = 0
        self.Depth: int = 0
        self.iBordFont: int = 0
        self.ishort: int = 0
        self.ileg: int = 0
        self.show_cap: int = 0
        self.action: int = 0
        self.Font: int = 0
        self.color: int = 0
        self.inv: int = 0
        self.iedit: int = 0
        self.temp: int = 0
        self.iFreeze: int = 0
        self.iExecMode: int = 0
        self.Stack: float = 0.0
        self.gnrl_modif: int = 0
        self.pObj: str | None = None
        self.pCmd: str | None = None
        self.Position: List[float | None] = list()
        self.raw_pfd_payload: bytes | None = None

    @classmethod
    def parse_line(cls, line: str, header_map: dict[str, int]) -> VisButton:
        """Read button data and up to four position coordinates.

        :param line: Complete DGS record.
        :param header_map: Column names and indices.
        :return: Parsed button.
        """
        parts: List[str] = split_dgs_line(line)
        obj: VisButton = super().parse_line(line, header_map)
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

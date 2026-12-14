# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty

from typing import Any, Dict, List


from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement
from VeraGridEngine.IO.dgs.devices._parsing import dgs_get, infer_dgs_vector_size, parse_dgs_float_vector, parse_dgs_size, split_dgs_line



class VisLegend(DGSElement):
    """PowerFactory diagram legend, position and formatting references."""

    __slots__ = ('ID', 'loc_name', 'fold_id', 'chr_name', 'for_name', 'dat_src', 'gnrl_modby', 'iSchemeStatus', 'FrmVis', 'Depth', 'iBordFont', 'Font', 'show_var', 'show_unit', 'show_name', 'adapt', 'sh_cmd', 'show_sh', 'iPosInd', 'iopt_res', 'iopt_label', 'Stack', 'gnrl_modif', 'root_id', 'IntFormsel', 'FormHead', "Position", "raw_pfd_payload")
    element_type = "VisLegend"
    properties_list = [
        DgsProperty("ID", "a:40", "ID", py_name="ID"),
        DgsProperty("loc_name", "a:80", "loc_name", py_name="loc_name"),
        DgsProperty("fold_id", "p", "fold_id", py_name="fold_id"),
        DgsProperty("chr_name", "a:40", "chr_name", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "for_name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "dat_src", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "gnrl_modby", py_name="gnrl_modby"),
        DgsProperty("iSchemeStatus", "i", "iSchemeStatus", py_name="iSchemeStatus"),
        DgsProperty("FrmVis", "i", "FrmVis", py_name="FrmVis"),
        DgsProperty("Depth", "i", "Depth", py_name="Depth"),
        DgsProperty("iBordFont", "i", "iBordFont", py_name="iBordFont"),
        DgsProperty("Font", "i", "Font", py_name="Font"),
        DgsProperty("show_var", "i", "show_var", py_name="show_var"),
        DgsProperty("show_unit", "i", "show_unit", py_name="show_unit"),
        DgsProperty("show_name", "i", "show_name", py_name="show_name"),
        DgsProperty("adapt", "i", "adapt", py_name="adapt"),
        DgsProperty("sh_cmd", "i", "sh_cmd", py_name="sh_cmd"),
        DgsProperty("show_sh", "i", "show_sh", py_name="show_sh"),
        DgsProperty("iPosInd", "i", "iPosInd", py_name="iPosInd"),
        DgsProperty("iopt_res", "i", "iopt_res", py_name="iopt_res"),
        DgsProperty("iopt_label", "i", "iopt_label", py_name="iopt_label"),
        DgsProperty("Stack", "r", "Stack", py_name="Stack"),
        DgsProperty("gnrl_modif", "i", "gnrl_modif", py_name="gnrl_modif"),
        DgsProperty("root_id", "p", "root_id", py_name="root_id"),
        DgsProperty("IntFormsel", "p", "IntFormsel", py_name="IntFormsel"),
        DgsProperty("FormHead", "p", "FormHead", py_name="FormHead"),
    ]

    def __init__(self) -> None:
        """Initialize legend fields.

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
        self.Font: int = 0
        self.show_var: int = 0
        self.show_unit: int = 0
        self.show_name: int = 0
        self.adapt: int = 0
        self.sh_cmd: int = 0
        self.show_sh: int = 0
        self.iPosInd: int = 0
        self.iopt_res: int = 0
        self.iopt_label: int = 0
        self.Stack: float = 0.0
        self.gnrl_modif: int = 0
        self.root_id: str | None = None
        self.IntFormsel: str | None = None
        self.FormHead: str | None = None
        self.Position: List[float | None] = list()
        self.raw_pfd_payload: bytes | None = None

    @classmethod
    def parse_line(cls, line: str, header_map: dict[str, int]) -> VisLegend:
        """Read legend data and up to four position coordinates.

        :param line: Complete DGS record.
        :param header_map: Column names and indices.
        :return: Parsed legend.
        """
        parts: List[str] = split_dgs_line(line)
        obj: VisLegend = super().parse_line(line, header_map)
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

# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty

from typing import Any, Dict, List


from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement
from VeraGridEngine.IO.dgs.devices._parsing import dgs_get, parse_dgs_bounded_float_vector, split_dgs_line



class VisValue(DGSElement):
    """PowerFactory VisValue plot display."""

    __slots__ = ('ID', 'fold_id', 'loc_name', 'chr_name', 'for_name', 'dat_src', 'gnrl_modby', 'iSchemeStatus', 'FrmVis', 'Depth', 'iBordFont', 'snapToCurve', 'showMarker', 'colour', 'markerType', 'showTolerance', 'toleranceFillStyle', 'drawLabel', 'horizontalAlignment', 'crv', 'idelsim', 'inr', 'tpe', 'Stack', 'xval', 'yval', 'xval2', 'yval2', 'markerSize', 'tolerance', 'off_x', 'off_y', 'gnrl_modif', 'top_txt', 'bot_txt', 'root_id', 'refObj', "Position", "raw_pfd_payload")
    element_type = "VisValue"
    pfd_field_kinds = [('loc_name', 200), ('chr_name', 200), ('for_name', 200), ('dat_src', 200), ('gnrl_modby', 200), ('iSchemeStatus', 101), ('FrmVis', 101), ('Depth', 101), ('iBordFont', 101), ('snapToCurve', 101), ('showMarker', 101), ('colour', 101), ('markerType', 101), ('showTolerance', 101), ('toleranceFillStyle', 101), ('drawLabel', 101), ('horizontalAlignment', 101), ('crv', 101), ('idelsim', 101), ('inr', 101), ('type', 101), ('Stack', 102), ('Position', 202), ('xval', 103), ('yval', 103), ('xval2', 103), ('yval2', 103), ('markerSize', 103), ('tolerance', 103), ('off_x', 103), ('off_y', 103), ('gnrl_modif', 104), ('top_txt', 302), ('bot_txt', 302), ('root_id', 400), ('fold_id', 400), ('refObj', 400), ('charact', 500), ('Utils', 500)]
    properties_list = [
        DgsProperty("ID", "a:40", "ID", py_name="ID"),
        DgsProperty("fold_id", "p", "fold_id", py_name="fold_id"),
        DgsProperty("loc_name", "a:80", "loc_name", py_name="loc_name"),
        DgsProperty("chr_name", "a:40", "chr_name", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "for_name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "dat_src", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "gnrl_modby", py_name="gnrl_modby"),
        DgsProperty("iSchemeStatus", "i", "iSchemeStatus", py_name="iSchemeStatus"),
        DgsProperty("FrmVis", "i", "FrmVis", py_name="FrmVis"),
        DgsProperty("Depth", "i", "Depth", py_name="Depth"),
        DgsProperty("iBordFont", "i", "iBordFont", py_name="iBordFont"),
        DgsProperty("snapToCurve", "i", "snapToCurve", py_name="snapToCurve"),
        DgsProperty("showMarker", "i", "showMarker", py_name="showMarker"),
        DgsProperty("colour", "i", "colour", py_name="colour"),
        DgsProperty("markerType", "i", "markerType", py_name="markerType"),
        DgsProperty("showTolerance", "i", "showTolerance", py_name="showTolerance"),
        DgsProperty("toleranceFillStyle", "i", "toleranceFillStyle", py_name="toleranceFillStyle"),
        DgsProperty("drawLabel", "i", "drawLabel", py_name="drawLabel"),
        DgsProperty("horizontalAlignment", "i", "horizontalAlignment", py_name="horizontalAlignment"),
        DgsProperty("crv", "i", "crv", py_name="crv"),
        DgsProperty("idelsim", "i", "idelsim", py_name="idelsim"),
        DgsProperty("inr", "i", "inr", py_name="inr"),
        DgsProperty("type", "i", "type", py_name="tpe"),
        DgsProperty("Stack", "r", "Stack", py_name="Stack"),
        DgsProperty("xval", "r", "xval", py_name="xval"),
        DgsProperty("yval", "r", "yval", py_name="yval"),
        DgsProperty("xval2", "r", "xval2", py_name="xval2"),
        DgsProperty("yval2", "r", "yval2", py_name="yval2"),
        DgsProperty("markerSize", "r", "markerSize", py_name="markerSize"),
        DgsProperty("tolerance", "r", "tolerance", py_name="tolerance"),
        DgsProperty("off_x", "r", "off_x", py_name="off_x"),
        DgsProperty("off_y", "r", "off_y", py_name="off_y"),
        DgsProperty("gnrl_modif", "i", "gnrl_modif", py_name="gnrl_modif"),
        DgsProperty("top_txt", "a:2048", "top_txt", py_name="top_txt"),
        DgsProperty("bot_txt", "a:2048", "bot_txt", py_name="bot_txt"),
        DgsProperty("root_id", "p", "root_id", py_name="root_id"),
        DgsProperty("refObj", "p", "refObj", py_name="refObj"),
    ]

    def __init__(self) -> None:
        """Initialize plot display settings.

        :return: None.
        """
        self.ID: str = ""
        self.fold_id: str | None = None
        self.loc_name: str = ""
        self.chr_name: str = ""
        self.for_name: str = ""
        self.dat_src: str = ""
        self.gnrl_modby: str = ""
        self.iSchemeStatus: int = 0
        self.FrmVis: int = 0
        self.Depth: int = 0
        self.iBordFont: int = 0
        self.snapToCurve: int = 0
        self.showMarker: int = 0
        self.colour: int = 0
        self.markerType: int = 0
        self.showTolerance: int = 0
        self.toleranceFillStyle: int = 0
        self.drawLabel: int = 0
        self.horizontalAlignment: int = 0
        self.crv: int = 0
        self.idelsim: int = 0
        self.inr: int = 0
        self.tpe: int = 0
        self.Stack: float = 0.0
        self.xval: float = 0.0
        self.yval: float = 0.0
        self.xval2: float = 0.0
        self.yval2: float = 0.0
        self.markerSize: float = 0.0
        self.tolerance: float = 0.0
        self.off_x: float = 0.0
        self.off_y: float = 0.0
        self.gnrl_modif: int = 0
        self.top_txt: str = ""
        self.bot_txt: str = ""
        self.root_id: str | None = None
        self.refObj: str | None = None
        self.Position: List[float | None] = list()
        self.raw_pfd_payload: bytes | None = None

    @classmethod
    def parse_line(cls, line: str, header_map: dict[str, int]) -> VisValue:
        """Read geometry and source text.

        :param line: Complete DGS record.
        :param header_map: Column names and indices.
        :return: Parsed plot display.
        """
        parts: List[str] = split_dgs_line(line)
        obj: VisValue = super().parse_line(line, header_map)
        obj.Position = parse_dgs_bounded_float_vector(parts, header_map, "Position", 4)
        raw_top_txt: str | None = dgs_get(parts, header_map, "top_txt")
        if raw_top_txt is not None and raw_top_txt != "*":
            obj.top_txt = raw_top_txt
        else:
            pass
        raw_bot_txt: str | None = dgs_get(parts, header_map, "bot_txt")
        if raw_bot_txt is not None and raw_bot_txt != "*":
            obj.bot_txt = raw_bot_txt
        else:
            pass
        return obj

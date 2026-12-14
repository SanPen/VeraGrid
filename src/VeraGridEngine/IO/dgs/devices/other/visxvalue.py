# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty

from typing import Any, Dict, List


from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement
from VeraGridEngine.IO.dgs.devices._parsing import dgs_get, parse_dgs_bounded_float_vector, split_dgs_line



class VisXvalue(DGSElement):
    """PowerFactory VisXvalue plot display."""

    __slots__ = ('ID', 'fold_id', 'loc_name', 'chr_name', 'for_name', 'dat_src', 'gnrl_modby', 'cConst', 'iSchemeStatus', 'FrmVis', 'Depth', 'iBordFont', 'crv', 'width', 'style', 'color', 'show', 'visible', 'showTolerance', 'toleranceFillStyle', 'cursorIndex', 'harmonicCurveIndex', 'idelsim', 'xis', 'itype', 'imeas', 'label', 'iopt_lab', 'drawVertically', 'isDampRatLine', 'showRmsValue', 'Stack', 'xval', 'tolerance', 'xoff', 'gnrl_modif', 'lab_text', 'root_id', "Position", "raw_pfd_payload")
    element_type = "VisXvalue"
    pfd_field_kinds = [('loc_name', 200), ('chr_name', 200), ('for_name', 200), ('dat_src', 200), ('gnrl_modby', 200), ('cConst', 200), ('iSchemeStatus', 101), ('FrmVis', 101), ('Depth', 101), ('iBordFont', 101), ('crv', 101), ('width', 101), ('style', 101), ('color', 101), ('show', 101), ('visible', 101), ('showTolerance', 101), ('toleranceFillStyle', 101), ('cursorIndex', 101), ('harmonicCurveIndex', 101), ('idelsim', 101), ('xis', 101), ('itype', 101), ('imeas', 101), ('label', 101), ('iopt_lab', 101), ('drawVertically', 101), ('isDampRatLine', 101), ('showRmsValue', 101), ('Stack', 102), ('Position', 202), ('xval', 103), ('tolerance', 103), ('xoff', 103), ('gnrl_modif', 104), ('lab_text', 302), ('root_id', 400), ('fold_id', 400), ('charact', 500), ('Utils', 500)]
    properties_list = [
        DgsProperty("ID", "a:40", "ID", py_name="ID"),
        DgsProperty("fold_id", "p", "fold_id", py_name="fold_id"),
        DgsProperty("loc_name", "a:80", "loc_name", py_name="loc_name"),
        DgsProperty("chr_name", "a:40", "chr_name", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "for_name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "dat_src", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "gnrl_modby", py_name="gnrl_modby"),
        DgsProperty("cConst", "a:6", "cConst", py_name="cConst"),
        DgsProperty("iSchemeStatus", "i", "iSchemeStatus", py_name="iSchemeStatus"),
        DgsProperty("FrmVis", "i", "FrmVis", py_name="FrmVis"),
        DgsProperty("Depth", "i", "Depth", py_name="Depth"),
        DgsProperty("iBordFont", "i", "iBordFont", py_name="iBordFont"),
        DgsProperty("crv", "i", "crv", py_name="crv"),
        DgsProperty("width", "i", "width", py_name="width"),
        DgsProperty("style", "i", "style", py_name="style"),
        DgsProperty("color", "i", "color", py_name="color"),
        DgsProperty("show", "i", "show", py_name="show"),
        DgsProperty("visible", "i", "visible", py_name="visible"),
        DgsProperty("showTolerance", "i", "showTolerance", py_name="showTolerance"),
        DgsProperty("toleranceFillStyle", "i", "toleranceFillStyle", py_name="toleranceFillStyle"),
        DgsProperty("cursorIndex", "i", "cursorIndex", py_name="cursorIndex"),
        DgsProperty("harmonicCurveIndex", "i", "harmonicCurveIndex", py_name="harmonicCurveIndex"),
        DgsProperty("idelsim", "i", "idelsim", py_name="idelsim"),
        DgsProperty("xis", "i", "xis", py_name="xis"),
        DgsProperty("itype", "i", "itype", py_name="itype"),
        DgsProperty("imeas", "i", "imeas", py_name="imeas"),
        DgsProperty("label", "i", "label", py_name="label"),
        DgsProperty("iopt_lab", "i", "iopt_lab", py_name="iopt_lab"),
        DgsProperty("drawVertically", "i", "drawVertically", py_name="drawVertically"),
        DgsProperty("isDampRatLine", "i", "isDampRatLine", py_name="isDampRatLine"),
        DgsProperty("showRmsValue", "i", "showRmsValue", py_name="showRmsValue"),
        DgsProperty("Stack", "r", "Stack", py_name="Stack"),
        DgsProperty("xval", "r", "xval", py_name="xval"),
        DgsProperty("tolerance", "r", "tolerance", py_name="tolerance"),
        DgsProperty("xoff", "r", "xoff", py_name="xoff"),
        DgsProperty("gnrl_modif", "i", "gnrl_modif", py_name="gnrl_modif"),
        DgsProperty("lab_text", "a:2048", "lab_text", py_name="lab_text"),
        DgsProperty("root_id", "p", "root_id", py_name="root_id"),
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
        self.cConst: str = ""
        self.iSchemeStatus: int = 0
        self.FrmVis: int = 0
        self.Depth: int = 0
        self.iBordFont: int = 0
        self.crv: int = 0
        self.width: int = 0
        self.style: int = 0
        self.color: int = 0
        self.show: int = 0
        self.visible: int = 0
        self.showTolerance: int = 0
        self.toleranceFillStyle: int = 0
        self.cursorIndex: int = 0
        self.harmonicCurveIndex: int = 0
        self.idelsim: int = 0
        self.xis: int = 0
        self.itype: int = 0
        self.imeas: int = 0
        self.label: int = 0
        self.iopt_lab: int = 0
        self.drawVertically: int = 0
        self.isDampRatLine: int = 0
        self.showRmsValue: int = 0
        self.Stack: float = 0.0
        self.xval: float = 0.0
        self.tolerance: float = 0.0
        self.xoff: float = 0.0
        self.gnrl_modif: int = 0
        self.lab_text: str = ""
        self.root_id: str | None = None
        self.Position: List[float | None] = list()
        self.raw_pfd_payload: bytes | None = None

    @classmethod
    def parse_line(cls, line: str, header_map: dict[str, int]) -> VisXvalue:
        """Read geometry and source text.

        :param line: Complete DGS record.
        :param header_map: Column names and indices.
        :return: Parsed plot display.
        """
        parts: List[str] = split_dgs_line(line)
        obj: VisXvalue = super().parse_line(line, header_map)
        obj.Position = parse_dgs_bounded_float_vector(parts, header_map, "Position", 4)
        raw_lab_text: str | None = dgs_get(parts, header_map, "lab_text")
        if raw_lab_text is not None and raw_lab_text != "*":
            obj.lab_text = raw_lab_text
        else:
            pass
        return obj

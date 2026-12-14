# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty

from typing import Any, Dict, List


from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement
from VeraGridEngine.IO.dgs.devices._parsing import parse_dgs_bounded_float_vector, parse_dgs_reference_vector, parse_dgs_string_vector, split_dgs_line



class VisPlot2(DGSElement):
    """PowerFactory two-axis plot and curve selections."""

    __slots__ = ('ID', 'fold_id', 'loc_name', 'chr_name', 'for_name', 'dat_src', 'gnrl_modby', 'aleg', 'iopt_nom', 'usedfor', 'xgrid_item', 'iSchemeStatus', 'outserv', 'FrmVis', 'Depth', 'iBordFont', 'AutoCol', 'AutoStl', 'AutoWdt', 'x_fit', 'y_fit', 'y2_fit', 'x_map', 'y_map', 'use_x', 'use_y', 'use_y2', 'iopt_tim', 'auto_xscl', 'auto_yscl', 'isteps', 'shw_arr', 'ishort', 'ileg', 'chart', 'shw_leg', 'iopt_y2', 'show_title', 'xgrid', 'xgrid_count', 'Stack', 'x_min', 'x_max', 'y_min', 'y2_min', 'y_max', 'y2_max', 'y_off', 'y2_off', 'x_trg', 'dDistAScale', 'last', 'drel', 'gnrl_modif', 'root_id', 'typ_id', 'pObjx', 'Position', 'Color', 'Style', 'Width', 'dIsNom', 'dValNom', 'cIdx', 'iPlot', 'Variable', 'Variablex', 'userdesc', 'descx', 'ResFile', 'pObjs', 'raw_pfd_payload',)
    element_type = "VisPlot2"
    properties_list = [
        DgsProperty("ID", "a:40", "ID", py_name="ID"),
        DgsProperty("fold_id", "p", "fold_id", py_name="fold_id"),
        DgsProperty("loc_name", "a:80", "loc_name", py_name="loc_name"),
        DgsProperty("chr_name", "a:40", "chr_name", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "for_name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "dat_src", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "gnrl_modby", py_name="gnrl_modby"),
        DgsProperty("aleg", "a:512", "aleg", py_name="aleg"),
        DgsProperty("iopt_nom", "a:8", "iopt_nom", py_name="iopt_nom"),
        DgsProperty("usedfor", "a:6", "usedfor", py_name="usedfor"),
        DgsProperty("xgrid_item", "a:4", "xgrid_item", py_name="xgrid_item"),
        DgsProperty("iSchemeStatus", "i", "iSchemeStatus", py_name="iSchemeStatus"),
        DgsProperty("outserv", "i", "outserv", py_name="outserv"),
        DgsProperty("FrmVis", "i", "FrmVis", py_name="FrmVis"),
        DgsProperty("Depth", "i", "Depth", py_name="Depth"),
        DgsProperty("iBordFont", "i", "iBordFont", py_name="iBordFont"),
        DgsProperty("AutoCol", "i", "AutoCol", py_name="AutoCol"),
        DgsProperty("AutoStl", "i", "AutoStl", py_name="AutoStl"),
        DgsProperty("AutoWdt", "i", "AutoWdt", py_name="AutoWdt"),
        DgsProperty("x_fit", "i", "x_fit", py_name="x_fit"),
        DgsProperty("y_fit", "i", "y_fit", py_name="y_fit"),
        DgsProperty("y2_fit", "i", "y2_fit", py_name="y2_fit"),
        DgsProperty("x_map", "i", "x_map", py_name="x_map"),
        DgsProperty("y_map", "i", "y_map", py_name="y_map"),
        DgsProperty("use_x", "i", "use_x", py_name="use_x"),
        DgsProperty("use_y", "i", "use_y", py_name="use_y"),
        DgsProperty("use_y2", "i", "use_y2", py_name="use_y2"),
        DgsProperty("iopt_tim", "i", "iopt_tim", py_name="iopt_tim"),
        DgsProperty("auto_xscl", "i", "auto_xscl", py_name="auto_xscl"),
        DgsProperty("auto_yscl", "i", "auto_yscl", py_name="auto_yscl"),
        DgsProperty("isteps", "i", "isteps", py_name="isteps"),
        DgsProperty("shw_arr", "i", "shw_arr", py_name="shw_arr"),
        DgsProperty("ishort", "i", "ishort", py_name="ishort"),
        DgsProperty("ileg", "i", "ileg", py_name="ileg"),
        DgsProperty("chart", "i", "chart", py_name="chart"),
        DgsProperty("shw_leg", "i", "shw_leg", py_name="shw_leg"),
        DgsProperty("iopt_y2", "i", "iopt_y2", py_name="iopt_y2"),
        DgsProperty("show_title", "i", "show_title", py_name="show_title"),
        DgsProperty("xgrid", "i", "xgrid", py_name="xgrid"),
        DgsProperty("xgrid_count", "i", "xgrid_count", py_name="xgrid_count"),
        DgsProperty("Stack", "r", "Stack", py_name="Stack"),
        DgsProperty("x_min", "r", "x_min", py_name="x_min"),
        DgsProperty("x_max", "r", "x_max", py_name="x_max"),
        DgsProperty("y_min", "r", "y_min", py_name="y_min"),
        DgsProperty("y2_min", "r", "y2_min", py_name="y2_min"),
        DgsProperty("y_max", "r", "y_max", py_name="y_max"),
        DgsProperty("y2_max", "r", "y2_max", py_name="y2_max"),
        DgsProperty("y_off", "r", "y_off", py_name="y_off"),
        DgsProperty("y2_off", "r", "y2_off", py_name="y2_off"),
        DgsProperty("x_trg", "r", "x_trg", py_name="x_trg"),
        DgsProperty("dDistAScale", "r", "dDistAScale", py_name="dDistAScale"),
        DgsProperty("last", "r", "last", py_name="last"),
        DgsProperty("drel", "r", "drel", py_name="drel"),
        DgsProperty("gnrl_modif", "i", "gnrl_modif", py_name="gnrl_modif"),
        DgsProperty("root_id", "p", "root_id", py_name="root_id"),
        DgsProperty("typ_id", "p", "typ_id", py_name="typ_id"),
        DgsProperty("pObjx", "p", "pObjx", py_name="pObjx"),
    ]

    def __init__(self) -> None:
        """Initialize plot settings.

        :return: None.
        """
        self.ID: str = ""
        self.fold_id: str | None = None
        self.loc_name: str = ""
        self.chr_name: str = ""
        self.for_name: str = ""
        self.dat_src: str = ""
        self.gnrl_modby: str = ""
        self.aleg: str = ""
        self.iopt_nom: str = ""
        self.usedfor: str = ""
        self.xgrid_item: str = ""
        self.iSchemeStatus: int = 0
        self.outserv: int = 0
        self.FrmVis: int = 0
        self.Depth: int = 0
        self.iBordFont: int = 0
        self.AutoCol: int = 0
        self.AutoStl: int = 0
        self.AutoWdt: int = 0
        self.x_fit: int = 0
        self.y_fit: int = 0
        self.y2_fit: int = 0
        self.x_map: int = 0
        self.y_map: int = 0
        self.use_x: int = 0
        self.use_y: int = 0
        self.use_y2: int = 0
        self.iopt_tim: int = 0
        self.auto_xscl: int = 0
        self.auto_yscl: int = 0
        self.isteps: int = 0
        self.shw_arr: int = 0
        self.ishort: int = 0
        self.ileg: int = 0
        self.chart: int = 0
        self.shw_leg: int = 0
        self.iopt_y2: int = 0
        self.show_title: int = 0
        self.xgrid: int = 0
        self.xgrid_count: int = 0
        self.Stack: float = 0.0
        self.x_min: float = 0.0
        self.x_max: float = 0.0
        self.y_min: float = 0.0
        self.y2_min: float = 0.0
        self.y_max: float = 0.0
        self.y2_max: float = 0.0
        self.y_off: float = 0.0
        self.y2_off: float = 0.0
        self.x_trg: float = 0.0
        self.dDistAScale: float = 0.0
        self.last: float = 0.0
        self.drel: float = 0.0
        self.gnrl_modif: int = 0
        self.root_id: str | None = None
        self.typ_id: str | None = None
        self.pObjx: str | None = None
        self.Position: List[float | None] = list()
        self.Color: List[float | None] = list()
        self.Style: List[float | None] = list()
        self.Width: List[float | None] = list()
        self.dIsNom: List[float | None] = list()
        self.dValNom: List[float | None] = list()
        self.cIdx: List[float | None] = list()
        self.iPlot: List[float | None] = list()
        self.Variable: str = ""
        self.Variablex: str = ""
        self.userdesc: str = ""
        self.descx: str = ""
        self.ResFile: List[str | None] = list()
        self.pObjs: List[str | None] = list()
        self.raw_pfd_payload: bytes | None = None

    @classmethod
    def parse_line(cls, line: str, header_map: dict[str, int]) -> VisPlot2:
        """Read plot geometry, curves and references.

        :param line: Complete DGS record.
        :param header_map: Column names and indices.
        :return: Parsed plot.
        """
        parts: List[str] = split_dgs_line(line)
        obj: VisPlot2 = super().parse_line(line, header_map)
        obj.Position = parse_dgs_bounded_float_vector(parts, header_map, "Position", 4)
        obj.Color = parse_dgs_bounded_float_vector(parts, header_map, "Color", len(header_map))
        obj.Style = parse_dgs_bounded_float_vector(parts, header_map, "Style", len(header_map))
        obj.Width = parse_dgs_bounded_float_vector(parts, header_map, "Width", len(header_map))
        obj.dIsNom = parse_dgs_bounded_float_vector(parts, header_map, "dIsNom", len(header_map))
        obj.dValNom = parse_dgs_bounded_float_vector(parts, header_map, "dValNom", len(header_map))
        obj.cIdx = parse_dgs_bounded_float_vector(parts, header_map, "cIdx", len(header_map))
        obj.iPlot = parse_dgs_bounded_float_vector(parts, header_map, "iPlot", len(header_map))
        Variable_text: str | None = parse_dgs_string_vector(parts, header_map, "Variable")
        if Variable_text is not None:
            obj.Variable = Variable_text
        else:
            pass
        Variablex_text: str | None = parse_dgs_string_vector(parts, header_map, "Variablex")
        if Variablex_text is not None:
            obj.Variablex = Variablex_text
        else:
            pass
        userdesc_text: str | None = parse_dgs_string_vector(parts, header_map, "userdesc")
        if userdesc_text is not None:
            obj.userdesc = userdesc_text
        else:
            pass
        descx_text: str | None = parse_dgs_string_vector(parts, header_map, "descx")
        if descx_text is not None:
            obj.descx = descx_text
        else:
            pass
        obj.ResFile = parse_dgs_reference_vector(parts, header_map, "ResFile")
        obj.pObjs = parse_dgs_reference_vector(parts, header_map, "pObjs")
        return obj

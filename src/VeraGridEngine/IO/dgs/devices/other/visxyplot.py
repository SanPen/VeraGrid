# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty

from typing import Any, Dict, List


from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement
from VeraGridEngine.IO.dgs.devices._parsing import parse_dgs_bounded_float_vector, parse_dgs_reference_vector, parse_dgs_string_vector, split_dgs_line



class VisXyplot(DGSElement):
    """PowerFactory VisXyplot plot and its curve references."""

    __slots__ = ('ID', 'loc_name', 'chr_name', 'for_name', 'dat_src', 'gnrl_modby', 'aleg', 'iopt_nom', 'usedfor', 'iSchemeStatus', 'outserv', 'FrmVis', 'Depth', 'iBordFont', 'auto_x', 'auto_y', 'use_loc', 'iVector', 'iArrow', 'iObjx', 'iAll', 'ishort', 'shw_leg', 'shw_arr', 'ileg', 'x_fit', 'y_fit', 'x_map', 'y_map', 'AutoCol', 'AutoStl', 'AutoWdt', 'Stack', 'tmin', 'tmax', 'gnrl_modif', 'fold_id', 'root_id', 'typ_id', 'p_Scale', 'Position', 'x_min', 'x_max', 'y_min', 'y_max', 'vColor', 'vStyle', 'vWidth', 'cIdx', 'x_off', 'y_off', 'dIsNom', 'dValNom', 'dIsNomX', 'dValNomX', 'unit', 'xVar', 'yVar', 'userdy', 'userdx', 'pxObj', 'pyObj', 'ResFile')
    element_type = "VisXyplot"
    properties_list = [
        DgsProperty("ID", "a:40", "ID", py_name="ID"),
        DgsProperty("loc_name", "a:80", "loc_name", py_name="loc_name"),
        DgsProperty("chr_name", "a:40", "chr_name", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "for_name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "dat_src", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "gnrl_modby", py_name="gnrl_modby"),
        DgsProperty("aleg", "a:512", "aleg", py_name="aleg"),
        DgsProperty("iopt_nom", "a:8", "iopt_nom", py_name="iopt_nom"),
        DgsProperty("usedfor", "a:6", "usedfor", py_name="usedfor"),
        DgsProperty("iSchemeStatus", "i", "iSchemeStatus", py_name="iSchemeStatus"),
        DgsProperty("outserv", "i", "outserv", py_name="outserv"),
        DgsProperty("FrmVis", "i", "FrmVis", py_name="FrmVis"),
        DgsProperty("Depth", "i", "Depth", py_name="Depth"),
        DgsProperty("iBordFont", "i", "iBordFont", py_name="iBordFont"),
        DgsProperty("auto_x", "i", "auto_x", py_name="auto_x"),
        DgsProperty("auto_y", "i", "auto_y", py_name="auto_y"),
        DgsProperty("use_loc", "i", "use_loc", py_name="use_loc"),
        DgsProperty("iVector", "i", "iVector", py_name="iVector"),
        DgsProperty("iArrow", "i", "iArrow", py_name="iArrow"),
        DgsProperty("iObjx", "i", "iObjx", py_name="iObjx"),
        DgsProperty("iAll", "i", "iAll", py_name="iAll"),
        DgsProperty("ishort", "i", "ishort", py_name="ishort"),
        DgsProperty("shw_leg", "i", "shw_leg", py_name="shw_leg"),
        DgsProperty("shw_arr", "i", "shw_arr", py_name="shw_arr"),
        DgsProperty("ileg", "i", "ileg", py_name="ileg"),
        DgsProperty("x_fit", "i", "x_fit", py_name="x_fit"),
        DgsProperty("y_fit", "i", "y_fit", py_name="y_fit"),
        DgsProperty("x_map", "i", "x_map", py_name="x_map"),
        DgsProperty("y_map", "i", "y_map", py_name="y_map"),
        DgsProperty("AutoCol", "i", "AutoCol", py_name="AutoCol"),
        DgsProperty("AutoStl", "i", "AutoStl", py_name="AutoStl"),
        DgsProperty("AutoWdt", "i", "AutoWdt", py_name="AutoWdt"),
        DgsProperty("Stack", "r", "Stack", py_name="Stack"),
        DgsProperty("tmin", "r", "tmin", py_name="tmin"),
        DgsProperty("tmax", "r", "tmax", py_name="tmax"),
        DgsProperty("gnrl_modif", "i", "gnrl_modif", py_name="gnrl_modif"),
        DgsProperty("fold_id", "p", "fold_id", py_name="fold_id"),
        DgsProperty("root_id", "p", "root_id", py_name="root_id"),
        DgsProperty("typ_id", "p", "typ_id", py_name="typ_id"),
        DgsProperty("p_Scale", "p", "p_Scale", py_name="p_Scale"),
    ]

    def __init__(self) -> None:
        """Initialize VisXyplot settings.

        :return: None.
        """
        self.ID: str = ""
        self.loc_name: str = ""
        self.chr_name: str = ""
        self.for_name: str = ""
        self.dat_src: str = ""
        self.gnrl_modby: str = ""
        self.aleg: str = ""
        self.iopt_nom: str = ""
        self.usedfor: str = ""
        self.iSchemeStatus: int = 0
        self.outserv: int = 0
        self.FrmVis: int = 0
        self.Depth: int = 0
        self.iBordFont: int = 0
        self.auto_x: int = 0
        self.auto_y: int = 0
        self.use_loc: int = 0
        self.iVector: int = 0
        self.iArrow: int = 0
        self.iObjx: int = 0
        self.iAll: int = 0
        self.ishort: int = 0
        self.shw_leg: int = 0
        self.shw_arr: int = 0
        self.ileg: int = 0
        self.x_fit: int = 0
        self.y_fit: int = 0
        self.x_map: int = 0
        self.y_map: int = 0
        self.AutoCol: int = 0
        self.AutoStl: int = 0
        self.AutoWdt: int = 0
        self.Stack: float = 0.0
        self.tmin: float = 0.0
        self.tmax: float = 0.0
        self.gnrl_modif: int = 0
        self.fold_id: str | None = None
        self.root_id: str | None = None
        self.typ_id: str | None = None
        self.p_Scale: str | None = None
        self.Position: List[float | None] = list()
        self.x_min: List[float | None] = list()
        self.x_max: List[float | None] = list()
        self.y_min: List[float | None] = list()
        self.y_max: List[float | None] = list()
        self.vColor: List[float | None] = list()
        self.vStyle: List[float | None] = list()
        self.vWidth: List[float | None] = list()
        self.cIdx: List[float | None] = list()
        self.x_off: List[float | None] = list()
        self.y_off: List[float | None] = list()
        self.dIsNom: List[float | None] = list()
        self.dValNom: List[float | None] = list()
        self.dIsNomX: List[float | None] = list()
        self.dValNomX: List[float | None] = list()
        self.unit: str = ""
        self.xVar: str = ""
        self.yVar: str = ""
        self.userdy: str = ""
        self.userdx: str = ""
        self.pxObj: List[str | None] = list()
        self.pyObj: List[str | None] = list()
        self.ResFile: List[str | None] = list()

    @classmethod
    def parse_line(cls, line: str, header_map: dict[str, int]) -> VisXyplot:
        """Parse plot vectors, text and references.

        :param line: DGS record.
        :param header_map: Column names and their indices.
        :return: Parsed plot.
        """
        parts: List[str] = split_dgs_line(line)
        obj: VisXyplot = super().parse_line(line, header_map)
        obj.Position = parse_dgs_bounded_float_vector(parts, header_map, "Position", 4)
        obj.x_min = parse_dgs_bounded_float_vector(parts, header_map, "x_min", len(header_map))
        obj.x_max = parse_dgs_bounded_float_vector(parts, header_map, "x_max", len(header_map))
        obj.y_min = parse_dgs_bounded_float_vector(parts, header_map, "y_min", len(header_map))
        obj.y_max = parse_dgs_bounded_float_vector(parts, header_map, "y_max", len(header_map))
        obj.vColor = parse_dgs_bounded_float_vector(parts, header_map, "vColor", len(header_map))
        obj.vStyle = parse_dgs_bounded_float_vector(parts, header_map, "vStyle", len(header_map))
        obj.vWidth = parse_dgs_bounded_float_vector(parts, header_map, "vWidth", len(header_map))
        obj.cIdx = parse_dgs_bounded_float_vector(parts, header_map, "cIdx", len(header_map))
        obj.x_off = parse_dgs_bounded_float_vector(parts, header_map, "x_off", len(header_map))
        obj.y_off = parse_dgs_bounded_float_vector(parts, header_map, "y_off", len(header_map))
        obj.dIsNom = parse_dgs_bounded_float_vector(parts, header_map, "dIsNom", len(header_map))
        obj.dValNom = parse_dgs_bounded_float_vector(parts, header_map, "dValNom", len(header_map))
        obj.dIsNomX = parse_dgs_bounded_float_vector(parts, header_map, "dIsNomX", len(header_map))
        obj.dValNomX = parse_dgs_bounded_float_vector(parts, header_map, "dValNomX", len(header_map))
        unit_text: str | None = parse_dgs_string_vector(parts, header_map, "unit")
        if unit_text is not None:
            obj.unit = unit_text
        else:
            pass
        xVar_text: str | None = parse_dgs_string_vector(parts, header_map, "xVar")
        if xVar_text is not None:
            obj.xVar = xVar_text
        else:
            pass
        yVar_text: str | None = parse_dgs_string_vector(parts, header_map, "yVar")
        if yVar_text is not None:
            obj.yVar = yVar_text
        else:
            pass
        userdy_text: str | None = parse_dgs_string_vector(parts, header_map, "userdy")
        if userdy_text is not None:
            obj.userdy = userdy_text
        else:
            pass
        userdx_text: str | None = parse_dgs_string_vector(parts, header_map, "userdx")
        if userdx_text is not None:
            obj.userdx = userdx_text
        else:
            pass
        obj.pxObj = parse_dgs_reference_vector(parts, header_map, "pxObj")
        obj.pyObj = parse_dgs_reference_vector(parts, header_map, "pyObj")
        obj.ResFile = parse_dgs_reference_vector(parts, header_map, "ResFile")
        return obj

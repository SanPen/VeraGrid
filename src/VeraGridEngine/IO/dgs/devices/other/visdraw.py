# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty

from typing import Any, Dict, List, Tuple


from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement
from VeraGridEngine.IO.dgs.devices._parsing import dgs_get, parse_dgs_bounded_float_vector, parse_dgs_reference_vector, split_dgs_line



class VisDraw(DGSElement):
    """PowerFactory VisDraw source settings."""

    __slots__ = ('ID', 'fold_id', 'loc_name', 'chr_name', 'for_name', 'dat_src', 'gnrl_modby', 'impResName', 'aleg', 'iSchemeStatus', 'outserv', 'FrmVis', 'Depth', 'iBordFont', 'AutoCol', 'AutoStl', 'AutoWdt', 'shw_arr', 'iAll', 'tickDist', 'autos', 'x_start', 'y_start', 'x_end', 'y_end', 'icircles', 'shw_leg', 'ishort', 'ileg', 'Stack', 'tmin', 'tmax', 'gnrl_modif', 'vVarX', 'vVarY', 'userdesc', 'unit', 'root_id', 'typ_id', 'pPath', 'gColor', 'gStyle', 'gWidth', 'curveTableSampleMarker', 'vColor', 'vStyle', 'vWidth', 'scale', 'cIdx', 'gObjs', 'ResFile', 'vObjs', 'Position', 'raw_pfd_payload',)
    element_type = "VisDraw"
    pfd_field_kinds = [('loc_name', 200), ('chr_name', 200), ('for_name', 200), ('dat_src', 200), ('gnrl_modby', 200), ('impResName', 200), ('aleg', 200), ('iSchemeStatus', 101), ('outserv', 101), ('FrmVis', 101), ('Depth', 101), ('iBordFont', 101), ('AutoCol', 101), ('AutoStl', 101), ('AutoWdt', 101), ('shw_arr', 101), ('iAll', 101), ('tickDist', 101), ('autos', 101), ('x_start', 101), ('y_start', 101), ('x_end', 101), ('y_end', 101), ('icircles', 101), ('shw_leg', 101), ('ishort', 101), ('ileg', 101), ('Stack', 102), ('tmin', 102), ('tmax', 102), ('Position', 202), ('gnrl_modif', 104), ('gColor', 300), ('gStyle', 300), ('gWidth', 300), ('curveTableSampleMarker', 300), ('vColor', 300), ('vStyle', 300), ('vWidth', 300), ('scale', 300), ('cIdx', 300), ('vVarX', 302), ('vVarY', 302), ('userdesc', 302), ('unit', 302), ('root_id', 400), ('fold_id', 400), ('typ_id', 400), ('pPath', 400), ('gObjs', 401), ('ResFile', 401), ('vObjs', 401), ('charact', 500), ('Utils', 500)]
    numeric_names = ('gColor', 'gStyle', 'gWidth', 'curveTableSampleMarker', 'vColor', 'vStyle', 'vWidth', 'scale', 'cIdx')
    reference_names = ('gObjs', 'ResFile', 'vObjs')
    properties_list = [
        DgsProperty("ID", "a:40", "ID", py_name="ID"),
        DgsProperty("fold_id", "p", "fold_id", py_name="fold_id"),
        DgsProperty("loc_name", "a:80", "loc_name", py_name="loc_name"),
        DgsProperty("chr_name", "a:40", "chr_name", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "for_name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "dat_src", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "gnrl_modby", py_name="gnrl_modby"),
        DgsProperty("impResName", "a:80", "impResName", py_name="impResName"),
        DgsProperty("aleg", "a:512", "aleg", py_name="aleg"),
        DgsProperty("iSchemeStatus", "i", "iSchemeStatus", py_name="iSchemeStatus"),
        DgsProperty("outserv", "i", "outserv", py_name="outserv"),
        DgsProperty("FrmVis", "i", "FrmVis", py_name="FrmVis"),
        DgsProperty("Depth", "i", "Depth", py_name="Depth"),
        DgsProperty("iBordFont", "i", "iBordFont", py_name="iBordFont"),
        DgsProperty("AutoCol", "i", "AutoCol", py_name="AutoCol"),
        DgsProperty("AutoStl", "i", "AutoStl", py_name="AutoStl"),
        DgsProperty("AutoWdt", "i", "AutoWdt", py_name="AutoWdt"),
        DgsProperty("shw_arr", "i", "shw_arr", py_name="shw_arr"),
        DgsProperty("iAll", "i", "iAll", py_name="iAll"),
        DgsProperty("tickDist", "i", "tickDist", py_name="tickDist"),
        DgsProperty("autos", "i", "autos", py_name="autos"),
        DgsProperty("x_start", "i", "x_start", py_name="x_start"),
        DgsProperty("y_start", "i", "y_start", py_name="y_start"),
        DgsProperty("x_end", "i", "x_end", py_name="x_end"),
        DgsProperty("y_end", "i", "y_end", py_name="y_end"),
        DgsProperty("icircles", "i", "icircles", py_name="icircles"),
        DgsProperty("shw_leg", "i", "shw_leg", py_name="shw_leg"),
        DgsProperty("ishort", "i", "ishort", py_name="ishort"),
        DgsProperty("ileg", "i", "ileg", py_name="ileg"),
        DgsProperty("Stack", "r", "Stack", py_name="Stack"),
        DgsProperty("tmin", "r", "tmin", py_name="tmin"),
        DgsProperty("tmax", "r", "tmax", py_name="tmax"),
        DgsProperty("gnrl_modif", "i", "gnrl_modif", py_name="gnrl_modif"),
        DgsProperty("vVarX", "a:2048", "vVarX", py_name="vVarX"),
        DgsProperty("vVarY", "a:2048", "vVarY", py_name="vVarY"),
        DgsProperty("userdesc", "a:2048", "userdesc", py_name="userdesc"),
        DgsProperty("unit", "a:2048", "unit", py_name="unit"),
        DgsProperty("root_id", "p", "root_id", py_name="root_id"),
        DgsProperty("typ_id", "p", "typ_id", py_name="typ_id"),
        DgsProperty("pPath", "p", "pPath", py_name="pPath"),
    ]

    def __init__(self) -> None:
        """Initialize source settings.

        :return: None.
        """
        self.ID: str = ""
        self.fold_id: str | None = None
        self.loc_name: str = ""
        self.chr_name: str = ""
        self.for_name: str = ""
        self.dat_src: str = ""
        self.gnrl_modby: str = ""
        self.impResName: str = ""
        self.aleg: str = ""
        self.iSchemeStatus: int = 0
        self.outserv: int = 0
        self.FrmVis: int = 0
        self.Depth: int = 0
        self.iBordFont: int = 0
        self.AutoCol: int = 0
        self.AutoStl: int = 0
        self.AutoWdt: int = 0
        self.shw_arr: int = 0
        self.iAll: int = 0
        self.tickDist: int = 0
        self.autos: int = 0
        self.x_start: int = 0
        self.y_start: int = 0
        self.x_end: int = 0
        self.y_end: int = 0
        self.icircles: int = 0
        self.shw_leg: int = 0
        self.ishort: int = 0
        self.ileg: int = 0
        self.Stack: float = 0.0
        self.tmin: float = 0.0
        self.tmax: float = 0.0
        self.gnrl_modif: int = 0
        self.vVarX: str = ""
        self.vVarY: str = ""
        self.userdesc: str = ""
        self.unit: str = ""
        self.root_id: str | None = None
        self.typ_id: str | None = None
        self.pPath: str | None = None
        self.gColor: List[float | None] = list()
        self.gStyle: List[float | None] = list()
        self.gWidth: List[float | None] = list()
        self.curveTableSampleMarker: List[float | None] = list()
        self.vColor: List[float | None] = list()
        self.vStyle: List[float | None] = list()
        self.vWidth: List[float | None] = list()
        self.scale: List[float | None] = list()
        self.cIdx: List[float | None] = list()
        self.gObjs: List[str | None] = list()
        self.ResFile: List[str | None] = list()
        self.vObjs: List[str | None] = list()
        self.Position: List[float | None] = list()
        self.raw_pfd_payload: bytes | None = None

    def numeric_vectors(self) -> Tuple[List[float | None], ...]:
        """Return source vectors in field order.

        :return: Ordered source vectors.
        """
        return (self.gColor, self.gStyle, self.gWidth, self.curveTableSampleMarker, self.vColor, self.vStyle, self.vWidth, self.scale, self.cIdx)

    def reference_vectors(self) -> Tuple[List[str | None], ...]:
        """Return source vectors in field order.

        :return: Ordered source vectors.
        """
        return (self.gObjs, self.ResFile, self.vObjs)

    @classmethod
    def parse_line(cls, line: str, header_map: dict[str, int]) -> VisDraw:
        """Read stored vectors and text.

        :param line: Complete DGS record.
        :param header_map: Column names and indices.
        :return: Parsed source object.
        """
        parts: List[str] = split_dgs_line(line)
        obj: VisDraw = super().parse_line(line, header_map)
        obj.Position = parse_dgs_bounded_float_vector(parts, header_map, "Position", 4)
        obj.gColor = parse_dgs_bounded_float_vector(parts, header_map, "gColor", len(header_map))
        obj.gStyle = parse_dgs_bounded_float_vector(parts, header_map, "gStyle", len(header_map))
        obj.gWidth = parse_dgs_bounded_float_vector(parts, header_map, "gWidth", len(header_map))
        obj.curveTableSampleMarker = parse_dgs_bounded_float_vector(parts, header_map, "curveTableSampleMarker", len(header_map))
        obj.vColor = parse_dgs_bounded_float_vector(parts, header_map, "vColor", len(header_map))
        obj.vStyle = parse_dgs_bounded_float_vector(parts, header_map, "vStyle", len(header_map))
        obj.vWidth = parse_dgs_bounded_float_vector(parts, header_map, "vWidth", len(header_map))
        obj.scale = parse_dgs_bounded_float_vector(parts, header_map, "scale", len(header_map))
        obj.cIdx = parse_dgs_bounded_float_vector(parts, header_map, "cIdx", len(header_map))
        obj.gObjs = parse_dgs_reference_vector(parts, header_map, "gObjs")
        obj.ResFile = parse_dgs_reference_vector(parts, header_map, "ResFile")
        obj.vObjs = parse_dgs_reference_vector(parts, header_map, "vObjs")
        raw_vVarX: str | None = dgs_get(parts, header_map, "vVarX")
        if raw_vVarX is not None and raw_vVarX != "*":
            obj.vVarX = raw_vVarX
        else:
            pass
        raw_vVarY: str | None = dgs_get(parts, header_map, "vVarY")
        if raw_vVarY is not None and raw_vVarY != "*":
            obj.vVarY = raw_vVarY
        else:
            pass
        raw_userdesc: str | None = dgs_get(parts, header_map, "userdesc")
        if raw_userdesc is not None and raw_userdesc != "*":
            obj.userdesc = raw_userdesc
        else:
            pass
        raw_unit: str | None = dgs_get(parts, header_map, "unit")
        if raw_unit is not None and raw_unit != "*":
            obj.unit = raw_unit
        else:
            pass
        return obj

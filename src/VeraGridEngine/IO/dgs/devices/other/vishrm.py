# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty

from typing import Any, Dict, List, Tuple


from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement
from VeraGridEngine.IO.dgs.devices._parsing import dgs_get, parse_dgs_bounded_float_vector, parse_dgs_reference_vector, split_dgs_line



class VisHrm(DGSElement):
    """PowerFactory VisHrm source settings."""

    __slots__ = ('ID', 'fold_id', 'loc_name', 'chr_name', 'for_name', 'dat_src', 'gnrl_modby', 'aleg', 'xgrid_item', 'iSchemeStatus', 'outserv', 'FrmVis', 'Depth', 'iBordFont', 'AutoCol', 'AutoStl', 'AutoWdt', 'x_fit', 'y_fit', 'x_map', 'use_x', 'use_y', 'sh_off', 'auto_xscl', 'auto_yscl', 'isteps', 'ishort', 'ileg', 'shw_leg', 'iopt_tim', 'xgrid', 'xgrid_count', 'Stack', 'x_min', 'x_max', 'y_min', 'y_max', 'x_trg', 'y_off', 'gnrl_modif', 'Mag', 'Phi', 'userdesc', 'root_id', 'typ_id', 'Color', 'Style', 'Width', 'cIdx', 'ResFile', 'pObjs', 'Position', 'raw_pfd_payload',)
    element_type = "VisHrm"
    pfd_field_kinds = [('loc_name', 200), ('chr_name', 200), ('for_name', 200), ('dat_src', 200), ('gnrl_modby', 200), ('aleg', 200), ('xgrid_item', 200), ('iSchemeStatus', 101), ('outserv', 101), ('FrmVis', 101), ('Depth', 101), ('iBordFont', 101), ('AutoCol', 101), ('AutoStl', 101), ('AutoWdt', 101), ('x_fit', 101), ('y_fit', 101), ('x_map', 101), ('use_x', 101), ('use_y', 101), ('sh_off', 101), ('auto_xscl', 101), ('auto_yscl', 101), ('isteps', 101), ('ishort', 101), ('ileg', 101), ('shw_leg', 101), ('iopt_tim', 101), ('xgrid', 101), ('xgrid_count', 101), ('Stack', 102), ('Position', 202), ('x_min', 103), ('x_max', 103), ('y_min', 103), ('y_max', 103), ('x_trg', 103), ('y_off', 103), ('gnrl_modif', 104), ('Color', 300), ('Style', 300), ('Width', 300), ('cIdx', 300), ('Mag', 302), ('Phi', 302), ('userdesc', 302), ('root_id', 400), ('fold_id', 400), ('typ_id', 400), ('ResFile', 401), ('pObjs', 401), ('charact', 500), ('Utils', 500)]
    numeric_names = ('Color', 'Style', 'Width', 'cIdx')
    reference_names = ('ResFile', 'pObjs')
    properties_list = [
        DgsProperty("ID", "a:40", "ID", py_name="ID"),
        DgsProperty("fold_id", "p", "fold_id", py_name="fold_id"),
        DgsProperty("loc_name", "a:80", "loc_name", py_name="loc_name"),
        DgsProperty("chr_name", "a:40", "chr_name", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "for_name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "dat_src", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "gnrl_modby", py_name="gnrl_modby"),
        DgsProperty("aleg", "a:512", "aleg", py_name="aleg"),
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
        DgsProperty("x_map", "i", "x_map", py_name="x_map"),
        DgsProperty("use_x", "i", "use_x", py_name="use_x"),
        DgsProperty("use_y", "i", "use_y", py_name="use_y"),
        DgsProperty("sh_off", "i", "sh_off", py_name="sh_off"),
        DgsProperty("auto_xscl", "i", "auto_xscl", py_name="auto_xscl"),
        DgsProperty("auto_yscl", "i", "auto_yscl", py_name="auto_yscl"),
        DgsProperty("isteps", "i", "isteps", py_name="isteps"),
        DgsProperty("ishort", "i", "ishort", py_name="ishort"),
        DgsProperty("ileg", "i", "ileg", py_name="ileg"),
        DgsProperty("shw_leg", "i", "shw_leg", py_name="shw_leg"),
        DgsProperty("iopt_tim", "i", "iopt_tim", py_name="iopt_tim"),
        DgsProperty("xgrid", "i", "xgrid", py_name="xgrid"),
        DgsProperty("xgrid_count", "i", "xgrid_count", py_name="xgrid_count"),
        DgsProperty("Stack", "r", "Stack", py_name="Stack"),
        DgsProperty("x_min", "r", "x_min", py_name="x_min"),
        DgsProperty("x_max", "r", "x_max", py_name="x_max"),
        DgsProperty("y_min", "r", "y_min", py_name="y_min"),
        DgsProperty("y_max", "r", "y_max", py_name="y_max"),
        DgsProperty("x_trg", "r", "x_trg", py_name="x_trg"),
        DgsProperty("y_off", "r", "y_off", py_name="y_off"),
        DgsProperty("gnrl_modif", "i", "gnrl_modif", py_name="gnrl_modif"),
        DgsProperty("Mag", "a:2048", "Mag", py_name="Mag"),
        DgsProperty("Phi", "a:2048", "Phi", py_name="Phi"),
        DgsProperty("userdesc", "a:2048", "userdesc", py_name="userdesc"),
        DgsProperty("root_id", "p", "root_id", py_name="root_id"),
        DgsProperty("typ_id", "p", "typ_id", py_name="typ_id"),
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
        self.aleg: str = ""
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
        self.x_map: int = 0
        self.use_x: int = 0
        self.use_y: int = 0
        self.sh_off: int = 0
        self.auto_xscl: int = 0
        self.auto_yscl: int = 0
        self.isteps: int = 0
        self.ishort: int = 0
        self.ileg: int = 0
        self.shw_leg: int = 0
        self.iopt_tim: int = 0
        self.xgrid: int = 0
        self.xgrid_count: int = 0
        self.Stack: float = 0.0
        self.x_min: float = 0.0
        self.x_max: float = 0.0
        self.y_min: float = 0.0
        self.y_max: float = 0.0
        self.x_trg: float = 0.0
        self.y_off: float = 0.0
        self.gnrl_modif: int = 0
        self.Mag: str = ""
        self.Phi: str = ""
        self.userdesc: str = ""
        self.root_id: str | None = None
        self.typ_id: str | None = None
        self.Color: List[float | None] = list()
        self.Style: List[float | None] = list()
        self.Width: List[float | None] = list()
        self.cIdx: List[float | None] = list()
        self.ResFile: List[str | None] = list()
        self.pObjs: List[str | None] = list()
        self.Position: List[float | None] = list()
        self.raw_pfd_payload: bytes | None = None

    def numeric_vectors(self) -> Tuple[List[float | None], ...]:
        """Return source vectors in field order.

        :return: Ordered source vectors.
        """
        return (self.Color, self.Style, self.Width, self.cIdx)

    def reference_vectors(self) -> Tuple[List[str | None], ...]:
        """Return source vectors in field order.

        :return: Ordered source vectors.
        """
        return (self.ResFile, self.pObjs)

    @classmethod
    def parse_line(cls, line: str, header_map: dict[str, int]) -> VisHrm:
        """Read stored vectors and text.

        :param line: Complete DGS record.
        :param header_map: Column names and indices.
        :return: Parsed source object.
        """
        parts: List[str] = split_dgs_line(line)
        obj: VisHrm = super().parse_line(line, header_map)
        obj.Position = parse_dgs_bounded_float_vector(parts, header_map, "Position", 4)
        obj.Color = parse_dgs_bounded_float_vector(parts, header_map, "Color", len(header_map))
        obj.Style = parse_dgs_bounded_float_vector(parts, header_map, "Style", len(header_map))
        obj.Width = parse_dgs_bounded_float_vector(parts, header_map, "Width", len(header_map))
        obj.cIdx = parse_dgs_bounded_float_vector(parts, header_map, "cIdx", len(header_map))
        obj.ResFile = parse_dgs_reference_vector(parts, header_map, "ResFile")
        obj.pObjs = parse_dgs_reference_vector(parts, header_map, "pObjs")
        raw_Mag: str | None = dgs_get(parts, header_map, "Mag")
        if raw_Mag is not None and raw_Mag != "*":
            obj.Mag = raw_Mag
        else:
            pass
        raw_Phi: str | None = dgs_get(parts, header_map, "Phi")
        if raw_Phi is not None and raw_Phi != "*":
            obj.Phi = raw_Phi
        else:
            pass
        raw_userdesc: str | None = dgs_get(parts, header_map, "userdesc")
        if raw_userdesc is not None and raw_userdesc != "*":
            obj.userdesc = raw_userdesc
        else:
            pass
        return obj

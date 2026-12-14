# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty

from typing import Any, Dict, List, Tuple


from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement
from VeraGridEngine.IO.dgs.devices._parsing import dgs_get, parse_dgs_bounded_float_vector, parse_dgs_reference_vector, split_dgs_line



class VisVec(DGSElement):
    """PowerFactory VisVec source settings."""

    __slots__ = ('ID', 'fold_id', 'loc_name', 'chr_name', 'for_name', 'dat_src', 'gnrl_modby', 'aleg', 'iSchemeStatus', 'outserv', 'FrmVis', 'Depth', 'iBordFont', 'x_start', 'y_start', 'autos', 'x_end', 'y_end', 'ishort', 'iallph', 'ilabel', 'icircles', 'AutoCol', 'shw_leg', 'ileg', 'Stack', 'gnrl_modif', 'unit', 'xVar', 'yVar', 'userdesc', 'root_id', 'typ_id', 'scale', 'vColor', 'vStyle', 'vWidth', 'polar', 'pObj', 'Position', 'raw_pfd_payload',)
    element_type = "VisVec"
    pfd_field_kinds = [('loc_name', 200), ('chr_name', 200), ('for_name', 200), ('dat_src', 200), ('gnrl_modby', 200), ('aleg', 200), ('iSchemeStatus', 101), ('outserv', 101), ('FrmVis', 101), ('Depth', 101), ('iBordFont', 101), ('x_start', 101), ('y_start', 101), ('autos', 101), ('x_end', 101), ('y_end', 101), ('ishort', 101), ('iallph', 101), ('ilabel', 101), ('icircles', 101), ('AutoCol', 101), ('shw_leg', 101), ('ileg', 101), ('Stack', 102), ('Position', 202), ('gnrl_modif', 104), ('scale', 300), ('vColor', 300), ('vStyle', 300), ('vWidth', 300), ('polar', 300), ('unit', 302), ('xVar', 302), ('yVar', 302), ('userdesc', 302), ('root_id', 400), ('fold_id', 400), ('typ_id', 400), ('pObj', 401), ('charact', 500), ('Utils', 500)]
    numeric_names = ('scale', 'vColor', 'vStyle', 'vWidth', 'polar')
    reference_names = ('pObj',)
    properties_list = [
        DgsProperty("ID", "a:40", "ID", py_name="ID"),
        DgsProperty("fold_id", "p", "fold_id", py_name="fold_id"),
        DgsProperty("loc_name", "a:80", "loc_name", py_name="loc_name"),
        DgsProperty("chr_name", "a:40", "chr_name", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "for_name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "dat_src", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "gnrl_modby", py_name="gnrl_modby"),
        DgsProperty("aleg", "a:512", "aleg", py_name="aleg"),
        DgsProperty("iSchemeStatus", "i", "iSchemeStatus", py_name="iSchemeStatus"),
        DgsProperty("outserv", "i", "outserv", py_name="outserv"),
        DgsProperty("FrmVis", "i", "FrmVis", py_name="FrmVis"),
        DgsProperty("Depth", "i", "Depth", py_name="Depth"),
        DgsProperty("iBordFont", "i", "iBordFont", py_name="iBordFont"),
        DgsProperty("x_start", "i", "x_start", py_name="x_start"),
        DgsProperty("y_start", "i", "y_start", py_name="y_start"),
        DgsProperty("autos", "i", "autos", py_name="autos"),
        DgsProperty("x_end", "i", "x_end", py_name="x_end"),
        DgsProperty("y_end", "i", "y_end", py_name="y_end"),
        DgsProperty("ishort", "i", "ishort", py_name="ishort"),
        DgsProperty("iallph", "i", "iallph", py_name="iallph"),
        DgsProperty("ilabel", "i", "ilabel", py_name="ilabel"),
        DgsProperty("icircles", "i", "icircles", py_name="icircles"),
        DgsProperty("AutoCol", "i", "AutoCol", py_name="AutoCol"),
        DgsProperty("shw_leg", "i", "shw_leg", py_name="shw_leg"),
        DgsProperty("ileg", "i", "ileg", py_name="ileg"),
        DgsProperty("Stack", "r", "Stack", py_name="Stack"),
        DgsProperty("gnrl_modif", "i", "gnrl_modif", py_name="gnrl_modif"),
        DgsProperty("unit", "a:2048", "unit", py_name="unit"),
        DgsProperty("xVar", "a:2048", "xVar", py_name="xVar"),
        DgsProperty("yVar", "a:2048", "yVar", py_name="yVar"),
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
        self.iSchemeStatus: int = 0
        self.outserv: int = 0
        self.FrmVis: int = 0
        self.Depth: int = 0
        self.iBordFont: int = 0
        self.x_start: int = 0
        self.y_start: int = 0
        self.autos: int = 0
        self.x_end: int = 0
        self.y_end: int = 0
        self.ishort: int = 0
        self.iallph: int = 0
        self.ilabel: int = 0
        self.icircles: int = 0
        self.AutoCol: int = 0
        self.shw_leg: int = 0
        self.ileg: int = 0
        self.Stack: float = 0.0
        self.gnrl_modif: int = 0
        self.unit: str = ""
        self.xVar: str = ""
        self.yVar: str = ""
        self.userdesc: str = ""
        self.root_id: str | None = None
        self.typ_id: str | None = None
        self.scale: List[float | None] = list()
        self.vColor: List[float | None] = list()
        self.vStyle: List[float | None] = list()
        self.vWidth: List[float | None] = list()
        self.polar: List[float | None] = list()
        self.pObj: List[str | None] = list()
        self.Position: List[float | None] = list()
        self.raw_pfd_payload: bytes | None = None

    def numeric_vectors(self) -> Tuple[List[float | None], ...]:
        """Return source vectors in field order.

        :return: Ordered source vectors.
        """
        return (self.scale, self.vColor, self.vStyle, self.vWidth, self.polar)

    def reference_vectors(self) -> Tuple[List[str | None], ...]:
        """Return source vectors in field order.

        :return: Ordered source vectors.
        """
        return (self.pObj,)

    @classmethod
    def parse_line(cls, line: str, header_map: dict[str, int]) -> VisVec:
        """Read stored vectors and text.

        :param line: Complete DGS record.
        :param header_map: Column names and indices.
        :return: Parsed source object.
        """
        parts: List[str] = split_dgs_line(line)
        obj: VisVec = super().parse_line(line, header_map)
        obj.Position = parse_dgs_bounded_float_vector(parts, header_map, "Position", 4)
        obj.scale = parse_dgs_bounded_float_vector(parts, header_map, "scale", len(header_map))
        obj.vColor = parse_dgs_bounded_float_vector(parts, header_map, "vColor", len(header_map))
        obj.vStyle = parse_dgs_bounded_float_vector(parts, header_map, "vStyle", len(header_map))
        obj.vWidth = parse_dgs_bounded_float_vector(parts, header_map, "vWidth", len(header_map))
        obj.polar = parse_dgs_bounded_float_vector(parts, header_map, "polar", len(header_map))
        obj.pObj = parse_dgs_reference_vector(parts, header_map, "pObj")
        raw_unit: str | None = dgs_get(parts, header_map, "unit")
        if raw_unit is not None and raw_unit != "*":
            obj.unit = raw_unit
        else:
            pass
        raw_xVar: str | None = dgs_get(parts, header_map, "xVar")
        if raw_xVar is not None and raw_xVar != "*":
            obj.xVar = raw_xVar
        else:
            pass
        raw_yVar: str | None = dgs_get(parts, header_map, "yVar")
        if raw_yVar is not None and raw_yVar != "*":
            obj.yVar = raw_yVar
        else:
            pass
        raw_userdesc: str | None = dgs_get(parts, header_map, "userdesc")
        if raw_userdesc is not None and raw_userdesc != "*":
            obj.userdesc = raw_userdesc
        else:
            pass
        return obj

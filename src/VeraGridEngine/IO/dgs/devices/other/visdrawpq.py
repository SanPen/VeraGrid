# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty

from typing import Any, Dict, List, Tuple


from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement
from VeraGridEngine.IO.dgs.devices._parsing import dgs_get, parse_dgs_bounded_float_vector, parse_dgs_reference_vector, split_dgs_line



class VisDrawpq(DGSElement):
    """PowerFactory VisDrawpq source settings."""

    __slots__ = ('ID', 'fold_id', 'loc_name', 'chr_name', 'for_name', 'dat_src', 'gnrl_modby', 'aleg', 'iSchemeStatus', 'outserv', 'FrmVis', 'Depth', 'iBordFont', 'AutoCol', 'AutoStl', 'AutoWdt', 'tickDist', 'x_start', 'y_start', 'x_end', 'y_end', 'icircles', 'shw_leg', 'ishort', 'ileg', 'Stack', 'gnrl_modif', 'unit', 'root_id', 'typ_id', 'gColor', 'gStyle', 'gWidth', 'gSplit', 'scale', 'cIdx', 'gObjs', 'Position', 'raw_pfd_payload',)
    element_type = "VisDrawpq"
    pfd_field_kinds = [('loc_name', 200), ('chr_name', 200), ('for_name', 200), ('dat_src', 200), ('gnrl_modby', 200), ('aleg', 200), ('iSchemeStatus', 101), ('outserv', 101), ('FrmVis', 101), ('Depth', 101), ('iBordFont', 101), ('AutoCol', 101), ('AutoStl', 101), ('AutoWdt', 101), ('tickDist', 101), ('x_start', 101), ('y_start', 101), ('x_end', 101), ('y_end', 101), ('icircles', 101), ('shw_leg', 101), ('ishort', 101), ('ileg', 101), ('Stack', 102), ('Position', 202), ('gnrl_modif', 104), ('gColor', 300), ('gStyle', 300), ('gWidth', 300), ('gSplit', 300), ('scale', 300), ('cIdx', 300), ('unit', 302), ('root_id', 400), ('fold_id', 400), ('typ_id', 400), ('gObjs', 401), ('charact', 500), ('Utils', 500)]
    numeric_names = ('gColor', 'gStyle', 'gWidth', 'gSplit', 'scale', 'cIdx')
    reference_names = ('gObjs',)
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
        DgsProperty("AutoCol", "i", "AutoCol", py_name="AutoCol"),
        DgsProperty("AutoStl", "i", "AutoStl", py_name="AutoStl"),
        DgsProperty("AutoWdt", "i", "AutoWdt", py_name="AutoWdt"),
        DgsProperty("tickDist", "i", "tickDist", py_name="tickDist"),
        DgsProperty("x_start", "i", "x_start", py_name="x_start"),
        DgsProperty("y_start", "i", "y_start", py_name="y_start"),
        DgsProperty("x_end", "i", "x_end", py_name="x_end"),
        DgsProperty("y_end", "i", "y_end", py_name="y_end"),
        DgsProperty("icircles", "i", "icircles", py_name="icircles"),
        DgsProperty("shw_leg", "i", "shw_leg", py_name="shw_leg"),
        DgsProperty("ishort", "i", "ishort", py_name="ishort"),
        DgsProperty("ileg", "i", "ileg", py_name="ileg"),
        DgsProperty("Stack", "r", "Stack", py_name="Stack"),
        DgsProperty("gnrl_modif", "i", "gnrl_modif", py_name="gnrl_modif"),
        DgsProperty("unit", "a:2048", "unit", py_name="unit"),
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
        self.AutoCol: int = 0
        self.AutoStl: int = 0
        self.AutoWdt: int = 0
        self.tickDist: int = 0
        self.x_start: int = 0
        self.y_start: int = 0
        self.x_end: int = 0
        self.y_end: int = 0
        self.icircles: int = 0
        self.shw_leg: int = 0
        self.ishort: int = 0
        self.ileg: int = 0
        self.Stack: float = 0.0
        self.gnrl_modif: int = 0
        self.unit: str = ""
        self.root_id: str | None = None
        self.typ_id: str | None = None
        self.gColor: List[float | None] = list()
        self.gStyle: List[float | None] = list()
        self.gWidth: List[float | None] = list()
        self.gSplit: List[float | None] = list()
        self.scale: List[float | None] = list()
        self.cIdx: List[float | None] = list()
        self.gObjs: List[str | None] = list()
        self.Position: List[float | None] = list()
        self.raw_pfd_payload: bytes | None = None

    def numeric_vectors(self) -> Tuple[List[float | None], ...]:
        """Return source vectors in field order.

        :return: Ordered source vectors.
        """
        return (self.gColor, self.gStyle, self.gWidth, self.gSplit, self.scale, self.cIdx)

    def reference_vectors(self) -> Tuple[List[str | None], ...]:
        """Return source vectors in field order.

        :return: Ordered source vectors.
        """
        return (self.gObjs,)

    @classmethod
    def parse_line(cls, line: str, header_map: dict[str, int]) -> VisDrawpq:
        """Read stored vectors and text.

        :param line: Complete DGS record.
        :param header_map: Column names and indices.
        :return: Parsed source object.
        """
        parts: List[str] = split_dgs_line(line)
        obj: VisDrawpq = super().parse_line(line, header_map)
        obj.Position = parse_dgs_bounded_float_vector(parts, header_map, "Position", 4)
        obj.gColor = parse_dgs_bounded_float_vector(parts, header_map, "gColor", len(header_map))
        obj.gStyle = parse_dgs_bounded_float_vector(parts, header_map, "gStyle", len(header_map))
        obj.gWidth = parse_dgs_bounded_float_vector(parts, header_map, "gWidth", len(header_map))
        obj.gSplit = parse_dgs_bounded_float_vector(parts, header_map, "gSplit", len(header_map))
        obj.scale = parse_dgs_bounded_float_vector(parts, header_map, "scale", len(header_map))
        obj.cIdx = parse_dgs_bounded_float_vector(parts, header_map, "cIdx", len(header_map))
        obj.gObjs = parse_dgs_reference_vector(parts, header_map, "gObjs")
        raw_unit: str | None = dgs_get(parts, header_map, "unit")
        if raw_unit is not None and raw_unit != "*":
            obj.unit = raw_unit
        else:
            pass
        return obj

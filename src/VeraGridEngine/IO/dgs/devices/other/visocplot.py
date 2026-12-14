# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty

from typing import Any, Dict, List, Tuple


from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement
from VeraGridEngine.IO.dgs.devices._parsing import parse_dgs_bounded_float_vector, parse_dgs_reference_vector, split_dgs_line



class VisOcplot(DGSElement):
    """PowerFactory VisOcplot source settings."""

    __slots__ = ('ID', 'fold_id', 'loc_name', 'chr_name', 'for_name', 'dat_src', 'gnrl_modby', 'aleg', 'iSchemeStatus', 'outserv', 'FrmVis', 'Depth', 'iBordFont', 'x_fit', 'y_fit', 'x_map', 'y_map', 'AutoCol', 'AutoStl', 'AutoWdt', 'shw_leg', 'ileg', 'Stack', 'x_min', 'x_max', 'y_min', 'y_max', 'gnrl_modif', 'root_id', 'typ_id', 'pPath', 'gColor', 'gStyle', 'gWidth', 'gSplit', 'gRes', 'gObjs', 'Position', 'raw_pfd_payload',)
    element_type = "VisOcplot"
    pfd_field_kinds = [('loc_name', 200), ('chr_name', 200), ('for_name', 200), ('dat_src', 200), ('gnrl_modby', 200), ('aleg', 200), ('iSchemeStatus', 101), ('outserv', 101), ('FrmVis', 101), ('Depth', 101), ('iBordFont', 101), ('x_fit', 101), ('y_fit', 101), ('x_map', 101), ('y_map', 101), ('AutoCol', 101), ('AutoStl', 101), ('AutoWdt', 101), ('shw_leg', 101), ('ileg', 101), ('Stack', 102), ('x_min', 102), ('x_max', 102), ('y_min', 102), ('y_max', 102), ('Position', 202), ('gnrl_modif', 104), ('gColor', 300), ('gStyle', 300), ('gWidth', 300), ('gSplit', 300), ('root_id', 400), ('fold_id', 400), ('typ_id', 400), ('pPath', 400), ('gRes', 401), ('gObjs', 401), ('charact', 500), ('Utils', 500)]
    numeric_names = ('gColor', 'gStyle', 'gWidth', 'gSplit')
    reference_names = ('gRes', 'gObjs')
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
        DgsProperty("x_fit", "i", "x_fit", py_name="x_fit"),
        DgsProperty("y_fit", "i", "y_fit", py_name="y_fit"),
        DgsProperty("x_map", "i", "x_map", py_name="x_map"),
        DgsProperty("y_map", "i", "y_map", py_name="y_map"),
        DgsProperty("AutoCol", "i", "AutoCol", py_name="AutoCol"),
        DgsProperty("AutoStl", "i", "AutoStl", py_name="AutoStl"),
        DgsProperty("AutoWdt", "i", "AutoWdt", py_name="AutoWdt"),
        DgsProperty("shw_leg", "i", "shw_leg", py_name="shw_leg"),
        DgsProperty("ileg", "i", "ileg", py_name="ileg"),
        DgsProperty("Stack", "r", "Stack", py_name="Stack"),
        DgsProperty("x_min", "r", "x_min", py_name="x_min"),
        DgsProperty("x_max", "r", "x_max", py_name="x_max"),
        DgsProperty("y_min", "r", "y_min", py_name="y_min"),
        DgsProperty("y_max", "r", "y_max", py_name="y_max"),
        DgsProperty("gnrl_modif", "i", "gnrl_modif", py_name="gnrl_modif"),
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
        self.aleg: str = ""
        self.iSchemeStatus: int = 0
        self.outserv: int = 0
        self.FrmVis: int = 0
        self.Depth: int = 0
        self.iBordFont: int = 0
        self.x_fit: int = 0
        self.y_fit: int = 0
        self.x_map: int = 0
        self.y_map: int = 0
        self.AutoCol: int = 0
        self.AutoStl: int = 0
        self.AutoWdt: int = 0
        self.shw_leg: int = 0
        self.ileg: int = 0
        self.Stack: float = 0.0
        self.x_min: float = 0.0
        self.x_max: float = 0.0
        self.y_min: float = 0.0
        self.y_max: float = 0.0
        self.gnrl_modif: int = 0
        self.root_id: str | None = None
        self.typ_id: str | None = None
        self.pPath: str | None = None
        self.gColor: List[float | None] = list()
        self.gStyle: List[float | None] = list()
        self.gWidth: List[float | None] = list()
        self.gSplit: List[float | None] = list()
        self.gRes: List[str | None] = list()
        self.gObjs: List[str | None] = list()
        self.Position: List[float | None] = list()
        self.raw_pfd_payload: bytes | None = None

    def numeric_vectors(self) -> Tuple[List[float | None], ...]:
        """Return source vectors in field order.

        :return: Ordered source vectors.
        """
        return (self.gColor, self.gStyle, self.gWidth, self.gSplit)

    def reference_vectors(self) -> Tuple[List[str | None], ...]:
        """Return source vectors in field order.

        :return: Ordered source vectors.
        """
        return (self.gRes, self.gObjs)

    @classmethod
    def parse_line(cls, line: str, header_map: dict[str, int]) -> VisOcplot:
        """Read stored vectors and text.

        :param line: Complete DGS record.
        :param header_map: Column names and indices.
        :return: Parsed source object.
        """
        parts: List[str] = split_dgs_line(line)
        obj: VisOcplot = super().parse_line(line, header_map)
        obj.Position = parse_dgs_bounded_float_vector(parts, header_map, "Position", 4)
        obj.gColor = parse_dgs_bounded_float_vector(parts, header_map, "gColor", len(header_map))
        obj.gStyle = parse_dgs_bounded_float_vector(parts, header_map, "gStyle", len(header_map))
        obj.gWidth = parse_dgs_bounded_float_vector(parts, header_map, "gWidth", len(header_map))
        obj.gSplit = parse_dgs_bounded_float_vector(parts, header_map, "gSplit", len(header_map))
        obj.gRes = parse_dgs_reference_vector(parts, header_map, "gRes")
        obj.gObjs = parse_dgs_reference_vector(parts, header_map, "gObjs")
        return obj

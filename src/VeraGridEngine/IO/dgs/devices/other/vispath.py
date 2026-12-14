# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty

from typing import Any, Dict, List, Tuple


from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement
from VeraGridEngine.IO.dgs.devices._parsing import dgs_get, parse_dgs_bounded_float_vector, parse_dgs_reference_vector, split_dgs_line



class VisPath(DGSElement):
    """PowerFactory VisPath source settings."""

    __slots__ = ('ID', 'fold_id', 'loc_name', 'chr_name', 'for_name', 'dat_src', 'gnrl_modby', 'xVar', 'cVar', 'aleg', 'iSchemeStatus', 'outserv', 'FrmVis', 'Depth', 'iBordFont', 'x_fit', 'y_fit', 'y_map', 'AutoCol', 'AutoStl', 'AutoWdt', 'shw_leg', 'iopt_x', 'iopt_xrel', 'colvmin', 'colvmax', 'iopt_par', 'iopt_bus', 'iopt_lim', 'iopt_ufilt', 'ileg', 'UnomFilt', 'iopt_lvu', 'Stack', 'x_min', 'x_max', 'y_min', 'y_max', 'vmin', 'vmax', 'lim_low', 'ufiltset', 'UnomMin', 'UnomMax', 'gnrl_modif', 'Variable', 'root_id', 'typ_id', 'pSelect', 'pStartNode', 'gColor', 'gStyle', 'gWidth', 'feeder', 'Position', 'raw_pfd_payload',)
    element_type = "VisPath"
    pfd_field_kinds = [('loc_name', 200), ('chr_name', 200), ('for_name', 200), ('dat_src', 200), ('gnrl_modby', 200), ('xVar', 200), ('cVar', 200), ('aleg', 200), ('iSchemeStatus', 101), ('outserv', 101), ('FrmVis', 101), ('Depth', 101), ('iBordFont', 101), ('x_fit', 101), ('y_fit', 101), ('y_map', 101), ('AutoCol', 101), ('AutoStl', 101), ('AutoWdt', 101), ('shw_leg', 101), ('iopt_x', 101), ('iopt_xrel', 101), ('colvmin', 101), ('colvmax', 101), ('iopt_par', 101), ('iopt_bus', 101), ('iopt_lim', 101), ('iopt_ufilt', 101), ('ileg', 101), ('UnomFilt', 101), ('iopt_lvu', 101), ('Stack', 102), ('x_min', 102), ('x_max', 102), ('y_min', 102), ('y_max', 102), ('vmin', 102), ('vmax', 102), ('lim_low', 102), ('ufiltset', 102), ('UnomMin', 102), ('UnomMax', 102), ('Position', 202), ('gnrl_modif', 104), ('gColor', 300), ('gStyle', 300), ('gWidth', 300), ('Variable', 302), ('root_id', 400), ('fold_id', 400), ('typ_id', 400), ('pSelect', 400), ('pStartNode', 400), ('feeder', 401), ('charact', 500), ('Utils', 500)]
    numeric_names = ('gColor', 'gStyle', 'gWidth')
    reference_names = ('feeder',)
    properties_list = [
        DgsProperty("ID", "a:40", "ID", py_name="ID"),
        DgsProperty("fold_id", "p", "fold_id", py_name="fold_id"),
        DgsProperty("loc_name", "a:80", "loc_name", py_name="loc_name"),
        DgsProperty("chr_name", "a:40", "chr_name", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "for_name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "dat_src", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "gnrl_modby", py_name="gnrl_modby"),
        DgsProperty("xVar", "a:80", "xVar", py_name="xVar"),
        DgsProperty("cVar", "a:80", "cVar", py_name="cVar"),
        DgsProperty("aleg", "a:512", "aleg", py_name="aleg"),
        DgsProperty("iSchemeStatus", "i", "iSchemeStatus", py_name="iSchemeStatus"),
        DgsProperty("outserv", "i", "outserv", py_name="outserv"),
        DgsProperty("FrmVis", "i", "FrmVis", py_name="FrmVis"),
        DgsProperty("Depth", "i", "Depth", py_name="Depth"),
        DgsProperty("iBordFont", "i", "iBordFont", py_name="iBordFont"),
        DgsProperty("x_fit", "i", "x_fit", py_name="x_fit"),
        DgsProperty("y_fit", "i", "y_fit", py_name="y_fit"),
        DgsProperty("y_map", "i", "y_map", py_name="y_map"),
        DgsProperty("AutoCol", "i", "AutoCol", py_name="AutoCol"),
        DgsProperty("AutoStl", "i", "AutoStl", py_name="AutoStl"),
        DgsProperty("AutoWdt", "i", "AutoWdt", py_name="AutoWdt"),
        DgsProperty("shw_leg", "i", "shw_leg", py_name="shw_leg"),
        DgsProperty("iopt_x", "i", "iopt_x", py_name="iopt_x"),
        DgsProperty("iopt_xrel", "i", "iopt_xrel", py_name="iopt_xrel"),
        DgsProperty("colvmin", "i", "colvmin", py_name="colvmin"),
        DgsProperty("colvmax", "i", "colvmax", py_name="colvmax"),
        DgsProperty("iopt_par", "i", "iopt_par", py_name="iopt_par"),
        DgsProperty("iopt_bus", "i", "iopt_bus", py_name="iopt_bus"),
        DgsProperty("iopt_lim", "i", "iopt_lim", py_name="iopt_lim"),
        DgsProperty("iopt_ufilt", "i", "iopt_ufilt", py_name="iopt_ufilt"),
        DgsProperty("ileg", "i", "ileg", py_name="ileg"),
        DgsProperty("UnomFilt", "i", "UnomFilt", py_name="UnomFilt"),
        DgsProperty("iopt_lvu", "i", "iopt_lvu", py_name="iopt_lvu"),
        DgsProperty("Stack", "r", "Stack", py_name="Stack"),
        DgsProperty("x_min", "r", "x_min", py_name="x_min"),
        DgsProperty("x_max", "r", "x_max", py_name="x_max"),
        DgsProperty("y_min", "r", "y_min", py_name="y_min"),
        DgsProperty("y_max", "r", "y_max", py_name="y_max"),
        DgsProperty("vmin", "r", "vmin", py_name="vmin"),
        DgsProperty("vmax", "r", "vmax", py_name="vmax"),
        DgsProperty("lim_low", "r", "lim_low", py_name="lim_low"),
        DgsProperty("ufiltset", "r", "ufiltset", py_name="ufiltset"),
        DgsProperty("UnomMin", "r", "UnomMin", py_name="UnomMin"),
        DgsProperty("UnomMax", "r", "UnomMax", py_name="UnomMax"),
        DgsProperty("gnrl_modif", "i", "gnrl_modif", py_name="gnrl_modif"),
        DgsProperty("Variable", "a:2048", "Variable", py_name="Variable"),
        DgsProperty("root_id", "p", "root_id", py_name="root_id"),
        DgsProperty("typ_id", "p", "typ_id", py_name="typ_id"),
        DgsProperty("pSelect", "p", "pSelect", py_name="pSelect"),
        DgsProperty("pStartNode", "p", "pStartNode", py_name="pStartNode"),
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
        self.xVar: str = ""
        self.cVar: str = ""
        self.aleg: str = ""
        self.iSchemeStatus: int = 0
        self.outserv: int = 0
        self.FrmVis: int = 0
        self.Depth: int = 0
        self.iBordFont: int = 0
        self.x_fit: int = 0
        self.y_fit: int = 0
        self.y_map: int = 0
        self.AutoCol: int = 0
        self.AutoStl: int = 0
        self.AutoWdt: int = 0
        self.shw_leg: int = 0
        self.iopt_x: int = 0
        self.iopt_xrel: int = 0
        self.colvmin: int = 0
        self.colvmax: int = 0
        self.iopt_par: int = 0
        self.iopt_bus: int = 0
        self.iopt_lim: int = 0
        self.iopt_ufilt: int = 0
        self.ileg: int = 0
        self.UnomFilt: int = 0
        self.iopt_lvu: int = 0
        self.Stack: float = 0.0
        self.x_min: float = 0.0
        self.x_max: float = 0.0
        self.y_min: float = 0.0
        self.y_max: float = 0.0
        self.vmin: float = 0.0
        self.vmax: float = 0.0
        self.lim_low: float = 0.0
        self.ufiltset: float = 0.0
        self.UnomMin: float = 0.0
        self.UnomMax: float = 0.0
        self.gnrl_modif: int = 0
        self.Variable: str = ""
        self.root_id: str | None = None
        self.typ_id: str | None = None
        self.pSelect: str | None = None
        self.pStartNode: str | None = None
        self.gColor: List[float | None] = list()
        self.gStyle: List[float | None] = list()
        self.gWidth: List[float | None] = list()
        self.feeder: List[str | None] = list()
        self.Position: List[float | None] = list()
        self.raw_pfd_payload: bytes | None = None

    def numeric_vectors(self) -> Tuple[List[float | None], ...]:
        """Return source vectors in field order.

        :return: Ordered source vectors.
        """
        return (self.gColor, self.gStyle, self.gWidth)

    def reference_vectors(self) -> Tuple[List[str | None], ...]:
        """Return source vectors in field order.

        :return: Ordered source vectors.
        """
        return (self.feeder,)

    @classmethod
    def parse_line(cls, line: str, header_map: dict[str, int]) -> VisPath:
        """Read stored vectors and text.

        :param line: Complete DGS record.
        :param header_map: Column names and indices.
        :return: Parsed source object.
        """
        parts: List[str] = split_dgs_line(line)
        obj: VisPath = super().parse_line(line, header_map)
        obj.Position = parse_dgs_bounded_float_vector(parts, header_map, "Position", 4)
        obj.gColor = parse_dgs_bounded_float_vector(parts, header_map, "gColor", len(header_map))
        obj.gStyle = parse_dgs_bounded_float_vector(parts, header_map, "gStyle", len(header_map))
        obj.gWidth = parse_dgs_bounded_float_vector(parts, header_map, "gWidth", len(header_map))
        obj.feeder = parse_dgs_reference_vector(parts, header_map, "feeder")
        raw_Variable: str | None = dgs_get(parts, header_map, "Variable")
        if raw_Variable is not None and raw_Variable != "*":
            obj.Variable = raw_Variable
        else:
            pass
        return obj

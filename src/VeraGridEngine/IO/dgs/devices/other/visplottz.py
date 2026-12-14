# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty

from typing import Any, Dict, List, Tuple


from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement
from VeraGridEngine.IO.dgs.devices._parsing import parse_dgs_bounded_float_vector, parse_dgs_reference_vector, split_dgs_line



class VisPlottz(DGSElement):
    """PowerFactory VisPlottz source settings."""

    __slots__ = ('ID', 'fold_id', 'loc_name', 'chr_name', 'for_name', 'dat_src', 'gnrl_modby', 'iopt_mod', 'iopt_unit', 'iopt_dia', 'subResName', 'aleg', 'iSchemeStatus', 'outserv', 'FrmVis', 'Depth', 'iBordFont', 'AutoCol', 'AutoStl', 'AutoWdt', 'fit', 'xfit', 'iTbrk', 'shw_leg', 'leg_bus', 'leg_numcol', 'ileg', 'iopt_over', 'ilne_over', 'shw_bus', 'Stack', 'min', 'max', 'xmin', 'xmax', 'xminb', 'xmaxb', 'gnrl_modif', 'root_id', 'typ_id', 'pPath', 'pRef', 'pRefB', 'p_res', 'fColor', 'fStyle', 'fWidth', 'fCirc', 'fObjs', 'Position', 'raw_pfd_payload',)
    element_type = "VisPlottz"
    pfd_field_kinds = [('loc_name', 200), ('chr_name', 200), ('for_name', 200), ('dat_src', 200), ('gnrl_modby', 200), ('iopt_mod', 200), ('iopt_unit', 200), ('iopt_dia', 200), ('subResName', 200), ('aleg', 200), ('iSchemeStatus', 101), ('outserv', 101), ('FrmVis', 101), ('Depth', 101), ('iBordFont', 101), ('AutoCol', 101), ('AutoStl', 101), ('AutoWdt', 101), ('fit', 101), ('xfit', 101), ('iTbrk', 101), ('shw_leg', 101), ('leg_bus', 101), ('leg_numcol', 101), ('ileg', 101), ('iopt_over', 101), ('ilne_over', 101), ('shw_bus', 101), ('Stack', 102), ('Position', 202), ('min', 103), ('max', 103), ('xmin', 103), ('xmax', 103), ('xminb', 103), ('xmaxb', 103), ('gnrl_modif', 104), ('fColor', 300), ('fStyle', 300), ('fWidth', 300), ('fCirc', 300), ('root_id', 400), ('fold_id', 400), ('typ_id', 400), ('pPath', 400), ('pRef', 400), ('pRefB', 400), ('p_res', 400), ('fObjs', 401), ('charact', 500), ('Utils', 500)]
    numeric_names = ('fColor', 'fStyle', 'fWidth', 'fCirc')
    reference_names = ('fObjs',)
    properties_list = [
        DgsProperty("ID", "a:40", "ID", py_name="ID"),
        DgsProperty("fold_id", "p", "fold_id", py_name="fold_id"),
        DgsProperty("loc_name", "a:80", "loc_name", py_name="loc_name"),
        DgsProperty("chr_name", "a:40", "chr_name", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "for_name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "dat_src", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "gnrl_modby", py_name="gnrl_modby"),
        DgsProperty("iopt_mod", "a:6", "iopt_mod", py_name="iopt_mod"),
        DgsProperty("iopt_unit", "a:6", "iopt_unit", py_name="iopt_unit"),
        DgsProperty("iopt_dia", "a:6", "iopt_dia", py_name="iopt_dia"),
        DgsProperty("subResName", "a:80", "subResName", py_name="subResName"),
        DgsProperty("aleg", "a:512", "aleg", py_name="aleg"),
        DgsProperty("iSchemeStatus", "i", "iSchemeStatus", py_name="iSchemeStatus"),
        DgsProperty("outserv", "i", "outserv", py_name="outserv"),
        DgsProperty("FrmVis", "i", "FrmVis", py_name="FrmVis"),
        DgsProperty("Depth", "i", "Depth", py_name="Depth"),
        DgsProperty("iBordFont", "i", "iBordFont", py_name="iBordFont"),
        DgsProperty("AutoCol", "i", "AutoCol", py_name="AutoCol"),
        DgsProperty("AutoStl", "i", "AutoStl", py_name="AutoStl"),
        DgsProperty("AutoWdt", "i", "AutoWdt", py_name="AutoWdt"),
        DgsProperty("fit", "i", "fit", py_name="fit"),
        DgsProperty("xfit", "i", "xfit", py_name="xfit"),
        DgsProperty("iTbrk", "i", "iTbrk", py_name="iTbrk"),
        DgsProperty("shw_leg", "i", "shw_leg", py_name="shw_leg"),
        DgsProperty("leg_bus", "i", "leg_bus", py_name="leg_bus"),
        DgsProperty("leg_numcol", "i", "leg_numcol", py_name="leg_numcol"),
        DgsProperty("ileg", "i", "ileg", py_name="ileg"),
        DgsProperty("iopt_over", "i", "iopt_over", py_name="iopt_over"),
        DgsProperty("ilne_over", "i", "ilne_over", py_name="ilne_over"),
        DgsProperty("shw_bus", "i", "shw_bus", py_name="shw_bus"),
        DgsProperty("Stack", "r", "Stack", py_name="Stack"),
        DgsProperty("min", "r", "min", py_name="min"),
        DgsProperty("max", "r", "max", py_name="max"),
        DgsProperty("xmin", "r", "xmin", py_name="xmin"),
        DgsProperty("xmax", "r", "xmax", py_name="xmax"),
        DgsProperty("xminb", "r", "xminb", py_name="xminb"),
        DgsProperty("xmaxb", "r", "xmaxb", py_name="xmaxb"),
        DgsProperty("gnrl_modif", "i", "gnrl_modif", py_name="gnrl_modif"),
        DgsProperty("root_id", "p", "root_id", py_name="root_id"),
        DgsProperty("typ_id", "p", "typ_id", py_name="typ_id"),
        DgsProperty("pPath", "p", "pPath", py_name="pPath"),
        DgsProperty("pRef", "p", "pRef", py_name="pRef"),
        DgsProperty("pRefB", "p", "pRefB", py_name="pRefB"),
        DgsProperty("p_res", "p", "p_res", py_name="p_res"),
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
        self.iopt_mod: str = ""
        self.iopt_unit: str = ""
        self.iopt_dia: str = ""
        self.subResName: str = ""
        self.aleg: str = ""
        self.iSchemeStatus: int = 0
        self.outserv: int = 0
        self.FrmVis: int = 0
        self.Depth: int = 0
        self.iBordFont: int = 0
        self.AutoCol: int = 0
        self.AutoStl: int = 0
        self.AutoWdt: int = 0
        self.fit: int = 0
        self.xfit: int = 0
        self.iTbrk: int = 0
        self.shw_leg: int = 0
        self.leg_bus: int = 0
        self.leg_numcol: int = 0
        self.ileg: int = 0
        self.iopt_over: int = 0
        self.ilne_over: int = 0
        self.shw_bus: int = 0
        self.Stack: float = 0.0
        self.min: float = 0.0
        self.max: float = 0.0
        self.xmin: float = 0.0
        self.xmax: float = 0.0
        self.xminb: float = 0.0
        self.xmaxb: float = 0.0
        self.gnrl_modif: int = 0
        self.root_id: str | None = None
        self.typ_id: str | None = None
        self.pPath: str | None = None
        self.pRef: str | None = None
        self.pRefB: str | None = None
        self.p_res: str | None = None
        self.fColor: List[float | None] = list()
        self.fStyle: List[float | None] = list()
        self.fWidth: List[float | None] = list()
        self.fCirc: List[float | None] = list()
        self.fObjs: List[str | None] = list()
        self.Position: List[float | None] = list()
        self.raw_pfd_payload: bytes | None = None

    def numeric_vectors(self) -> Tuple[List[float | None], ...]:
        """Return source vectors in field order.

        :return: Ordered source vectors.
        """
        return (self.fColor, self.fStyle, self.fWidth, self.fCirc)

    def reference_vectors(self) -> Tuple[List[str | None], ...]:
        """Return source vectors in field order.

        :return: Ordered source vectors.
        """
        return (self.fObjs,)

    @classmethod
    def parse_line(cls, line: str, header_map: dict[str, int]) -> VisPlottz:
        """Read stored vectors and text.

        :param line: Complete DGS record.
        :param header_map: Column names and indices.
        :return: Parsed source object.
        """
        parts: List[str] = split_dgs_line(line)
        obj: VisPlottz = super().parse_line(line, header_map)
        obj.Position = parse_dgs_bounded_float_vector(parts, header_map, "Position", 4)
        obj.fColor = parse_dgs_bounded_float_vector(parts, header_map, "fColor", len(header_map))
        obj.fStyle = parse_dgs_bounded_float_vector(parts, header_map, "fStyle", len(header_map))
        obj.fWidth = parse_dgs_bounded_float_vector(parts, header_map, "fWidth", len(header_map))
        obj.fCirc = parse_dgs_bounded_float_vector(parts, header_map, "fCirc", len(header_map))
        obj.fObjs = parse_dgs_reference_vector(parts, header_map, "fObjs")
        return obj

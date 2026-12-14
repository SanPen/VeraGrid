# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty

from typing import Any, Dict, List, Tuple


from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement
from VeraGridEngine.IO.dgs.devices._parsing import dgs_get, parse_dgs_bounded_float_vector, parse_dgs_reference_vector, split_dgs_line



class VisVsag(DGSElement):
    """PowerFactory VisVsag source settings."""

    __slots__ = ('ID', 'fold_id', 'loc_name', 'chr_name', 'for_name', 'dat_src', 'gnrl_modby', 'sagdef', 'var_main', 'var_sub', 'aleg', 'iSchemeStatus', 'outserv', 'FrmVis', 'Depth', 'iBordFont', 'AutoCol', 'y_fit', 'ishort', 'ileg', 'shw_leg', 'Stack', 'y_min', 'y_max', 'gnrl_modif', 'descx', 'root_id', 'typ_id', 'pResFile', 'Color', 'cIdx', 'pObjs', 'Position', 'raw_pfd_payload',)
    element_type = "VisVsag"
    pfd_field_kinds = [('loc_name', 200), ('chr_name', 200), ('for_name', 200), ('dat_src', 200), ('gnrl_modby', 200), ('sagdef', 200), ('var_main', 200), ('var_sub', 200), ('aleg', 200), ('iSchemeStatus', 101), ('outserv', 101), ('FrmVis', 101), ('Depth', 101), ('iBordFont', 101), ('AutoCol', 101), ('y_fit', 101), ('ishort', 101), ('ileg', 101), ('shw_leg', 101), ('Stack', 102), ('Position', 202), ('y_min', 103), ('y_max', 103), ('gnrl_modif', 104), ('Color', 300), ('cIdx', 300), ('descx', 302), ('root_id', 400), ('fold_id', 400), ('typ_id', 400), ('pResFile', 400), ('pObjs', 401), ('charact', 500), ('Utils', 500)]
    numeric_names = ('Color', 'cIdx')
    reference_names = ('pObjs',)
    properties_list = [
        DgsProperty("ID", "a:40", "ID", py_name="ID"),
        DgsProperty("fold_id", "p", "fold_id", py_name="fold_id"),
        DgsProperty("loc_name", "a:80", "loc_name", py_name="loc_name"),
        DgsProperty("chr_name", "a:40", "chr_name", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "for_name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "dat_src", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "gnrl_modby", py_name="gnrl_modby"),
        DgsProperty("sagdef", "a:14", "sagdef", py_name="sagdef"),
        DgsProperty("var_main", "a:6", "var_main", py_name="var_main"),
        DgsProperty("var_sub", "a:6", "var_sub", py_name="var_sub"),
        DgsProperty("aleg", "a:512", "aleg", py_name="aleg"),
        DgsProperty("iSchemeStatus", "i", "iSchemeStatus", py_name="iSchemeStatus"),
        DgsProperty("outserv", "i", "outserv", py_name="outserv"),
        DgsProperty("FrmVis", "i", "FrmVis", py_name="FrmVis"),
        DgsProperty("Depth", "i", "Depth", py_name="Depth"),
        DgsProperty("iBordFont", "i", "iBordFont", py_name="iBordFont"),
        DgsProperty("AutoCol", "i", "AutoCol", py_name="AutoCol"),
        DgsProperty("y_fit", "i", "y_fit", py_name="y_fit"),
        DgsProperty("ishort", "i", "ishort", py_name="ishort"),
        DgsProperty("ileg", "i", "ileg", py_name="ileg"),
        DgsProperty("shw_leg", "i", "shw_leg", py_name="shw_leg"),
        DgsProperty("Stack", "r", "Stack", py_name="Stack"),
        DgsProperty("y_min", "r", "y_min", py_name="y_min"),
        DgsProperty("y_max", "r", "y_max", py_name="y_max"),
        DgsProperty("gnrl_modif", "i", "gnrl_modif", py_name="gnrl_modif"),
        DgsProperty("descx", "a:2048", "descx", py_name="descx"),
        DgsProperty("root_id", "p", "root_id", py_name="root_id"),
        DgsProperty("typ_id", "p", "typ_id", py_name="typ_id"),
        DgsProperty("pResFile", "p", "pResFile", py_name="pResFile"),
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
        self.sagdef: str = ""
        self.var_main: str = ""
        self.var_sub: str = ""
        self.aleg: str = ""
        self.iSchemeStatus: int = 0
        self.outserv: int = 0
        self.FrmVis: int = 0
        self.Depth: int = 0
        self.iBordFont: int = 0
        self.AutoCol: int = 0
        self.y_fit: int = 0
        self.ishort: int = 0
        self.ileg: int = 0
        self.shw_leg: int = 0
        self.Stack: float = 0.0
        self.y_min: float = 0.0
        self.y_max: float = 0.0
        self.gnrl_modif: int = 0
        self.descx: str = ""
        self.root_id: str | None = None
        self.typ_id: str | None = None
        self.pResFile: str | None = None
        self.Color: List[float | None] = list()
        self.cIdx: List[float | None] = list()
        self.pObjs: List[str | None] = list()
        self.Position: List[float | None] = list()
        self.raw_pfd_payload: bytes | None = None

    def numeric_vectors(self) -> Tuple[List[float | None], ...]:
        """Return source vectors in field order.

        :return: Ordered source vectors.
        """
        return (self.Color, self.cIdx)

    def reference_vectors(self) -> Tuple[List[str | None], ...]:
        """Return source vectors in field order.

        :return: Ordered source vectors.
        """
        return (self.pObjs,)

    @classmethod
    def parse_line(cls, line: str, header_map: dict[str, int]) -> VisVsag:
        """Read stored vectors and text.

        :param line: Complete DGS record.
        :param header_map: Column names and indices.
        :return: Parsed source object.
        """
        parts: List[str] = split_dgs_line(line)
        obj: VisVsag = super().parse_line(line, header_map)
        obj.Position = parse_dgs_bounded_float_vector(parts, header_map, "Position", 4)
        obj.Color = parse_dgs_bounded_float_vector(parts, header_map, "Color", len(header_map))
        obj.cIdx = parse_dgs_bounded_float_vector(parts, header_map, "cIdx", len(header_map))
        obj.pObjs = parse_dgs_reference_vector(parts, header_map, "pObjs")
        raw_descx: str | None = dgs_get(parts, header_map, "descx")
        if raw_descx is not None and raw_descx != "*":
            obj.descx = raw_descx
        else:
            pass
        return obj

# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty

from typing import Any, Dict, List, Tuple


from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement
from VeraGridEngine.IO.dgs.devices._parsing import dgs_get, parse_dgs_bounded_float_vector, parse_dgs_reference_vector, split_dgs_line



class VisBdia(DGSElement):
    """PowerFactory VisBdia source settings."""

    __slots__ = ('ID', 'fold_id', 'loc_name', 'chr_name', 'for_name', 'dat_src', 'gnrl_modby', 'xvar', 'yvar', 'aleg', 'limits', 'iSchemeStatus', 'outserv', 'FrmVis', 'Depth', 'iBordFont', 'AutoCol', 'AutoBrs', 'y_fit', 'y_map', 'ishort', 'ileg', 'nupd', 'shw_leg', 'Stack', 'y_min', 'y_max', 'gnrl_modif', 'userdesc', 'sObjs', 'root_id', 'typ_id', 'Color', 'Brush', 'ResFile', 'pObjs', 'Position', 'raw_pfd_payload',)
    element_type = "VisBdia"
    pfd_field_kinds = [('loc_name', 200), ('chr_name', 200), ('for_name', 200), ('dat_src', 200), ('gnrl_modby', 200), ('xvar', 200), ('yvar', 200), ('aleg', 200), ('limits', 200), ('iSchemeStatus', 101), ('outserv', 101), ('FrmVis', 101), ('Depth', 101), ('iBordFont', 101), ('AutoCol', 101), ('AutoBrs', 101), ('y_fit', 101), ('y_map', 101), ('ishort', 101), ('ileg', 101), ('nupd', 101), ('shw_leg', 101), ('Stack', 102), ('Position', 202), ('y_min', 103), ('y_max', 103), ('gnrl_modif', 104), ('Color', 300), ('Brush', 300), ('userdesc', 302), ('sObjs', 302), ('root_id', 400), ('fold_id', 400), ('typ_id', 400), ('ResFile', 401), ('pObjs', 401), ('charact', 500), ('Utils', 500)]
    numeric_names = ('Color', 'Brush')
    reference_names = ('ResFile', 'pObjs')
    properties_list = [
        DgsProperty("ID", "a:40", "ID", py_name="ID"),
        DgsProperty("fold_id", "p", "fold_id", py_name="fold_id"),
        DgsProperty("loc_name", "a:80", "loc_name", py_name="loc_name"),
        DgsProperty("chr_name", "a:40", "chr_name", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "for_name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "dat_src", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "gnrl_modby", py_name="gnrl_modby"),
        DgsProperty("xvar", "a:80", "xvar", py_name="xvar"),
        DgsProperty("yvar", "a:80", "yvar", py_name="yvar"),
        DgsProperty("aleg", "a:512", "aleg", py_name="aleg"),
        DgsProperty("limits", "a:80", "limits", py_name="limits"),
        DgsProperty("iSchemeStatus", "i", "iSchemeStatus", py_name="iSchemeStatus"),
        DgsProperty("outserv", "i", "outserv", py_name="outserv"),
        DgsProperty("FrmVis", "i", "FrmVis", py_name="FrmVis"),
        DgsProperty("Depth", "i", "Depth", py_name="Depth"),
        DgsProperty("iBordFont", "i", "iBordFont", py_name="iBordFont"),
        DgsProperty("AutoCol", "i", "AutoCol", py_name="AutoCol"),
        DgsProperty("AutoBrs", "i", "AutoBrs", py_name="AutoBrs"),
        DgsProperty("y_fit", "i", "y_fit", py_name="y_fit"),
        DgsProperty("y_map", "i", "y_map", py_name="y_map"),
        DgsProperty("ishort", "i", "ishort", py_name="ishort"),
        DgsProperty("ileg", "i", "ileg", py_name="ileg"),
        DgsProperty("nupd", "i", "nupd", py_name="nupd"),
        DgsProperty("shw_leg", "i", "shw_leg", py_name="shw_leg"),
        DgsProperty("Stack", "r", "Stack", py_name="Stack"),
        DgsProperty("y_min", "r", "y_min", py_name="y_min"),
        DgsProperty("y_max", "r", "y_max", py_name="y_max"),
        DgsProperty("gnrl_modif", "i", "gnrl_modif", py_name="gnrl_modif"),
        DgsProperty("userdesc", "a:2048", "userdesc", py_name="userdesc"),
        DgsProperty("sObjs", "a:2048", "sObjs", py_name="sObjs"),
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
        self.xvar: str = ""
        self.yvar: str = ""
        self.aleg: str = ""
        self.limits: str = ""
        self.iSchemeStatus: int = 0
        self.outserv: int = 0
        self.FrmVis: int = 0
        self.Depth: int = 0
        self.iBordFont: int = 0
        self.AutoCol: int = 0
        self.AutoBrs: int = 0
        self.y_fit: int = 0
        self.y_map: int = 0
        self.ishort: int = 0
        self.ileg: int = 0
        self.nupd: int = 0
        self.shw_leg: int = 0
        self.Stack: float = 0.0
        self.y_min: float = 0.0
        self.y_max: float = 0.0
        self.gnrl_modif: int = 0
        self.userdesc: str = ""
        self.sObjs: str = ""
        self.root_id: str | None = None
        self.typ_id: str | None = None
        self.Color: List[float | None] = list()
        self.Brush: List[float | None] = list()
        self.ResFile: List[str | None] = list()
        self.pObjs: List[str | None] = list()
        self.Position: List[float | None] = list()
        self.raw_pfd_payload: bytes | None = None

    def numeric_vectors(self) -> Tuple[List[float | None], ...]:
        """Return source vectors in field order.

        :return: Ordered source vectors.
        """
        return (self.Color, self.Brush)

    def reference_vectors(self) -> Tuple[List[str | None], ...]:
        """Return source vectors in field order.

        :return: Ordered source vectors.
        """
        return (self.ResFile, self.pObjs)

    @classmethod
    def parse_line(cls, line: str, header_map: dict[str, int]) -> VisBdia:
        """Read stored vectors and text.

        :param line: Complete DGS record.
        :param header_map: Column names and indices.
        :return: Parsed source object.
        """
        parts: List[str] = split_dgs_line(line)
        obj: VisBdia = super().parse_line(line, header_map)
        obj.Position = parse_dgs_bounded_float_vector(parts, header_map, "Position", 4)
        obj.Color = parse_dgs_bounded_float_vector(parts, header_map, "Color", len(header_map))
        obj.Brush = parse_dgs_bounded_float_vector(parts, header_map, "Brush", len(header_map))
        obj.ResFile = parse_dgs_reference_vector(parts, header_map, "ResFile")
        obj.pObjs = parse_dgs_reference_vector(parts, header_map, "pObjs")
        raw_userdesc: str | None = dgs_get(parts, header_map, "userdesc")
        if raw_userdesc is not None and raw_userdesc != "*":
            obj.userdesc = raw_userdesc
        else:
            pass
        raw_sObjs: str | None = dgs_get(parts, header_map, "sObjs")
        if raw_sObjs is not None and raw_sObjs != "*":
            obj.sObjs = raw_sObjs
        else:
            pass
        return obj

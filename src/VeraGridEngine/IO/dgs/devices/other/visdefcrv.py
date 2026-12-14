# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty

from typing import Any, Dict, List, Tuple


from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement
from VeraGridEngine.IO.dgs.devices._parsing import dgs_get, parse_dgs_bounded_float_vector, parse_dgs_reference_vector, split_dgs_line



class VisDefcrv(DGSElement):
    """PowerFactory VisDefcrv source settings."""

    __slots__ = ('ID', 'fold_id', 'loc_name', 'chr_name', 'for_name', 'dat_src', 'gnrl_modby', 'iopt_int', 'iopt_crv', 'aleg', 'iSchemeStatus', 'outserv', 'FrmVis', 'Depth', 'iBordFont', 'x_map', 'y_map', 'ileg', 'Stack', 'x_min', 'x_max', 'y_min', 'y_max', 'gnrl_modif', 'FileName', 'root_id', 'typ_id', 'x_end', 'y_end', 'xy_org', 'Curves', 'Position', 'raw_pfd_payload',)
    element_type = "VisDefcrv"
    pfd_field_kinds = [('loc_name', 200), ('chr_name', 200), ('for_name', 200), ('dat_src', 200), ('gnrl_modby', 200), ('iopt_int', 200), ('iopt_crv', 200), ('aleg', 200), ('iSchemeStatus', 101), ('outserv', 101), ('FrmVis', 101), ('Depth', 101), ('iBordFont', 101), ('x_map', 101), ('y_map', 101), ('ileg', 101), ('Stack', 102), ('x_min', 102), ('x_max', 102), ('y_min', 102), ('y_max', 102), ('Position', 202), ('x_end', 202), ('y_end', 202), ('xy_org', 202), ('gnrl_modif', 104), ('FileName', 307), ('root_id', 400), ('fold_id', 400), ('typ_id', 400), ('Curves', 401), ('charact', 500), ('Utils', 500)]
    numeric_names = ('x_end', 'y_end', 'xy_org')
    reference_names = ('Curves',)
    properties_list = [
        DgsProperty("ID", "a:40", "ID", py_name="ID"),
        DgsProperty("fold_id", "p", "fold_id", py_name="fold_id"),
        DgsProperty("loc_name", "a:80", "loc_name", py_name="loc_name"),
        DgsProperty("chr_name", "a:40", "chr_name", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "for_name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "dat_src", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "gnrl_modby", py_name="gnrl_modby"),
        DgsProperty("iopt_int", "a:6", "iopt_int", py_name="iopt_int"),
        DgsProperty("iopt_crv", "a:6", "iopt_crv", py_name="iopt_crv"),
        DgsProperty("aleg", "a:512", "aleg", py_name="aleg"),
        DgsProperty("iSchemeStatus", "i", "iSchemeStatus", py_name="iSchemeStatus"),
        DgsProperty("outserv", "i", "outserv", py_name="outserv"),
        DgsProperty("FrmVis", "i", "FrmVis", py_name="FrmVis"),
        DgsProperty("Depth", "i", "Depth", py_name="Depth"),
        DgsProperty("iBordFont", "i", "iBordFont", py_name="iBordFont"),
        DgsProperty("x_map", "i", "x_map", py_name="x_map"),
        DgsProperty("y_map", "i", "y_map", py_name="y_map"),
        DgsProperty("ileg", "i", "ileg", py_name="ileg"),
        DgsProperty("Stack", "r", "Stack", py_name="Stack"),
        DgsProperty("x_min", "r", "x_min", py_name="x_min"),
        DgsProperty("x_max", "r", "x_max", py_name="x_max"),
        DgsProperty("y_min", "r", "y_min", py_name="y_min"),
        DgsProperty("y_max", "r", "y_max", py_name="y_max"),
        DgsProperty("gnrl_modif", "i", "gnrl_modif", py_name="gnrl_modif"),
        DgsProperty("FileName", "a:2048", "FileName", py_name="FileName"),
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
        self.iopt_int: str = ""
        self.iopt_crv: str = ""
        self.aleg: str = ""
        self.iSchemeStatus: int = 0
        self.outserv: int = 0
        self.FrmVis: int = 0
        self.Depth: int = 0
        self.iBordFont: int = 0
        self.x_map: int = 0
        self.y_map: int = 0
        self.ileg: int = 0
        self.Stack: float = 0.0
        self.x_min: float = 0.0
        self.x_max: float = 0.0
        self.y_min: float = 0.0
        self.y_max: float = 0.0
        self.gnrl_modif: int = 0
        self.FileName: str = ""
        self.root_id: str | None = None
        self.typ_id: str | None = None
        self.x_end: List[float | None] = list()
        self.y_end: List[float | None] = list()
        self.xy_org: List[float | None] = list()
        self.Curves: List[str | None] = list()
        self.Position: List[float | None] = list()
        self.raw_pfd_payload: bytes | None = None

    def numeric_vectors(self) -> Tuple[List[float | None], ...]:
        """Return source vectors in field order.

        :return: Ordered source vectors.
        """
        return (self.x_end, self.y_end, self.xy_org)

    def reference_vectors(self) -> Tuple[List[str | None], ...]:
        """Return source vectors in field order.

        :return: Ordered source vectors.
        """
        return (self.Curves,)

    @classmethod
    def parse_line(cls, line: str, header_map: dict[str, int]) -> VisDefcrv:
        """Read stored vectors and text.

        :param line: Complete DGS record.
        :param header_map: Column names and indices.
        :return: Parsed source object.
        """
        parts: List[str] = split_dgs_line(line)
        obj: VisDefcrv = super().parse_line(line, header_map)
        obj.Position = parse_dgs_bounded_float_vector(parts, header_map, "Position", 4)
        obj.x_end = parse_dgs_bounded_float_vector(parts, header_map, "x_end", len(header_map))
        obj.y_end = parse_dgs_bounded_float_vector(parts, header_map, "y_end", len(header_map))
        obj.xy_org = parse_dgs_bounded_float_vector(parts, header_map, "xy_org", len(header_map))
        obj.Curves = parse_dgs_reference_vector(parts, header_map, "Curves")
        raw_FileName: str | None = dgs_get(parts, header_map, "FileName")
        if raw_FileName is not None and raw_FileName != "*":
            obj.FileName = raw_FileName
        else:
            pass
        return obj

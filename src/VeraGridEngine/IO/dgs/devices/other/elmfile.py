# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty

from typing import Any, Dict, List


from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement
from VeraGridEngine.IO.dgs.devices._parsing import dgs_get, parse_dgs_bounded_float_vector, parse_dgs_reference_vector, split_dgs_line



class ElmFile(DGSElement):
    """PowerFactory file-backed measurement and input settings."""

    __slots__ = ('ID', 'fold_id', 'loc_name', 'chr_name', 'for_name', 'dat_src', 'gnrl_modby', 'f_name', 'prim', 'iSchemeStatus', 'outserv', 'iopt_imp', 'approx', 'iopt_tini', 'tini', 'gnrl_modif', 'Variable', 'desc', 'root_id', 'results', "icol", "afac", "bfac", "object", "raw_pfd_payload")
    element_type = "ElmFile"
    properties_list = [
        DgsProperty("ID", "a:40", "ID", py_name="ID"),
        DgsProperty("fold_id", "p", "fold_id", py_name="fold_id"),
        DgsProperty("loc_name", "a:80", "loc_name", py_name="loc_name"),
        DgsProperty("chr_name", "a:40", "chr_name", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "for_name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "dat_src", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "gnrl_modby", py_name="gnrl_modby"),
        DgsProperty("f_name", "a:512", "f_name", py_name="f_name"),
        DgsProperty("prim", "a:24", "prim", py_name="prim"),
        DgsProperty("iSchemeStatus", "i", "iSchemeStatus", py_name="iSchemeStatus"),
        DgsProperty("outserv", "i", "outserv", py_name="outserv"),
        DgsProperty("iopt_imp", "i", "iopt_imp", py_name="iopt_imp"),
        DgsProperty("approx", "i", "approx", py_name="approx"),
        DgsProperty("iopt_tini", "i", "iopt_tini", py_name="iopt_tini"),
        DgsProperty("tini", "r", "tini", py_name="tini"),
        DgsProperty("gnrl_modif", "i", "gnrl_modif", py_name="gnrl_modif"),
        DgsProperty("Variable", "a:2048", "Variable", py_name="Variable"),
        DgsProperty("desc", "a:2048", "desc", py_name="desc"),
        DgsProperty("root_id", "p", "root_id", py_name="root_id"),
        DgsProperty("results", "p", "results", py_name="results"),
    ]

    def __init__(self) -> None:
        """Initialize file input settings.

        :return: None.
        """
        self.ID: str = ""
        self.fold_id: str | None = None
        self.loc_name: str = ""
        self.chr_name: str = ""
        self.for_name: str = ""
        self.dat_src: str = ""
        self.gnrl_modby: str = ""
        self.f_name: str = ""
        self.prim: str = ""
        self.iSchemeStatus: int = 0
        self.outserv: int = 0
        self.iopt_imp: int = 0
        self.approx: int = 0
        self.iopt_tini: int = 0
        self.tini: float = 0.0
        self.gnrl_modif: int = 0
        self.Variable: str = ""
        self.desc: str = ""
        self.root_id: str | None = None
        self.results: str | None = None
        self.icol: List[int | None] = list()
        self.afac: List[float | None] = list()
        self.bfac: List[float | None] = list()
        self.object: List[str | None] = list()
        self.raw_pfd_payload: bytes | None = None

    @classmethod
    def parse_line(cls, line: str, header_map: dict[str, int]) -> ElmFile:
        """Read measurement columns, scaling, text, and object links.

        :param line: Complete DGS record.
        :param header_map: Column names and indices.
        :return: Parsed file-backed element.
        """
        parts: List[str] = split_dgs_line(line)
        obj: ElmFile = super().parse_line(line, header_map)
        numeric_columns: List[float | None] = parse_dgs_bounded_float_vector(parts, header_map, "icol", len(header_map))
        obj.icol = [int(value) if value is not None and value.is_integer() else None for value in numeric_columns]
        obj.afac = parse_dgs_bounded_float_vector(parts, header_map, "afac", len(header_map))
        obj.bfac = parse_dgs_bounded_float_vector(parts, header_map, "bfac", len(header_map))
        obj.object = parse_dgs_reference_vector(parts, header_map, "object")
        raw_variable: str | None = dgs_get(parts, header_map, "Variable")
        raw_desc: str | None = dgs_get(parts, header_map, "desc")
        if raw_variable is not None and raw_variable != "*":
            obj.Variable = raw_variable
        else:
            pass
        if raw_desc is not None and raw_desc != "*":
            obj.desc = raw_desc
        else:
            pass
        return obj

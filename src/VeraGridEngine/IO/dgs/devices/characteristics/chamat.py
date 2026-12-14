# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty

from typing import Any, Dict, List


from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement
from VeraGridEngine.IO.dgs.devices._parsing import dgs_get, parse_dgs_real_matrix, parse_dgs_size, parse_dgs_string_vector, split_dgs_line



class ChaMat(DGSElement):
    """PowerFactory matrix characteristic and its row and column scales."""

    __slots__ = ("ID", "loc_name", "fold_id", "chr_name", "for_name", "dat_src", "gnrl_modby", "exponent",
                 "iSchemeStatus", "approx", "degree", "usage", "icolcha", "useExponent", "gnrl_modif",
                 "scalecol", "scalerow", "matrix", "typemetadata_version", "typemetadata_key",
                 "typemetadata_changeLog", "desc", "root_id", "matrix_SIZECOL", "raw_pfd_payload")
    element_type = "ChaMat"
    properties_list = [
        DgsProperty("ID", "a:40", "Object ID", py_name="ID"),
        DgsProperty("loc_name", "a:80", "Name", py_name="loc_name"),
        DgsProperty("fold_id", "p", "Parent", py_name="fold_id"),
        DgsProperty("chr_name", "a:40", "Description", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "Foreign name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "Data source", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "Last modifying user", py_name="gnrl_modby"),
        DgsProperty("exponent", "a:6", "Exponent", py_name="exponent"),
        DgsProperty("iSchemeStatus", "i", "Scheme status", py_name="iSchemeStatus"),
        DgsProperty("approx", "i", "Approximation", py_name="approx"),
        DgsProperty("degree", "i", "Polynomial degree", py_name="degree"),
        DgsProperty("usage", "i", "Usage", py_name="usage"),
        DgsProperty("icolcha", "i", "Characteristic column", py_name="icolcha"),
        DgsProperty("useExponent", "i", "Exponent option", py_name="useExponent"),
        DgsProperty("gnrl_modif", "i", "Modification timestamp", py_name="gnrl_modif"),
        DgsProperty("scalecol", "p", "Column scale", py_name="scalecol"),
        DgsProperty("scalerow", "p", "Row scale", py_name="scalerow"),
        DgsProperty("root_id", "p", "Source root", py_name="root_id", optional=True),
    ]

    def __init__(self) -> None:
        """Initialize matrix characteristic settings and scales.

        :return: None.
        """
        self.ID: str = ""
        self.loc_name: str = ""
        self.fold_id: str | None = None
        self.chr_name: str = ""
        self.for_name: str = ""
        self.dat_src: str = ""
        self.gnrl_modby: str = ""
        self.exponent: str = ""
        self.iSchemeStatus: int = 0
        self.approx: int = 0
        self.degree: int = 0
        self.usage: int = 0
        self.icolcha: int = 0
        self.useExponent: int = 0
        self.gnrl_modif: int = 0
        self.scalecol: str | None = None
        self.scalerow: str | None = None
        self.matrix: List[List[float | None]] = list()
        self.typemetadata_version: str = ""
        self.typemetadata_key: str = ""
        self.typemetadata_changeLog: str = ""
        self.desc: str = ""
        self.root_id: str | None = None
        self.matrix_SIZECOL: int = 0
        self.raw_pfd_payload: bytes | None = None

    @classmethod
    def parse_line(cls, line: str, header_map: dict[str, int]) -> ChaMat:
        """Read the matrix and its description/metadata lines.

        :param line: Complete DGS record.
        :param header_map: Column names and indices.
        :return: Parsed matrix characteristic.
        """
        parts: List[str] = split_dgs_line(line)
        obj: ChaMat = super().parse_line(line, header_map)
        rows: int = parse_dgs_size(dgs_get(parts, header_map, "matrix:SIZEROW"))
        columns: int = parse_dgs_size(dgs_get(parts, header_map, "matrix:SIZECOL"))
        if rows <= len(header_map) and columns <= len(header_map) and rows * columns <= len(header_map):
            obj.matrix_SIZECOL = columns
            obj.matrix = parse_dgs_real_matrix(parts, header_map, "matrix")
        else:
            pass
        version: str | None = parse_dgs_string_vector(parts, header_map, "typemetadata_version")
        key: str | None = parse_dgs_string_vector(parts, header_map, "typemetadata_key")
        log: str | None = parse_dgs_string_vector(parts, header_map, "typemetadata_changeLog")
        description: str | None = parse_dgs_string_vector(parts, header_map, "desc")
        if version is not None:
            obj.typemetadata_version = version
        else:
            pass
        if key is not None:
            obj.typemetadata_key = key
        else:
            pass
        if log is not None:
            obj.typemetadata_changeLog = log
        else:
            pass
        if description is not None:
            obj.desc = description
        else:
            pass
        return obj

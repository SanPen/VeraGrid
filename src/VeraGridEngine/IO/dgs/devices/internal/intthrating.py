# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsexactoptionalproperty import DgsExactOptionalProperty
from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty

from typing import Any, Dict, List


from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement
from VeraGridEngine.IO.dgs.devices._parsing import parse_dgs_bounded_float_vector, parse_dgs_real_matrix, parse_dgs_string_vector, split_dgs_line



class IntThrating(DGSElement):
    """PowerFactory thermal-rating table and its operating conditions."""

    __slots__ = ("ID", "loc_name", "fold_id", "chr_name", "for_name", "table_valid", "iopt_unit",
                 "optTa", "optWind", "optSolar", "PostRating", "PreRating", "preload", "duration",
                 "configTa", "configWind", "configSolar", "MyMatrix", "contRatMat", "pfd_desc",
                 "typemetadata_version", "typemetadata_key", "typemetadata_changeLog", "pfd_root_id",
                 "raw_pfd_payload", "dat_src", "gnrl_modby", "appr_modby", "iSchemeStatus",
                 "appr_status", "gnrl_modif", "appr_modif")
    element_type = "IntThrating"
    properties_list = [
        DgsProperty("ID", "a:40", "Unique identifier", py_name="ID"),
        DgsProperty("loc_name", "a:80", "Name", py_name="loc_name"),
        DgsProperty("fold_id", "p", "In Folder", py_name="fold_id"),
        DgsProperty("chr_name", "a:40", "Characteristic name", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "Foreign key", py_name="for_name"),
        DgsProperty("table_valid", "i", "Table valid", py_name="table_valid"),
        DgsProperty("iopt_unit", "i", "Unit option", py_name="iopt_unit"),
        DgsProperty("optTa", "i", "Ambient temperature option", py_name="optTa"),
        DgsProperty("optWind", "i", "Wind option", py_name="optWind"),
        DgsProperty("optSolar", "i", "Solar radiation option", py_name="optSolar"),
        DgsProperty("PostRating", "r", "Post-fault rating", py_name="PostRating"),
        DgsProperty("PreRating", "r", "Pre-fault rating", py_name="PreRating"),
        DgsProperty("root_id", "p", "Source root", py_name="pfd_root_id", optional=True),
        DgsExactOptionalProperty("dat_src", "a:6", "Stored IntThrating field dat_src", py_name="dat_src", optional=True),
        DgsExactOptionalProperty("gnrl_modby", "a:80", "Stored IntThrating field gnrl_modby", py_name="gnrl_modby", optional=True),
        DgsExactOptionalProperty("appr_modby", "a:80", "Stored IntThrating field appr_modby", py_name="appr_modby", optional=True),
        DgsExactOptionalProperty("iSchemeStatus", "i", "Stored IntThrating field iSchemeStatus", py_name="iSchemeStatus", optional=True),
        DgsExactOptionalProperty("appr_status", "i", "Stored IntThrating field appr_status", py_name="appr_status", optional=True),
        DgsExactOptionalProperty("gnrl_modif", "i", "Stored IntThrating field gnrl_modif", py_name="gnrl_modif", optional=True),
        DgsExactOptionalProperty("appr_modif", "i", "Stored IntThrating field appr_modif", py_name="appr_modif", optional=True),
    ]

    def __init__(self) -> None:
        """Initialize the scalar settings and retained source tables.

        :return: None.
        """
        self.ID: str = ""
        self.loc_name: str = ""
        self.fold_id: str = ""
        self.chr_name: str = ""
        self.for_name: str = ""
        self.table_valid: int = 0
        self.iopt_unit: int = 0
        self.optTa: int = 0
        self.optWind: int = 0
        self.optSolar: int = 0
        self.PostRating: float = 0.0
        self.PreRating: float = 0.0
        self.preload: List[float | None] = list()
        self.duration: List[float | None] = list()
        self.configTa: List[float | None] = list()
        self.configWind: List[float | None] = list()
        self.configSolar: List[float | None] = list()
        self.MyMatrix: List[List[float | None]] = list()
        self.contRatMat: List[List[float | None]] = list()
        self.pfd_desc: str = ""
        self.typemetadata_version: str = ""
        self.typemetadata_key: str = ""
        self.typemetadata_changeLog: str = ""
        self.pfd_root_id: str | None = None
        self.raw_pfd_payload: bytes | None = None
        self.dat_src: str | None = None
        self.gnrl_modby: str | None = None
        self.appr_modby: str | None = None
        self.iSchemeStatus: int | None = None
        self.appr_status: int | None = None
        self.gnrl_modif: int | None = None
        self.appr_modif: int | None = None

    @classmethod
    def parse_line(cls, line: str, header_map: dict[str, int]) -> "IntThrating":
        """Read the rating vectors, matrices and metadata from a DGS row.

        :param line: Raw DGS row.
        :param header_map: Column indices by attribute name.
        :return: Parsed thermal-rating object.
        """
        obj: IntThrating = super().parse_line(line, header_map)
        parts: List[str] = split_dgs_line(line)
        obj.preload = parse_dgs_bounded_float_vector(parts, header_map, "preload", len(header_map))
        obj.duration = parse_dgs_bounded_float_vector(parts, header_map, "duration", len(header_map))
        obj.configTa = parse_dgs_bounded_float_vector(parts, header_map, "configTa", len(header_map))
        obj.configWind = parse_dgs_bounded_float_vector(parts, header_map, "configWind", len(header_map))
        obj.configSolar = parse_dgs_bounded_float_vector(parts, header_map, "configSolar", len(header_map))
        obj.MyMatrix = parse_dgs_real_matrix(parts, header_map, "MyMatrix")
        obj.contRatMat = parse_dgs_real_matrix(parts, header_map, "contRatMat")
        obj.pfd_desc = parse_dgs_string_vector(parts, header_map, "desc") or ""
        obj.typemetadata_version = parse_dgs_string_vector(parts, header_map, "typemetadata_version") or ""
        obj.typemetadata_key = parse_dgs_string_vector(parts, header_map, "typemetadata_key") or ""
        obj.typemetadata_changeLog = parse_dgs_string_vector(parts, header_map, "typemetadata_changeLog") or ""
        return obj

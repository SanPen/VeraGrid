# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty

from typing import Any, Dict, List


from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement
from VeraGridEngine.IO.dgs.devices._parsing import dgs_get, infer_dgs_vector_size, parse_dgs_size, parse_dgs_string_vector, split_dgs_line



class TypRelay(DGSElement):
    """PowerFactory relay type and its ordered block and type references."""

    __slots__ = ("ID", "loc_name", "fold_id", "chr_name", "for_name", "dat_src", "gnrl_modby", "intVersion",
                 "manuf", "appr_modby", "iSchemeStatus", "cat_curr", "cat_dist", "cat_diff", "cat_volt",
                 "cat_freq", "category", "iRangeUnit", "appr_status", "gnrl_modif", "appr_modif", "typ_id",
                 "doc_id", "typemetadata_version", "typemetadata_key", "typemetadata_changeLog", "sCopyright",
                 "desc", "pblk", "ptyp")
    element_type = "TypRelay"
    properties_list = [
        DgsProperty("ID", "a:40", "Object ID", py_name="ID"),
        DgsProperty("loc_name", "a:80", "Name", py_name="loc_name"),
        DgsProperty("fold_id", "p", "Parent", py_name="fold_id"),
        DgsProperty("chr_name", "a:40", "Description", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "Foreign name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "Data source", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "Last modifying user", py_name="gnrl_modby"),
        DgsProperty("intVersion", "a:40", "Internal version", py_name="intVersion"),
        DgsProperty("manuf", "a:40", "Manufacturer", py_name="manuf"),
        DgsProperty("appr_modby", "a:80", "Approving user", py_name="appr_modby"),
        DgsProperty("iSchemeStatus", "i", "Scheme status", py_name="iSchemeStatus"),
        DgsProperty("cat_curr", "i", "Current protection category", py_name="cat_curr"),
        DgsProperty("cat_dist", "i", "Distance protection category", py_name="cat_dist"),
        DgsProperty("cat_diff", "i", "Differential protection category", py_name="cat_diff"),
        DgsProperty("cat_volt", "i", "Voltage protection category", py_name="cat_volt"),
        DgsProperty("cat_freq", "i", "Frequency protection category", py_name="cat_freq"),
        DgsProperty("category", "i", "Category", py_name="category"),
        DgsProperty("iRangeUnit", "i", "Range unit", py_name="iRangeUnit"),
        DgsProperty("appr_status", "i", "Approval status", py_name="appr_status"),
        DgsProperty("gnrl_modif", "i", "Modification timestamp", py_name="gnrl_modif"),
        DgsProperty("appr_modif", "i", "Approval timestamp", py_name="appr_modif"),
        DgsProperty("typ_id", "p", "Base type", py_name="typ_id"),
        DgsProperty("doc_id", "p", "Documentation", py_name="doc_id"),
    ]

    def __init__(self) -> None:
        """Initialize relay type fields and ordered references.

        :return: None.
        """
        self.ID: str = ""
        self.loc_name: str = ""
        self.fold_id: str | None = None
        self.chr_name: str = ""
        self.for_name: str = ""
        self.dat_src: str = ""
        self.gnrl_modby: str = ""
        self.intVersion: str = ""
        self.manuf: str = ""
        self.appr_modby: str = ""
        self.iSchemeStatus: int = 0
        self.cat_curr: int = 0
        self.cat_dist: int = 0
        self.cat_diff: int = 0
        self.cat_volt: int = 0
        self.cat_freq: int = 0
        self.category: int = 0
        self.iRangeUnit: int = 0
        self.appr_status: int = 0
        self.gnrl_modif: int = 0
        self.appr_modif: int = 0
        self.typ_id: str | None = None
        self.doc_id: str | None = None
        self.typemetadata_version: str = ""
        self.typemetadata_key: str = ""
        self.typemetadata_changeLog: str = ""
        self.sCopyright: str | None = None
        self.desc: str = ""
        self.pblk: List[str | None] = list()
        self.ptyp: List[str | None] = list()

    @classmethod
    def parse_line(cls, line: str, header_map: dict[str, int]) -> TypRelay:
        """Read relay metadata and reference vectors.

        :param line: Complete DGS record.
        :param header_map: Column names and indices.
        :return: Parsed relay type.
        """
        parts: List[str] = split_dgs_line(line)
        obj: TypRelay = super().parse_line(line, header_map)
        for name in ("typemetadata_version", "typemetadata_key", "typemetadata_changeLog", "sCopyright", "desc"):
            value: str | None = parse_dgs_string_vector(parts, header_map, name)
            if name == "sCopyright" and dgs_get(parts, header_map, "sCopyright:SIZEROW") == "*":
                value = None
            else:
                pass
            if value is not None:
                if name == "typemetadata_version":
                    obj.typemetadata_version = value
                elif name == "typemetadata_key":
                    obj.typemetadata_key = value
                elif name == "typemetadata_changeLog":
                    obj.typemetadata_changeLog = value
                elif name == "sCopyright":
                    obj.sCopyright = value
                else:
                    obj.desc = value
            else:
                pass
        for name in ("pblk", "ptyp"):
            raw_size: str | None = dgs_get(parts, header_map, f"{name}:SIZEROW")
            if raw_size is None or raw_size.strip() in {"", "*"}:
                size: int = infer_dgs_vector_size(header_map, name)
            else:
                size = parse_dgs_size(raw_size)
            if size <= len(header_map) and infer_dgs_vector_size(header_map, name) <= len(header_map):
                values: List[str | None] = list()
                for index in range(size):
                    raw: str | None = dgs_get(parts, header_map, f"{name}:{index}")
                    values.append(raw.strip() if raw is not None and raw.strip() not in {"", "*"} else None)
                if name == "pblk":
                    obj.pblk = values
                else:
                    obj.ptyp = values
            else:
                pass
        return obj

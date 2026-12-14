# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty

from typing import Any, Dict, List


from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement
from VeraGridEngine.IO.dgs.devices._parsing import parse_dgs_string_vector, split_dgs_line



class TypBar(DGSElement):
    """PowerFactory TypBar electrical type or characteristic."""

    __slots__ = ('ID', 'loc_name', 'chr_name', 'for_name', 'dat_src', 'gnrl_modby', 'manuf', 'appr_modby', 'iSchemeStatus', 'appr_status', 'uknom', 'Ithlim', 'Iplim', 'Tkr', 'Ir', 'gnrl_modif', 'appr_modif', 'fold_id', 'root_id', 'doc_id', 'pStoch', 'typemetadata_version', 'typemetadata_key', 'typemetadata_changeLog', 'desc')
    element_type = "TypBar"
    properties_list = [
        DgsProperty("ID", "a:40", "ID", py_name="ID"),
        DgsProperty("loc_name", "a:80", "loc_name", py_name="loc_name"),
        DgsProperty("chr_name", "a:40", "chr_name", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "for_name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "dat_src", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "gnrl_modby", py_name="gnrl_modby"),
        DgsProperty("manuf", "a:40", "manuf", py_name="manuf"),
        DgsProperty("appr_modby", "a:80", "appr_modby", py_name="appr_modby"),
        DgsProperty("iSchemeStatus", "i", "iSchemeStatus", py_name="iSchemeStatus"),
        DgsProperty("appr_status", "i", "appr_status", py_name="appr_status"),
        DgsProperty("uknom", "r", "uknom", py_name="uknom"),
        DgsProperty("Ithlim", "r", "Ithlim", py_name="Ithlim"),
        DgsProperty("Iplim", "r", "Iplim", py_name="Iplim"),
        DgsProperty("Tkr", "r", "Tkr", py_name="Tkr"),
        DgsProperty("Ir", "r", "Ir", py_name="Ir"),
        DgsProperty("gnrl_modif", "i", "gnrl_modif", py_name="gnrl_modif"),
        DgsProperty("appr_modif", "i", "appr_modif", py_name="appr_modif"),
        DgsProperty("fold_id", "p", "fold_id", py_name="fold_id"),
        DgsProperty("root_id", "p", "root_id", py_name="root_id"),
        DgsProperty("doc_id", "p", "doc_id", py_name="doc_id"),
        DgsProperty("pStoch", "p", "pStoch", py_name="pStoch"),
    ]

    def __init__(self) -> None:
        """Initialize TypBar fields.

        :return: None.
        """
        self.ID: str = ""
        self.loc_name: str = ""
        self.chr_name: str = ""
        self.for_name: str = ""
        self.dat_src: str = ""
        self.gnrl_modby: str = ""
        self.manuf: str = ""
        self.appr_modby: str = ""
        self.iSchemeStatus: int = 0
        self.appr_status: int = 0
        self.uknom: float = 0.0
        self.Ithlim: float = 0.0
        self.Iplim: float = 0.0
        self.Tkr: float = 0.0
        self.Ir: float = 0.0
        self.gnrl_modif: int = 0
        self.appr_modif: int = 0
        self.fold_id: str | None = None
        self.root_id: str | None = None
        self.doc_id: str | None = None
        self.pStoch: str | None = None
        self.typemetadata_version: str = ""
        self.typemetadata_key: str = ""
        self.typemetadata_changeLog: str = ""
        self.desc: str = ""

    @classmethod
    def parse_line(cls, line: str, header_map: dict[str, int]) -> TypBar:
        """Parse characteristic metadata and optional tap values.

        :param line: DGS record.
        :param header_map: Column names and their indices.
        :return: Parsed type or characteristic.
        """
        parts: List[str] = split_dgs_line(line)
        obj: TypBar = super().parse_line(line, header_map)
        typemetadata_version_text: str | None = parse_dgs_string_vector(parts, header_map, "typemetadata_version")
        if typemetadata_version_text is not None:
            obj.typemetadata_version = typemetadata_version_text
        else:
            pass
        typemetadata_key_text: str | None = parse_dgs_string_vector(parts, header_map, "typemetadata_key")
        if typemetadata_key_text is not None:
            obj.typemetadata_key = typemetadata_key_text
        else:
            pass
        typemetadata_changeLog_text: str | None = parse_dgs_string_vector(parts, header_map, "typemetadata_changeLog")
        if typemetadata_changeLog_text is not None:
            obj.typemetadata_changeLog = typemetadata_changeLog_text
        else:
            pass
        desc_text: str | None = parse_dgs_string_vector(parts, header_map, "desc")
        if desc_text is not None:
            obj.desc = desc_text
        else:
            pass
        return obj

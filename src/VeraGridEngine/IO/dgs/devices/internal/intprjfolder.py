# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty

from typing import Any, Dict, List


from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement
from VeraGridEngine.IO.dgs.devices._parsing import parse_dgs_string_vector, split_dgs_line



class IntPrjfolder(DGSElement):
    """PowerFactory project folder and its hierarchy settings."""

    __slots__ = ("ID", "loc_name", "fold_id", "chr_name", "for_name", "dat_src", "gnrl_modby", "iopt_typ",
                 "filter", "iopt_icon", "iSchemeStatus", "share", "recnetdatonly", "gnrl_modif", "dat_date",
                 "root_id", "desc", "raw_pfd_payload")
    element_type = "IntPrjfolder"
    properties_list = [
        DgsProperty("ID", "a:40", "Object identifier", py_name="ID"),
        DgsProperty("loc_name", "a:80", "Name", py_name="loc_name"),
        DgsProperty("fold_id", "p", "Parent", py_name="fold_id"),
        DgsProperty("chr_name", "a:40", "Description", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "Foreign name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "Data source", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "Last modifying user", py_name="gnrl_modby"),
        DgsProperty("iopt_typ", "a:12", "Folder type", py_name="iopt_typ"),
        DgsProperty("filter", "a:80", "Folder filter", py_name="filter"),
        DgsProperty("iopt_icon", "a:12", "Folder icon", py_name="iopt_icon"),
        DgsProperty("iSchemeStatus", "i", "Scheme status", py_name="iSchemeStatus"),
        DgsProperty("share", "i", "Sharing option", py_name="share"),
        DgsProperty("recnetdatonly", "i", "Network data option", py_name="recnetdatonly"),
        DgsProperty("gnrl_modif", "i", "Modification timestamp", py_name="gnrl_modif"),
        DgsProperty("dat_date", "i", "Data timestamp", py_name="dat_date"),
        DgsProperty("root_id", "p", "Source root", py_name="root_id"),
    ]

    def __init__(self) -> None:
        """Initialize project folder attributes.

        :return: None.
        """
        self.ID: str = ""
        self.loc_name: str = ""
        self.fold_id: str | None = None
        self.chr_name: str = ""
        self.for_name: str = ""
        self.dat_src: str = ""
        self.gnrl_modby: str = ""
        self.iopt_typ: str = ""
        self.filter: str = ""
        self.iopt_icon: str = ""
        self.iSchemeStatus: int = 0
        self.share: int = 0
        self.recnetdatonly: int = 0
        self.gnrl_modif: int = 0
        self.dat_date: int = 0
        self.root_id: str | None = None
        self.desc: str = ""
        self.raw_pfd_payload: bytes | None = None

    @classmethod
    def parse_line(cls, line: str, header_map: dict[str, int]) -> IntPrjfolder:
        """Read project folder data and its description lines.

        :param line: Complete DGS record.
        :param header_map: Column names and indices.
        :return: Parsed project folder.
        """
        parts: List[str] = split_dgs_line(line)
        obj: IntPrjfolder = super().parse_line(line, header_map)
        obj.desc = parse_dgs_string_vector(parts, header_map, "desc") or ""
        return obj

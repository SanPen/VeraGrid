# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty

from typing import Any, Dict, List


from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement
from VeraGridEngine.IO.dgs.devices._parsing import parse_dgs_reference_vector, parse_dgs_string_vector, split_dgs_line



class IntRunarrange(DGSElement):
    """PowerFactory running arrangement and stored switch states."""

    __slots__ = ("ID", "loc_name", "fold_id", "root_id", "chr_name", "for_name", "dat_src", "gnrl_modby",
                 "appr_modby", "iSchemeStatus", "appr_status", "gnrl_modif", "appr_modif", "iEndTime",
                 "iStartTime", "pSubstat", "desc", "pOpd", "pOpd_on_off", "pOpd_label")
    element_type = "IntRunarrange"
    properties_list = [
        DgsProperty("ID", "a:40", "Object ID", py_name="ID"),
        DgsProperty("loc_name", "a:80", "Name", py_name="loc_name"),
        DgsProperty("fold_id", "p", "Parent", py_name="fold_id"),
        DgsProperty("root_id", "p", "Source object", py_name="root_id"),
        DgsProperty("chr_name", "a:40", "Characteristic name", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "Foreign name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "Data source", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "Last modifying user", py_name="gnrl_modby"),
        DgsProperty("appr_modby", "a:80", "Approving user", py_name="appr_modby"),
        DgsProperty("iSchemeStatus", "i", "Scheme status", py_name="iSchemeStatus"),
        DgsProperty("appr_status", "i", "Approval status", py_name="appr_status"),
        DgsProperty("gnrl_modif", "i", "Modification timestamp", py_name="gnrl_modif"),
        DgsProperty("appr_modif", "i", "Approval timestamp", py_name="appr_modif"),
        DgsProperty("iEndTime", "i", "End timestamp", py_name="iEndTime"),
        DgsProperty("iStartTime", "i", "Start timestamp", py_name="iStartTime"),
        DgsProperty("pSubstat", "p", "Substation", py_name="pSubstat"),
    ]

    def __init__(self) -> None:
        """Initialize arrangement metadata and switch rows.

        :return: None.
        """
        self.ID: str = ""
        self.loc_name: str = ""
        self.fold_id: str | None = None
        self.root_id: str | None = None
        self.chr_name: str = ""
        self.for_name: str = ""
        self.dat_src: str = ""
        self.gnrl_modby: str = ""
        self.appr_modby: str = ""
        self.iSchemeStatus: int = 0
        self.appr_status: int = 0
        self.gnrl_modif: int = 0
        self.appr_modif: int = 0
        self.iEndTime: int = 0
        self.iStartTime: int = 0
        self.pSubstat: str | None = None
        self.desc: str = ""
        self.pOpd: List[str | None] = list()
        self.pOpd_on_off: List[int] = list()
        self.pOpd_label: str = ""

    @classmethod
    def parse_line(cls, line: str, header_map: dict[str, int]) -> IntRunarrange:
        """Parse the description and stored switch references.

        :param line: DGS record.
        :param header_map: Column names and indices.
        :return: Parsed arrangement.
        """
        parts: List[str] = split_dgs_line(line)
        obj: IntRunarrange = super().parse_line(line, header_map)
        desc: str | None = parse_dgs_string_vector(parts, header_map, "desc")
        if desc is not None:
            obj.desc = desc
        else:
            pass
        obj.pOpd = parse_dgs_reference_vector(parts, header_map, "pOpd")
        return obj

# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty

from typing import Any, Dict, List


from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement
from VeraGridEngine.IO.dgs.devices._parsing import parse_dgs_string_vector, split_dgs_line



class IntScheme(DGSElement):
    """PowerFactory planning scheme and its validity period."""

    __slots__ = ("ID", "loc_name", "fold_id", "root_id", "chr_name", "for_name", "dat_src", "gnrl_modby",
                 "iSchemeStatus", "icolor", "iValPeriod", "gnrl_modif", "iStartTime", "iEndTime", "desc", "sRepres")
    element_type = "IntScheme"
    properties_list = [
        DgsProperty("ID", "a:40", "Object ID", py_name="ID"),
        DgsProperty("loc_name", "a:80", "Name", py_name="loc_name"),
        DgsProperty("fold_id", "p", "Parent", py_name="fold_id"),
        DgsProperty("root_id", "p", "Source object", py_name="root_id"),
        DgsProperty("chr_name", "a:40", "Description", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "Foreign name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "Data source", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "Last modifying user", py_name="gnrl_modby"),
        DgsProperty("iSchemeStatus", "i", "Scheme status", py_name="iSchemeStatus"),
        DgsProperty("icolor", "i", "Colour", py_name="icolor"),
        DgsProperty("iValPeriod", "i", "Validity-period option", py_name="iValPeriod"),
        DgsProperty("gnrl_modif", "i", "Modification timestamp", py_name="gnrl_modif"),
        DgsProperty("iStartTime", "i", "Start timestamp", py_name="iStartTime"),
        DgsProperty("iEndTime", "i", "End timestamp", py_name="iEndTime"),
    ]

    def __init__(self) -> None:
        """Initialize planning scheme fields.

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
        self.iSchemeStatus: int = 0
        self.icolor: int = 0
        self.iValPeriod: int = 0
        self.gnrl_modif: int = 0
        self.iStartTime: int = 0
        self.iEndTime: int = 0
        self.desc: str = ""
        self.sRepres: str = ""

    @classmethod
    def parse_line(cls, line: str, header_map: dict[str, int]) -> IntScheme:
        """Read scheme description and representation text.

        :param line: Complete DGS record.
        :param header_map: Column names and indices.
        :return: Parsed scheme.
        """
        parts: List[str] = split_dgs_line(line)
        obj: IntScheme = super().parse_line(line, header_map)
        description: str | None = parse_dgs_string_vector(parts, header_map, "desc")
        representation: str | None = parse_dgs_string_vector(parts, header_map, "sRepres")
        if description is not None:
            obj.desc = description
        else:
            pass
        if representation is not None:
            obj.sRepres = representation
        else:
            pass
        return obj

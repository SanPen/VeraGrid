# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty

from typing import Any, Dict, List


from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement
from VeraGridEngine.IO.dgs.devices._parsing import parse_dgs_float_vector, parse_dgs_string_vector, split_dgs_line



class TriFreq(DGSElement):
    """PowerFactory frequency scale and its ordered values."""

    __slots__ = ("ID", "loc_name", "fold_id", "chr_name", "for_name", "dat_src", "gnrl_modby",
                 "iSchemeStatus", "gnrl_modif", "root_id", "scale", "desc", "raw_pfd_payload")
    element_type = "TriFreq"
    properties_list = [
        DgsProperty("ID", "a:40", "Object identifier", py_name="ID"),
        DgsProperty("loc_name", "a:80", "Name", py_name="loc_name"),
        DgsProperty("fold_id", "p", "Parent", py_name="fold_id"),
        DgsProperty("chr_name", "a:40", "Description", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "Foreign name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "Data source", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "Last modifying user", py_name="gnrl_modby"),
        DgsProperty("iSchemeStatus", "i", "Scheme status", py_name="iSchemeStatus"),
        DgsProperty("gnrl_modif", "i", "Modification timestamp", py_name="gnrl_modif"),
        DgsProperty("root_id", "p", "Source root", py_name="root_id"),
    ]

    def __init__(self) -> None:
        """Initialize the frequency scale.

        :return: None.
        """
        self.ID: str = ""
        self.loc_name: str = ""
        self.fold_id: str | None = None
        self.chr_name: str = ""
        self.for_name: str = ""
        self.dat_src: str = ""
        self.gnrl_modby: str = ""
        self.iSchemeStatus: int = 0
        self.gnrl_modif: int = 0
        self.root_id: str | None = None
        self.scale: List[float | None] = list()
        self.desc: str = ""
        self.raw_pfd_payload: bytes | None = None

    @classmethod
    def parse_line(cls, line: str, header_map: dict[str, int]) -> TriFreq:
        """Read scale values and description.

        :param line: Complete DGS record.
        :param header_map: Column names and indices.
        :return: Parsed frequency scale.
        """
        parts: List[str] = split_dgs_line(line)
        obj: TriFreq = super().parse_line(line, header_map)
        obj.scale = parse_dgs_float_vector(parts, header_map, "scale")
        obj.desc = parse_dgs_string_vector(parts, header_map, "desc") or ""
        return obj

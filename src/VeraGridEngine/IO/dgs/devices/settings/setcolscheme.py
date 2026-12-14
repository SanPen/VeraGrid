# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty

from typing import Any, Dict, List


from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement
from VeraGridEngine.IO.dgs.devices._parsing import dgs_get, parse_dgs_bounded_float_vector, parse_dgs_reference_vector, split_dgs_line



class SetColscheme(DGSElement):
    """PowerFactory diagram colouring scheme."""

    __slots__ = ('ID', 'fold_id', 'loc_name', 'chr_name', 'for_name', 'dat_src', 'gnrl_modby', 'appr_modby', 'iSchemeStatus', 'appr_status', 'gnrl_modif', 'appr_modif', 'desc', 'root_id', "energizing", "alarm", "colouring", "udefColouring", "raw_pfd_payload")
    element_type = "SetColscheme"
    properties_list = [
        DgsProperty("ID", "a:40", "ID", py_name="ID"),
        DgsProperty("fold_id", "p", "fold_id", py_name="fold_id"),
        DgsProperty("loc_name", "a:80", "loc_name", py_name="loc_name"),
        DgsProperty("chr_name", "a:40", "chr_name", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "for_name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "dat_src", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "gnrl_modby", py_name="gnrl_modby"),
        DgsProperty("appr_modby", "a:80", "appr_modby", py_name="appr_modby"),
        DgsProperty("iSchemeStatus", "i", "iSchemeStatus", py_name="iSchemeStatus"),
        DgsProperty("appr_status", "i", "appr_status", py_name="appr_status"),
        DgsProperty("gnrl_modif", "i", "gnrl_modif", py_name="gnrl_modif"),
        DgsProperty("appr_modif", "i", "appr_modif", py_name="appr_modif"),
        DgsProperty("desc", "a:2048", "desc", py_name="desc"),
        DgsProperty("root_id", "p", "root_id", py_name="root_id"),
    ]

    def __init__(self) -> None:
        """Initialize colouring scheme.

        :return: None.
        """
        self.ID: str = ""
        self.fold_id: str | None = None
        self.loc_name: str = ""
        self.chr_name: str = ""
        self.for_name: str = ""
        self.dat_src: str = ""
        self.gnrl_modby: str = ""
        self.appr_modby: str = ""
        self.iSchemeStatus: int = 0
        self.appr_status: int = 0
        self.gnrl_modif: int = 0
        self.appr_modif: int = 0
        self.desc: str = ""
        self.root_id: str | None = None
        self.energizing: List[int | None] = list()
        self.alarm: List[int | None] = list()
        self.colouring: List[int | None] = list()
        self.udefColouring: List[str | None] = list()
        self.raw_pfd_payload: bytes | None = None

    @classmethod
    def parse_line(cls, line: str, header_map: dict[str, int]) -> SetColscheme:
        """Read colour arrays, description and references.

        :param line: Complete DGS record.
        :param header_map: Column names and indices.
        :return: Parsed colouring scheme.
        """
        parts: List[str] = split_dgs_line(line)
        obj: SetColscheme = super().parse_line(line, header_map)
        energizing_values: List[float | None] = parse_dgs_bounded_float_vector(parts, header_map, "energizing", len(header_map))
        obj.energizing = [int(value) if value is not None and value.is_integer() else None for value in energizing_values]
        alarm_values: List[float | None] = parse_dgs_bounded_float_vector(parts, header_map, "alarm", len(header_map))
        obj.alarm = [int(value) if value is not None and value.is_integer() else None for value in alarm_values]
        colouring_values: List[float | None] = parse_dgs_bounded_float_vector(parts, header_map, "colouring", len(header_map))
        obj.colouring = [int(value) if value is not None and value.is_integer() else None for value in colouring_values]
        obj.udefColouring = parse_dgs_reference_vector(parts, header_map, "udefColouring")
        raw_desc: str | None = dgs_get(parts, header_map, "desc")
        if raw_desc is not None and raw_desc != "*":
            obj.desc = raw_desc
        else:
            pass
        return obj

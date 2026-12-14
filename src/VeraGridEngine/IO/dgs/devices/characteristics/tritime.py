# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty

from typing import Any, Dict, List


from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement
from VeraGridEngine.IO.dgs.devices._parsing import dgs_get, parse_dgs_bounded_float_vector, parse_dgs_text_array, split_dgs_line



class TriTime(DGSElement):
    """PowerFactory time scale and its UTC labels."""

    __slots__ = ("ID", "fold_id", "loc_name", "chr_name", "for_name", "dat_src", "gnrl_modby",
                 "iSchemeStatus", "unit", "gnrl_modif", "desc", "formatUTC", "root_id", "scale", "scaleUTC", "raw_pfd_payload")
    element_type = "TriTime"
    pfd_field_kinds = [("loc_name", 200), ("chr_name", 200), ("for_name", 200), ("dat_src", 200),
                       ("gnrl_modby", 200), ("iSchemeStatus", 101), ("unit", 101), ("gnrl_modif", 104),
                       ("scale", 300), ("desc", 302), ("scaleUTC", 306), ("formatUTC", 307),
                       ("dataExtBlob", 303), ("root_id", 400), ("fold_id", 400), ("charact", 500)]
    properties_list = [DgsProperty("ID", "a:40", "ID", py_name="ID"),
                       DgsProperty("fold_id", "p", "fold_id", py_name="fold_id"),
                       DgsProperty("loc_name", "a:80", "loc_name", py_name="loc_name"),
                       DgsProperty("chr_name", "a:40", "chr_name", py_name="chr_name"),
                       DgsProperty("for_name", "a:100", "for_name", py_name="for_name"),
                       DgsProperty("dat_src", "a:6", "dat_src", py_name="dat_src"),
                       DgsProperty("gnrl_modby", "a:80", "gnrl_modby", py_name="gnrl_modby"),
                       DgsProperty("iSchemeStatus", "i", "iSchemeStatus", py_name="iSchemeStatus"),
                       DgsProperty("unit", "i", "unit", py_name="unit"),
                       DgsProperty("gnrl_modif", "i", "gnrl_modif", py_name="gnrl_modif"),
                       DgsProperty("desc", "a:2048", "desc", py_name="desc"),
                       DgsProperty("formatUTC", "a:2048", "formatUTC", py_name="formatUTC"),
                       DgsProperty("root_id", "p", "root_id", py_name="root_id")]

    def __init__(self) -> None:
        """Initialize the source scale and labels.

        :return: None.
        """
        self.ID: str = ""
        self.fold_id: str | None = None
        self.loc_name: str = ""
        self.chr_name: str = ""
        self.for_name: str = ""
        self.dat_src: str = ""
        self.gnrl_modby: str = ""
        self.iSchemeStatus: int = 0
        self.unit: int = 0
        self.gnrl_modif: int = 0
        self.desc: str = ""
        self.formatUTC: str = ""
        self.root_id: str | None = None
        self.scale: List[float | None] = list()
        self.scaleUTC: List[str] = list()
        self.raw_pfd_payload: bytes | None = None

    @classmethod
    def parse_line(cls, line: str, header_map: dict[str, int]) -> TriTime:
        """Read numerical values, UTC labels and untrimmed text.

        :param line: DGS record.
        :param header_map: Column names and indices.
        :return: Parsed time scale.
        """
        parts: List[str] = split_dgs_line(line)
        obj: TriTime = super().parse_line(line, header_map)
        obj.scale = parse_dgs_bounded_float_vector(parts, header_map, "scale", len(header_map))
        obj.scaleUTC = parse_dgs_text_array(parts, header_map, "scaleUTC")
        for name in ("desc", "formatUTC"):
            raw: str | None = dgs_get(parts, header_map, name)
            if raw is not None and raw != "*":
                if name == "desc":
                    obj.desc = raw
                else:
                    obj.formatUTC = raw
            else:
                pass
        return obj

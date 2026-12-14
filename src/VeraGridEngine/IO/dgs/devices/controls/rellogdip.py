# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty

from typing import Any, Dict, List


from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement
from VeraGridEngine.IO.dgs.devices._parsing import dgs_get, infer_dgs_vector_size, parse_dgs_float_vector, parse_dgs_size, parse_dgs_string_vector, split_dgs_line



class RelLogdip(DGSElement):
    """PowerFactory DIP-switch logic element."""

    __slots__ = ("ID", "loc_name", "fold_id", "chr_name", "for_name", "dat_src", "gnrl_modby", "aDipset",
                 "iSchemeStatus", "outserv", "gnrl_modif", "typ_id", "iout", "pSwitch", "sTripsig", "sLogic")
    element_type = "RelLogdip"
    properties_list = [
        DgsProperty("ID", "a:40", "Object ID", py_name="ID"),
        DgsProperty("loc_name", "a:80", "Name", py_name="loc_name"),
        DgsProperty("fold_id", "p", "Parent", py_name="fold_id"),
        DgsProperty("chr_name", "a:40", "Description", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "Foreign name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "Data source", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "Last modifying user", py_name="gnrl_modby"),
        DgsProperty("aDipset", "a:64", "DIP-switch setting", py_name="aDipset"),
        DgsProperty("iSchemeStatus", "i", "Scheme status", py_name="iSchemeStatus"),
        DgsProperty("outserv", "i", "Out of service", py_name="outserv"),
        DgsProperty("gnrl_modif", "i", "Modification timestamp", py_name="gnrl_modif"),
        DgsProperty("typ_id", "p", "Logic type", py_name="typ_id"),
    ]

    def __init__(self) -> None:
        """Initialize the logic settings and ordered outputs.

        :return: None.
        """
        self.ID: str = ""
        self.loc_name: str = ""
        self.fold_id: str | None = None
        self.chr_name: str = ""
        self.for_name: str = ""
        self.dat_src: str = ""
        self.gnrl_modby: str = ""
        self.aDipset: str = ""
        self.iSchemeStatus: int = 0
        self.outserv: int = 0
        self.gnrl_modif: int = 0
        self.typ_id: str | None = None
        self.iout: List[float | None] = list()
        self.pSwitch: List[str | None] = list()
        self.sTripsig: str = ""
        self.sLogic: str = ""

    @classmethod
    def parse_line(cls, line: str, header_map: dict[str, int]) -> RelLogdip:
        """Read logic text and output vectors without losing empty slots.

        :param line: Complete DGS record.
        :param header_map: Column names and indices.
        :return: Parsed logic element.
        """
        parts: List[str] = split_dgs_line(line)
        obj: RelLogdip = super().parse_line(line, header_map)
        trips: str | None = parse_dgs_string_vector(parts, header_map, "sTripsig")
        logic: str | None = parse_dgs_string_vector(parts, header_map, "sLogic")
        if trips is not None:
            obj.sTripsig = trips
        else:
            pass
        if logic is not None:
            obj.sLogic = logic
        else:
            pass
        for name in ("iout", "pSwitch"):
            raw_size: str | None = dgs_get(parts, header_map, f"{name}:SIZEROW")
            if raw_size is None or raw_size.strip() in {"", "*"}:
                size: int = infer_dgs_vector_size(header_map, name)
            else:
                size = parse_dgs_size(raw_size)
            if size <= len(header_map) and infer_dgs_vector_size(header_map, name) <= len(header_map):
                if name == "iout":
                    obj.iout = parse_dgs_float_vector(parts, header_map, name)
                else:
                    for index in range(size):
                        reference: str | None = dgs_get(parts, header_map, f"pSwitch:{index}")
                        obj.pSwitch.append(reference.strip() if reference is not None and
                                           reference.strip() not in {"", "*"} else None)
            else:
                pass
        return obj

# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsexactoptionalproperty import DgsExactOptionalProperty
from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty

from typing import Any, Dict, List


from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement
from VeraGridEngine.IO.dgs.devices._parsing import dgs_get, infer_dgs_vector_size, parse_dgs_float_vector, parse_dgs_size, split_dgs_line



class RelLogic(DGSElement):
    """PowerFactory protection logic element."""

    __slots__ = ("ID", "loc_name", "fold_id", "chr_name", "for_name", "outserv", "typ_id", "iout", "pSwitch",
        "dat_src",
        "gnrl_modby",
        "iSchemeStatus",
        "gnrl_modif",
        "root_id",
    )
    element_type = "RelLogic"
    properties_list = [
        DgsProperty("ID", "a:40", "Object ID", py_name="ID"),
        DgsProperty("loc_name", "a:80", "Name", py_name="loc_name"),
        DgsProperty("fold_id", "p", "Parent", py_name="fold_id"),
        DgsProperty("chr_name", "a:40", "Description", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "Foreign name", py_name="for_name"),
        DgsProperty("outserv", "i", "Out of service", py_name="outserv"),
        DgsProperty("typ_id", "p", "Logic type", py_name="typ_id"),
        DgsExactOptionalProperty("dat_src", "a:6", "Stored RelLogic field dat_src", py_name="dat_src", optional=True),
        DgsExactOptionalProperty("gnrl_modby", "a:80", "Stored RelLogic field gnrl_modby", py_name="gnrl_modby", optional=True),
        DgsExactOptionalProperty("iSchemeStatus", "i", "Stored RelLogic field iSchemeStatus", py_name="iSchemeStatus", optional=True),
        DgsExactOptionalProperty("gnrl_modif", "i", "Stored RelLogic field gnrl_modif", py_name="gnrl_modif", optional=True),
        DgsProperty("root_id", "p", "Stored RelLogic reference root_id", py_name="root_id", optional=True),
    ]

    def __init__(self) -> None:
        """Initialize the logic output and switch references.

        :return: None.
        """
        self.ID: str = ""
        self.loc_name: str = ""
        self.fold_id: str = ""
        self.chr_name: str = ""
        self.for_name: str = ""
        self.outserv: int = 0
        self.typ_id: str = ""
        self.iout: List[float | None] = list()
        self.pSwitch: List[str | None] = list()
        self.dat_src: str | None = None
        self.gnrl_modby: str | None = None
        self.iSchemeStatus: int | None = None
        self.gnrl_modif: int | None = None
        self.root_id: str | None = None

    @classmethod
    def parse_line(cls, line: str, header_map: dict[str, int]) -> RelLogic:
        """Parse logic outputs and retain empty switch-reference slots.

        :param line: DGS record.
        :param header_map: Column names and their indices.
        :return: Parsed protection logic element.
        """
        parts: List[str] = split_dgs_line(line)
        obj: RelLogic = super().parse_line(line, header_map)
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
                        raw_ref: str | None = dgs_get(parts, header_map, f"pSwitch:{index}")
                        if raw_ref is not None and raw_ref.strip() not in {"", "*"}:
                            obj.pSwitch.append(raw_ref.strip())
                        else:
                            obj.pSwitch.append(None)
            else:
                pass
        return obj

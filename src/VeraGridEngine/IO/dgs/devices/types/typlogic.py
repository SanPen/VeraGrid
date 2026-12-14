# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsexactoptionalproperty import DgsExactOptionalProperty
from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty

from typing import Any, Dict, List


from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement
from VeraGridEngine.IO.dgs.devices._parsing import dgs_get, parse_dgs_real_matrix, parse_dgs_size, split_dgs_line



class TypLogic(DGSElement):
    """PowerFactory protection logic type."""

    __slots__ = ("ID", "loc_name", "fold_id", "chr_name", "for_name", "inputs", "iblkf", "itrip", "imat",
        "dat_src",
        "gnrl_modby",
        "iSchemeStatus",
        "gnrl_modif",
    )
    element_type = "TypLogic"
    properties_list = [
        DgsProperty("ID", "a:40", "Object ID", py_name="ID"),
        DgsProperty("loc_name", "a:80", "Name", py_name="loc_name"),
        DgsProperty("fold_id", "p", "Parent", py_name="fold_id"),
        DgsProperty("chr_name", "a:40", "Description", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "Foreign name", py_name="for_name"),
        DgsProperty("inputs", "i", "Number of inputs", py_name="inputs"),
        DgsProperty("iblkf", "i", "Blocking option", py_name="iblkf"),
        DgsProperty("itrip", "i", "Trip option", py_name="itrip"),
        DgsExactOptionalProperty("dat_src", "a:6", "Stored TypLogic field dat_src", py_name="dat_src", optional=True),
        DgsExactOptionalProperty("gnrl_modby", "a:80", "Stored TypLogic field gnrl_modby", py_name="gnrl_modby", optional=True),
        DgsExactOptionalProperty("iSchemeStatus", "i", "Stored TypLogic field iSchemeStatus", py_name="iSchemeStatus", optional=True),
        DgsExactOptionalProperty("gnrl_modif", "i", "Stored TypLogic field gnrl_modif", py_name="gnrl_modif", optional=True),
    ]

    def __init__(self) -> None:
        """Initialize the logic type fields.

        :return: None.
        """
        self.ID: str = ""
        self.loc_name: str = ""
        self.fold_id: str = ""
        self.chr_name: str = ""
        self.for_name: str = ""
        self.inputs: int = 0
        self.iblkf: int = 0
        self.itrip: int = 0
        self.imat: List[List[float | None]] = list()
        self.dat_src: str | None = None
        self.gnrl_modby: str | None = None
        self.iSchemeStatus: int | None = None
        self.gnrl_modif: int | None = None

    @classmethod
    def parse_line(cls, line: str, header_map: dict[str, int]) -> TypLogic:
        """Parse the logic matrix alongside the scalar fields.

        :param line: DGS record.
        :param header_map: Column names and their indices.
        :return: Parsed logic type.
        """
        parts: List[str] = split_dgs_line(line)
        obj: TypLogic = super().parse_line(line, header_map)
        rows: int = parse_dgs_size(dgs_get(parts, header_map, "imat:SIZEROW"))
        columns: int = parse_dgs_size(dgs_get(parts, header_map, "imat:SIZECOL"))
        if rows <= len(header_map) and columns <= len(header_map):
            obj.imat = parse_dgs_real_matrix(parts, header_map, "imat")
        else:
            pass
        return obj

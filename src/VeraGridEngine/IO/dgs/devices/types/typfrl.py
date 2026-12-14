# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty

from typing import Any, Dict, List, Tuple


from VeraGridEngine.IO.dgs.devices.types.typbar import TypBar
from VeraGridEngine.IO.dgs.devices._parsing import parse_dgs_bounded_float_vector, split_dgs_line



class TypFrl(TypBar):
    """Load-shedding type with its six fixed source curves."""

    __slots__ = ("locbr", "ufrlm", "stpfr", "dltfr", "dltbr", "shed", "grdfr", "dltgr", "raw_pfd_payload")
    element_type = "TypFrl"
    vector_names = ("stpfr", "dltfr", "dltbr", "shed", "grdfr", "dltgr")
    properties_list = [prop for prop in TypBar.properties_list
                       if prop.name not in ("uknom", "Ithlim", "Iplim", "Tkr", "Ir", "pStoch")]
    properties_list.extend((DgsProperty("locbr", "a:80", "locbr", py_name="locbr"),
                            DgsProperty("ufrlm", "r", "ufrlm", py_name="ufrlm")))

    def __init__(self) -> None:
        """Initialize source type fields and curves.

        :return: None.
        """
        super().__init__()
        self.locbr: str = ""
        self.ufrlm: float = 0.0
        self.stpfr: List[float | None] = list()
        self.dltfr: List[float | None] = list()
        self.dltbr: List[float | None] = list()
        self.shed: List[float | None] = list()
        self.grdfr: List[float | None] = list()
        self.dltgr: List[float | None] = list()
        self.raw_pfd_payload: bytes | None = None

    def curves(self) -> Tuple[List[float | None], ...]:
        """Return the six curves in source order.

        :return: Curve values.
        """
        return self.stpfr, self.dltfr, self.dltbr, self.shed, self.grdfr, self.dltgr

    @classmethod
    def parse_line(cls, line: str, header_map: dict[str, int]) -> TypFrl:
        """Read metadata and load-shedding curves from a DGS record.

        :param line: DGS record.
        :param header_map: Column names and indices.
        :return: Parsed type.
        """
        parts: List[str] = split_dgs_line(line)
        obj: TypFrl = super().parse_line(line, header_map)
        obj.stpfr = parse_dgs_bounded_float_vector(parts, header_map, "stpfr", len(header_map))
        obj.dltfr = parse_dgs_bounded_float_vector(parts, header_map, "dltfr", len(header_map))
        obj.dltbr = parse_dgs_bounded_float_vector(parts, header_map, "dltbr", len(header_map))
        obj.shed = parse_dgs_bounded_float_vector(parts, header_map, "shed", len(header_map))
        obj.grdfr = parse_dgs_bounded_float_vector(parts, header_map, "grdfr", len(header_map))
        obj.dltgr = parse_dgs_bounded_float_vector(parts, header_map, "dltgr", len(header_map))
        return obj

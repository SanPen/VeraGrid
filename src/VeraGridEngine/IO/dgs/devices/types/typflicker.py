# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty

from typing import Any, Dict, List, Tuple


from VeraGridEngine.IO.dgs.devices.types.typbar import TypBar
from VeraGridEngine.IO.dgs.devices._parsing import parse_dgs_bounded_float_vector, split_dgs_line



class TypFlicker(TypBar):
    """Flicker type with its source characteristic curves."""

    __slots__ = ("n10", "n120", "psi", "coeff", "kf", "ku", "raw_pfd_payload")
    element_type = "TypFlicker"
    vector_names = ("psi", "coeff", "kf", "ku")
    properties_list = [prop for prop in TypBar.properties_list
                       if prop.name not in ("uknom", "Ithlim", "Iplim", "Tkr", "Ir", "pStoch")]
    properties_list.extend((DgsProperty("n10", "r", "n10", py_name="n10"),
                            DgsProperty("n120", "r", "n120", py_name="n120")))

    def __init__(self) -> None:
        """Initialize source type fields and curves.

        :return: None.
        """
        super().__init__()
        self.n10: float = 0.0
        self.n120: float = 0.0
        self.psi: List[float | None] = list()
        self.coeff: List[float | None] = list()
        self.kf: List[float | None] = list()
        self.ku: List[float | None] = list()
        self.raw_pfd_payload: bytes | None = None

    def curves(self) -> Tuple[List[float | None], ...]:
        """Return the characteristic curves in source order.

        :return: Curve values.
        """
        return self.psi, self.coeff, self.kf, self.ku

    @classmethod
    def parse_line(cls, line: str, header_map: dict[str, int]) -> TypFlicker:
        """Read metadata and flicker curves from a DGS record.

        :param line: DGS record.
        :param header_map: Column names and indices.
        :return: Parsed type.
        """
        parts: List[str] = split_dgs_line(line)
        obj: TypFlicker = super().parse_line(line, header_map)
        obj.psi = parse_dgs_bounded_float_vector(parts, header_map, "psi", len(header_map))
        obj.coeff = parse_dgs_bounded_float_vector(parts, header_map, "coeff", len(header_map))
        obj.kf = parse_dgs_bounded_float_vector(parts, header_map, "kf", len(header_map))
        obj.ku = parse_dgs_bounded_float_vector(parts, header_map, "ku", len(header_map))
        return obj

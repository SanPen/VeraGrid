# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsexactoptionalproperty import DgsExactOptionalProperty
from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty

from typing import Any, Dict, List


from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement
from VeraGridEngine.IO.dgs.devices._parsing import parse_dgs_bounded_float_vector, parse_dgs_string_vector, split_dgs_line



class IntQpcurve(DGSElement):
    """Reactive-power versus active-power characteristic."""

    __slots__ = ("ID", "loc_name", "fold_id", "mtype", "inputmod", "iOrient", "smoothfac", "aP", "bP", "cP",
                 "P", "Q", "Ppu", "Qpu", "pfd_desc", "cimRdfId", "pfd_root_id", "raw_pfd_payload",
                 "chr_name", "for_name", "dat_src", "gnrl_modby", "appr_modby", "iSchemeStatus",
                 "appr_status", "gnrl_modif", "appr_modif")
    element_type = "IntQpcurve"
    properties_list = [
        DgsProperty("ID", "a:40", "Unique identifier", py_name="ID"),
        DgsProperty("loc_name", "a:80", "Name", py_name="loc_name"),
        DgsProperty("fold_id", "p", "In folder", py_name="fold_id"),
        DgsProperty("mtype", "i", "Characteristic type", py_name="mtype"),
        DgsProperty("inputmod", "i", "Input units", py_name="inputmod"),
        DgsProperty("iOrient", "i", "Characteristic orientation", py_name="iOrient"),
        DgsProperty("smoothfac", "r", "Smoothing factor", py_name="smoothfac"),
        DgsProperty("aP", "r", "First polynomial coefficient", py_name="aP"),
        DgsProperty("bP", "r", "Second polynomial coefficient", py_name="bP"),
        DgsProperty("cP", "r", "Third polynomial coefficient", py_name="cP"),
        DgsProperty("root_id", "p", "Source root", py_name="pfd_root_id", optional=True),
        DgsExactOptionalProperty("chr_name", "a:40", "Stored IntQpcurve field chr_name", py_name="chr_name", optional=True),
        DgsExactOptionalProperty("for_name", "a:100", "Stored IntQpcurve field for_name", py_name="for_name", optional=True),
        DgsExactOptionalProperty("dat_src", "a:6", "Stored IntQpcurve field dat_src", py_name="dat_src", optional=True),
        DgsExactOptionalProperty("gnrl_modby", "a:80", "Stored IntQpcurve field gnrl_modby", py_name="gnrl_modby", optional=True),
        DgsExactOptionalProperty("appr_modby", "a:80", "Stored IntQpcurve field appr_modby", py_name="appr_modby", optional=True),
        DgsExactOptionalProperty("iSchemeStatus", "i", "Stored IntQpcurve field iSchemeStatus", py_name="iSchemeStatus", optional=True),
        DgsExactOptionalProperty("appr_status", "i", "Stored IntQpcurve field appr_status", py_name="appr_status", optional=True),
        DgsExactOptionalProperty("gnrl_modif", "i", "Stored IntQpcurve field gnrl_modif", py_name="gnrl_modif", optional=True),
        DgsExactOptionalProperty("appr_modif", "i", "Stored IntQpcurve field appr_modif", py_name="appr_modif", optional=True),
    ]

    def __init__(self) -> None:
        """Initialize the curve settings and its source data.

        :return: None.
        """
        self.ID: str = ""
        self.loc_name: str = ""
        self.fold_id: str = ""
        self.mtype: int = 0
        self.inputmod: int = 0
        self.iOrient: int = 0
        self.smoothfac: float = 0.0
        self.aP: float = 0.0
        self.bP: float = 0.0
        self.cP: float = 0.0
        self.chr_name: str | None = None
        self.for_name: str | None = None
        self.dat_src: str | None = None
        self.gnrl_modby: str | None = None
        self.appr_modby: str | None = None
        self.iSchemeStatus: int | None = None
        self.appr_status: int | None = None
        self.gnrl_modif: int | None = None
        self.appr_modif: int | None = None
        self.P: List[float | None] = list()
        self.Q: List[float | None] = list()
        self.Ppu: List[float | None] = list()
        self.Qpu: List[float | None] = list()
        self.pfd_desc: str = ""
        self.cimRdfId: str = ""
        self.pfd_root_id: str | None = None
        self.raw_pfd_payload: bytes | None = None

    @classmethod
    def parse_line(cls, line: str, header_map: dict[str, int]) -> "IntQpcurve":
        """Read the curve's numeric vectors and text metadata.

        :param line: Raw DGS row.
        :param header_map: Column indices by attribute name.
        :return: Parsed characteristic.
        """
        obj: IntQpcurve = super().parse_line(line, header_map)
        parts: List[str] = split_dgs_line(line)
        obj.P = parse_dgs_bounded_float_vector(parts, header_map, "P", len(header_map))
        obj.Q = parse_dgs_bounded_float_vector(parts, header_map, "Q", len(header_map))
        obj.Ppu = parse_dgs_bounded_float_vector(parts, header_map, "Ppu", len(header_map))
        obj.Qpu = parse_dgs_bounded_float_vector(parts, header_map, "Qpu", len(header_map))
        obj.pfd_desc = parse_dgs_string_vector(parts, header_map, "desc") or ""
        obj.cimRdfId = parse_dgs_string_vector(parts, header_map, "cimRdfId") or ""
        return obj

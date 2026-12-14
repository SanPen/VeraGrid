# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty

from typing import Any, Dict, List


from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement
from VeraGridEngine.IO.dgs.devices._parsing import parse_dgs_bounded_float_vector, split_dgs_line



class FunDistest(DGSElement):
    """PowerFactory distribution-estimation function."""

    __slots__ = ('ID', 'fold_id', 'loc_name', 'chr_name', 'for_name', 'dat_src', 'gnrl_modby', 'iSchemeStatus', 'method', 'curve', 'histAlgo', 'unit', 'strongLimit', 'binWidth', 'bandWidth', 'gnrl_modif', 'root_id', 'data', "tmpVals", "raw_pfd_payload")
    element_type = "FunDistest"
    properties_list = [
        DgsProperty("ID", "a:40", "ID", py_name="ID"),
        DgsProperty("fold_id", "p", "fold_id", py_name="fold_id"),
        DgsProperty("loc_name", "a:80", "loc_name", py_name="loc_name"),
        DgsProperty("chr_name", "a:40", "chr_name", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "for_name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "dat_src", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "gnrl_modby", py_name="gnrl_modby"),
        DgsProperty("iSchemeStatus", "i", "iSchemeStatus", py_name="iSchemeStatus"),
        DgsProperty("method", "i", "method", py_name="method"),
        DgsProperty("curve", "i", "curve", py_name="curve"),
        DgsProperty("histAlgo", "i", "histAlgo", py_name="histAlgo"),
        DgsProperty("unit", "i", "unit", py_name="unit"),
        DgsProperty("strongLimit", "i", "strongLimit", py_name="strongLimit"),
        DgsProperty("binWidth", "r", "binWidth", py_name="binWidth"),
        DgsProperty("bandWidth", "r", "bandWidth", py_name="bandWidth"),
        DgsProperty("gnrl_modif", "i", "gnrl_modif", py_name="gnrl_modif"),
        DgsProperty("root_id", "p", "root_id", py_name="root_id"),
        DgsProperty("data", "p", "data", py_name="data"),
    ]

    def __init__(self) -> None:
        """Initialize distribution settings.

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
        self.method: int = 0
        self.curve: int = 0
        self.histAlgo: int = 0
        self.unit: int = 0
        self.strongLimit: int = 0
        self.binWidth: float = 0.0
        self.bandWidth: float = 0.0
        self.gnrl_modif: int = 0
        self.root_id: str | None = None
        self.data: str | None = None
        self.tmpVals: List[float | None] = list()
        self.raw_pfd_payload: bytes | None = None

    @classmethod
    def parse_line(cls, line: str, header_map: dict[str, int]) -> FunDistest:
        """Read ordered temporary data values.

        :param line: Complete DGS record.
        :param header_map: Column names and indices.
        :return: Parsed distribution settings.
        """
        parts: List[str] = split_dgs_line(line)
        obj: FunDistest = super().parse_line(line, header_map)
        obj.tmpVals = parse_dgs_bounded_float_vector(parts, header_map, "tmpVals", len(header_map))
        return obj

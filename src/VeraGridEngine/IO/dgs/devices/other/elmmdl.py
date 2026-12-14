# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsexactoptionalproperty import DgsExactOptionalProperty
from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty

from typing import Any, Dict, List


from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement
from VeraGridEngine.IO.dgs.devices._parsing import parse_dgs_reference_vector, split_dgs_line



class ElmMdl(DGSElement):
    """PowerFactory external or Modelica model instance."""

    __slots__ = ("ID", "loc_name", "fold_id", "chr_name", "for_name", "dat_src", "gnrl_modby", "appr_modby",
                 "iSchemeStatus", "outserv", "appr_status", "iAstabint", "clockSampling", "fmuType",
                 "fmuCsSampling", "forceSlowFmuPfmu", "subSampleFactor", "fmuCoSimMethod", "clockPeriod",
                 "clockRate", "fmuCsPeriod", "fmuCsRate", "gnrl_modif", "appr_modif", "arrayName", "desc",
                 "checksum", "attrs", "dataExtBlob", "root_id", "typ_id", "arrayObject", "parameterNames", "parameters", "raw_pfd_payload")
    element_type = "ElmMdl"
    properties_list = [
        DgsProperty("ID", "a:40", "Object ID", py_name="ID"),
        DgsProperty("loc_name", "a:80", "Name", py_name="loc_name"),
        DgsProperty("fold_id", "p", "Parent", py_name="fold_id"),
        DgsExactOptionalProperty("chr_name", "a:40", "Characteristic name", py_name="chr_name", optional=True),
        DgsExactOptionalProperty("for_name", "a:100", "Foreign name", py_name="for_name", optional=True),
        DgsExactOptionalProperty("dat_src", "a:6", "Data source", py_name="dat_src", optional=True),
        DgsExactOptionalProperty("gnrl_modby", "a:80", "Modified by", py_name="gnrl_modby", optional=True),
        DgsExactOptionalProperty("appr_modby", "a:80", "Approved by", py_name="appr_modby", optional=True),
        DgsExactOptionalProperty("iSchemeStatus", "i", "Scheme status", py_name="iSchemeStatus", optional=True),
        DgsExactOptionalProperty("outserv", "i", "Out of service", py_name="outserv", optional=True),
        DgsExactOptionalProperty("appr_status", "i", "Approval status", py_name="appr_status", optional=True),
        DgsExactOptionalProperty("iAstabint", "i", "Stability option", py_name="iAstabint", optional=True),
        DgsExactOptionalProperty("clockSampling", "i", "Clock sampling", py_name="clockSampling", optional=True),
        DgsExactOptionalProperty("fmuType", "i", "FMU type", py_name="fmuType", optional=True),
        DgsExactOptionalProperty("fmuCsSampling", "i", "FMU sampling", py_name="fmuCsSampling", optional=True),
        DgsExactOptionalProperty("forceSlowFmuPfmu", "i", "FMU option", py_name="forceSlowFmuPfmu", optional=True),
        DgsExactOptionalProperty("subSampleFactor", "i", "Subsample factor", py_name="subSampleFactor", optional=True),
        DgsExactOptionalProperty("fmuCoSimMethod", "i", "Co-simulation method", py_name="fmuCoSimMethod", optional=True),
        DgsExactOptionalProperty("clockPeriod", "r", "Clock period", py_name="clockPeriod", optional=True),
        DgsExactOptionalProperty("clockRate", "r", "Clock rate", py_name="clockRate", optional=True),
        DgsExactOptionalProperty("fmuCsPeriod", "r", "FMU period", py_name="fmuCsPeriod", optional=True),
        DgsExactOptionalProperty("fmuCsRate", "r", "FMU rate", py_name="fmuCsRate", optional=True),
        DgsExactOptionalProperty("gnrl_modif", "i", "Modification timestamp", py_name="gnrl_modif", optional=True),
        DgsExactOptionalProperty("appr_modif", "i", "Approval timestamp", py_name="appr_modif", optional=True),
        DgsExactOptionalProperty("arrayName", "a:2048", "Array names", py_name="arrayName", optional=True),
        DgsExactOptionalProperty("desc", "a:2048", "Description", py_name="desc", optional=True),
        DgsExactOptionalProperty("checksum", "a:2048", "Checksum", py_name="checksum", optional=True),
        DgsProperty("root_id", "p", "Root object", py_name="root_id", optional=True),
        DgsProperty("typ_id", "p", "Model type", py_name="typ_id", optional=True),
        DgsExactOptionalProperty("parameterNames", "a:2048", "Parameter names", py_name="parameterNames", optional=True),
    ]

    def __init__(self) -> None:
        """Initialize the source fields and retained binary payload.

        :return: None.
        """
        self.ID: str = ""
        self.loc_name: str = ""
        self.fold_id: str | None = None
        self.chr_name: str | None = None
        self.for_name: str | None = None
        self.dat_src: str | None = None
        self.gnrl_modby: str | None = None
        self.appr_modby: str | None = None
        self.iSchemeStatus: int | None = None
        self.outserv: int | None = None
        self.appr_status: int | None = None
        self.iAstabint: int | None = None
        self.clockSampling: int | None = None
        self.fmuType: int | None = None
        self.fmuCsSampling: int | None = None
        self.forceSlowFmuPfmu: int | None = None
        self.subSampleFactor: int | None = None
        self.fmuCoSimMethod: int | None = None
        self.clockPeriod: float | None = None
        self.clockRate: float | None = None
        self.fmuCsPeriod: float | None = None
        self.fmuCsRate: float | None = None
        self.gnrl_modif: int | None = None
        self.appr_modif: int | None = None
        self.arrayName: str | None = None
        self.desc: str | None = None
        self.checksum: str | None = None
        self.attrs: bytes = b""
        self.dataExtBlob: bytes = b""
        self.root_id: str | None = None
        self.typ_id: str | None = None
        self.arrayObject: List[str | None] = list()
        self.parameterNames: str | None = None
        self.parameters: list[tuple[str, float | int | str | bool | None]] = list()
        self.raw_pfd_payload: bytes | None = None

    @classmethod
    def parse_line(cls, line: str, header_map: dict[str, int]) -> "ElmMdl":
        """Read a model instance and its array-object references.

        :param line: Raw DGS row.
        :param header_map: DGS field-to-column mapping.
        :return: Parsed model instance.
        """
        obj: ElmMdl = super().parse_line(line, header_map)
        obj.arrayObject = parse_dgs_reference_vector(split_dgs_line(line), header_map, "arrayObject")
        return obj

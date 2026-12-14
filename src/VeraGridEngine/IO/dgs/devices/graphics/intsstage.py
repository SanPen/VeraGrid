# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty

from typing import Any, Dict, List


from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement
from VeraGridEngine.IO.dgs.devices._parsing import parse_dgs_string_vector, split_dgs_line



class IntSstage(DGSElement):
    """PowerFactory scheme stage, approval data and investment costs."""

    __slots__ = ("ID", "loc_name", "fold_id", "root_id", "chr_name", "for_name", "dat_src", "gnrl_modby",
                 "appr_modby", "iSchemeStatus", "appr_status", "iExclude", "LifeSpan", "InvCosts", "AddCosts",
                 "OrigVal", "ScrVal", "gnrl_modif", "appr_modif", "tAcTime", "doc_id", "desc")
    element_type = "IntSstage"
    properties_list = [
        DgsProperty("ID", "a:40", "Object ID", py_name="ID"),
        DgsProperty("loc_name", "a:80", "Name", py_name="loc_name"),
        DgsProperty("fold_id", "p", "Parent", py_name="fold_id"),
        DgsProperty("root_id", "p", "Source object", py_name="root_id"),
        DgsProperty("chr_name", "a:40", "Description", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "Foreign name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "Data source", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "Last modifying user", py_name="gnrl_modby"),
        DgsProperty("appr_modby", "a:80", "Approving user", py_name="appr_modby"),
        DgsProperty("iSchemeStatus", "i", "Scheme status", py_name="iSchemeStatus"),
        DgsProperty("appr_status", "i", "Approval status", py_name="appr_status"),
        DgsProperty("iExclude", "i", "Exclusion option", py_name="iExclude"),
        DgsProperty("LifeSpan", "i", "Lifespan", py_name="LifeSpan"),
        DgsProperty("InvCosts", "r", "Investment costs", py_name="InvCosts"),
        DgsProperty("AddCosts", "r", "Additional costs", py_name="AddCosts"),
        DgsProperty("OrigVal", "r", "Original value", py_name="OrigVal"),
        DgsProperty("ScrVal", "r", "Scrap value", py_name="ScrVal"),
        DgsProperty("gnrl_modif", "i", "Modification timestamp", py_name="gnrl_modif"),
        DgsProperty("appr_modif", "i", "Approval timestamp", py_name="appr_modif"),
        DgsProperty("tAcTime", "i", "Activation timestamp", py_name="tAcTime"),
        DgsProperty("doc_id", "p", "Documentation", py_name="doc_id"),
    ]

    def __init__(self) -> None:
        """Initialize planning stage fields.

        :return: None.
        """
        self.ID: str = ""
        self.loc_name: str = ""
        self.fold_id: str | None = None
        self.root_id: str | None = None
        self.chr_name: str = ""
        self.for_name: str = ""
        self.dat_src: str = ""
        self.gnrl_modby: str = ""
        self.appr_modby: str = ""
        self.iSchemeStatus: int = 0
        self.appr_status: int = 0
        self.iExclude: int = 0
        self.LifeSpan: int = 0
        self.InvCosts: float = 0.0
        self.AddCosts: float = 0.0
        self.OrigVal: float = 0.0
        self.ScrVal: float = 0.0
        self.gnrl_modif: int = 0
        self.appr_modif: int = 0
        self.tAcTime: int = 0
        self.doc_id: str | None = None
        self.desc: str = ""

    @classmethod
    def parse_line(cls, line: str, header_map: dict[str, int]) -> IntSstage:
        """Read the stage description without stripping its text.

        :param line: Complete DGS record.
        :param header_map: Column names and indices.
        :return: Parsed scheme stage.
        """
        parts: List[str] = split_dgs_line(line)
        obj: IntSstage = super().parse_line(line, header_map)
        description: str | None = parse_dgs_string_vector(parts, header_map, "desc")
        if description is not None:
            obj.desc = description
        else:
            pass
        return obj

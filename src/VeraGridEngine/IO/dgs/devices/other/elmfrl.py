# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty

from typing import Any, Dict, List


from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement
from VeraGridEngine.IO.dgs.devices._parsing import dgs_get, split_dgs_line



class ElmFrl(DGSElement):
    """PowerFactory ElmFrl source settings."""

    __slots__ = ('ID', 'fold_id', 'loc_name', 'chr_name', 'for_name', 'dat_src', 'gnrl_modby', 'sernum', 'commissionDate', 'appr_modby', 'iSchemeStatus', 'outserv', 'constr', 'appr_status', 'gnrl_modif', 'appr_modif', 'desc', 'root_id', 'typ_id', 'doc_id', 'pOwner', 'pOperator', 'plocbr', 'pload', "raw_pfd_payload")
    element_type = "ElmFrl"
    properties_list = [
        DgsProperty("ID", "a:40", "ID", py_name="ID"),
        DgsProperty("fold_id", "p", "fold_id", py_name="fold_id"),
        DgsProperty("loc_name", "a:80", "loc_name", py_name="loc_name"),
        DgsProperty("chr_name", "a:40", "chr_name", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "for_name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "dat_src", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "gnrl_modby", py_name="gnrl_modby"),
        DgsProperty("sernum", "a:40", "sernum", py_name="sernum"),
        DgsProperty("commissionDate", "a:21", "commissionDate", py_name="commissionDate"),
        DgsProperty("appr_modby", "a:80", "appr_modby", py_name="appr_modby"),
        DgsProperty("iSchemeStatus", "i", "iSchemeStatus", py_name="iSchemeStatus"),
        DgsProperty("outserv", "i", "outserv", py_name="outserv"),
        DgsProperty("constr", "i", "constr", py_name="constr"),
        DgsProperty("appr_status", "i", "appr_status", py_name="appr_status"),
        DgsProperty("gnrl_modif", "i", "gnrl_modif", py_name="gnrl_modif"),
        DgsProperty("appr_modif", "i", "appr_modif", py_name="appr_modif"),
        DgsProperty("desc", "a:2048", "desc", py_name="desc"),
        DgsProperty("root_id", "p", "root_id", py_name="root_id"),
        DgsProperty("typ_id", "p", "typ_id", py_name="typ_id"),
        DgsProperty("doc_id", "p", "doc_id", py_name="doc_id"),
        DgsProperty("pOwner", "p", "pOwner", py_name="pOwner"),
        DgsProperty("pOperator", "p", "pOperator", py_name="pOperator"),
        DgsProperty("plocbr", "p", "plocbr", py_name="plocbr"),
        DgsProperty("pload", "p", "pload", py_name="pload"),
    ]

    def __init__(self) -> None:
        """Initialize source settings.

        :return: None.
        """
        self.ID: str = ""
        self.fold_id: str | None = None
        self.loc_name: str = ""
        self.chr_name: str = ""
        self.for_name: str = ""
        self.dat_src: str = ""
        self.gnrl_modby: str = ""
        self.sernum: str = ""
        self.commissionDate: str = ""
        self.appr_modby: str = ""
        self.iSchemeStatus: int = 0
        self.outserv: int = 0
        self.constr: int = 0
        self.appr_status: int = 0
        self.gnrl_modif: int = 0
        self.appr_modif: int = 0
        self.desc: str = ""
        self.root_id: str | None = None
        self.typ_id: str | None = None
        self.doc_id: str | None = None
        self.pOwner: str | None = None
        self.pOperator: str | None = None
        self.plocbr: str | None = None
        self.pload: str | None = None
        self.raw_pfd_payload: bytes | None = None

    @classmethod
    def parse_line(cls, line: str, header_map: dict[str, int]) -> ElmFrl:
        """Read source text without removing whitespace.

        :param line: Complete DGS record.
        :param header_map: Column names and indices.
        :return: Parsed source object.
        """
        parts: List[str] = split_dgs_line(line)
        obj: ElmFrl = super().parse_line(line, header_map)
        raw_desc: str | None = dgs_get(parts, header_map, "desc")
        if raw_desc is not None and raw_desc != "*":
            obj.desc = raw_desc
        else:
            pass
        return obj

# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty

from typing import Any, Dict, List


from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement
from VeraGridEngine.IO.dgs.devices._parsing import parse_dgs_float_vector, parse_dgs_reference_vector, split_dgs_line



class ElmSecctrl(DGSElement):
    """PowerFactory secondary active-power controller."""

    __slots__ = ('ID', 'fold_id', 'loc_name', 'chr_name', 'for_name', 'dat_src', 'gnrl_modby', 'sernum', 'manuf', 'commissionDate', 'appr_modby', 'iSchemeStatus', 'outserv', 'i_net', 'iexchange', 'imode', 'i_pest', 'i_popt', 'iOPFCpsummax', 'iOPFCpsummin', 'constr', 'appr_status', 'psetp', 'dReserve', 'Pexmax', 'psummax', 'psummin', 'Kpf', 'gnrl_modif', 'appr_modif', 'cimRdfId', 'desc', 'root_id', 'rembar', 'pPmeas', 'doc_id', 'pOwner', 'pOperator', "vpp", "psym", "raw_pfd_payload")
    element_type = "ElmSecctrl"
    properties_list = [
        DgsProperty("ID", "a:40", "ID", py_name="ID"),
        DgsProperty("fold_id", "p", "fold_id", py_name="fold_id"),
        DgsProperty("loc_name", "a:80", "loc_name", py_name="loc_name"),
        DgsProperty("chr_name", "a:40", "chr_name", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "for_name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "dat_src", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "gnrl_modby", py_name="gnrl_modby"),
        DgsProperty("sernum", "a:40", "sernum", py_name="sernum"),
        DgsProperty("manuf", "a:40", "manuf", py_name="manuf"),
        DgsProperty("commissionDate", "a:21", "commissionDate", py_name="commissionDate"),
        DgsProperty("appr_modby", "a:80", "appr_modby", py_name="appr_modby"),
        DgsProperty("iSchemeStatus", "i", "iSchemeStatus", py_name="iSchemeStatus"),
        DgsProperty("outserv", "i", "outserv", py_name="outserv"),
        DgsProperty("i_net", "i", "i_net", py_name="i_net"),
        DgsProperty("iexchange", "i", "iexchange", py_name="iexchange"),
        DgsProperty("imode", "i", "imode", py_name="imode"),
        DgsProperty("i_pest", "i", "i_pest", py_name="i_pest"),
        DgsProperty("i_popt", "i", "i_popt", py_name="i_popt"),
        DgsProperty("iOPFCpsummax", "i", "iOPFCpsummax", py_name="iOPFCpsummax"),
        DgsProperty("iOPFCpsummin", "i", "iOPFCpsummin", py_name="iOPFCpsummin"),
        DgsProperty("constr", "i", "constr", py_name="constr"),
        DgsProperty("appr_status", "i", "appr_status", py_name="appr_status"),
        DgsProperty("psetp", "r", "psetp", py_name="psetp"),
        DgsProperty("dReserve", "r", "dReserve", py_name="dReserve"),
        DgsProperty("Pexmax", "r", "Pexmax", py_name="Pexmax"),
        DgsProperty("psummax", "r", "psummax", py_name="psummax"),
        DgsProperty("psummin", "r", "psummin", py_name="psummin"),
        DgsProperty("Kpf", "r", "Kpf", py_name="Kpf"),
        DgsProperty("gnrl_modif", "i", "gnrl_modif", py_name="gnrl_modif"),
        DgsProperty("appr_modif", "i", "appr_modif", py_name="appr_modif"),
        DgsProperty("cimRdfId", "a:2048", "cimRdfId", py_name="cimRdfId"),
        DgsProperty("desc", "a:2048", "desc", py_name="desc"),
        DgsProperty("root_id", "p", "root_id", py_name="root_id"),
        DgsProperty("rembar", "p", "rembar", py_name="rembar"),
        DgsProperty("pPmeas", "p", "pPmeas", py_name="pPmeas"),
        DgsProperty("doc_id", "p", "doc_id", py_name="doc_id"),
        DgsProperty("pOwner", "p", "pOwner", py_name="pOwner"),
        DgsProperty("pOperator", "p", "pOperator", py_name="pOperator"),
    ]

    def __init__(self) -> None:
        """Initialize controller settings.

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
        self.manuf: str = ""
        self.commissionDate: str = ""
        self.appr_modby: str = ""
        self.iSchemeStatus: int = 0
        self.outserv: int = 0
        self.i_net: int = 0
        self.iexchange: int = 0
        self.imode: int = 0
        self.i_pest: int = 0
        self.i_popt: int = 0
        self.iOPFCpsummax: int = 0
        self.iOPFCpsummin: int = 0
        self.constr: int = 0
        self.appr_status: int = 0
        self.psetp: float = 0.0
        self.dReserve: float = 0.0
        self.Pexmax: float = 0.0
        self.psummax: float = 0.0
        self.psummin: float = 0.0
        self.Kpf: float = 0.0
        self.gnrl_modif: int = 0
        self.appr_modif: int = 0
        self.cimRdfId: str = ""
        self.desc: str = ""
        self.root_id: str | None = None
        self.rembar: str | None = None
        self.pPmeas: str | None = None
        self.doc_id: str | None = None
        self.pOwner: str | None = None
        self.pOperator: str | None = None
        self.vpp: List[float | None] = list()
        self.psym: List[str | None] = list()
        self.raw_pfd_payload: bytes | None = None

    @classmethod
    def parse_line(cls, line: str, header_map: dict[str, int]) -> ElmSecctrl:
        """Read participation factors and their ordered generator references.

        :param line: Complete DGS record.
        :param header_map: Column names and indices.
        :return: Parsed controller.
        """
        parts: List[str] = split_dgs_line(line)
        obj: ElmSecctrl = super().parse_line(line, header_map)
        obj.vpp = parse_dgs_float_vector(parts, header_map, "vpp")
        obj.psym = parse_dgs_reference_vector(parts, header_map, "psym")
        return obj

# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty



from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement



class ElmDcu(DGSElement):
    """PowerFactory ElmDcu rectifier or DC-unit data."""

    __slots__ = ('ID', 'fold_id', 'loc_name', 'chr_name', 'for_name', 'dat_src', 'gnrl_modby', 'sernum', 'manuf', 'commissionDate', 'appr_modby', 'iSchemeStatus', 'outserv', 'iopt_ushc', 'constr', 'appr_status', 'cellnum', 'iDischarDef', 'frmbatres', 'frmbatind', 'iAstabint', 'iNoShcContr', 'Unom', 'uset', 'Ri', 'Li', 'batrat', 'cellvolt', 'cellreschr', 'cellindchr', 'cellresdis', 'cellinddis', 'Ridis', 'Lidis', 'batcoeff', 'batcoeffmin', 'GPSlat', 'GPSlon', 'gnrl_modif', 'appr_modif', 'cimRdfId', 'desc', 'root_id', 'bus1', 'doc_id', 'pOwner', 'pOperator', "raw_pfd_payload")
    element_type = "ElmDcu"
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
        DgsProperty("iopt_ushc", "i", "iopt_ushc", py_name="iopt_ushc"),
        DgsProperty("constr", "i", "constr", py_name="constr"),
        DgsProperty("appr_status", "i", "appr_status", py_name="appr_status"),
        DgsProperty("cellnum", "i", "cellnum", py_name="cellnum"),
        DgsProperty("iDischarDef", "i", "iDischarDef", py_name="iDischarDef"),
        DgsProperty("frmbatres", "i", "frmbatres", py_name="frmbatres"),
        DgsProperty("frmbatind", "i", "frmbatind", py_name="frmbatind"),
        DgsProperty("iAstabint", "i", "iAstabint", py_name="iAstabint"),
        DgsProperty("iNoShcContr", "i", "iNoShcContr", py_name="iNoShcContr"),
        DgsProperty("Unom", "r", "Unom", py_name="Unom"),
        DgsProperty("uset", "r", "uset", py_name="uset"),
        DgsProperty("Ri", "r", "Ri", py_name="Ri"),
        DgsProperty("Li", "r", "Li", py_name="Li"),
        DgsProperty("batrat", "r", "batrat", py_name="batrat"),
        DgsProperty("cellvolt", "r", "cellvolt", py_name="cellvolt"),
        DgsProperty("cellreschr", "r", "cellreschr", py_name="cellreschr"),
        DgsProperty("cellindchr", "r", "cellindchr", py_name="cellindchr"),
        DgsProperty("cellresdis", "r", "cellresdis", py_name="cellresdis"),
        DgsProperty("cellinddis", "r", "cellinddis", py_name="cellinddis"),
        DgsProperty("Ridis", "r", "Ridis", py_name="Ridis"),
        DgsProperty("Lidis", "r", "Lidis", py_name="Lidis"),
        DgsProperty("batcoeff", "r", "batcoeff", py_name="batcoeff"),
        DgsProperty("batcoeffmin", "r", "batcoeffmin", py_name="batcoeffmin"),
        DgsProperty("GPSlat", "r", "GPSlat", py_name="GPSlat"),
        DgsProperty("GPSlon", "r", "GPSlon", py_name="GPSlon"),
        DgsProperty("gnrl_modif", "i", "gnrl_modif", py_name="gnrl_modif"),
        DgsProperty("appr_modif", "i", "appr_modif", py_name="appr_modif"),
        DgsProperty("cimRdfId", "a:2048", "cimRdfId", py_name="cimRdfId"),
        DgsProperty("desc", "a:2048", "desc", py_name="desc"),
        DgsProperty("root_id", "p", "root_id", py_name="root_id"),
        DgsProperty("bus1", "p", "bus1", py_name="bus1"),
        DgsProperty("doc_id", "p", "doc_id", py_name="doc_id"),
        DgsProperty("pOwner", "p", "pOwner", py_name="pOwner"),
        DgsProperty("pOperator", "p", "pOperator", py_name="pOperator"),
    ]

    def __init__(self) -> None:
        """Initialize source fields.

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
        self.iopt_ushc: int = 0
        self.constr: int = 0
        self.appr_status: int = 0
        self.cellnum: int = 0
        self.iDischarDef: int = 0
        self.frmbatres: int = 0
        self.frmbatind: int = 0
        self.iAstabint: int = 0
        self.iNoShcContr: int = 0
        self.Unom: float = 0.0
        self.uset: float = 0.0
        self.Ri: float = 0.0
        self.Li: float = 0.0
        self.batrat: float = 0.0
        self.cellvolt: float = 0.0
        self.cellreschr: float = 0.0
        self.cellindchr: float = 0.0
        self.cellresdis: float = 0.0
        self.cellinddis: float = 0.0
        self.Ridis: float = 0.0
        self.Lidis: float = 0.0
        self.batcoeff: float = 0.0
        self.batcoeffmin: float = 0.0
        self.GPSlat: float = 0.0
        self.GPSlon: float = 0.0
        self.gnrl_modif: int = 0
        self.appr_modif: int = 0
        self.cimRdfId: str = ""
        self.desc: str = ""
        self.root_id: str | None = None
        self.bus1: str | None = None
        self.doc_id: str | None = None
        self.pOwner: str | None = None
        self.pOperator: str | None = None
        self.raw_pfd_payload: bytes | None = None

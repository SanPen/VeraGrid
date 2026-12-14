# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty



from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement



class ElmMut(DGSElement):
    """PowerFactory frequency-dependent mutual impedance measurement."""

    __slots__ = ('ID', 'loc_name', 'fold_id', 'chr_name', 'for_name', 'dat_src', 'gnrl_modby', 'sernum', 'manuf', 'commissionDate', 'appr_modby', 'iSchemeStatus', 'outserv', 'constr', 'appr_status', 'gnrl_modif', 'appr_modif', 'desc', 'root_id', 'bus1', 'bus2', 'doc_id', 'pOwner', 'pOperator', "raw_pfd_payload")
    element_type = "ElmMut"
    properties_list = [
        DgsProperty("ID", "a:40", "Object identifier", py_name="ID"),
        DgsProperty("loc_name", "a:80", "Name", py_name="loc_name"),
        DgsProperty("fold_id", "p", "Parent", py_name="fold_id"),
        DgsProperty("chr_name", "a:40", "Description", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "Foreign name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "Data source", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "Last modifying user", py_name="gnrl_modby"),
        DgsProperty("sernum", "a:40", "Serial number", py_name="sernum"),
        DgsProperty("manuf", "a:40", "Manufacturer", py_name="manuf"),
        DgsProperty("commissionDate", "a:21", "Commissioning date", py_name="commissionDate"),
        DgsProperty("appr_modby", "a:80", "Approving user", py_name="appr_modby"),
        DgsProperty("iSchemeStatus", "i", "Scheme status", py_name="iSchemeStatus"),
        DgsProperty("outserv", "i", "Out of service", py_name="outserv"),
        DgsProperty("constr", "i", "Construction status", py_name="constr"),
        DgsProperty("appr_status", "i", "Approval status", py_name="appr_status"),
        DgsProperty("gnrl_modif", "i", "Modification timestamp", py_name="gnrl_modif"),
        DgsProperty("appr_modif", "i", "Approval timestamp", py_name="appr_modif"),
        DgsProperty("desc", "a:255", "Description text", py_name="desc"),
        DgsProperty("root_id", "p", "Source root", py_name="root_id"),
        DgsProperty("bus1", "p", "First node", py_name="bus1"),
        DgsProperty("bus2", "p", "Second node", py_name="bus2"),
        DgsProperty("doc_id", "p", "Document", py_name="doc_id"),
        DgsProperty("pOwner", "p", "Owner", py_name="pOwner"),
        DgsProperty("pOperator", "p", "Operator", py_name="pOperator"),
    ]

    def __init__(self) -> None:
        """Initialize source fields.

        :return: None.
        """
        self.ID: str = ""
        self.loc_name: str = ""
        self.fold_id: str | None = None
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
        self.constr: int = 0
        self.appr_status: int = 0
        self.gnrl_modif: int = 0
        self.appr_modif: int = 0
        self.desc: str = ""
        self.root_id: str | None = None
        self.bus1: str | None = None
        self.bus2: str | None = None
        self.doc_id: str | None = None
        self.pOwner: str | None = None
        self.pOperator: str | None = None
        self.raw_pfd_payload: bytes | None = None

# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty



from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement



class ElmFolder(DGSElement):
    """PowerFactory composite equipment folder and connection settings."""

    __slots__ = ("ID", "loc_name", "fold_id", "chr_name", "for_name", "dat_src", "gnrl_modby", "iSchemeStatus",
                 "gnrl_modif", "sSymNam", "outserv", "iCmpType", "iDatCon_size", "iDatCon0", "iDatCon1",
                 "iDatCon2", "iDatCon3", "root_id", "typ_id", "p_conn1", "p_conn2", "p_conn3", "p_conn4",
                 "raw_pfd_payload")
    element_type = "ElmFolder"
    properties_list = [
        DgsProperty("ID", "a:40", "Object identifier", py_name="ID"),
        DgsProperty("loc_name", "a:80", "Name", py_name="loc_name"),
        DgsProperty("fold_id", "p", "Parent", py_name="fold_id"),
        DgsProperty("chr_name", "a:40", "Description", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "Foreign name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "Data source", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "Last modifying user", py_name="gnrl_modby"),
        DgsProperty("iSchemeStatus", "i", "Scheme status", py_name="iSchemeStatus"),
        DgsProperty("gnrl_modif", "i", "Modification timestamp", py_name="gnrl_modif"),
        DgsProperty("sSymNam", "a:80", "Symbol name", py_name="sSymNam"),
        DgsProperty("outserv", "i", "Out of service", py_name="outserv"),
        DgsProperty("iCmpType", "i", "Composite type", py_name="iCmpType"),
        DgsProperty("iDatCon:SIZEROW", "i", "Number of connection settings", py_name="iDatCon_size"),
        DgsProperty("iDatCon:0", "i", "Connection setting 0", py_name="iDatCon0"),
        DgsProperty("iDatCon:1", "i", "Connection setting 1", py_name="iDatCon1"),
        DgsProperty("iDatCon:2", "i", "Connection setting 2", py_name="iDatCon2"),
        DgsProperty("iDatCon:3", "i", "Connection setting 3", py_name="iDatCon3"),
        DgsProperty("root_id", "p", "Source root", py_name="root_id"),
        DgsProperty("typ_id", "p", "Type", py_name="typ_id"),
        DgsProperty("p_conn1", "p", "Connection 1", py_name="p_conn1"),
        DgsProperty("p_conn2", "p", "Connection 2", py_name="p_conn2"),
        DgsProperty("p_conn3", "p", "Connection 3", py_name="p_conn3"),
        DgsProperty("p_conn4", "p", "Connection 4", py_name="p_conn4"),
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
        self.iSchemeStatus: int = 0
        self.gnrl_modif: int = 0
        self.sSymNam: str = ""
        self.outserv: int = 0
        self.iCmpType: int = 0
        self.iDatCon_size: int = 4
        self.iDatCon0: int = 0
        self.iDatCon1: int = 0
        self.iDatCon2: int = 0
        self.iDatCon3: int = 0
        self.root_id: str | None = None
        self.typ_id: str | None = None
        self.p_conn1: str | None = None
        self.p_conn2: str | None = None
        self.p_conn3: str | None = None
        self.p_conn4: str | None = None
        self.raw_pfd_payload: bytes | None = None

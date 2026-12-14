# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty



from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement



class ElmOperator(DGSElement):
    """PowerFactory ElmOperator source data."""

    __slots__ = ('ID', 'loc_name', 'fold_id', 'chr_name', 'for_name', 'dat_src', 'gnrl_modby', 'appr_modby', 'iSchemeStatus', 'appr_status', 'icolor', 'gnrl_modif', 'appr_modif', 'desc', 'root_id', "raw_pfd_payload")
    element_type = "ElmOperator"
    properties_list = [
        DgsProperty("ID", "a:40", "ID", py_name="ID"),
        DgsProperty("loc_name", "a:80", "loc_name", py_name="loc_name"),
        DgsProperty("fold_id", "p", "fold_id", py_name="fold_id"),
        DgsProperty("chr_name", "a:40", "chr_name", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "for_name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "dat_src", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "gnrl_modby", py_name="gnrl_modby"),
        DgsProperty("appr_modby", "a:80", "appr_modby", py_name="appr_modby"),
        DgsProperty("iSchemeStatus", "i", "iSchemeStatus", py_name="iSchemeStatus"),
        DgsProperty("appr_status", "i", "appr_status", py_name="appr_status"),
        DgsProperty("icolor", "i", "icolor", py_name="icolor"),
        DgsProperty("gnrl_modif", "i", "gnrl_modif", py_name="gnrl_modif"),
        DgsProperty("appr_modif", "i", "appr_modif", py_name="appr_modif"),
        DgsProperty("desc", "a:255", "desc", py_name="desc"),
        DgsProperty("root_id", "p", "root_id", py_name="root_id"),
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
        self.appr_modby: str = ""
        self.iSchemeStatus: int = 0
        self.appr_status: int = 0
        self.icolor: int = 0
        self.gnrl_modif: int = 0
        self.appr_modif: int = 0
        self.desc: str = ""
        self.root_id: str | None = None
        self.raw_pfd_payload: bytes | None = None

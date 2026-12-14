# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty



from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement



class TypCtadapt(DGSElement):
    """Current transformer adaptation type."""

    __slots__ = (
        "ID",
        "fold_id",
        "loc_name",
        "chr_name",
        "for_name",
        "dat_src",
        "gnrl_modby",
        "atype",
        "rLLVolt",
        "rCTratio",
        "iSchemeStatus",
        "iremoveI0conf",
        "gnrl_modif",
        "prefblock",
    )
    element_type = "TypCtadapt"
    properties_list = [
        DgsProperty("ID", "a:40", "Object ID", py_name="ID"),
        DgsProperty("fold_id", "p", "Parent", py_name="fold_id"),
        DgsProperty("loc_name", "a:80", "loc_name", py_name="loc_name"),
        DgsProperty("chr_name", "a:40", "chr_name", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "for_name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "dat_src", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "gnrl_modby", py_name="gnrl_modby"),
        DgsProperty("atype", "a:4", "atype", py_name="atype"),
        DgsProperty("rLLVolt", "a:80", "rLLVolt", py_name="rLLVolt"),
        DgsProperty("rCTratio", "a:80", "rCTratio", py_name="rCTratio"),
        DgsProperty("iSchemeStatus", "i", "iSchemeStatus", py_name="iSchemeStatus"),
        DgsProperty("iremoveI0conf", "i", "iremoveI0conf", py_name="iremoveI0conf"),
        DgsProperty("gnrl_modif", "i", "gnrl_modif", py_name="gnrl_modif"),
        DgsProperty("prefblock", "p", "prefblock", py_name="prefblock"),
    ]

    def __init__(self) -> None:
        """Initialize the current transformer adaptation type fields.

        :return: None.
        """
        self.ID: str = ""
        self.fold_id: str | None = None
        self.loc_name: str = ""
        self.chr_name: str = ""
        self.for_name: str = ""
        self.dat_src: str = ""
        self.gnrl_modby: str = ""
        self.atype: str = ""
        self.rLLVolt: str = ""
        self.rCTratio: str = ""
        self.iSchemeStatus: int = 0
        self.iremoveI0conf: int = 0
        self.gnrl_modif: int = 0
        self.prefblock: str | None = None

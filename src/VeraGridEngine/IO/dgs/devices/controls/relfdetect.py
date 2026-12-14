# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty



from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement



class RelFdetect(DGSElement):
    """Protection fault-detection element."""

    __slots__ = (
        "ID",
        "fold_id",
        "loc_name",
        "chr_name",
        "for_name",
        "dat_src",
        "gnrl_modby",
        "iSchemeStatus",
        "outserv",
        "itype",
        "Ip2",
        "ip2",
        "Ie",
        "ie",
        "Ip1",
        "ip1",
        "U",
        "u",
        "Up2",
        "up2",
        "Z",
        "Uz",
        "uz",
        "Theta",
        "gnrl_modif",
        "typ_id",
    )
    element_type = "RelFdetect"
    properties_list = [
        DgsProperty("ID", "a:40", "Object ID", py_name="ID"),
        DgsProperty("fold_id", "p", "Parent", py_name="fold_id"),
        DgsProperty("loc_name", "a:80", "loc_name", py_name="loc_name"),
        DgsProperty("chr_name", "a:40", "chr_name", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "for_name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "dat_src", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "gnrl_modby", py_name="gnrl_modby"),
        DgsProperty("iSchemeStatus", "i", "iSchemeStatus", py_name="iSchemeStatus"),
        DgsProperty("outserv", "i", "outserv", py_name="outserv"),
        DgsProperty("itype", "i", "itype", py_name="itype"),
        DgsProperty("Ip2", "r", "Ip2", py_name="Ip2"),
        DgsProperty("ip2", "r", "ip2", py_name="ip2"),
        DgsProperty("Ie", "r", "Ie", py_name="Ie"),
        DgsProperty("ie", "r", "ie", py_name="ie"),
        DgsProperty("Ip1", "r", "Ip1", py_name="Ip1"),
        DgsProperty("ip1", "r", "ip1", py_name="ip1"),
        DgsProperty("U", "r", "U", py_name="U"),
        DgsProperty("u", "r", "u", py_name="u"),
        DgsProperty("Up2", "r", "Up2", py_name="Up2"),
        DgsProperty("up2", "r", "up2", py_name="up2"),
        DgsProperty("Z", "r", "Z", py_name="Z"),
        DgsProperty("Uz", "r", "Uz", py_name="Uz"),
        DgsProperty("uz", "r", "uz", py_name="uz"),
        DgsProperty("Theta", "r", "Theta", py_name="Theta"),
        DgsProperty("gnrl_modif", "i", "gnrl_modif", py_name="gnrl_modif"),
        DgsProperty("typ_id", "p", "typ_id", py_name="typ_id"),
    ]

    def __init__(self) -> None:
        """Initialize the protection fault-detection element fields.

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
        self.outserv: int = 0
        self.itype: int = 0
        self.Ip2: float = 0.0
        self.ip2: float = 0.0
        self.Ie: float = 0.0
        self.ie: float = 0.0
        self.Ip1: float = 0.0
        self.ip1: float = 0.0
        self.U: float = 0.0
        self.u: float = 0.0
        self.Up2: float = 0.0
        self.up2: float = 0.0
        self.Z: float = 0.0
        self.Uz: float = 0.0
        self.uz: float = 0.0
        self.Theta: float = 0.0
        self.gnrl_modif: int = 0
        self.typ_id: str | None = None

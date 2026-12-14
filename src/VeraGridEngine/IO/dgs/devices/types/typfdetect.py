# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty



from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement



class TypFdetect(DGSElement):
    """Protection fault-detection type."""

    __slots__ = (
        "ID",
        "fold_id",
        "loc_name",
        "chr_name",
        "for_name",
        "dat_src",
        "gnrl_modby",
        "atype",
        "rIp2",
        "rIe",
        "rIp1",
        "rU",
        "rZ",
        "rUp2",
        "rUz",
        "rTheta",
        "iSchemeStatus",
        "ioverc",
        "iundimp",
        "uitype",
        "iunit",
        "uunit",
        "iextern",
        "iaccel",
        "Tsr",
        "Kr",
        "gnrl_modif",
    )
    element_type = "TypFdetect"
    properties_list = [
        DgsProperty("ID", "a:40", "Object ID", py_name="ID"),
        DgsProperty("fold_id", "p", "Parent", py_name="fold_id"),
        DgsProperty("loc_name", "a:80", "loc_name", py_name="loc_name"),
        DgsProperty("chr_name", "a:40", "chr_name", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "for_name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "dat_src", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "gnrl_modby", py_name="gnrl_modby"),
        DgsProperty("atype", "a:5", "atype", py_name="atype"),
        DgsProperty("rIp2", "a:80", "rIp2", py_name="rIp2"),
        DgsProperty("rIe", "a:80", "rIe", py_name="rIe"),
        DgsProperty("rIp1", "a:80", "rIp1", py_name="rIp1"),
        DgsProperty("rU", "a:80", "rU", py_name="rU"),
        DgsProperty("rZ", "a:80", "rZ", py_name="rZ"),
        DgsProperty("rUp2", "a:80", "rUp2", py_name="rUp2"),
        DgsProperty("rUz", "a:80", "rUz", py_name="rUz"),
        DgsProperty("rTheta", "a:80", "rTheta", py_name="rTheta"),
        DgsProperty("iSchemeStatus", "i", "iSchemeStatus", py_name="iSchemeStatus"),
        DgsProperty("ioverc", "i", "ioverc", py_name="ioverc"),
        DgsProperty("iundimp", "i", "iundimp", py_name="iundimp"),
        DgsProperty("uitype", "i", "uitype", py_name="uitype"),
        DgsProperty("iunit", "i", "iunit", py_name="iunit"),
        DgsProperty("uunit", "i", "uunit", py_name="uunit"),
        DgsProperty("iextern", "i", "iextern", py_name="iextern"),
        DgsProperty("iaccel", "i", "iaccel", py_name="iaccel"),
        DgsProperty("Tsr", "r", "Tsr", py_name="Tsr"),
        DgsProperty("Kr", "r", "Kr", py_name="Kr"),
        DgsProperty("gnrl_modif", "i", "gnrl_modif", py_name="gnrl_modif"),
    ]

    def __init__(self) -> None:
        """Initialize the protection fault-detection type fields.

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
        self.rIp2: str = ""
        self.rIe: str = ""
        self.rIp1: str = ""
        self.rU: str = ""
        self.rZ: str = ""
        self.rUp2: str = ""
        self.rUz: str = ""
        self.rTheta: str = ""
        self.iSchemeStatus: int = 0
        self.ioverc: int = 0
        self.iundimp: int = 0
        self.uitype: int = 0
        self.iunit: int = 0
        self.uunit: int = 0
        self.iextern: int = 0
        self.iaccel: int = 0
        self.Tsr: float = 0.0
        self.Kr: float = 0.0
        self.gnrl_modif: int = 0

# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty



from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement



class TypDisdir(DGSElement):
    """Directional distance protection type."""

    __slots__ = (
        "ID",
        "fold_id",
        "loc_name",
        "chr_name",
        "for_name",
        "dat_src",
        "gnrl_modby",
        "aunit",
        "rphi",
        "ralpha",
        "rphisec",
        "rimin",
        "rumin",
        "iSchemeStatus",
        "iphases",
        "idirtp",
        "ichatp",
        "ioffset",
        "idirpos",
        "ifallback",
        "idirfixpos",
        "Ts",
        "Tr",
        "Kr",
        "gnrl_modif",
    )
    element_type = "TypDisdir"
    properties_list = [
        DgsProperty("ID", "a:40", "Object ID", py_name="ID"),
        DgsProperty("fold_id", "p", "Parent", py_name="fold_id"),
        DgsProperty("loc_name", "a:80", "loc_name", py_name="loc_name"),
        DgsProperty("chr_name", "a:40", "chr_name", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "for_name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "dat_src", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "gnrl_modby", py_name="gnrl_modby"),
        DgsProperty("aunit", "a:5", "aunit", py_name="aunit"),
        DgsProperty("rphi", "a:80", "rphi", py_name="rphi"),
        DgsProperty("ralpha", "a:80", "ralpha", py_name="ralpha"),
        DgsProperty("rphisec", "a:80", "rphisec", py_name="rphisec"),
        DgsProperty("rimin", "a:80", "rimin", py_name="rimin"),
        DgsProperty("rumin", "a:80", "rumin", py_name="rumin"),
        DgsProperty("iSchemeStatus", "i", "iSchemeStatus", py_name="iSchemeStatus"),
        DgsProperty("iphases", "i", "iphases", py_name="iphases"),
        DgsProperty("idirtp", "i", "idirtp", py_name="idirtp"),
        DgsProperty("ichatp", "i", "ichatp", py_name="ichatp"),
        DgsProperty("ioffset", "i", "ioffset", py_name="ioffset"),
        DgsProperty("idirpos", "i", "idirpos", py_name="idirpos"),
        DgsProperty("ifallback", "i", "ifallback", py_name="ifallback"),
        DgsProperty("idirfixpos", "i", "idirfixpos", py_name="idirfixpos"),
        DgsProperty("Ts", "r", "Ts", py_name="Ts"),
        DgsProperty("Tr", "r", "Tr", py_name="Tr"),
        DgsProperty("Kr", "r", "Kr", py_name="Kr"),
        DgsProperty("gnrl_modif", "i", "gnrl_modif", py_name="gnrl_modif"),
    ]

    def __init__(self) -> None:
        """Initialize the directional distance protection type fields.

        :return: None.
        """
        self.ID: str = ""
        self.fold_id: str | None = None
        self.loc_name: str = ""
        self.chr_name: str = ""
        self.for_name: str = ""
        self.dat_src: str = ""
        self.gnrl_modby: str = ""
        self.aunit: str = ""
        self.rphi: str = ""
        self.ralpha: str = ""
        self.rphisec: str = ""
        self.rimin: str = ""
        self.rumin: str = ""
        self.iSchemeStatus: int = 0
        self.iphases: int = 0
        self.idirtp: int = 0
        self.ichatp: int = 0
        self.ioffset: int = 0
        self.idirpos: int = 0
        self.ifallback: int = 0
        self.idirfixpos: int = 0
        self.Ts: float = 0.0
        self.Tr: float = 0.0
        self.Kr: float = 0.0
        self.gnrl_modif: int = 0

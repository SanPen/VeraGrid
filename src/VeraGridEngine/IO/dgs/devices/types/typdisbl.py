# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty



from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement



class TypDisbl(DGSElement):
    """Distance blocking type."""

    __slots__ = (
        "ID",
        "fold_id",
        "loc_name",
        "chr_name",
        "for_name",
        "dat_src",
        "gnrl_modby",
        "aunit",
        "sfiec",
        "sfansi",
        "rX",
        "rR",
        "rB",
        "rG",
        "rphi",
        "iSchemeStatus",
        "iphases",
        "izone",
        "ichatp",
        "iphip90",
        "imethod",
        "idigital",
        "Ts",
        "Tr",
        "Kr",
        "gnrl_modif",
    )
    element_type = "TypDisbl"
    properties_list = [
        DgsProperty("ID", "a:40", "Object ID", py_name="ID"),
        DgsProperty("fold_id", "p", "Parent", py_name="fold_id"),
        DgsProperty("loc_name", "a:80", "loc_name", py_name="loc_name"),
        DgsProperty("chr_name", "a:40", "chr_name", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "for_name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "dat_src", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "gnrl_modby", py_name="gnrl_modby"),
        DgsProperty("aunit", "a:5", "aunit", py_name="aunit"),
        DgsProperty("sfiec", "a:20", "sfiec", py_name="sfiec"),
        DgsProperty("sfansi", "a:20", "sfansi", py_name="sfansi"),
        DgsProperty("rX", "a:80", "rX", py_name="rX"),
        DgsProperty("rR", "a:80", "rR", py_name="rR"),
        DgsProperty("rB", "a:80", "rB", py_name="rB"),
        DgsProperty("rG", "a:80", "rG", py_name="rG"),
        DgsProperty("rphi", "a:80", "rphi", py_name="rphi"),
        DgsProperty("iSchemeStatus", "i", "iSchemeStatus", py_name="iSchemeStatus"),
        DgsProperty("iphases", "i", "iphases", py_name="iphases"),
        DgsProperty("izone", "i", "izone", py_name="izone"),
        DgsProperty("ichatp", "i", "ichatp", py_name="ichatp"),
        DgsProperty("iphip90", "i", "iphip90", py_name="iphip90"),
        DgsProperty("imethod", "i", "imethod", py_name="imethod"),
        DgsProperty("idigital", "i", "idigital", py_name="idigital"),
        DgsProperty("Ts", "r", "Ts", py_name="Ts"),
        DgsProperty("Tr", "r", "Tr", py_name="Tr"),
        DgsProperty("Kr", "r", "Kr", py_name="Kr"),
        DgsProperty("gnrl_modif", "i", "gnrl_modif", py_name="gnrl_modif"),
    ]

    def __init__(self) -> None:
        """Initialize the distance blocking type fields.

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
        self.sfiec: str = ""
        self.sfansi: str = ""
        self.rX: str = ""
        self.rR: str = ""
        self.rB: str = ""
        self.rG: str = ""
        self.rphi: str = ""
        self.iSchemeStatus: int = 0
        self.iphases: int = 0
        self.izone: int = 0
        self.ichatp: int = 0
        self.iphip90: int = 0
        self.imethod: int = 0
        self.idigital: int = 0
        self.Ts: float = 0.0
        self.Tr: float = 0.0
        self.Kr: float = 0.0
        self.gnrl_modif: int = 0

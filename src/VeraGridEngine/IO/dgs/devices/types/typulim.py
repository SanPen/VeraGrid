# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsexactoptionalproperty import DgsExactOptionalProperty
from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty



from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement



class TypUlim(DGSElement):
    """PowerFactory voltage-limit protection type."""

    __slots__ = ("ID", "loc_name", "fold_id", "chr_name", "for_name", "sfiec", "sfansi", "rUset", "rUang",
                 "rTdel", "ifunc", "itype", "puBaseV", "iunitu", "iunitt", "Tres", "Ts", "Kr",
        "dat_src",
        "gnrl_modby",
        "iSchemeStatus",
        "gnrl_modif",
    )
    element_type = "TypUlim"
    properties_list = [
        DgsProperty("ID", "a:40", "Object ID", py_name="ID"),
        DgsProperty("loc_name", "a:80", "Name", py_name="loc_name"),
        DgsProperty("fold_id", "p", "Parent", py_name="fold_id"),
        DgsProperty("chr_name", "a:40", "Description", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "Foreign name", py_name="for_name"),
        DgsProperty("sfiec", "a:20", "IEC designation", py_name="sfiec"),
        DgsProperty("sfansi", "a:20", "ANSI designation", py_name="sfansi"),
        DgsProperty("rUset", "a:80", "Voltage setting expression", py_name="rUset"),
        DgsProperty("rUang", "a:80", "Angle setting expression", py_name="rUang"),
        DgsProperty("rTdel", "a:80", "Time delay expression", py_name="rTdel"),
        DgsProperty("ifunc", "i", "Function", py_name="ifunc"),
        DgsProperty("itype", "i", "Protection type", py_name="itype"),
        DgsProperty("puBaseV", "i", "Per-unit voltage base option", py_name="puBaseV"),
        DgsProperty("iunitu", "i", "Voltage unit option", py_name="iunitu"),
        DgsProperty("iunitt", "i", "Time unit option", py_name="iunitt"),
        DgsProperty("Tres", "r", "Reset time", py_name="Tres"),
        DgsProperty("Ts", "r", "Time setting", py_name="Ts"),
        DgsProperty("Kr", "r", "Reset setting", py_name="Kr"),
        DgsExactOptionalProperty("dat_src", "a:6", "Stored TypUlim field dat_src", py_name="dat_src", optional=True),
        DgsExactOptionalProperty("gnrl_modby", "a:80", "Stored TypUlim field gnrl_modby", py_name="gnrl_modby", optional=True),
        DgsExactOptionalProperty("iSchemeStatus", "i", "Stored TypUlim field iSchemeStatus", py_name="iSchemeStatus", optional=True),
        DgsExactOptionalProperty("gnrl_modif", "i", "Stored TypUlim field gnrl_modif", py_name="gnrl_modif", optional=True),
    ]

    def __init__(self) -> None:
        """Initialize the voltage-limit type fields.

        :return: None.
        """
        self.ID: str = ""
        self.loc_name: str = ""
        self.fold_id: str = ""
        self.chr_name: str = ""
        self.for_name: str = ""
        self.sfiec: str = ""
        self.sfansi: str = ""
        self.rUset: str = ""
        self.rUang: str = ""
        self.rTdel: str = ""
        self.ifunc: int = 0
        self.itype: int = 0
        self.puBaseV: int = 0
        self.iunitu: int = 0
        self.iunitt: int = 0
        self.Tres: float = 0.0
        self.Ts: float = 0.0
        self.Kr: float = 0.0
        self.dat_src: str | None = None
        self.gnrl_modby: str | None = None
        self.iSchemeStatus: int | None = None
        self.gnrl_modif: int | None = None

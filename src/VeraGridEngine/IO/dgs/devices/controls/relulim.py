# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsexactoptionalproperty import DgsExactOptionalProperty
from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty



from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement



class RelUlim(DGSElement):
    """PowerFactory voltage-limit protection element."""

    __slots__ = ("root_id", "ID", "loc_name", "fold_id", "chr_name", "for_name", "outserv", "typ_id",
                 "usedLoop", "Uset", "Usetr", "Uang", "Tdel",
        "dat_src",
        "gnrl_modby",
        "iSchemeStatus",
        "gnrl_modif",
    )
    element_type = "RelUlim"
    properties_list = [
        DgsProperty("root_id", "p", "Source object", py_name="root_id", optional=True),
        DgsProperty("ID", "a:40", "Object ID", py_name="ID"),
        DgsProperty("loc_name", "a:80", "Name", py_name="loc_name"),
        DgsProperty("fold_id", "p", "Parent", py_name="fold_id"),
        DgsProperty("chr_name", "a:40", "Description", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "Foreign name", py_name="for_name"),
        DgsProperty("outserv", "i", "Out of service", py_name="outserv"),
        DgsProperty("typ_id", "p", "Protection type", py_name="typ_id"),
        DgsProperty("usedLoop", "i", "Measurement loop", py_name="usedLoop"),
        DgsProperty("Uset", "r", "Voltage setting", py_name="Uset"),
        DgsProperty("Usetr", "r", "Voltage reset setting", py_name="Usetr"),
        DgsProperty("Uang", "r", "Voltage angle setting", py_name="Uang"),
        DgsProperty("Tdel", "r", "Time delay", py_name="Tdel"),
        DgsExactOptionalProperty("dat_src", "a:6", "Stored RelUlim field dat_src", py_name="dat_src", optional=True),
        DgsExactOptionalProperty("gnrl_modby", "a:80", "Stored RelUlim field gnrl_modby", py_name="gnrl_modby", optional=True),
        DgsExactOptionalProperty("iSchemeStatus", "i", "Stored RelUlim field iSchemeStatus", py_name="iSchemeStatus", optional=True),
        DgsExactOptionalProperty("gnrl_modif", "i", "Stored RelUlim field gnrl_modif", py_name="gnrl_modif", optional=True),
    ]

    def __init__(self) -> None:
        """Initialize the voltage-limit settings.

        :return: None.
        """
        self.root_id: str | None = None
        self.ID: str = ""
        self.loc_name: str = ""
        self.fold_id: str = ""
        self.chr_name: str = ""
        self.for_name: str = ""
        self.outserv: int = 0
        self.typ_id: str = ""
        self.usedLoop: int = 0
        self.Uset: float = 0.0
        self.Usetr: float = 0.0
        self.Uang: float = 0.0
        self.Tdel: float = 0.0
        self.dat_src: str | None = None
        self.gnrl_modby: str | None = None
        self.iSchemeStatus: int | None = None
        self.gnrl_modif: int | None = None

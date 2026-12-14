# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty



from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement



class RelChar(DGSElement):
    """Characteristic protection element."""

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
        "resetdis",
        "idir",
        "ModFrame",
        "calcuse",
        "Ipset",
        "Ipsetr",
        "Tpset",
        "ResetT",
        "Tshift",
        "Tadder",
        "minresptime",
        "udeftmin",
        "udeftmax",
        "gnrl_modif",
        "typ_id",
        "pcharac",
    )
    element_type = "RelChar"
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
        DgsProperty("resetdis", "i", "resetdis", py_name="resetdis"),
        DgsProperty("idir", "i", "idir", py_name="idir"),
        DgsProperty("ModFrame", "i", "ModFrame", py_name="ModFrame"),
        DgsProperty("calcuse", "i", "calcuse", py_name="calcuse"),
        DgsProperty("Ipset", "r", "Ipset", py_name="Ipset"),
        DgsProperty("Ipsetr", "r", "Ipsetr", py_name="Ipsetr"),
        DgsProperty("Tpset", "r", "Tpset", py_name="Tpset"),
        DgsProperty("ResetT", "r", "ResetT", py_name="ResetT"),
        DgsProperty("Tshift", "r", "Tshift", py_name="Tshift"),
        DgsProperty("Tadder", "r", "Tadder", py_name="Tadder"),
        DgsProperty("minresptime", "r", "minresptime", py_name="minresptime"),
        DgsProperty("udeftmin", "r", "udeftmin", py_name="udeftmin"),
        DgsProperty("udeftmax", "r", "udeftmax", py_name="udeftmax"),
        DgsProperty("gnrl_modif", "i", "gnrl_modif", py_name="gnrl_modif"),
        DgsProperty("typ_id", "p", "typ_id", py_name="typ_id"),
        DgsProperty("pcharac", "p", "pcharac", py_name="pcharac"),
    ]

    def __init__(self) -> None:
        """Initialize the characteristic protection element fields.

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
        self.resetdis: int = 0
        self.idir: int = 0
        self.ModFrame: int = 0
        self.calcuse: int = 0
        self.Ipset: float = 0.0
        self.Ipsetr: float = 0.0
        self.Tpset: float = 0.0
        self.ResetT: float = 0.0
        self.Tshift: float = 0.0
        self.Tadder: float = 0.0
        self.minresptime: float = 0.0
        self.udeftmin: float = 0.0
        self.udeftmax: float = 0.0
        self.gnrl_modif: int = 0
        self.typ_id: str | None = None
        self.pcharac: str | None = None

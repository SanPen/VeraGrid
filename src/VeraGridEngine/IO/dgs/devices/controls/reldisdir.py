# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty



from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement



class RelDisdir(DGSElement):
    """Directional distance protection element."""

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
        "idir",
        "phi",
        "alpha",
        "phisec",
        "imin",
        "umin",
        "gnrl_modif",
        "typ_id",
    )
    element_type = "RelDisdir"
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
        DgsProperty("idir", "i", "idir", py_name="idir"),
        DgsProperty("phi", "r", "phi", py_name="phi"),
        DgsProperty("alpha", "r", "alpha", py_name="alpha"),
        DgsProperty("phisec", "r", "phisec", py_name="phisec"),
        DgsProperty("imin", "r", "imin", py_name="imin"),
        DgsProperty("umin", "r", "umin", py_name="umin"),
        DgsProperty("gnrl_modif", "i", "gnrl_modif", py_name="gnrl_modif"),
        DgsProperty("typ_id", "p", "Protection type", py_name="typ_id"),
    ]

    def __init__(self) -> None:
        """Initialize the directional distance protection element fields.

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
        self.idir: int = 0
        self.phi: float = 0.0
        self.alpha: float = 0.0
        self.phisec: float = 0.0
        self.imin: float = 0.0
        self.umin: float = 0.0
        self.gnrl_modif: int = 0
        self.typ_id: str | None = None

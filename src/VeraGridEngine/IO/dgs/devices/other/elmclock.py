# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty



from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement



class ElmClock(DGSElement):
    """PowerFactory clock used by protection and control models."""

    __slots__ = ("ID", "loc_name", "fold_id", "chr_name", "for_name", "dat_src", "gnrl_modby",
                 "iSchemeStatus", "outserv", "iopt_meas", "iAstabint", "Tp", "tonTp", "gnrl_modif",
                 "root_id", "typ_id", "raw_pfd_payload")
    element_type = "ElmClock"
    properties_list = [
        DgsProperty("ID", "a:40", "Object identifier", py_name="ID"),
        DgsProperty("loc_name", "a:80", "Name", py_name="loc_name"),
        DgsProperty("fold_id", "p", "Parent", py_name="fold_id"),
        DgsProperty("chr_name", "a:40", "Description", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "Foreign name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "Data source", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "Last modifying user", py_name="gnrl_modby"),
        DgsProperty("iSchemeStatus", "i", "Scheme status", py_name="iSchemeStatus"),
        DgsProperty("outserv", "i", "Out of service", py_name="outserv"),
        DgsProperty("iopt_meas", "i", "Measurement option", py_name="iopt_meas"),
        DgsProperty("iAstabint", "i", "Stability integration option", py_name="iAstabint"),
        DgsProperty("Tp", "r", "Clock period", py_name="Tp"),
        DgsProperty("tonTp", "r", "Timing parameter tonTp", py_name="tonTp"),
        DgsProperty("gnrl_modif", "i", "Modification timestamp", py_name="gnrl_modif"),
        DgsProperty("root_id", "p", "Source root", py_name="root_id"),
        DgsProperty("typ_id", "p", "Clock type", py_name="typ_id"),
    ]

    def __init__(self) -> None:
        """Initialize the clock data.

        :return: None.
        """
        self.ID: str = ""
        self.loc_name: str = ""
        self.fold_id: str | None = None
        self.chr_name: str = ""
        self.for_name: str = ""
        self.dat_src: str = ""
        self.gnrl_modby: str = ""
        self.iSchemeStatus: int = 0
        self.outserv: int = 0
        self.iopt_meas: int = 0
        self.iAstabint: int = 0
        self.Tp: float = 0.0
        self.tonTp: float = 0.0
        self.gnrl_modif: int = 0
        self.root_id: str | None = None
        self.typ_id: str | None = None
        self.raw_pfd_payload: bytes | None = None

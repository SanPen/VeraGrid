# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty



from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement



class RelMeasure(DGSElement):
    """Protection measurement element."""

    __slots__ = ("ID", "loc_name", "fold_id", "chr_name", "for_name", "dat_src", "gnrl_modby", "iSchemeStatus",
                 "gnrl_modif", "outserv", "icalI0", "icalU0", "iphase", "Inom", "Is", "Unom", "typ_id")
    element_type = "RelMeasure"
    properties_list = [
        DgsProperty("ID", "a:40", "Object ID", py_name="ID"),
        DgsProperty("loc_name", "a:80", "Name", py_name="loc_name"),
        DgsProperty("fold_id", "p", "Parent", py_name="fold_id"),
        DgsProperty("chr_name", "a:40", "Description", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "Foreign name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "Data source", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "Last modifying user", py_name="gnrl_modby"),
        DgsProperty("iSchemeStatus", "i", "Scheme status", py_name="iSchemeStatus"),
        DgsProperty("gnrl_modif", "i", "Modification timestamp", py_name="gnrl_modif"),
        DgsProperty("outserv", "i", "Out of service", py_name="outserv"),
        DgsProperty("icalI0", "i", "Zero-sequence current option", py_name="icalI0"),
        DgsProperty("icalU0", "i", "Zero-sequence voltage option", py_name="icalU0"),
        DgsProperty("iphase", "i", "Phase option", py_name="iphase"),
        DgsProperty("Inom", "r", "Nominal current", py_name="Inom"),
        DgsProperty("Is", "r", "Secondary current", py_name="Is"),
        DgsProperty("Unom", "r", "Nominal voltage", py_name="Unom"),
        DgsProperty("typ_id", "p", "Measurement type", py_name="typ_id"),
    ]

    def __init__(self) -> None:
        """Initialize the protection measurement element fields.

        :return: None.
        """
        self.ID: str = ""
        self.loc_name: str = ""
        self.fold_id: str = ""
        self.chr_name: str = ""
        self.for_name: str = ""
        self.dat_src: str = ""
        self.gnrl_modby: str = ""
        self.iSchemeStatus: int = 0
        self.gnrl_modif: int = 0
        self.outserv: int = 0
        self.icalI0: int = 0
        self.icalU0: int = 0
        self.iphase: int = 0
        self.Inom: float = 0.0
        self.Is: float = 0.0
        self.Unom: float = 0.0
        self.typ_id: str = ""

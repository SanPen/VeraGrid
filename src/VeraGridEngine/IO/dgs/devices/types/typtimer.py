# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty



from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement



class TypTimer(DGSElement):
    """Protection timer type."""

    __slots__ = ("ID", "loc_name", "fold_id", "chr_name", "for_name", "dat_src", "gnrl_modby", "iSchemeStatus",
                 "gnrl_modif", "rTdelay", "nphase", "iunit", "iresetdel")
    element_type = "TypTimer"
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
        DgsProperty("rTdelay", "a:80", "Delay expression", py_name="rTdelay"),
        DgsProperty("nphase", "i", "Number of phases", py_name="nphase"),
        DgsProperty("iunit", "i", "Time unit", py_name="iunit"),
        DgsProperty("iresetdel", "i", "Reset delay option", py_name="iresetdel"),
    ]

    def __init__(self) -> None:
        """Initialize the protection timer type fields.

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
        self.rTdelay: str = ""
        self.nphase: int = 0
        self.iunit: int = 0
        self.iresetdel: int = 0

# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty



from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement



class SetFormat(DGSElement):
    """PowerFactory drawing format and page margins."""

    __slots__ = ("ID", "loc_name", "fold_id", "chr_name", "for_name", "dat_src", "gnrl_modby", "iSchemeStatus",
                 "iSizeX", "iSizeY", "iLeft", "iRight", "iTop", "iBottom", "iLeftP", "iRightP", "iTopP",
                 "iBottomP", "gnrl_modif")
    element_type = "SetFormat"
    properties_list = [
        DgsProperty("ID", "a:40", "Object ID", py_name="ID"),
        DgsProperty("loc_name", "a:80", "Name", py_name="loc_name"),
        DgsProperty("fold_id", "p", "Parent", py_name="fold_id"),
        DgsProperty("chr_name", "a:40", "Description", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "Foreign name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "Data source", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "Last modifying user", py_name="gnrl_modby"),
        DgsProperty("iSchemeStatus", "i", "Scheme status", py_name="iSchemeStatus"),
        DgsProperty("iSizeX", "i", "Page width", py_name="iSizeX"),
        DgsProperty("iSizeY", "i", "Page height", py_name="iSizeY"),
        DgsProperty("iLeft", "i", "Left margin", py_name="iLeft"),
        DgsProperty("iRight", "i", "Right margin", py_name="iRight"),
        DgsProperty("iTop", "i", "Top margin", py_name="iTop"),
        DgsProperty("iBottom", "i", "Bottom margin", py_name="iBottom"),
        DgsProperty("iLeftP", "i", "Printed left margin", py_name="iLeftP"),
        DgsProperty("iRightP", "i", "Printed right margin", py_name="iRightP"),
        DgsProperty("iTopP", "i", "Printed top margin", py_name="iTopP"),
        DgsProperty("iBottomP", "i", "Printed bottom margin", py_name="iBottomP"),
        DgsProperty("gnrl_modif", "i", "Modification timestamp", py_name="gnrl_modif"),
    ]

    def __init__(self) -> None:
        """Initialize drawing-format fields.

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
        self.iSizeX: int = 0
        self.iSizeY: int = 0
        self.iLeft: int = 0
        self.iRight: int = 0
        self.iTop: int = 0
        self.iBottom: int = 0
        self.iLeftP: int = 0
        self.iRightP: int = 0
        self.iTopP: int = 0
        self.iBottomP: int = 0
        self.gnrl_modif: int = 0

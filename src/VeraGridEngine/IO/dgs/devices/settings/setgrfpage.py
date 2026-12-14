# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty



from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement



class SetGrfpage(DGSElement):
    """PowerFactory diagram page and drawing-frame settings."""

    __slots__ = ("root_id", "ID", "loc_name", "fold_id", "chr_name", "for_name", "dat_src", "gnrl_modby", "aDrwFrm",
                 "iSchemeStatus", "iDrwFrm", "gnrl_modif", "pDrwFrm")
    element_type = "SetGrfpage"
    properties_list = [
        DgsProperty("root_id", "p", "Source object", py_name="root_id", optional=True),
        DgsProperty("ID", "a:40", "Object ID", py_name="ID"),
        DgsProperty("loc_name", "a:80", "Name", py_name="loc_name"),
        DgsProperty("fold_id", "p", "Parent", py_name="fold_id"),
        DgsProperty("chr_name", "a:40", "Description", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "Foreign name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "Data source", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "Last modifying user", py_name="gnrl_modby"),
        DgsProperty("aDrwFrm", "a:80", "Drawing frame name", py_name="aDrwFrm"),
        DgsProperty("iSchemeStatus", "i", "Scheme status", py_name="iSchemeStatus"),
        DgsProperty("iDrwFrm", "i", "Drawing frame option", py_name="iDrwFrm"),
        DgsProperty("gnrl_modif", "i", "Modification timestamp", py_name="gnrl_modif"),
        DgsProperty("pDrwFrm", "p", "Drawing frame", py_name="pDrwFrm"),
    ]

    def __init__(self) -> None:
        """Initialize the diagram page fields.

        :return: None.
        """
        self.root_id: str | None = None
        self.ID: str = ""
        self.loc_name: str = ""
        self.fold_id: str = ""
        self.chr_name: str = ""
        self.for_name: str = ""
        self.dat_src: str = ""
        self.gnrl_modby: str = ""
        self.aDrwFrm: str = ""
        self.iSchemeStatus: int = 0
        self.iDrwFrm: int = 0
        self.gnrl_modif: int = 0
        self.pDrwFrm: str = ""

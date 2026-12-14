# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsexactoptionalproperty import DgsExactOptionalProperty
from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty



from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement



class ElmOwner(DGSElement):
    """PowerFactory equipment owner."""

    __slots__ = ("ID", "loc_name", "fold_id", "for_name", "chr_name", "icolor",
        "dat_src",
        "gnrl_modby",
        "appr_modby",
        "iSchemeStatus",
        "appr_status",
        "gnrl_modif",
        "appr_modif",
    )
    element_type = "ElmOwner"
    properties_list = [
        DgsProperty("ID", "a:40", "Object ID", py_name="ID"),
        DgsProperty("loc_name", "a:80", "Name", py_name="loc_name"),
        DgsProperty("fold_id", "p", "Parent", py_name="fold_id"),
        DgsProperty("for_name", "a:100", "Foreign name", py_name="for_name"),
        DgsProperty("chr_name", "a:40", "Description", py_name="chr_name"),
        DgsProperty("icolor", "i", "Colour", py_name="icolor"),
        DgsExactOptionalProperty("dat_src", "a:6", "Stored ElmOwner field dat_src", py_name="dat_src", optional=True),
        DgsExactOptionalProperty("gnrl_modby", "a:80", "Stored ElmOwner field gnrl_modby", py_name="gnrl_modby", optional=True),
        DgsExactOptionalProperty("appr_modby", "a:80", "Stored ElmOwner field appr_modby", py_name="appr_modby", optional=True),
        DgsExactOptionalProperty("iSchemeStatus", "i", "Stored ElmOwner field iSchemeStatus", py_name="iSchemeStatus", optional=True),
        DgsExactOptionalProperty("appr_status", "i", "Stored ElmOwner field appr_status", py_name="appr_status", optional=True),
        DgsExactOptionalProperty("gnrl_modif", "i", "Stored ElmOwner field gnrl_modif", py_name="gnrl_modif", optional=True),
        DgsExactOptionalProperty("appr_modif", "i", "Stored ElmOwner field appr_modif", py_name="appr_modif", optional=True),
    ]

    def __init__(self) -> None:
        """Initialize the owner fields.

        :return: None.
        """
        self.ID: str = ""
        self.loc_name: str = ""
        self.fold_id: str = ""
        self.for_name: str = ""
        self.chr_name: str = ""
        self.icolor: int = 0
        self.dat_src: str | None = None
        self.gnrl_modby: str | None = None
        self.appr_modby: str | None = None
        self.iSchemeStatus: int | None = None
        self.appr_status: int | None = None
        self.gnrl_modif: int | None = None
        self.appr_modif: int | None = None

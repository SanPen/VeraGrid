# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsexactoptionalproperty import DgsExactOptionalProperty
from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty



from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement



class TypFmeas(DGSElement):
    """PowerFactory frequency measurement type."""

    __slots__ = ("ID", "loc_name", "fold_id", "chr_name", "for_name", "rUnom", "rTfe", "rFnom", "idigital", "umin",
        "dat_src",
        "gnrl_modby",
        "iSchemeStatus",
        "gnrl_modif",
    )
    element_type = "TypFmeas"
    properties_list = [
        DgsProperty("ID", "a:40", "Object ID", py_name="ID"),
        DgsProperty("loc_name", "a:80", "Name", py_name="loc_name"),
        DgsProperty("fold_id", "p", "Parent", py_name="fold_id"),
        DgsProperty("chr_name", "a:40", "Description", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "Foreign name", py_name="for_name"),
        DgsProperty("rUnom", "a:80", "Nominal voltage expression", py_name="rUnom"),
        DgsProperty("rTfe", "a:80", "Measurement time expression", py_name="rTfe"),
        DgsProperty("rFnom", "a:80", "Nominal frequency expression", py_name="rFnom"),
        DgsProperty("idigital", "i", "Digital measurement option", py_name="idigital"),
        DgsProperty("umin", "r", "Minimum voltage", py_name="umin"),
        DgsExactOptionalProperty("dat_src", "a:6", "Stored TypFmeas field dat_src", py_name="dat_src", optional=True),
        DgsExactOptionalProperty("gnrl_modby", "a:80", "Stored TypFmeas field gnrl_modby", py_name="gnrl_modby", optional=True),
        DgsExactOptionalProperty("iSchemeStatus", "i", "Stored TypFmeas field iSchemeStatus", py_name="iSchemeStatus", optional=True),
        DgsExactOptionalProperty("gnrl_modif", "i", "Stored TypFmeas field gnrl_modif", py_name="gnrl_modif", optional=True),
    ]

    def __init__(self) -> None:
        """Initialize frequency measurement type fields.

        :return: None.
        """
        self.ID: str = ""
        self.loc_name: str = ""
        self.fold_id: str = ""
        self.chr_name: str = ""
        self.for_name: str = ""
        self.rUnom: str = ""
        self.rTfe: str = ""
        self.rFnom: str = ""
        self.idigital: int = 0
        self.umin: float = 0.0
        self.dat_src: str | None = None
        self.gnrl_modby: str | None = None
        self.iSchemeStatus: int | None = None
        self.gnrl_modif: int | None = None

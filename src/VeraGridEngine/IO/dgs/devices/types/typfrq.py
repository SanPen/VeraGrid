# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsexactoptionalproperty import DgsExactOptionalProperty
from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty



from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement



class TypFrq(DGSElement):
    """PowerFactory frequency protection type."""

    __slots__ = ("ID", "loc_name", "fold_id", "chr_name", "for_name", "rFset", "rdFset", "rKsample",
                 "rTdel", "itype", "triggertype", "ireset", "iunitt", "iunitf", "iunitdf", "iNegatedfdt", "Tres",
        "dat_src",
        "gnrl_modby",
        "iSchemeStatus",
        "gnrl_modif",
    )
    element_type = "TypFrq"
    properties_list = [
        DgsProperty("ID", "a:40", "Object ID", py_name="ID"),
        DgsProperty("loc_name", "a:80", "Name", py_name="loc_name"),
        DgsProperty("fold_id", "p", "Parent", py_name="fold_id"),
        DgsProperty("chr_name", "a:40", "Description", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "Foreign name", py_name="for_name"),
        DgsProperty("rFset", "a:80", "Frequency setting expression", py_name="rFset"),
        DgsProperty("rdFset", "a:80", "Frequency change setting expression", py_name="rdFset"),
        DgsProperty("rKsample", "a:80", "Sampling setting expression", py_name="rKsample"),
        DgsProperty("rTdel", "a:80", "Time delay expression", py_name="rTdel"),
        DgsProperty("itype", "i", "Protection type", py_name="itype"),
        DgsProperty("triggertype", "i", "Trigger type", py_name="triggertype"),
        DgsProperty("ireset", "i", "Reset option", py_name="ireset"),
        DgsProperty("iunitt", "i", "Time unit option", py_name="iunitt"),
        DgsProperty("iunitf", "i", "Frequency unit option", py_name="iunitf"),
        DgsProperty("iunitdf", "i", "Frequency change unit option", py_name="iunitdf"),
        DgsProperty("iNegatedfdt", "i", "Frequency derivative option", py_name="iNegatedfdt"),
        DgsProperty("Tres", "r", "Reset time", py_name="Tres"),
        DgsExactOptionalProperty("dat_src", "a:6", "Stored TypFrq field dat_src", py_name="dat_src", optional=True),
        DgsExactOptionalProperty("gnrl_modby", "a:80", "Stored TypFrq field gnrl_modby", py_name="gnrl_modby", optional=True),
        DgsExactOptionalProperty("iSchemeStatus", "i", "Stored TypFrq field iSchemeStatus", py_name="iSchemeStatus", optional=True),
        DgsExactOptionalProperty("gnrl_modif", "i", "Stored TypFrq field gnrl_modif", py_name="gnrl_modif", optional=True),
    ]

    def __init__(self) -> None:
        """Initialize the frequency protection type fields.

        :return: None.
        """
        self.ID: str = ""
        self.loc_name: str = ""
        self.fold_id: str = ""
        self.chr_name: str = ""
        self.for_name: str = ""
        self.rFset: str = ""
        self.rdFset: str = ""
        self.rKsample: str = ""
        self.rTdel: str = ""
        self.itype: int = 0
        self.triggertype: int = 0
        self.ireset: int = 0
        self.iunitt: int = 0
        self.iunitf: int = 0
        self.iunitdf: int = 0
        self.iNegatedfdt: int = 0
        self.Tres: float = 0.0
        self.dat_src: str | None = None
        self.gnrl_modby: str | None = None
        self.iSchemeStatus: int | None = None
        self.gnrl_modif: int | None = None

# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsexactoptionalproperty import DgsExactOptionalProperty
from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty



from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement



class ElmGndswt(DGSElement):
    """PowerFactory grounding switch and its electrical connection."""

    __slots__ = ("ID", "loc_name", "fold_id", "outserv", "on_off", "constr", "nphase", "nneutral",
                 "idetail", "GPSlat", "GPSlon", "typ_id", "bus1", "doc_id", "pOwner", "pOperator",
        "chr_name",
        "for_name",
        "dat_src",
        "gnrl_modby",
        "sernum",
        "commissionDate",
        "appr_modby",
        "iSchemeStatus",
        "appr_status",
        "gnrl_modif",
        "appr_modif",
        "root_id",
    )
    element_type = "ElmGndswt"
    properties_list = [
        DgsProperty("ID", "a:40", "Object identifier", py_name="ID"),
        DgsProperty("loc_name", "a:80", "Switch name", py_name="loc_name"),
        DgsProperty("fold_id", "p", "Parent object", py_name="fold_id"),
        DgsProperty("outserv", "i", "Out of service", py_name="outserv"),
        DgsProperty("on_off", "i", "Switch state", py_name="on_off"),
        DgsProperty("constr", "i", "Construction", py_name="constr"),
        DgsProperty("nphase", "i", "Number of phases", py_name="nphase"),
        DgsProperty("nneutral", "i", "Number of neutrals", py_name="nneutral"),
        DgsProperty("idetail", "i", "Detailed representation", py_name="idetail"),
        DgsProperty("GPSlat", "r", "Latitude", py_name="GPSlat"),
        DgsProperty("GPSlon", "r", "Longitude", py_name="GPSlon"),
        DgsProperty("typ_id", "p", "Switch type", py_name="typ_id"),
        DgsProperty("bus1", "p", "Connected cubicle", py_name="bus1"),
        DgsProperty("doc_id", "p", "Documentation", py_name="doc_id"),
        DgsProperty("pOwner", "p", "Owner", py_name="pOwner"),
        DgsProperty("pOperator", "p", "Operator", py_name="pOperator"),
        DgsExactOptionalProperty("chr_name", "a:40", "Stored ElmGndswt field chr_name", py_name="chr_name", optional=True),
        DgsExactOptionalProperty("for_name", "a:100", "Stored ElmGndswt field for_name", py_name="for_name", optional=True),
        DgsExactOptionalProperty("dat_src", "a:6", "Stored ElmGndswt field dat_src", py_name="dat_src", optional=True),
        DgsExactOptionalProperty("gnrl_modby", "a:80", "Stored ElmGndswt field gnrl_modby", py_name="gnrl_modby", optional=True),
        DgsExactOptionalProperty("sernum", "a:40", "Stored ElmGndswt field sernum", py_name="sernum", optional=True),
        DgsExactOptionalProperty("commissionDate", "a:21", "Stored ElmGndswt field commissionDate", py_name="commissionDate", optional=True),
        DgsExactOptionalProperty("appr_modby", "a:80", "Stored ElmGndswt field appr_modby", py_name="appr_modby", optional=True),
        DgsExactOptionalProperty("iSchemeStatus", "i", "Stored ElmGndswt field iSchemeStatus", py_name="iSchemeStatus", optional=True),
        DgsExactOptionalProperty("appr_status", "i", "Stored ElmGndswt field appr_status", py_name="appr_status", optional=True),
        DgsExactOptionalProperty("gnrl_modif", "i", "Stored ElmGndswt field gnrl_modif", py_name="gnrl_modif", optional=True),
        DgsExactOptionalProperty("appr_modif", "i", "Stored ElmGndswt field appr_modif", py_name="appr_modif", optional=True),
        DgsProperty("root_id", "p", "Stored ElmGndswt reference root_id", py_name="root_id", optional=True),
    ]

    def __init__(self) -> None:
        """Initialize the switch fields.

        :return: None.
        """
        self.ID: str = ""
        self.loc_name: str = ""
        self.fold_id: str | None = None
        self.outserv: int = 0
        self.on_off: int = 0
        self.constr: int = 0
        self.nphase: int = 0
        self.nneutral: int = 0
        self.idetail: int = 0
        self.GPSlat: float = 0.0
        self.GPSlon: float = 0.0
        self.typ_id: str | None = None
        self.bus1: str | None = None
        self.doc_id: str | None = None
        self.pOwner: str | None = None
        self.pOperator: str | None = None
        self.chr_name: str | None = None
        self.for_name: str | None = None
        self.dat_src: str | None = None
        self.gnrl_modby: str | None = None
        self.sernum: str | None = None
        self.commissionDate: str | None = None
        self.appr_modby: str | None = None
        self.iSchemeStatus: int | None = None
        self.appr_status: int | None = None
        self.gnrl_modif: int | None = None
        self.appr_modif: int | None = None
        self.root_id: str | None = None

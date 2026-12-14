# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsexactoptionalproperty import DgsExactOptionalProperty
from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty



from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement



class ElmNec(DGSElement):
    """PowerFactory neutral earthing connection."""

    __slots__ = ("ID", "loc_name", "fold_id", "for_name", "chr_name", "outserv", "iintgnd", "ignd",
                 "Unom", "Curn", "Ithlim", "Tkr", "R0", "X0", "Re", "Xe", "bus1", "bus1n",
        "dat_src",
        "gnrl_modby",
        "sernum",
        "manuf",
        "commissionDate",
        "appr_modby",
        "iSchemeStatus",
        "constr",
        "appr_status",
        "GPSlat",
        "GPSlon",
        "gnrl_modif",
        "appr_modif",
        "root_id",
        "fcharR0",
        "fcharL0",
        "fcharRe",
        "fcharLe",
        "doc_id",
        "pOwner",
        "pOperator",
    )
    element_type = "ElmNec"
    properties_list = [
        DgsProperty("ID", "a:40", "Object ID", py_name="ID"),
        DgsProperty("loc_name", "a:80", "Name", py_name="loc_name"),
        DgsProperty("fold_id", "p", "Parent", py_name="fold_id"),
        DgsProperty("for_name", "a:100", "Foreign name", py_name="for_name"),
        DgsProperty("chr_name", "a:40", "Description", py_name="chr_name"),
        DgsProperty("outserv", "i", "Out of service", py_name="outserv"),
        DgsProperty("iintgnd", "i", "Internal grounding", py_name="iintgnd"),
        DgsProperty("ignd", "i", "Grounding option", py_name="ignd"),
        DgsProperty("Unom", "r", "Nominal voltage", py_name="Unom"),
        DgsProperty("Curn", "r", "Nominal current", py_name="Curn"),
        DgsProperty("Ithlim", "r", "Thermal current limit", py_name="Ithlim"),
        DgsProperty("Tkr", "r", "Thermal time", py_name="Tkr"),
        DgsProperty("R0", "r", "Zero-sequence resistance", py_name="R0"),
        DgsProperty("X0", "r", "Zero-sequence reactance", py_name="X0"),
        DgsProperty("Re", "r", "Earthing resistance", py_name="Re"),
        DgsProperty("Xe", "r", "Earthing reactance", py_name="Xe"),
        DgsProperty("bus1", "p", "Terminal", py_name="bus1"),
        DgsProperty("bus1n", "p", "Neutral terminal", py_name="bus1n"),
        DgsExactOptionalProperty("dat_src", "a:6", "Stored ElmNec field dat_src", py_name="dat_src", optional=True),
        DgsExactOptionalProperty("gnrl_modby", "a:80", "Stored ElmNec field gnrl_modby", py_name="gnrl_modby", optional=True),
        DgsExactOptionalProperty("sernum", "a:40", "Stored ElmNec field sernum", py_name="sernum", optional=True),
        DgsExactOptionalProperty("manuf", "a:40", "Stored ElmNec field manuf", py_name="manuf", optional=True),
        DgsExactOptionalProperty("commissionDate", "a:21", "Stored ElmNec field commissionDate", py_name="commissionDate", optional=True),
        DgsExactOptionalProperty("appr_modby", "a:80", "Stored ElmNec field appr_modby", py_name="appr_modby", optional=True),
        DgsExactOptionalProperty("iSchemeStatus", "i", "Stored ElmNec field iSchemeStatus", py_name="iSchemeStatus", optional=True),
        DgsExactOptionalProperty("constr", "i", "Stored ElmNec field constr", py_name="constr", optional=True),
        DgsExactOptionalProperty("appr_status", "i", "Stored ElmNec field appr_status", py_name="appr_status", optional=True),
        DgsExactOptionalProperty("GPSlat", "r", "Stored ElmNec field GPSlat", py_name="GPSlat", optional=True),
        DgsExactOptionalProperty("GPSlon", "r", "Stored ElmNec field GPSlon", py_name="GPSlon", optional=True),
        DgsExactOptionalProperty("gnrl_modif", "i", "Stored ElmNec field gnrl_modif", py_name="gnrl_modif", optional=True),
        DgsExactOptionalProperty("appr_modif", "i", "Stored ElmNec field appr_modif", py_name="appr_modif", optional=True),
        DgsProperty("root_id", "p", "Stored ElmNec reference root_id", py_name="root_id", optional=True),
        DgsProperty("fcharR0", "p", "Stored ElmNec reference fcharR0", py_name="fcharR0", optional=True),
        DgsProperty("fcharL0", "p", "Stored ElmNec reference fcharL0", py_name="fcharL0", optional=True),
        DgsProperty("fcharRe", "p", "Stored ElmNec reference fcharRe", py_name="fcharRe", optional=True),
        DgsProperty("fcharLe", "p", "Stored ElmNec reference fcharLe", py_name="fcharLe", optional=True),
        DgsProperty("doc_id", "p", "Stored ElmNec reference doc_id", py_name="doc_id", optional=True),
        DgsProperty("pOwner", "p", "Stored ElmNec reference pOwner", py_name="pOwner", optional=True),
        DgsProperty("pOperator", "p", "Stored ElmNec reference pOperator", py_name="pOperator", optional=True),
    ]

    def __init__(self) -> None:
        """Initialize the neutral earthing fields.

        :return: None.
        """
        self.ID: str = ""
        self.loc_name: str = ""
        self.fold_id: str = ""
        self.for_name: str = ""
        self.chr_name: str = ""
        self.outserv: int = 0
        self.iintgnd: int = 0
        self.ignd: int = 0
        self.Unom: float = 0.0
        self.Curn: float = 0.0
        self.Ithlim: float = 0.0
        self.Tkr: float = 0.0
        self.R0: float = 0.0
        self.X0: float = 0.0
        self.Re: float = 0.0
        self.Xe: float = 0.0
        self.bus1: str = ""
        self.bus1n: str = ""
        self.dat_src: str | None = None
        self.gnrl_modby: str | None = None
        self.sernum: str | None = None
        self.manuf: str | None = None
        self.commissionDate: str | None = None
        self.appr_modby: str | None = None
        self.iSchemeStatus: int | None = None
        self.constr: int | None = None
        self.appr_status: int | None = None
        self.GPSlat: float | None = None
        self.GPSlon: float | None = None
        self.gnrl_modif: int | None = None
        self.appr_modif: int | None = None
        self.root_id: str | None = None
        self.fcharR0: str | None = None
        self.fcharL0: str | None = None
        self.fcharRe: str | None = None
        self.fcharLe: str | None = None
        self.doc_id: str | None = None
        self.pOwner: str | None = None
        self.pOperator: str | None = None

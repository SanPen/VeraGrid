# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsexactoptionalproperty import DgsExactOptionalProperty
from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty



from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement



class ElmBranch(DGSElement):
    """
    Branch element container (PowerFactory/DGS).

    Notes
    -----
    ElmBranch is a hierarchical container used to organize the project/model and
    the single-line diagram. It does NOT define electrical connectivity.
    """
    __slots__ = (
        "ID",
        "loc_name",
        "for_name",
        "fold_id",
        "iDatCon0",
        "iDatCon1",
        "chr_name",
        "dat_src",
        "gnrl_modby",
        "appr_modby",
        "sernum",
        "iSchemeStatus",
        "appr_status",
        "ishcbrch",
        "iperfect",
        "fshcloc",
        "gnrl_modif",
        "appr_modif",
        "root_id",
        "circuit",
        "p_conn0",
        "p_conn1",
        "pOwner",
        "pOperator",
        "pDiagram",
        "pStoch",
    )
    element_type = 'ElmBranch'
    properties_list = [
        DgsProperty('ID', 'a:40', 'DGS field ID (a:40)', py_name='ID'),
        DgsProperty('loc_name', 'a:80', 'DGS field loc_name (a:80)', py_name='loc_name'),
        DgsProperty('for_name', 'a:100', 'DGS field for_name (a:100)', py_name='for_name'),
        DgsProperty('fold_id', 'p', 'DGS field fold_id (p)', py_name='fold_id'),
        DgsProperty('iDatCon0', 'i', 'DGS field iDatCon0 (i)', py_name='iDatCon0'),
        DgsProperty('iDatCon1', 'i', 'DGS field iDatCon1 (i)', py_name='iDatCon1'),
        DgsExactOptionalProperty("chr_name", "a:40", "Stored ElmBranch field chr_name", py_name="chr_name", optional=True),
        DgsExactOptionalProperty("dat_src", "a:6", "Stored ElmBranch field dat_src", py_name="dat_src", optional=True),
        DgsExactOptionalProperty("gnrl_modby", "a:80", "Stored ElmBranch field gnrl_modby", py_name="gnrl_modby", optional=True),
        DgsExactOptionalProperty("appr_modby", "a:80", "Stored ElmBranch field appr_modby", py_name="appr_modby", optional=True),
        DgsExactOptionalProperty("sernum", "a:40", "Stored ElmBranch field sernum", py_name="sernum", optional=True),
        DgsExactOptionalProperty("iSchemeStatus", "i", "Stored ElmBranch field iSchemeStatus", py_name="iSchemeStatus", optional=True),
        DgsExactOptionalProperty("appr_status", "i", "Stored ElmBranch field appr_status", py_name="appr_status", optional=True),
        DgsExactOptionalProperty("ishcbrch", "i", "Stored ElmBranch field ishcbrch", py_name="ishcbrch", optional=True),
        DgsExactOptionalProperty("iperfect", "i", "Stored ElmBranch field iperfect", py_name="iperfect", optional=True),
        DgsExactOptionalProperty("fshcloc", "r", "Stored ElmBranch field fshcloc", py_name="fshcloc", optional=True),
        DgsExactOptionalProperty("gnrl_modif", "i", "Stored ElmBranch field gnrl_modif", py_name="gnrl_modif", optional=True),
        DgsExactOptionalProperty("appr_modif", "i", "Stored ElmBranch field appr_modif", py_name="appr_modif", optional=True),
        DgsProperty("root_id", "p", "Stored ElmBranch reference root_id", py_name="root_id", optional=True),
        DgsProperty("circuit", "p", "Stored ElmBranch reference circuit", py_name="circuit", optional=True),
        DgsProperty("p_conn0", "p", "Stored ElmBranch reference p_conn0", py_name="p_conn0", optional=True),
        DgsProperty("p_conn1", "p", "Stored ElmBranch reference p_conn1", py_name="p_conn1", optional=True),
        DgsProperty("pOwner", "p", "Stored ElmBranch reference pOwner", py_name="pOwner", optional=True),
        DgsProperty("pOperator", "p", "Stored ElmBranch reference pOperator", py_name="pOperator", optional=True),
        DgsProperty("pDiagram", "p", "Stored ElmBranch reference pDiagram", py_name="pDiagram", optional=True),
        DgsProperty("pStoch", "p", "Stored ElmBranch reference pStoch", py_name="pStoch", optional=True),
    ]

    def __init__(self) -> None:
        self.ID: str = ""
        self.loc_name: str = ""
        self.for_name: str = ""
        self.fold_id: str = ""
        self.iDatCon0: int = 0
        self.iDatCon1: int = 0
        self.chr_name: str | None = None
        self.dat_src: str | None = None
        self.gnrl_modby: str | None = None
        self.appr_modby: str | None = None
        self.sernum: str | None = None
        self.iSchemeStatus: int | None = None
        self.appr_status: int | None = None
        self.ishcbrch: int | None = None
        self.iperfect: int | None = None
        self.fshcloc: float | None = None
        self.gnrl_modif: int | None = None
        self.appr_modif: int | None = None
        self.root_id: str | None = None
        self.circuit: str | None = None
        self.p_conn0: str | None = None
        self.p_conn1: str | None = None
        self.pOwner: str | None = None
        self.pOperator: str | None = None
        self.pDiagram: str | None = None
        self.pStoch: str | None = None

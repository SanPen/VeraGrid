# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsexactoptionalproperty import DgsExactOptionalProperty
from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty



from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement



class ElmNet(DGSElement):
    __slots__ = (
        "ID",
        "loc_name",
        "fold_id",
        "frnom",
        "for_name",
        "pDiagram",
        "chr_name",
        "dat_src",
        "gnrl_modby",
        "appr_modby",
        "iSchemeStatus",
        "appr_status",
        "isummary",
        "fictborder",
        "icolor",
        "iInterChg",
        "isConsSpinReserve",
        "dpl1",
        "dpl2",
        "dpl3",
        "dpl4",
        "dpl5",
        "dpl6",
        "dpl7",
        "dpl8",
        "dpl9",
        "dpl10",
        "InterPset",
        "spinReserve",
        "gnrl_modif",
        "appr_modif",
        "root_id",
        "desc",
        "cimRdfId",
    )
    element_type = 'ElmNet'
    properties_list = [
        DgsProperty('ID', 'a:40', 'DGS field ID (a:40)', py_name='ID'),
        DgsProperty('loc_name', 'a:40', 'DGS field loc_name (a:40)', py_name='loc_name'),
        DgsProperty('fold_id', 'p', 'DGS field fold_id (p)', py_name='fold_id'),
        DgsProperty('frnom', 'r', 'Nominal Frequency in Hz', py_name='frnom'),
        DgsProperty('for_name', 'a:50', 'DGS field for_name (a:50)', py_name='for_name'),
        DgsProperty('pDiagram', 'p', 'Diagram in IntGrfnet', py_name='pDiagram'),
        DgsExactOptionalProperty("chr_name", "a:40", "Stored ElmNet field chr_name", py_name="chr_name", optional=True),
        DgsExactOptionalProperty("dat_src", "a:6", "Stored ElmNet field dat_src", py_name="dat_src", optional=True),
        DgsExactOptionalProperty("gnrl_modby", "a:80", "Stored ElmNet field gnrl_modby", py_name="gnrl_modby", optional=True),
        DgsExactOptionalProperty("appr_modby", "a:80", "Stored ElmNet field appr_modby", py_name="appr_modby", optional=True),
        DgsExactOptionalProperty("iSchemeStatus", "i", "Stored ElmNet field iSchemeStatus", py_name="iSchemeStatus", optional=True),
        DgsExactOptionalProperty("appr_status", "i", "Stored ElmNet field appr_status", py_name="appr_status", optional=True),
        DgsExactOptionalProperty("isummary", "i", "Stored ElmNet field isummary", py_name="isummary", optional=True),
        DgsExactOptionalProperty("fictborder", "i", "Stored ElmNet field fictborder", py_name="fictborder", optional=True),
        DgsExactOptionalProperty("icolor", "i", "Stored ElmNet field icolor", py_name="icolor", optional=True),
        DgsExactOptionalProperty("iInterChg", "i", "Stored ElmNet field iInterChg", py_name="iInterChg", optional=True),
        DgsExactOptionalProperty("isConsSpinReserve", "i", "Stored ElmNet field isConsSpinReserve", py_name="isConsSpinReserve", optional=True),
        DgsExactOptionalProperty("dpl1", "r", "Stored ElmNet field dpl1", py_name="dpl1", optional=True),
        DgsExactOptionalProperty("dpl2", "r", "Stored ElmNet field dpl2", py_name="dpl2", optional=True),
        DgsExactOptionalProperty("dpl3", "r", "Stored ElmNet field dpl3", py_name="dpl3", optional=True),
        DgsExactOptionalProperty("dpl4", "r", "Stored ElmNet field dpl4", py_name="dpl4", optional=True),
        DgsExactOptionalProperty("dpl5", "r", "Stored ElmNet field dpl5", py_name="dpl5", optional=True),
        DgsExactOptionalProperty("dpl6", "r", "Stored ElmNet field dpl6", py_name="dpl6", optional=True),
        DgsExactOptionalProperty("dpl7", "r", "Stored ElmNet field dpl7", py_name="dpl7", optional=True),
        DgsExactOptionalProperty("dpl8", "r", "Stored ElmNet field dpl8", py_name="dpl8", optional=True),
        DgsExactOptionalProperty("dpl9", "r", "Stored ElmNet field dpl9", py_name="dpl9", optional=True),
        DgsExactOptionalProperty("dpl10", "r", "Stored ElmNet field dpl10", py_name="dpl10", optional=True),
        DgsExactOptionalProperty("InterPset", "r", "Stored ElmNet field InterPset", py_name="InterPset", optional=True),
        DgsExactOptionalProperty("spinReserve", "r", "Stored ElmNet field spinReserve", py_name="spinReserve", optional=True),
        DgsExactOptionalProperty("gnrl_modif", "i", "Stored ElmNet field gnrl_modif", py_name="gnrl_modif", optional=True),
        DgsExactOptionalProperty("appr_modif", "i", "Stored ElmNet field appr_modif", py_name="appr_modif", optional=True),
        DgsProperty("root_id", "p", "Stored ElmNet reference root_id", py_name="root_id", optional=True),
        DgsExactOptionalProperty("desc", "a:2048", "Stored ElmNet desc", py_name="desc", optional=True),
        DgsExactOptionalProperty("cimRdfId", "a:2048", "Stored ElmNet cimRdfId", py_name="cimRdfId", optional=True),
    ]

    def __init__(self) -> None:
        self.ID: str = ""
        self.loc_name: str = ""
        self.fold_id: str = ""
        self.frnom: float = 0.0
        self.for_name: str = ""
        self.pDiagram: str = ""
        self.chr_name: str | None = None
        self.dat_src: str | None = None
        self.gnrl_modby: str | None = None
        self.appr_modby: str | None = None
        self.iSchemeStatus: int | None = None
        self.appr_status: int | None = None
        self.isummary: int | None = None
        self.fictborder: int | None = None
        self.icolor: int | None = None
        self.iInterChg: int | None = None
        self.isConsSpinReserve: int | None = None
        self.dpl1: float | None = None
        self.dpl2: float | None = None
        self.dpl3: float | None = None
        self.dpl4: float | None = None
        self.dpl5: float | None = None
        self.dpl6: float | None = None
        self.dpl7: float | None = None
        self.dpl8: float | None = None
        self.dpl9: float | None = None
        self.dpl10: float | None = None
        self.InterPset: float | None = None
        self.spinReserve: float | None = None
        self.gnrl_modif: int | None = None
        self.appr_modif: int | None = None
        self.root_id: str | None = None
        self.desc: str | None = None
        self.cimRdfId: str | None = None

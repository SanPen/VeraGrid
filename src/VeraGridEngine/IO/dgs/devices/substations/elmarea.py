# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsexactoptionalproperty import DgsExactOptionalProperty
from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty



from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement



class ElmArea(DGSElement):
    __slots__ = (
        "ID",
        "OP",
        "loc_name",
        "fold_id",
        "icolor",
        "for_name",
        "chr_name",
        "dat_src",
        "gnrl_modby",
        "appr_modby",
        "iSchemeStatus",
        "appr_status",
        "iInterChg",
        "isConsSpinReserve",
        "InterPset",
        "spinReserve",
        "gnrl_modif",
        "appr_modif",
    )
    element_type = 'ElmArea'
    properties_list = [
        DgsProperty('ID', 'a:40', 'DGS field FID (a:40)', py_name='ID'),
        DgsProperty('OP', 'a:1', 'DGS field OP (a:1)', py_name='OP'),
        DgsProperty('loc_name', 'a:80', 'DGS field loc_name (a:80)', py_name='loc_name'),
        DgsProperty('fold_id', 'p', 'DGS field fold_id (p)', py_name='fold_id'),
        DgsProperty('icolor', 'i', 'DGS field icolor (i)', py_name='icolor'),
        DgsProperty('for_name', 'a:100', 'DGS field for_name (a:100)', py_name='for_name'),
        DgsExactOptionalProperty("chr_name", "a:40", "Stored ElmArea field chr_name", py_name="chr_name", optional=True),
        DgsExactOptionalProperty("dat_src", "a:6", "Stored ElmArea field dat_src", py_name="dat_src", optional=True),
        DgsExactOptionalProperty("gnrl_modby", "a:80", "Stored ElmArea field gnrl_modby", py_name="gnrl_modby", optional=True),
        DgsExactOptionalProperty("appr_modby", "a:80", "Stored ElmArea field appr_modby", py_name="appr_modby", optional=True),
        DgsExactOptionalProperty("iSchemeStatus", "i", "Stored ElmArea field iSchemeStatus", py_name="iSchemeStatus", optional=True),
        DgsExactOptionalProperty("appr_status", "i", "Stored ElmArea field appr_status", py_name="appr_status", optional=True),
        DgsExactOptionalProperty("iInterChg", "i", "Stored ElmArea field iInterChg", py_name="iInterChg", optional=True),
        DgsExactOptionalProperty("isConsSpinReserve", "i", "Stored ElmArea field isConsSpinReserve", py_name="isConsSpinReserve", optional=True),
        DgsExactOptionalProperty("InterPset", "r", "Stored ElmArea field InterPset", py_name="InterPset", optional=True),
        DgsExactOptionalProperty("spinReserve", "r", "Stored ElmArea field spinReserve", py_name="spinReserve", optional=True),
        DgsExactOptionalProperty("gnrl_modif", "i", "Stored ElmArea field gnrl_modif", py_name="gnrl_modif", optional=True),
        DgsExactOptionalProperty("appr_modif", "i", "Stored ElmArea field appr_modif", py_name="appr_modif", optional=True),
    ]

    def __init__(self) -> None:
        self.ID: str = ""
        self.OP: str = ""
        self.loc_name: str = ""
        self.fold_id: str = ""
        self.icolor: int = 0
        self.for_name: str = ""
        self.chr_name: str | None = None
        self.dat_src: str | None = None
        self.gnrl_modby: str | None = None
        self.appr_modby: str | None = None
        self.iSchemeStatus: int | None = None
        self.appr_status: int | None = None
        self.iInterChg: int | None = None
        self.isConsSpinReserve: int | None = None
        self.InterPset: float | None = None
        self.spinReserve: float | None = None
        self.gnrl_modif: int | None = None
        self.appr_modif: int | None = None

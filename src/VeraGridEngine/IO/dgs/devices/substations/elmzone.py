# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsexactoptionalproperty import DgsExactOptionalProperty
from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty



from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement



class ElmZone(DGSElement):
    __slots__ = (
        "ID",
        "loc_name",
        "for_name",
        "fold_id",
        "icolor",
        "curscale",
        "chr_name",
        "dat_src",
        "gnrl_modby",
        "appr_modby",
        "iSchemeStatus",
        "appr_status",
        "iInterChg",
        "isConsSpinReserve",
        "windscale",
        "InterPset",
        "spinReserve",
        "gnrl_modif",
        "appr_modif",
    )
    element_type = 'ElmZone'
    properties_list = [
        DgsProperty('ID', 'a:40', 'DGS field ID (a:40)', py_name='ID'),
        DgsProperty('loc_name', 'a:40', 'DGS field loc_name (a:40)', py_name='loc_name'),
        DgsProperty('for_name', 'a:50', 'DGS field for_name (a:50)', py_name='for_name'),
        DgsProperty('fold_id', 'p', 'DGS field fold_id (p)', py_name='fold_id'),
        DgsProperty('icolor', 'i', 'DGS field icolor (i)', py_name='icolor'),
        DgsProperty('curscale', 'r', 'DGS field curscale (r)', py_name='curscale'),
        DgsExactOptionalProperty("chr_name", "a:40", "Stored ElmZone field chr_name", py_name="chr_name", optional=True),
        DgsExactOptionalProperty("dat_src", "a:6", "Stored ElmZone field dat_src", py_name="dat_src", optional=True),
        DgsExactOptionalProperty("gnrl_modby", "a:80", "Stored ElmZone field gnrl_modby", py_name="gnrl_modby", optional=True),
        DgsExactOptionalProperty("appr_modby", "a:80", "Stored ElmZone field appr_modby", py_name="appr_modby", optional=True),
        DgsExactOptionalProperty("iSchemeStatus", "i", "Stored ElmZone field iSchemeStatus", py_name="iSchemeStatus", optional=True),
        DgsExactOptionalProperty("appr_status", "i", "Stored ElmZone field appr_status", py_name="appr_status", optional=True),
        DgsExactOptionalProperty("iInterChg", "i", "Stored ElmZone field iInterChg", py_name="iInterChg", optional=True),
        DgsExactOptionalProperty("isConsSpinReserve", "i", "Stored ElmZone field isConsSpinReserve", py_name="isConsSpinReserve", optional=True),
        DgsExactOptionalProperty("windscale", "r", "Stored ElmZone field windscale", py_name="windscale", optional=True),
        DgsExactOptionalProperty("InterPset", "r", "Stored ElmZone field InterPset", py_name="InterPset", optional=True),
        DgsExactOptionalProperty("spinReserve", "r", "Stored ElmZone field spinReserve", py_name="spinReserve", optional=True),
        DgsExactOptionalProperty("gnrl_modif", "i", "Stored ElmZone field gnrl_modif", py_name="gnrl_modif", optional=True),
        DgsExactOptionalProperty("appr_modif", "i", "Stored ElmZone field appr_modif", py_name="appr_modif", optional=True),
    ]

    def __init__(self) -> None:
        self.ID: str = ""
        self.loc_name: str = ""
        self.for_name: str = ""
        self.fold_id: str = ""
        self.icolor: int = 0
        self.curscale: float = 0.0
        self.chr_name: str | None = None
        self.dat_src: str | None = None
        self.gnrl_modby: str | None = None
        self.appr_modby: str | None = None
        self.iSchemeStatus: int | None = None
        self.appr_status: int | None = None
        self.iInterChg: int | None = None
        self.isConsSpinReserve: int | None = None
        self.windscale: float | None = None
        self.InterPset: float | None = None
        self.spinReserve: float | None = None
        self.gnrl_modif: int | None = None
        self.appr_modif: int | None = None

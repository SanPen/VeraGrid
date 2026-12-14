# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsexactoptionalproperty import DgsExactOptionalProperty
from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty

from typing import Any, Dict, List


from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement
from VeraGridEngine.IO.dgs.devices._parsing import split_dgs_line



class BlkFrom(DGSElement):
    __slots__ = (
        "fold_id",
        "ID",
        "OP",
        "sSig_SIZEROW",
        "sSig_0",
        "loc_name",
        "signals",
        "chr_name",
        "for_name",
        "dat_src",
        "gnrl_modby",
        "iSchemeStatus",
        "gnrl_modif",
    )
    element_type = 'BlkFrom'
    properties_list = [
        DgsProperty("fold_id", "p", "Owning graphical definition", py_name="fold_id", optional=True),
        DgsProperty('ID', 'a:40', 'DGS field ID (a:40)', py_name='ID'),
        DgsProperty('OP', 'a:1', 'DGS field OP (a:1)', py_name='OP'),
        DgsProperty('sSig:SIZEROW', 'i', 'DGS field sSig:SIZEROW (i)', py_name='sSig_SIZEROW'),
        DgsProperty('sSig:0', 'a', 'DGS field sSig:0 (a)', py_name='sSig_0'),
        DgsProperty('loc_name', 'a:80', 'DGS field loc_name (a:80)', py_name='loc_name'),
        DgsExactOptionalProperty("chr_name", "a:40", "Stored BlkFrom field chr_name", py_name="chr_name", optional=True),
        DgsExactOptionalProperty("for_name", "a:100", "Stored BlkFrom field for_name", py_name="for_name", optional=True),
        DgsExactOptionalProperty("dat_src", "a:6", "Stored BlkFrom field dat_src", py_name="dat_src", optional=True),
        DgsExactOptionalProperty("gnrl_modby", "a:80", "Stored BlkFrom field gnrl_modby", py_name="gnrl_modby", optional=True),
        DgsExactOptionalProperty("iSchemeStatus", "i", "Stored BlkFrom field iSchemeStatus", py_name="iSchemeStatus", optional=True),
        DgsExactOptionalProperty("gnrl_modif", "i", "Stored BlkFrom field gnrl_modif", py_name="gnrl_modif", optional=True),
    ]

    def __init__(self) -> None:
        self.fold_id: str | None = None
        self.ID: str = ''
        self.OP: str = ''
        self.sSig_SIZEROW: int = 0
        self.sSig_0: str = ''
        self.loc_name: str = ''
        self.signals: List[str] = list()
        self.chr_name: str | None = None
        self.for_name: str | None = None
        self.dat_src: str | None = None
        self.gnrl_modby: str | None = None
        self.iSchemeStatus: int | None = None
        self.gnrl_modif: int | None = None

    @classmethod
    def parse_line(cls, line: str, header_map: dict[str, int]):
        parts = split_dgs_line(line)
        obj = super().parse_line(line, header_map)
        if obj.sSig_0.strip() not in {'', '*'}:
            obj.signals = [item.strip() for item in obj.sSig_0.split(',') if item.strip()]
        return obj

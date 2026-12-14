# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsexactoptionalproperty import DgsExactOptionalProperty
from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty

from typing import Any, Dict, List


from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement
from VeraGridEngine.IO.dgs.devices._parsing import dgs_get, split_dgs_line



class ElmComp(DGSElement):
    __slots__ = (
        "ID",
        "loc_name",
        "fold_id",
        "typ_id",
        "outserv",
        "pblk",
        "pelm",
        "contents",
        "chr_name",
        "for_name",
        "dat_src",
        "gnrl_modby",
        "appr_modby",
        "iSchemeStatus",
        "appr_status",
        "gnrl_modif",
        "appr_modif",
        "desc",
        "root_id",
    )
    element_type = 'ElmComp'
    properties_list = [
        DgsProperty('ID', 'a:40', 'DGS field ID (a:40)', py_name='ID'),
        DgsProperty('loc_name', 'a', 'DGS field loc_name (a)', py_name='loc_name'),
        DgsProperty('fold_id', 'p', 'DGS field fold_id (p)', py_name='fold_id'),
        DgsProperty('outserv', 'i', 'DGS field outserv (i)', py_name='outserv'),
        DgsProperty('typ_id', 'p', 'DGS field typ_id (p)', py_name='typ_id'),
        DgsExactOptionalProperty("chr_name", "a:40", "Stored ElmComp field chr_name", py_name="chr_name", optional=True),
        DgsExactOptionalProperty("for_name", "a:100", "Stored ElmComp field for_name", py_name="for_name", optional=True),
        DgsExactOptionalProperty("dat_src", "a:6", "Stored ElmComp field dat_src", py_name="dat_src", optional=True),
        DgsExactOptionalProperty("gnrl_modby", "a:80", "Stored ElmComp field gnrl_modby", py_name="gnrl_modby", optional=True),
        DgsExactOptionalProperty("appr_modby", "a:80", "Stored ElmComp field appr_modby", py_name="appr_modby", optional=True),
        DgsExactOptionalProperty("iSchemeStatus", "i", "Stored ElmComp field iSchemeStatus", py_name="iSchemeStatus", optional=True),
        DgsExactOptionalProperty("appr_status", "i", "Stored ElmComp field appr_status", py_name="appr_status", optional=True),
        DgsExactOptionalProperty("gnrl_modif", "i", "Stored ElmComp field gnrl_modif", py_name="gnrl_modif", optional=True),
        DgsExactOptionalProperty("appr_modif", "i", "Stored ElmComp field appr_modif", py_name="appr_modif", optional=True),
        DgsExactOptionalProperty("desc", "a:2048", "Stored ElmComp desc", py_name="desc", optional=True),
        DgsProperty("root_id", "p", "Stored ElmComp root reference", py_name="root_id", optional=True),
    ]

    def __init__(self) -> None:
        self.ID: str = ""
        self.loc_name: str = ""
        self.fold_id: str = ""
        self.typ_id: str = ""
        self.outserv: int = 0
        self.pblk: List[str | None] = list()
        self.pelm: List[str | None] = list()
        self.contents: List[str] = list()
        self.chr_name: str | None = None
        self.for_name: str | None = None
        self.dat_src: str | None = None
        self.gnrl_modby: str | None = None
        self.appr_modby: str | None = None
        self.iSchemeStatus: int | None = None
        self.appr_status: int | None = None
        self.gnrl_modif: int | None = None
        self.appr_modif: int | None = None
        self.desc: str | None = None
        self.root_id: str | None = None

    @classmethod
    def parse_line(cls, line: str, header_map: dict[str, int]):
        parts = split_dgs_line(line)
        obj = super().parse_line(line, header_map)

        raw_pblk = dgs_get(parts, header_map, 'pblk:SIZEROW')
        n_pblk = int(float(raw_pblk.replace(',', '.'))) if raw_pblk is not None and raw_pblk.strip() != '' else 0
        for i in range(n_pblk):
            raw_ptr = dgs_get(parts, header_map, f'pblk:{i}')
            raw_ptr = raw_ptr.strip() if raw_ptr is not None else ''
            obj.pblk.append(raw_ptr if raw_ptr != '' and raw_ptr != '*' else None)

        raw_pelm = dgs_get(parts, header_map, 'pelm:SIZEROW')
        n_pelm = int(float(raw_pelm.replace(',', '.'))) if raw_pelm is not None and raw_pelm.strip() != '' else 0
        for i in range(n_pelm):
            raw_ptr = dgs_get(parts, header_map, f'pelm:{i}')
            raw_ptr = raw_ptr.strip() if raw_ptr is not None else ''
            obj.pelm.append(raw_ptr if raw_ptr != '' and raw_ptr != '*' else None)

        raw_contents = dgs_get(parts, header_map, 'contents:SIZEROW')
        n_contents = int(
            float(raw_contents.replace(',', '.'))) if raw_contents is not None and raw_contents.strip() != '' else 0
        for i in range(n_contents):
            raw_text = dgs_get(parts, header_map, f'contents:{i}')
            raw_text = raw_text.strip() if raw_text is not None else ''
            if raw_text != '' and raw_text != '*':
                obj.contents.append(raw_text)

        return obj

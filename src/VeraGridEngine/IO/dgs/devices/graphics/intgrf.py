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



class IntGrf(DGSElement):
    __slots__ = (
        "ID",
        "OP",
        "loc_name",
        "fold_id",
        "iCol",
        "iVis",
        "iLevel",
        "rCenterX",
        "rCenterY",
        "sSymNam",
        "pDataObj",
        "iRot",
        "rSizeX",
        "rSizeY",
        "iIndLS",
        "iCollapsed",
        "sAttr_SIZEROW",
        "sAttr_0",
        "sAttr_1",
        "sAttr_2",
        "sAttr",
        "chr_name",
        "for_name",
        "dat_src",
        "gnrl_modby",
        "iSchemeStatus",
        "iOrtho",
        "gnrl_modif",
        "root_id",
    )
    element_type = 'IntGrf'
    properties_list = [
        DgsProperty('ID', 'a:40', 'DGS field ID (a:40)', py_name='ID'),
        DgsProperty('OP', 'a:1', 'DGS operation marker', py_name='OP'),
        DgsProperty('loc_name', 'a:40', 'DGS field loc_name (a:40)', py_name='loc_name'),
        DgsProperty('fold_id', 'p', 'DGS field fold_id (p)', py_name='fold_id'),
        DgsProperty('iCol', 'i', 'DGS field iCol (i)', py_name='iCol'),
        DgsProperty('iVis', 'i', 'DGS field iVis (i)', py_name='iVis'),
        DgsProperty('iLevel', 'i', 'DGS field iLevel (i)', py_name='iLevel'),
        DgsProperty('rCenterX', 'r', 'DGS field rCenterX (r)', py_name='rCenterX'),
        DgsProperty('rCenterY', 'r', 'DGS field rCenterY (r)', py_name='rCenterY'),
        DgsProperty('sSymNam', 'a:40', 'DGS field sSymNam (a:40)', py_name='sSymNam'),
        DgsProperty('pDataObj', 'p', 'DGS field pDataObj (p)', py_name='pDataObj'),
        DgsProperty('iRot', 'i', 'DGS field iRot (i)', py_name='iRot'),
        DgsProperty('rSizeX', 'r', 'DGS field rSizeX (r)', py_name='rSizeX'),
        DgsProperty('rSizeY', 'r', 'DGS field rSizeY (r)', py_name='rSizeY'),
        DgsProperty('iIndLS', 'i', 'Individual line-style flag', py_name='iIndLS'),
        DgsProperty('iCollapsed', 'i', 'Collapsed compound-graphic flag', py_name='iCollapsed'),
        DgsProperty('sAttr:SIZEROW', 'i', 'DGS field sAttr:SIZEROW (i)', py_name='sAttr_SIZEROW'),
        DgsProperty('sAttr:0', 'a', 'DGS field sAttr:0 (a)', py_name='sAttr_0'),
        DgsProperty('sAttr:1', 'a', 'DGS field sAttr:1 (a)', py_name='sAttr_1'),
        DgsProperty('sAttr:2', 'a', 'DGS field sAttr:2 (a)', py_name='sAttr_2'),
        DgsExactOptionalProperty("chr_name", "a:40", "Stored IntGrf field chr_name", py_name="chr_name", optional=True),
        DgsExactOptionalProperty("for_name", "a:100", "Stored IntGrf field for_name", py_name="for_name", optional=True),
        DgsExactOptionalProperty("dat_src", "a:6", "Stored IntGrf field dat_src", py_name="dat_src", optional=True),
        DgsExactOptionalProperty("gnrl_modby", "a:80", "Stored IntGrf field gnrl_modby", py_name="gnrl_modby", optional=True),
        DgsExactOptionalProperty("iSchemeStatus", "i", "Stored IntGrf field iSchemeStatus", py_name="iSchemeStatus", optional=True),
        DgsExactOptionalProperty("iOrtho", "i", "Stored IntGrf field iOrtho", py_name="iOrtho", optional=True),
        DgsExactOptionalProperty("gnrl_modif", "i", "Stored IntGrf field gnrl_modif", py_name="gnrl_modif", optional=True),
        DgsProperty("root_id", "p", "Stored IntGrf reference root_id", py_name="root_id", optional=True),
    ]

    def __init__(self) -> None:
        self.ID: str = ""
        self.OP: str = ""
        self.loc_name: str = ""
        self.fold_id: str = ""
        self.iCol: int = 0
        self.iVis: int = 0
        self.iLevel: int = 0
        self.rCenterX: float = 0.0
        self.rCenterY: float = 0.0
        self.sSymNam: str = ""
        self.pDataObj: str = ""
        self.iRot: int = 0
        self.rSizeX: float = 0.0
        self.rSizeY: float = 0.0
        self.iIndLS: int = 0
        self.iCollapsed: int = 0
        self.sAttr_SIZEROW: int = 0
        self.sAttr_0: str = ""
        self.sAttr_1: str = ""
        self.sAttr_2: str = ""
        self.sAttr: List[str] = list()
        self.chr_name: str | None = None
        self.for_name: str | None = None
        self.dat_src: str | None = None
        self.gnrl_modby: str | None = None
        self.iSchemeStatus: int | None = None
        self.iOrtho: int | None = None
        self.gnrl_modif: int | None = None
        self.root_id: str | None = None

    @classmethod
    def parse_line(cls, line: str, header_map: dict[str, int]) -> "IntGrf":
        """Parse the scalar graphic fields and its variable-length attribute vector."""
        obj: IntGrf = super().parse_line(line=line, header_map=header_map)
        parts: List[str] = split_dgs_line(line)
        attributes: List[str] = list()

        for index in range(int(obj.sAttr_SIZEROW)):
            raw_value: str | None = dgs_get(parts=parts, header_map=header_map, key=f"sAttr:{index}")
            attributes.append("" if raw_value is None or raw_value == "*" else raw_value)

        obj.sAttr = attributes
        return obj

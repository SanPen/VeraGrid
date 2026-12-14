# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsexactoptionalproperty import DgsExactOptionalProperty
from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty

from typing import Any, Dict, List


from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement
from VeraGridEngine.IO.dgs.devices._parsing import dgs_symbol_text, split_dgs_line



class BlkRef(DGSElement):
    __slots__ = (
        "fold_id",
        "ID",
        "OP",
        "loc_name",
        "typ_id",
        "cdisName",
        "upper_limit_params",
        "lower_limit_params",
        "params",
        "states",
        "internals",
        "chr_name",
        "for_name",
        "dat_src",
        "gnrl_modby",
        "iSchemeStatus",
        "outserv",
        "order",
        "gnrl_modif",
        "root_id",
        "desc",
        "sUpLimPar",
        "sLowLimPar",
        "sParams",
        "sStates",
        "sIntern",
    )
    element_type = 'BlkRef'
    properties_list = [
        DgsProperty("fold_id", "p", "Owning graphical definition", py_name="fold_id", optional=True),
        DgsProperty('ID', 'a:40', 'DGS field ID (a:40)', py_name='ID'),
        DgsProperty('OP', 'a:1', 'DGS field OP (a:1)', py_name='OP'),
        DgsProperty('loc_name', 'a:80', 'DGS field loc_name (a:80)', py_name='loc_name'),
        DgsProperty('typ_id', 'p', 'DGS field typ_id (p)', py_name='typ_id'),
        DgsProperty('cdisName', 'a', 'DGS field cdisName (a)', py_name='cdisName'),
        DgsExactOptionalProperty("chr_name", "a:40", "Stored BlkRef field chr_name", py_name="chr_name", optional=True),
        DgsExactOptionalProperty("for_name", "a:100", "Stored BlkRef field for_name", py_name="for_name", optional=True),
        DgsExactOptionalProperty("dat_src", "a:6", "Stored BlkRef field dat_src", py_name="dat_src", optional=True),
        DgsExactOptionalProperty("gnrl_modby", "a:80", "Stored BlkRef field gnrl_modby", py_name="gnrl_modby", optional=True),
        DgsExactOptionalProperty("iSchemeStatus", "i", "Stored BlkRef field iSchemeStatus", py_name="iSchemeStatus", optional=True),
        DgsExactOptionalProperty("outserv", "i", "Stored BlkRef field outserv", py_name="outserv", optional=True),
        DgsExactOptionalProperty("order", "r", "Stored BlkRef field order", py_name="order", optional=True),
        DgsExactOptionalProperty("gnrl_modif", "i", "Stored BlkRef field gnrl_modif", py_name="gnrl_modif", optional=True),
        DgsProperty("root_id", "p", "Stored BlkRef reference root_id", py_name="root_id", optional=True),
        DgsExactOptionalProperty("desc", "a:2048", "Stored BlkRef desc", py_name="desc", optional=True),
        DgsExactOptionalProperty("sUpLimPar", "a:2048", "Stored BlkRef sUpLimPar", py_name="sUpLimPar", optional=True),
        DgsExactOptionalProperty("sLowLimPar", "a:2048", "Stored BlkRef sLowLimPar", py_name="sLowLimPar", optional=True),
        DgsExactOptionalProperty("sParams", "a:2048", "Stored BlkRef sParams", py_name="sParams", optional=True),
        DgsExactOptionalProperty("sStates", "a:2048", "Stored BlkRef sStates", py_name="sStates", optional=True),
        DgsExactOptionalProperty("sIntern", "a:2048", "Stored BlkRef sIntern", py_name="sIntern", optional=True),
    ]

    def __init__(self) -> None:
        self.fold_id: str | None = None
        self.ID: str = ''
        self.OP: str = ''
        self.loc_name: str = ''
        self.typ_id: str = ''
        self.cdisName: str = ''
        self.upper_limit_params: List[str] = list()
        self.lower_limit_params: List[str] = list()
        self.params: List[str] = list()
        self.states: List[str] = list()
        self.internals: List[str] = list()
        self.chr_name: str | None = None
        self.for_name: str | None = None
        self.dat_src: str | None = None
        self.gnrl_modby: str | None = None
        self.iSchemeStatus: int | None = None
        self.outserv: int | None = None
        self.order: float | None = None
        self.gnrl_modif: int | None = None
        self.root_id: str | None = None
        self.desc: str | None = None
        self.sUpLimPar: str | None = None
        self.sLowLimPar: str | None = None
        self.sParams: str | None = None
        self.sStates: str | None = None
        self.sIntern: str | None = None

    @classmethod
    def parse_line(cls, line: str, header_map: dict[str, int]):
        parts = split_dgs_line(line)
        obj = super().parse_line(line, header_map)
        if obj.sUpLimPar is None:
            obj.sUpLimPar = dgs_symbol_text(parts, header_map, 'sUpLimPar')
        else:
            pass
        if obj.sLowLimPar is None:
            obj.sLowLimPar = dgs_symbol_text(parts, header_map, 'sLowLimPar')
        else:
            pass
        if obj.sParams is None:
            obj.sParams = dgs_symbol_text(parts, header_map, 'sParams')
        else:
            pass
        if obj.sStates is None:
            obj.sStates = dgs_symbol_text(parts, header_map, 'sStates')
        else:
            pass
        if obj.sIntern is None:
            obj.sIntern = dgs_symbol_text(parts, header_map, 'sIntern')
        else:
            pass

        raw_upper_limit_params = dgs_symbol_text(parts, header_map, 'sUpLimPar')
        if (
                raw_upper_limit_params is not None
                and raw_upper_limit_params.strip() not in {'', '*'}
        ):
            obj.upper_limit_params = [
                item.strip()
                for item in raw_upper_limit_params.split(',')
                if item.strip()
            ]

        raw_lower_limit_params = dgs_symbol_text(parts, header_map, 'sLowLimPar')
        if (
                raw_lower_limit_params is not None
                and raw_lower_limit_params.strip() not in {'', '*'}
        ):
            obj.lower_limit_params = [
                item.strip()
                for item in raw_lower_limit_params.split(',')
                if item.strip()
            ]

        raw_params = dgs_symbol_text(parts, header_map, 'sParams')
        if raw_params is not None and raw_params.strip() not in {'', '*'}:
            obj.params = [item.strip() for item in raw_params.split(',') if item.strip()]

        raw_states = dgs_symbol_text(parts, header_map, 'sStates')
        if raw_states is not None and raw_states.strip() not in {'', '*'}:
            obj.states = [item.strip() for item in raw_states.split(',') if item.strip()]

        raw_internals = dgs_symbol_text(parts, header_map, 'sIntern')
        if raw_internals is not None and raw_internals.strip() not in {'', '*'}:
            obj.internals = [item.strip() for item in raw_internals.split(',') if item.strip()]

        return obj

# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsexactoptionalproperty import DgsExactOptionalProperty
from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty
from VeraGridEngine.IO.dgs.devices.base.dgswildcardproperty import DgsWildcardProperty

from typing import Any, Dict, List


from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement
from VeraGridEngine.IO.dgs.devices._parsing import dgs_get, dgs_symbol_text, split_dgs_line



class BlkSlot(DGSElement):
    __slots__ = (
        "fold_id",
        "ID",
        "OP",
        "loc_name",
        "element",
        "filtmod",
        "outputs",
        "inputs",
        "upper_limit_inputs",
        "lower_limit_inputs",
        "chr_name",
        "for_name",
        "dat_src",
        "gnrl_modby",
        "filtnam",
        "iSchemeStatus",
        "outserv",
        "isLinear",
        "isLocal",
        "isAutom",
        "isMain",
        "order",
        "gnrl_modif",
        "root_id",
        "typ_id",
        "pDsl",
        "sUpLimInp",
        "sLowLimInp",
        "sOutput",
        "sInput",
    )
    element_type = 'BlkSlot'
    properties_list = [
        DgsProperty("fold_id", "p", "Owning graphical definition", py_name="fold_id", optional=True),
        DgsProperty('ID', 'a:40', 'DGS field ID (a:40)', py_name='ID'),
        DgsProperty('OP', 'a:1', 'DGS field OP (a:1)', py_name='OP'),
        DgsProperty('loc_name', 'a:80', 'DGS field loc_name (a:80)', py_name='loc_name'),
        DgsProperty('element', 'p', 'DGS field element (p)', py_name='element'),
        DgsProperty('filtmod', 'a:80', 'DGS field filtmod (a:80)', py_name='filtmod'),
        DgsExactOptionalProperty("chr_name", "a:40", "Stored BlkSlot field chr_name", py_name="chr_name", optional=True),
        DgsExactOptionalProperty("for_name", "a:100", "Stored BlkSlot field for_name", py_name="for_name", optional=True),
        DgsExactOptionalProperty("dat_src", "a:6", "Stored BlkSlot field dat_src", py_name="dat_src", optional=True),
        DgsExactOptionalProperty("gnrl_modby", "a:80", "Stored BlkSlot field gnrl_modby", py_name="gnrl_modby", optional=True),
        DgsWildcardProperty("filtnam", "a:80", "Stored BlkSlot field filtnam", py_name="filtnam", optional=True),
        DgsExactOptionalProperty("iSchemeStatus", "i", "Stored BlkSlot field iSchemeStatus", py_name="iSchemeStatus", optional=True),
        DgsExactOptionalProperty("outserv", "i", "Stored BlkSlot field outserv", py_name="outserv", optional=True),
        DgsExactOptionalProperty("isLinear", "i", "Stored BlkSlot field isLinear", py_name="isLinear", optional=True),
        DgsExactOptionalProperty("isLocal", "i", "Stored BlkSlot field isLocal", py_name="isLocal", optional=True),
        DgsExactOptionalProperty("isAutom", "i", "Stored BlkSlot field isAutom", py_name="isAutom", optional=True),
        DgsExactOptionalProperty("isMain", "i", "Stored BlkSlot field isMain", py_name="isMain", optional=True),
        DgsExactOptionalProperty("order", "r", "Stored BlkSlot field order", py_name="order", optional=True),
        DgsExactOptionalProperty("gnrl_modif", "i", "Stored BlkSlot field gnrl_modif", py_name="gnrl_modif", optional=True),
        DgsProperty("root_id", "p", "Stored BlkSlot root reference", py_name="root_id", optional=True),
        DgsProperty("typ_id", "p", "Stored BlkSlot type reference", py_name="typ_id", optional=True),
        DgsProperty("pDsl", "p", "Stored BlkSlot DSL reference", py_name="pDsl", optional=True),
        DgsExactOptionalProperty("sUpLimInp", "a:2048", "Stored BlkSlot sUpLimInp", py_name="sUpLimInp", optional=True),
        DgsExactOptionalProperty("sLowLimInp", "a:2048", "Stored BlkSlot sLowLimInp", py_name="sLowLimInp", optional=True),
        DgsExactOptionalProperty("sOutput", "a:2048", "Stored BlkSlot sOutput", py_name="sOutput", optional=True),
        DgsExactOptionalProperty("sInput", "a:2048", "Stored BlkSlot sInput", py_name="sInput", optional=True),
    ]

    def __init__(self) -> None:
        self.fold_id: str | None = None
        self.ID: str = ''
        self.OP: str = ''
        self.loc_name: str = ''
        self.element: str = ''
        self.filtmod: str = ''
        self.outputs: List[str] = list()
        self.inputs: List[str] = list()
        # Signals drawn on the upper and lower limit connectors of the slot.
        self.upper_limit_inputs: List[str] = list()
        self.lower_limit_inputs: List[str] = list()
        self.chr_name: str | None = None
        self.for_name: str | None = None
        self.dat_src: str | None = None
        self.gnrl_modby: str | None = None
        self.filtnam: str | None = None
        self.iSchemeStatus: int | None = None
        self.outserv: int | None = None
        self.isLinear: int | None = None
        self.isLocal: int | None = None
        self.isAutom: int | None = None
        self.isMain: int | None = None
        self.order: float | None = None
        self.gnrl_modif: int | None = None
        self.root_id: str | None = None
        self.typ_id: str | None = None
        self.pDsl: str | None = None
        self.sUpLimInp: str | None = None
        self.sLowLimInp: str | None = None
        self.sOutput: str | None = None
        self.sInput: str | None = None

    @classmethod
    def parse_line(cls, line: str, header_map: dict[str, int]):
        parts = split_dgs_line(line)
        # Preserve the original quoting while the base parser resolves every
        # header column. Rejoining already-decoded fields would turn embedded
        # semicolons into false delimiters and shift ``element``/``filtmod``.
        obj: BlkSlot = super().parse_line(line, header_map)
        if obj.sInput is None:
            obj.sInput = dgs_symbol_text(parts, header_map, 'sInput')
        else:
            pass
        if obj.sOutput is None:
            obj.sOutput = dgs_symbol_text(parts, header_map, 'sOutput')
        else:
            pass
        if obj.sUpLimInp is None:
            obj.sUpLimInp = dgs_symbol_text(parts, header_map, 'sUpLimInp')
        else:
            pass
        if obj.sLowLimInp is None:
            obj.sLowLimInp = dgs_symbol_text(parts, header_map, 'sLowLimInp')
        else:
            pass
        # In a slot filter '*' permits every class; it is not a missing value.
        # Keep this exception local so other DGS fields retain their defaults.
        raw_filter: str | None = dgs_get(parts, header_map, 'filtmod')
        if raw_filter is not None:
            obj.filtmod = raw_filter.strip()
        else:
            pass
        raw_outputs = dgs_symbol_text(parts, header_map, 'sOutput')
        if raw_outputs is not None and raw_outputs.strip() not in {'', '*'}:
            obj.outputs = [item.strip() for item in raw_outputs.split(',') if item.strip()]
        raw_inputs = dgs_symbol_text(parts, header_map, 'sInput')
        if raw_inputs is not None and raw_inputs.strip() not in {'', '*'}:
            obj.inputs = [item.strip() for item in raw_inputs.split(',') if item.strip()]
        # Limit connectors are separate slot ports, read like the ordinary inputs.
        if obj.sUpLimInp is not None and obj.sUpLimInp.strip() not in {'', '*'}:
            obj.upper_limit_inputs = [item.strip() for item in obj.sUpLimInp.split(',') if item.strip()]
        else:
            pass
        if obj.sLowLimInp is not None and obj.sLowLimInp.strip() not in {'', '*'}:
            obj.lower_limit_inputs = [item.strip() for item in obj.sLowLimInp.split(',') if item.strip()]
        else:
            pass
        return obj

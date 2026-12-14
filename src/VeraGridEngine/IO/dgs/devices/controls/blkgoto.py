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



class BlkGoto(DGSElement):
    __slots__ = (
        "fold_id",
        "ID",
        "OP",
        "loc_name",
        "sSig_SIZEROW",
        "sSig_0",
        "signals",
        "chr_name",
        "for_name",
        "dat_src",
        "gnrl_modby",
        "iSchemeStatus",
        "gnrl_modif",
    )
    element_type = 'BlkGoto'
    properties_list = [
        DgsProperty("fold_id", "p", "Owning graphical definition", py_name="fold_id", optional=True),
        DgsProperty('ID', 'a:40', 'DGS field ID (a:40)', py_name='ID'),
        DgsProperty('OP', 'a:1', 'DGS field OP (a:1)', py_name='OP'),
        DgsProperty('loc_name', 'a:80', 'DGS field loc_name (a:80)', py_name='loc_name'),
        DgsProperty('sSig:SIZEROW', 'i', 'DGS field sSig:SIZEROW (i)', py_name='sSig_SIZEROW'),
        DgsProperty('sSig:0', 'a', 'DGS field sSig:0 (a)', py_name='sSig_0'),
        DgsExactOptionalProperty("chr_name", "a:40", "Stored BlkGoto field chr_name", py_name="chr_name", optional=True),
        DgsExactOptionalProperty("for_name", "a:100", "Stored BlkGoto field for_name", py_name="for_name", optional=True),
        DgsExactOptionalProperty("dat_src", "a:6", "Stored BlkGoto field dat_src", py_name="dat_src", optional=True),
        DgsExactOptionalProperty("gnrl_modby", "a:80", "Stored BlkGoto field gnrl_modby", py_name="gnrl_modby", optional=True),
        DgsExactOptionalProperty("iSchemeStatus", "i", "Stored BlkGoto field iSchemeStatus", py_name="iSchemeStatus", optional=True),
        DgsExactOptionalProperty("gnrl_modif", "i", "Stored BlkGoto field gnrl_modif", py_name="gnrl_modif", optional=True),
    ]

    def __init__(self) -> None:
        self.fold_id: str | None = None
        self.ID: str = ''
        self.OP: str = ''
        self.loc_name: str = ''
        self.sSig_SIZEROW: int = 0
        self.sSig_0: str = ''
        self.signals: List[str] = list()
        self.chr_name: str | None = None
        self.for_name: str | None = None
        self.dat_src: str | None = None
        self.gnrl_modby: str | None = None
        self.iSchemeStatus: int | None = None
        self.gnrl_modif: int | None = None

    @classmethod
    def parse_line(cls, line: str, header_map: dict[str, int]) -> BlkGoto:
        """
        Parse the routing signal vector owned by one graphical goto node.

        :param line: Raw DGS record.
        :param header_map: Column-name to position mapping.
        :return: Parsed graphical goto object.
        """
        parts: List[str] = split_dgs_line(line)
        obj: BlkGoto = super().parse_line(line, header_map)

        # Load the identifier with the PowerFactory FID compatibility rule.
        identifier_value: str | None = dgs_get(parts, header_map, 'ID')
        if identifier_value is None:
            identifier_value = dgs_get(parts, header_map, 'FID')
        else:
            pass
        if identifier_value is None or identifier_value.strip() in {'', '*'}:
            obj.ID = ''
        else:
            obj.ID = identifier_value.strip()

        # Load the remaining scalar fields without losing the concrete type.
        operation_value: str | None = dgs_get(parts, header_map, 'OP')
        if operation_value is None or operation_value.strip() in {'', '*'}:
            obj.OP = ''
        else:
            obj.OP = operation_value.strip()
        location_value: str | None = dgs_get(parts, header_map, 'loc_name')
        if location_value is None or location_value.strip() in {'', '*'}:
            obj.loc_name = ''
        else:
            obj.loc_name = location_value.strip()
        signal_count_value: str | None = dgs_get(parts, header_map, 'sSig:SIZEROW')
        parsed_signal_count: str | int | bool | float | None = (
            obj.properties['sSig:SIZEROW'].parse(
                '' if signal_count_value is None else signal_count_value
            )
        )
        if isinstance(parsed_signal_count, int):
            obj.sSig_SIZEROW = parsed_signal_count
        else:
            obj.sSig_SIZEROW = 0
        signal_vector_value: str | None = dgs_get(parts, header_map, 'sSig:0')
        if signal_vector_value is None or signal_vector_value.strip() in {'', '*'}:
            obj.sSig_0 = ''
        else:
            obj.sSig_0 = signal_vector_value.strip()

        # Preserve the ordered routed names for structural graph resolution.
        if obj.sSig_0.strip() in {'', '*'}:
            pass
        else:
            signal_name: str
            for signal_name in obj.sSig_0.split(','):
                normalized_signal_name: str = signal_name.strip()
                if normalized_signal_name == '':
                    pass
                else:
                    obj.signals.append(normalized_signal_name)
        return obj

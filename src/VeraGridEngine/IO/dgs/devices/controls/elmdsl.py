# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsexactoptionalproperty import DgsExactOptionalProperty
from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty

from typing import Any, Dict, List


from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement
from VeraGridEngine.IO.dgs.devices._parsing import dgs_get, dgs_symbol_text, parse_dgs_real_matrix, parse_dgs_size, parse_elm_dsl_param_value, split_dgs_line



class ElmDsl(DGSElement):
    __slots__ = (
        "ID",
        "loc_name",
        "fold_id",
        "typ_id",
        "outserv",
        "params",
        "pelm",
        "signal",
        "parameter_names",
        "matrix",
        "matrix2",
        "oarrmat",
        "chr_name",
        "for_name",
        "dat_src",
        "gnrl_modby",
        "appr_modby",
        "iSchemeStatus",
        "appr_status",
        "iAstabint",
        "gnrl_modif",
        "appr_modif",
        "desc",
        "root_id",
    )
    element_type = 'ElmDsl'
    properties_list = [
        DgsProperty('ID', 'a:40', 'DGS field ID (a:40)', py_name='ID'),
        DgsProperty('loc_name', 'a', 'DGS field loc_name (a)', py_name='loc_name'),
        DgsProperty('fold_id', 'p', 'DGS field fold_id (p)', py_name='fold_id'),
        DgsProperty('outserv', 'i', 'DGS field outserv (i)', py_name='outserv'),
        DgsProperty('typ_id', 'p', 'DGS field typ_id (p)', py_name='typ_id'),
        DgsExactOptionalProperty("chr_name", "a:40", "Stored ElmDsl field chr_name", py_name="chr_name", optional=True),
        DgsExactOptionalProperty("for_name", "a:100", "Stored ElmDsl field for_name", py_name="for_name", optional=True),
        DgsExactOptionalProperty("dat_src", "a:6", "Stored ElmDsl field dat_src", py_name="dat_src", optional=True),
        DgsExactOptionalProperty("gnrl_modby", "a:80", "Stored ElmDsl field gnrl_modby", py_name="gnrl_modby", optional=True),
        DgsExactOptionalProperty("appr_modby", "a:80", "Stored ElmDsl field appr_modby", py_name="appr_modby", optional=True),
        DgsExactOptionalProperty("iSchemeStatus", "i", "Stored ElmDsl field iSchemeStatus", py_name="iSchemeStatus", optional=True),
        DgsExactOptionalProperty("appr_status", "i", "Stored ElmDsl field appr_status", py_name="appr_status", optional=True),
        DgsExactOptionalProperty("iAstabint", "i", "Stored ElmDsl field iAstabint", py_name="iAstabint", optional=True),
        DgsExactOptionalProperty("gnrl_modif", "i", "Stored ElmDsl field gnrl_modif", py_name="gnrl_modif", optional=True),
        DgsExactOptionalProperty("appr_modif", "i", "Stored ElmDsl field appr_modif", py_name="appr_modif", optional=True),
        DgsExactOptionalProperty("desc", "a:2048", "Stored ElmDsl description", py_name="desc", optional=True),
        DgsProperty("root_id", "p", "Stored ElmDsl root reference", py_name="root_id", optional=True),
    ]

    def __init__(self) -> None:
        self.ID: str = ""
        self.loc_name: str = ""
        self.fold_id: str = ""
        self.typ_id: str = ""
        self.outserv: int = 0
        self.params: List[float | str | None] = list()
        self.pelm: List[str | None] = list()
        self.signal: List[str] = list()
        self.parameter_names: List[str] = list()
        # Internal ``array_`` characteristics ("Advanced 1" page): every array
        # owns two adjacent columns and states its point count in row 0.
        self.matrix: List[List[float | None]] = list()
        # Second internal matrix (two-dimensional characteristics), retained as exported.
        self.matrix2: List[List[float | None]] = list()
        # External ``oarray_`` characteristics: references to child IntMat objects.
        self.oarrmat: List[str] = list()
        self.chr_name: str | None = None
        self.for_name: str | None = None
        self.dat_src: str | None = None
        self.gnrl_modby: str | None = None
        self.appr_modby: str | None = None
        self.iSchemeStatus: int | None = None
        self.appr_status: int | None = None
        self.iAstabint: int | None = None
        self.gnrl_modif: int | None = None
        self.appr_modif: int | None = None
        self.desc: str | None = None
        self.root_id: str | None = None

    def get_parameter_map(self) -> Dict[str, float | str | None]:
        """
        Return the instance parameter mapping using the DGS order.

        :return: Dictionary keyed by PowerFactory parameter name.
        """
        return {
            name: value
            for name, value in zip(self.parameter_names, self.params)
        }

    @classmethod
    def parse_line(cls, line: str, header_map: dict[str, int]):
        parts = split_dgs_line(line)
        obj = super().parse_line(line, header_map)

        raw_params_size = dgs_get(parts, header_map, 'params:SIZEROW')
        n_params = int(float(
            raw_params_size.replace(',', '.'))) if raw_params_size is not None and raw_params_size.strip() != '' else 0
        for i in range(n_params):
            # The ElmDsl row stores the concrete instance values that must later feed the generated event_dict.
            obj.params.append(parse_elm_dsl_param_value(dgs_get(parts, header_map, f'params:{i}')))

        raw_pelm = dgs_get(parts, header_map, 'pelm:SIZEROW')
        n_pelm = int(float(raw_pelm.replace(',', '.'))) if raw_pelm is not None and raw_pelm.strip() != '' else 0
        for i in range(n_pelm):
            raw_ptr = dgs_get(parts, header_map, f'pelm:{i}')
            raw_ptr = raw_ptr.strip() if raw_ptr is not None else ''
            obj.pelm.append(raw_ptr if raw_ptr != '' and raw_ptr != '*' else None)

        raw_signal = dgs_get(parts, header_map, 'signal:SIZEROW')
        n_signal = int(
            float(raw_signal.replace(',', '.'))) if raw_signal is not None and raw_signal.strip() != '' else 0
        for i in range(n_signal):
            raw_sig = dgs_get(parts, header_map, f'signal:{i}')
            raw_sig = raw_sig.strip() if raw_sig is not None else ''
            # Signal and equipment references use matching slot indices.
            if raw_sig == '*':
                obj.signal.append('')
            else:
                obj.signal.append(raw_sig)

        raw_params = dgs_symbol_text(parts, header_map, 'parameterNames')
        if raw_params is not None and raw_params.strip() not in {'', '*'}:
            obj.parameter_names = [item.strip() for item in raw_params.split(',') if item.strip()]

        obj.matrix = parse_dgs_real_matrix(parts=parts, header_map=header_map, field_name='matrix')
        obj.matrix2 = parse_dgs_real_matrix(parts=parts, header_map=header_map, field_name='matrix2')

        n_oarrmat = parse_dgs_size(dgs_get(parts, header_map, 'oarrmat:SIZEROW'))
        for i in range(n_oarrmat):
            raw_ptr = dgs_get(parts, header_map, f'oarrmat:{i}')
            raw_ptr = raw_ptr.strip() if raw_ptr is not None else ''
            if raw_ptr != '' and raw_ptr != '*':
                obj.oarrmat.append(raw_ptr)

        return obj

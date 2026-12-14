# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsexactoptionalproperty import DgsExactOptionalProperty
from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty

from typing import Any, Dict, List


from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement
from VeraGridEngine.IO.dgs.devices._parsing import parse_dgs_real_matrix, parse_dgs_string_vector, split_dgs_line



class IntMat(DGSElement):
    """PowerFactory matrix object holding an external ``oarray_``/``omatrix_`` characteristic."""

    __slots__ = (
        "ID",
        "loc_name",
        "fold_id",
        "matrix",
        "pfd_row_labels",
        "pfd_column_labels",
        "pfd_root_id",
        "raw_pfd_payload",
        "chr_name",
        "for_name",
        "dat_src",
        "gnrl_modby",
        "iec_tab",
        "iSchemeStatus",
        "gnrl_modif",
    )
    element_type = 'IntMat'
    properties_list = [
        DgsProperty('ID', 'a:40', 'DGS field ID (a:40)', py_name='ID'),
        DgsProperty('loc_name', 'a:80', 'DGS field loc_name (a:80)', py_name='loc_name'),
        DgsProperty('fold_id', 'p', 'Owning object, e.g. the ElmDsl using the characteristic', py_name='fold_id'),
        DgsProperty('root_id', 'p', 'Source root', py_name='pfd_root_id', optional=True),
        DgsExactOptionalProperty("chr_name", "a:40", "Stored IntMat field chr_name", py_name="chr_name", optional=True),
        DgsExactOptionalProperty("for_name", "a:100", "Stored IntMat field for_name", py_name="for_name", optional=True),
        DgsExactOptionalProperty("dat_src", "a:6", "Stored IntMat field dat_src", py_name="dat_src", optional=True),
        DgsExactOptionalProperty("gnrl_modby", "a:80", "Stored IntMat field gnrl_modby", py_name="gnrl_modby", optional=True),
        DgsExactOptionalProperty("iec_tab", "a:20", "Stored IntMat field iec_tab", py_name="iec_tab", optional=True),
        DgsExactOptionalProperty("iSchemeStatus", "i", "Stored IntMat field iSchemeStatus", py_name="iSchemeStatus", optional=True),
        DgsExactOptionalProperty("gnrl_modif", "i", "Stored IntMat field gnrl_modif", py_name="gnrl_modif", optional=True),
    ]

    def __init__(self) -> None:
        self.ID: str = ""
        self.loc_name: str = ""
        self.fold_id: str = ""
        self.matrix: List[List[float | None]] = list()
        self.pfd_row_labels: str = ""
        self.pfd_column_labels: str = ""
        self.pfd_root_id: str | None = None
        self.raw_pfd_payload: bytes | None = None
        self.chr_name: str | None = None
        self.for_name: str | None = None
        self.dat_src: str | None = None
        self.gnrl_modby: str | None = None
        self.iec_tab: str | None = None
        self.iSchemeStatus: int | None = None
        self.gnrl_modif: int | None = None

    @classmethod
    def parse_line(cls, line: str, header_map: dict[str, int]) -> "IntMat":
        """Read the numeric matrix and its row and column labels.

        :param line: Raw DGS row.
        :param header_map: Column indices by attribute name.
        :return: Parsed matrix object.
        """
        parts: List[str] = split_dgs_line(line)
        obj: IntMat = super().parse_line(line, header_map)
        obj.matrix = parse_dgs_real_matrix(parts=parts, header_map=header_map, field_name='M')
        obj.pfd_row_labels = parse_dgs_string_vector(parts, header_map, "RowLabels") or ""
        obj.pfd_column_labels = parse_dgs_string_vector(parts, header_map, "ColLabels") or ""
        return obj

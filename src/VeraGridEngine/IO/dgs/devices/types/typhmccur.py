# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty

from typing import Any, Dict, List


from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement
from VeraGridEngine.IO.dgs.devices._parsing import dgs_get, parse_dgs_float_vector, parse_dgs_real_matrix, parse_dgs_size, parse_dgs_string_vector, split_dgs_line



class TypHmccur(DGSElement):
    """PowerFactory harmonic source spectrum and its stored frequency data."""

    __slots__ = (
        "ID",
        "fold_id",
        "loc_name",
        "chr_name",
        "for_name",
        "dat_src",
        "gnrl_modby",
        "manuf",
        "appr_modby",
        "iSchemeStatus",
        "appr_status",
        "i_usym",
        "gnrl_modif",
        "appr_modif",
        "root_id",
        "doc_id",
        "raw_pfd_payload",
        "ifreqs",
        "ka",
        "ca_phase",
        "kb",
        "cb_phase",
        "kc",
        "cc_phase",
        "kbal",
        "cbal_phase",
        "curr_iec1",
        "hrm_iec2",
        "curr_iec2",
        "k012mat",
        "k012mat_columns",
        "desc",
        "typemetadata_version",
        "typemetadata_key",
        "typemetadata_changeLog",
    )
    element_type = "TypHmccur"
    vector_names: tuple[str, ...] = ("ifreqs", "ka", "ca_phase", "kb", "cb_phase", "kc", "cc_phase", "kbal",
                                     "cbal_phase", "curr_iec1", "hrm_iec2", "curr_iec2")
    matrix_names: tuple[str, ...] = ('k012mat',)
    text_names: tuple[str, ...] = ('desc', 'typemetadata_version', 'typemetadata_key', 'typemetadata_changeLog')
    properties_list = [
        DgsProperty("ID", "a:40", "Object identifier", py_name="ID"),
        DgsProperty("fold_id", "p", "Parent", py_name="fold_id"),
        DgsProperty("loc_name", "a:80", "PowerFactory field loc_name", py_name="loc_name"),
        DgsProperty("chr_name", "a:40", "PowerFactory field chr_name", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "PowerFactory field for_name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "PowerFactory field dat_src", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "PowerFactory field gnrl_modby", py_name="gnrl_modby"),
        DgsProperty("manuf", "a:40", "PowerFactory field manuf", py_name="manuf"),
        DgsProperty("appr_modby", "a:80", "PowerFactory field appr_modby", py_name="appr_modby"),
        DgsProperty("iSchemeStatus", "i", "PowerFactory field iSchemeStatus", py_name="iSchemeStatus"),
        DgsProperty("appr_status", "i", "PowerFactory field appr_status", py_name="appr_status"),
        DgsProperty("i_usym", "i", "PowerFactory field i_usym", py_name="i_usym"),
        DgsProperty("gnrl_modif", "i", "PowerFactory field gnrl_modif", py_name="gnrl_modif"),
        DgsProperty("appr_modif", "i", "PowerFactory field appr_modif", py_name="appr_modif"),
        DgsProperty("root_id", "p", "PowerFactory reference root_id", py_name="root_id"),
        DgsProperty("doc_id", "p", "PowerFactory reference doc_id", py_name="doc_id"),
    ]

    def __init__(self) -> None:
        """Initialize the harmonic spectrum fields.

        :return: None.
        """
        self.ID: str = ""
        self.fold_id: str | None = None
        self.loc_name: str = ""
        self.chr_name: str = ""
        self.for_name: str = ""
        self.dat_src: str = ""
        self.gnrl_modby: str = ""
        self.manuf: str = ""
        self.appr_modby: str = ""
        self.iSchemeStatus: int = 0
        self.appr_status: int = 0
        self.i_usym: int = 0
        self.gnrl_modif: int = 0
        self.appr_modif: int = 0
        self.root_id: str | None = None
        self.doc_id: str | None = None
        self.raw_pfd_payload: bytes | None = None
        self.ifreqs: List[float | None] = list()
        self.ka: List[float | None] = list()
        self.ca_phase: List[float | None] = list()
        self.kb: List[float | None] = list()
        self.cb_phase: List[float | None] = list()
        self.kc: List[float | None] = list()
        self.cc_phase: List[float | None] = list()
        self.kbal: List[float | None] = list()
        self.cbal_phase: List[float | None] = list()
        self.curr_iec1: List[float | None] = list()
        self.hrm_iec2: List[float | None] = list()
        self.curr_iec2: List[float | None] = list()
        self.k012mat: List[List[float | None]] = list()
        self.k012mat_columns: int = 0
        self.desc: str = ""
        self.typemetadata_version: str = ""
        self.typemetadata_key: str = ""
        self.typemetadata_changeLog: str = ""

    def vectors(self) -> tuple[List[float | None], ...]:
        """Return source vectors in DGS order.

        :return: Numeric vectors.
        """
        return (
            self.ifreqs,
            self.ka,
            self.ca_phase,
            self.kb,
            self.cb_phase,
            self.kc,
            self.cc_phase,
            self.kbal,
            self.cbal_phase,
            self.curr_iec1,
            self.hrm_iec2,
            self.curr_iec2,
        )

    def texts(self) -> tuple[str, ...]:
        """Return source descriptions in DGS order.

        :return: Text fields.
        """
        return (self.desc, self.typemetadata_version, self.typemetadata_key, self.typemetadata_changeLog)

    @classmethod
    def parse_line(cls, line: str, header_map: dict[str, int]) -> TypHmccur:
        """Read harmonic spectrum vectors, sequence matrix and metadata.

        :param line: Complete DGS record.
        :param header_map: Column names and indices.
        :return: Parsed harmonic source spectrum.
        """
        parts: List[str] = split_dgs_line(line)
        obj: TypHmccur = super().parse_line(line, header_map)
        obj.ifreqs = parse_dgs_float_vector(parts, header_map, "ifreqs")
        obj.ka = parse_dgs_float_vector(parts, header_map, "ka")
        obj.ca_phase = parse_dgs_float_vector(parts, header_map, "ca_phase")
        obj.kb = parse_dgs_float_vector(parts, header_map, "kb")
        obj.cb_phase = parse_dgs_float_vector(parts, header_map, "cb_phase")
        obj.kc = parse_dgs_float_vector(parts, header_map, "kc")
        obj.cc_phase = parse_dgs_float_vector(parts, header_map, "cc_phase")
        obj.kbal = parse_dgs_float_vector(parts, header_map, "kbal")
        obj.cbal_phase = parse_dgs_float_vector(parts, header_map, "cbal_phase")
        obj.curr_iec1 = parse_dgs_float_vector(parts, header_map, "curr_iec1")
        obj.hrm_iec2 = parse_dgs_float_vector(parts, header_map, "hrm_iec2")
        obj.curr_iec2 = parse_dgs_float_vector(parts, header_map, "curr_iec2")
        obj.k012mat = parse_dgs_real_matrix(parts, header_map, "k012mat")
        matrix_columns: int = parse_dgs_size(dgs_get(parts, header_map, "k012mat:SIZECOL"))
        if matrix_columns <= len(header_map):
            obj.k012mat_columns = matrix_columns
        else:
            pass
        obj.desc = parse_dgs_string_vector(parts, header_map, "desc") or ""
        obj.typemetadata_version = parse_dgs_string_vector(parts, header_map, "typemetadata_version") or ""
        obj.typemetadata_key = parse_dgs_string_vector(parts, header_map, "typemetadata_key") or ""
        obj.typemetadata_changeLog = parse_dgs_string_vector(parts, header_map, "typemetadata_changeLog") or ""
        return obj

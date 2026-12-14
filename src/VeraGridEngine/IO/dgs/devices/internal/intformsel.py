# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty

from typing import Any, Dict, List


from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement
from VeraGridEngine.IO.dgs.devices._parsing import parse_dgs_reference_vector, parse_dgs_string_vector, split_dgs_line



class IntFormsel(DGSElement):
    """PowerFactory result-format selection and ordered form references."""

    __slots__ = (
        "ID",
        "fold_id",
        "loc_name",
        "chr_name",
        "for_name",
        "dat_src",
        "gnrl_modby",
        "usedfor",
        "iSchemeStatus",
        "gnrl_modif",
        "otar_bas_s",
        "otar_ldf_s",
        "otar_ldf_r",
        "otar_shc_s",
        "otar_shc_r",
        "otar_pro_s",
        "otar_pro_r",
        "otar_hrm_s",
        "otar_hrm_r",
        "otar_rms_s",
        "otar_rms_r",
        "otar_emt_r",
        "otar_opf_s",
        "otar_opf_r",
        "otar_shcf_s",
        "otar_shcf_r",
        "otar_rel_s",
        "otar_sans_s",
        "otar_sans_r",
        "otar_s613_s",
        "form_bas_s",
        "form_ldf_s",
        "form_ldf_r",
        "form_shc_s",
        "form_shc_r",
        "form_pro_s",
        "form_pro_r",
        "form_hrm_s",
        "form_hrm_r",
        "form_rms_s",
        "form_rms_r",
        "form_emt_r",
        "form_opf_s",
        "form_opf_r",
        "form_shcf_s",
        "form_shcf_r",
        "all_forms",
        "brc_forms",
        "nod_forms",
        "form_this",
        "form_rel_s",
        "form_sans_s",
        "form_sans_r",
        "form_s613_s",
    )
    element_type = "IntFormsel"
    properties_list = [
        DgsProperty("ID", "a:40", "Object ID", py_name="ID"),
        DgsProperty("fold_id", "p", "Parent", py_name="fold_id"),
        DgsProperty("loc_name", "a:80", "loc_name", py_name="loc_name"),
        DgsProperty("chr_name", "a:40", "chr_name", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "for_name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "dat_src", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "gnrl_modby", py_name="gnrl_modby"),
        DgsProperty("usedfor", "a:80", "usedfor", py_name="usedfor"),
        DgsProperty("iSchemeStatus", "i", "iSchemeStatus", py_name="iSchemeStatus"),
        DgsProperty("gnrl_modif", "i", "gnrl_modif", py_name="gnrl_modif"),
    ]

    def __init__(self) -> None:
        """Initialize format selection fields and vectors.

        :return: None.
        """
        self.ID: str = ""
        self.fold_id: str | None = None
        self.loc_name: str = ""
        self.chr_name: str = ""
        self.for_name: str = ""
        self.dat_src: str = ""
        self.gnrl_modby: str = ""
        self.usedfor: str = ""
        self.iSchemeStatus: int = 0
        self.gnrl_modif: int = 0
        self.otar_bas_s: str = ""
        self.otar_ldf_s: str = ""
        self.otar_ldf_r: str = ""
        self.otar_shc_s: str = ""
        self.otar_shc_r: str = ""
        self.otar_pro_s: str = ""
        self.otar_pro_r: str = ""
        self.otar_hrm_s: str = ""
        self.otar_hrm_r: str = ""
        self.otar_rms_s: str = ""
        self.otar_rms_r: str = ""
        self.otar_emt_r: str = ""
        self.otar_opf_s: str = ""
        self.otar_opf_r: str = ""
        self.otar_shcf_s: str = ""
        self.otar_shcf_r: str = ""
        self.otar_rel_s: str = ""
        self.otar_sans_s: str = ""
        self.otar_sans_r: str = ""
        self.otar_s613_s: str = ""
        self.form_bas_s: List[str | None] = list()
        self.form_ldf_s: List[str | None] = list()
        self.form_ldf_r: List[str | None] = list()
        self.form_shc_s: List[str | None] = list()
        self.form_shc_r: List[str | None] = list()
        self.form_pro_s: List[str | None] = list()
        self.form_pro_r: List[str | None] = list()
        self.form_hrm_s: List[str | None] = list()
        self.form_hrm_r: List[str | None] = list()
        self.form_rms_s: List[str | None] = list()
        self.form_rms_r: List[str | None] = list()
        self.form_emt_r: List[str | None] = list()
        self.form_opf_s: List[str | None] = list()
        self.form_opf_r: List[str | None] = list()
        self.form_shcf_s: List[str | None] = list()
        self.form_shcf_r: List[str | None] = list()
        self.all_forms: List[str | None] = list()
        self.brc_forms: List[str | None] = list()
        self.nod_forms: List[str | None] = list()
        self.form_this: List[str | None] = list()
        self.form_rel_s: List[str | None] = list()
        self.form_sans_s: List[str | None] = list()
        self.form_sans_r: List[str | None] = list()
        self.form_s613_s: List[str | None] = list()

    @classmethod
    def parse_line(cls, line: str, header_map: dict[str, int]) -> IntFormsel:
        """Read selection text and reference vectors with their empty slots.

        :param line: Complete DGS record.
        :param header_map: Column names and indices.
        :return: Parsed format selection.
        """
        parts: List[str] = split_dgs_line(line)
        obj: IntFormsel = super().parse_line(line, header_map)
        obj.otar_bas_s = parse_dgs_string_vector(parts, header_map, "otar_bas_s") or ""
        obj.otar_ldf_s = parse_dgs_string_vector(parts, header_map, "otar_ldf_s") or ""
        obj.otar_ldf_r = parse_dgs_string_vector(parts, header_map, "otar_ldf_r") or ""
        obj.otar_shc_s = parse_dgs_string_vector(parts, header_map, "otar_shc_s") or ""
        obj.otar_shc_r = parse_dgs_string_vector(parts, header_map, "otar_shc_r") or ""
        obj.otar_pro_s = parse_dgs_string_vector(parts, header_map, "otar_pro_s") or ""
        obj.otar_pro_r = parse_dgs_string_vector(parts, header_map, "otar_pro_r") or ""
        obj.otar_hrm_s = parse_dgs_string_vector(parts, header_map, "otar_hrm_s") or ""
        obj.otar_hrm_r = parse_dgs_string_vector(parts, header_map, "otar_hrm_r") or ""
        obj.otar_rms_s = parse_dgs_string_vector(parts, header_map, "otar_rms_s") or ""
        obj.otar_rms_r = parse_dgs_string_vector(parts, header_map, "otar_rms_r") or ""
        obj.otar_emt_r = parse_dgs_string_vector(parts, header_map, "otar_emt_r") or ""
        obj.otar_opf_s = parse_dgs_string_vector(parts, header_map, "otar_opf_s") or ""
        obj.otar_opf_r = parse_dgs_string_vector(parts, header_map, "otar_opf_r") or ""
        obj.otar_shcf_s = parse_dgs_string_vector(parts, header_map, "otar_shcf_s") or ""
        obj.otar_shcf_r = parse_dgs_string_vector(parts, header_map, "otar_shcf_r") or ""
        obj.otar_rel_s = parse_dgs_string_vector(parts, header_map, "otar_rel_s") or ""
        obj.otar_sans_s = parse_dgs_string_vector(parts, header_map, "otar_sans_s") or ""
        obj.otar_sans_r = parse_dgs_string_vector(parts, header_map, "otar_sans_r") or ""
        obj.otar_s613_s = parse_dgs_string_vector(parts, header_map, "otar_s613_s") or ""
        obj.form_bas_s = parse_dgs_reference_vector(parts, header_map, "form_bas_s")
        obj.form_ldf_s = parse_dgs_reference_vector(parts, header_map, "form_ldf_s")
        obj.form_ldf_r = parse_dgs_reference_vector(parts, header_map, "form_ldf_r")
        obj.form_shc_s = parse_dgs_reference_vector(parts, header_map, "form_shc_s")
        obj.form_shc_r = parse_dgs_reference_vector(parts, header_map, "form_shc_r")
        obj.form_pro_s = parse_dgs_reference_vector(parts, header_map, "form_pro_s")
        obj.form_pro_r = parse_dgs_reference_vector(parts, header_map, "form_pro_r")
        obj.form_hrm_s = parse_dgs_reference_vector(parts, header_map, "form_hrm_s")
        obj.form_hrm_r = parse_dgs_reference_vector(parts, header_map, "form_hrm_r")
        obj.form_rms_s = parse_dgs_reference_vector(parts, header_map, "form_rms_s")
        obj.form_rms_r = parse_dgs_reference_vector(parts, header_map, "form_rms_r")
        obj.form_emt_r = parse_dgs_reference_vector(parts, header_map, "form_emt_r")
        obj.form_opf_s = parse_dgs_reference_vector(parts, header_map, "form_opf_s")
        obj.form_opf_r = parse_dgs_reference_vector(parts, header_map, "form_opf_r")
        obj.form_shcf_s = parse_dgs_reference_vector(parts, header_map, "form_shcf_s")
        obj.form_shcf_r = parse_dgs_reference_vector(parts, header_map, "form_shcf_r")
        obj.all_forms = parse_dgs_reference_vector(parts, header_map, "all_forms")
        obj.brc_forms = parse_dgs_reference_vector(parts, header_map, "brc_forms")
        obj.nod_forms = parse_dgs_reference_vector(parts, header_map, "nod_forms")
        obj.form_this = parse_dgs_reference_vector(parts, header_map, "form_this")
        obj.form_rel_s = parse_dgs_reference_vector(parts, header_map, "form_rel_s")
        obj.form_sans_s = parse_dgs_reference_vector(parts, header_map, "form_sans_s")
        obj.form_sans_r = parse_dgs_reference_vector(parts, header_map, "form_sans_r")
        obj.form_s613_s = parse_dgs_reference_vector(parts, header_map, "form_s613_s")
        return obj

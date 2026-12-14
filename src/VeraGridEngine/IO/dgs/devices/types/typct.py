# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsexactoptionalproperty import DgsExactOptionalProperty
from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty

from typing import Any, Dict, List


from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement
from VeraGridEngine.IO.dgs.devices._parsing import dgs_get, parse_dgs_bounded_float_vector, split_dgs_line



class TypCt(DGSElement):
    __slots__ = (
        "ID",
        "OP",
        "loc_name",
        "fold_id",
        "primtaps_SIZEROW",
        "primtaps_0",
        "sectaps_SIZEROW",
        "sectaps_0",
        "primtaps",
        "sectaps",
        "raw_pfd_payload",
        "desc",
        "typemetadata_version",
        "typemetadata_key",
        "typemetadata_changeLog",
        "chr_name",
        "for_name",
        "dat_src",
        "gnrl_modby",
        "iopt_sat",
        "manuf",
        "appr_modby",
        "iSchemeStatus",
        "appr_status",
        "Snom",
        "Zb",
        "Vmax",
        "raclass",
        "aclimit",
        "Ithr",
        "gnrl_modif",
        "appr_modif",
        "root_id",
        "doc_id",
    )
    element_type = 'TypCt'
    properties_list = [
        DgsProperty('ID', 'a:40', 'Unique identifier of the current transformer type', py_name='ID'),
        DgsExactOptionalProperty("desc", "a:2048", "Stored description", py_name="desc", optional=True),
        DgsExactOptionalProperty("typemetadata_version", "a:2048", "Stored metadata version", py_name="typemetadata_version", optional=True),
        DgsExactOptionalProperty("typemetadata_key", "a:2048", "Stored metadata key", py_name="typemetadata_key", optional=True),
        DgsExactOptionalProperty("typemetadata_changeLog", "a:2048", "Stored metadata change log", py_name="typemetadata_changeLog", optional=True),
        DgsProperty('OP', 'a:1', 'DGS operation marker for the current transformer type', py_name='OP'),
        DgsProperty('loc_name', 'a:80', 'Name of the current transformer type', py_name='loc_name'),
        DgsProperty('fold_id', 'p', 'Folder containing the current transformer type', py_name='fold_id'),
        DgsProperty('primtaps:SIZEROW', 'i', 'Number of available primary tap values', py_name='primtaps_SIZEROW'),
        DgsProperty('primtaps:0', 'r', 'First primary tap value', py_name='primtaps_0'),
        DgsProperty('sectaps:SIZEROW', 'i', 'Number of available secondary tap values', py_name='sectaps_SIZEROW'),
        DgsProperty('sectaps:0', 'r', 'First secondary tap value', py_name='sectaps_0'),
        DgsExactOptionalProperty("chr_name", "a:40", "Stored TypCt field chr_name", py_name="chr_name", optional=True),
        DgsExactOptionalProperty("for_name", "a:100", "Stored TypCt field for_name", py_name="for_name", optional=True),
        DgsExactOptionalProperty("dat_src", "a:6", "Stored TypCt field dat_src", py_name="dat_src", optional=True),
        DgsExactOptionalProperty("gnrl_modby", "a:80", "Stored TypCt field gnrl_modby", py_name="gnrl_modby", optional=True),
        DgsExactOptionalProperty("iopt_sat", "a:12", "Stored TypCt field iopt_sat", py_name="iopt_sat", optional=True),
        DgsExactOptionalProperty("manuf", "a:40", "Stored TypCt field manuf", py_name="manuf", optional=True),
        DgsExactOptionalProperty("appr_modby", "a:80", "Stored TypCt field appr_modby", py_name="appr_modby", optional=True),
        DgsExactOptionalProperty("iSchemeStatus", "i", "Stored TypCt field iSchemeStatus", py_name="iSchemeStatus", optional=True),
        DgsExactOptionalProperty("appr_status", "i", "Stored TypCt field appr_status", py_name="appr_status", optional=True),
        DgsExactOptionalProperty("Snom", "r", "Stored TypCt field Snom", py_name="Snom", optional=True),
        DgsExactOptionalProperty("Zb", "r", "Stored TypCt field Zb", py_name="Zb", optional=True),
        DgsExactOptionalProperty("Vmax", "r", "Stored TypCt field Vmax", py_name="Vmax", optional=True),
        DgsExactOptionalProperty("raclass", "r", "Stored TypCt field raclass", py_name="raclass", optional=True),
        DgsExactOptionalProperty("aclimit", "r", "Stored TypCt field aclimit", py_name="aclimit", optional=True),
        DgsExactOptionalProperty("Ithr", "r", "Stored TypCt field Ithr", py_name="Ithr", optional=True),
        DgsExactOptionalProperty("gnrl_modif", "i", "Stored TypCt field gnrl_modif", py_name="gnrl_modif", optional=True),
        DgsExactOptionalProperty("appr_modif", "i", "Stored TypCt field appr_modif", py_name="appr_modif", optional=True),
        DgsProperty("root_id", "p", "Stored TypCt reference root_id", py_name="root_id", optional=True),
        DgsProperty("doc_id", "p", "Stored TypCt reference doc_id", py_name="doc_id", optional=True),
    ]

    def __init__(self) -> None:
        self.ID: str = ""
        self.OP: str = ""
        self.loc_name: str = ""
        self.fold_id: str = ""
        self.primtaps_SIZEROW: int = 0
        self.primtaps_0: float = 0.0
        self.sectaps_SIZEROW: int = 0
        self.sectaps_0: float = 0.0
        self.primtaps: List[float] = list()
        self.sectaps: List[float] = list()
        self.chr_name: str | None = None
        self.for_name: str | None = None
        self.dat_src: str | None = None
        self.gnrl_modby: str | None = None
        self.iopt_sat: str | None = None
        self.manuf: str | None = None
        self.appr_modby: str | None = None
        self.iSchemeStatus: int | None = None
        self.appr_status: int | None = None
        self.Snom: float | None = None
        self.Zb: float | None = None
        self.Vmax: float | None = None
        self.raclass: float | None = None
        self.aclimit: float | None = None
        self.Ithr: float | None = None
        self.gnrl_modif: int | None = None
        self.appr_modif: int | None = None
        self.root_id: str | None = None
        self.doc_id: str | None = None
        self.raw_pfd_payload: bytes | None = None
        self.desc: str | None = None
        self.typemetadata_version: str | None = None
        self.typemetadata_key: str | None = None
        self.typemetadata_changeLog: str | None = None

    @classmethod
    def parse_line(cls, line: str, header_map: dict[str, int]):
        parts = split_dgs_line(line)
        obj = super().parse_line(line, header_map)

        obj.ID = str(cls.properties['ID'].parse(dgs_get(parts, header_map, 'ID') or ""))
        obj.OP = str(cls.properties['OP'].parse(dgs_get(parts, header_map, 'OP') or ""))
        obj.loc_name = str(cls.properties['loc_name'].parse(dgs_get(parts, header_map, 'loc_name') or ""))
        fold_raw = dgs_get(parts, header_map, 'fold_id')
        obj.fold_id = str(cls.properties['fold_id'].parse(fold_raw or "")) if fold_raw is not None else ""
        obj.primtaps_SIZEROW = int(
            cls.properties['primtaps:SIZEROW'].parse(dgs_get(parts, header_map, 'primtaps:SIZEROW') or "0") or 0)
        obj.primtaps_0 = float(
            cls.properties['primtaps:0'].parse(dgs_get(parts, header_map, 'primtaps:0') or "0") or 0.0)
        obj.sectaps_SIZEROW = int(
            cls.properties['sectaps:SIZEROW'].parse(dgs_get(parts, header_map, 'sectaps:SIZEROW') or "0") or 0)
        obj.sectaps_0 = float(cls.properties['sectaps:0'].parse(dgs_get(parts, header_map, 'sectaps:0') or "0") or 0.0)

        obj.primtaps = parse_dgs_bounded_float_vector(parts, header_map, "primtaps", len(header_map))
        obj.sectaps = parse_dgs_bounded_float_vector(parts, header_map, "sectaps", len(header_map))

        return obj

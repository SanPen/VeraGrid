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



class TypVt(DGSElement):
    __slots__ = (
        "ID",
        "OP",
        "loc_name",
        "fold_id",
        "primtaps_SIZEROW",
        "primtaps",
        "raw_pfd_payload",
        "desc",
        "typemetadata_version",
        "typemetadata_key",
        "typemetadata_changeLog",
        "chr_name",
        "for_name",
        "dat_src",
        "gnrl_modby",
        "acclass",
        "manuf",
        "appr_modby",
        "iSchemeStatus",
        "iopt_mod",
        "iburdinp",
        "itrmt",
        "appr_status",
        "Snom",
        "Zb",
        "cosb",
        "Rt",
        "Lt",
        "Rm",
        "Lm",
        "Lmsat",
        "psi0",
        "ksat",
        "C1",
        "C2",
        "Uinom",
        "Rcomp",
        "Lcomp",
        "Rfsc",
        "Lfsc",
        "Cfsc",
        "gnrl_modif",
        "appr_modif",
        "root_id",
        "doc_id",
    )
    element_type = 'TypVt'
    properties_list = [
        DgsProperty('ID', 'a:40', 'Unique identifier of the voltage transformer type', py_name='ID'),
        DgsExactOptionalProperty("desc", "a:2048", "Stored description", py_name="desc", optional=True),
        DgsExactOptionalProperty("typemetadata_version", "a:2048", "Stored metadata version", py_name="typemetadata_version", optional=True),
        DgsExactOptionalProperty("typemetadata_key", "a:2048", "Stored metadata key", py_name="typemetadata_key", optional=True),
        DgsExactOptionalProperty("typemetadata_changeLog", "a:2048", "Stored metadata change log", py_name="typemetadata_changeLog", optional=True),
        DgsProperty('OP', 'a:1', 'DGS operation marker for the voltage transformer type', py_name='OP'),
        DgsProperty('loc_name', 'a:80', 'Name of the voltage transformer type', py_name='loc_name'),
        DgsProperty('fold_id', 'p', 'Folder containing the voltage transformer type', py_name='fold_id'),
        DgsProperty('primtaps:SIZEROW', 'i', 'Number of available primary tap values', py_name='primtaps_SIZEROW'),
        DgsProperty('primtaps:0', 'r', 'Primary tap value 0', py_name='primtaps_0'),
        DgsProperty('primtaps:1', 'r', 'Primary tap value 1', py_name='primtaps_1'),
        DgsProperty('primtaps:2', 'r', 'Primary tap value 2', py_name='primtaps_2'),
        DgsProperty('primtaps:3', 'r', 'Primary tap value 3', py_name='primtaps_3'),
        DgsProperty('primtaps:4', 'r', 'Primary tap value 4', py_name='primtaps_4'),
        DgsProperty('primtaps:5', 'r', 'Primary tap value 5', py_name='primtaps_5'),
        DgsProperty('primtaps:6', 'r', 'Primary tap value 6', py_name='primtaps_6'),
        DgsProperty('primtaps:7', 'r', 'Primary tap value 7', py_name='primtaps_7'),
        DgsProperty('primtaps:8', 'r', 'Primary tap value 8', py_name='primtaps_8'),
        DgsProperty('primtaps:9', 'r', 'Primary tap value 9', py_name='primtaps_9'),
        DgsProperty('primtaps:10', 'r', 'Primary tap value 10', py_name='primtaps_10'),
        DgsProperty('primtaps:11', 'r', 'Primary tap value 11', py_name='primtaps_11'),
        DgsProperty('primtaps:12', 'r', 'Primary tap value 12', py_name='primtaps_12'),
        DgsProperty('primtaps:13', 'r', 'Primary tap value 13', py_name='primtaps_13'),
        DgsProperty('primtaps:14', 'r', 'Primary tap value 14', py_name='primtaps_14'),
        DgsProperty('primtaps:15', 'r', 'Primary tap value 15', py_name='primtaps_15'),
        DgsProperty('primtaps:16', 'r', 'Primary tap value 16', py_name='primtaps_16'),
        DgsProperty('primtaps:17', 'r', 'Primary tap value 17', py_name='primtaps_17'),
        DgsProperty('primtaps:18', 'r', 'Primary tap value 18', py_name='primtaps_18'),
        DgsProperty('primtaps:19', 'r', 'Primary tap value 19', py_name='primtaps_19'),
        DgsProperty('primtaps:20', 'r', 'Primary tap value 20', py_name='primtaps_20'),
        DgsProperty('primtaps:21', 'r', 'Primary tap value 21', py_name='primtaps_21'),
        DgsProperty('primtaps:22', 'r', 'Primary tap value 22', py_name='primtaps_22'),
        DgsProperty('primtaps:23', 'r', 'Primary tap value 23', py_name='primtaps_23'),
        DgsProperty('primtaps:24', 'r', 'Primary tap value 24', py_name='primtaps_24'),
        DgsProperty('primtaps:25', 'r', 'Primary tap value 25', py_name='primtaps_25'),
        DgsProperty('primtaps:26', 'r', 'Primary tap value 26', py_name='primtaps_26'),
        DgsProperty('primtaps:27', 'r', 'Primary tap value 27', py_name='primtaps_27'),
        DgsProperty('primtaps:28', 'r', 'Primary tap value 28', py_name='primtaps_28'),
        DgsProperty('primtaps:29', 'r', 'Primary tap value 29', py_name='primtaps_29'),
        DgsProperty('primtaps:30', 'r', 'Primary tap value 30', py_name='primtaps_30'),
        DgsProperty('primtaps:31', 'r', 'Primary tap value 31', py_name='primtaps_31'),
        DgsProperty('primtaps:32', 'r', 'Primary tap value 32', py_name='primtaps_32'),
        DgsProperty('primtaps:33', 'r', 'Primary tap value 33', py_name='primtaps_33'),
        DgsProperty('primtaps:34', 'r', 'Primary tap value 34', py_name='primtaps_34'),
        DgsProperty('primtaps:35', 'r', 'Primary tap value 35', py_name='primtaps_35'),
        DgsProperty('primtaps:36', 'r', 'Primary tap value 36', py_name='primtaps_36'),
        DgsProperty('primtaps:37', 'r', 'Primary tap value 37', py_name='primtaps_37'),
        DgsProperty('primtaps:38', 'r', 'Primary tap value 38', py_name='primtaps_38'),
        DgsExactOptionalProperty("chr_name", "a:40", "Stored TypVt field chr_name", py_name="chr_name", optional=True),
        DgsExactOptionalProperty("for_name", "a:100", "Stored TypVt field for_name", py_name="for_name", optional=True),
        DgsExactOptionalProperty("dat_src", "a:6", "Stored TypVt field dat_src", py_name="dat_src", optional=True),
        DgsExactOptionalProperty("gnrl_modby", "a:80", "Stored TypVt field gnrl_modby", py_name="gnrl_modby", optional=True),
        DgsExactOptionalProperty("acclass", "a:40", "Stored TypVt field acclass", py_name="acclass", optional=True),
        DgsExactOptionalProperty("manuf", "a:40", "Stored TypVt field manuf", py_name="manuf", optional=True),
        DgsExactOptionalProperty("appr_modby", "a:80", "Stored TypVt field appr_modby", py_name="appr_modby", optional=True),
        DgsExactOptionalProperty("iSchemeStatus", "i", "Stored TypVt field iSchemeStatus", py_name="iSchemeStatus", optional=True),
        DgsExactOptionalProperty("iopt_mod", "i", "Stored TypVt field iopt_mod", py_name="iopt_mod", optional=True),
        DgsExactOptionalProperty("iburdinp", "i", "Stored TypVt field iburdinp", py_name="iburdinp", optional=True),
        DgsExactOptionalProperty("itrmt", "i", "Stored TypVt field itrmt", py_name="itrmt", optional=True),
        DgsExactOptionalProperty("appr_status", "i", "Stored TypVt field appr_status", py_name="appr_status", optional=True),
        DgsExactOptionalProperty("Snom", "r", "Stored TypVt field Snom", py_name="Snom", optional=True),
        DgsExactOptionalProperty("Zb", "r", "Stored TypVt field Zb", py_name="Zb", optional=True),
        DgsExactOptionalProperty("cosb", "r", "Stored TypVt field cosb", py_name="cosb", optional=True),
        DgsExactOptionalProperty("Rt", "r", "Stored TypVt field Rt", py_name="Rt", optional=True),
        DgsExactOptionalProperty("Lt", "r", "Stored TypVt field Lt", py_name="Lt", optional=True),
        DgsExactOptionalProperty("Rm", "r", "Stored TypVt field Rm", py_name="Rm", optional=True),
        DgsExactOptionalProperty("Lm", "r", "Stored TypVt field Lm", py_name="Lm", optional=True),
        DgsExactOptionalProperty("Lmsat", "r", "Stored TypVt field Lmsat", py_name="Lmsat", optional=True),
        DgsExactOptionalProperty("psi0", "r", "Stored TypVt field psi0", py_name="psi0", optional=True),
        DgsExactOptionalProperty("ksat", "r", "Stored TypVt field ksat", py_name="ksat", optional=True),
        DgsExactOptionalProperty("C1", "r", "Stored TypVt field C1", py_name="C1", optional=True),
        DgsExactOptionalProperty("C2", "r", "Stored TypVt field C2", py_name="C2", optional=True),
        DgsExactOptionalProperty("Uinom", "r", "Stored TypVt field Uinom", py_name="Uinom", optional=True),
        DgsExactOptionalProperty("Rcomp", "r", "Stored TypVt field Rcomp", py_name="Rcomp", optional=True),
        DgsExactOptionalProperty("Lcomp", "r", "Stored TypVt field Lcomp", py_name="Lcomp", optional=True),
        DgsExactOptionalProperty("Rfsc", "r", "Stored TypVt field Rfsc", py_name="Rfsc", optional=True),
        DgsExactOptionalProperty("Lfsc", "r", "Stored TypVt field Lfsc", py_name="Lfsc", optional=True),
        DgsExactOptionalProperty("Cfsc", "r", "Stored TypVt field Cfsc", py_name="Cfsc", optional=True),
        DgsExactOptionalProperty("gnrl_modif", "i", "Stored TypVt field gnrl_modif", py_name="gnrl_modif", optional=True),
        DgsExactOptionalProperty("appr_modif", "i", "Stored TypVt field appr_modif", py_name="appr_modif", optional=True),
        DgsProperty("root_id", "p", "Stored TypVt reference root_id", py_name="root_id", optional=True),
        DgsProperty("doc_id", "p", "Stored TypVt reference doc_id", py_name="doc_id", optional=True),
    ]

    def __init__(self) -> None:
        self.ID: str = ""
        self.OP: str = ""
        self.loc_name: str = ""
        self.fold_id: str = ""
        self.primtaps_SIZEROW: int = 0
        self.primtaps: List[float] = list()
        self.chr_name: str | None = None
        self.for_name: str | None = None
        self.dat_src: str | None = None
        self.gnrl_modby: str | None = None
        self.acclass: str | None = None
        self.manuf: str | None = None
        self.appr_modby: str | None = None
        self.iSchemeStatus: int | None = None
        self.iopt_mod: int | None = None
        self.iburdinp: int | None = None
        self.itrmt: int | None = None
        self.appr_status: int | None = None
        self.Snom: float | None = None
        self.Zb: float | None = None
        self.cosb: float | None = None
        self.Rt: float | None = None
        self.Lt: float | None = None
        self.Rm: float | None = None
        self.Lm: float | None = None
        self.Lmsat: float | None = None
        self.psi0: float | None = None
        self.ksat: float | None = None
        self.C1: float | None = None
        self.C2: float | None = None
        self.Uinom: float | None = None
        self.Rcomp: float | None = None
        self.Lcomp: float | None = None
        self.Rfsc: float | None = None
        self.Lfsc: float | None = None
        self.Cfsc: float | None = None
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

        obj.primtaps = parse_dgs_bounded_float_vector(parts, header_map, "primtaps", len(header_map))

        return obj

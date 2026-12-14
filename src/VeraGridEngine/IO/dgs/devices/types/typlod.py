# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsexactoptionalproperty import DgsExactOptionalProperty
from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty



from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement



class TypLod(DGSElement):
    __slots__ = (
        "lodst",
        "loddy",
        "i_nln",
        "t1",
        "tpf",
        "tqf",
        "tpu",
        "tqu",
        "kpf",
        "kqf",
        "udmin",
        "udmax",
        "ID",
        "loc_name",
        "fold_id",
        "kpu",
        "kqu",
        "systp",
        "phtech",
        "for_name",
        "aP",
        "bP",
        "kpu0",
        "kpu1",
        "aQ",
        "bQ",
        "kqu0",
        "kqu1",
        "chr_name",
        "dat_src",
        "gnrl_modby",
        "cnm",
        "manuf",
        "appr_modby",
        "iSchemeStatus",
        "nlnph",
        "iintgnd",
        "emtRLCSig",
        "appr_status",
        "i_pure",
        "i_csrc",
        "pgrd",
        "pfc",
        "Prp",
        "gnrl_modif",
        "appr_modif",
        "root_id",
        "doc_id",
        "desc",
        "typemetadata_version",
        "typemetadata_key",
        "typemetadata_changeLog",
    )
    element_type = 'TypLod'
    properties_list = [
        DgsProperty('lodst', 'r', 'Native RMS load parameter', py_name='lodst', optional=True),
        DgsProperty('loddy', 'r', 'Native RMS load parameter', py_name='loddy', optional=True),
        DgsProperty('i_nln', 'i', 'Native RMS load parameter', py_name='i_nln', optional=True),
        DgsProperty('t1', 'r', 'Native RMS load parameter', py_name='t1', optional=True),
        DgsProperty('tpf', 'r', 'Native RMS load parameter', py_name='tpf', optional=True),
        DgsProperty('tqf', 'r', 'Native RMS load parameter', py_name='tqf', optional=True),
        DgsProperty('tpu', 'r', 'Native RMS load parameter', py_name='tpu', optional=True),
        DgsProperty('tqu', 'r', 'Native RMS load parameter', py_name='tqu', optional=True),
        DgsProperty('kpf', 'r', 'Native RMS load parameter', py_name='kpf', optional=True),
        DgsProperty('kqf', 'r', 'Native RMS load parameter', py_name='kqf', optional=True),
        DgsProperty('udmin', 'r', 'Native RMS load parameter', py_name='udmin', optional=True),
        DgsProperty('udmax', 'r', 'Native RMS load parameter', py_name='udmax', optional=True),

        DgsProperty('ID', 'a:40', 'DGS field ID (a:40)', py_name='ID'),
        DgsProperty('loc_name', 'a:40', 'DGS field loc_name (a:40)', py_name='loc_name'),
        DgsProperty('fold_id', 'p', 'DGS field fold_id (p)', py_name='fold_id'),
        DgsProperty('kpu', 'r', 'DGS field kpu (r)', py_name='kpu'),
        DgsProperty('kqu', 'r', 'DGS field kqu (r)', py_name='kqu'),
        DgsProperty('systp', 'i', 'DGS field systp (i)', py_name='systp'),
        DgsProperty('phtech', 'i', 'DGS field phtech (i)', py_name='phtech'),
        DgsProperty('for_name', 'a:50', 'DGS field for_name (a:50)', py_name='for_name'),
        DgsProperty('aP', 'r', 'DGS field aP (r)', py_name='aP'),
        DgsProperty('bP', 'r', 'DGS field bP (r)', py_name='bP'),
        DgsProperty('kpu0', 'r', 'DGS field kpu0 (r)', py_name='kpu0'),
        DgsProperty('kpu1', 'r', 'DGS field kpu1 (r)', py_name='kpu1'),
        DgsProperty('aQ', 'r', 'DGS field aQ (r)', py_name='aQ'),
        DgsProperty('bQ', 'r', 'DGS field bQ (r)', py_name='bQ'),
        DgsProperty('kqu0', 'r', 'DGS field kqu0 (r)', py_name='kqu0'),
        DgsProperty('kqu1', 'r', 'DGS field kqu1 (r)', py_name='kqu1'),
        DgsExactOptionalProperty("chr_name", "a:40", "Stored TypLod field chr_name", py_name="chr_name", optional=True),
        DgsExactOptionalProperty("dat_src", "a:6", "Stored TypLod field dat_src", py_name="dat_src", optional=True),
        DgsExactOptionalProperty("gnrl_modby", "a:80", "Stored TypLod field gnrl_modby", py_name="gnrl_modby", optional=True),
        DgsExactOptionalProperty("cnm", "a:6", "Stored TypLod field cnm", py_name="cnm", optional=True),
        DgsExactOptionalProperty("manuf", "a:40", "Stored TypLod field manuf", py_name="manuf", optional=True),
        DgsExactOptionalProperty("appr_modby", "a:80", "Stored TypLod field appr_modby", py_name="appr_modby", optional=True),
        DgsExactOptionalProperty("iSchemeStatus", "i", "Stored TypLod field iSchemeStatus", py_name="iSchemeStatus", optional=True),
        DgsExactOptionalProperty("nlnph", "i", "Stored TypLod field nlnph", py_name="nlnph", optional=True),
        DgsExactOptionalProperty("iintgnd", "i", "Stored TypLod field iintgnd", py_name="iintgnd", optional=True),
        DgsExactOptionalProperty("emtRLCSig", "i", "Stored TypLod field emtRLCSig", py_name="emtRLCSig", optional=True),
        DgsExactOptionalProperty("appr_status", "i", "Stored TypLod field appr_status", py_name="appr_status", optional=True),
        DgsExactOptionalProperty("i_pure", "i", "Stored TypLod field i_pure", py_name="i_pure", optional=True),
        DgsExactOptionalProperty("i_csrc", "i", "Stored TypLod field i_csrc", py_name="i_csrc", optional=True),
        DgsExactOptionalProperty("pgrd", "r", "Stored TypLod field pgrd", py_name="pgrd", optional=True),
        DgsExactOptionalProperty("pfc", "r", "Stored TypLod field pfc", py_name="pfc", optional=True),
        DgsExactOptionalProperty("Prp", "r", "Stored TypLod field Prp", py_name="Prp", optional=True),
        DgsExactOptionalProperty("gnrl_modif", "i", "Stored TypLod field gnrl_modif", py_name="gnrl_modif", optional=True),
        DgsExactOptionalProperty("appr_modif", "i", "Stored TypLod field appr_modif", py_name="appr_modif", optional=True),
        DgsProperty("root_id", "p", "Stored TypLod reference root_id", py_name="root_id", optional=True),
        DgsProperty("doc_id", "p", "Stored TypLod reference doc_id", py_name="doc_id", optional=True),
        DgsExactOptionalProperty("desc", "a:2048", "Stored TypLod desc", py_name="desc", optional=True),
        DgsExactOptionalProperty("typemetadata_version", "a:2048", "Stored TypLod typemetadata_version", py_name="typemetadata_version", optional=True),
        DgsExactOptionalProperty("typemetadata_key", "a:2048", "Stored TypLod typemetadata_key", py_name="typemetadata_key", optional=True),
        DgsExactOptionalProperty("typemetadata_changeLog", "a:2048", "Stored TypLod typemetadata_changeLog", py_name="typemetadata_changeLog", optional=True),
    ]

    def __init__(self) -> None:
        self.lodst: float | None = None
        self.loddy: float | None = None
        self.i_nln: int | None = None
        self.t1: float | None = None
        self.tpf: float | None = None
        self.tqf: float | None = None
        self.tpu: float | None = None
        self.tqu: float | None = None
        self.kpf: float | None = None
        self.kqf: float | None = None
        self.udmin: float | None = None
        self.udmax: float | None = None
        self.ID: str = ""
        self.loc_name: str = ""
        self.fold_id: str = ""
        self.kpu: float = 0.0
        self.kqu: float = 0.0
        self.systp: int = 0
        self.phtech: int = 0
        self.for_name: str = ""
        self.aP: float = 0.0
        self.bP: float = 0.0
        self.kpu0: float = 0.0
        self.kpu1: float = 0.0
        self.aQ: float = 0.0
        self.bQ: float = 0.0
        self.kqu0: float = 0.0
        self.kqu1: float = 0.0
        self.chr_name: str | None = None
        self.dat_src: str | None = None
        self.gnrl_modby: str | None = None
        self.cnm: str | None = None
        self.manuf: str | None = None
        self.appr_modby: str | None = None
        self.iSchemeStatus: int | None = None
        self.nlnph: int | None = None
        self.iintgnd: int | None = None
        self.emtRLCSig: int | None = None
        self.appr_status: int | None = None
        self.i_pure: int | None = None
        self.i_csrc: int | None = None
        self.pgrd: float | None = None
        self.pfc: float | None = None
        self.Prp: float | None = None
        self.gnrl_modif: int | None = None
        self.appr_modif: int | None = None
        self.root_id: str | None = None
        self.doc_id: str | None = None
        self.desc: str | None = None
        self.typemetadata_version: str | None = None
        self.typemetadata_key: str | None = None
        self.typemetadata_changeLog: str | None = None

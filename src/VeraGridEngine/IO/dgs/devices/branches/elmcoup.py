# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsexactoptionalproperty import DgsExactOptionalProperty
from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty



from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement



class ElmCoup(DGSElement):
    __slots__ = (
        "ID",
        "loc_name",
        "fold_id",
        "typ_id",
        "chr_name",
        "aUsage",
        "nneutral",
        "nphase",
        "on_off",
        "for_name",
        "dat_src",
        "gnrl_modby",
        "sernum",
        "commissionDate",
        "appr_modby",
        "iSchemeStatus",
        "outserv",
        "iZoneBus",
        "iAreaBus",
        "constr",
        "appr_status",
        "iNoOpt",
        "iRestore",
        "iSep",
        "iResDir",
        "iNeutInter",
        "logEnvCurve",
        "iNormOpenSwt",
        "iExclRA",
        "idetail",
        "rel_hasProt",
        "rel_hasRecl",
        "reclAttempts",
        "ctrl_type",
        "revFlowChk",
        "limitRevFlow",
        "shownValues",
        "Tb",
        "GPSlat",
        "GPSlon",
        "t_del_a",
        "t_del_b",
        "t_del_c",
        "t_del_n",
        "Tswitch",
        "prot_fail",
        "dep_protOver",
        "spon_prot_f",
        "spon_prot_t",
        "deltaFlow",
        "deltaFlowrel",
        "Tprot",
        "dpl1",
        "dpl2",
        "dpl3",
        "dpl4",
        "dpl5",
        "gnrl_modif",
        "appr_modif",
        "bus1",
        "bus2",
        "doc_id",
        "pOwner",
        "pOperator",
        "pRating",
        "pCBrating",
        "root_id",
        "cimRdfId",
        "desc",
    )
    element_type = 'ElmCoup'
    properties_list = [
        DgsProperty('ID', 'a:40', 'Unique identifier for DGS file', py_name='ID'),
        DgsProperty('loc_name', 'a', 'Name', py_name='loc_name'),
        DgsProperty('fold_id', 'p', 'In Folder', py_name='fold_id'),
        DgsProperty('typ_id', 'p', 'Type in TypSwitch', py_name='typ_id'),
        DgsProperty('chr_name', 'a', 'Characteristic Name', py_name='chr_name'),
        DgsProperty('aUsage', 'a', 'Switch Usage Code', py_name='aUsage'),
        DgsProperty('nneutral', 'i', 'Number of Neutral Conductors', py_name='nneutral'),
        DgsProperty('nphase', 'i', 'Number of Phases', py_name='nphase'),
        DgsProperty('on_off', 'i', 'Switch Position: Open:Closed', py_name='on_off'),
        DgsProperty('for_name', 'a:50', 'Foreign Key', py_name='for_name'),
        DgsExactOptionalProperty("dat_src", "a:6", "Stored ElmCoup field dat_src", py_name="dat_src", optional=True),
        DgsExactOptionalProperty("gnrl_modby", "a:80", "Stored ElmCoup field gnrl_modby", py_name="gnrl_modby", optional=True),
        DgsExactOptionalProperty("sernum", "a:40", "Stored ElmCoup field sernum", py_name="sernum", optional=True),
        DgsExactOptionalProperty("commissionDate", "a:21", "Stored ElmCoup field commissionDate", py_name="commissionDate", optional=True),
        DgsExactOptionalProperty("appr_modby", "a:80", "Stored ElmCoup field appr_modby", py_name="appr_modby", optional=True),
        DgsExactOptionalProperty("iSchemeStatus", "i", "Stored ElmCoup field iSchemeStatus", py_name="iSchemeStatus", optional=True),
        DgsExactOptionalProperty("outserv", "i", "Stored ElmCoup field outserv", py_name="outserv", optional=True),
        DgsExactOptionalProperty("iZoneBus", "i", "Stored ElmCoup field iZoneBus", py_name="iZoneBus", optional=True),
        DgsExactOptionalProperty("iAreaBus", "i", "Stored ElmCoup field iAreaBus", py_name="iAreaBus", optional=True),
        DgsExactOptionalProperty("constr", "i", "Stored ElmCoup field constr", py_name="constr", optional=True),
        DgsExactOptionalProperty("appr_status", "i", "Stored ElmCoup field appr_status", py_name="appr_status", optional=True),
        DgsExactOptionalProperty("iNoOpt", "i", "Stored ElmCoup field iNoOpt", py_name="iNoOpt", optional=True),
        DgsExactOptionalProperty("iRestore", "i", "Stored ElmCoup field iRestore", py_name="iRestore", optional=True),
        DgsExactOptionalProperty("iSep", "i", "Stored ElmCoup field iSep", py_name="iSep", optional=True),
        DgsExactOptionalProperty("iResDir", "i", "Stored ElmCoup field iResDir", py_name="iResDir", optional=True),
        DgsExactOptionalProperty("iNeutInter", "i", "Stored ElmCoup field iNeutInter", py_name="iNeutInter", optional=True),
        DgsExactOptionalProperty("logEnvCurve", "i", "Stored ElmCoup field logEnvCurve", py_name="logEnvCurve", optional=True),
        DgsExactOptionalProperty("iNormOpenSwt", "i", "Stored ElmCoup field iNormOpenSwt", py_name="iNormOpenSwt", optional=True),
        DgsExactOptionalProperty("iExclRA", "i", "Stored ElmCoup field iExclRA", py_name="iExclRA", optional=True),
        DgsExactOptionalProperty("idetail", "i", "Stored ElmCoup field idetail", py_name="idetail", optional=True),
        DgsExactOptionalProperty("rel_hasProt", "i", "Stored ElmCoup field rel_hasProt", py_name="rel_hasProt", optional=True),
        DgsExactOptionalProperty("rel_hasRecl", "i", "Stored ElmCoup field rel_hasRecl", py_name="rel_hasRecl", optional=True),
        DgsExactOptionalProperty("reclAttempts", "i", "Stored ElmCoup field reclAttempts", py_name="reclAttempts", optional=True),
        DgsExactOptionalProperty("ctrl_type", "i", "Stored ElmCoup field ctrl_type", py_name="ctrl_type", optional=True),
        DgsExactOptionalProperty("revFlowChk", "i", "Stored ElmCoup field revFlowChk", py_name="revFlowChk", optional=True),
        DgsExactOptionalProperty("limitRevFlow", "i", "Stored ElmCoup field limitRevFlow", py_name="limitRevFlow", optional=True),
        DgsExactOptionalProperty("shownValues", "i", "Stored ElmCoup field shownValues", py_name="shownValues", optional=True),
        DgsExactOptionalProperty("Tb", "r", "Stored ElmCoup field Tb", py_name="Tb", optional=True),
        DgsExactOptionalProperty("GPSlat", "r", "Stored ElmCoup field GPSlat", py_name="GPSlat", optional=True),
        DgsExactOptionalProperty("GPSlon", "r", "Stored ElmCoup field GPSlon", py_name="GPSlon", optional=True),
        DgsExactOptionalProperty("t_del_a", "r", "Stored ElmCoup field t_del_a", py_name="t_del_a", optional=True),
        DgsExactOptionalProperty("t_del_b", "r", "Stored ElmCoup field t_del_b", py_name="t_del_b", optional=True),
        DgsExactOptionalProperty("t_del_c", "r", "Stored ElmCoup field t_del_c", py_name="t_del_c", optional=True),
        DgsExactOptionalProperty("t_del_n", "r", "Stored ElmCoup field t_del_n", py_name="t_del_n", optional=True),
        DgsExactOptionalProperty("Tswitch", "r", "Stored ElmCoup field Tswitch", py_name="Tswitch", optional=True),
        DgsExactOptionalProperty("prot_fail", "r", "Stored ElmCoup field prot_fail", py_name="prot_fail", optional=True),
        DgsExactOptionalProperty("dep_protOver", "r", "Stored ElmCoup field dep_protOver", py_name="dep_protOver", optional=True),
        DgsExactOptionalProperty("spon_prot_f", "r", "Stored ElmCoup field spon_prot_f", py_name="spon_prot_f", optional=True),
        DgsExactOptionalProperty("spon_prot_t", "r", "Stored ElmCoup field spon_prot_t", py_name="spon_prot_t", optional=True),
        DgsExactOptionalProperty("deltaFlow", "r", "Stored ElmCoup field deltaFlow", py_name="deltaFlow", optional=True),
        DgsExactOptionalProperty("deltaFlowrel", "r", "Stored ElmCoup field deltaFlowrel", py_name="deltaFlowrel", optional=True),
        DgsExactOptionalProperty("Tprot", "r", "Stored ElmCoup field Tprot", py_name="Tprot", optional=True),
        DgsExactOptionalProperty("dpl1", "r", "Stored ElmCoup field dpl1", py_name="dpl1", optional=True),
        DgsExactOptionalProperty("dpl2", "r", "Stored ElmCoup field dpl2", py_name="dpl2", optional=True),
        DgsExactOptionalProperty("dpl3", "r", "Stored ElmCoup field dpl3", py_name="dpl3", optional=True),
        DgsExactOptionalProperty("dpl4", "r", "Stored ElmCoup field dpl4", py_name="dpl4", optional=True),
        DgsExactOptionalProperty("dpl5", "r", "Stored ElmCoup field dpl5", py_name="dpl5", optional=True),
        DgsExactOptionalProperty("gnrl_modif", "i", "Stored ElmCoup field gnrl_modif", py_name="gnrl_modif", optional=True),
        DgsExactOptionalProperty("appr_modif", "i", "Stored ElmCoup field appr_modif", py_name="appr_modif", optional=True),
        DgsProperty("bus1", "p", "Stored ElmCoup reference bus1", py_name="bus1", optional=True),
        DgsProperty("bus2", "p", "Stored ElmCoup reference bus2", py_name="bus2", optional=True),
        DgsProperty("doc_id", "p", "Stored ElmCoup reference doc_id", py_name="doc_id", optional=True),
        DgsProperty("pOwner", "p", "Stored ElmCoup reference pOwner", py_name="pOwner", optional=True),
        DgsProperty("pOperator", "p", "Stored ElmCoup reference pOperator", py_name="pOperator", optional=True),
        DgsProperty("pRating", "p", "Stored ElmCoup reference pRating", py_name="pRating", optional=True),
        DgsProperty("pCBrating", "p", "Stored ElmCoup reference pCBrating", py_name="pCBrating", optional=True),
        DgsProperty("root_id", "p", "Stored ElmCoup reference root_id", py_name="root_id", optional=True),
        DgsExactOptionalProperty("cimRdfId", "a:2048", "Stored ElmCoup CIM identifier", py_name="cimRdfId", optional=True),
        DgsExactOptionalProperty("desc", "a:2048", "Stored ElmCoup description", py_name="desc", optional=True),
    ]

    def __init__(self) -> None:
        self.ID: str = ""
        self.loc_name: str = ""
        self.fold_id: str = ""
        self.typ_id: str = ""
        self.chr_name: str = ""
        self.aUsage: str = ""
        self.nneutral: int = 0
        self.nphase: int = 3
        self.on_off: int = 0
        self.for_name: str = ""
        self.dat_src: str | None = None
        self.gnrl_modby: str | None = None
        self.sernum: str | None = None
        self.commissionDate: str | None = None
        self.appr_modby: str | None = None
        self.iSchemeStatus: int | None = None
        self.outserv: int | None = None
        self.iZoneBus: int | None = None
        self.iAreaBus: int | None = None
        self.constr: int | None = None
        self.appr_status: int | None = None
        self.iNoOpt: int | None = None
        self.iRestore: int | None = None
        self.iSep: int | None = None
        self.iResDir: int | None = None
        self.iNeutInter: int | None = None
        self.logEnvCurve: int | None = None
        self.iNormOpenSwt: int | None = None
        self.iExclRA: int | None = None
        self.idetail: int | None = None
        self.rel_hasProt: int | None = None
        self.rel_hasRecl: int | None = None
        self.reclAttempts: int | None = None
        self.ctrl_type: int | None = None
        self.revFlowChk: int | None = None
        self.limitRevFlow: int | None = None
        self.shownValues: int | None = None
        self.Tb: float | None = None
        self.GPSlat: float | None = None
        self.GPSlon: float | None = None
        self.t_del_a: float | None = None
        self.t_del_b: float | None = None
        self.t_del_c: float | None = None
        self.t_del_n: float | None = None
        self.Tswitch: float | None = None
        self.prot_fail: float | None = None
        self.dep_protOver: float | None = None
        self.spon_prot_f: float | None = None
        self.spon_prot_t: float | None = None
        self.deltaFlow: float | None = None
        self.deltaFlowrel: float | None = None
        self.Tprot: float | None = None
        self.dpl1: float | None = None
        self.dpl2: float | None = None
        self.dpl3: float | None = None
        self.dpl4: float | None = None
        self.dpl5: float | None = None
        self.gnrl_modif: int | None = None
        self.appr_modif: int | None = None
        self.bus1: str | None = None
        self.bus2: str | None = None
        self.doc_id: str | None = None
        self.pOwner: str | None = None
        self.pOperator: str | None = None
        self.pRating: str | None = None
        self.pCBrating: str | None = None
        self.root_id: str | None = None
        self.cimRdfId: str | None = None
        self.desc: str | None = None

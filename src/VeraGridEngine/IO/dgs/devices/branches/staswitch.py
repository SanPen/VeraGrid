# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsexactoptionalproperty import DgsExactOptionalProperty
from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty



from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement



class StaSwitch(DGSElement):
    __slots__ = (
        "ID",
        "loc_name",
        "fold_id",
        "on_off",
        "typ_id",
        "iUse",
        "for_name",
        "aUsage",
        "chr_name",
        "dat_src",
        "gnrl_modby",
        "iSchemeStatus",
        "Con1",
        "Con2",
        "idetail",
        "iNeutInter",
        "iExclRA",
        "logEnvCurve",
        "iNoOpt",
        "iRestore",
        "iSep",
        "iResDir",
        "iEarth",
        "rel_hasProt",
        "rel_hasRecl",
        "reclAttempts",
        "ctrl_type",
        "revFlowChk",
        "limitRevFlow",
        "shownValues",
        "iNormOpenSwt",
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
        "gnrl_modif",
        "desc",
        "root_id",
    )
    element_type = 'StaSwitch'
    properties_list = [
        DgsProperty('ID', 'a:40', 'Unique identifier for DGS file', py_name='ID'),
        DgsProperty('loc_name', 'a:40', 'Name', py_name='loc_name'),
        DgsProperty('fold_id', 'p', 'In Folder', py_name='fold_id'),
        DgsProperty('on_off', 'i', 'Switch Position: Open:Closed', py_name='on_off'),
        DgsProperty('typ_id', 'p', 'Type in TypSwitch', py_name='typ_id'),
        DgsProperty('iUse', 'i', 'Switch Use Code', py_name='iUse'),
        DgsProperty('for_name', 'a:50', 'Foreign Key', py_name='for_name'),
        DgsProperty('aUsage', 'a', 'Switch Usage String', py_name='aUsage'),
        DgsExactOptionalProperty("chr_name", "a:40", "Stored StaSwitch field chr_name", py_name="chr_name", optional=True),
        DgsExactOptionalProperty("dat_src", "a:6", "Stored StaSwitch field dat_src", py_name="dat_src", optional=True),
        DgsExactOptionalProperty("gnrl_modby", "a:80", "Stored StaSwitch field gnrl_modby", py_name="gnrl_modby", optional=True),
        DgsExactOptionalProperty("iSchemeStatus", "i", "Stored StaSwitch field iSchemeStatus", py_name="iSchemeStatus", optional=True),
        DgsExactOptionalProperty("Con1", "i", "Stored StaSwitch field Con1", py_name="Con1", optional=True),
        DgsExactOptionalProperty("Con2", "i", "Stored StaSwitch field Con2", py_name="Con2", optional=True),
        DgsExactOptionalProperty("idetail", "i", "Stored StaSwitch field idetail", py_name="idetail", optional=True),
        DgsExactOptionalProperty("iNeutInter", "i", "Stored StaSwitch field iNeutInter", py_name="iNeutInter", optional=True),
        DgsExactOptionalProperty("iExclRA", "i", "Stored StaSwitch field iExclRA", py_name="iExclRA", optional=True),
        DgsExactOptionalProperty("logEnvCurve", "i", "Stored StaSwitch field logEnvCurve", py_name="logEnvCurve", optional=True),
        DgsExactOptionalProperty("iNoOpt", "i", "Stored StaSwitch field iNoOpt", py_name="iNoOpt", optional=True),
        DgsExactOptionalProperty("iRestore", "i", "Stored StaSwitch field iRestore", py_name="iRestore", optional=True),
        DgsExactOptionalProperty("iSep", "i", "Stored StaSwitch field iSep", py_name="iSep", optional=True),
        DgsExactOptionalProperty("iResDir", "i", "Stored StaSwitch field iResDir", py_name="iResDir", optional=True),
        DgsExactOptionalProperty("iEarth", "i", "Stored StaSwitch field iEarth", py_name="iEarth", optional=True),
        DgsExactOptionalProperty("rel_hasProt", "i", "Stored StaSwitch field rel_hasProt", py_name="rel_hasProt", optional=True),
        DgsExactOptionalProperty("rel_hasRecl", "i", "Stored StaSwitch field rel_hasRecl", py_name="rel_hasRecl", optional=True),
        DgsExactOptionalProperty("reclAttempts", "i", "Stored StaSwitch field reclAttempts", py_name="reclAttempts", optional=True),
        DgsExactOptionalProperty("ctrl_type", "i", "Stored StaSwitch field ctrl_type", py_name="ctrl_type", optional=True),
        DgsExactOptionalProperty("revFlowChk", "i", "Stored StaSwitch field revFlowChk", py_name="revFlowChk", optional=True),
        DgsExactOptionalProperty("limitRevFlow", "i", "Stored StaSwitch field limitRevFlow", py_name="limitRevFlow", optional=True),
        DgsExactOptionalProperty("shownValues", "i", "Stored StaSwitch field shownValues", py_name="shownValues", optional=True),
        DgsExactOptionalProperty("iNormOpenSwt", "i", "Stored StaSwitch field iNormOpenSwt", py_name="iNormOpenSwt", optional=True),
        DgsExactOptionalProperty("t_del_a", "r", "Stored StaSwitch field t_del_a", py_name="t_del_a", optional=True),
        DgsExactOptionalProperty("t_del_b", "r", "Stored StaSwitch field t_del_b", py_name="t_del_b", optional=True),
        DgsExactOptionalProperty("t_del_c", "r", "Stored StaSwitch field t_del_c", py_name="t_del_c", optional=True),
        DgsExactOptionalProperty("t_del_n", "r", "Stored StaSwitch field t_del_n", py_name="t_del_n", optional=True),
        DgsExactOptionalProperty("Tswitch", "r", "Stored StaSwitch field Tswitch", py_name="Tswitch", optional=True),
        DgsExactOptionalProperty("prot_fail", "r", "Stored StaSwitch field prot_fail", py_name="prot_fail", optional=True),
        DgsExactOptionalProperty("dep_protOver", "r", "Stored StaSwitch field dep_protOver", py_name="dep_protOver", optional=True),
        DgsExactOptionalProperty("spon_prot_f", "r", "Stored StaSwitch field spon_prot_f", py_name="spon_prot_f", optional=True),
        DgsExactOptionalProperty("spon_prot_t", "r", "Stored StaSwitch field spon_prot_t", py_name="spon_prot_t", optional=True),
        DgsExactOptionalProperty("deltaFlow", "r", "Stored StaSwitch field deltaFlow", py_name="deltaFlow", optional=True),
        DgsExactOptionalProperty("deltaFlowrel", "r", "Stored StaSwitch field deltaFlowrel", py_name="deltaFlowrel", optional=True),
        DgsExactOptionalProperty("Tprot", "r", "Stored StaSwitch field Tprot", py_name="Tprot", optional=True),
        DgsExactOptionalProperty("gnrl_modif", "i", "Stored StaSwitch field gnrl_modif", py_name="gnrl_modif", optional=True),
        DgsExactOptionalProperty("desc", "a:2048", "Stored StaSwitch desc", py_name="desc", optional=True),
        DgsProperty("root_id", "p", "Stored StaSwitch reference root_id", py_name="root_id", optional=True),
    ]

    def __init__(self) -> None:
        self.ID: str = ""
        self.loc_name: str = ""
        self.fold_id: str = ""
        self.on_off: int = 0
        self.typ_id: str = ""
        self.iUse: int = 0
        self.for_name: str = ""
        self.aUsage: str = ""
        self.chr_name: str | None = None
        self.dat_src: str | None = None
        self.gnrl_modby: str | None = None
        self.iSchemeStatus: int | None = None
        self.Con1: int | None = None
        self.Con2: int | None = None
        self.idetail: int | None = None
        self.iNeutInter: int | None = None
        self.iExclRA: int | None = None
        self.logEnvCurve: int | None = None
        self.iNoOpt: int | None = None
        self.iRestore: int | None = None
        self.iSep: int | None = None
        self.iResDir: int | None = None
        self.iEarth: int | None = None
        self.rel_hasProt: int | None = None
        self.rel_hasRecl: int | None = None
        self.reclAttempts: int | None = None
        self.ctrl_type: int | None = None
        self.revFlowChk: int | None = None
        self.limitRevFlow: int | None = None
        self.shownValues: int | None = None
        self.iNormOpenSwt: int | None = None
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
        self.gnrl_modif: int | None = None
        self.desc: str | None = None
        self.root_id: str | None = None

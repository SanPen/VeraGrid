# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsexactoptionalproperty import DgsExactOptionalProperty
from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty



from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement



class RelFuse(DGSElement):
    __slots__ = (
        "ID",
        "loc_name",
        "fold_id",
        "typ_id",
        "chr_name",
        "aUsage",
        "nphase",
        "on_off",
        "outserv",
        "for_name",
        "dat_src",
        "gnrl_modby",
        "appr_modby",
        "iSchemeStatus",
        "appr_status",
        "iZoneBus",
        "iAreaBus",
        "calcuse",
        "iphauto",
        "dev_no",
        "nneutral",
        "iNeutInter",
        "it2p1",
        "it2p2",
        "iNoOpt",
        "iResDir",
        "ctrl_type",
        "isReplace",
        "replaceTime",
        "iNormOpenSwt",
        "cat_curr",
        "shcCurLim",
        "rmsCurLim",
        "Tb",
        "GPSlat",
        "GPSlon",
        "Tswitch",
        "prot_fail",
        "shcMinRtoX",
        "shcMaxRtoX",
        "rmsRtoX",
        "gnrl_modif",
        "appr_modif",
        "root_id",
        "bus1",
        "bus2",
    )
    element_type = 'RelFuse'
    properties_list = [
        DgsProperty('ID', 'a:40', 'DGS field ID (a:40)', py_name='ID'),
        DgsProperty('loc_name', 'a', 'DGS field loc_name (a)', py_name='loc_name'),
        DgsProperty('fold_id', 'p', 'DGS field fold_id (p)', py_name='fold_id'),
        DgsProperty('typ_id', 'p', 'DGS field typ_id (p)', py_name='typ_id'),
        DgsProperty('chr_name', 'a', 'DGS field chr_name (a)', py_name='chr_name'),
        DgsProperty('aUsage', 'a', 'DGS field aUsage (a)', py_name='aUsage'),
        DgsProperty('nphase', 'i', 'DGS field nphase (i)', py_name='nphase'),
        DgsProperty('on_off', 'i', 'DGS field on_off (i)', py_name='on_off'),
        DgsProperty('outserv', 'i', 'DGS field outserv (i)', py_name='outserv'),
        DgsExactOptionalProperty("for_name", "a:100", "Stored RelFuse field for_name", py_name="for_name", optional=True),
        DgsExactOptionalProperty("dat_src", "a:6", "Stored RelFuse field dat_src", py_name="dat_src", optional=True),
        DgsExactOptionalProperty("gnrl_modby", "a:80", "Stored RelFuse field gnrl_modby", py_name="gnrl_modby", optional=True),
        DgsExactOptionalProperty("appr_modby", "a:80", "Stored RelFuse field appr_modby", py_name="appr_modby", optional=True),
        DgsExactOptionalProperty("iSchemeStatus", "i", "Stored RelFuse field iSchemeStatus", py_name="iSchemeStatus", optional=True),
        DgsExactOptionalProperty("appr_status", "i", "Stored RelFuse field appr_status", py_name="appr_status", optional=True),
        DgsExactOptionalProperty("iZoneBus", "i", "Stored RelFuse field iZoneBus", py_name="iZoneBus", optional=True),
        DgsExactOptionalProperty("iAreaBus", "i", "Stored RelFuse field iAreaBus", py_name="iAreaBus", optional=True),
        DgsExactOptionalProperty("calcuse", "i", "Stored RelFuse field calcuse", py_name="calcuse", optional=True),
        DgsExactOptionalProperty("iphauto", "i", "Stored RelFuse field iphauto", py_name="iphauto", optional=True),
        DgsExactOptionalProperty("dev_no", "i", "Stored RelFuse field dev_no", py_name="dev_no", optional=True),
        DgsExactOptionalProperty("nneutral", "i", "Stored RelFuse field nneutral", py_name="nneutral", optional=True),
        DgsExactOptionalProperty("iNeutInter", "i", "Stored RelFuse field iNeutInter", py_name="iNeutInter", optional=True),
        DgsExactOptionalProperty("it2p1", "i", "Stored RelFuse field it2p1", py_name="it2p1", optional=True),
        DgsExactOptionalProperty("it2p2", "i", "Stored RelFuse field it2p2", py_name="it2p2", optional=True),
        DgsExactOptionalProperty("iNoOpt", "i", "Stored RelFuse field iNoOpt", py_name="iNoOpt", optional=True),
        DgsExactOptionalProperty("iResDir", "i", "Stored RelFuse field iResDir", py_name="iResDir", optional=True),
        DgsExactOptionalProperty("ctrl_type", "i", "Stored RelFuse field ctrl_type", py_name="ctrl_type", optional=True),
        DgsExactOptionalProperty("isReplace", "i", "Stored RelFuse field isReplace", py_name="isReplace", optional=True),
        DgsExactOptionalProperty("replaceTime", "i", "Stored RelFuse field replaceTime", py_name="replaceTime", optional=True),
        DgsExactOptionalProperty("iNormOpenSwt", "i", "Stored RelFuse field iNormOpenSwt", py_name="iNormOpenSwt", optional=True),
        DgsExactOptionalProperty("cat_curr", "i", "Stored RelFuse field cat_curr", py_name="cat_curr", optional=True),
        DgsExactOptionalProperty("shcCurLim", "i", "Stored RelFuse field shcCurLim", py_name="shcCurLim", optional=True),
        DgsExactOptionalProperty("rmsCurLim", "i", "Stored RelFuse field rmsCurLim", py_name="rmsCurLim", optional=True),
        DgsExactOptionalProperty("Tb", "r", "Stored RelFuse field Tb", py_name="Tb", optional=True),
        DgsExactOptionalProperty("GPSlat", "r", "Stored RelFuse field GPSlat", py_name="GPSlat", optional=True),
        DgsExactOptionalProperty("GPSlon", "r", "Stored RelFuse field GPSlon", py_name="GPSlon", optional=True),
        DgsExactOptionalProperty("Tswitch", "r", "Stored RelFuse field Tswitch", py_name="Tswitch", optional=True),
        DgsExactOptionalProperty("prot_fail", "r", "Stored RelFuse field prot_fail", py_name="prot_fail", optional=True),
        DgsExactOptionalProperty("shcMinRtoX", "r", "Stored RelFuse field shcMinRtoX", py_name="shcMinRtoX", optional=True),
        DgsExactOptionalProperty("shcMaxRtoX", "r", "Stored RelFuse field shcMaxRtoX", py_name="shcMaxRtoX", optional=True),
        DgsExactOptionalProperty("rmsRtoX", "r", "Stored RelFuse field rmsRtoX", py_name="rmsRtoX", optional=True),
        DgsExactOptionalProperty("gnrl_modif", "i", "Stored RelFuse field gnrl_modif", py_name="gnrl_modif", optional=True),
        DgsExactOptionalProperty("appr_modif", "i", "Stored RelFuse field appr_modif", py_name="appr_modif", optional=True),
        DgsProperty("root_id", "p", "Stored RelFuse reference root_id", py_name="root_id", optional=True),
        DgsProperty("bus1", "p", "Stored RelFuse reference bus1", py_name="bus1", optional=True),
        DgsProperty("bus2", "p", "Stored RelFuse reference bus2", py_name="bus2", optional=True),
    ]

    def __init__(self) -> None:
        self.ID: str = ""
        self.loc_name: str = ""
        self.fold_id: str = ""
        self.typ_id: str = ""
        self.chr_name: str = ""
        self.aUsage: str = ""
        self.nphase: int = 3
        self.on_off: int = 0
        self.outserv: int = 0
        self.for_name: str | None = None
        self.dat_src: str | None = None
        self.gnrl_modby: str | None = None
        self.appr_modby: str | None = None
        self.iSchemeStatus: int | None = None
        self.appr_status: int | None = None
        self.iZoneBus: int | None = None
        self.iAreaBus: int | None = None
        self.calcuse: int | None = None
        self.iphauto: int | None = None
        self.dev_no: int | None = None
        self.nneutral: int | None = None
        self.iNeutInter: int | None = None
        self.it2p1: int | None = None
        self.it2p2: int | None = None
        self.iNoOpt: int | None = None
        self.iResDir: int | None = None
        self.ctrl_type: int | None = None
        self.isReplace: int | None = None
        self.replaceTime: int | None = None
        self.iNormOpenSwt: int | None = None
        self.cat_curr: int | None = None
        self.shcCurLim: int | None = None
        self.rmsCurLim: int | None = None
        self.Tb: float | None = None
        self.GPSlat: float | None = None
        self.GPSlon: float | None = None
        self.Tswitch: float | None = None
        self.prot_fail: float | None = None
        self.shcMinRtoX: float | None = None
        self.shcMaxRtoX: float | None = None
        self.rmsRtoX: float | None = None
        self.gnrl_modif: int | None = None
        self.appr_modif: int | None = None
        self.root_id: str | None = None
        self.bus1: str | None = None
        self.bus2: str | None = None

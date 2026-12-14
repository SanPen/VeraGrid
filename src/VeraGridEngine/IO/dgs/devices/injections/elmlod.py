# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsexactoptionalproperty import DgsExactOptionalProperty
from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty



from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement



class ElmLod(DGSElement):
    __slots__ = (
        "ID",
        "loc_name",
        "fold_id",
        "typ_id",
        "chr_name",
        "plini",
        "plinir",
        "plinis",
        "plinit",
        "qlini",
        "qlinir",
        "qlinis",
        "qlinit",
        "scale0",
        "outserv",
        "i_sym",
        "for_name",
        "mode_inp",
        "slini",
        "coslini",
        "pf_recap",
        "i_scale",
        "classif",
        "phtech",
        "dat_src",
        "gnrl_modby",
        "sernum",
        "commissionDate",
        "appr_modby",
        "iSchemeStatus",
        "iv_mode",
        "constr",
        "appr_status",
        "icurref",
        "OptCost",
        "NrCust",
        "i_prty",
        "shed",
        "i_pini",
        "i_qini",
        "i_scaleini",
        "i_rem",
        "iShedding",
        "isCtrlLdShed",
        "ctrlUsage",
        "iecfltcont",
        "iecShcModel",
        "iLoadTrf",
        "iopt_type",
        "i_normPQext",
        "LTC",
        "iAstabint",
        "u0qvref",
        "Q0qvref",
        "pcontract",
        "u0",
        "fSCDF",
        "trans",
        "shedcost",
        "shedmax",
        "shedmin",
        "Skss",
        "Sks",
        "rtox",
        "Skssfix",
        "Sksfix",
        "Skssfixmin",
        "Sksfixmin",
        "rtoxmin",
        "Strat",
        "r0",
        "x0",
        "xt",
        "Bc_hv",
        "Bc_lv",
        "Vmin",
        "Vmax",
        "Bss",
        "Rfdr",
        "Xfdr",
        "Fb",
        "Fma",
        "Fmb",
        "Fmc",
        "Fmd",
        "Fel",
        "GPSlat",
        "GPSlon",
        "curativeLim",
        "curativeCosts",
        "dudropLVfeed",
        "duriseLVfeed",
        "dpl1",
        "dpl2",
        "dpl3",
        "dpl4",
        "dpl5",
        "gnrl_modif",
        "appr_modif",
        "bus1",
        "pQPcurve",
        "pQVcurve",
        "doc_id",
        "pOwner",
        "pOperator",
        "phmc",
        "pSCDF",
        "pTrans",
        "p_cub",
        "root_id",
        "desc",
        "cimRdfId",
    )
    element_type = 'ElmLod'
    properties_list = [
        DgsProperty('ID', 'a:40', 'DGS field ID (a:40)', py_name='ID'),
        DgsProperty('loc_name', 'a:40', 'DGS field loc_name (a:40)', py_name='loc_name'),
        DgsProperty('fold_id', 'p', 'DGS field fold_id (p)', py_name='fold_id'),
        DgsProperty('typ_id', 'p', 'DGS field typ_id (p)', py_name='typ_id'),
        DgsProperty('chr_name', 'a:20', 'DGS field chr_name (a:20)', py_name='chr_name'),
        DgsProperty('plini', 'r', 'DGS field plini (r)', py_name='plini'),
        DgsProperty('plinir', 'r', 'DGS field plinir (r)', py_name='plinir'),
        DgsProperty('plinis', 'r', 'DGS field plinis (r)', py_name='plinis'),
        DgsProperty('plinit', 'r', 'DGS field plinit (r)', py_name='plinit'),
        DgsProperty('qlini', 'r', 'DGS field qlini (r)', py_name='qlini'),
        DgsProperty('qlinir', 'r', 'DGS field qlinir (r)', py_name='qlinir'),
        DgsProperty('qlinis', 'r', 'DGS field qlinis (r)', py_name='qlinis'),
        DgsProperty('qlinit', 'r', 'DGS field qlinit (r)', py_name='qlinit'),
        DgsProperty('scale0', 'r', 'DGS field scale0 (r)', py_name='scale0'),
        DgsProperty('outserv', 'i', 'DGS field outserv (i)', py_name='outserv'),
        DgsProperty('i_sym', 'i', 'DGS field i_sym (i)', py_name='i_sym'),
        DgsProperty('for_name', 'a:50', 'DGS field for_name (a:50)', py_name='for_name'),
        DgsProperty('mode_inp', 'a:3', 'DGS field mode_inp (a:3)', py_name='mode_inp'),
        DgsProperty('slini', 'r', 'DGS field slini (r)', py_name='slini'),
        DgsProperty('coslini', 'r', 'DGS field coslini (r)', py_name='coslini'),
        DgsProperty('pf_recap', 'i', 'DGS field pf_recap (i)', py_name='pf_recap'),
        DgsProperty('i_scale', 'i', 'DGS field i_scale (i)', py_name='i_scale'),
        DgsProperty('classif', 'a:20', 'DGS field classif (a:20)', py_name='classif'),
        DgsProperty('phtech', 'a', 'Phase and connection technology', py_name='phtech'),
        DgsExactOptionalProperty("dat_src", "a:6", "Stored ElmLod field dat_src", py_name="dat_src", optional=True),
        DgsExactOptionalProperty("gnrl_modby", "a:80", "Stored ElmLod field gnrl_modby", py_name="gnrl_modby", optional=True),
        DgsExactOptionalProperty("sernum", "a:40", "Stored ElmLod field sernum", py_name="sernum", optional=True),
        DgsExactOptionalProperty("commissionDate", "a:21", "Stored ElmLod field commissionDate", py_name="commissionDate", optional=True),
        DgsExactOptionalProperty("appr_modby", "a:80", "Stored ElmLod field appr_modby", py_name="appr_modby", optional=True),
        DgsExactOptionalProperty("iSchemeStatus", "i", "Stored ElmLod field iSchemeStatus", py_name="iSchemeStatus", optional=True),
        DgsExactOptionalProperty("iv_mode", "i", "Stored ElmLod field iv_mode", py_name="iv_mode", optional=True),
        DgsExactOptionalProperty("constr", "i", "Stored ElmLod field constr", py_name="constr", optional=True),
        DgsExactOptionalProperty("appr_status", "i", "Stored ElmLod field appr_status", py_name="appr_status", optional=True),
        DgsExactOptionalProperty("icurref", "i", "Stored ElmLod field icurref", py_name="icurref", optional=True),
        DgsExactOptionalProperty("OptCost", "i", "Stored ElmLod field OptCost", py_name="OptCost", optional=True),
        DgsExactOptionalProperty("NrCust", "i", "Stored ElmLod field NrCust", py_name="NrCust", optional=True),
        DgsExactOptionalProperty("i_prty", "i", "Stored ElmLod field i_prty", py_name="i_prty", optional=True),
        DgsExactOptionalProperty("shed", "i", "Stored ElmLod field shed", py_name="shed", optional=True),
        DgsExactOptionalProperty("i_pini", "i", "Stored ElmLod field i_pini", py_name="i_pini", optional=True),
        DgsExactOptionalProperty("i_qini", "i", "Stored ElmLod field i_qini", py_name="i_qini", optional=True),
        DgsExactOptionalProperty("i_scaleini", "i", "Stored ElmLod field i_scaleini", py_name="i_scaleini", optional=True),
        DgsExactOptionalProperty("i_rem", "i", "Stored ElmLod field i_rem", py_name="i_rem", optional=True),
        DgsExactOptionalProperty("iShedding", "i", "Stored ElmLod field iShedding", py_name="iShedding", optional=True),
        DgsExactOptionalProperty("isCtrlLdShed", "i", "Stored ElmLod field isCtrlLdShed", py_name="isCtrlLdShed", optional=True),
        DgsExactOptionalProperty("ctrlUsage", "i", "Stored ElmLod field ctrlUsage", py_name="ctrlUsage", optional=True),
        DgsExactOptionalProperty("iecfltcont", "i", "Stored ElmLod field iecfltcont", py_name="iecfltcont", optional=True),
        DgsExactOptionalProperty("iecShcModel", "i", "Stored ElmLod field iecShcModel", py_name="iecShcModel", optional=True),
        DgsExactOptionalProperty("iLoadTrf", "i", "Stored ElmLod field iLoadTrf", py_name="iLoadTrf", optional=True),
        DgsExactOptionalProperty("iopt_type", "i", "Stored ElmLod field iopt_type", py_name="iopt_type", optional=True),
        DgsExactOptionalProperty("i_normPQext", "i", "Stored ElmLod field i_normPQext", py_name="i_normPQext", optional=True),
        DgsExactOptionalProperty("LTC", "i", "Stored ElmLod field LTC", py_name="LTC", optional=True),
        DgsExactOptionalProperty("iAstabint", "i", "Stored ElmLod field iAstabint", py_name="iAstabint", optional=True),
        DgsExactOptionalProperty("u0qvref", "r", "Stored ElmLod field u0qvref", py_name="u0qvref", optional=True),
        DgsExactOptionalProperty("Q0qvref", "r", "Stored ElmLod field Q0qvref", py_name="Q0qvref", optional=True),
        DgsExactOptionalProperty("pcontract", "r", "Stored ElmLod field pcontract", py_name="pcontract", optional=True),
        DgsExactOptionalProperty("u0", "r", "Stored ElmLod field u0", py_name="u0", optional=True),
        DgsExactOptionalProperty("fSCDF", "r", "Stored ElmLod field fSCDF", py_name="fSCDF", optional=True),
        DgsExactOptionalProperty("trans", "r", "Stored ElmLod field trans", py_name="trans", optional=True),
        DgsExactOptionalProperty("shedcost", "r", "Stored ElmLod field shedcost", py_name="shedcost", optional=True),
        DgsExactOptionalProperty("shedmax", "r", "Stored ElmLod field shedmax", py_name="shedmax", optional=True),
        DgsExactOptionalProperty("shedmin", "r", "Stored ElmLod field shedmin", py_name="shedmin", optional=True),
        DgsExactOptionalProperty("Skss", "r", "Stored ElmLod field Skss", py_name="Skss", optional=True),
        DgsExactOptionalProperty("Sks", "r", "Stored ElmLod field Sks", py_name="Sks", optional=True),
        DgsExactOptionalProperty("rtox", "r", "Stored ElmLod field rtox", py_name="rtox", optional=True),
        DgsExactOptionalProperty("Skssfix", "r", "Stored ElmLod field Skssfix", py_name="Skssfix", optional=True),
        DgsExactOptionalProperty("Sksfix", "r", "Stored ElmLod field Sksfix", py_name="Sksfix", optional=True),
        DgsExactOptionalProperty("Skssfixmin", "r", "Stored ElmLod field Skssfixmin", py_name="Skssfixmin", optional=True),
        DgsExactOptionalProperty("Sksfixmin", "r", "Stored ElmLod field Sksfixmin", py_name="Sksfixmin", optional=True),
        DgsExactOptionalProperty("rtoxmin", "r", "Stored ElmLod field rtoxmin", py_name="rtoxmin", optional=True),
        DgsExactOptionalProperty("Strat", "r", "Stored ElmLod field Strat", py_name="Strat", optional=True),
        DgsExactOptionalProperty("r0", "r", "Stored ElmLod field r0", py_name="r0", optional=True),
        DgsExactOptionalProperty("x0", "r", "Stored ElmLod field x0", py_name="x0", optional=True),
        DgsExactOptionalProperty("xt", "r", "Stored ElmLod field xt", py_name="xt", optional=True),
        DgsExactOptionalProperty("Bc_hv", "r", "Stored ElmLod field Bc_hv", py_name="Bc_hv", optional=True),
        DgsExactOptionalProperty("Bc_lv", "r", "Stored ElmLod field Bc_lv", py_name="Bc_lv", optional=True),
        DgsExactOptionalProperty("Vmin", "r", "Stored ElmLod field Vmin", py_name="Vmin", optional=True),
        DgsExactOptionalProperty("Vmax", "r", "Stored ElmLod field Vmax", py_name="Vmax", optional=True),
        DgsExactOptionalProperty("Bss", "r", "Stored ElmLod field Bss", py_name="Bss", optional=True),
        DgsExactOptionalProperty("Rfdr", "r", "Stored ElmLod field Rfdr", py_name="Rfdr", optional=True),
        DgsExactOptionalProperty("Xfdr", "r", "Stored ElmLod field Xfdr", py_name="Xfdr", optional=True),
        DgsExactOptionalProperty("Fb", "r", "Stored ElmLod field Fb", py_name="Fb", optional=True),
        DgsExactOptionalProperty("Fma", "r", "Stored ElmLod field Fma", py_name="Fma", optional=True),
        DgsExactOptionalProperty("Fmb", "r", "Stored ElmLod field Fmb", py_name="Fmb", optional=True),
        DgsExactOptionalProperty("Fmc", "r", "Stored ElmLod field Fmc", py_name="Fmc", optional=True),
        DgsExactOptionalProperty("Fmd", "r", "Stored ElmLod field Fmd", py_name="Fmd", optional=True),
        DgsExactOptionalProperty("Fel", "r", "Stored ElmLod field Fel", py_name="Fel", optional=True),
        DgsExactOptionalProperty("GPSlat", "r", "Stored ElmLod field GPSlat", py_name="GPSlat", optional=True),
        DgsExactOptionalProperty("GPSlon", "r", "Stored ElmLod field GPSlon", py_name="GPSlon", optional=True),
        DgsExactOptionalProperty("curativeLim", "r", "Stored ElmLod field curativeLim", py_name="curativeLim", optional=True),
        DgsExactOptionalProperty("curativeCosts", "r", "Stored ElmLod field curativeCosts", py_name="curativeCosts", optional=True),
        DgsExactOptionalProperty("dudropLVfeed", "r", "Stored ElmLod field dudropLVfeed", py_name="dudropLVfeed", optional=True),
        DgsExactOptionalProperty("duriseLVfeed", "r", "Stored ElmLod field duriseLVfeed", py_name="duriseLVfeed", optional=True),
        DgsExactOptionalProperty("dpl1", "r", "Stored ElmLod field dpl1", py_name="dpl1", optional=True),
        DgsExactOptionalProperty("dpl2", "r", "Stored ElmLod field dpl2", py_name="dpl2", optional=True),
        DgsExactOptionalProperty("dpl3", "r", "Stored ElmLod field dpl3", py_name="dpl3", optional=True),
        DgsExactOptionalProperty("dpl4", "r", "Stored ElmLod field dpl4", py_name="dpl4", optional=True),
        DgsExactOptionalProperty("dpl5", "r", "Stored ElmLod field dpl5", py_name="dpl5", optional=True),
        DgsExactOptionalProperty("gnrl_modif", "i", "Stored ElmLod field gnrl_modif", py_name="gnrl_modif", optional=True),
        DgsExactOptionalProperty("appr_modif", "i", "Stored ElmLod field appr_modif", py_name="appr_modif", optional=True),
        DgsProperty("bus1", "p", "Stored ElmLod reference bus1", py_name="bus1", optional=True),
        DgsProperty("pQPcurve", "p", "Stored ElmLod reference pQPcurve", py_name="pQPcurve", optional=True),
        DgsProperty("pQVcurve", "p", "Stored ElmLod reference pQVcurve", py_name="pQVcurve", optional=True),
        DgsProperty("doc_id", "p", "Stored ElmLod reference doc_id", py_name="doc_id", optional=True),
        DgsProperty("pOwner", "p", "Stored ElmLod reference pOwner", py_name="pOwner", optional=True),
        DgsProperty("pOperator", "p", "Stored ElmLod reference pOperator", py_name="pOperator", optional=True),
        DgsProperty("phmc", "p", "Stored ElmLod reference phmc", py_name="phmc", optional=True),
        DgsProperty("pSCDF", "p", "Stored ElmLod reference pSCDF", py_name="pSCDF", optional=True),
        DgsProperty("pTrans", "p", "Stored ElmLod reference pTrans", py_name="pTrans", optional=True),
        DgsProperty("p_cub", "p", "Stored ElmLod reference p_cub", py_name="p_cub", optional=True),
        DgsProperty("root_id", "p", "Stored ElmLod reference root_id", py_name="root_id", optional=True),
        DgsExactOptionalProperty("desc", "a:2048", "Stored ElmLod desc", py_name="desc", optional=True),
        DgsExactOptionalProperty("cimRdfId", "a:2048", "Stored ElmLod cimRdfId", py_name="cimRdfId", optional=True),
    ]

    def __init__(self) -> None:
        self.ID: str = ""
        self.loc_name: str = ""
        self.fold_id: str = ""
        self.typ_id: str = ""
        self.chr_name: str = ""
        self.plini: float = 0.0
        self.plinir: float = 0.0
        self.plinis: float = 0.0
        self.plinit: float = 0.0
        self.qlini: float = 0.0
        self.qlinir: float = 0.0
        self.qlinis: float = 0.0
        self.qlinit: float = 0.0
        self.scale0: float = 0.0
        self.outserv: int = 0
        self.i_sym: int = 0
        self.for_name: str = ""
        self.mode_inp: str = ""
        self.slini: float = 0.0
        self.coslini: float = 0.0
        self.pf_recap: int = 0
        self.i_scale: int = 0
        self.classif: str = ""
        self.phtech: str = ""
        self.dat_src: str | None = None
        self.gnrl_modby: str | None = None
        self.sernum: str | None = None
        self.commissionDate: str | None = None
        self.appr_modby: str | None = None
        self.iSchemeStatus: int | None = None
        self.iv_mode: int | None = None
        self.constr: int | None = None
        self.appr_status: int | None = None
        self.icurref: int | None = None
        self.OptCost: int | None = None
        self.NrCust: int | None = None
        self.i_prty: int | None = None
        self.shed: int | None = None
        self.i_pini: int | None = None
        self.i_qini: int | None = None
        self.i_scaleini: int | None = None
        self.i_rem: int | None = None
        self.iShedding: int | None = None
        self.isCtrlLdShed: int | None = None
        self.ctrlUsage: int | None = None
        self.iecfltcont: int | None = None
        self.iecShcModel: int | None = None
        self.iLoadTrf: int | None = None
        self.iopt_type: int | None = None
        self.i_normPQext: int | None = None
        self.LTC: int | None = None
        self.iAstabint: int | None = None
        self.u0qvref: float | None = None
        self.Q0qvref: float | None = None
        self.pcontract: float | None = None
        self.u0: float | None = None
        self.fSCDF: float | None = None
        self.trans: float | None = None
        self.shedcost: float | None = None
        self.shedmax: float | None = None
        self.shedmin: float | None = None
        self.Skss: float | None = None
        self.Sks: float | None = None
        self.rtox: float | None = None
        self.Skssfix: float | None = None
        self.Sksfix: float | None = None
        self.Skssfixmin: float | None = None
        self.Sksfixmin: float | None = None
        self.rtoxmin: float | None = None
        self.Strat: float | None = None
        self.r0: float | None = None
        self.x0: float | None = None
        self.xt: float | None = None
        self.Bc_hv: float | None = None
        self.Bc_lv: float | None = None
        self.Vmin: float | None = None
        self.Vmax: float | None = None
        self.Bss: float | None = None
        self.Rfdr: float | None = None
        self.Xfdr: float | None = None
        self.Fb: float | None = None
        self.Fma: float | None = None
        self.Fmb: float | None = None
        self.Fmc: float | None = None
        self.Fmd: float | None = None
        self.Fel: float | None = None
        self.GPSlat: float | None = None
        self.GPSlon: float | None = None
        self.curativeLim: float | None = None
        self.curativeCosts: float | None = None
        self.dudropLVfeed: float | None = None
        self.duriseLVfeed: float | None = None
        self.dpl1: float | None = None
        self.dpl2: float | None = None
        self.dpl3: float | None = None
        self.dpl4: float | None = None
        self.dpl5: float | None = None
        self.gnrl_modif: int | None = None
        self.appr_modif: int | None = None
        self.bus1: str | None = None
        self.pQPcurve: str | None = None
        self.pQVcurve: str | None = None
        self.doc_id: str | None = None
        self.pOwner: str | None = None
        self.pOperator: str | None = None
        self.phmc: str | None = None
        self.pSCDF: str | None = None
        self.pTrans: str | None = None
        self.p_cub: str | None = None
        self.root_id: str | None = None
        self.desc: str | None = None
        self.cimRdfId: str | None = None

# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsexactoptionalproperty import DgsExactOptionalProperty
from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty



from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement



class ComLdf(DGSElement):
    """PowerFactory Load Flow Calculation type (ComLdf)."""
    __slots__ = (
        "ID",
        "loc_name",
        "fold_id",
        "iopt_pq",
        "chr_name",
        "for_name",
        "dat_src",
        "gnrl_modby",
        "addoptions",
        "resFile",
        "iSchemeStatus",
        "iopt_net",
        "iPST_at",
        "iopt_at",
        "iopt_lim",
        "iopt_limScale",
        "iopt_lev",
        "iopt_fl",
        "iopt_iph",
        "iopt_check",
        "iopt_spar",
        "iopt_notopo",
        "iopt_noinit",
        "iFromSaved",
        "iResType",
        "iopt_sim",
        "iopt_fls",
        "iopt_maxibus",
        "iopt_optaplim",
        "iopt_trainsim",
        "itrlx",
        "ictrlx",
        "iopt_chctr",
        "nsteps",
        "iStepAdapt",
        "iTrimStep",
        "iItAlgStag",
        "maxDivOuterLoops",
        "i_power",
        "iopt_prot",
        "i_volt",
        "iopt_asht",
        "iopt_show",
        "num_conv",
        "iKeepCalc",
        "ign_comp",
        "iopt_apdist",
        "iPbalancing",
        "iInterChg",
        "iInterType",
        "iopt_plim",
        "itapopt",
        "iprimctrl",
        "utr_init",
        "imaxtstep",
        "imaxPHSstep",
        "maxTapTrans",
        "maxQlimTrans",
        "iopt_initOPF",
        "iPostCont",
        "iopt_lod",
        "iopt_stamode",
        "iopt_igntow",
        "iShowOutLoopMsg",
        "iopt_tem",
        "iavailfact",
        "zoneScale",
        "iTempLoads",
        "order",
        "errlf",
        "erreq",
        "loadmax",
        "vlmin",
        "vlmax",
        "scLoadFac",
        "scGenFac",
        "scMotFac",
        "scPnight",
        "allowedBusErrMv",
        "allowedBusErrLv",
        "maxPhaseShift",
        "tres",
        "relax",
        "Sfix",
        "cosfix",
        "Svar",
        "Sin",
        "cosvar",
        "ginf",
        "fa",
        "krelax",
        "phiini",
        "PostContTime",
        "temperature",
        "gnrl_modif",
        "codePlim",
        "codeQlim",
        "root_id",
        "p_event",
        "rembar",
    )
    element_type = 'ComLdf'
    properties_list = [
        DgsProperty('ID', 'a:40', 'Unique identifier for DGS file', py_name='ID'),
        DgsProperty('loc_name', 'a:40', 'DGS field loc_name (a:40)', py_name='loc_name'),
        DgsProperty('fold_id', 'p', 'DGS field fold_id (p)', py_name='fold_id'),
        DgsProperty('iopt_pq', 'i', 'Consider Voltage Dependency of Loads', py_name='iopt_pq'),
        DgsExactOptionalProperty("chr_name", "a:40", "Stored ComLdf field chr_name", py_name="chr_name", optional=True),
        DgsExactOptionalProperty("for_name", "a:100", "Stored ComLdf field for_name", py_name="for_name", optional=True),
        DgsExactOptionalProperty("dat_src", "a:6", "Stored ComLdf field dat_src", py_name="dat_src", optional=True),
        DgsExactOptionalProperty("gnrl_modby", "a:80", "Stored ComLdf field gnrl_modby", py_name="gnrl_modby", optional=True),
        DgsExactOptionalProperty("addoptions", "a:512", "Stored ComLdf field addoptions", py_name="addoptions", optional=True),
        DgsExactOptionalProperty("resFile", "a:2048", "Stored ComLdf field resFile", py_name="resFile", optional=True),
        DgsExactOptionalProperty("iSchemeStatus", "i", "Stored ComLdf field iSchemeStatus", py_name="iSchemeStatus", optional=True),
        DgsExactOptionalProperty("iopt_net", "i", "Stored ComLdf field iopt_net", py_name="iopt_net", optional=True),
        DgsExactOptionalProperty("iPST_at", "i", "Stored ComLdf field iPST_at", py_name="iPST_at", optional=True),
        DgsExactOptionalProperty("iopt_at", "i", "Stored ComLdf field iopt_at", py_name="iopt_at", optional=True),
        DgsExactOptionalProperty("iopt_lim", "i", "Stored ComLdf field iopt_lim", py_name="iopt_lim", optional=True),
        DgsExactOptionalProperty("iopt_limScale", "i", "Stored ComLdf field iopt_limScale", py_name="iopt_limScale", optional=True),
        DgsExactOptionalProperty("iopt_lev", "i", "Stored ComLdf field iopt_lev", py_name="iopt_lev", optional=True),
        DgsExactOptionalProperty("iopt_fl", "i", "Stored ComLdf field iopt_fl", py_name="iopt_fl", optional=True),
        DgsExactOptionalProperty("iopt_iph", "i", "Stored ComLdf field iopt_iph", py_name="iopt_iph", optional=True),
        DgsExactOptionalProperty("iopt_check", "i", "Stored ComLdf field iopt_check", py_name="iopt_check", optional=True),
        DgsExactOptionalProperty("iopt_spar", "i", "Stored ComLdf field iopt_spar", py_name="iopt_spar", optional=True),
        DgsExactOptionalProperty("iopt_notopo", "i", "Stored ComLdf field iopt_notopo", py_name="iopt_notopo", optional=True),
        DgsExactOptionalProperty("iopt_noinit", "i", "Stored ComLdf field iopt_noinit", py_name="iopt_noinit", optional=True),
        DgsExactOptionalProperty("iFromSaved", "i", "Stored ComLdf field iFromSaved", py_name="iFromSaved", optional=True),
        DgsExactOptionalProperty("iResType", "i", "Stored ComLdf field iResType", py_name="iResType", optional=True),
        DgsExactOptionalProperty("iopt_sim", "i", "Stored ComLdf field iopt_sim", py_name="iopt_sim", optional=True),
        DgsExactOptionalProperty("iopt_fls", "i", "Stored ComLdf field iopt_fls", py_name="iopt_fls", optional=True),
        DgsExactOptionalProperty("iopt_maxibus", "i", "Stored ComLdf field iopt_maxibus", py_name="iopt_maxibus", optional=True),
        DgsExactOptionalProperty("iopt_optaplim", "i", "Stored ComLdf field iopt_optaplim", py_name="iopt_optaplim", optional=True),
        DgsExactOptionalProperty("iopt_trainsim", "i", "Stored ComLdf field iopt_trainsim", py_name="iopt_trainsim", optional=True),
        DgsExactOptionalProperty("itrlx", "i", "Stored ComLdf field itrlx", py_name="itrlx", optional=True),
        DgsExactOptionalProperty("ictrlx", "i", "Stored ComLdf field ictrlx", py_name="ictrlx", optional=True),
        DgsExactOptionalProperty("iopt_chctr", "i", "Stored ComLdf field iopt_chctr", py_name="iopt_chctr", optional=True),
        DgsExactOptionalProperty("nsteps", "i", "Stored ComLdf field nsteps", py_name="nsteps", optional=True),
        DgsExactOptionalProperty("iStepAdapt", "i", "Stored ComLdf field iStepAdapt", py_name="iStepAdapt", optional=True),
        DgsExactOptionalProperty("iTrimStep", "i", "Stored ComLdf field iTrimStep", py_name="iTrimStep", optional=True),
        DgsExactOptionalProperty("iItAlgStag", "i", "Stored ComLdf field iItAlgStag", py_name="iItAlgStag", optional=True),
        DgsExactOptionalProperty("maxDivOuterLoops", "i", "Stored ComLdf field maxDivOuterLoops", py_name="maxDivOuterLoops", optional=True),
        DgsExactOptionalProperty("i_power", "i", "Stored ComLdf field i_power", py_name="i_power", optional=True),
        DgsExactOptionalProperty("iopt_prot", "i", "Stored ComLdf field iopt_prot", py_name="iopt_prot", optional=True),
        DgsExactOptionalProperty("i_volt", "i", "Stored ComLdf field i_volt", py_name="i_volt", optional=True),
        DgsExactOptionalProperty("iopt_asht", "i", "Stored ComLdf field iopt_asht", py_name="iopt_asht", optional=True),
        DgsExactOptionalProperty("iopt_show", "i", "Stored ComLdf field iopt_show", py_name="iopt_show", optional=True),
        DgsExactOptionalProperty("num_conv", "i", "Stored ComLdf field num_conv", py_name="num_conv", optional=True),
        DgsExactOptionalProperty("iKeepCalc", "i", "Stored ComLdf field iKeepCalc", py_name="iKeepCalc", optional=True),
        DgsExactOptionalProperty("ign_comp", "i", "Stored ComLdf field ign_comp", py_name="ign_comp", optional=True),
        DgsExactOptionalProperty("iopt_apdist", "i", "Stored ComLdf field iopt_apdist", py_name="iopt_apdist", optional=True),
        DgsExactOptionalProperty("iPbalancing", "i", "Stored ComLdf field iPbalancing", py_name="iPbalancing", optional=True),
        DgsExactOptionalProperty("iInterChg", "i", "Stored ComLdf field iInterChg", py_name="iInterChg", optional=True),
        DgsExactOptionalProperty("iInterType", "i", "Stored ComLdf field iInterType", py_name="iInterType", optional=True),
        DgsExactOptionalProperty("iopt_plim", "i", "Stored ComLdf field iopt_plim", py_name="iopt_plim", optional=True),
        DgsExactOptionalProperty("itapopt", "i", "Stored ComLdf field itapopt", py_name="itapopt", optional=True),
        DgsExactOptionalProperty("iprimctrl", "i", "Stored ComLdf field iprimctrl", py_name="iprimctrl", optional=True),
        DgsExactOptionalProperty("utr_init", "i", "Stored ComLdf field utr_init", py_name="utr_init", optional=True),
        DgsExactOptionalProperty("imaxtstep", "i", "Stored ComLdf field imaxtstep", py_name="imaxtstep", optional=True),
        DgsExactOptionalProperty("imaxPHSstep", "i", "Stored ComLdf field imaxPHSstep", py_name="imaxPHSstep", optional=True),
        DgsExactOptionalProperty("maxTapTrans", "i", "Stored ComLdf field maxTapTrans", py_name="maxTapTrans", optional=True),
        DgsExactOptionalProperty("maxQlimTrans", "i", "Stored ComLdf field maxQlimTrans", py_name="maxQlimTrans", optional=True),
        DgsExactOptionalProperty("iopt_initOPF", "i", "Stored ComLdf field iopt_initOPF", py_name="iopt_initOPF", optional=True),
        DgsExactOptionalProperty("iPostCont", "i", "Stored ComLdf field iPostCont", py_name="iPostCont", optional=True),
        DgsExactOptionalProperty("iopt_lod", "i", "Stored ComLdf field iopt_lod", py_name="iopt_lod", optional=True),
        DgsExactOptionalProperty("iopt_stamode", "i", "Stored ComLdf field iopt_stamode", py_name="iopt_stamode", optional=True),
        DgsExactOptionalProperty("iopt_igntow", "i", "Stored ComLdf field iopt_igntow", py_name="iopt_igntow", optional=True),
        DgsExactOptionalProperty("iShowOutLoopMsg", "i", "Stored ComLdf field iShowOutLoopMsg", py_name="iShowOutLoopMsg", optional=True),
        DgsExactOptionalProperty("iopt_tem", "i", "Stored ComLdf field iopt_tem", py_name="iopt_tem", optional=True),
        DgsExactOptionalProperty("iavailfact", "i", "Stored ComLdf field iavailfact", py_name="iavailfact", optional=True),
        DgsExactOptionalProperty("zoneScale", "i", "Stored ComLdf field zoneScale", py_name="zoneScale", optional=True),
        DgsExactOptionalProperty("iTempLoads", "i", "Stored ComLdf field iTempLoads", py_name="iTempLoads", optional=True),
        DgsExactOptionalProperty("order", "r", "Stored ComLdf field order", py_name="order", optional=True),
        DgsExactOptionalProperty("errlf", "r", "Stored ComLdf field errlf", py_name="errlf", optional=True),
        DgsExactOptionalProperty("erreq", "r", "Stored ComLdf field erreq", py_name="erreq", optional=True),
        DgsExactOptionalProperty("loadmax", "r", "Stored ComLdf field loadmax", py_name="loadmax", optional=True),
        DgsExactOptionalProperty("vlmin", "r", "Stored ComLdf field vlmin", py_name="vlmin", optional=True),
        DgsExactOptionalProperty("vlmax", "r", "Stored ComLdf field vlmax", py_name="vlmax", optional=True),
        DgsExactOptionalProperty("scLoadFac", "r", "Stored ComLdf field scLoadFac", py_name="scLoadFac", optional=True),
        DgsExactOptionalProperty("scGenFac", "r", "Stored ComLdf field scGenFac", py_name="scGenFac", optional=True),
        DgsExactOptionalProperty("scMotFac", "r", "Stored ComLdf field scMotFac", py_name="scMotFac", optional=True),
        DgsExactOptionalProperty("scPnight", "r", "Stored ComLdf field scPnight", py_name="scPnight", optional=True),
        DgsExactOptionalProperty("allowedBusErrMv", "r", "Stored ComLdf field allowedBusErrMv", py_name="allowedBusErrMv", optional=True),
        DgsExactOptionalProperty("allowedBusErrLv", "r", "Stored ComLdf field allowedBusErrLv", py_name="allowedBusErrLv", optional=True),
        DgsExactOptionalProperty("maxPhaseShift", "r", "Stored ComLdf field maxPhaseShift", py_name="maxPhaseShift", optional=True),
        DgsExactOptionalProperty("tres", "r", "Stored ComLdf field tres", py_name="tres", optional=True),
        DgsExactOptionalProperty("relax", "r", "Stored ComLdf field relax", py_name="relax", optional=True),
        DgsExactOptionalProperty("Sfix", "r", "Stored ComLdf field Sfix", py_name="Sfix", optional=True),
        DgsExactOptionalProperty("cosfix", "r", "Stored ComLdf field cosfix", py_name="cosfix", optional=True),
        DgsExactOptionalProperty("Svar", "r", "Stored ComLdf field Svar", py_name="Svar", optional=True),
        DgsExactOptionalProperty("Sin", "r", "Stored ComLdf field Sin", py_name="Sin", optional=True),
        DgsExactOptionalProperty("cosvar", "r", "Stored ComLdf field cosvar", py_name="cosvar", optional=True),
        DgsExactOptionalProperty("ginf", "r", "Stored ComLdf field ginf", py_name="ginf", optional=True),
        DgsExactOptionalProperty("fa", "r", "Stored ComLdf field fa", py_name="fa", optional=True),
        DgsExactOptionalProperty("krelax", "r", "Stored ComLdf field krelax", py_name="krelax", optional=True),
        DgsExactOptionalProperty("phiini", "r", "Stored ComLdf field phiini", py_name="phiini", optional=True),
        DgsExactOptionalProperty("PostContTime", "r", "Stored ComLdf field PostContTime", py_name="PostContTime", optional=True),
        DgsExactOptionalProperty("temperature", "r", "Stored ComLdf field temperature", py_name="temperature", optional=True),
        DgsExactOptionalProperty("gnrl_modif", "i", "Stored ComLdf field gnrl_modif", py_name="gnrl_modif", optional=True),
        DgsExactOptionalProperty("codePlim", "i", "Stored ComLdf field codePlim", py_name="codePlim", optional=True),
        DgsExactOptionalProperty("codeQlim", "i", "Stored ComLdf field codeQlim", py_name="codeQlim", optional=True),
        DgsProperty("root_id", "p", "Stored ComLdf reference root_id", py_name="root_id", optional=True),
        DgsProperty("p_event", "p", "Stored ComLdf reference p_event", py_name="p_event", optional=True),
        DgsProperty("rembar", "p", "Stored ComLdf reference rembar", py_name="rembar", optional=True),
    ]

    def __init__(self) -> None:
        self.ID: str = ""
        self.loc_name: str = ""
        self.fold_id: str = ""
        self.iopt_pq: int = 0
        self.chr_name: str | None = None
        self.for_name: str | None = None
        self.dat_src: str | None = None
        self.gnrl_modby: str | None = None
        self.addoptions: str | None = None
        self.resFile: str | None = None
        self.iSchemeStatus: int | None = None
        self.iopt_net: int | None = None
        self.iPST_at: int | None = None
        self.iopt_at: int | None = None
        self.iopt_lim: int | None = None
        self.iopt_limScale: int | None = None
        self.iopt_lev: int | None = None
        self.iopt_fl: int | None = None
        self.iopt_iph: int | None = None
        self.iopt_check: int | None = None
        self.iopt_spar: int | None = None
        self.iopt_notopo: int | None = None
        self.iopt_noinit: int | None = None
        self.iFromSaved: int | None = None
        self.iResType: int | None = None
        self.iopt_sim: int | None = None
        self.iopt_fls: int | None = None
        self.iopt_maxibus: int | None = None
        self.iopt_optaplim: int | None = None
        self.iopt_trainsim: int | None = None
        self.itrlx: int | None = None
        self.ictrlx: int | None = None
        self.iopt_chctr: int | None = None
        self.nsteps: int | None = None
        self.iStepAdapt: int | None = None
        self.iTrimStep: int | None = None
        self.iItAlgStag: int | None = None
        self.maxDivOuterLoops: int | None = None
        self.i_power: int | None = None
        self.iopt_prot: int | None = None
        self.i_volt: int | None = None
        self.iopt_asht: int | None = None
        self.iopt_show: int | None = None
        self.num_conv: int | None = None
        self.iKeepCalc: int | None = None
        self.ign_comp: int | None = None
        self.iopt_apdist: int | None = None
        self.iPbalancing: int | None = None
        self.iInterChg: int | None = None
        self.iInterType: int | None = None
        self.iopt_plim: int | None = None
        self.itapopt: int | None = None
        self.iprimctrl: int | None = None
        self.utr_init: int | None = None
        self.imaxtstep: int | None = None
        self.imaxPHSstep: int | None = None
        self.maxTapTrans: int | None = None
        self.maxQlimTrans: int | None = None
        self.iopt_initOPF: int | None = None
        self.iPostCont: int | None = None
        self.iopt_lod: int | None = None
        self.iopt_stamode: int | None = None
        self.iopt_igntow: int | None = None
        self.iShowOutLoopMsg: int | None = None
        self.iopt_tem: int | None = None
        self.iavailfact: int | None = None
        self.zoneScale: int | None = None
        self.iTempLoads: int | None = None
        self.order: float | None = None
        self.errlf: float | None = None
        self.erreq: float | None = None
        self.loadmax: float | None = None
        self.vlmin: float | None = None
        self.vlmax: float | None = None
        self.scLoadFac: float | None = None
        self.scGenFac: float | None = None
        self.scMotFac: float | None = None
        self.scPnight: float | None = None
        self.allowedBusErrMv: float | None = None
        self.allowedBusErrLv: float | None = None
        self.maxPhaseShift: float | None = None
        self.tres: float | None = None
        self.relax: float | None = None
        self.Sfix: float | None = None
        self.cosfix: float | None = None
        self.Svar: float | None = None
        self.Sin: float | None = None
        self.cosvar: float | None = None
        self.ginf: float | None = None
        self.fa: float | None = None
        self.krelax: float | None = None
        self.phiini: float | None = None
        self.PostContTime: float | None = None
        self.temperature: float | None = None
        self.gnrl_modif: int | None = None
        self.codePlim: int | None = None
        self.codeQlim: int | None = None
        self.root_id: str | None = None
        self.p_event: str | None = None
        self.rembar: str | None = None

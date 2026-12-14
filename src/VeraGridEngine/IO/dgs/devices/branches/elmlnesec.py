# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsexactoptionalproperty import DgsExactOptionalProperty
from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty



from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement



class ElmLnesec(DGSElement):
    __slots__ = (
        "ID",
        "loc_name",
        "fold_id",
        "typ_id",
        "chr_name",
        "dline",
        "fline",
        "index",
        "for_name",
        "dat_src",
        "gnrl_modby",
        "sernum",
        "commissionDate",
        "appr_modby",
        "cmethChr",
        "cmethChrVde",
        "cmethChrBs",
        "cmethChrNfc",
        "cmethChrNfcmv",
        "cmeth",
        "meth",
        "meth_vde",
        "meth_bs",
        "meth_nfc",
        "meth_nfcmv",
        "iopt_dir",
        "iopt_ord",
        "iSchemeStatus",
        "outserv",
        "inAir",
        "constr",
        "appr_status",
        "iperfect",
        "dryingoutavoid",
        "iopt_engine",
        "iopt_turns",
        "iSpecLoc",
        "v2dratiovde",
        "v2dratiodctvde",
        "v2dratioIec",
        "v2dratiodctIec",
        "surfdist",
        "surfdistIec",
        "layingArr",
        "layingArr502",
        "arrangevde",
        "formatvde",
        "npara",
        "icond",
        "asys",
        "cbusage",
        "cabspacing",
        "iecspacing",
        "trays",
        "ducts",
        "vducts",
        "hducts",
        "induct",
        "specBurialCnfg",
        "iopt_grp",
        "iopt_laid",
        "soiltyp",
        "maxPara",
        "cb_expsun",
        "protCheck",
        "specUseVde",
        "specLayVde",
        "homeDevices",
        "spdED",
        "Top",
        "Imaxlim",
        "loadfactor",
        "solar_rad",
        "windvelocity",
        "soilThermRes",
        "occupCoeff",
        "alpha",
        "mediumTemp",
        "soilThermResdry",
        "thetaX",
        "thd",
        "fctlne",
        "temp_env",
        "fk2",
        "cbsp",
        "cbk2",
        "if_depth",
        "installCost",
        "userDefCur",
        "userDefPF",
        "tripTime",
        "esdED",
        "gnrl_modif",
        "appr_modif",
        "root_id",
        "doc_id",
        "pOwner",
        "pOperator",
        "pRating",
        "pStoch",
        "desc",
    )
    element_type = 'ElmLnesec'
    properties_list = [
        DgsProperty('ID', 'a:40', 'Unique identifier for DGS file', py_name='ID'),
        DgsProperty('loc_name', 'a', 'Name', py_name='loc_name'),
        DgsProperty('fold_id', 'p', 'Parent Line Folder', py_name='fold_id'),
        DgsProperty('typ_id', 'p', 'Type in TypLne', py_name='typ_id'),
        DgsProperty('chr_name', 'a', 'Characteristic Name', py_name='chr_name'),
        DgsProperty('dline', 'r', 'Section Length in km', py_name='dline'),
        DgsProperty('fline', 'r', 'Section Derating Factor', py_name='fline'),
        DgsProperty('index', 'r', 'Section Order Index', py_name='index'),
        DgsExactOptionalProperty("for_name", "a:100", "Stored ElmLnesec field for_name", py_name="for_name", optional=True),
        DgsExactOptionalProperty("dat_src", "a:6", "Stored ElmLnesec field dat_src", py_name="dat_src", optional=True),
        DgsExactOptionalProperty("gnrl_modby", "a:80", "Stored ElmLnesec field gnrl_modby", py_name="gnrl_modby", optional=True),
        DgsExactOptionalProperty("sernum", "a:40", "Stored ElmLnesec field sernum", py_name="sernum", optional=True),
        DgsExactOptionalProperty("commissionDate", "a:21", "Stored ElmLnesec field commissionDate", py_name="commissionDate", optional=True),
        DgsExactOptionalProperty("appr_modby", "a:80", "Stored ElmLnesec field appr_modby", py_name="appr_modby", optional=True),
        DgsExactOptionalProperty("cmethChr", "a:6", "Stored ElmLnesec field cmethChr", py_name="cmethChr", optional=True),
        DgsExactOptionalProperty("cmethChrVde", "a:6", "Stored ElmLnesec field cmethChrVde", py_name="cmethChrVde", optional=True),
        DgsExactOptionalProperty("cmethChrBs", "a:6", "Stored ElmLnesec field cmethChrBs", py_name="cmethChrBs", optional=True),
        DgsExactOptionalProperty("cmethChrNfc", "a:6", "Stored ElmLnesec field cmethChrNfc", py_name="cmethChrNfc", optional=True),
        DgsExactOptionalProperty("cmethChrNfcmv", "a:6", "Stored ElmLnesec field cmethChrNfcmv", py_name="cmethChrNfcmv", optional=True),
        DgsExactOptionalProperty("cmeth", "a:6", "Stored ElmLnesec field cmeth", py_name="cmeth", optional=True),
        DgsExactOptionalProperty("meth", "a:6", "Stored ElmLnesec field meth", py_name="meth", optional=True),
        DgsExactOptionalProperty("meth_vde", "a:6", "Stored ElmLnesec field meth_vde", py_name="meth_vde", optional=True),
        DgsExactOptionalProperty("meth_bs", "a:6", "Stored ElmLnesec field meth_bs", py_name="meth_bs", optional=True),
        DgsExactOptionalProperty("meth_nfc", "a:6", "Stored ElmLnesec field meth_nfc", py_name="meth_nfc", optional=True),
        DgsExactOptionalProperty("meth_nfcmv", "a:6", "Stored ElmLnesec field meth_nfcmv", py_name="meth_nfcmv", optional=True),
        DgsExactOptionalProperty("iopt_dir", "a:6", "Stored ElmLnesec field iopt_dir", py_name="iopt_dir", optional=True),
        DgsExactOptionalProperty("iopt_ord", "a:6", "Stored ElmLnesec field iopt_ord", py_name="iopt_ord", optional=True),
        DgsExactOptionalProperty("iSchemeStatus", "i", "Stored ElmLnesec field iSchemeStatus", py_name="iSchemeStatus", optional=True),
        DgsExactOptionalProperty("outserv", "i", "Stored ElmLnesec field outserv", py_name="outserv", optional=True),
        DgsExactOptionalProperty("inAir", "i", "Stored ElmLnesec field inAir", py_name="inAir", optional=True),
        DgsExactOptionalProperty("constr", "i", "Stored ElmLnesec field constr", py_name="constr", optional=True),
        DgsExactOptionalProperty("appr_status", "i", "Stored ElmLnesec field appr_status", py_name="appr_status", optional=True),
        DgsExactOptionalProperty("iperfect", "i", "Stored ElmLnesec field iperfect", py_name="iperfect", optional=True),
        DgsExactOptionalProperty("dryingoutavoid", "i", "Stored ElmLnesec field dryingoutavoid", py_name="dryingoutavoid", optional=True),
        DgsExactOptionalProperty("iopt_engine", "i", "Stored ElmLnesec field iopt_engine", py_name="iopt_engine", optional=True),
        DgsExactOptionalProperty("iopt_turns", "i", "Stored ElmLnesec field iopt_turns", py_name="iopt_turns", optional=True),
        DgsExactOptionalProperty("iSpecLoc", "i", "Stored ElmLnesec field iSpecLoc", py_name="iSpecLoc", optional=True),
        DgsExactOptionalProperty("v2dratiovde", "i", "Stored ElmLnesec field v2dratiovde", py_name="v2dratiovde", optional=True),
        DgsExactOptionalProperty("v2dratiodctvde", "i", "Stored ElmLnesec field v2dratiodctvde", py_name="v2dratiodctvde", optional=True),
        DgsExactOptionalProperty("v2dratioIec", "i", "Stored ElmLnesec field v2dratioIec", py_name="v2dratioIec", optional=True),
        DgsExactOptionalProperty("v2dratiodctIec", "i", "Stored ElmLnesec field v2dratiodctIec", py_name="v2dratiodctIec", optional=True),
        DgsExactOptionalProperty("surfdist", "i", "Stored ElmLnesec field surfdist", py_name="surfdist", optional=True),
        DgsExactOptionalProperty("surfdistIec", "i", "Stored ElmLnesec field surfdistIec", py_name="surfdistIec", optional=True),
        DgsExactOptionalProperty("layingArr", "i", "Stored ElmLnesec field layingArr", py_name="layingArr", optional=True),
        DgsExactOptionalProperty("layingArr502", "i", "Stored ElmLnesec field layingArr502", py_name="layingArr502", optional=True),
        DgsExactOptionalProperty("arrangevde", "i", "Stored ElmLnesec field arrangevde", py_name="arrangevde", optional=True),
        DgsExactOptionalProperty("formatvde", "i", "Stored ElmLnesec field formatvde", py_name="formatvde", optional=True),
        DgsExactOptionalProperty("npara", "i", "Stored ElmLnesec field npara", py_name="npara", optional=True),
        DgsExactOptionalProperty("icond", "i", "Stored ElmLnesec field icond", py_name="icond", optional=True),
        DgsExactOptionalProperty("asys", "i", "Stored ElmLnesec field asys", py_name="asys", optional=True),
        DgsExactOptionalProperty("cbusage", "i", "Stored ElmLnesec field cbusage", py_name="cbusage", optional=True),
        DgsExactOptionalProperty("cabspacing", "i", "Stored ElmLnesec field cabspacing", py_name="cabspacing", optional=True),
        DgsExactOptionalProperty("iecspacing", "i", "Stored ElmLnesec field iecspacing", py_name="iecspacing", optional=True),
        DgsExactOptionalProperty("trays", "i", "Stored ElmLnesec field trays", py_name="trays", optional=True),
        DgsExactOptionalProperty("ducts", "i", "Stored ElmLnesec field ducts", py_name="ducts", optional=True),
        DgsExactOptionalProperty("vducts", "i", "Stored ElmLnesec field vducts", py_name="vducts", optional=True),
        DgsExactOptionalProperty("hducts", "i", "Stored ElmLnesec field hducts", py_name="hducts", optional=True),
        DgsExactOptionalProperty("induct", "i", "Stored ElmLnesec field induct", py_name="induct", optional=True),
        DgsExactOptionalProperty("specBurialCnfg", "i", "Stored ElmLnesec field specBurialCnfg", py_name="specBurialCnfg", optional=True),
        DgsExactOptionalProperty("iopt_grp", "i", "Stored ElmLnesec field iopt_grp", py_name="iopt_grp", optional=True),
        DgsExactOptionalProperty("iopt_laid", "i", "Stored ElmLnesec field iopt_laid", py_name="iopt_laid", optional=True),
        DgsExactOptionalProperty("soiltyp", "i", "Stored ElmLnesec field soiltyp", py_name="soiltyp", optional=True),
        DgsExactOptionalProperty("maxPara", "i", "Stored ElmLnesec field maxPara", py_name="maxPara", optional=True),
        DgsExactOptionalProperty("cb_expsun", "i", "Stored ElmLnesec field cb_expsun", py_name="cb_expsun", optional=True),
        DgsExactOptionalProperty("protCheck", "i", "Stored ElmLnesec field protCheck", py_name="protCheck", optional=True),
        DgsExactOptionalProperty("specUseVde", "i", "Stored ElmLnesec field specUseVde", py_name="specUseVde", optional=True),
        DgsExactOptionalProperty("specLayVde", "i", "Stored ElmLnesec field specLayVde", py_name="specLayVde", optional=True),
        DgsExactOptionalProperty("homeDevices", "i", "Stored ElmLnesec field homeDevices", py_name="homeDevices", optional=True),
        DgsExactOptionalProperty("spdED", "i", "Stored ElmLnesec field spdED", py_name="spdED", optional=True),
        DgsExactOptionalProperty("Top", "r", "Stored ElmLnesec field Top", py_name="Top", optional=True),
        DgsExactOptionalProperty("Imaxlim", "r", "Stored ElmLnesec field Imaxlim", py_name="Imaxlim", optional=True),
        DgsExactOptionalProperty("loadfactor", "r", "Stored ElmLnesec field loadfactor", py_name="loadfactor", optional=True),
        DgsExactOptionalProperty("solar_rad", "r", "Stored ElmLnesec field solar_rad", py_name="solar_rad", optional=True),
        DgsExactOptionalProperty("windvelocity", "r", "Stored ElmLnesec field windvelocity", py_name="windvelocity", optional=True),
        DgsExactOptionalProperty("soilThermRes", "r", "Stored ElmLnesec field soilThermRes", py_name="soilThermRes", optional=True),
        DgsExactOptionalProperty("occupCoeff", "r", "Stored ElmLnesec field occupCoeff", py_name="occupCoeff", optional=True),
        DgsExactOptionalProperty("alpha", "r", "Stored ElmLnesec field alpha", py_name="alpha", optional=True),
        DgsExactOptionalProperty("mediumTemp", "r", "Stored ElmLnesec field mediumTemp", py_name="mediumTemp", optional=True),
        DgsExactOptionalProperty("soilThermResdry", "r", "Stored ElmLnesec field soilThermResdry", py_name="soilThermResdry", optional=True),
        DgsExactOptionalProperty("thetaX", "r", "Stored ElmLnesec field thetaX", py_name="thetaX", optional=True),
        DgsExactOptionalProperty("thd", "r", "Stored ElmLnesec field thd", py_name="thd", optional=True),
        DgsExactOptionalProperty("fctlne", "r", "Stored ElmLnesec field fctlne", py_name="fctlne", optional=True),
        DgsExactOptionalProperty("temp_env", "r", "Stored ElmLnesec field temp_env", py_name="temp_env", optional=True),
        DgsExactOptionalProperty("fk2", "r", "Stored ElmLnesec field fk2", py_name="fk2", optional=True),
        DgsExactOptionalProperty("cbsp", "r", "Stored ElmLnesec field cbsp", py_name="cbsp", optional=True),
        DgsExactOptionalProperty("cbk2", "r", "Stored ElmLnesec field cbk2", py_name="cbk2", optional=True),
        DgsExactOptionalProperty("if_depth", "r", "Stored ElmLnesec field if_depth", py_name="if_depth", optional=True),
        DgsExactOptionalProperty("installCost", "r", "Stored ElmLnesec field installCost", py_name="installCost", optional=True),
        DgsExactOptionalProperty("userDefCur", "r", "Stored ElmLnesec field userDefCur", py_name="userDefCur", optional=True),
        DgsExactOptionalProperty("userDefPF", "r", "Stored ElmLnesec field userDefPF", py_name="userDefPF", optional=True),
        DgsExactOptionalProperty("tripTime", "r", "Stored ElmLnesec field tripTime", py_name="tripTime", optional=True),
        DgsExactOptionalProperty("esdED", "r", "Stored ElmLnesec field esdED", py_name="esdED", optional=True),
        DgsExactOptionalProperty("gnrl_modif", "i", "Stored ElmLnesec field gnrl_modif", py_name="gnrl_modif", optional=True),
        DgsExactOptionalProperty("appr_modif", "i", "Stored ElmLnesec field appr_modif", py_name="appr_modif", optional=True),
        DgsProperty("root_id", "p", "Stored ElmLnesec reference root_id", py_name="root_id", optional=True),
        DgsProperty("doc_id", "p", "Stored ElmLnesec reference doc_id", py_name="doc_id", optional=True),
        DgsProperty("pOwner", "p", "Stored ElmLnesec reference pOwner", py_name="pOwner", optional=True),
        DgsProperty("pOperator", "p", "Stored ElmLnesec reference pOperator", py_name="pOperator", optional=True),
        DgsProperty("pRating", "p", "Stored ElmLnesec reference pRating", py_name="pRating", optional=True),
        DgsProperty("pStoch", "p", "Stored ElmLnesec reference pStoch", py_name="pStoch", optional=True),
        DgsExactOptionalProperty("desc", "a:2048", "Stored ElmLnesec desc", py_name="desc", optional=True),
    ]

    def __init__(self) -> None:
        self.ID: str = ""
        self.loc_name: str = ""
        self.fold_id: str = ""
        self.typ_id: str = ""
        self.chr_name: str = ""
        self.dline: float = 0.0
        self.fline: float = 0.0
        self.index: float = 0.0
        self.for_name: str | None = None
        self.dat_src: str | None = None
        self.gnrl_modby: str | None = None
        self.sernum: str | None = None
        self.commissionDate: str | None = None
        self.appr_modby: str | None = None
        self.cmethChr: str | None = None
        self.cmethChrVde: str | None = None
        self.cmethChrBs: str | None = None
        self.cmethChrNfc: str | None = None
        self.cmethChrNfcmv: str | None = None
        self.cmeth: str | None = None
        self.meth: str | None = None
        self.meth_vde: str | None = None
        self.meth_bs: str | None = None
        self.meth_nfc: str | None = None
        self.meth_nfcmv: str | None = None
        self.iopt_dir: str | None = None
        self.iopt_ord: str | None = None
        self.iSchemeStatus: int | None = None
        self.outserv: int | None = None
        self.inAir: int | None = None
        self.constr: int | None = None
        self.appr_status: int | None = None
        self.iperfect: int | None = None
        self.dryingoutavoid: int | None = None
        self.iopt_engine: int | None = None
        self.iopt_turns: int | None = None
        self.iSpecLoc: int | None = None
        self.v2dratiovde: int | None = None
        self.v2dratiodctvde: int | None = None
        self.v2dratioIec: int | None = None
        self.v2dratiodctIec: int | None = None
        self.surfdist: int | None = None
        self.surfdistIec: int | None = None
        self.layingArr: int | None = None
        self.layingArr502: int | None = None
        self.arrangevde: int | None = None
        self.formatvde: int | None = None
        self.npara: int | None = None
        self.icond: int | None = None
        self.asys: int | None = None
        self.cbusage: int | None = None
        self.cabspacing: int | None = None
        self.iecspacing: int | None = None
        self.trays: int | None = None
        self.ducts: int | None = None
        self.vducts: int | None = None
        self.hducts: int | None = None
        self.induct: int | None = None
        self.specBurialCnfg: int | None = None
        self.iopt_grp: int | None = None
        self.iopt_laid: int | None = None
        self.soiltyp: int | None = None
        self.maxPara: int | None = None
        self.cb_expsun: int | None = None
        self.protCheck: int | None = None
        self.specUseVde: int | None = None
        self.specLayVde: int | None = None
        self.homeDevices: int | None = None
        self.spdED: int | None = None
        self.Top: float | None = None
        self.Imaxlim: float | None = None
        self.loadfactor: float | None = None
        self.solar_rad: float | None = None
        self.windvelocity: float | None = None
        self.soilThermRes: float | None = None
        self.occupCoeff: float | None = None
        self.alpha: float | None = None
        self.mediumTemp: float | None = None
        self.soilThermResdry: float | None = None
        self.thetaX: float | None = None
        self.thd: float | None = None
        self.fctlne: float | None = None
        self.temp_env: float | None = None
        self.fk2: float | None = None
        self.cbsp: float | None = None
        self.cbk2: float | None = None
        self.if_depth: float | None = None
        self.installCost: float | None = None
        self.userDefCur: float | None = None
        self.userDefPF: float | None = None
        self.tripTime: float | None = None
        self.esdED: float | None = None
        self.gnrl_modif: int | None = None
        self.appr_modif: int | None = None
        self.root_id: str | None = None
        self.doc_id: str | None = None
        self.pOwner: str | None = None
        self.pOperator: str | None = None
        self.pRating: str | None = None
        self.pStoch: str | None = None
        self.desc: str | None = None

# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty



from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement



class ComShc(DGSElement):
    """PowerFactory ComShc calculation settings."""

    __slots__ = ('ID', 'fold_id', 'loc_name', 'chr_name', 'for_name', 'dat_src', 'gnrl_modby', 'addoptions', 'iopt_shc', 'prot_chcur', 'iopt_peak', 'iopt_peak_full', 'iSchemeStatus', 'iopt_mde', 'iec_pub', 'iecDc_pub', 'iopt_cur', 'iopt_calc', 'iopt_mot', 'ildfinit', 'ildfinitdc', 'iopt_cnf', 'iopt_idc', 'iopt_cdef', 'UnomACFed', 'cfac_use', 'cfac_def', 'iopt_dfr', 'iopt_tdef', 'iopt_ikdig', 'iopt_allbus', 'iEnhancedZf', 'iopt_prot', 'ionlysubtrans', 'ansi_mom', 'ansi_int', 'ansi_30c', 'ansi_lvc', 'ansi_sys', 'nacdmode', 'iopt_tap', 'iopt_brc', 'bypasscap', 'iopt_asc', 'outMsgType', 'calcCont', 'iEnableParal', 'minCases', 'blockSize', 'iopt_action', 'iopt_plot', 'iopt_popt', 'iopt_saveRes', 'iopt_check', 'i_p2psc', 'i_pspgf', 'i_p2pgf', 'i_autopsu', 'i_lvtol', 'i_lvtolDc', 'xtor_calc', 'iBrkTime', 'iOhlMod', 'iopt_jointres', 'iIgnLoad', 'iIgnLneCap', 'iIgnTrfMag', 'iIgnShnt', 'ignMVInfeed', 'iIksForProt', 'iiterMethod', 'maxiter', 'iterOutput', 'iMotor4Min', 'iopt_meth61363', 'iopt_loopres', 'iopt_preload', 'iinftag', 'iopt_Using', 'iopt_calcAcImp', 'iopt_out', 'order', 'Ta', 'Tk', 'Tk_dc', 'Tdc', 'cfac', 'cfac_min', 'cfacMax', 'cfacMin', 'ppro', 'pabs', 'temp', 'Rf', 'Lf', 'Xf', 'Rfll', 'Xfll', 'Rfle', 'Xfle', 'ansipref', 'IchgThrsh', 'loadIp', 'loadIb', 'loadIth', 'maxlenpsu', 'maxgenvol', 'transtime', 'curerr', 'Rjoint', 'cfac_full', 'cfac_dc', 'iterRelax', 'gnrl_modif', 'root_id', 'shcobj', 'p_event', 'p_vdeIecRes', 'p_ansiRes', 'p_fullRes', 'pInputCont', 'addObjs2Transfer', 'p_simres', 'pDCRes', 'p_simres_emt', "raw_pfd_payload")
    element_type = "ComShc"
    properties_list = [
        DgsProperty("ID", "a:40", "ID", py_name="ID"),
        DgsProperty("fold_id", "p", "fold_id", py_name="fold_id"),
        DgsProperty("loc_name", "a:80", "loc_name", py_name="loc_name"),
        DgsProperty("chr_name", "a:40", "chr_name", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "for_name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "dat_src", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "gnrl_modby", py_name="gnrl_modby"),
        DgsProperty("addoptions", "a:512", "addoptions", py_name="addoptions"),
        DgsProperty("iopt_shc", "a:8", "iopt_shc", py_name="iopt_shc"),
        DgsProperty("prot_chcur", "a:8", "prot_chcur", py_name="prot_chcur"),
        DgsProperty("iopt_peak", "a:16", "iopt_peak", py_name="iopt_peak"),
        DgsProperty("iopt_peak_full", "a:16", "iopt_peak_full", py_name="iopt_peak_full"),
        DgsProperty("iSchemeStatus", "i", "iSchemeStatus", py_name="iSchemeStatus"),
        DgsProperty("iopt_mde", "i", "iopt_mde", py_name="iopt_mde"),
        DgsProperty("iec_pub", "i", "iec_pub", py_name="iec_pub"),
        DgsProperty("iecDc_pub", "i", "iecDc_pub", py_name="iecDc_pub"),
        DgsProperty("iopt_cur", "i", "iopt_cur", py_name="iopt_cur"),
        DgsProperty("iopt_calc", "i", "iopt_calc", py_name="iopt_calc"),
        DgsProperty("iopt_mot", "i", "iopt_mot", py_name="iopt_mot"),
        DgsProperty("ildfinit", "i", "ildfinit", py_name="ildfinit"),
        DgsProperty("ildfinitdc", "i", "ildfinitdc", py_name="ildfinitdc"),
        DgsProperty("iopt_cnf", "i", "iopt_cnf", py_name="iopt_cnf"),
        DgsProperty("iopt_idc", "i", "iopt_idc", py_name="iopt_idc"),
        DgsProperty("iopt_cdef", "i", "iopt_cdef", py_name="iopt_cdef"),
        DgsProperty("UnomACFed", "i", "UnomACFed", py_name="UnomACFed"),
        DgsProperty("cfac_use", "i", "cfac_use", py_name="cfac_use"),
        DgsProperty("cfac_def", "i", "cfac_def", py_name="cfac_def"),
        DgsProperty("iopt_dfr", "i", "iopt_dfr", py_name="iopt_dfr"),
        DgsProperty("iopt_tdef", "i", "iopt_tdef", py_name="iopt_tdef"),
        DgsProperty("iopt_ikdig", "i", "iopt_ikdig", py_name="iopt_ikdig"),
        DgsProperty("iopt_allbus", "i", "iopt_allbus", py_name="iopt_allbus"),
        DgsProperty("iEnhancedZf", "i", "iEnhancedZf", py_name="iEnhancedZf"),
        DgsProperty("iopt_prot", "i", "iopt_prot", py_name="iopt_prot"),
        DgsProperty("ionlysubtrans", "i", "ionlysubtrans", py_name="ionlysubtrans"),
        DgsProperty("ansi_mom", "i", "ansi_mom", py_name="ansi_mom"),
        DgsProperty("ansi_int", "i", "ansi_int", py_name="ansi_int"),
        DgsProperty("ansi_30c", "i", "ansi_30c", py_name="ansi_30c"),
        DgsProperty("ansi_lvc", "i", "ansi_lvc", py_name="ansi_lvc"),
        DgsProperty("ansi_sys", "i", "ansi_sys", py_name="ansi_sys"),
        DgsProperty("nacdmode", "i", "nacdmode", py_name="nacdmode"),
        DgsProperty("iopt_tap", "i", "iopt_tap", py_name="iopt_tap"),
        DgsProperty("iopt_brc", "i", "iopt_brc", py_name="iopt_brc"),
        DgsProperty("bypasscap", "i", "bypasscap", py_name="bypasscap"),
        DgsProperty("iopt_asc", "i", "iopt_asc", py_name="iopt_asc"),
        DgsProperty("outMsgType", "i", "outMsgType", py_name="outMsgType", optional=True),
        DgsProperty("calcCont", "i", "calcCont", py_name="calcCont", optional=True),
        DgsProperty("iEnableParal", "i", "iEnableParal", py_name="iEnableParal", optional=True),
        DgsProperty("minCases", "i", "minCases", py_name="minCases", optional=True),
        DgsProperty("blockSize", "i", "blockSize", py_name="blockSize", optional=True),
        DgsProperty("iopt_action", "i", "iopt_action", py_name="iopt_action", optional=True),
        DgsProperty("iopt_plot", "i", "iopt_plot", py_name="iopt_plot"),
        DgsProperty("iopt_popt", "i", "iopt_popt", py_name="iopt_popt"),
        DgsProperty("iopt_saveRes", "i", "iopt_saveRes", py_name="iopt_saveRes"),
        DgsProperty("iopt_check", "i", "iopt_check", py_name="iopt_check"),
        DgsProperty("i_p2psc", "i", "i_p2psc", py_name="i_p2psc"),
        DgsProperty("i_pspgf", "i", "i_pspgf", py_name="i_pspgf"),
        DgsProperty("i_p2pgf", "i", "i_p2pgf", py_name="i_p2pgf"),
        DgsProperty("i_autopsu", "i", "i_autopsu", py_name="i_autopsu"),
        DgsProperty("i_lvtol", "i", "i_lvtol", py_name="i_lvtol"),
        DgsProperty("i_lvtolDc", "i", "i_lvtolDc", py_name="i_lvtolDc"),
        DgsProperty("xtor_calc", "i", "xtor_calc", py_name="xtor_calc"),
        DgsProperty("iBrkTime", "i", "iBrkTime", py_name="iBrkTime"),
        DgsProperty("iOhlMod", "i", "iOhlMod", py_name="iOhlMod"),
        DgsProperty("iopt_jointres", "i", "iopt_jointres", py_name="iopt_jointres"),
        DgsProperty("iIgnLoad", "i", "iIgnLoad", py_name="iIgnLoad"),
        DgsProperty("iIgnLneCap", "i", "iIgnLneCap", py_name="iIgnLneCap"),
        DgsProperty("iIgnTrfMag", "i", "iIgnTrfMag", py_name="iIgnTrfMag"),
        DgsProperty("iIgnShnt", "i", "iIgnShnt", py_name="iIgnShnt"),
        DgsProperty("ignMVInfeed", "i", "ignMVInfeed", py_name="ignMVInfeed"),
        DgsProperty("iIksForProt", "i", "iIksForProt", py_name="iIksForProt"),
        DgsProperty("iiterMethod", "i", "iiterMethod", py_name="iiterMethod"),
        DgsProperty("maxiter", "i", "maxiter", py_name="maxiter"),
        DgsProperty("iterOutput", "i", "iterOutput", py_name="iterOutput"),
        DgsProperty("iMotor4Min", "i", "iMotor4Min", py_name="iMotor4Min"),
        DgsProperty("iopt_meth61363", "i", "iopt_meth61363", py_name="iopt_meth61363"),
        DgsProperty("iopt_loopres", "i", "iopt_loopres", py_name="iopt_loopres"),
        DgsProperty("iopt_preload", "i", "iopt_preload", py_name="iopt_preload"),
        DgsProperty("iinftag", "i", "iinftag", py_name="iinftag"),
        DgsProperty("iopt_Using", "i", "iopt_Using", py_name="iopt_Using"),
        DgsProperty("iopt_calcAcImp", "i", "iopt_calcAcImp", py_name="iopt_calcAcImp"),
        DgsProperty("iopt_out", "i", "iopt_out", py_name="iopt_out"),
        DgsProperty("order", "r", "order", py_name="order"),
        DgsProperty("Ta", "r", "Ta", py_name="Ta"),
        DgsProperty("Tk", "r", "Tk", py_name="Tk"),
        DgsProperty("Tk_dc", "r", "Tk_dc", py_name="Tk_dc"),
        DgsProperty("Tdc", "r", "Tdc", py_name="Tdc"),
        DgsProperty("cfac", "r", "cfac", py_name="cfac"),
        DgsProperty("cfac_min", "r", "cfac_min", py_name="cfac_min"),
        DgsProperty("cfacMax", "r", "cfacMax", py_name="cfacMax"),
        DgsProperty("cfacMin", "r", "cfacMin", py_name="cfacMin"),
        DgsProperty("ppro", "r", "ppro", py_name="ppro"),
        DgsProperty("pabs", "r", "pabs", py_name="pabs"),
        DgsProperty("temp", "r", "temp", py_name="temp"),
        DgsProperty("Rf", "r", "Rf", py_name="Rf"),
        DgsProperty("Lf", "r", "Lf", py_name="Lf"),
        DgsProperty("Xf", "r", "Xf", py_name="Xf"),
        DgsProperty("Rfll", "r", "Rfll", py_name="Rfll"),
        DgsProperty("Xfll", "r", "Xfll", py_name="Xfll"),
        DgsProperty("Rfle", "r", "Rfle", py_name="Rfle"),
        DgsProperty("Xfle", "r", "Xfle", py_name="Xfle"),
        DgsProperty("ansipref", "r", "ansipref", py_name="ansipref"),
        DgsProperty("IchgThrsh", "r", "IchgThrsh", py_name="IchgThrsh", optional=True),
        DgsProperty("loadIp", "r", "loadIp", py_name="loadIp"),
        DgsProperty("loadIb", "r", "loadIb", py_name="loadIb"),
        DgsProperty("loadIth", "r", "loadIth", py_name="loadIth"),
        DgsProperty("maxlenpsu", "r", "maxlenpsu", py_name="maxlenpsu"),
        DgsProperty("maxgenvol", "r", "maxgenvol", py_name="maxgenvol"),
        DgsProperty("transtime", "r", "transtime", py_name="transtime"),
        DgsProperty("curerr", "r", "curerr", py_name="curerr"),
        DgsProperty("Rjoint", "r", "Rjoint", py_name="Rjoint"),
        DgsProperty("cfac_full", "r", "cfac_full", py_name="cfac_full"),
        DgsProperty("cfac_dc", "r", "cfac_dc", py_name="cfac_dc"),
        DgsProperty("iterRelax", "r", "iterRelax", py_name="iterRelax"),
        DgsProperty("gnrl_modif", "i", "gnrl_modif", py_name="gnrl_modif"),
        DgsProperty("root_id", "p", "root_id", py_name="root_id"),
        DgsProperty("shcobj", "p", "shcobj", py_name="shcobj"),
        DgsProperty("p_event", "p", "p_event", py_name="p_event"),
        DgsProperty("p_vdeIecRes", "p", "p_vdeIecRes", py_name="p_vdeIecRes"),
        DgsProperty("p_ansiRes", "p", "p_ansiRes", py_name="p_ansiRes"),
        DgsProperty("p_fullRes", "p", "p_fullRes", py_name="p_fullRes"),
        DgsProperty("pInputCont", "p", "pInputCont", py_name="pInputCont"),
        DgsProperty("addObjs2Transfer", "p", "addObjs2Transfer", py_name="addObjs2Transfer"),
        DgsProperty("p_simres", "p", "p_simres", py_name="p_simres"),
        DgsProperty("pDCRes", "p", "pDCRes", py_name="pDCRes"),
        DgsProperty("p_simres_emt", "p", "p_simres_emt", py_name="p_simres_emt"),
    ]

    def __init__(self) -> None:
        """Initialize calculation settings.

        :return: None.
        """
        self.ID: str = ""
        self.fold_id: str | None = None
        self.loc_name: str = ""
        self.chr_name: str = ""
        self.for_name: str = ""
        self.dat_src: str = ""
        self.gnrl_modby: str = ""
        self.addoptions: str = ""
        self.iopt_shc: str = ""
        self.prot_chcur: str = ""
        self.iopt_peak: str = ""
        self.iopt_peak_full: str = ""
        self.iSchemeStatus: int = 0
        self.iopt_mde: int = 0
        self.iec_pub: int = 0
        self.iecDc_pub: int = 0
        self.iopt_cur: int = 0
        self.iopt_calc: int = 0
        self.iopt_mot: int = 0
        self.ildfinit: int = 0
        self.ildfinitdc: int = 0
        self.iopt_cnf: int = 0
        self.iopt_idc: int = 0
        self.iopt_cdef: int = 0
        self.UnomACFed: int = 0
        self.cfac_use: int = 0
        self.cfac_def: int = 0
        self.iopt_dfr: int = 0
        self.iopt_tdef: int = 0
        self.iopt_ikdig: int = 0
        self.iopt_allbus: int = 0
        self.iEnhancedZf: int = 0
        self.iopt_prot: int = 0
        self.ionlysubtrans: int = 0
        self.ansi_mom: int = 0
        self.ansi_int: int = 0
        self.ansi_30c: int = 0
        self.ansi_lvc: int = 0
        self.ansi_sys: int = 0
        self.nacdmode: int = 0
        self.iopt_tap: int = 0
        self.iopt_brc: int = 0
        self.bypasscap: int = 0
        self.iopt_asc: int = 0
        self.outMsgType: int | None = None
        self.calcCont: int | None = None
        self.iEnableParal: int | None = None
        self.minCases: int | None = None
        self.blockSize: int | None = None
        self.iopt_action: int | None = None
        self.iopt_plot: int = 0
        self.iopt_popt: int = 0
        self.iopt_saveRes: int = 0
        self.iopt_check: int = 0
        self.i_p2psc: int = 0
        self.i_pspgf: int = 0
        self.i_p2pgf: int = 0
        self.i_autopsu: int = 0
        self.i_lvtol: int = 0
        self.i_lvtolDc: int = 0
        self.xtor_calc: int = 0
        self.iBrkTime: int = 0
        self.iOhlMod: int = 0
        self.iopt_jointres: int = 0
        self.iIgnLoad: int = 0
        self.iIgnLneCap: int = 0
        self.iIgnTrfMag: int = 0
        self.iIgnShnt: int = 0
        self.ignMVInfeed: int = 0
        self.iIksForProt: int = 0
        self.iiterMethod: int = 0
        self.maxiter: int = 0
        self.iterOutput: int = 0
        self.iMotor4Min: int = 0
        self.iopt_meth61363: int = 0
        self.iopt_loopres: int = 0
        self.iopt_preload: int = 0
        self.iinftag: int = 0
        self.iopt_Using: int = 0
        self.iopt_calcAcImp: int = 0
        self.iopt_out: int = 0
        self.order: float = 0.0
        self.Ta: float = 0.0
        self.Tk: float = 0.0
        self.Tk_dc: float = 0.0
        self.Tdc: float = 0.0
        self.cfac: float = 0.0
        self.cfac_min: float = 0.0
        self.cfacMax: float = 0.0
        self.cfacMin: float = 0.0
        self.ppro: float = 0.0
        self.pabs: float = 0.0
        self.temp: float = 0.0
        self.Rf: float = 0.0
        self.Lf: float = 0.0
        self.Xf: float = 0.0
        self.Rfll: float = 0.0
        self.Xfll: float = 0.0
        self.Rfle: float = 0.0
        self.Xfle: float = 0.0
        self.ansipref: float = 0.0
        self.IchgThrsh: float | None = None
        self.loadIp: float = 0.0
        self.loadIb: float = 0.0
        self.loadIth: float = 0.0
        self.maxlenpsu: float = 0.0
        self.maxgenvol: float = 0.0
        self.transtime: float = 0.0
        self.curerr: float = 0.0
        self.Rjoint: float = 0.0
        self.cfac_full: float = 0.0
        self.cfac_dc: float = 0.0
        self.iterRelax: float = 0.0
        self.gnrl_modif: int = 0
        self.root_id: str | None = None
        self.shcobj: str | None = None
        self.p_event: str | None = None
        self.p_vdeIecRes: str | None = None
        self.p_ansiRes: str | None = None
        self.p_fullRes: str | None = None
        self.pInputCont: str | None = None
        self.addObjs2Transfer: str | None = None
        self.p_simres: str | None = None
        self.pDCRes: str | None = None
        self.p_simres_emt: str | None = None
        self.raw_pfd_payload: bytes | None = None

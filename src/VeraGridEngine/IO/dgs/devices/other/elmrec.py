# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty



from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement



class ElmRec(DGSElement):
    """PowerFactory ElmRec rectifier or DC-unit data."""

    __slots__ = ('ID', 'fold_id', 'loc_name', 'chr_name', 'for_name', 'dat_src', 'gnrl_modby', 'sernum', 'commissionDate', 'appr_modby', 'mode', 'bstp', 'iSchemeStatus', 'outserv', 'iZoneBus', 'iAreaBus', 'iAcNetLoc', 'iRecModel', 'constr', 'appr_status', 'ntrcn', 'ntrcnhvdc', 'ntrcnextrafo', 'alphacn', 'iopt_hvdc', 'icurref', 'i_int', 'maxorder', 'i_cv', 'gammaMode', 'psetloc', 'Bnum', 'iExtCtrlNode', 'iAstabint', 'gammaminCtrl', 'iHighDCCur', 'iPphidrp', 'considerPset', 'iPpart', 'iconfed', 'shcBlock', 'shcContrib', 'volfac', 'volfacmin', 'comres', 'comrea', 'Racmin', 'Xacmin', 'Racmax', 'Xacmax', 'idcAmplFactor', 'curlimit', 'eda', 'uset', 'Pset', 'Qset', 'Iset', 'Xd', 'alpha_set', 'gamma_set', 'nntap', 'alphamin', 'alphamax', 'gammamin', 'gammamax', 'gammamindyn', 'nt2ag', 'krelax', 'dutap', 'udctapset', 'usetmin', 'usetmax', 'uminp', 'Rdroop', 'Im', 'Rdce', 'Kpphi', 'Kpart', 'GPSlat', 'GPSlon', 'uBlock', 'gnrl_modif', 'appr_modif', 'cimRdfId', 'desc', 'root_id', 'typ_id', 'busac', 'busdp', 'busdm', 'doc_id', 'pOwner', 'pOperator', 'pctrl', 'phvdclcc', 'phmc', 'p_exttransf', 'p_b1phiu', 'p_b2phiu', 'p_pmeas', "raw_pfd_payload")
    element_type = "ElmRec"
    properties_list = [
        DgsProperty("ID", "a:40", "ID", py_name="ID"),
        DgsProperty("fold_id", "p", "fold_id", py_name="fold_id"),
        DgsProperty("loc_name", "a:80", "loc_name", py_name="loc_name"),
        DgsProperty("chr_name", "a:40", "chr_name", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "for_name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "dat_src", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "gnrl_modby", py_name="gnrl_modby"),
        DgsProperty("sernum", "a:40", "sernum", py_name="sernum"),
        DgsProperty("commissionDate", "a:21", "commissionDate", py_name="commissionDate"),
        DgsProperty("appr_modby", "a:80", "appr_modby", py_name="appr_modby"),
        DgsProperty("mode", "a:2", "mode", py_name="mode"),
        DgsProperty("bstp", "a:6", "bstp", py_name="bstp"),
        DgsProperty("iSchemeStatus", "i", "iSchemeStatus", py_name="iSchemeStatus"),
        DgsProperty("outserv", "i", "outserv", py_name="outserv"),
        DgsProperty("iZoneBus", "i", "iZoneBus", py_name="iZoneBus"),
        DgsProperty("iAreaBus", "i", "iAreaBus", py_name="iAreaBus"),
        DgsProperty("iAcNetLoc", "i", "iAcNetLoc", py_name="iAcNetLoc"),
        DgsProperty("iRecModel", "i", "iRecModel", py_name="iRecModel"),
        DgsProperty("constr", "i", "constr", py_name="constr"),
        DgsProperty("appr_status", "i", "appr_status", py_name="appr_status"),
        DgsProperty("ntrcn", "i", "ntrcn", py_name="ntrcn"),
        DgsProperty("ntrcnhvdc", "i", "ntrcnhvdc", py_name="ntrcnhvdc"),
        DgsProperty("ntrcnextrafo", "i", "ntrcnextrafo", py_name="ntrcnextrafo"),
        DgsProperty("alphacn", "i", "alphacn", py_name="alphacn"),
        DgsProperty("iopt_hvdc", "i", "iopt_hvdc", py_name="iopt_hvdc"),
        DgsProperty("icurref", "i", "icurref", py_name="icurref"),
        DgsProperty("i_int", "i", "i_int", py_name="i_int"),
        DgsProperty("maxorder", "i", "maxorder", py_name="maxorder"),
        DgsProperty("i_cv", "i", "i_cv", py_name="i_cv"),
        DgsProperty("gammaMode", "i", "gammaMode", py_name="gammaMode"),
        DgsProperty("psetloc", "i", "psetloc", py_name="psetloc"),
        DgsProperty("Bnum", "i", "Bnum", py_name="Bnum"),
        DgsProperty("iExtCtrlNode", "i", "iExtCtrlNode", py_name="iExtCtrlNode"),
        DgsProperty("iAstabint", "i", "iAstabint", py_name="iAstabint"),
        DgsProperty("gammaminCtrl", "i", "gammaminCtrl", py_name="gammaminCtrl"),
        DgsProperty("iHighDCCur", "i", "iHighDCCur", py_name="iHighDCCur"),
        DgsProperty("iPphidrp", "i", "iPphidrp", py_name="iPphidrp"),
        DgsProperty("considerPset", "i", "considerPset", py_name="considerPset"),
        DgsProperty("iPpart", "i", "iPpart", py_name="iPpart"),
        DgsProperty("iconfed", "i", "iconfed", py_name="iconfed"),
        DgsProperty("shcBlock", "i", "shcBlock", py_name="shcBlock"),
        DgsProperty("shcContrib", "i", "shcContrib", py_name="shcContrib"),
        DgsProperty("volfac", "r", "volfac", py_name="volfac"),
        DgsProperty("volfacmin", "r", "volfacmin", py_name="volfacmin"),
        DgsProperty("comres", "r", "comres", py_name="comres"),
        DgsProperty("comrea", "r", "comrea", py_name="comrea"),
        DgsProperty("Racmin", "r", "Racmin", py_name="Racmin"),
        DgsProperty("Xacmin", "r", "Xacmin", py_name="Xacmin"),
        DgsProperty("Racmax", "r", "Racmax", py_name="Racmax"),
        DgsProperty("Xacmax", "r", "Xacmax", py_name="Xacmax"),
        DgsProperty("idcAmplFactor", "r", "idcAmplFactor", py_name="idcAmplFactor"),
        DgsProperty("curlimit", "r", "curlimit", py_name="curlimit"),
        DgsProperty("eda", "r", "eda", py_name="eda"),
        DgsProperty("uset", "r", "uset", py_name="uset"),
        DgsProperty("Pset", "r", "Pset", py_name="Pset"),
        DgsProperty("Qset", "r", "Qset", py_name="Qset"),
        DgsProperty("Iset", "r", "Iset", py_name="Iset"),
        DgsProperty("Xd", "r", "Xd", py_name="Xd"),
        DgsProperty("alpha_set", "r", "alpha_set", py_name="alpha_set"),
        DgsProperty("gamma_set", "r", "gamma_set", py_name="gamma_set"),
        DgsProperty("nntap", "r", "nntap", py_name="nntap"),
        DgsProperty("alphamin", "r", "alphamin", py_name="alphamin"),
        DgsProperty("alphamax", "r", "alphamax", py_name="alphamax"),
        DgsProperty("gammamin", "r", "gammamin", py_name="gammamin"),
        DgsProperty("gammamax", "r", "gammamax", py_name="gammamax"),
        DgsProperty("gammamindyn", "r", "gammamindyn", py_name="gammamindyn"),
        DgsProperty("nt2ag", "r", "nt2ag", py_name="nt2ag"),
        DgsProperty("krelax", "r", "krelax", py_name="krelax"),
        DgsProperty("dutap", "r", "dutap", py_name="dutap"),
        DgsProperty("udctapset", "r", "udctapset", py_name="udctapset"),
        DgsProperty("usetmin", "r", "usetmin", py_name="usetmin"),
        DgsProperty("usetmax", "r", "usetmax", py_name="usetmax"),
        DgsProperty("uminp", "r", "uminp", py_name="uminp"),
        DgsProperty("Rdroop", "r", "Rdroop", py_name="Rdroop"),
        DgsProperty("Im", "r", "Im", py_name="Im"),
        DgsProperty("Rdce", "r", "Rdce", py_name="Rdce"),
        DgsProperty("Kpphi", "r", "Kpphi", py_name="Kpphi"),
        DgsProperty("Kpart", "r", "Kpart", py_name="Kpart"),
        DgsProperty("GPSlat", "r", "GPSlat", py_name="GPSlat"),
        DgsProperty("GPSlon", "r", "GPSlon", py_name="GPSlon"),
        DgsProperty("uBlock", "r", "uBlock", py_name="uBlock"),
        DgsProperty("gnrl_modif", "i", "gnrl_modif", py_name="gnrl_modif"),
        DgsProperty("appr_modif", "i", "appr_modif", py_name="appr_modif"),
        DgsProperty("cimRdfId", "a:2048", "cimRdfId", py_name="cimRdfId"),
        DgsProperty("desc", "a:2048", "desc", py_name="desc"),
        DgsProperty("root_id", "p", "root_id", py_name="root_id"),
        DgsProperty("typ_id", "p", "typ_id", py_name="typ_id"),
        DgsProperty("busac", "p", "busac", py_name="busac"),
        DgsProperty("busdp", "p", "busdp", py_name="busdp"),
        DgsProperty("busdm", "p", "busdm", py_name="busdm"),
        DgsProperty("doc_id", "p", "doc_id", py_name="doc_id"),
        DgsProperty("pOwner", "p", "pOwner", py_name="pOwner"),
        DgsProperty("pOperator", "p", "pOperator", py_name="pOperator"),
        DgsProperty("pctrl", "p", "pctrl", py_name="pctrl"),
        DgsProperty("phvdclcc", "p", "phvdclcc", py_name="phvdclcc"),
        DgsProperty("phmc", "p", "phmc", py_name="phmc"),
        DgsProperty("p_exttransf", "p", "p_exttransf", py_name="p_exttransf"),
        DgsProperty("p_b1phiu", "p", "p_b1phiu", py_name="p_b1phiu"),
        DgsProperty("p_b2phiu", "p", "p_b2phiu", py_name="p_b2phiu"),
        DgsProperty("p_pmeas", "p", "p_pmeas", py_name="p_pmeas"),
    ]

    def __init__(self) -> None:
        """Initialize source fields.

        :return: None.
        """
        self.ID: str = ""
        self.fold_id: str | None = None
        self.loc_name: str = ""
        self.chr_name: str = ""
        self.for_name: str = ""
        self.dat_src: str = ""
        self.gnrl_modby: str = ""
        self.sernum: str = ""
        self.commissionDate: str = ""
        self.appr_modby: str = ""
        self.mode: str = ""
        self.bstp: str = ""
        self.iSchemeStatus: int = 0
        self.outserv: int = 0
        self.iZoneBus: int = 0
        self.iAreaBus: int = 0
        self.iAcNetLoc: int = 0
        self.iRecModel: int = 0
        self.constr: int = 0
        self.appr_status: int = 0
        self.ntrcn: int = 0
        self.ntrcnhvdc: int = 0
        self.ntrcnextrafo: int = 0
        self.alphacn: int = 0
        self.iopt_hvdc: int = 0
        self.icurref: int = 0
        self.i_int: int = 0
        self.maxorder: int = 0
        self.i_cv: int = 0
        self.gammaMode: int = 0
        self.psetloc: int = 0
        self.Bnum: int = 0
        self.iExtCtrlNode: int = 0
        self.iAstabint: int = 0
        self.gammaminCtrl: int = 0
        self.iHighDCCur: int = 0
        self.iPphidrp: int = 0
        self.considerPset: int = 0
        self.iPpart: int = 0
        self.iconfed: int = 0
        self.shcBlock: int = 0
        self.shcContrib: int = 0
        self.volfac: float = 0.0
        self.volfacmin: float = 0.0
        self.comres: float = 0.0
        self.comrea: float = 0.0
        self.Racmin: float = 0.0
        self.Xacmin: float = 0.0
        self.Racmax: float = 0.0
        self.Xacmax: float = 0.0
        self.idcAmplFactor: float = 0.0
        self.curlimit: float = 0.0
        self.eda: float = 0.0
        self.uset: float = 0.0
        self.Pset: float = 0.0
        self.Qset: float = 0.0
        self.Iset: float = 0.0
        self.Xd: float = 0.0
        self.alpha_set: float = 0.0
        self.gamma_set: float = 0.0
        self.nntap: float = 0.0
        self.alphamin: float = 0.0
        self.alphamax: float = 0.0
        self.gammamin: float = 0.0
        self.gammamax: float = 0.0
        self.gammamindyn: float = 0.0
        self.nt2ag: float = 0.0
        self.krelax: float = 0.0
        self.dutap: float = 0.0
        self.udctapset: float = 0.0
        self.usetmin: float = 0.0
        self.usetmax: float = 0.0
        self.uminp: float = 0.0
        self.Rdroop: float = 0.0
        self.Im: float = 0.0
        self.Rdce: float = 0.0
        self.Kpphi: float = 0.0
        self.Kpart: float = 0.0
        self.GPSlat: float = 0.0
        self.GPSlon: float = 0.0
        self.uBlock: float = 0.0
        self.gnrl_modif: int = 0
        self.appr_modif: int = 0
        self.cimRdfId: str = ""
        self.desc: str = ""
        self.root_id: str | None = None
        self.typ_id: str | None = None
        self.busac: str | None = None
        self.busdp: str | None = None
        self.busdm: str | None = None
        self.doc_id: str | None = None
        self.pOwner: str | None = None
        self.pOperator: str | None = None
        self.pctrl: str | None = None
        self.phvdclcc: str | None = None
        self.phmc: str | None = None
        self.p_exttransf: str | None = None
        self.p_b1phiu: str | None = None
        self.p_b2phiu: str | None = None
        self.p_pmeas: str | None = None
        self.raw_pfd_payload: bytes | None = None

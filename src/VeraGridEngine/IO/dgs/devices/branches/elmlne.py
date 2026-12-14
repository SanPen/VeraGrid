# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsexactoptionalproperty import DgsExactOptionalProperty
from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty

from typing import Any, Dict, List


from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement
from VeraGridEngine.IO.dgs.devices._parsing import bounded_dgs_matrix_columns, parse_dgs_bounded_float_vector, parse_dgs_real_matrix, split_dgs_line



class ElmLne(DGSElement):
    pfd_vector_names = ('pz1', 'zz1', 'pz0', 'zz0', 'pz2', 'zz2', 'pa1', 'za1', 'pa0', 'za0', 'pa2', 'za2', 'polesY_Re', 'polesY_Im', 'resY_Re', 'resY_Im', 'polesA_Re', 'polesA_Im', 'resA_Re', 'resA_Im', 'delayIdx', 'summandDelayIdx', 'grpPoles', 'adc', 'adcFR', 'pys', 'pa', 'pTa', 'Rsvec', 'Lsvec')
    __slots__ = (
        "R1", "X1", "G1", "B1", "R0", "X0", "G0", "B0",
        "ID",
        "loc_name",
        "fold_id",
        "typ_id",
        "dline",
        "chr_name",
        "fline",
        "outserv",
        "pStoch",
        "pRating",
        "for_name",
        "GPScoords_SIZEROW",
        "GPScoords_SIZECOL",
        "GPScoords",
        "tmat",
        "tmat_SIZECOL",
        "nlnum",
        "inAir",
        "i_dist",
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
        "iZoneBus",
        "iAreaBus",
        "lossAssign",
        "nlsim",
        "ishclne",
        "ktrto",
        "earthReturn",
        "i_model",
        "i_const_rms",
        "lossModel_rms",
        "lossModel_emt",
        "iopt_tem",
        "iopt_tem_rms",
        "disp_col",
        "disp_row",
        "iterVFY",
        "iterVFA",
        "polesVFY",
        "polesVFA",
        "outputPoles",
        "dcCorr",
        "useDCcorr",
        "tuneDelays",
        "methodVFY",
        "methodVFA",
        "fd_model",
        "internalDataLayout",
        "constr",
        "appr_status",
        "NrCust",
        "i_ldlv",
        "iperfect",
        "iOPFCload",
        "isConstrLoading",
        "isMaxLoadSoftNlin",
        "allowOutDistFacFilt",
        "allowMarginFilt",
        "allowCntConstrFilt",
        "isSepCntConstrType",
        "cntConstrType",
        "isSepCntMaxAllowedLoading",
        "isAllowCurativeCtrl",
        "isConstrLoadingPlacement",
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
        "boltResOn",
        "forTrainSim",
        "freqDepPiModel",
        "numStates",
        "modelPiSec",
        "fittingMethod",
        "numPiSec",
        "Top",
        "fshcloc",
        "Imaxlim",
        "sagCir",
        "sagGnd",
        "rearth",
        "gshunt",
        "maxResPoleRatioY",
        "maxResPoleRatioA",
        "maxload",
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
        "thick_d",
        "dist_a",
        "qurs_A",
        "kz1",
        "kz0",
        "kz2",
        "ka1",
        "a1dc",
        "Ta1",
        "ka0",
        "a0dc",
        "Ta0",
        "ka2",
        "a2dc",
        "Ta2",
        "fmin",
        "fmax",
        "ftau",
        "tolBode",
        "ftau_rms",
        "maxErrVFY",
        "maxErrVFA",
        "stMarginY",
        "stMarginA",
        "scalingFacSoftConstrOpf",
        "scalingFacSoftConstrCost",
        "cntMaxAllowedLoading",
        "dpl1",
        "dpl2",
        "dpl3",
        "dpl4",
        "dpl5",
        "gnrl_modif",
        "appr_modif",
        "bus1",
        "bus2",
        "pCondCir",
        "pCondGnd",
        "pCondN",
        "doc_id",
        "pOwner",
        "pOperator",
        "pMeteo",
        "root_id",
        "cimRdfId",
        "desc",
        "pfd_vectors",
    )
    element_type = 'ElmLne'
    properties_list = [
        DgsProperty('R1', 'r', 'Native total line R1 (Ohm)', py_name='R1', optional=True),
        DgsProperty('X1', 'r', 'Native total line X1 (Ohm)', py_name='X1', optional=True),
        DgsProperty('G1', 'r', 'Native total line G1 (microSiemens)', py_name='G1', optional=True),
        DgsProperty('B1', 'r', 'Native total line B1 (microSiemens)', py_name='B1', optional=True),
        DgsProperty('R0', 'r', 'Native total line R0 (Ohm)', py_name='R0', optional=True),
        DgsProperty('X0', 'r', 'Native total line X0 (Ohm)', py_name='X0', optional=True),
        DgsProperty('G0', 'r', 'Native total line G0 (microSiemens)', py_name='G0', optional=True),
        DgsProperty('B0', 'r', 'Native total line B0 (microSiemens)', py_name='B0', optional=True),

        DgsProperty('ID', 'a:40', 'Unique identifier for DGS file', py_name='ID'),
        DgsProperty('loc_name', 'a:40', 'Name', py_name='loc_name'),
        DgsProperty('fold_id', 'p', 'In Folder', py_name='fold_id'),
        DgsProperty('typ_id', 'p', 'Type in TypLne', py_name='typ_id'),
        DgsProperty('dline', 'r', 'Line Length in km', py_name='dline'),
        DgsProperty('chr_name', 'a:20', 'Characteristic Name', py_name='chr_name'),
        DgsProperty('fline', 'r', 'Derating factor', py_name='fline'),
        DgsProperty('outserv', 'i', 'Out of Service', py_name='outserv'),
        DgsProperty('pStoch', 'p', 'Reference to Stochastic Model', py_name='pStoch'),
        DgsProperty('pRating', 'p', 'Thermal rating table', py_name='pRating', optional=True),
        DgsProperty('for_name', 'a:50', 'Foreign Key', py_name='for_name'),
        DgsProperty('GPScoords:SIZEROW', 'i', 'Number of Stored GPS Coordinate Rows', py_name='GPScoords_SIZEROW'),
        DgsProperty('GPScoords:SIZECOL', 'i', 'Number of Stored GPS Coordinate Columns', py_name='GPScoords_SIZECOL'),
        DgsProperty('nlnum', 'i', 'Number of Parallel Line Systems', py_name='nlnum'),
        DgsProperty('inAir', 'i', 'Installation Flag: In Air: Underground/Other', py_name='inAir'),
        DgsProperty('i_dist', 'i', 'Distributed-parameter line model enabled', py_name='i_dist', optional=True),
        DgsExactOptionalProperty("dat_src", "a:6", "Stored ElmLne field dat_src", py_name="dat_src", optional=True),
        DgsExactOptionalProperty("gnrl_modby", "a:80", "Stored ElmLne field gnrl_modby", py_name="gnrl_modby", optional=True),
        DgsExactOptionalProperty("sernum", "a:40", "Stored ElmLne field sernum", py_name="sernum", optional=True),
        DgsExactOptionalProperty("commissionDate", "a:21", "Stored ElmLne field commissionDate", py_name="commissionDate", optional=True),
        DgsExactOptionalProperty("appr_modby", "a:80", "Stored ElmLne field appr_modby", py_name="appr_modby", optional=True),
        DgsExactOptionalProperty("cmethChr", "a:6", "Stored ElmLne field cmethChr", py_name="cmethChr", optional=True),
        DgsExactOptionalProperty("cmethChrVde", "a:6", "Stored ElmLne field cmethChrVde", py_name="cmethChrVde", optional=True),
        DgsExactOptionalProperty("cmethChrBs", "a:6", "Stored ElmLne field cmethChrBs", py_name="cmethChrBs", optional=True),
        DgsExactOptionalProperty("cmethChrNfc", "a:6", "Stored ElmLne field cmethChrNfc", py_name="cmethChrNfc", optional=True),
        DgsExactOptionalProperty("cmethChrNfcmv", "a:6", "Stored ElmLne field cmethChrNfcmv", py_name="cmethChrNfcmv", optional=True),
        DgsExactOptionalProperty("cmeth", "a:6", "Stored ElmLne field cmeth", py_name="cmeth", optional=True),
        DgsExactOptionalProperty("meth", "a:6", "Stored ElmLne field meth", py_name="meth", optional=True),
        DgsExactOptionalProperty("meth_vde", "a:6", "Stored ElmLne field meth_vde", py_name="meth_vde", optional=True),
        DgsExactOptionalProperty("meth_bs", "a:6", "Stored ElmLne field meth_bs", py_name="meth_bs", optional=True),
        DgsExactOptionalProperty("meth_nfc", "a:6", "Stored ElmLne field meth_nfc", py_name="meth_nfc", optional=True),
        DgsExactOptionalProperty("meth_nfcmv", "a:6", "Stored ElmLne field meth_nfcmv", py_name="meth_nfcmv", optional=True),
        DgsExactOptionalProperty("iopt_dir", "a:6", "Stored ElmLne field iopt_dir", py_name="iopt_dir", optional=True),
        DgsExactOptionalProperty("iopt_ord", "a:6", "Stored ElmLne field iopt_ord", py_name="iopt_ord", optional=True),
        DgsExactOptionalProperty("iSchemeStatus", "i", "Stored ElmLne field iSchemeStatus", py_name="iSchemeStatus", optional=True),
        DgsExactOptionalProperty("iZoneBus", "i", "Stored ElmLne field iZoneBus", py_name="iZoneBus", optional=True),
        DgsExactOptionalProperty("iAreaBus", "i", "Stored ElmLne field iAreaBus", py_name="iAreaBus", optional=True),
        DgsExactOptionalProperty("lossAssign", "i", "Stored ElmLne field lossAssign", py_name="lossAssign", optional=True),
        DgsExactOptionalProperty("nlsim", "i", "Stored ElmLne field nlsim", py_name="nlsim", optional=True),
        DgsExactOptionalProperty("ishclne", "i", "Stored ElmLne field ishclne", py_name="ishclne", optional=True),
        DgsExactOptionalProperty("ktrto", "i", "Stored ElmLne field ktrto", py_name="ktrto", optional=True),
        DgsExactOptionalProperty("earthReturn", "i", "Stored ElmLne field earthReturn", py_name="earthReturn", optional=True),
        DgsExactOptionalProperty("i_model", "i", "Stored ElmLne field i_model", py_name="i_model", optional=True),
        DgsExactOptionalProperty("i_const_rms", "i", "Stored ElmLne field i_const_rms", py_name="i_const_rms", optional=True),
        DgsExactOptionalProperty("lossModel_rms", "i", "Stored ElmLne field lossModel_rms", py_name="lossModel_rms", optional=True),
        DgsExactOptionalProperty("lossModel_emt", "i", "Stored ElmLne field lossModel_emt", py_name="lossModel_emt", optional=True),
        DgsExactOptionalProperty("iopt_tem", "i", "Stored ElmLne field iopt_tem", py_name="iopt_tem", optional=True),
        DgsExactOptionalProperty("iopt_tem_rms", "i", "Stored ElmLne field iopt_tem_rms", py_name="iopt_tem_rms", optional=True),
        DgsExactOptionalProperty("disp_col", "i", "Stored ElmLne field disp_col", py_name="disp_col", optional=True),
        DgsExactOptionalProperty("disp_row", "i", "Stored ElmLne field disp_row", py_name="disp_row", optional=True),
        DgsExactOptionalProperty("iterVFY", "i", "Stored ElmLne field iterVFY", py_name="iterVFY", optional=True),
        DgsExactOptionalProperty("iterVFA", "i", "Stored ElmLne field iterVFA", py_name="iterVFA", optional=True),
        DgsExactOptionalProperty("polesVFY", "i", "Stored ElmLne field polesVFY", py_name="polesVFY", optional=True),
        DgsExactOptionalProperty("polesVFA", "i", "Stored ElmLne field polesVFA", py_name="polesVFA", optional=True),
        DgsExactOptionalProperty("outputPoles", "i", "Stored ElmLne field outputPoles", py_name="outputPoles", optional=True),
        DgsExactOptionalProperty("dcCorr", "i", "Stored ElmLne field dcCorr", py_name="dcCorr", optional=True),
        DgsExactOptionalProperty("useDCcorr", "i", "Stored ElmLne field useDCcorr", py_name="useDCcorr", optional=True),
        DgsExactOptionalProperty("tuneDelays", "i", "Stored ElmLne field tuneDelays", py_name="tuneDelays", optional=True),
        DgsExactOptionalProperty("methodVFY", "i", "Stored ElmLne field methodVFY", py_name="methodVFY", optional=True),
        DgsExactOptionalProperty("methodVFA", "i", "Stored ElmLne field methodVFA", py_name="methodVFA", optional=True),
        DgsExactOptionalProperty("fd_model", "i", "Stored ElmLne field fd_model", py_name="fd_model", optional=True),
        DgsExactOptionalProperty("internalDataLayout", "i", "Stored ElmLne field internalDataLayout", py_name="internalDataLayout", optional=True),
        DgsExactOptionalProperty("constr", "i", "Stored ElmLne field constr", py_name="constr", optional=True),
        DgsExactOptionalProperty("appr_status", "i", "Stored ElmLne field appr_status", py_name="appr_status", optional=True),
        DgsExactOptionalProperty("NrCust", "i", "Stored ElmLne field NrCust", py_name="NrCust", optional=True),
        DgsExactOptionalProperty("i_ldlv", "i", "Stored ElmLne field i_ldlv", py_name="i_ldlv", optional=True),
        DgsExactOptionalProperty("iperfect", "i", "Stored ElmLne field iperfect", py_name="iperfect", optional=True),
        DgsExactOptionalProperty("iOPFCload", "i", "Stored ElmLne field iOPFCload", py_name="iOPFCload", optional=True),
        DgsExactOptionalProperty("isConstrLoading", "i", "Stored ElmLne field isConstrLoading", py_name="isConstrLoading", optional=True),
        DgsExactOptionalProperty("isMaxLoadSoftNlin", "i", "Stored ElmLne field isMaxLoadSoftNlin", py_name="isMaxLoadSoftNlin", optional=True),
        DgsExactOptionalProperty("allowOutDistFacFilt", "i", "Stored ElmLne field allowOutDistFacFilt", py_name="allowOutDistFacFilt", optional=True),
        DgsExactOptionalProperty("allowMarginFilt", "i", "Stored ElmLne field allowMarginFilt", py_name="allowMarginFilt", optional=True),
        DgsExactOptionalProperty("allowCntConstrFilt", "i", "Stored ElmLne field allowCntConstrFilt", py_name="allowCntConstrFilt", optional=True),
        DgsExactOptionalProperty("isSepCntConstrType", "i", "Stored ElmLne field isSepCntConstrType", py_name="isSepCntConstrType", optional=True),
        DgsExactOptionalProperty("cntConstrType", "i", "Stored ElmLne field cntConstrType", py_name="cntConstrType", optional=True),
        DgsExactOptionalProperty("isSepCntMaxAllowedLoading", "i", "Stored ElmLne field isSepCntMaxAllowedLoading", py_name="isSepCntMaxAllowedLoading", optional=True),
        DgsExactOptionalProperty("isAllowCurativeCtrl", "i", "Stored ElmLne field isAllowCurativeCtrl", py_name="isAllowCurativeCtrl", optional=True),
        DgsExactOptionalProperty("isConstrLoadingPlacement", "i", "Stored ElmLne field isConstrLoadingPlacement", py_name="isConstrLoadingPlacement", optional=True),
        DgsExactOptionalProperty("dryingoutavoid", "i", "Stored ElmLne field dryingoutavoid", py_name="dryingoutavoid", optional=True),
        DgsExactOptionalProperty("iopt_engine", "i", "Stored ElmLne field iopt_engine", py_name="iopt_engine", optional=True),
        DgsExactOptionalProperty("iopt_turns", "i", "Stored ElmLne field iopt_turns", py_name="iopt_turns", optional=True),
        DgsExactOptionalProperty("iSpecLoc", "i", "Stored ElmLne field iSpecLoc", py_name="iSpecLoc", optional=True),
        DgsExactOptionalProperty("v2dratiovde", "i", "Stored ElmLne field v2dratiovde", py_name="v2dratiovde", optional=True),
        DgsExactOptionalProperty("v2dratiodctvde", "i", "Stored ElmLne field v2dratiodctvde", py_name="v2dratiodctvde", optional=True),
        DgsExactOptionalProperty("v2dratioIec", "i", "Stored ElmLne field v2dratioIec", py_name="v2dratioIec", optional=True),
        DgsExactOptionalProperty("v2dratiodctIec", "i", "Stored ElmLne field v2dratiodctIec", py_name="v2dratiodctIec", optional=True),
        DgsExactOptionalProperty("surfdist", "i", "Stored ElmLne field surfdist", py_name="surfdist", optional=True),
        DgsExactOptionalProperty("surfdistIec", "i", "Stored ElmLne field surfdistIec", py_name="surfdistIec", optional=True),
        DgsExactOptionalProperty("layingArr", "i", "Stored ElmLne field layingArr", py_name="layingArr", optional=True),
        DgsExactOptionalProperty("layingArr502", "i", "Stored ElmLne field layingArr502", py_name="layingArr502", optional=True),
        DgsExactOptionalProperty("arrangevde", "i", "Stored ElmLne field arrangevde", py_name="arrangevde", optional=True),
        DgsExactOptionalProperty("formatvde", "i", "Stored ElmLne field formatvde", py_name="formatvde", optional=True),
        DgsExactOptionalProperty("npara", "i", "Stored ElmLne field npara", py_name="npara", optional=True),
        DgsExactOptionalProperty("icond", "i", "Stored ElmLne field icond", py_name="icond", optional=True),
        DgsExactOptionalProperty("asys", "i", "Stored ElmLne field asys", py_name="asys", optional=True),
        DgsExactOptionalProperty("cbusage", "i", "Stored ElmLne field cbusage", py_name="cbusage", optional=True),
        DgsExactOptionalProperty("cabspacing", "i", "Stored ElmLne field cabspacing", py_name="cabspacing", optional=True),
        DgsExactOptionalProperty("iecspacing", "i", "Stored ElmLne field iecspacing", py_name="iecspacing", optional=True),
        DgsExactOptionalProperty("trays", "i", "Stored ElmLne field trays", py_name="trays", optional=True),
        DgsExactOptionalProperty("ducts", "i", "Stored ElmLne field ducts", py_name="ducts", optional=True),
        DgsExactOptionalProperty("vducts", "i", "Stored ElmLne field vducts", py_name="vducts", optional=True),
        DgsExactOptionalProperty("hducts", "i", "Stored ElmLne field hducts", py_name="hducts", optional=True),
        DgsExactOptionalProperty("induct", "i", "Stored ElmLne field induct", py_name="induct", optional=True),
        DgsExactOptionalProperty("specBurialCnfg", "i", "Stored ElmLne field specBurialCnfg", py_name="specBurialCnfg", optional=True),
        DgsExactOptionalProperty("iopt_grp", "i", "Stored ElmLne field iopt_grp", py_name="iopt_grp", optional=True),
        DgsExactOptionalProperty("iopt_laid", "i", "Stored ElmLne field iopt_laid", py_name="iopt_laid", optional=True),
        DgsExactOptionalProperty("soiltyp", "i", "Stored ElmLne field soiltyp", py_name="soiltyp", optional=True),
        DgsExactOptionalProperty("maxPara", "i", "Stored ElmLne field maxPara", py_name="maxPara", optional=True),
        DgsExactOptionalProperty("cb_expsun", "i", "Stored ElmLne field cb_expsun", py_name="cb_expsun", optional=True),
        DgsExactOptionalProperty("protCheck", "i", "Stored ElmLne field protCheck", py_name="protCheck", optional=True),
        DgsExactOptionalProperty("specUseVde", "i", "Stored ElmLne field specUseVde", py_name="specUseVde", optional=True),
        DgsExactOptionalProperty("specLayVde", "i", "Stored ElmLne field specLayVde", py_name="specLayVde", optional=True),
        DgsExactOptionalProperty("homeDevices", "i", "Stored ElmLne field homeDevices", py_name="homeDevices", optional=True),
        DgsExactOptionalProperty("spdED", "i", "Stored ElmLne field spdED", py_name="spdED", optional=True),
        DgsExactOptionalProperty("boltResOn", "i", "Stored ElmLne field boltResOn", py_name="boltResOn", optional=True),
        DgsExactOptionalProperty("forTrainSim", "i", "Stored ElmLne field forTrainSim", py_name="forTrainSim", optional=True),
        DgsExactOptionalProperty("freqDepPiModel", "i", "Stored ElmLne field freqDepPiModel", py_name="freqDepPiModel", optional=True),
        DgsExactOptionalProperty("numStates", "i", "Stored ElmLne field numStates", py_name="numStates", optional=True),
        DgsExactOptionalProperty("modelPiSec", "i", "Stored ElmLne field modelPiSec", py_name="modelPiSec", optional=True),
        DgsExactOptionalProperty("fittingMethod", "i", "Stored ElmLne field fittingMethod", py_name="fittingMethod", optional=True),
        DgsExactOptionalProperty("numPiSec", "i", "Stored ElmLne field numPiSec", py_name="numPiSec", optional=True),
        DgsExactOptionalProperty("Top", "r", "Stored ElmLne field Top", py_name="Top", optional=True),
        DgsExactOptionalProperty("fshcloc", "r", "Stored ElmLne field fshcloc", py_name="fshcloc", optional=True),
        DgsExactOptionalProperty("Imaxlim", "r", "Stored ElmLne field Imaxlim", py_name="Imaxlim", optional=True),
        DgsExactOptionalProperty("sagCir", "r", "Stored ElmLne field sagCir", py_name="sagCir", optional=True),
        DgsExactOptionalProperty("sagGnd", "r", "Stored ElmLne field sagGnd", py_name="sagGnd", optional=True),
        DgsExactOptionalProperty("rearth", "r", "Stored ElmLne field rearth", py_name="rearth", optional=True),
        DgsExactOptionalProperty("gshunt", "r", "Stored ElmLne field gshunt", py_name="gshunt", optional=True),
        DgsExactOptionalProperty("maxResPoleRatioY", "r", "Stored ElmLne field maxResPoleRatioY", py_name="maxResPoleRatioY", optional=True),
        DgsExactOptionalProperty("maxResPoleRatioA", "r", "Stored ElmLne field maxResPoleRatioA", py_name="maxResPoleRatioA", optional=True),
        DgsExactOptionalProperty("maxload", "r", "Stored ElmLne field maxload", py_name="maxload", optional=True),
        DgsExactOptionalProperty("loadfactor", "r", "Stored ElmLne field loadfactor", py_name="loadfactor", optional=True),
        DgsExactOptionalProperty("solar_rad", "r", "Stored ElmLne field solar_rad", py_name="solar_rad", optional=True),
        DgsExactOptionalProperty("windvelocity", "r", "Stored ElmLne field windvelocity", py_name="windvelocity", optional=True),
        DgsExactOptionalProperty("soilThermRes", "r", "Stored ElmLne field soilThermRes", py_name="soilThermRes", optional=True),
        DgsExactOptionalProperty("occupCoeff", "r", "Stored ElmLne field occupCoeff", py_name="occupCoeff", optional=True),
        DgsExactOptionalProperty("alpha", "r", "Stored ElmLne field alpha", py_name="alpha", optional=True),
        DgsExactOptionalProperty("mediumTemp", "r", "Stored ElmLne field mediumTemp", py_name="mediumTemp", optional=True),
        DgsExactOptionalProperty("soilThermResdry", "r", "Stored ElmLne field soilThermResdry", py_name="soilThermResdry", optional=True),
        DgsExactOptionalProperty("thetaX", "r", "Stored ElmLne field thetaX", py_name="thetaX", optional=True),
        DgsExactOptionalProperty("thd", "r", "Stored ElmLne field thd", py_name="thd", optional=True),
        DgsExactOptionalProperty("fctlne", "r", "Stored ElmLne field fctlne", py_name="fctlne", optional=True),
        DgsExactOptionalProperty("temp_env", "r", "Stored ElmLne field temp_env", py_name="temp_env", optional=True),
        DgsExactOptionalProperty("fk2", "r", "Stored ElmLne field fk2", py_name="fk2", optional=True),
        DgsExactOptionalProperty("cbsp", "r", "Stored ElmLne field cbsp", py_name="cbsp", optional=True),
        DgsExactOptionalProperty("cbk2", "r", "Stored ElmLne field cbk2", py_name="cbk2", optional=True),
        DgsExactOptionalProperty("if_depth", "r", "Stored ElmLne field if_depth", py_name="if_depth", optional=True),
        DgsExactOptionalProperty("installCost", "r", "Stored ElmLne field installCost", py_name="installCost", optional=True),
        DgsExactOptionalProperty("userDefCur", "r", "Stored ElmLne field userDefCur", py_name="userDefCur", optional=True),
        DgsExactOptionalProperty("userDefPF", "r", "Stored ElmLne field userDefPF", py_name="userDefPF", optional=True),
        DgsExactOptionalProperty("tripTime", "r", "Stored ElmLne field tripTime", py_name="tripTime", optional=True),
        DgsExactOptionalProperty("esdED", "r", "Stored ElmLne field esdED", py_name="esdED", optional=True),
        DgsExactOptionalProperty("thick_d", "r", "Stored ElmLne field thick_d", py_name="thick_d", optional=True),
        DgsExactOptionalProperty("dist_a", "r", "Stored ElmLne field dist_a", py_name="dist_a", optional=True),
        DgsExactOptionalProperty("qurs_A", "r", "Stored ElmLne field qurs_A", py_name="qurs_A", optional=True),
        DgsExactOptionalProperty("kz1", "r", "Stored ElmLne field kz1", py_name="kz1", optional=True),
        DgsExactOptionalProperty("kz0", "r", "Stored ElmLne field kz0", py_name="kz0", optional=True),
        DgsExactOptionalProperty("kz2", "r", "Stored ElmLne field kz2", py_name="kz2", optional=True),
        DgsExactOptionalProperty("ka1", "r", "Stored ElmLne field ka1", py_name="ka1", optional=True),
        DgsExactOptionalProperty("a1dc", "r", "Stored ElmLne field a1dc", py_name="a1dc", optional=True),
        DgsExactOptionalProperty("Ta1", "r", "Stored ElmLne field Ta1", py_name="Ta1", optional=True),
        DgsExactOptionalProperty("ka0", "r", "Stored ElmLne field ka0", py_name="ka0", optional=True),
        DgsExactOptionalProperty("a0dc", "r", "Stored ElmLne field a0dc", py_name="a0dc", optional=True),
        DgsExactOptionalProperty("Ta0", "r", "Stored ElmLne field Ta0", py_name="Ta0", optional=True),
        DgsExactOptionalProperty("ka2", "r", "Stored ElmLne field ka2", py_name="ka2", optional=True),
        DgsExactOptionalProperty("a2dc", "r", "Stored ElmLne field a2dc", py_name="a2dc", optional=True),
        DgsExactOptionalProperty("Ta2", "r", "Stored ElmLne field Ta2", py_name="Ta2", optional=True),
        DgsExactOptionalProperty("fmin", "r", "Stored ElmLne field fmin", py_name="fmin", optional=True),
        DgsExactOptionalProperty("fmax", "r", "Stored ElmLne field fmax", py_name="fmax", optional=True),
        DgsExactOptionalProperty("ftau", "r", "Stored ElmLne field ftau", py_name="ftau", optional=True),
        DgsExactOptionalProperty("tolBode", "r", "Stored ElmLne field tolBode", py_name="tolBode", optional=True),
        DgsExactOptionalProperty("ftau_rms", "r", "Stored ElmLne field ftau_rms", py_name="ftau_rms", optional=True),
        DgsExactOptionalProperty("maxErrVFY", "r", "Stored ElmLne field maxErrVFY", py_name="maxErrVFY", optional=True),
        DgsExactOptionalProperty("maxErrVFA", "r", "Stored ElmLne field maxErrVFA", py_name="maxErrVFA", optional=True),
        DgsExactOptionalProperty("stMarginY", "r", "Stored ElmLne field stMarginY", py_name="stMarginY", optional=True),
        DgsExactOptionalProperty("stMarginA", "r", "Stored ElmLne field stMarginA", py_name="stMarginA", optional=True),
        DgsExactOptionalProperty("scalingFacSoftConstrOpf", "r", "Stored ElmLne field scalingFacSoftConstrOpf", py_name="scalingFacSoftConstrOpf", optional=True),
        DgsExactOptionalProperty("scalingFacSoftConstrCost", "r", "Stored ElmLne field scalingFacSoftConstrCost", py_name="scalingFacSoftConstrCost", optional=True),
        DgsExactOptionalProperty("cntMaxAllowedLoading", "r", "Stored ElmLne field cntMaxAllowedLoading", py_name="cntMaxAllowedLoading", optional=True),
        DgsExactOptionalProperty("dpl1", "r", "Stored ElmLne field dpl1", py_name="dpl1", optional=True),
        DgsExactOptionalProperty("dpl2", "r", "Stored ElmLne field dpl2", py_name="dpl2", optional=True),
        DgsExactOptionalProperty("dpl3", "r", "Stored ElmLne field dpl3", py_name="dpl3", optional=True),
        DgsExactOptionalProperty("dpl4", "r", "Stored ElmLne field dpl4", py_name="dpl4", optional=True),
        DgsExactOptionalProperty("dpl5", "r", "Stored ElmLne field dpl5", py_name="dpl5", optional=True),
        DgsExactOptionalProperty("gnrl_modif", "i", "Stored ElmLne field gnrl_modif", py_name="gnrl_modif", optional=True),
        DgsExactOptionalProperty("appr_modif", "i", "Stored ElmLne field appr_modif", py_name="appr_modif", optional=True),
        DgsProperty("bus1", "p", "Stored ElmLne reference bus1", py_name="bus1", optional=True),
        DgsProperty("bus2", "p", "Stored ElmLne reference bus2", py_name="bus2", optional=True),
        DgsProperty("pCondCir", "p", "Stored ElmLne reference pCondCir", py_name="pCondCir", optional=True),
        DgsProperty("pCondGnd", "p", "Stored ElmLne reference pCondGnd", py_name="pCondGnd", optional=True),
        DgsProperty("pCondN", "p", "Stored ElmLne reference pCondN", py_name="pCondN", optional=True),
        DgsProperty("doc_id", "p", "Stored ElmLne reference doc_id", py_name="doc_id", optional=True),
        DgsProperty("pOwner", "p", "Stored ElmLne reference pOwner", py_name="pOwner", optional=True),
        DgsProperty("pOperator", "p", "Stored ElmLne reference pOperator", py_name="pOperator", optional=True),
        DgsProperty("pMeteo", "p", "Stored ElmLne reference pMeteo", py_name="pMeteo", optional=True),
        DgsProperty("root_id", "p", "Stored ElmLne reference root_id", py_name="root_id", optional=True),
        DgsExactOptionalProperty("cimRdfId", "a:2048", "Stored ElmLne cimRdfId", py_name="cimRdfId", optional=True),
        DgsExactOptionalProperty("desc", "a:2048", "Stored ElmLne desc", py_name="desc", optional=True),
    ]

    def __init__(self) -> None:
        self.R1: float | None = None
        self.X1: float | None = None
        self.G1: float | None = None
        self.B1: float | None = None
        self.R0: float | None = None
        self.X0: float | None = None
        self.G0: float | None = None
        self.B0: float | None = None

        self.ID: str = ""
        self.loc_name: str = ""
        self.fold_id: str = ""
        self.typ_id: str = ""
        self.dline: float = 0.0
        self.chr_name: str = ""
        self.fline: float = 1.0
        self.outserv: int = 0
        self.pStoch: str = ""
        self.pRating: str = ""
        self.for_name: str = ""
        self.GPScoords_SIZEROW: int = 0
        self.GPScoords_SIZECOL: int = 0
        self.GPScoords: List[List[float | None]] = list()
        self.tmat: List[List[float | None]] = list()
        self.tmat_SIZECOL: int = 0
        self.nlnum: int = 1
        self.inAir: int = 0
        self.i_dist: int | None = None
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
        self.iZoneBus: int | None = None
        self.iAreaBus: int | None = None
        self.lossAssign: int | None = None
        self.nlsim: int | None = None
        self.ishclne: int | None = None
        self.ktrto: int | None = None
        self.earthReturn: int | None = None
        self.i_model: int | None = None
        self.i_const_rms: int | None = None
        self.lossModel_rms: int | None = None
        self.lossModel_emt: int | None = None
        self.iopt_tem: int | None = None
        self.iopt_tem_rms: int | None = None
        self.disp_col: int | None = None
        self.disp_row: int | None = None
        self.iterVFY: int | None = None
        self.iterVFA: int | None = None
        self.polesVFY: int | None = None
        self.polesVFA: int | None = None
        self.outputPoles: int | None = None
        self.dcCorr: int | None = None
        self.useDCcorr: int | None = None
        self.tuneDelays: int | None = None
        self.methodVFY: int | None = None
        self.methodVFA: int | None = None
        self.fd_model: int | None = None
        self.internalDataLayout: int | None = None
        self.constr: int | None = None
        self.appr_status: int | None = None
        self.NrCust: int | None = None
        self.i_ldlv: int | None = None
        self.iperfect: int | None = None
        self.iOPFCload: int | None = None
        self.isConstrLoading: int | None = None
        self.isMaxLoadSoftNlin: int | None = None
        self.allowOutDistFacFilt: int | None = None
        self.allowMarginFilt: int | None = None
        self.allowCntConstrFilt: int | None = None
        self.isSepCntConstrType: int | None = None
        self.cntConstrType: int | None = None
        self.isSepCntMaxAllowedLoading: int | None = None
        self.isAllowCurativeCtrl: int | None = None
        self.isConstrLoadingPlacement: int | None = None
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
        self.boltResOn: int | None = None
        self.forTrainSim: int | None = None
        self.freqDepPiModel: int | None = None
        self.numStates: int | None = None
        self.modelPiSec: int | None = None
        self.fittingMethod: int | None = None
        self.numPiSec: int | None = None
        self.Top: float | None = None
        self.fshcloc: float | None = None
        self.Imaxlim: float | None = None
        self.sagCir: float | None = None
        self.sagGnd: float | None = None
        self.rearth: float | None = None
        self.gshunt: float | None = None
        self.maxResPoleRatioY: float | None = None
        self.maxResPoleRatioA: float | None = None
        self.maxload: float | None = None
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
        self.thick_d: float | None = None
        self.dist_a: float | None = None
        self.qurs_A: float | None = None
        self.kz1: float | None = None
        self.kz0: float | None = None
        self.kz2: float | None = None
        self.ka1: float | None = None
        self.a1dc: float | None = None
        self.Ta1: float | None = None
        self.ka0: float | None = None
        self.a0dc: float | None = None
        self.Ta0: float | None = None
        self.ka2: float | None = None
        self.a2dc: float | None = None
        self.Ta2: float | None = None
        self.fmin: float | None = None
        self.fmax: float | None = None
        self.ftau: float | None = None
        self.tolBode: float | None = None
        self.ftau_rms: float | None = None
        self.maxErrVFY: float | None = None
        self.maxErrVFA: float | None = None
        self.stMarginY: float | None = None
        self.stMarginA: float | None = None
        self.scalingFacSoftConstrOpf: float | None = None
        self.scalingFacSoftConstrCost: float | None = None
        self.cntMaxAllowedLoading: float | None = None
        self.dpl1: float | None = None
        self.dpl2: float | None = None
        self.dpl3: float | None = None
        self.dpl4: float | None = None
        self.dpl5: float | None = None
        self.gnrl_modif: int | None = None
        self.appr_modif: int | None = None
        self.bus1: str | None = None
        self.bus2: str | None = None
        self.pCondCir: str | None = None
        self.pCondGnd: str | None = None
        self.pCondN: str | None = None
        self.doc_id: str | None = None
        self.pOwner: str | None = None
        self.pOperator: str | None = None
        self.pMeteo: str | None = None
        self.root_id: str | None = None
        self.cimRdfId: str | None = None
        self.desc: str | None = None
        self.pfd_vectors: dict[str, list[float]] = dict()

    @classmethod
    def parse_line(cls, line: str, header_map: dict[str, int]) -> "ElmLne":
        """Read a line and its exported geographic coordinates.

        :param line: Raw DGS row.
        :param header_map: DGS field-to-column mapping.
        :return: Parsed line.
        """
        obj: ElmLne = super().parse_line(line, header_map)
        parts: List[str] = split_dgs_line(line)
        if "GPScoords:SIZEROW" in header_map:
            obj.GPScoords = parse_dgs_real_matrix(parts, header_map, "GPScoords")
        else:
            pass
        if "tmat:SIZEROW" in header_map:
            obj.tmat = parse_dgs_real_matrix(parts, header_map, "tmat")
            obj.tmat_SIZECOL = bounded_dgs_matrix_columns(parts, header_map, "tmat")
        else:
            pass
        for name in obj.pfd_vector_names:
            if f"{name}:SIZEROW" in header_map:
                obj.pfd_vectors[name] = parse_dgs_bounded_float_vector(parts, header_map, name, len(header_map))
            else:
                pass
        return obj

# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsexactoptionalproperty import DgsExactOptionalProperty
from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty



from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement



class ElmTr3(DGSElement):
    __slots__ = (
        "ID",
        "loc_name",
        "fold_id",
        "typ_id",
        "outserv",
        "nt3nm",
        "n3tap_h",
        "n3tap_m",
        "n3tap_l",
        "chr_name",
        "for_name",
        "i_auto_hl",
        "ictrlside",
        "ntrcn",
        "t3ldc",
        "usetp",
        "usp_low",
        "usp_up",
        "mTaps_SIZEROW",
        "mTaps_SIZECOL",
        "mTaps_0_0",
        "mTaps_0_1",
        "mTaps_0_2",
        "mTaps_0_3",
        "mTaps_0_4",
        "mTaps_0_5",
        "mTaps_0_6",
        "mTaps_0_7",
        "mTaps_1_0",
        "mTaps_1_1",
        "mTaps_1_2",
        "mTaps_1_3",
        "mTaps_1_4",
        "mTaps_1_5",
        "mTaps_1_6",
        "mTaps_1_7",
        "mTaps_2_0",
        "mTaps_2_1",
        "mTaps_2_2",
        "mTaps_2_3",
        "mTaps_2_4",
        "mTaps_2_5",
        "mTaps_2_6",
        "mTaps_2_7",
        "iMeasTap",
        "dat_src",
        "gnrl_modby",
        "imldc",
        "imldc2",
        "sernum",
        "commissionDate",
        "appr_modby",
        "iSchemeStatus",
        "iZoneBus",
        "iAreaBus",
        "lossAssign",
        "ilcph",
        "optaplimit",
        "optapmin_h",
        "optapmax_h",
        "optapmin_m",
        "optapmax_m",
        "optapmin_l",
        "optapmax_l",
        "ntrcn2",
        "ictrlside2",
        "ilcph2",
        "t3ldc2",
        "i_rem",
        "i_rem2",
        "i_cont",
        "i_cont2",
        "uset_mode",
        "iPpart",
        "uset_mode2",
        "iPpart2",
        "ignd_h",
        "ignd_m",
        "ignd_l",
        "iintgnd",
        "i_neuthv",
        "i_neutmv",
        "i_neutlv",
        "i_eahv",
        "i_eamv",
        "i_ealv",
        "i_hvcon",
        "i_mvcon",
        "i_lvcon",
        "iblock",
        "ifc",
        "constr",
        "appr_status",
        "iperfect",
        "i_tapopt_l",
        "i_tapopt_h",
        "i_tapopt_m",
        "i_tapoptCont_l",
        "i_tapoptCont_h",
        "i_tapoptCont_m",
        "ionlyPre",
        "iOPFCload",
        "isCtrlTapLV",
        "isCtrlTapMV",
        "isCtrlTapHV",
        "isCtrlTapHVCont",
        "isCtrlTapMVCont",
        "isCtrlTapLVCont",
        "ctrlUsageHV",
        "curativeLimHV",
        "ctrlUsageMV",
        "curativeLimMV",
        "ctrlUsageLV",
        "curativeLimLV",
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
        "isCtrlTapLVPlacement",
        "isCtrlTapMVPlacement",
        "isCtrlTapHVPlacement",
        "ildc",
        "ildc2",
        "i_tapini_h",
        "i_tapini_m",
        "i_tapini_l",
        "iIntTapCtrl",
        "icomp",
        "icomp2",
        "iTaps",
        "iMeasLoc",
        "iwinding",
        "ifrqft",
        "iansish",
        "drawInr",
        "fr_coldload",
        "iopt_hf",
        "iAstabint",
        "iResFlux",
        "psetp",
        "qsetp",
        "usetp2",
        "psetp2",
        "qsetp2",
        "ratfac_h",
        "ratfac_m",
        "ratfac_l",
        "Tctrl",
        "Kqctrl",
        "Kpctrl",
        "Tctrl2",
        "Kqctrl2",
        "Kpctrl2",
        "psp_up",
        "psp_low",
        "qsp_up",
        "Ptolerance",
        "qsp_low",
        "Kpart",
        "usp_up2",
        "usp_low2",
        "psp_up2",
        "psp_low2",
        "qsp_up2",
        "Ptolerance2",
        "qsp_low2",
        "Kpart2",
        "re0h",
        "re0m",
        "re0l",
        "xe0h",
        "xe0m",
        "xe0l",
        "maxload",
        "Vtolerance",
        "Vtolerance2",
        "Cg_h",
        "Cg_m",
        "Cg_l",
        "Cc1_lh",
        "Cc0_lh",
        "Cc1_hm",
        "Cc0_hm",
        "Cc1_ml",
        "Cc0_ml",
        "availFactor",
        "PsiresA",
        "PsiresB",
        "PsiresC",
        "GPSlat",
        "GPSlon",
        "scalingFacSoftConstrOpf",
        "curativeCosts",
        "scalingFacSoftConstrCost",
        "cntMaxAllowedLoading",
        "penaltyCosts",
        "dpl1",
        "dpl2",
        "dpl3",
        "dpl4",
        "dpl5",
        "gnrl_modif",
        "appr_modif",
        "root_id",
        "bushv",
        "busmv",
        "buslv",
        "bushvn",
        "busmvn",
        "buslvn",
        "p_rem",
        "p_cub",
        "tapctrl",
        "p_rem2",
        "p_cub2",
        "p_pmeas",
        "p_pmeas2",
        "doc_id",
        "pOwner",
        "pOperator",
        "pStoch",
        "pldc",
        "pldc2",
        "pVccurve",
        "pVccurve2",
        "pRating",
        "pRating_h",
        "pRating_m",
        "pRating_l",
        "pMeteo",
    )
    element_type = 'ElmTr3'
    properties_list = [
        DgsProperty('ID', 'a:40', 'Unique identifier for DGS file', py_name='ID'),
        DgsProperty('loc_name', 'a:40', 'Name', py_name='loc_name'),
        DgsProperty('fold_id', 'p', 'In Folder', py_name='fold_id'),
        DgsProperty('typ_id', 'p', 'Type in TypTr3', py_name='typ_id'),
        DgsProperty('outserv', 'i', 'Out of Service', py_name='outserv'),
        DgsProperty('nt3nm', 'i', 'Number of Parallel Transformers', py_name='nt3nm'),
        DgsProperty('n3tap_h', 'i', 'Tap Position at HV Side', py_name='n3tap_h'),
        DgsProperty('n3tap_m', 'i', 'Tap Position at MV Side', py_name='n3tap_m'),
        DgsProperty('n3tap_l', 'i', 'Tap Position at LV Side', py_name='n3tap_l'),
        DgsProperty('chr_name', 'a:20', 'Characteristic Name', py_name='chr_name'),
        DgsProperty('for_name', 'a:50', 'Foreign Key', py_name='for_name'),
        DgsProperty('i_auto_hl', 'i', 'Autotransformer Flag for HV-LV Coupling', py_name='i_auto_hl'),
        DgsProperty('ictrlside', 'i', 'Controlled Side for Automatic Tap Changing', py_name='ictrlside'),
        DgsProperty('ntrcn', 'i', 'Automatic Tap Changing Enabled', py_name='ntrcn'),
        DgsProperty('t3ldc', 'i', 'Line Drop Compensation Enabled', py_name='t3ldc'),
        DgsProperty('usetp', 'r', 'Voltage Setpoint in p.u.', py_name='usetp'),
        DgsProperty('usp_low', 'r', 'Lower Voltage Band in p.u.', py_name='usp_low'),
        DgsProperty('usp_up', 'r', 'Upper Voltage Band in p.u.', py_name='usp_up'),
        DgsProperty('mTaps:SIZEROW', 'i', 'Number of Stored Tap Table Rows', py_name='mTaps_SIZEROW'),
        DgsProperty('mTaps:SIZECOL', 'i', 'Number of Stored Tap Table Columns', py_name='mTaps_SIZECOL'),
        DgsProperty('mTaps:0:0', 'r', 'Tap Table Entry Row 0 Column 0', py_name='mTaps_0_0'),
        DgsProperty('mTaps:0:1', 'r', 'Tap Table Entry Row 0 Column 1', py_name='mTaps_0_1'),
        DgsProperty('mTaps:0:2', 'r', 'Tap Table Entry Row 0 Column 2', py_name='mTaps_0_2'),
        DgsProperty('mTaps:0:3', 'r', 'Tap Table Entry Row 0 Column 3', py_name='mTaps_0_3'),
        DgsProperty('mTaps:0:4', 'r', 'Tap Table Entry Row 0 Column 4', py_name='mTaps_0_4'),
        DgsProperty('mTaps:0:5', 'r', 'Tap Table Entry Row 0 Column 5', py_name='mTaps_0_5'),
        DgsProperty('mTaps:0:6', 'r', 'Tap Table Entry Row 0 Column 6', py_name='mTaps_0_6'),
        DgsProperty('mTaps:0:7', 'r', 'Tap Table Entry Row 0 Column 7', py_name='mTaps_0_7'),
        DgsProperty('mTaps:1:0', 'r', 'Tap Table Entry Row 1 Column 0', py_name='mTaps_1_0'),
        DgsProperty('mTaps:1:1', 'r', 'Tap Table Entry Row 1 Column 1', py_name='mTaps_1_1'),
        DgsProperty('mTaps:1:2', 'r', 'Tap Table Entry Row 1 Column 2', py_name='mTaps_1_2'),
        DgsProperty('mTaps:1:3', 'r', 'Tap Table Entry Row 1 Column 3', py_name='mTaps_1_3'),
        DgsProperty('mTaps:1:4', 'r', 'Tap Table Entry Row 1 Column 4', py_name='mTaps_1_4'),
        DgsProperty('mTaps:1:5', 'r', 'Tap Table Entry Row 1 Column 5', py_name='mTaps_1_5'),
        DgsProperty('mTaps:1:6', 'r', 'Tap Table Entry Row 1 Column 6', py_name='mTaps_1_6'),
        DgsProperty('mTaps:1:7', 'r', 'Tap Table Entry Row 1 Column 7', py_name='mTaps_1_7'),
        DgsProperty('mTaps:2:0', 'r', 'Tap Table Entry Row 2 Column 0', py_name='mTaps_2_0'),
        DgsProperty('mTaps:2:1', 'r', 'Tap Table Entry Row 2 Column 1', py_name='mTaps_2_1'),
        DgsProperty('mTaps:2:2', 'r', 'Tap Table Entry Row 2 Column 2', py_name='mTaps_2_2'),
        DgsProperty('mTaps:2:3', 'r', 'Tap Table Entry Row 2 Column 3', py_name='mTaps_2_3'),
        DgsProperty('mTaps:2:4', 'r', 'Tap Table Entry Row 2 Column 4', py_name='mTaps_2_4'),
        DgsProperty('mTaps:2:5', 'r', 'Tap Table Entry Row 2 Column 5', py_name='mTaps_2_5'),
        DgsProperty('mTaps:2:6', 'r', 'Tap Table Entry Row 2 Column 6', py_name='mTaps_2_6'),
        DgsProperty('mTaps:2:7', 'r', 'Tap Table Entry Row 2 Column 7', py_name='mTaps_2_7'),
        DgsProperty('iMeasTap', 'i', 'Tap Position Used for Measurement', py_name='iMeasTap'),
        DgsExactOptionalProperty("dat_src", "a:6", "Stored ElmTr3 field dat_src", py_name="dat_src", optional=True),
        DgsExactOptionalProperty("gnrl_modby", "a:80", "Stored ElmTr3 field gnrl_modby", py_name="gnrl_modby", optional=True),
        DgsExactOptionalProperty("imldc", "a:2", "Stored ElmTr3 field imldc", py_name="imldc", optional=True),
        DgsExactOptionalProperty("imldc2", "a:2", "Stored ElmTr3 field imldc2", py_name="imldc2", optional=True),
        DgsExactOptionalProperty("sernum", "a:40", "Stored ElmTr3 field sernum", py_name="sernum", optional=True),
        DgsExactOptionalProperty("commissionDate", "a:21", "Stored ElmTr3 field commissionDate", py_name="commissionDate", optional=True),
        DgsExactOptionalProperty("appr_modby", "a:80", "Stored ElmTr3 field appr_modby", py_name="appr_modby", optional=True),
        DgsExactOptionalProperty("iSchemeStatus", "i", "Stored ElmTr3 field iSchemeStatus", py_name="iSchemeStatus", optional=True),
        DgsExactOptionalProperty("iZoneBus", "i", "Stored ElmTr3 field iZoneBus", py_name="iZoneBus", optional=True),
        DgsExactOptionalProperty("iAreaBus", "i", "Stored ElmTr3 field iAreaBus", py_name="iAreaBus", optional=True),
        DgsExactOptionalProperty("lossAssign", "i", "Stored ElmTr3 field lossAssign", py_name="lossAssign", optional=True),
        DgsExactOptionalProperty("ilcph", "i", "Stored ElmTr3 field ilcph", py_name="ilcph", optional=True),
        DgsExactOptionalProperty("optaplimit", "i", "Stored ElmTr3 field optaplimit", py_name="optaplimit", optional=True),
        DgsExactOptionalProperty("optapmin_h", "i", "Stored ElmTr3 field optapmin_h", py_name="optapmin_h", optional=True),
        DgsExactOptionalProperty("optapmax_h", "i", "Stored ElmTr3 field optapmax_h", py_name="optapmax_h", optional=True),
        DgsExactOptionalProperty("optapmin_m", "i", "Stored ElmTr3 field optapmin_m", py_name="optapmin_m", optional=True),
        DgsExactOptionalProperty("optapmax_m", "i", "Stored ElmTr3 field optapmax_m", py_name="optapmax_m", optional=True),
        DgsExactOptionalProperty("optapmin_l", "i", "Stored ElmTr3 field optapmin_l", py_name="optapmin_l", optional=True),
        DgsExactOptionalProperty("optapmax_l", "i", "Stored ElmTr3 field optapmax_l", py_name="optapmax_l", optional=True),
        DgsExactOptionalProperty("ntrcn2", "i", "Stored ElmTr3 field ntrcn2", py_name="ntrcn2", optional=True),
        DgsExactOptionalProperty("ictrlside2", "i", "Stored ElmTr3 field ictrlside2", py_name="ictrlside2", optional=True),
        DgsExactOptionalProperty("ilcph2", "i", "Stored ElmTr3 field ilcph2", py_name="ilcph2", optional=True),
        DgsExactOptionalProperty("t3ldc2", "i", "Stored ElmTr3 field t3ldc2", py_name="t3ldc2", optional=True),
        DgsExactOptionalProperty("i_rem", "i", "Stored ElmTr3 field i_rem", py_name="i_rem", optional=True),
        DgsExactOptionalProperty("i_rem2", "i", "Stored ElmTr3 field i_rem2", py_name="i_rem2", optional=True),
        DgsExactOptionalProperty("i_cont", "i", "Stored ElmTr3 field i_cont", py_name="i_cont", optional=True),
        DgsExactOptionalProperty("i_cont2", "i", "Stored ElmTr3 field i_cont2", py_name="i_cont2", optional=True),
        DgsExactOptionalProperty("uset_mode", "i", "Stored ElmTr3 field uset_mode", py_name="uset_mode", optional=True),
        DgsExactOptionalProperty("iPpart", "i", "Stored ElmTr3 field iPpart", py_name="iPpart", optional=True),
        DgsExactOptionalProperty("uset_mode2", "i", "Stored ElmTr3 field uset_mode2", py_name="uset_mode2", optional=True),
        DgsExactOptionalProperty("iPpart2", "i", "Stored ElmTr3 field iPpart2", py_name="iPpart2", optional=True),
        DgsExactOptionalProperty("ignd_h", "i", "Stored ElmTr3 field ignd_h", py_name="ignd_h", optional=True),
        DgsExactOptionalProperty("ignd_m", "i", "Stored ElmTr3 field ignd_m", py_name="ignd_m", optional=True),
        DgsExactOptionalProperty("ignd_l", "i", "Stored ElmTr3 field ignd_l", py_name="ignd_l", optional=True),
        DgsExactOptionalProperty("iintgnd", "i", "Stored ElmTr3 field iintgnd", py_name="iintgnd", optional=True),
        DgsExactOptionalProperty("i_neuthv", "i", "Stored ElmTr3 field i_neuthv", py_name="i_neuthv", optional=True),
        DgsExactOptionalProperty("i_neutmv", "i", "Stored ElmTr3 field i_neutmv", py_name="i_neutmv", optional=True),
        DgsExactOptionalProperty("i_neutlv", "i", "Stored ElmTr3 field i_neutlv", py_name="i_neutlv", optional=True),
        DgsExactOptionalProperty("i_eahv", "i", "Stored ElmTr3 field i_eahv", py_name="i_eahv", optional=True),
        DgsExactOptionalProperty("i_eamv", "i", "Stored ElmTr3 field i_eamv", py_name="i_eamv", optional=True),
        DgsExactOptionalProperty("i_ealv", "i", "Stored ElmTr3 field i_ealv", py_name="i_ealv", optional=True),
        DgsExactOptionalProperty("i_hvcon", "i", "Stored ElmTr3 field i_hvcon", py_name="i_hvcon", optional=True),
        DgsExactOptionalProperty("i_mvcon", "i", "Stored ElmTr3 field i_mvcon", py_name="i_mvcon", optional=True),
        DgsExactOptionalProperty("i_lvcon", "i", "Stored ElmTr3 field i_lvcon", py_name="i_lvcon", optional=True),
        DgsExactOptionalProperty("iblock", "i", "Stored ElmTr3 field iblock", py_name="iblock", optional=True),
        DgsExactOptionalProperty("ifc", "i", "Stored ElmTr3 field ifc", py_name="ifc", optional=True),
        DgsExactOptionalProperty("constr", "i", "Stored ElmTr3 field constr", py_name="constr", optional=True),
        DgsExactOptionalProperty("appr_status", "i", "Stored ElmTr3 field appr_status", py_name="appr_status", optional=True),
        DgsExactOptionalProperty("iperfect", "i", "Stored ElmTr3 field iperfect", py_name="iperfect", optional=True),
        DgsExactOptionalProperty("i_tapopt_l", "i", "Stored ElmTr3 field i_tapopt_l", py_name="i_tapopt_l", optional=True),
        DgsExactOptionalProperty("i_tapopt_h", "i", "Stored ElmTr3 field i_tapopt_h", py_name="i_tapopt_h", optional=True),
        DgsExactOptionalProperty("i_tapopt_m", "i", "Stored ElmTr3 field i_tapopt_m", py_name="i_tapopt_m", optional=True),
        DgsExactOptionalProperty("i_tapoptCont_l", "i", "Stored ElmTr3 field i_tapoptCont_l", py_name="i_tapoptCont_l", optional=True),
        DgsExactOptionalProperty("i_tapoptCont_h", "i", "Stored ElmTr3 field i_tapoptCont_h", py_name="i_tapoptCont_h", optional=True),
        DgsExactOptionalProperty("i_tapoptCont_m", "i", "Stored ElmTr3 field i_tapoptCont_m", py_name="i_tapoptCont_m", optional=True),
        DgsExactOptionalProperty("ionlyPre", "i", "Stored ElmTr3 field ionlyPre", py_name="ionlyPre", optional=True),
        DgsExactOptionalProperty("iOPFCload", "i", "Stored ElmTr3 field iOPFCload", py_name="iOPFCload", optional=True),
        DgsExactOptionalProperty("isCtrlTapLV", "i", "Stored ElmTr3 field isCtrlTapLV", py_name="isCtrlTapLV", optional=True),
        DgsExactOptionalProperty("isCtrlTapMV", "i", "Stored ElmTr3 field isCtrlTapMV", py_name="isCtrlTapMV", optional=True),
        DgsExactOptionalProperty("isCtrlTapHV", "i", "Stored ElmTr3 field isCtrlTapHV", py_name="isCtrlTapHV", optional=True),
        DgsExactOptionalProperty("isCtrlTapHVCont", "i", "Stored ElmTr3 field isCtrlTapHVCont", py_name="isCtrlTapHVCont", optional=True),
        DgsExactOptionalProperty("isCtrlTapMVCont", "i", "Stored ElmTr3 field isCtrlTapMVCont", py_name="isCtrlTapMVCont", optional=True),
        DgsExactOptionalProperty("isCtrlTapLVCont", "i", "Stored ElmTr3 field isCtrlTapLVCont", py_name="isCtrlTapLVCont", optional=True),
        DgsExactOptionalProperty("ctrlUsageHV", "i", "Stored ElmTr3 field ctrlUsageHV", py_name="ctrlUsageHV", optional=True),
        DgsExactOptionalProperty("curativeLimHV", "i", "Stored ElmTr3 field curativeLimHV", py_name="curativeLimHV", optional=True),
        DgsExactOptionalProperty("ctrlUsageMV", "i", "Stored ElmTr3 field ctrlUsageMV", py_name="ctrlUsageMV", optional=True),
        DgsExactOptionalProperty("curativeLimMV", "i", "Stored ElmTr3 field curativeLimMV", py_name="curativeLimMV", optional=True),
        DgsExactOptionalProperty("ctrlUsageLV", "i", "Stored ElmTr3 field ctrlUsageLV", py_name="ctrlUsageLV", optional=True),
        DgsExactOptionalProperty("curativeLimLV", "i", "Stored ElmTr3 field curativeLimLV", py_name="curativeLimLV", optional=True),
        DgsExactOptionalProperty("isConstrLoading", "i", "Stored ElmTr3 field isConstrLoading", py_name="isConstrLoading", optional=True),
        DgsExactOptionalProperty("isMaxLoadSoftNlin", "i", "Stored ElmTr3 field isMaxLoadSoftNlin", py_name="isMaxLoadSoftNlin", optional=True),
        DgsExactOptionalProperty("allowOutDistFacFilt", "i", "Stored ElmTr3 field allowOutDistFacFilt", py_name="allowOutDistFacFilt", optional=True),
        DgsExactOptionalProperty("allowMarginFilt", "i", "Stored ElmTr3 field allowMarginFilt", py_name="allowMarginFilt", optional=True),
        DgsExactOptionalProperty("allowCntConstrFilt", "i", "Stored ElmTr3 field allowCntConstrFilt", py_name="allowCntConstrFilt", optional=True),
        DgsExactOptionalProperty("isSepCntConstrType", "i", "Stored ElmTr3 field isSepCntConstrType", py_name="isSepCntConstrType", optional=True),
        DgsExactOptionalProperty("cntConstrType", "i", "Stored ElmTr3 field cntConstrType", py_name="cntConstrType", optional=True),
        DgsExactOptionalProperty("isSepCntMaxAllowedLoading", "i", "Stored ElmTr3 field isSepCntMaxAllowedLoading", py_name="isSepCntMaxAllowedLoading", optional=True),
        DgsExactOptionalProperty("isAllowCurativeCtrl", "i", "Stored ElmTr3 field isAllowCurativeCtrl", py_name="isAllowCurativeCtrl", optional=True),
        DgsExactOptionalProperty("isConstrLoadingPlacement", "i", "Stored ElmTr3 field isConstrLoadingPlacement", py_name="isConstrLoadingPlacement", optional=True),
        DgsExactOptionalProperty("isCtrlTapLVPlacement", "i", "Stored ElmTr3 field isCtrlTapLVPlacement", py_name="isCtrlTapLVPlacement", optional=True),
        DgsExactOptionalProperty("isCtrlTapMVPlacement", "i", "Stored ElmTr3 field isCtrlTapMVPlacement", py_name="isCtrlTapMVPlacement", optional=True),
        DgsExactOptionalProperty("isCtrlTapHVPlacement", "i", "Stored ElmTr3 field isCtrlTapHVPlacement", py_name="isCtrlTapHVPlacement", optional=True),
        DgsExactOptionalProperty("ildc", "i", "Stored ElmTr3 field ildc", py_name="ildc", optional=True),
        DgsExactOptionalProperty("ildc2", "i", "Stored ElmTr3 field ildc2", py_name="ildc2", optional=True),
        DgsExactOptionalProperty("i_tapini_h", "i", "Stored ElmTr3 field i_tapini_h", py_name="i_tapini_h", optional=True),
        DgsExactOptionalProperty("i_tapini_m", "i", "Stored ElmTr3 field i_tapini_m", py_name="i_tapini_m", optional=True),
        DgsExactOptionalProperty("i_tapini_l", "i", "Stored ElmTr3 field i_tapini_l", py_name="i_tapini_l", optional=True),
        DgsExactOptionalProperty("iIntTapCtrl", "i", "Stored ElmTr3 field iIntTapCtrl", py_name="iIntTapCtrl", optional=True),
        DgsExactOptionalProperty("icomp", "i", "Stored ElmTr3 field icomp", py_name="icomp", optional=True),
        DgsExactOptionalProperty("icomp2", "i", "Stored ElmTr3 field icomp2", py_name="icomp2", optional=True),
        DgsExactOptionalProperty("iTaps", "i", "Stored ElmTr3 field iTaps", py_name="iTaps", optional=True),
        DgsExactOptionalProperty("iMeasLoc", "i", "Stored ElmTr3 field iMeasLoc", py_name="iMeasLoc", optional=True),
        DgsExactOptionalProperty("iwinding", "i", "Stored ElmTr3 field iwinding", py_name="iwinding", optional=True),
        DgsExactOptionalProperty("ifrqft", "i", "Stored ElmTr3 field ifrqft", py_name="ifrqft", optional=True),
        DgsExactOptionalProperty("iansish", "i", "Stored ElmTr3 field iansish", py_name="iansish", optional=True),
        DgsExactOptionalProperty("drawInr", "i", "Stored ElmTr3 field drawInr", py_name="drawInr", optional=True),
        DgsExactOptionalProperty("fr_coldload", "i", "Stored ElmTr3 field fr_coldload", py_name="fr_coldload", optional=True),
        DgsExactOptionalProperty("iopt_hf", "i", "Stored ElmTr3 field iopt_hf", py_name="iopt_hf", optional=True),
        DgsExactOptionalProperty("iAstabint", "i", "Stored ElmTr3 field iAstabint", py_name="iAstabint", optional=True),
        DgsExactOptionalProperty("iResFlux", "i", "Stored ElmTr3 field iResFlux", py_name="iResFlux", optional=True),
        DgsExactOptionalProperty("psetp", "r", "Stored ElmTr3 field psetp", py_name="psetp", optional=True),
        DgsExactOptionalProperty("qsetp", "r", "Stored ElmTr3 field qsetp", py_name="qsetp", optional=True),
        DgsExactOptionalProperty("usetp2", "r", "Stored ElmTr3 field usetp2", py_name="usetp2", optional=True),
        DgsExactOptionalProperty("psetp2", "r", "Stored ElmTr3 field psetp2", py_name="psetp2", optional=True),
        DgsExactOptionalProperty("qsetp2", "r", "Stored ElmTr3 field qsetp2", py_name="qsetp2", optional=True),
        DgsExactOptionalProperty("ratfac_h", "r", "Stored ElmTr3 field ratfac_h", py_name="ratfac_h", optional=True),
        DgsExactOptionalProperty("ratfac_m", "r", "Stored ElmTr3 field ratfac_m", py_name="ratfac_m", optional=True),
        DgsExactOptionalProperty("ratfac_l", "r", "Stored ElmTr3 field ratfac_l", py_name="ratfac_l", optional=True),
        DgsExactOptionalProperty("Tctrl", "r", "Stored ElmTr3 field Tctrl", py_name="Tctrl", optional=True),
        DgsExactOptionalProperty("Kqctrl", "r", "Stored ElmTr3 field Kqctrl", py_name="Kqctrl", optional=True),
        DgsExactOptionalProperty("Kpctrl", "r", "Stored ElmTr3 field Kpctrl", py_name="Kpctrl", optional=True),
        DgsExactOptionalProperty("Tctrl2", "r", "Stored ElmTr3 field Tctrl2", py_name="Tctrl2", optional=True),
        DgsExactOptionalProperty("Kqctrl2", "r", "Stored ElmTr3 field Kqctrl2", py_name="Kqctrl2", optional=True),
        DgsExactOptionalProperty("Kpctrl2", "r", "Stored ElmTr3 field Kpctrl2", py_name="Kpctrl2", optional=True),
        DgsExactOptionalProperty("psp_up", "r", "Stored ElmTr3 field psp_up", py_name="psp_up", optional=True),
        DgsExactOptionalProperty("psp_low", "r", "Stored ElmTr3 field psp_low", py_name="psp_low", optional=True),
        DgsExactOptionalProperty("qsp_up", "r", "Stored ElmTr3 field qsp_up", py_name="qsp_up", optional=True),
        DgsExactOptionalProperty("Ptolerance", "r", "Stored ElmTr3 field Ptolerance", py_name="Ptolerance", optional=True),
        DgsExactOptionalProperty("qsp_low", "r", "Stored ElmTr3 field qsp_low", py_name="qsp_low", optional=True),
        DgsExactOptionalProperty("Kpart", "r", "Stored ElmTr3 field Kpart", py_name="Kpart", optional=True),
        DgsExactOptionalProperty("usp_up2", "r", "Stored ElmTr3 field usp_up2", py_name="usp_up2", optional=True),
        DgsExactOptionalProperty("usp_low2", "r", "Stored ElmTr3 field usp_low2", py_name="usp_low2", optional=True),
        DgsExactOptionalProperty("psp_up2", "r", "Stored ElmTr3 field psp_up2", py_name="psp_up2", optional=True),
        DgsExactOptionalProperty("psp_low2", "r", "Stored ElmTr3 field psp_low2", py_name="psp_low2", optional=True),
        DgsExactOptionalProperty("qsp_up2", "r", "Stored ElmTr3 field qsp_up2", py_name="qsp_up2", optional=True),
        DgsExactOptionalProperty("Ptolerance2", "r", "Stored ElmTr3 field Ptolerance2", py_name="Ptolerance2", optional=True),
        DgsExactOptionalProperty("qsp_low2", "r", "Stored ElmTr3 field qsp_low2", py_name="qsp_low2", optional=True),
        DgsExactOptionalProperty("Kpart2", "r", "Stored ElmTr3 field Kpart2", py_name="Kpart2", optional=True),
        DgsExactOptionalProperty("re0h", "r", "Stored ElmTr3 field re0h", py_name="re0h", optional=True),
        DgsExactOptionalProperty("re0m", "r", "Stored ElmTr3 field re0m", py_name="re0m", optional=True),
        DgsExactOptionalProperty("re0l", "r", "Stored ElmTr3 field re0l", py_name="re0l", optional=True),
        DgsExactOptionalProperty("xe0h", "r", "Stored ElmTr3 field xe0h", py_name="xe0h", optional=True),
        DgsExactOptionalProperty("xe0m", "r", "Stored ElmTr3 field xe0m", py_name="xe0m", optional=True),
        DgsExactOptionalProperty("xe0l", "r", "Stored ElmTr3 field xe0l", py_name="xe0l", optional=True),
        DgsExactOptionalProperty("maxload", "r", "Stored ElmTr3 field maxload", py_name="maxload", optional=True),
        DgsExactOptionalProperty("Vtolerance", "r", "Stored ElmTr3 field Vtolerance", py_name="Vtolerance", optional=True),
        DgsExactOptionalProperty("Vtolerance2", "r", "Stored ElmTr3 field Vtolerance2", py_name="Vtolerance2", optional=True),
        DgsExactOptionalProperty("Cg_h", "r", "Stored ElmTr3 field Cg_h", py_name="Cg_h", optional=True),
        DgsExactOptionalProperty("Cg_m", "r", "Stored ElmTr3 field Cg_m", py_name="Cg_m", optional=True),
        DgsExactOptionalProperty("Cg_l", "r", "Stored ElmTr3 field Cg_l", py_name="Cg_l", optional=True),
        DgsExactOptionalProperty("Cc1_lh", "r", "Stored ElmTr3 field Cc1_lh", py_name="Cc1_lh", optional=True),
        DgsExactOptionalProperty("Cc0_lh", "r", "Stored ElmTr3 field Cc0_lh", py_name="Cc0_lh", optional=True),
        DgsExactOptionalProperty("Cc1_hm", "r", "Stored ElmTr3 field Cc1_hm", py_name="Cc1_hm", optional=True),
        DgsExactOptionalProperty("Cc0_hm", "r", "Stored ElmTr3 field Cc0_hm", py_name="Cc0_hm", optional=True),
        DgsExactOptionalProperty("Cc1_ml", "r", "Stored ElmTr3 field Cc1_ml", py_name="Cc1_ml", optional=True),
        DgsExactOptionalProperty("Cc0_ml", "r", "Stored ElmTr3 field Cc0_ml", py_name="Cc0_ml", optional=True),
        DgsExactOptionalProperty("availFactor", "r", "Stored ElmTr3 field availFactor", py_name="availFactor", optional=True),
        DgsExactOptionalProperty("PsiresA", "r", "Stored ElmTr3 field PsiresA", py_name="PsiresA", optional=True),
        DgsExactOptionalProperty("PsiresB", "r", "Stored ElmTr3 field PsiresB", py_name="PsiresB", optional=True),
        DgsExactOptionalProperty("PsiresC", "r", "Stored ElmTr3 field PsiresC", py_name="PsiresC", optional=True),
        DgsExactOptionalProperty("GPSlat", "r", "Stored ElmTr3 field GPSlat", py_name="GPSlat", optional=True),
        DgsExactOptionalProperty("GPSlon", "r", "Stored ElmTr3 field GPSlon", py_name="GPSlon", optional=True),
        DgsExactOptionalProperty("scalingFacSoftConstrOpf", "r", "Stored ElmTr3 field scalingFacSoftConstrOpf", py_name="scalingFacSoftConstrOpf", optional=True),
        DgsExactOptionalProperty("curativeCosts", "r", "Stored ElmTr3 field curativeCosts", py_name="curativeCosts", optional=True),
        DgsExactOptionalProperty("scalingFacSoftConstrCost", "r", "Stored ElmTr3 field scalingFacSoftConstrCost", py_name="scalingFacSoftConstrCost", optional=True),
        DgsExactOptionalProperty("cntMaxAllowedLoading", "r", "Stored ElmTr3 field cntMaxAllowedLoading", py_name="cntMaxAllowedLoading", optional=True),
        DgsExactOptionalProperty("penaltyCosts", "r", "Stored ElmTr3 field penaltyCosts", py_name="penaltyCosts", optional=True),
        DgsExactOptionalProperty("dpl1", "r", "Stored ElmTr3 field dpl1", py_name="dpl1", optional=True),
        DgsExactOptionalProperty("dpl2", "r", "Stored ElmTr3 field dpl2", py_name="dpl2", optional=True),
        DgsExactOptionalProperty("dpl3", "r", "Stored ElmTr3 field dpl3", py_name="dpl3", optional=True),
        DgsExactOptionalProperty("dpl4", "r", "Stored ElmTr3 field dpl4", py_name="dpl4", optional=True),
        DgsExactOptionalProperty("dpl5", "r", "Stored ElmTr3 field dpl5", py_name="dpl5", optional=True),
        DgsExactOptionalProperty("gnrl_modif", "i", "Stored ElmTr3 field gnrl_modif", py_name="gnrl_modif", optional=True),
        DgsExactOptionalProperty("appr_modif", "i", "Stored ElmTr3 field appr_modif", py_name="appr_modif", optional=True),
        DgsProperty("root_id", "p", "Stored ElmTr3 reference root_id", py_name="root_id", optional=True),
        DgsProperty("bushv", "p", "Stored ElmTr3 reference bushv", py_name="bushv", optional=True),
        DgsProperty("busmv", "p", "Stored ElmTr3 reference busmv", py_name="busmv", optional=True),
        DgsProperty("buslv", "p", "Stored ElmTr3 reference buslv", py_name="buslv", optional=True),
        DgsProperty("bushvn", "p", "Stored ElmTr3 reference bushvn", py_name="bushvn", optional=True),
        DgsProperty("busmvn", "p", "Stored ElmTr3 reference busmvn", py_name="busmvn", optional=True),
        DgsProperty("buslvn", "p", "Stored ElmTr3 reference buslvn", py_name="buslvn", optional=True),
        DgsProperty("p_rem", "p", "Stored ElmTr3 reference p_rem", py_name="p_rem", optional=True),
        DgsProperty("p_cub", "p", "Stored ElmTr3 reference p_cub", py_name="p_cub", optional=True),
        DgsProperty("tapctrl", "p", "Stored ElmTr3 reference tapctrl", py_name="tapctrl", optional=True),
        DgsProperty("p_rem2", "p", "Stored ElmTr3 reference p_rem2", py_name="p_rem2", optional=True),
        DgsProperty("p_cub2", "p", "Stored ElmTr3 reference p_cub2", py_name="p_cub2", optional=True),
        DgsProperty("p_pmeas", "p", "Stored ElmTr3 reference p_pmeas", py_name="p_pmeas", optional=True),
        DgsProperty("p_pmeas2", "p", "Stored ElmTr3 reference p_pmeas2", py_name="p_pmeas2", optional=True),
        DgsProperty("doc_id", "p", "Stored ElmTr3 reference doc_id", py_name="doc_id", optional=True),
        DgsProperty("pOwner", "p", "Stored ElmTr3 reference pOwner", py_name="pOwner", optional=True),
        DgsProperty("pOperator", "p", "Stored ElmTr3 reference pOperator", py_name="pOperator", optional=True),
        DgsProperty("pStoch", "p", "Stored ElmTr3 reference pStoch", py_name="pStoch", optional=True),
        DgsProperty("pldc", "p", "Stored ElmTr3 reference pldc", py_name="pldc", optional=True),
        DgsProperty("pldc2", "p", "Stored ElmTr3 reference pldc2", py_name="pldc2", optional=True),
        DgsProperty("pVccurve", "p", "Stored ElmTr3 reference pVccurve", py_name="pVccurve", optional=True),
        DgsProperty("pVccurve2", "p", "Stored ElmTr3 reference pVccurve2", py_name="pVccurve2", optional=True),
        DgsProperty("pRating", "p", "Stored ElmTr3 reference pRating", py_name="pRating", optional=True),
        DgsProperty("pRating_h", "p", "Stored ElmTr3 reference pRating_h", py_name="pRating_h", optional=True),
        DgsProperty("pRating_m", "p", "Stored ElmTr3 reference pRating_m", py_name="pRating_m", optional=True),
        DgsProperty("pRating_l", "p", "Stored ElmTr3 reference pRating_l", py_name="pRating_l", optional=True),
        DgsProperty("pMeteo", "p", "Stored ElmTr3 reference pMeteo", py_name="pMeteo", optional=True),
    ]

    def __init__(self) -> None:
        self.ID: str = ""
        self.loc_name: str = ""
        self.fold_id: str = ""
        self.typ_id: str = ""
        self.outserv: int = 0
        self.nt3nm: int = 0
        self.n3tap_h: int = 0
        self.n3tap_m: int = 0
        self.n3tap_l: int = 0
        self.chr_name: str = ""
        self.for_name: str = ""
        self.i_auto_hl: int = 0
        self.ictrlside: int = 0
        self.ntrcn: int = 0
        self.t3ldc: int = 0
        self.usetp: float = 0.0
        self.usp_low: float = 0.0
        self.usp_up: float = 0.0
        self.mTaps_SIZEROW: int = 0
        self.mTaps_SIZECOL: int = 0
        self.mTaps_0_0: float = 0.0
        self.mTaps_0_1: float = 0.0
        self.mTaps_0_2: float = 0.0
        self.mTaps_0_3: float = 0.0
        self.mTaps_0_4: float = 0.0
        self.mTaps_0_5: float = 0.0
        self.mTaps_0_6: float = 0.0
        self.mTaps_0_7: float = 0.0
        self.mTaps_1_0: float = 0.0
        self.mTaps_1_1: float = 0.0
        self.mTaps_1_2: float = 0.0
        self.mTaps_1_3: float = 0.0
        self.mTaps_1_4: float = 0.0
        self.mTaps_1_5: float = 0.0
        self.mTaps_1_6: float = 0.0
        self.mTaps_1_7: float = 0.0
        self.mTaps_2_0: float = 0.0
        self.mTaps_2_1: float = 0.0
        self.mTaps_2_2: float = 0.0
        self.mTaps_2_3: float = 0.0
        self.mTaps_2_4: float = 0.0
        self.mTaps_2_5: float = 0.0
        self.mTaps_2_6: float = 0.0
        self.mTaps_2_7: float = 0.0
        self.iMeasTap: int = 0
        self.dat_src: str | None = None
        self.gnrl_modby: str | None = None
        self.imldc: str | None = None
        self.imldc2: str | None = None
        self.sernum: str | None = None
        self.commissionDate: str | None = None
        self.appr_modby: str | None = None
        self.iSchemeStatus: int | None = None
        self.iZoneBus: int | None = None
        self.iAreaBus: int | None = None
        self.lossAssign: int | None = None
        self.ilcph: int | None = None
        self.optaplimit: int | None = None
        self.optapmin_h: int | None = None
        self.optapmax_h: int | None = None
        self.optapmin_m: int | None = None
        self.optapmax_m: int | None = None
        self.optapmin_l: int | None = None
        self.optapmax_l: int | None = None
        self.ntrcn2: int | None = None
        self.ictrlside2: int | None = None
        self.ilcph2: int | None = None
        self.t3ldc2: int | None = None
        self.i_rem: int | None = None
        self.i_rem2: int | None = None
        self.i_cont: int | None = None
        self.i_cont2: int | None = None
        self.uset_mode: int | None = None
        self.iPpart: int | None = None
        self.uset_mode2: int | None = None
        self.iPpart2: int | None = None
        self.ignd_h: int | None = None
        self.ignd_m: int | None = None
        self.ignd_l: int | None = None
        self.iintgnd: int | None = None
        self.i_neuthv: int | None = None
        self.i_neutmv: int | None = None
        self.i_neutlv: int | None = None
        self.i_eahv: int | None = None
        self.i_eamv: int | None = None
        self.i_ealv: int | None = None
        self.i_hvcon: int | None = None
        self.i_mvcon: int | None = None
        self.i_lvcon: int | None = None
        self.iblock: int | None = None
        self.ifc: int | None = None
        self.constr: int | None = None
        self.appr_status: int | None = None
        self.iperfect: int | None = None
        self.i_tapopt_l: int | None = None
        self.i_tapopt_h: int | None = None
        self.i_tapopt_m: int | None = None
        self.i_tapoptCont_l: int | None = None
        self.i_tapoptCont_h: int | None = None
        self.i_tapoptCont_m: int | None = None
        self.ionlyPre: int | None = None
        self.iOPFCload: int | None = None
        self.isCtrlTapLV: int | None = None
        self.isCtrlTapMV: int | None = None
        self.isCtrlTapHV: int | None = None
        self.isCtrlTapHVCont: int | None = None
        self.isCtrlTapMVCont: int | None = None
        self.isCtrlTapLVCont: int | None = None
        self.ctrlUsageHV: int | None = None
        self.curativeLimHV: int | None = None
        self.ctrlUsageMV: int | None = None
        self.curativeLimMV: int | None = None
        self.ctrlUsageLV: int | None = None
        self.curativeLimLV: int | None = None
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
        self.isCtrlTapLVPlacement: int | None = None
        self.isCtrlTapMVPlacement: int | None = None
        self.isCtrlTapHVPlacement: int | None = None
        self.ildc: int | None = None
        self.ildc2: int | None = None
        self.i_tapini_h: int | None = None
        self.i_tapini_m: int | None = None
        self.i_tapini_l: int | None = None
        self.iIntTapCtrl: int | None = None
        self.icomp: int | None = None
        self.icomp2: int | None = None
        self.iTaps: int | None = None
        self.iMeasLoc: int | None = None
        self.iwinding: int | None = None
        self.ifrqft: int | None = None
        self.iansish: int | None = None
        self.drawInr: int | None = None
        self.fr_coldload: int | None = None
        self.iopt_hf: int | None = None
        self.iAstabint: int | None = None
        self.iResFlux: int | None = None
        self.psetp: float | None = None
        self.qsetp: float | None = None
        self.usetp2: float | None = None
        self.psetp2: float | None = None
        self.qsetp2: float | None = None
        self.ratfac_h: float | None = None
        self.ratfac_m: float | None = None
        self.ratfac_l: float | None = None
        self.Tctrl: float | None = None
        self.Kqctrl: float | None = None
        self.Kpctrl: float | None = None
        self.Tctrl2: float | None = None
        self.Kqctrl2: float | None = None
        self.Kpctrl2: float | None = None
        self.psp_up: float | None = None
        self.psp_low: float | None = None
        self.qsp_up: float | None = None
        self.Ptolerance: float | None = None
        self.qsp_low: float | None = None
        self.Kpart: float | None = None
        self.usp_up2: float | None = None
        self.usp_low2: float | None = None
        self.psp_up2: float | None = None
        self.psp_low2: float | None = None
        self.qsp_up2: float | None = None
        self.Ptolerance2: float | None = None
        self.qsp_low2: float | None = None
        self.Kpart2: float | None = None
        self.re0h: float | None = None
        self.re0m: float | None = None
        self.re0l: float | None = None
        self.xe0h: float | None = None
        self.xe0m: float | None = None
        self.xe0l: float | None = None
        self.maxload: float | None = None
        self.Vtolerance: float | None = None
        self.Vtolerance2: float | None = None
        self.Cg_h: float | None = None
        self.Cg_m: float | None = None
        self.Cg_l: float | None = None
        self.Cc1_lh: float | None = None
        self.Cc0_lh: float | None = None
        self.Cc1_hm: float | None = None
        self.Cc0_hm: float | None = None
        self.Cc1_ml: float | None = None
        self.Cc0_ml: float | None = None
        self.availFactor: float | None = None
        self.PsiresA: float | None = None
        self.PsiresB: float | None = None
        self.PsiresC: float | None = None
        self.GPSlat: float | None = None
        self.GPSlon: float | None = None
        self.scalingFacSoftConstrOpf: float | None = None
        self.curativeCosts: float | None = None
        self.scalingFacSoftConstrCost: float | None = None
        self.cntMaxAllowedLoading: float | None = None
        self.penaltyCosts: float | None = None
        self.dpl1: float | None = None
        self.dpl2: float | None = None
        self.dpl3: float | None = None
        self.dpl4: float | None = None
        self.dpl5: float | None = None
        self.gnrl_modif: int | None = None
        self.appr_modif: int | None = None
        self.root_id: str | None = None
        self.bushv: str | None = None
        self.busmv: str | None = None
        self.buslv: str | None = None
        self.bushvn: str | None = None
        self.busmvn: str | None = None
        self.buslvn: str | None = None
        self.p_rem: str | None = None
        self.p_cub: str | None = None
        self.tapctrl: str | None = None
        self.p_rem2: str | None = None
        self.p_cub2: str | None = None
        self.p_pmeas: str | None = None
        self.p_pmeas2: str | None = None
        self.doc_id: str | None = None
        self.pOwner: str | None = None
        self.pOperator: str | None = None
        self.pStoch: str | None = None
        self.pldc: str | None = None
        self.pldc2: str | None = None
        self.pVccurve: str | None = None
        self.pVccurve2: str | None = None
        self.pRating: str | None = None
        self.pRating_h: str | None = None
        self.pRating_m: str | None = None
        self.pRating_l: str | None = None
        self.pMeteo: str | None = None

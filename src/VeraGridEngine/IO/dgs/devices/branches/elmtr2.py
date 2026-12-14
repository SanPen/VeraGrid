# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsexactoptionalproperty import DgsExactOptionalProperty
from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty

from typing import Any, Dict, List


from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement
from VeraGridEngine.IO.dgs.devices._parsing import bounded_dgs_matrix_columns, parse_dgs_real_matrix, split_dgs_line



class ElmTr2(DGSElement):
    __slots__ = (
        "ID",
        "mTaps",
        "coldloadtab2",
        "pfd_matrix_columns",
        "loc_name",
        "fold_id",
        "typ_id",
        "pRating",
        "outserv",
        "nntap",
        "sernum",
        "constr",
        "chr_name",
        "cgnd_h",
        "cgnd_l",
        "i_auto",
        "ntrcn",
        "ratfac",
        "for_name",
        "ntnum",
        "usetp",
        "usp_low",
        "usp_up",
        "t2ldc",
        "mTaps_SIZEROW",
        "mTaps_SIZECOL",
        "i_eahv",
        "i_ealv",
        "c_nntap",
        "iIntTapCtrl",
        "Tctrl",
        "Kqctrl",
        "Kpctrl",
        "imldc",
        "psetp",
        "psp_low",
        "psp_up",
        "qsetp",
        "qsp_low",
        "qsp_up",
        "i_cont",
        "i_rem",
        "p_rem",
        "p_cub",
        "uset_mode",
        "iMeasLoc",
        "nntap2",
        "dat_src",
        "gnrl_modby",
        "imldc2",
        "commissionDate",
        "appr_modby",
        "iSchemeStatus",
        "iZoneBus",
        "iAreaBus",
        "lossAssign",
        "optaplimit",
        "optapmin",
        "optapmax",
        "optap2min",
        "optap2max",
        "ilcph",
        "ildc",
        "icomp",
        "iPpart",
        "ntrcn2",
        "i_cont2",
        "t2ldc2",
        "i_rem2",
        "iopt_hf",
        "ifc",
        "ignd_h",
        "ignd_l",
        "iintgnd",
        "i_hvcon",
        "i_lvcon",
        "appr_status",
        "iperfect",
        "iTaps",
        "i_uopt",
        "i_uopt2",
        "ionlyPre",
        "i_uoptCont",
        "i_uoptCont2",
        "iOPFCload",
        "isCtrlTap",
        "isCtrlTapCont",
        "isConstrLoading",
        "isMaxLoadSoftNlin",
        "allowOutDistFacFilt",
        "allowMarginFilt",
        "allowCntConstrFilt",
        "isSepCntConstrType",
        "cntConstrType",
        "isSepCntMaxAllowedLoading",
        "isAllowCurativeCtrl",
        "ctrlUsage",
        "curativeLim",
        "isConstrLoadingPlacement",
        "isCtrlTapPlacement",
        "iblock",
        "ilt_op",
        "i_tapini",
        "i_tapini2",
        "ifrqft",
        "iansish",
        "drawInr",
        "fr_coldload",
        "iAstabint",
        "iResFlux",
        "ldcct",
        "ldcpt",
        "ldcrs",
        "ldcxs",
        "strf1",
        "Vtolerance",
        "Ptolerance",
        "Kpart",
        "re0tr_h",
        "xe0tr_h",
        "re0tr_l",
        "xe0tr_l",
        "Cg_h",
        "Cg_l",
        "Cc1_hl",
        "Cc0_hl",
        "maxload",
        "Ub_lv",
        "Ib_lv",
        "cosphib_lv",
        "Ubqmin_hv",
        "Tctrl2",
        "availFactor",
        "PsiresA",
        "PsiresB",
        "PsiresC",
        "GPSlat",
        "GPSlon",
        "scalingFacSoftConstrOpf",
        "scalingFacSoftConstrCost",
        "cntMaxAllowedLoading",
        "penaltyCosts",
        "curativeCosts",
        "dpl1",
        "dpl2",
        "dpl3",
        "dpl4",
        "dpl5",
        "gnrl_modif",
        "appr_modif",
        "bushv",
        "buslv",
        "bushvn",
        "buslvn",
        "pVccurve",
        "p_pmeas",
        "p_cub2",
        "tapctrl",
        "doc_id",
        "pOwner",
        "pOperator",
        "pStoch",
        "pldc",
        "pMeteo",
        "root_id",
        "cimRdfId",
        "desc",
        "sOpComment",
    )
    element_type = 'ElmTr2'
    properties_list = [
        DgsProperty('iIntTapCtrl', 'i', 'Use integrated RMS tap controller', py_name='iIntTapCtrl', optional=True),
        DgsProperty('Tctrl', 'r', 'Tap controller time constant in seconds', py_name='Tctrl', optional=True),
        DgsProperty('Kqctrl', 'r', 'Tap sensitivity in tap per MVAr', py_name='Kqctrl', optional=True),
        DgsProperty('Kpctrl', 'r', 'Tap sensitivity in tap per MW', py_name='Kpctrl', optional=True),
        DgsProperty('imldc', 'a:8', 'Native tap control mode: V, P or Q', py_name='imldc', optional=True),
        DgsProperty('psetp', 'r', 'Active-power setpoint in MW', py_name='psetp', optional=True),
        DgsProperty('psp_low', 'r', 'Lower active-power bound in MW', py_name='psp_low', optional=True),
        DgsProperty('psp_up', 'r', 'Upper active-power bound in MW', py_name='psp_up', optional=True),
        DgsProperty('qsetp', 'r', 'Reactive-power setpoint in MVAr', py_name='qsetp', optional=True),
        DgsProperty('qsp_low', 'r', 'Lower reactive-power bound in MVAr', py_name='qsp_low', optional=True),
        DgsProperty('qsp_up', 'r', 'Upper reactive-power bound in MVAr', py_name='qsp_up', optional=True),
        DgsProperty('i_cont', 'i', 'Continuous rather than discrete tap adjustment', py_name='i_cont', optional=True),
        DgsProperty('i_rem', 'i', 'Use remote controlled node', py_name='i_rem', optional=True),
        DgsProperty('p_rem', 'p', 'Remote controlled terminal', py_name='p_rem', optional=True),
        DgsProperty('p_cub', 'p', 'Controlled branch cubicle', py_name='p_cub', optional=True),
        DgsProperty('uset_mode', 'i', 'Voltage setpoint source: local or bus target', py_name='uset_mode', optional=True),
        DgsProperty('iMeasLoc', 'i', 'Tap controller measurement location', py_name='iMeasLoc', optional=True),
        DgsProperty('nntap2', 'i', 'Second tap changer position', py_name='nntap2', optional=True),
        DgsProperty('ID', 'a:40', 'Unique identifier for DGS file', py_name='ID'),
        DgsProperty('loc_name', 'a:40', 'Name', py_name='loc_name'),
        DgsProperty('fold_id', 'p', 'In Folder', py_name='fold_id'),
        DgsProperty('typ_id', 'p', 'Type in TypTr2', py_name='typ_id'),
        DgsProperty('pRating', 'p', 'Thermal rating table', py_name='pRating', optional=True),
        DgsProperty('outserv', 'i', 'Out of Service', py_name='outserv'),
        DgsProperty('nntap', 'i', 'Tap Changer 1: Tap Position', py_name='nntap'),
        DgsProperty('sernum', 'a:20', 'Serial Number (a:20)', py_name='sernum'),
        DgsProperty('constr', 'i', 'Year of Construction', py_name='constr'),
        DgsProperty('chr_name', 'a:20', 'Characteristic Name', py_name='chr_name'),
        DgsProperty('cgnd_h', 'i', 'Internal Grounding Impedance, HV Side: Star Point:Connected:Not connected',
                    py_name='cgnd_h'),
        DgsProperty('cgnd_l', 'i', 'Internal Grounding Impedance, LV Side: Star Point:Connected:Not connected',
                    py_name='cgnd_l'),
        DgsProperty('i_auto', 'i', 'Auto Transformer', py_name='i_auto'),
        DgsProperty('ntrcn', 'i', 'Controller, Tap Changer 1: Automatic Tap Changing', py_name='ntrcn'),
        DgsProperty('ratfac', 'r', 'Rating Factor', py_name='ratfac'),
        DgsProperty('for_name', 'a:50', 'Foreign Key', py_name='for_name'),
        DgsProperty('ntnum', 'i', 'Number of Parallel Transformers', py_name='ntnum'),
        DgsProperty('usetp', 'r', 'Voltage Setpoint in p.u.', py_name='usetp'),
        DgsProperty('usp_low', 'r', 'Lower Voltage Band in p.u.', py_name='usp_low'),
        DgsProperty('usp_up', 'r', 'Upper Voltage Band in p.u.', py_name='usp_up'),
        DgsProperty('t2ldc', 'i', 'Line Drop Compensation Enabled', py_name='t2ldc'),
        DgsProperty('mTaps_SIZEROW', 'i', 'Number of Stored Tap Table Rows', py_name='mTaps_SIZEROW'),
        DgsProperty('mTaps_SIZECOL', 'i', 'Number of Stored Tap Table Columns', py_name='mTaps_SIZECOL'),
        DgsProperty('i_eahv', 'i', 'HV-side, phase 2 internally grounded.', py_name='i_eahv'),
        DgsProperty('i_ealv', 'i', 'LV-side, phase 2 internally grounded.', py_name='i_ealv'),
        DgsProperty('c:nntap', 'i', 'Optional tap position solved by the exported load flow', py_name='c_nntap',
                    optional=True),
        DgsExactOptionalProperty("dat_src", "a:6", "Stored ElmTr2 field dat_src", py_name="dat_src", optional=True),
        DgsExactOptionalProperty("gnrl_modby", "a:80", "Stored ElmTr2 field gnrl_modby", py_name="gnrl_modby", optional=True),
        DgsExactOptionalProperty("imldc2", "a:2", "Stored ElmTr2 field imldc2", py_name="imldc2", optional=True),
        DgsExactOptionalProperty("commissionDate", "a:21", "Stored ElmTr2 field commissionDate", py_name="commissionDate", optional=True),
        DgsExactOptionalProperty("appr_modby", "a:80", "Stored ElmTr2 field appr_modby", py_name="appr_modby", optional=True),
        DgsExactOptionalProperty("iSchemeStatus", "i", "Stored ElmTr2 field iSchemeStatus", py_name="iSchemeStatus", optional=True),
        DgsExactOptionalProperty("iZoneBus", "i", "Stored ElmTr2 field iZoneBus", py_name="iZoneBus", optional=True),
        DgsExactOptionalProperty("iAreaBus", "i", "Stored ElmTr2 field iAreaBus", py_name="iAreaBus", optional=True),
        DgsExactOptionalProperty("lossAssign", "i", "Stored ElmTr2 field lossAssign", py_name="lossAssign", optional=True),
        DgsExactOptionalProperty("optaplimit", "i", "Stored ElmTr2 field optaplimit", py_name="optaplimit", optional=True),
        DgsExactOptionalProperty("optapmin", "i", "Stored ElmTr2 field optapmin", py_name="optapmin", optional=True),
        DgsExactOptionalProperty("optapmax", "i", "Stored ElmTr2 field optapmax", py_name="optapmax", optional=True),
        DgsExactOptionalProperty("optap2min", "i", "Stored ElmTr2 field optap2min", py_name="optap2min", optional=True),
        DgsExactOptionalProperty("optap2max", "i", "Stored ElmTr2 field optap2max", py_name="optap2max", optional=True),
        DgsExactOptionalProperty("ilcph", "i", "Stored ElmTr2 field ilcph", py_name="ilcph", optional=True),
        DgsExactOptionalProperty("ildc", "i", "Stored ElmTr2 field ildc", py_name="ildc", optional=True),
        DgsExactOptionalProperty("icomp", "i", "Stored ElmTr2 field icomp", py_name="icomp", optional=True),
        DgsExactOptionalProperty("iPpart", "i", "Stored ElmTr2 field iPpart", py_name="iPpart", optional=True),
        DgsExactOptionalProperty("ntrcn2", "i", "Stored ElmTr2 field ntrcn2", py_name="ntrcn2", optional=True),
        DgsExactOptionalProperty("i_cont2", "i", "Stored ElmTr2 field i_cont2", py_name="i_cont2", optional=True),
        DgsExactOptionalProperty("t2ldc2", "i", "Stored ElmTr2 field t2ldc2", py_name="t2ldc2", optional=True),
        DgsExactOptionalProperty("i_rem2", "i", "Stored ElmTr2 field i_rem2", py_name="i_rem2", optional=True),
        DgsExactOptionalProperty("iopt_hf", "i", "Stored ElmTr2 field iopt_hf", py_name="iopt_hf", optional=True),
        DgsExactOptionalProperty("ifc", "i", "Stored ElmTr2 field ifc", py_name="ifc", optional=True),
        DgsExactOptionalProperty("ignd_h", "i", "Stored ElmTr2 field ignd_h", py_name="ignd_h", optional=True),
        DgsExactOptionalProperty("ignd_l", "i", "Stored ElmTr2 field ignd_l", py_name="ignd_l", optional=True),
        DgsExactOptionalProperty("iintgnd", "i", "Stored ElmTr2 field iintgnd", py_name="iintgnd", optional=True),
        DgsExactOptionalProperty("i_hvcon", "i", "Stored ElmTr2 field i_hvcon", py_name="i_hvcon", optional=True),
        DgsExactOptionalProperty("i_lvcon", "i", "Stored ElmTr2 field i_lvcon", py_name="i_lvcon", optional=True),
        DgsExactOptionalProperty("appr_status", "i", "Stored ElmTr2 field appr_status", py_name="appr_status", optional=True),
        DgsExactOptionalProperty("iperfect", "i", "Stored ElmTr2 field iperfect", py_name="iperfect", optional=True),
        DgsExactOptionalProperty("iTaps", "i", "Stored ElmTr2 field iTaps", py_name="iTaps", optional=True),
        DgsExactOptionalProperty("i_uopt", "i", "Stored ElmTr2 field i_uopt", py_name="i_uopt", optional=True),
        DgsExactOptionalProperty("i_uopt2", "i", "Stored ElmTr2 field i_uopt2", py_name="i_uopt2", optional=True),
        DgsExactOptionalProperty("ionlyPre", "i", "Stored ElmTr2 field ionlyPre", py_name="ionlyPre", optional=True),
        DgsExactOptionalProperty("i_uoptCont", "i", "Stored ElmTr2 field i_uoptCont", py_name="i_uoptCont", optional=True),
        DgsExactOptionalProperty("i_uoptCont2", "i", "Stored ElmTr2 field i_uoptCont2", py_name="i_uoptCont2", optional=True),
        DgsExactOptionalProperty("iOPFCload", "i", "Stored ElmTr2 field iOPFCload", py_name="iOPFCload", optional=True),
        DgsExactOptionalProperty("isCtrlTap", "i", "Stored ElmTr2 field isCtrlTap", py_name="isCtrlTap", optional=True),
        DgsExactOptionalProperty("isCtrlTapCont", "i", "Stored ElmTr2 field isCtrlTapCont", py_name="isCtrlTapCont", optional=True),
        DgsExactOptionalProperty("isConstrLoading", "i", "Stored ElmTr2 field isConstrLoading", py_name="isConstrLoading", optional=True),
        DgsExactOptionalProperty("isMaxLoadSoftNlin", "i", "Stored ElmTr2 field isMaxLoadSoftNlin", py_name="isMaxLoadSoftNlin", optional=True),
        DgsExactOptionalProperty("allowOutDistFacFilt", "i", "Stored ElmTr2 field allowOutDistFacFilt", py_name="allowOutDistFacFilt", optional=True),
        DgsExactOptionalProperty("allowMarginFilt", "i", "Stored ElmTr2 field allowMarginFilt", py_name="allowMarginFilt", optional=True),
        DgsExactOptionalProperty("allowCntConstrFilt", "i", "Stored ElmTr2 field allowCntConstrFilt", py_name="allowCntConstrFilt", optional=True),
        DgsExactOptionalProperty("isSepCntConstrType", "i", "Stored ElmTr2 field isSepCntConstrType", py_name="isSepCntConstrType", optional=True),
        DgsExactOptionalProperty("cntConstrType", "i", "Stored ElmTr2 field cntConstrType", py_name="cntConstrType", optional=True),
        DgsExactOptionalProperty("isSepCntMaxAllowedLoading", "i", "Stored ElmTr2 field isSepCntMaxAllowedLoading", py_name="isSepCntMaxAllowedLoading", optional=True),
        DgsExactOptionalProperty("isAllowCurativeCtrl", "i", "Stored ElmTr2 field isAllowCurativeCtrl", py_name="isAllowCurativeCtrl", optional=True),
        DgsExactOptionalProperty("ctrlUsage", "i", "Stored ElmTr2 field ctrlUsage", py_name="ctrlUsage", optional=True),
        DgsExactOptionalProperty("curativeLim", "i", "Stored ElmTr2 field curativeLim", py_name="curativeLim", optional=True),
        DgsExactOptionalProperty("isConstrLoadingPlacement", "i", "Stored ElmTr2 field isConstrLoadingPlacement", py_name="isConstrLoadingPlacement", optional=True),
        DgsExactOptionalProperty("isCtrlTapPlacement", "i", "Stored ElmTr2 field isCtrlTapPlacement", py_name="isCtrlTapPlacement", optional=True),
        DgsExactOptionalProperty("iblock", "i", "Stored ElmTr2 field iblock", py_name="iblock", optional=True),
        DgsExactOptionalProperty("ilt_op", "i", "Stored ElmTr2 field ilt_op", py_name="ilt_op", optional=True),
        DgsExactOptionalProperty("i_tapini", "i", "Stored ElmTr2 field i_tapini", py_name="i_tapini", optional=True),
        DgsExactOptionalProperty("i_tapini2", "i", "Stored ElmTr2 field i_tapini2", py_name="i_tapini2", optional=True),
        DgsExactOptionalProperty("ifrqft", "i", "Stored ElmTr2 field ifrqft", py_name="ifrqft", optional=True),
        DgsExactOptionalProperty("iansish", "i", "Stored ElmTr2 field iansish", py_name="iansish", optional=True),
        DgsExactOptionalProperty("drawInr", "i", "Stored ElmTr2 field drawInr", py_name="drawInr", optional=True),
        DgsExactOptionalProperty("fr_coldload", "i", "Stored ElmTr2 field fr_coldload", py_name="fr_coldload", optional=True),
        DgsExactOptionalProperty("iAstabint", "i", "Stored ElmTr2 field iAstabint", py_name="iAstabint", optional=True),
        DgsExactOptionalProperty("iResFlux", "i", "Stored ElmTr2 field iResFlux", py_name="iResFlux", optional=True),
        DgsExactOptionalProperty("ldcct", "r", "Stored ElmTr2 field ldcct", py_name="ldcct", optional=True),
        DgsExactOptionalProperty("ldcpt", "r", "Stored ElmTr2 field ldcpt", py_name="ldcpt", optional=True),
        DgsExactOptionalProperty("ldcrs", "r", "Stored ElmTr2 field ldcrs", py_name="ldcrs", optional=True),
        DgsExactOptionalProperty("ldcxs", "r", "Stored ElmTr2 field ldcxs", py_name="ldcxs", optional=True),
        DgsExactOptionalProperty("strf1", "r", "Stored ElmTr2 field strf1", py_name="strf1", optional=True),
        DgsExactOptionalProperty("Vtolerance", "r", "Stored ElmTr2 field Vtolerance", py_name="Vtolerance", optional=True),
        DgsExactOptionalProperty("Ptolerance", "r", "Stored ElmTr2 field Ptolerance", py_name="Ptolerance", optional=True),
        DgsExactOptionalProperty("Kpart", "r", "Stored ElmTr2 field Kpart", py_name="Kpart", optional=True),
        DgsExactOptionalProperty("re0tr_h", "r", "Stored ElmTr2 field re0tr_h", py_name="re0tr_h", optional=True),
        DgsExactOptionalProperty("xe0tr_h", "r", "Stored ElmTr2 field xe0tr_h", py_name="xe0tr_h", optional=True),
        DgsExactOptionalProperty("re0tr_l", "r", "Stored ElmTr2 field re0tr_l", py_name="re0tr_l", optional=True),
        DgsExactOptionalProperty("xe0tr_l", "r", "Stored ElmTr2 field xe0tr_l", py_name="xe0tr_l", optional=True),
        DgsExactOptionalProperty("Cg_h", "r", "Stored ElmTr2 field Cg_h", py_name="Cg_h", optional=True),
        DgsExactOptionalProperty("Cg_l", "r", "Stored ElmTr2 field Cg_l", py_name="Cg_l", optional=True),
        DgsExactOptionalProperty("Cc1_hl", "r", "Stored ElmTr2 field Cc1_hl", py_name="Cc1_hl", optional=True),
        DgsExactOptionalProperty("Cc0_hl", "r", "Stored ElmTr2 field Cc0_hl", py_name="Cc0_hl", optional=True),
        DgsExactOptionalProperty("maxload", "r", "Stored ElmTr2 field maxload", py_name="maxload", optional=True),
        DgsExactOptionalProperty("Ub_lv", "r", "Stored ElmTr2 field Ub_lv", py_name="Ub_lv", optional=True),
        DgsExactOptionalProperty("Ib_lv", "r", "Stored ElmTr2 field Ib_lv", py_name="Ib_lv", optional=True),
        DgsExactOptionalProperty("cosphib_lv", "r", "Stored ElmTr2 field cosphib_lv", py_name="cosphib_lv", optional=True),
        DgsExactOptionalProperty("Ubqmin_hv", "r", "Stored ElmTr2 field Ubqmin_hv", py_name="Ubqmin_hv", optional=True),
        DgsExactOptionalProperty("Tctrl2", "r", "Stored ElmTr2 field Tctrl2", py_name="Tctrl2", optional=True),
        DgsExactOptionalProperty("availFactor", "r", "Stored ElmTr2 field availFactor", py_name="availFactor", optional=True),
        DgsExactOptionalProperty("PsiresA", "r", "Stored ElmTr2 field PsiresA", py_name="PsiresA", optional=True),
        DgsExactOptionalProperty("PsiresB", "r", "Stored ElmTr2 field PsiresB", py_name="PsiresB", optional=True),
        DgsExactOptionalProperty("PsiresC", "r", "Stored ElmTr2 field PsiresC", py_name="PsiresC", optional=True),
        DgsExactOptionalProperty("GPSlat", "r", "Stored ElmTr2 field GPSlat", py_name="GPSlat", optional=True),
        DgsExactOptionalProperty("GPSlon", "r", "Stored ElmTr2 field GPSlon", py_name="GPSlon", optional=True),
        DgsExactOptionalProperty("scalingFacSoftConstrOpf", "r", "Stored ElmTr2 field scalingFacSoftConstrOpf", py_name="scalingFacSoftConstrOpf", optional=True),
        DgsExactOptionalProperty("scalingFacSoftConstrCost", "r", "Stored ElmTr2 field scalingFacSoftConstrCost", py_name="scalingFacSoftConstrCost", optional=True),
        DgsExactOptionalProperty("cntMaxAllowedLoading", "r", "Stored ElmTr2 field cntMaxAllowedLoading", py_name="cntMaxAllowedLoading", optional=True),
        DgsExactOptionalProperty("penaltyCosts", "r", "Stored ElmTr2 field penaltyCosts", py_name="penaltyCosts", optional=True),
        DgsExactOptionalProperty("curativeCosts", "r", "Stored ElmTr2 field curativeCosts", py_name="curativeCosts", optional=True),
        DgsExactOptionalProperty("dpl1", "r", "Stored ElmTr2 field dpl1", py_name="dpl1", optional=True),
        DgsExactOptionalProperty("dpl2", "r", "Stored ElmTr2 field dpl2", py_name="dpl2", optional=True),
        DgsExactOptionalProperty("dpl3", "r", "Stored ElmTr2 field dpl3", py_name="dpl3", optional=True),
        DgsExactOptionalProperty("dpl4", "r", "Stored ElmTr2 field dpl4", py_name="dpl4", optional=True),
        DgsExactOptionalProperty("dpl5", "r", "Stored ElmTr2 field dpl5", py_name="dpl5", optional=True),
        DgsExactOptionalProperty("gnrl_modif", "i", "Stored ElmTr2 field gnrl_modif", py_name="gnrl_modif", optional=True),
        DgsExactOptionalProperty("appr_modif", "i", "Stored ElmTr2 field appr_modif", py_name="appr_modif", optional=True),
        DgsProperty("bushv", "p", "Stored ElmTr2 reference bushv", py_name="bushv", optional=True),
        DgsProperty("buslv", "p", "Stored ElmTr2 reference buslv", py_name="buslv", optional=True),
        DgsProperty("bushvn", "p", "Stored ElmTr2 reference bushvn", py_name="bushvn", optional=True),
        DgsProperty("buslvn", "p", "Stored ElmTr2 reference buslvn", py_name="buslvn", optional=True),
        DgsProperty("pVccurve", "p", "Stored ElmTr2 reference pVccurve", py_name="pVccurve", optional=True),
        DgsProperty("p_pmeas", "p", "Stored ElmTr2 reference p_pmeas", py_name="p_pmeas", optional=True),
        DgsProperty("p_cub2", "p", "Stored ElmTr2 reference p_cub2", py_name="p_cub2", optional=True),
        DgsProperty("tapctrl", "p", "Stored ElmTr2 reference tapctrl", py_name="tapctrl", optional=True),
        DgsProperty("doc_id", "p", "Stored ElmTr2 reference doc_id", py_name="doc_id", optional=True),
        DgsProperty("pOwner", "p", "Stored ElmTr2 reference pOwner", py_name="pOwner", optional=True),
        DgsProperty("pOperator", "p", "Stored ElmTr2 reference pOperator", py_name="pOperator", optional=True),
        DgsProperty("pStoch", "p", "Stored ElmTr2 reference pStoch", py_name="pStoch", optional=True),
        DgsProperty("pldc", "p", "Stored ElmTr2 reference pldc", py_name="pldc", optional=True),
        DgsProperty("pMeteo", "p", "Stored ElmTr2 reference pMeteo", py_name="pMeteo", optional=True),
        DgsProperty("root_id", "p", "Stored ElmTr2 reference root_id", py_name="root_id", optional=True),
        DgsExactOptionalProperty("cimRdfId", "a:2048", "Stored ElmTr2 cimRdfId", py_name="cimRdfId", optional=True),
        DgsExactOptionalProperty("desc", "a:2048", "Stored ElmTr2 desc", py_name="desc", optional=True),
        DgsExactOptionalProperty("sOpComment", "a:2048", "Stored ElmTr2 sOpComment", py_name="sOpComment", optional=True),
    ]

    def __init__(self) -> None:
        self.mTaps: List[List[float | None]] = list()
        self.coldloadtab2: List[List[float | None]] = list()
        self.pfd_matrix_columns: dict[str, int] = dict()
        # Retain optional native controller selectors even before dynamic binding.
        self.iIntTapCtrl: int = 0
        self.Tctrl: float = 0.5
        self.Kqctrl: float = 0.1
        self.Kpctrl: float = 0.1
        self.imldc: str = "V"
        self.psetp: float = 0.0
        self.psp_low: float = 0.0
        self.psp_up: float = 0.0
        self.qsetp: float = 0.0
        self.qsp_low: float = 0.0
        self.qsp_up: float = 0.0
        self.i_cont: int = 0
        self.i_rem: int = 0
        self.p_rem: str = ""
        self.p_cub: str = ""
        self.uset_mode: int = 0
        self.iMeasLoc: int = 0
        self.nntap2: int = 0
        self.ID: str = ""
        self.loc_name: str = ""
        self.fold_id: str = ""
        self.typ_id: str = ""
        self.pRating: str = ""
        self.outserv: int = 0
        self.c_nntap: int | None = None
        self.nntap: int = 0
        self.sernum: str = ""
        self.constr: int = 0
        self.chr_name: str = ""
        self.cgnd_h: int = 0
        self.cgnd_l: int = 0
        self.i_auto: int = 0
        self.ntrcn: int = 0
        self.ratfac: float = 1.0
        self.for_name: str = ""
        self.ntnum: int = 1
        self.usetp: float = 0.0
        self.usp_low: float = 0.0
        self.usp_up: float = 0.0
        self.t2ldc: int = 0
        self.mTaps_SIZEROW: int = 0
        self.mTaps_SIZECOL: int = 0
        self.i_eahv: int = 0
        self.i_ealv: int = 0
        self.dat_src: str | None = None
        self.gnrl_modby: str | None = None
        self.imldc2: str | None = None
        self.commissionDate: str | None = None
        self.appr_modby: str | None = None
        self.iSchemeStatus: int | None = None
        self.iZoneBus: int | None = None
        self.iAreaBus: int | None = None
        self.lossAssign: int | None = None
        self.optaplimit: int | None = None
        self.optapmin: int | None = None
        self.optapmax: int | None = None
        self.optap2min: int | None = None
        self.optap2max: int | None = None
        self.ilcph: int | None = None
        self.ildc: int | None = None
        self.icomp: int | None = None
        self.iPpart: int | None = None
        self.ntrcn2: int | None = None
        self.i_cont2: int | None = None
        self.t2ldc2: int | None = None
        self.i_rem2: int | None = None
        self.iopt_hf: int | None = None
        self.ifc: int | None = None
        self.ignd_h: int | None = None
        self.ignd_l: int | None = None
        self.iintgnd: int | None = None
        self.i_hvcon: int | None = None
        self.i_lvcon: int | None = None
        self.appr_status: int | None = None
        self.iperfect: int | None = None
        self.iTaps: int | None = None
        self.i_uopt: int | None = None
        self.i_uopt2: int | None = None
        self.ionlyPre: int | None = None
        self.i_uoptCont: int | None = None
        self.i_uoptCont2: int | None = None
        self.iOPFCload: int | None = None
        self.isCtrlTap: int | None = None
        self.isCtrlTapCont: int | None = None
        self.isConstrLoading: int | None = None
        self.isMaxLoadSoftNlin: int | None = None
        self.allowOutDistFacFilt: int | None = None
        self.allowMarginFilt: int | None = None
        self.allowCntConstrFilt: int | None = None
        self.isSepCntConstrType: int | None = None
        self.cntConstrType: int | None = None
        self.isSepCntMaxAllowedLoading: int | None = None
        self.isAllowCurativeCtrl: int | None = None
        self.ctrlUsage: int | None = None
        self.curativeLim: int | None = None
        self.isConstrLoadingPlacement: int | None = None
        self.isCtrlTapPlacement: int | None = None
        self.iblock: int | None = None
        self.ilt_op: int | None = None
        self.i_tapini: int | None = None
        self.i_tapini2: int | None = None
        self.ifrqft: int | None = None
        self.iansish: int | None = None
        self.drawInr: int | None = None
        self.fr_coldload: int | None = None
        self.iAstabint: int | None = None
        self.iResFlux: int | None = None
        self.ldcct: float | None = None
        self.ldcpt: float | None = None
        self.ldcrs: float | None = None
        self.ldcxs: float | None = None
        self.strf1: float | None = None
        self.Vtolerance: float | None = None
        self.Ptolerance: float | None = None
        self.Kpart: float | None = None
        self.re0tr_h: float | None = None
        self.xe0tr_h: float | None = None
        self.re0tr_l: float | None = None
        self.xe0tr_l: float | None = None
        self.Cg_h: float | None = None
        self.Cg_l: float | None = None
        self.Cc1_hl: float | None = None
        self.Cc0_hl: float | None = None
        self.maxload: float | None = None
        self.Ub_lv: float | None = None
        self.Ib_lv: float | None = None
        self.cosphib_lv: float | None = None
        self.Ubqmin_hv: float | None = None
        self.Tctrl2: float | None = None
        self.availFactor: float | None = None
        self.PsiresA: float | None = None
        self.PsiresB: float | None = None
        self.PsiresC: float | None = None
        self.GPSlat: float | None = None
        self.GPSlon: float | None = None
        self.scalingFacSoftConstrOpf: float | None = None
        self.scalingFacSoftConstrCost: float | None = None
        self.cntMaxAllowedLoading: float | None = None
        self.penaltyCosts: float | None = None
        self.curativeCosts: float | None = None
        self.dpl1: float | None = None
        self.dpl2: float | None = None
        self.dpl3: float | None = None
        self.dpl4: float | None = None
        self.dpl5: float | None = None
        self.gnrl_modif: int | None = None
        self.appr_modif: int | None = None
        self.bushv: str | None = None
        self.buslv: str | None = None
        self.bushvn: str | None = None
        self.buslvn: str | None = None
        self.pVccurve: str | None = None
        self.p_pmeas: str | None = None
        self.p_cub2: str | None = None
        self.tapctrl: str | None = None
        self.doc_id: str | None = None
        self.pOwner: str | None = None
        self.pOperator: str | None = None
        self.pStoch: str | None = None
        self.pldc: str | None = None
        self.pMeteo: str | None = None
        self.root_id: str | None = None
        self.cimRdfId: str | None = None
        self.desc: str | None = None
        self.sOpComment: str | None = None

    @classmethod
    def parse_line(cls, line: str, header_map: dict[str, int]) -> "ElmTr2":
        """Read the transformer and its exported variable tap tables.

        :param line: Raw DGS row.
        :param header_map: DGS field-to-column mapping.
        :return: Parsed transformer.
        """
        obj: ElmTr2 = super().parse_line(line, header_map)
        parts: List[str] = split_dgs_line(line)
        if "mTaps:SIZEROW" in header_map:
            obj.mTaps = parse_dgs_real_matrix(parts, header_map, "mTaps")
            obj.pfd_matrix_columns["mTaps"] = bounded_dgs_matrix_columns(parts, header_map, "mTaps")
        else:
            pass
        if "coldloadtab2:SIZEROW" in header_map:
            obj.coldloadtab2 = parse_dgs_real_matrix(parts, header_map, "coldloadtab2")
            obj.pfd_matrix_columns["coldloadtab2"] = bounded_dgs_matrix_columns(parts, header_map, "coldloadtab2")
        else:
            pass
        return obj

# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsexactoptionalproperty import DgsExactOptionalProperty
from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty



from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement



class ElmTr4(DGSElement):
    __slots__ = (
        "ID",
        "OP",
        "loc_name",
        "fold_id",
        "typ_id",
        "outserv",
        "nt4nm",
        "ictrlside",
        "ntrcn",
        "usetp",
        "usp_low",
        "usp_up",
        "chr_name",
        "for_name",
        "Inom_l3",
        "Inom_l2",
        "Inom_l1",
        "Inom_h0",
        "Snom_l3",
        "Snom_l2",
        "Snom_l1",
        "Snom_h0",
        "Snom_l3_a",
        "Snom_l2_a",
        "Snom_l1_a",
        "Snom_h0_a",
        "xSbasepu_lv3",
        "xSbasepu_lv2",
        "xSbasepu_lv1",
        "xSbasepu_hv0",
        "rSbasepu_lv3",
        "rSbasepu_lv2",
        "rSbasepu_lv1",
        "rSbasepu_hv0",
        "xSbasepu_l2l3",
        "xSbasepu_l1l3",
        "xSbasepu_l1l2",
        "xSbasepu_h0l3",
        "xSbasepu_h0l2",
        "xSbasepu_h0l1",
        "rSbasepu_l2l3",
        "rSbasepu_l1l3",
        "rSbasepu_l1l2",
        "rSbasepu_h0l3",
        "rSbasepu_h0l2",
        "rSbasepu_h0l1",
        "x0Sbasepu_lv3",
        "x0Sbasepu_lv2",
        "x0Sbasepu_lv1",
        "x0Sbasepu_hv0",
        "r0Sbasepu_lv3",
        "r0Sbasepu_lv2",
        "r0Sbasepu_lv1",
        "r0Sbasepu_hv0",
        "bSbasepu",
        "pT_lv3",
        "pT_lv2",
        "pT_lv1",
        "pT_hv0",
        "i_tapini_lv3",
        "i_tapini_lv2",
        "i_tapini_lv1",
        "i_tapini_hv0",
        "ntap_h0",
        "ntap_l1",
        "ntap_l2",
        "ntap_l3",
        "busl3",
        "busl2",
        "busl1",
        "bush0",
        "cpSubstat",
        "cpArea",
        "cpZone",
        "cpGrid",
        "GPSlon",
        "GPSlat",
        "maxload",
        "ratfac_l3",
        "ratfac_l2",
        "ratfac_l1",
        "ratfac_h0",
        "desc_0",
        "desc_1",
        "desc_2",
        "desc_3",
        "commissionDate",
        "sernum",
        "dat_src",
        "gnrl_modby",
        "imldc",
        "lodt3",
        "appr_modby",
        "iSchemeStatus",
        "iZoneBus",
        "iAreaBus",
        "lossAssign",
        "ilcph",
        "t4ldc",
        "optaplimit",
        "optapmin_h0",
        "optapmax_h0",
        "optapmin_l1",
        "optapmax_l1",
        "optapmin_l2",
        "optapmax_l2",
        "optapmin_l3",
        "optapmax_l3",
        "i_rem",
        "i_cont",
        "uset_mode",
        "iPpart",
        "ignd_hv0",
        "ignd_lv1",
        "ignd_lv2",
        "ignd_lv3",
        "ifc",
        "constr",
        "appr_status",
        "iperfect",
        "i_tapopt_hv0",
        "i_tapopt_lv1",
        "i_tapopt_lv2",
        "i_tapopt_lv3",
        "i_tapoptCont_hv0",
        "i_tapoptCont_lv1",
        "i_tapoptCont_lv2",
        "i_tapoptCont_lv3",
        "ionlyPre",
        "iOPFCload",
        "isCtrlTapLV1",
        "isCtrlTapLV2",
        "isCtrlTapLV3",
        "isCtrlTapHV",
        "isCtrlTapLV1Cont",
        "isCtrlTapLV2Cont",
        "isCtrlTapLV3Cont",
        "isCtrlTapHVCont",
        "isConstrLoading",
        "isMaxLoadSoftNlin",
        "allowOutDistFacFilt",
        "allowMarginFilt",
        "allowCntConstrFilt",
        "isSepCntConstrType",
        "cntConstrType",
        "isSepCntMaxAllowedLoading",
        "isAllowCurativeCtrl",
        "ctrlUsageHV",
        "curativeLimHV",
        "ctrlUsageLV1",
        "curativeLimLV1",
        "ctrlUsageLV2",
        "curativeLimLV2",
        "ctrlUsageLV3",
        "curativeLimLV3",
        "isConstrLoadingPlacement",
        "isCtrlTapLV1Placement",
        "isCtrlTapLV2Placement",
        "isCtrlTapLV3Placement",
        "isCtrlTapHVPlacement",
        "ildc",
        "iIntTapCtrl",
        "icomp",
        "iwinding",
        "ifrqft",
        "iansish",
        "drawInr",
        "fr_coldload",
        "iAstabint",
        "iResFlux",
        "psetp",
        "qsetp",
        "Tctrl",
        "Kqctrl",
        "Kpctrl",
        "psp_up",
        "psp_low",
        "qsp_up",
        "Ptolerance",
        "qsp_low",
        "Kpart",
        "re0hv0",
        "re0lv1",
        "re0lv2",
        "re0lv3",
        "xe0hv0",
        "xe0lv1",
        "xe0lv2",
        "xe0lv3",
        "Vtolerance",
        "availFactor",
        "PsiresA",
        "PsiresB",
        "PsiresC",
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
        "root_id",
        "p_rem",
        "p_cub",
        "tapctrl",
        "p_pmeas",
        "doc_id",
        "pOwner",
        "pOperator",
        "pStoch",
        "pldc",
        "pVccurve",
        "pRating_hv0",
        "pRating_lv1",
        "pRating_lv2",
        "pRating_lv3",
        "pMeteo",
    )
    element_type = 'ElmTr4'
    properties_list = [
        DgsProperty('ID', 'a:40', 'Unique identifier for DGS file', py_name='ID'),
        DgsProperty('OP', 'a:1', 'Operation flag', py_name='OP'),
        DgsProperty('loc_name', 'a:80', 'Name', py_name='loc_name'),
        DgsProperty('fold_id', 'p', 'In Folder', py_name='fold_id'),
        DgsProperty('typ_id', 'p', 'Type in TypTr4', py_name='typ_id'),
        DgsProperty('outserv', 'i', 'Out of Service', py_name='outserv'),
        DgsProperty('nt4nm', 'i', 'Number of parallel transformers', py_name='nt4nm'),

        DgsProperty('ictrlside', 'i', 'Controlled Side', py_name='ictrlside'),
        DgsProperty('ntrcn', 'i', 'Control Node Number', py_name='ntrcn'),
        DgsProperty('usetp', 'r', 'Voltage Setpoint in p.u.', py_name='usetp'),
        DgsProperty('usp_low', 'r', 'Lower Voltage Setpoint Limit in p.u.', py_name='usp_low'),
        DgsProperty('usp_up', 'r', 'Upper Voltage Setpoint Limit in p.u.', py_name='usp_up'),
        DgsProperty('chr_name', 'a:40', 'Characteristic Name', py_name='chr_name'),
        DgsProperty('for_name', 'a:100', 'Foreign Key', py_name='for_name'),

        DgsProperty('Inom_l3', 'r', 'Nominal Current LV3 in kA', py_name='Inom_l3'),
        DgsProperty('Inom_l2', 'r', 'Nominal Current LV2 in kA', py_name='Inom_l2'),
        DgsProperty('Inom_l1', 'r', 'Nominal Current LV1 in kA', py_name='Inom_l1'),
        DgsProperty('Inom_h0', 'r', 'Nominal Current HV in kA', py_name='Inom_h0'),

        DgsProperty('Snom_l3', 'r', 'Nominal Power LV3 in MVA', py_name='Snom_l3'),
        DgsProperty('Snom_l2', 'r', 'Nominal Power LV2 in MVA', py_name='Snom_l2'),
        DgsProperty('Snom_l1', 'r', 'Nominal Power LV1 in MVA', py_name='Snom_l1'),
        DgsProperty('Snom_h0', 'r', 'Nominal Power HV in MVA', py_name='Snom_h0'),

        DgsProperty('Snom_l3_a', 'r', 'Actual Nominal Power LV3 in MVA', py_name='Snom_l3_a'),
        DgsProperty('Snom_l2_a', 'r', 'Actual Nominal Power LV2 in MVA', py_name='Snom_l2_a'),
        DgsProperty('Snom_l1_a', 'r', 'Actual Nominal Power LV1 in MVA', py_name='Snom_l1_a'),
        DgsProperty('Snom_h0_a', 'r', 'Actual Nominal Power HV in MVA', py_name='Snom_h0_a'),

        DgsProperty('xSbasepu_lv3', 'r', 'Positive Sequence Reactance LV3 in p.u.', py_name='xSbasepu_lv3'),
        DgsProperty('xSbasepu_lv2', 'r', 'Positive Sequence Reactance LV2 in p.u.', py_name='xSbasepu_lv2'),
        DgsProperty('xSbasepu_lv1', 'r', 'Positive Sequence Reactance LV1 in p.u.', py_name='xSbasepu_lv1'),
        DgsProperty('xSbasepu_hv0', 'r', 'Positive Sequence Reactance HV in p.u.', py_name='xSbasepu_hv0'),

        DgsProperty('rSbasepu_lv3', 'r', 'Positive Sequence Resistance LV3 in p.u.', py_name='rSbasepu_lv3'),
        DgsProperty('rSbasepu_lv2', 'r', 'Positive Sequence Resistance LV2 in p.u.', py_name='rSbasepu_lv2'),
        DgsProperty('rSbasepu_lv1', 'r', 'Positive Sequence Resistance LV1 in p.u.', py_name='rSbasepu_lv1'),
        DgsProperty('rSbasepu_hv0', 'r', 'Positive Sequence Resistance HV in p.u.', py_name='rSbasepu_hv0'),

        DgsProperty('xSbasepu_l2l3', 'r', 'Positive Sequence Reactance LV2-LV3 in p.u.', py_name='xSbasepu_l2l3'),
        DgsProperty('xSbasepu_l1l3', 'r', 'Positive Sequence Reactance LV1-LV3 in p.u.', py_name='xSbasepu_l1l3'),
        DgsProperty('xSbasepu_l1l2', 'r', 'Positive Sequence Reactance LV1-LV2 in p.u.', py_name='xSbasepu_l1l2'),
        DgsProperty('xSbasepu_h0l3', 'r', 'Positive Sequence Reactance HV-LV3 in p.u.', py_name='xSbasepu_h0l3'),
        DgsProperty('xSbasepu_h0l2', 'r', 'Positive Sequence Reactance HV-LV2 in p.u.', py_name='xSbasepu_h0l2'),
        DgsProperty('xSbasepu_h0l1', 'r', 'Positive Sequence Reactance HV-LV1 in p.u.', py_name='xSbasepu_h0l1'),

        DgsProperty('rSbasepu_l2l3', 'r', 'Positive Sequence Resistance LV2-LV3 in p.u.', py_name='rSbasepu_l2l3'),
        DgsProperty('rSbasepu_l1l3', 'r', 'Positive Sequence Resistance LV1-LV3 in p.u.', py_name='rSbasepu_l1l3'),
        DgsProperty('rSbasepu_l1l2', 'r', 'Positive Sequence Resistance LV1-LV2 in p.u.', py_name='rSbasepu_l1l2'),
        DgsProperty('rSbasepu_h0l3', 'r', 'Positive Sequence Resistance HV-LV3 in p.u.', py_name='rSbasepu_h0l3'),
        DgsProperty('rSbasepu_h0l2', 'r', 'Positive Sequence Resistance HV-LV2 in p.u.', py_name='rSbasepu_h0l2'),
        DgsProperty('rSbasepu_h0l1', 'r', 'Positive Sequence Resistance HV-LV1 in p.u.', py_name='rSbasepu_h0l1'),

        DgsProperty('x0Sbasepu_lv3', 'r', 'Zero Sequence Reactance LV3 in p.u.', py_name='x0Sbasepu_lv3'),
        DgsProperty('x0Sbasepu_lv2', 'r', 'Zero Sequence Reactance LV2 in p.u.', py_name='x0Sbasepu_lv2'),
        DgsProperty('x0Sbasepu_lv1', 'r', 'Zero Sequence Reactance LV1 in p.u.', py_name='x0Sbasepu_lv1'),
        DgsProperty('x0Sbasepu_hv0', 'r', 'Zero Sequence Reactance HV in p.u.', py_name='x0Sbasepu_hv0'),

        DgsProperty('r0Sbasepu_lv3', 'r', 'Zero Sequence Resistance LV3 in p.u.', py_name='r0Sbasepu_lv3'),
        DgsProperty('r0Sbasepu_lv2', 'r', 'Zero Sequence Resistance LV2 in p.u.', py_name='r0Sbasepu_lv2'),
        DgsProperty('r0Sbasepu_lv1', 'r', 'Zero Sequence Resistance LV1 in p.u.', py_name='r0Sbasepu_lv1'),
        DgsProperty('r0Sbasepu_hv0', 'r', 'Zero Sequence Resistance HV in p.u.', py_name='r0Sbasepu_hv0'),

        DgsProperty('bSbasepu', 'r', 'Magnetizing Susceptance in p.u.', py_name='bSbasepu'),

        DgsProperty('pT_lv3', 'a', 'Tap Position LV3', py_name='pT_lv3'),
        DgsProperty('pT_lv2', 'a', 'Tap Position LV2', py_name='pT_lv2'),
        DgsProperty('pT_lv1', 'a', 'Tap Position LV1', py_name='pT_lv1'),
        DgsProperty('pT_hv0', 'a', 'Tap Position HV', py_name='pT_hv0'),

        DgsProperty('ntap_h0', 'i', 'Tap position HV', py_name='ntap_h0'),
        DgsProperty('ntap_l1', 'i', 'Tap position LV1', py_name='ntap_l1'),
        DgsProperty('ntap_l2', 'i', 'Tap position LV2', py_name='ntap_l2'),
        DgsProperty('ntap_l3', 'i', 'Tap position LV3', py_name='ntap_l3'),

        DgsProperty('i_tapini_lv3', 'i', 'Initial Tap Position LV3', py_name='i_tapini_lv3'),
        DgsProperty('i_tapini_lv2', 'i', 'Initial Tap Position LV2', py_name='i_tapini_lv2'),
        DgsProperty('i_tapini_lv1', 'i', 'Initial Tap Position LV1', py_name='i_tapini_lv1'),
        DgsProperty('i_tapini_hv0', 'i', 'Initial Tap Position HV', py_name='i_tapini_hv0'),

        DgsProperty('busl3', 'p', 'LV3 Terminal in ElmTerm', py_name='busl3'),
        DgsProperty('busl2', 'p', 'LV2 Terminal in ElmTerm', py_name='busl2'),
        DgsProperty('busl1', 'p', 'LV1 Terminal in ElmTerm', py_name='busl1'),
        DgsProperty('bush0', 'p', 'HV Terminal in ElmTerm', py_name='bush0'),

        DgsProperty('cpSubstat', 'p', 'Substation in ElmSubstat', py_name='cpSubstat'),
        DgsProperty('cpArea', 'p', 'Area in ElmArea', py_name='cpArea'),
        DgsProperty('cpZone', 'p', 'Zone in ElmZone', py_name='cpZone'),
        DgsProperty('cpGrid', 'p', 'Grid Reference', py_name='cpGrid'),

        DgsProperty('GPSlon', 'r', 'Longitude / Easting in deg', py_name='GPSlon'),
        DgsProperty('GPSlat', 'r', 'Latitude / Northing in deg', py_name='GPSlat'),

        DgsProperty('maxload', 'r', 'Maximum Loading in percent', py_name='maxload'),
        DgsProperty('ratfac_l3', 'r', 'Rating Factor LV3', py_name='ratfac_l3'),
        DgsProperty('ratfac_l2', 'r', 'Rating Factor LV2', py_name='ratfac_l2'),
        DgsProperty('ratfac_l1', 'r', 'Rating Factor LV1', py_name='ratfac_l1'),
        DgsProperty('ratfac_h0', 'r', 'Rating Factor HV', py_name='ratfac_h0'),

        DgsProperty('desc:0', 'a', 'Description Line 0', py_name='desc_0'),
        DgsProperty('desc:1', 'a', 'Description Line 1', py_name='desc_1'),
        DgsProperty('desc:2', 'a', 'Description Line 2', py_name='desc_2'),
        DgsProperty('desc:3', 'a', 'Description Line 3', py_name='desc_3'),

        DgsProperty('commissionDate', 'a:21', 'Commissioning Date', py_name='commissionDate'),
        DgsProperty('sernum', 'a:40', 'Serial Number', py_name='sernum'),
        DgsProperty('dat_src', 'a:6', 'Data Source', py_name='dat_src'),
        DgsExactOptionalProperty("gnrl_modby", "a:80", "Stored ElmTr4 field gnrl_modby", py_name="gnrl_modby", optional=True),
        DgsExactOptionalProperty("imldc", "a:2", "Stored ElmTr4 field imldc", py_name="imldc", optional=True),
        DgsExactOptionalProperty("lodt3", "a:4", "Stored ElmTr4 field lodt3", py_name="lodt3", optional=True),
        DgsExactOptionalProperty("appr_modby", "a:80", "Stored ElmTr4 field appr_modby", py_name="appr_modby", optional=True),
        DgsExactOptionalProperty("iSchemeStatus", "i", "Stored ElmTr4 field iSchemeStatus", py_name="iSchemeStatus", optional=True),
        DgsExactOptionalProperty("iZoneBus", "i", "Stored ElmTr4 field iZoneBus", py_name="iZoneBus", optional=True),
        DgsExactOptionalProperty("iAreaBus", "i", "Stored ElmTr4 field iAreaBus", py_name="iAreaBus", optional=True),
        DgsExactOptionalProperty("lossAssign", "i", "Stored ElmTr4 field lossAssign", py_name="lossAssign", optional=True),
        DgsExactOptionalProperty("ilcph", "i", "Stored ElmTr4 field ilcph", py_name="ilcph", optional=True),
        DgsExactOptionalProperty("t4ldc", "i", "Stored ElmTr4 field t4ldc", py_name="t4ldc", optional=True),
        DgsExactOptionalProperty("optaplimit", "i", "Stored ElmTr4 field optaplimit", py_name="optaplimit", optional=True),
        DgsExactOptionalProperty("optapmin_h0", "i", "Stored ElmTr4 field optapmin_h0", py_name="optapmin_h0", optional=True),
        DgsExactOptionalProperty("optapmax_h0", "i", "Stored ElmTr4 field optapmax_h0", py_name="optapmax_h0", optional=True),
        DgsExactOptionalProperty("optapmin_l1", "i", "Stored ElmTr4 field optapmin_l1", py_name="optapmin_l1", optional=True),
        DgsExactOptionalProperty("optapmax_l1", "i", "Stored ElmTr4 field optapmax_l1", py_name="optapmax_l1", optional=True),
        DgsExactOptionalProperty("optapmin_l2", "i", "Stored ElmTr4 field optapmin_l2", py_name="optapmin_l2", optional=True),
        DgsExactOptionalProperty("optapmax_l2", "i", "Stored ElmTr4 field optapmax_l2", py_name="optapmax_l2", optional=True),
        DgsExactOptionalProperty("optapmin_l3", "i", "Stored ElmTr4 field optapmin_l3", py_name="optapmin_l3", optional=True),
        DgsExactOptionalProperty("optapmax_l3", "i", "Stored ElmTr4 field optapmax_l3", py_name="optapmax_l3", optional=True),
        DgsExactOptionalProperty("i_rem", "i", "Stored ElmTr4 field i_rem", py_name="i_rem", optional=True),
        DgsExactOptionalProperty("i_cont", "i", "Stored ElmTr4 field i_cont", py_name="i_cont", optional=True),
        DgsExactOptionalProperty("uset_mode", "i", "Stored ElmTr4 field uset_mode", py_name="uset_mode", optional=True),
        DgsExactOptionalProperty("iPpart", "i", "Stored ElmTr4 field iPpart", py_name="iPpart", optional=True),
        DgsExactOptionalProperty("ignd_hv0", "i", "Stored ElmTr4 field ignd_hv0", py_name="ignd_hv0", optional=True),
        DgsExactOptionalProperty("ignd_lv1", "i", "Stored ElmTr4 field ignd_lv1", py_name="ignd_lv1", optional=True),
        DgsExactOptionalProperty("ignd_lv2", "i", "Stored ElmTr4 field ignd_lv2", py_name="ignd_lv2", optional=True),
        DgsExactOptionalProperty("ignd_lv3", "i", "Stored ElmTr4 field ignd_lv3", py_name="ignd_lv3", optional=True),
        DgsExactOptionalProperty("ifc", "i", "Stored ElmTr4 field ifc", py_name="ifc", optional=True),
        DgsExactOptionalProperty("constr", "i", "Stored ElmTr4 field constr", py_name="constr", optional=True),
        DgsExactOptionalProperty("appr_status", "i", "Stored ElmTr4 field appr_status", py_name="appr_status", optional=True),
        DgsExactOptionalProperty("iperfect", "i", "Stored ElmTr4 field iperfect", py_name="iperfect", optional=True),
        DgsExactOptionalProperty("i_tapopt_hv0", "i", "Stored ElmTr4 field i_tapopt_hv0", py_name="i_tapopt_hv0", optional=True),
        DgsExactOptionalProperty("i_tapopt_lv1", "i", "Stored ElmTr4 field i_tapopt_lv1", py_name="i_tapopt_lv1", optional=True),
        DgsExactOptionalProperty("i_tapopt_lv2", "i", "Stored ElmTr4 field i_tapopt_lv2", py_name="i_tapopt_lv2", optional=True),
        DgsExactOptionalProperty("i_tapopt_lv3", "i", "Stored ElmTr4 field i_tapopt_lv3", py_name="i_tapopt_lv3", optional=True),
        DgsExactOptionalProperty("i_tapoptCont_hv0", "i", "Stored ElmTr4 field i_tapoptCont_hv0", py_name="i_tapoptCont_hv0", optional=True),
        DgsExactOptionalProperty("i_tapoptCont_lv1", "i", "Stored ElmTr4 field i_tapoptCont_lv1", py_name="i_tapoptCont_lv1", optional=True),
        DgsExactOptionalProperty("i_tapoptCont_lv2", "i", "Stored ElmTr4 field i_tapoptCont_lv2", py_name="i_tapoptCont_lv2", optional=True),
        DgsExactOptionalProperty("i_tapoptCont_lv3", "i", "Stored ElmTr4 field i_tapoptCont_lv3", py_name="i_tapoptCont_lv3", optional=True),
        DgsExactOptionalProperty("ionlyPre", "i", "Stored ElmTr4 field ionlyPre", py_name="ionlyPre", optional=True),
        DgsExactOptionalProperty("iOPFCload", "i", "Stored ElmTr4 field iOPFCload", py_name="iOPFCload", optional=True),
        DgsExactOptionalProperty("isCtrlTapLV1", "i", "Stored ElmTr4 field isCtrlTapLV1", py_name="isCtrlTapLV1", optional=True),
        DgsExactOptionalProperty("isCtrlTapLV2", "i", "Stored ElmTr4 field isCtrlTapLV2", py_name="isCtrlTapLV2", optional=True),
        DgsExactOptionalProperty("isCtrlTapLV3", "i", "Stored ElmTr4 field isCtrlTapLV3", py_name="isCtrlTapLV3", optional=True),
        DgsExactOptionalProperty("isCtrlTapHV", "i", "Stored ElmTr4 field isCtrlTapHV", py_name="isCtrlTapHV", optional=True),
        DgsExactOptionalProperty("isCtrlTapLV1Cont", "i", "Stored ElmTr4 field isCtrlTapLV1Cont", py_name="isCtrlTapLV1Cont", optional=True),
        DgsExactOptionalProperty("isCtrlTapLV2Cont", "i", "Stored ElmTr4 field isCtrlTapLV2Cont", py_name="isCtrlTapLV2Cont", optional=True),
        DgsExactOptionalProperty("isCtrlTapLV3Cont", "i", "Stored ElmTr4 field isCtrlTapLV3Cont", py_name="isCtrlTapLV3Cont", optional=True),
        DgsExactOptionalProperty("isCtrlTapHVCont", "i", "Stored ElmTr4 field isCtrlTapHVCont", py_name="isCtrlTapHVCont", optional=True),
        DgsExactOptionalProperty("isConstrLoading", "i", "Stored ElmTr4 field isConstrLoading", py_name="isConstrLoading", optional=True),
        DgsExactOptionalProperty("isMaxLoadSoftNlin", "i", "Stored ElmTr4 field isMaxLoadSoftNlin", py_name="isMaxLoadSoftNlin", optional=True),
        DgsExactOptionalProperty("allowOutDistFacFilt", "i", "Stored ElmTr4 field allowOutDistFacFilt", py_name="allowOutDistFacFilt", optional=True),
        DgsExactOptionalProperty("allowMarginFilt", "i", "Stored ElmTr4 field allowMarginFilt", py_name="allowMarginFilt", optional=True),
        DgsExactOptionalProperty("allowCntConstrFilt", "i", "Stored ElmTr4 field allowCntConstrFilt", py_name="allowCntConstrFilt", optional=True),
        DgsExactOptionalProperty("isSepCntConstrType", "i", "Stored ElmTr4 field isSepCntConstrType", py_name="isSepCntConstrType", optional=True),
        DgsExactOptionalProperty("cntConstrType", "i", "Stored ElmTr4 field cntConstrType", py_name="cntConstrType", optional=True),
        DgsExactOptionalProperty("isSepCntMaxAllowedLoading", "i", "Stored ElmTr4 field isSepCntMaxAllowedLoading", py_name="isSepCntMaxAllowedLoading", optional=True),
        DgsExactOptionalProperty("isAllowCurativeCtrl", "i", "Stored ElmTr4 field isAllowCurativeCtrl", py_name="isAllowCurativeCtrl", optional=True),
        DgsExactOptionalProperty("ctrlUsageHV", "i", "Stored ElmTr4 field ctrlUsageHV", py_name="ctrlUsageHV", optional=True),
        DgsExactOptionalProperty("curativeLimHV", "i", "Stored ElmTr4 field curativeLimHV", py_name="curativeLimHV", optional=True),
        DgsExactOptionalProperty("ctrlUsageLV1", "i", "Stored ElmTr4 field ctrlUsageLV1", py_name="ctrlUsageLV1", optional=True),
        DgsExactOptionalProperty("curativeLimLV1", "i", "Stored ElmTr4 field curativeLimLV1", py_name="curativeLimLV1", optional=True),
        DgsExactOptionalProperty("ctrlUsageLV2", "i", "Stored ElmTr4 field ctrlUsageLV2", py_name="ctrlUsageLV2", optional=True),
        DgsExactOptionalProperty("curativeLimLV2", "i", "Stored ElmTr4 field curativeLimLV2", py_name="curativeLimLV2", optional=True),
        DgsExactOptionalProperty("ctrlUsageLV3", "i", "Stored ElmTr4 field ctrlUsageLV3", py_name="ctrlUsageLV3", optional=True),
        DgsExactOptionalProperty("curativeLimLV3", "i", "Stored ElmTr4 field curativeLimLV3", py_name="curativeLimLV3", optional=True),
        DgsExactOptionalProperty("isConstrLoadingPlacement", "i", "Stored ElmTr4 field isConstrLoadingPlacement", py_name="isConstrLoadingPlacement", optional=True),
        DgsExactOptionalProperty("isCtrlTapLV1Placement", "i", "Stored ElmTr4 field isCtrlTapLV1Placement", py_name="isCtrlTapLV1Placement", optional=True),
        DgsExactOptionalProperty("isCtrlTapLV2Placement", "i", "Stored ElmTr4 field isCtrlTapLV2Placement", py_name="isCtrlTapLV2Placement", optional=True),
        DgsExactOptionalProperty("isCtrlTapLV3Placement", "i", "Stored ElmTr4 field isCtrlTapLV3Placement", py_name="isCtrlTapLV3Placement", optional=True),
        DgsExactOptionalProperty("isCtrlTapHVPlacement", "i", "Stored ElmTr4 field isCtrlTapHVPlacement", py_name="isCtrlTapHVPlacement", optional=True),
        DgsExactOptionalProperty("ildc", "i", "Stored ElmTr4 field ildc", py_name="ildc", optional=True),
        DgsExactOptionalProperty("iIntTapCtrl", "i", "Stored ElmTr4 field iIntTapCtrl", py_name="iIntTapCtrl", optional=True),
        DgsExactOptionalProperty("icomp", "i", "Stored ElmTr4 field icomp", py_name="icomp", optional=True),
        DgsExactOptionalProperty("iwinding", "i", "Stored ElmTr4 field iwinding", py_name="iwinding", optional=True),
        DgsExactOptionalProperty("ifrqft", "i", "Stored ElmTr4 field ifrqft", py_name="ifrqft", optional=True),
        DgsExactOptionalProperty("iansish", "i", "Stored ElmTr4 field iansish", py_name="iansish", optional=True),
        DgsExactOptionalProperty("drawInr", "i", "Stored ElmTr4 field drawInr", py_name="drawInr", optional=True),
        DgsExactOptionalProperty("fr_coldload", "i", "Stored ElmTr4 field fr_coldload", py_name="fr_coldload", optional=True),
        DgsExactOptionalProperty("iAstabint", "i", "Stored ElmTr4 field iAstabint", py_name="iAstabint", optional=True),
        DgsExactOptionalProperty("iResFlux", "i", "Stored ElmTr4 field iResFlux", py_name="iResFlux", optional=True),
        DgsExactOptionalProperty("psetp", "r", "Stored ElmTr4 field psetp", py_name="psetp", optional=True),
        DgsExactOptionalProperty("qsetp", "r", "Stored ElmTr4 field qsetp", py_name="qsetp", optional=True),
        DgsExactOptionalProperty("Tctrl", "r", "Stored ElmTr4 field Tctrl", py_name="Tctrl", optional=True),
        DgsExactOptionalProperty("Kqctrl", "r", "Stored ElmTr4 field Kqctrl", py_name="Kqctrl", optional=True),
        DgsExactOptionalProperty("Kpctrl", "r", "Stored ElmTr4 field Kpctrl", py_name="Kpctrl", optional=True),
        DgsExactOptionalProperty("psp_up", "r", "Stored ElmTr4 field psp_up", py_name="psp_up", optional=True),
        DgsExactOptionalProperty("psp_low", "r", "Stored ElmTr4 field psp_low", py_name="psp_low", optional=True),
        DgsExactOptionalProperty("qsp_up", "r", "Stored ElmTr4 field qsp_up", py_name="qsp_up", optional=True),
        DgsExactOptionalProperty("Ptolerance", "r", "Stored ElmTr4 field Ptolerance", py_name="Ptolerance", optional=True),
        DgsExactOptionalProperty("qsp_low", "r", "Stored ElmTr4 field qsp_low", py_name="qsp_low", optional=True),
        DgsExactOptionalProperty("Kpart", "r", "Stored ElmTr4 field Kpart", py_name="Kpart", optional=True),
        DgsExactOptionalProperty("re0hv0", "r", "Stored ElmTr4 field re0hv0", py_name="re0hv0", optional=True),
        DgsExactOptionalProperty("re0lv1", "r", "Stored ElmTr4 field re0lv1", py_name="re0lv1", optional=True),
        DgsExactOptionalProperty("re0lv2", "r", "Stored ElmTr4 field re0lv2", py_name="re0lv2", optional=True),
        DgsExactOptionalProperty("re0lv3", "r", "Stored ElmTr4 field re0lv3", py_name="re0lv3", optional=True),
        DgsExactOptionalProperty("xe0hv0", "r", "Stored ElmTr4 field xe0hv0", py_name="xe0hv0", optional=True),
        DgsExactOptionalProperty("xe0lv1", "r", "Stored ElmTr4 field xe0lv1", py_name="xe0lv1", optional=True),
        DgsExactOptionalProperty("xe0lv2", "r", "Stored ElmTr4 field xe0lv2", py_name="xe0lv2", optional=True),
        DgsExactOptionalProperty("xe0lv3", "r", "Stored ElmTr4 field xe0lv3", py_name="xe0lv3", optional=True),
        DgsExactOptionalProperty("Vtolerance", "r", "Stored ElmTr4 field Vtolerance", py_name="Vtolerance", optional=True),
        DgsExactOptionalProperty("availFactor", "r", "Stored ElmTr4 field availFactor", py_name="availFactor", optional=True),
        DgsExactOptionalProperty("PsiresA", "r", "Stored ElmTr4 field PsiresA", py_name="PsiresA", optional=True),
        DgsExactOptionalProperty("PsiresB", "r", "Stored ElmTr4 field PsiresB", py_name="PsiresB", optional=True),
        DgsExactOptionalProperty("PsiresC", "r", "Stored ElmTr4 field PsiresC", py_name="PsiresC", optional=True),
        DgsExactOptionalProperty("scalingFacSoftConstrOpf", "r", "Stored ElmTr4 field scalingFacSoftConstrOpf", py_name="scalingFacSoftConstrOpf", optional=True),
        DgsExactOptionalProperty("scalingFacSoftConstrCost", "r", "Stored ElmTr4 field scalingFacSoftConstrCost", py_name="scalingFacSoftConstrCost", optional=True),
        DgsExactOptionalProperty("cntMaxAllowedLoading", "r", "Stored ElmTr4 field cntMaxAllowedLoading", py_name="cntMaxAllowedLoading", optional=True),
        DgsExactOptionalProperty("penaltyCosts", "r", "Stored ElmTr4 field penaltyCosts", py_name="penaltyCosts", optional=True),
        DgsExactOptionalProperty("curativeCosts", "r", "Stored ElmTr4 field curativeCosts", py_name="curativeCosts", optional=True),
        DgsExactOptionalProperty("dpl1", "r", "Stored ElmTr4 field dpl1", py_name="dpl1", optional=True),
        DgsExactOptionalProperty("dpl2", "r", "Stored ElmTr4 field dpl2", py_name="dpl2", optional=True),
        DgsExactOptionalProperty("dpl3", "r", "Stored ElmTr4 field dpl3", py_name="dpl3", optional=True),
        DgsExactOptionalProperty("dpl4", "r", "Stored ElmTr4 field dpl4", py_name="dpl4", optional=True),
        DgsExactOptionalProperty("dpl5", "r", "Stored ElmTr4 field dpl5", py_name="dpl5", optional=True),
        DgsExactOptionalProperty("gnrl_modif", "i", "Stored ElmTr4 field gnrl_modif", py_name="gnrl_modif", optional=True),
        DgsExactOptionalProperty("appr_modif", "i", "Stored ElmTr4 field appr_modif", py_name="appr_modif", optional=True),
        DgsProperty("root_id", "p", "Stored ElmTr4 reference root_id", py_name="root_id", optional=True),
        DgsProperty("p_rem", "p", "Stored ElmTr4 reference p_rem", py_name="p_rem", optional=True),
        DgsProperty("p_cub", "p", "Stored ElmTr4 reference p_cub", py_name="p_cub", optional=True),
        DgsProperty("tapctrl", "p", "Stored ElmTr4 reference tapctrl", py_name="tapctrl", optional=True),
        DgsProperty("p_pmeas", "p", "Stored ElmTr4 reference p_pmeas", py_name="p_pmeas", optional=True),
        DgsProperty("doc_id", "p", "Stored ElmTr4 reference doc_id", py_name="doc_id", optional=True),
        DgsProperty("pOwner", "p", "Stored ElmTr4 reference pOwner", py_name="pOwner", optional=True),
        DgsProperty("pOperator", "p", "Stored ElmTr4 reference pOperator", py_name="pOperator", optional=True),
        DgsProperty("pStoch", "p", "Stored ElmTr4 reference pStoch", py_name="pStoch", optional=True),
        DgsProperty("pldc", "p", "Stored ElmTr4 reference pldc", py_name="pldc", optional=True),
        DgsProperty("pVccurve", "p", "Stored ElmTr4 reference pVccurve", py_name="pVccurve", optional=True),
        DgsProperty("pRating_hv0", "p", "Stored ElmTr4 reference pRating_hv0", py_name="pRating_hv0", optional=True),
        DgsProperty("pRating_lv1", "p", "Stored ElmTr4 reference pRating_lv1", py_name="pRating_lv1", optional=True),
        DgsProperty("pRating_lv2", "p", "Stored ElmTr4 reference pRating_lv2", py_name="pRating_lv2", optional=True),
        DgsProperty("pRating_lv3", "p", "Stored ElmTr4 reference pRating_lv3", py_name="pRating_lv3", optional=True),
        DgsProperty("pMeteo", "p", "Stored ElmTr4 reference pMeteo", py_name="pMeteo", optional=True),
    ]

    def __init__(self) -> None:
        self.ID: str = ""
        self.OP: str = ""
        self.loc_name: str = ""
        self.fold_id: str = ""
        self.typ_id: str = ""
        self.outserv: int = 0
        self.nt4nm: int = 1

        self.ictrlside: int = 0
        self.ntrcn: int = 0
        self.usetp: float = 0.0
        self.usp_low: float = 0.0
        self.usp_up: float = 0.0
        self.chr_name: str = ""
        self.for_name: str = ""

        self.Inom_l3: float = 0.0
        self.Inom_l2: float = 0.0
        self.Inom_l1: float = 0.0
        self.Inom_h0: float = 0.0

        self.Snom_l3: float = 0.0
        self.Snom_l2: float = 0.0
        self.Snom_l1: float = 0.0
        self.Snom_h0: float = 0.0

        self.Snom_l3_a: float = 0.0
        self.Snom_l2_a: float = 0.0
        self.Snom_l1_a: float = 0.0
        self.Snom_h0_a: float = 0.0

        self.xSbasepu_lv3: float = 0.0
        self.xSbasepu_lv2: float = 0.0
        self.xSbasepu_lv1: float = 0.0
        self.xSbasepu_hv0: float = 0.0

        self.rSbasepu_lv3: float = 0.0
        self.rSbasepu_lv2: float = 0.0
        self.rSbasepu_lv1: float = 0.0
        self.rSbasepu_hv0: float = 0.0

        self.xSbasepu_l2l3: float = 0.0
        self.xSbasepu_l1l3: float = 0.0
        self.xSbasepu_l1l2: float = 0.0
        self.xSbasepu_h0l3: float = 0.0
        self.xSbasepu_h0l2: float = 0.0
        self.xSbasepu_h0l1: float = 0.0

        self.rSbasepu_l2l3: float = 0.0
        self.rSbasepu_l1l3: float = 0.0
        self.rSbasepu_l1l2: float = 0.0
        self.rSbasepu_h0l3: float = 0.0
        self.rSbasepu_h0l2: float = 0.0
        self.rSbasepu_h0l1: float = 0.0

        self.x0Sbasepu_lv3: float = 0.0
        self.x0Sbasepu_lv2: float = 0.0
        self.x0Sbasepu_lv1: float = 0.0
        self.x0Sbasepu_hv0: float = 0.0

        self.r0Sbasepu_lv3: float = 0.0
        self.r0Sbasepu_lv2: float = 0.0
        self.r0Sbasepu_lv1: float = 0.0
        self.r0Sbasepu_hv0: float = 0.0

        self.bSbasepu: float = 0.0

        self.pT_lv3: str = ""
        self.pT_lv2: str = ""
        self.pT_lv1: str = ""
        self.pT_hv0: str = ""

        self.i_tapini_lv3: int = 0
        self.i_tapini_lv2: int = 0
        self.i_tapini_lv1: int = 0
        self.i_tapini_hv0: int = 0

        self.ntap_h0: int = 0
        self.ntap_l1: int = 0
        self.ntap_l2: int = 0
        self.ntap_l3: int = 0

        self.busl3: str = ""
        self.busl2: str = ""
        self.busl1: str = ""
        self.bush0: str = ""

        self.cpSubstat: str = ""
        self.cpArea: str = ""
        self.cpZone: str = ""
        self.cpGrid: str = ""

        self.GPSlon: float = 0.0
        self.GPSlat: float = 0.0

        self.maxload: float = 0.0
        self.ratfac_l3: float = 0.0
        self.ratfac_l2: float = 0.0
        self.ratfac_l1: float = 0.0
        self.ratfac_h0: float = 0.0

        self.desc_0: str = ""
        self.desc_1: str = ""
        self.desc_2: str = ""
        self.desc_3: str = ""

        self.commissionDate: str = ""
        self.sernum: str = ""
        self.dat_src: str = ""
        self.gnrl_modby: str | None = None
        self.imldc: str | None = None
        self.lodt3: str | None = None
        self.appr_modby: str | None = None
        self.iSchemeStatus: int | None = None
        self.iZoneBus: int | None = None
        self.iAreaBus: int | None = None
        self.lossAssign: int | None = None
        self.ilcph: int | None = None
        self.t4ldc: int | None = None
        self.optaplimit: int | None = None
        self.optapmin_h0: int | None = None
        self.optapmax_h0: int | None = None
        self.optapmin_l1: int | None = None
        self.optapmax_l1: int | None = None
        self.optapmin_l2: int | None = None
        self.optapmax_l2: int | None = None
        self.optapmin_l3: int | None = None
        self.optapmax_l3: int | None = None
        self.i_rem: int | None = None
        self.i_cont: int | None = None
        self.uset_mode: int | None = None
        self.iPpart: int | None = None
        self.ignd_hv0: int | None = None
        self.ignd_lv1: int | None = None
        self.ignd_lv2: int | None = None
        self.ignd_lv3: int | None = None
        self.ifc: int | None = None
        self.constr: int | None = None
        self.appr_status: int | None = None
        self.iperfect: int | None = None
        self.i_tapopt_hv0: int | None = None
        self.i_tapopt_lv1: int | None = None
        self.i_tapopt_lv2: int | None = None
        self.i_tapopt_lv3: int | None = None
        self.i_tapoptCont_hv0: int | None = None
        self.i_tapoptCont_lv1: int | None = None
        self.i_tapoptCont_lv2: int | None = None
        self.i_tapoptCont_lv3: int | None = None
        self.ionlyPre: int | None = None
        self.iOPFCload: int | None = None
        self.isCtrlTapLV1: int | None = None
        self.isCtrlTapLV2: int | None = None
        self.isCtrlTapLV3: int | None = None
        self.isCtrlTapHV: int | None = None
        self.isCtrlTapLV1Cont: int | None = None
        self.isCtrlTapLV2Cont: int | None = None
        self.isCtrlTapLV3Cont: int | None = None
        self.isCtrlTapHVCont: int | None = None
        self.isConstrLoading: int | None = None
        self.isMaxLoadSoftNlin: int | None = None
        self.allowOutDistFacFilt: int | None = None
        self.allowMarginFilt: int | None = None
        self.allowCntConstrFilt: int | None = None
        self.isSepCntConstrType: int | None = None
        self.cntConstrType: int | None = None
        self.isSepCntMaxAllowedLoading: int | None = None
        self.isAllowCurativeCtrl: int | None = None
        self.ctrlUsageHV: int | None = None
        self.curativeLimHV: int | None = None
        self.ctrlUsageLV1: int | None = None
        self.curativeLimLV1: int | None = None
        self.ctrlUsageLV2: int | None = None
        self.curativeLimLV2: int | None = None
        self.ctrlUsageLV3: int | None = None
        self.curativeLimLV3: int | None = None
        self.isConstrLoadingPlacement: int | None = None
        self.isCtrlTapLV1Placement: int | None = None
        self.isCtrlTapLV2Placement: int | None = None
        self.isCtrlTapLV3Placement: int | None = None
        self.isCtrlTapHVPlacement: int | None = None
        self.ildc: int | None = None
        self.iIntTapCtrl: int | None = None
        self.icomp: int | None = None
        self.iwinding: int | None = None
        self.ifrqft: int | None = None
        self.iansish: int | None = None
        self.drawInr: int | None = None
        self.fr_coldload: int | None = None
        self.iAstabint: int | None = None
        self.iResFlux: int | None = None
        self.psetp: float | None = None
        self.qsetp: float | None = None
        self.Tctrl: float | None = None
        self.Kqctrl: float | None = None
        self.Kpctrl: float | None = None
        self.psp_up: float | None = None
        self.psp_low: float | None = None
        self.qsp_up: float | None = None
        self.Ptolerance: float | None = None
        self.qsp_low: float | None = None
        self.Kpart: float | None = None
        self.re0hv0: float | None = None
        self.re0lv1: float | None = None
        self.re0lv2: float | None = None
        self.re0lv3: float | None = None
        self.xe0hv0: float | None = None
        self.xe0lv1: float | None = None
        self.xe0lv2: float | None = None
        self.xe0lv3: float | None = None
        self.Vtolerance: float | None = None
        self.availFactor: float | None = None
        self.PsiresA: float | None = None
        self.PsiresB: float | None = None
        self.PsiresC: float | None = None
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
        self.root_id: str | None = None
        self.p_rem: str | None = None
        self.p_cub: str | None = None
        self.tapctrl: str | None = None
        self.p_pmeas: str | None = None
        self.doc_id: str | None = None
        self.pOwner: str | None = None
        self.pOperator: str | None = None
        self.pStoch: str | None = None
        self.pldc: str | None = None
        self.pVccurve: str | None = None
        self.pRating_hv0: str | None = None
        self.pRating_lv1: str | None = None
        self.pRating_lv2: str | None = None
        self.pRating_lv3: str | None = None
        self.pMeteo: str | None = None

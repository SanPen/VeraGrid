# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsexactoptionalproperty import DgsExactOptionalProperty
from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty



from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement



class TypTr4(DGSElement):
    __slots__ = (
        "ID",
        "OP",
        "loc_name",
        "fold_id",
        "inputData",
        "pfe",
        "chr_name",
        "for_name",
        "dat_src",
        "trcon_h0",
        "trcon_l1",
        "trcon_l2",
        "trcon_l3",
        "vecgrp",
        "ansiclass",
        "manuf",
        "appr_modby",
        "appr_modif",
        "sn_h0",
        "sn_l1",
        "sn_l2",
        "sn_l3",
        "un_h0",
        "un_l1",
        "un_l2",
        "un_l3",
        "uk_h0l1",
        "uk_h0l2",
        "uk_h0l3",
        "uk_l1l2",
        "uk_l1l3",
        "uk_l2l3",
        "pcu_h0l1",
        "pcu_h0l2",
        "pcu_h0l3",
        "pcu_l1l2",
        "pcu_l1l3",
        "pcu_l2l3",
        "uk_h0",
        "uk_l1",
        "uk_l2",
        "uk_l3",
        "pcu_h0",
        "pcu_l1",
        "pcu_l2",
        "pcu_l3",
        "curmag",
        "cur0mag",
        "ntapmin_h0",
        "ntapmin_l1",
        "ntapmin_l2",
        "ntapmin_l3",
        "ntapmax_h0",
        "ntapmax_l1",
        "ntapmax_l2",
        "ntapmax_l3",
        "ntapneu_h0",
        "ntapneu_l1",
        "ntapneu_l2",
        "ntapneu_l3",
        "dutap_h0",
        "dutap_l1",
        "dutap_l2",
        "dutap_l3",
        "phitr_h0",
        "phitr_l1",
        "phitr_l2",
        "phitr_l3",
        "oltc_h0",
        "oltc_l1",
        "oltc_l2",
        "oltc_l3",
        "uk0_h0l1",
        "uk0_h0l2",
        "uk0_h0l3",
        "uk0_l1l2",
        "uk0_l1l3",
        "uk0_l2l3",
        "ukr0_h0l1",
        "ukr0_h0l2",
        "ukr0_h0l3",
        "ukr0_l1l2",
        "ukr0_l1l3",
        "ukr0_l2l3",
        "ukr_h0l1",
        "ukr_h0l2",
        "ukr_h0l3",
        "ukr_l1l2",
        "ukr_l1l3",
        "ukr_l2l3",
        "xtor_h0l1",
        "xtor_h0l2",
        "xtor_h0l3",
        "xtor_l1l2",
        "xtor_l1l3",
        "xtor_l2l3",
        "r1pu_h0l1",
        "r1pu_h0l2",
        "r1pu_h0l3",
        "r1pu_l1l2",
        "r1pu_l1l3",
        "r1pu_l2l3",
        "x1pu_h0l1",
        "x1pu_h0l2",
        "x1pu_h0l3",
        "x1pu_l1l2",
        "x1pu_l1l3",
        "x1pu_l2l3",
        "r0pu_h0",
        "r0pu_l1",
        "r0pu_l2",
        "r0pu_l3",
        "x0pu_h0",
        "x0pu_l1",
        "x0pu_l2",
        "x0pu_l3",
        "bm1",
        "gm1",
        "desc_0",
        "doc_id",
        "gnrl_modby",
        "iSchemeStatus",
        "i_auto",
        "imagloc",
        "itrmt",
        "it0mt",
        "itrtype",
        "iTapLoading",
        "useKt",
        "itapzdep",
        "itapzside",
        "appr_status",
        "itrldf",
        "iIntPola",
        "iFinalSlope",
        "ksat",
        "iLimb",
        "iInterPol",
        "iFit",
        "iHyster",
        "uk0_h0",
        "uk0_l1",
        "uk0_l2",
        "uk0_l3",
        "ukr0_h0",
        "ukr0_l1",
        "ukr0_l2",
        "ukr0_l3",
        "trangle_h0",
        "trangle_l1",
        "trangle_l2",
        "trangle_l3",
        "pict3",
        "pitt3",
        "pict4",
        "pitt4",
        "twct4",
        "twtt4",
        "rtox0_n",
        "snfc_h",
        "snfc_m",
        "snfc_l",
        "uktapmin_h0l1",
        "uktapmin_h0l2",
        "uktapmin_h0l3",
        "uktapmin_l1l2",
        "uktapmin_l1l3",
        "uktapmin_l2l3",
        "pcutapmin_h0l1",
        "pcutapmin_h0l2",
        "pcutapmin_h0l3",
        "pcutapmin_l1l2",
        "pcutapmin_l1l3",
        "pcutapmin_l2l3",
        "uktapmax_h0l1",
        "uktapmax_h0l2",
        "uktapmax_h0l3",
        "uktapmax_l1l2",
        "uktapmax_l1l3",
        "uktapmax_l2l3",
        "pcutapmax_h0l1",
        "pcutapmax_h0l2",
        "pcutapmax_h0l3",
        "pcutapmax_l1l2",
        "pcutapmax_l1l3",
        "pcutapmax_l2l3",
        "uk0tapmin_h0l1",
        "uk0tapmin_h0l2",
        "uk0tapmin_h0l3",
        "uk0tapmin_l1l2",
        "uk0tapmin_l1l3",
        "uk0tapmin_l2l3",
        "ukr0tapmin_h0l1",
        "ukr0tapmin_h0l2",
        "ukr0tapmin_h0l3",
        "ukr0tapmin_l1l2",
        "ukr0tapmin_l1l3",
        "ukr0tapmin_l2l3",
        "uk0tapmax_h0l1",
        "uk0tapmax_h0l2",
        "uk0tapmax_h0l3",
        "uk0tapmax_l1l2",
        "uk0tapmax_l1l3",
        "uk0tapmax_l2l3",
        "ukr0tapmax_h0l1",
        "ukr0tapmax_h0l2",
        "ukr0tapmax_h0l3",
        "ukr0tapmax_l1l2",
        "ukr0tapmax_l1l3",
        "ukr0tapmax_l2l3",
        "smoothf",
        "c3nee",
        "psi0",
        "x4lin",
        "x4air",
        "smoothfac",
        "Lwidth",
        "gnrl_modif",
        "root_id",
        "pStoch",
        "fcharl1_h0l1",
        "fcharr1_h0l1",
        "fcharl0_h0l1",
        "fcharr0_h0l1",
        "fcharl1_h0l2",
        "fcharr1_h0l2",
        "fcharl0_h0l2",
        "fcharr0_h0l2",
        "fcharl1_h0l3",
        "fcharr1_h0l3",
        "fcharl0_h0l3",
        "fcharr0_h0l3",
        "fcharl1_l1l2",
        "fcharr1_l1l2",
        "fcharl0_l1l2",
        "fcharr0_l1l2",
        "fcharl1_l1l3",
        "fcharr1_l1l3",
        "fcharl0_l1l3",
        "fcharr0_l1l3",
        "fcharl1_l2l3",
        "fcharr1_l2l3",
        "fcharl0_l2l3",
        "fcharr0_l2l3",
        "fcharl1_h0",
        "fcharr1_h0",
        "fcharl0_h0",
        "fcharr0_h0",
        "fcharl1_l1",
        "fcharr1_l1",
        "fcharl0_l1",
        "fcharr0_l1",
        "fcharl1_l2",
        "fcharr1_l2",
        "fcharl0_l2",
        "fcharr0_l2",
        "fcharl1_l3",
        "fcharr1_l3",
        "fcharl0_l3",
        "fcharr0_l3",
        "fcharbm",
        "fchargm",
    )
    element_type = 'TypTr4'
    properties_list = [
        DgsProperty('ID', 'a:40', 'Unique identifier for DGS file', py_name='ID'),
        DgsProperty('OP', 'a:1', 'Operation flag', py_name='OP'),
        DgsProperty('loc_name', 'a:80', 'Name', py_name='loc_name'),
        DgsProperty('fold_id', 'p', 'In Folder', py_name='fold_id'),
        DgsProperty('inputData', 'i', 'Input data mode for Tr4W, 0 for complete, 1 for simplified',
                    py_name='inputData'),

        DgsProperty('pfe', 'r', 'Iron Losses in kW', py_name='pfe'),
        DgsProperty('chr_name', 'a:40', 'Characteristic Name', py_name='chr_name'),
        DgsProperty('for_name', 'a:100', 'Foreign Key', py_name='for_name'),
        DgsProperty('dat_src', 'a:6', 'Data Source', py_name='dat_src'),

        DgsProperty('trcon_h0', 'a:4', 'Vector Group HV Winding', py_name='trcon_h0'),
        DgsProperty('trcon_l1', 'a:4', 'Vector Group LV1 Winding', py_name='trcon_l1'),
        DgsProperty('trcon_l2', 'a:4', 'Vector Group LV2 Winding', py_name='trcon_l2'),
        DgsProperty('trcon_l3', 'a:4', 'Vector Group LV3 Winding', py_name='trcon_l3'),
        DgsProperty('vecgrp', 'a', 'Vector Group', py_name='vecgrp'),

        DgsProperty('ansiclass', 'a:10', 'ANSI Class', py_name='ansiclass'),
        DgsProperty('manuf', 'a:40', 'Manufacturer', py_name='manuf'),
        DgsProperty('appr_modby', 'a:80', 'Approved / Modified By', py_name='appr_modby'),
        DgsProperty('appr_modif', 'l', 'Approval Modification Timestamp', py_name='appr_modif'),

        DgsProperty('sn_h0', 'r', 'Rated Power HV in MVA', py_name='sn_h0'),
        DgsProperty('sn_l1', 'r', 'Rated Power LV1 in MVA', py_name='sn_l1'),
        DgsProperty('sn_l2', 'r', 'Rated Power LV2 in MVA', py_name='sn_l2'),
        DgsProperty('sn_l3', 'r', 'Rated Power LV3 in MVA', py_name='sn_l3'),

        DgsProperty('un_h0', 'r', 'Rated Voltage HV in kV', py_name='un_h0'),
        DgsProperty('un_l1', 'r', 'Rated Voltage LV1 in kV', py_name='un_l1'),
        DgsProperty('un_l2', 'r', 'Rated Voltage LV2 in kV', py_name='un_l2'),
        DgsProperty('un_l3', 'r', 'Rated Voltage LV3 in kV', py_name='un_l3'),

        DgsProperty('uk_h0l1', 'r', 'Short-Circuit Voltage HV-LV1 in percent', py_name='uk_h0l1'),
        DgsProperty('uk_h0l2', 'r', 'Short-Circuit Voltage HV-LV2 in percent', py_name='uk_h0l2'),
        DgsProperty('uk_h0l3', 'r', 'Short-Circuit Voltage HV-LV3 in percent', py_name='uk_h0l3'),
        DgsProperty('uk_l1l2', 'r', 'Short-Circuit Voltage LV1-LV2 in percent', py_name='uk_l1l2'),
        DgsProperty('uk_l1l3', 'r', 'Short-Circuit Voltage LV1-LV3 in percent', py_name='uk_l1l3'),
        DgsProperty('uk_l2l3', 'r', 'Short-Circuit Voltage LV2-LV3 in percent', py_name='uk_l2l3'),

        DgsProperty('pcu_h0l1', 'r', 'Copper Losses HV-LV1 in kW', py_name='pcu_h0l1'),
        DgsProperty('pcu_h0l2', 'r', 'Copper Losses HV-LV2 in kW', py_name='pcu_h0l2'),
        DgsProperty('pcu_h0l3', 'r', 'Copper Losses HV-LV3 in kW', py_name='pcu_h0l3'),
        DgsProperty('pcu_l1l2', 'r', 'Copper Losses LV1-LV2 in kW', py_name='pcu_l1l2'),
        DgsProperty('pcu_l1l3', 'r', 'Copper Losses LV1-LV3 in kW', py_name='pcu_l1l3'),
        DgsProperty('pcu_l2l3', 'r', 'Copper Losses LV2-LV3 in kW', py_name='pcu_l2l3'),

        DgsProperty('uk_h0', 'r', 'Short-Circuit Voltage HV in percent', py_name='uk_h0'),
        DgsProperty('uk_l1', 'r', 'Short-Circuit Voltage LV1 in percent', py_name='uk_l1'),
        DgsProperty('uk_l2', 'r', 'Short-Circuit Voltage LV2 in percent', py_name='uk_l2'),
        DgsProperty('uk_l3', 'r', 'Short-Circuit Voltage LV3 in percent', py_name='uk_l3'),

        DgsProperty('pcu_h0', 'r', 'Copper Losses HV in kW', py_name='pcu_h0'),
        DgsProperty('pcu_l1', 'r', 'Copper Losses LV1 in kW', py_name='pcu_l1'),
        DgsProperty('pcu_l2', 'r', 'Copper Losses LV2 in kW', py_name='pcu_l2'),
        DgsProperty('pcu_l3', 'r', 'Copper Losses LV3 in kW', py_name='pcu_l3'),

        DgsProperty('curmag', 'r', 'No-Load Current in percent', py_name='curmag'),
        DgsProperty('cur0mag', 'r', 'Zero Sequence No-Load Current in percent', py_name='cur0mag'),

        DgsProperty('ntapmin_h0', 'i', 'Minimum Tap Position HV', py_name='ntapmin_h0'),
        DgsProperty('ntapmin_l1', 'i', 'Minimum Tap Position LV1', py_name='ntapmin_l1'),
        DgsProperty('ntapmin_l2', 'i', 'Minimum Tap Position LV2', py_name='ntapmin_l2'),
        DgsProperty('ntapmin_l3', 'i', 'Minimum Tap Position LV3', py_name='ntapmin_l3'),

        DgsProperty('ntapmax_h0', 'i', 'Maximum Tap Position HV', py_name='ntapmax_h0'),
        DgsProperty('ntapmax_l1', 'i', 'Maximum Tap Position LV1', py_name='ntapmax_l1'),
        DgsProperty('ntapmax_l2', 'i', 'Maximum Tap Position LV2', py_name='ntapmax_l2'),
        DgsProperty('ntapmax_l3', 'i', 'Maximum Tap Position LV3', py_name='ntapmax_l3'),

        DgsProperty('ntapneu_h0', 'i', 'Neutral Tap Position HV', py_name='ntapneu_h0'),
        DgsProperty('ntapneu_l1', 'i', 'Neutral Tap Position LV1', py_name='ntapneu_l1'),
        DgsProperty('ntapneu_l2', 'i', 'Neutral Tap Position LV2', py_name='ntapneu_l2'),
        DgsProperty('ntapneu_l3', 'i', 'Neutral Tap Position LV3', py_name='ntapneu_l3'),

        DgsProperty('dutap_h0', 'r', 'Tap Step HV in percent', py_name='dutap_h0'),
        DgsProperty('dutap_l1', 'r', 'Tap Step LV1 in percent', py_name='dutap_l1'),
        DgsProperty('dutap_l2', 'r', 'Tap Step LV2 in percent', py_name='dutap_l2'),
        DgsProperty('dutap_l3', 'r', 'Tap Step LV3 in percent', py_name='dutap_l3'),

        DgsProperty('phitr_h0', 'r', 'Phase Shift HV in deg', py_name='phitr_h0'),
        DgsProperty('phitr_l1', 'r', 'Phase Shift LV1 in deg', py_name='phitr_l1'),
        DgsProperty('phitr_l2', 'r', 'Phase Shift LV2 in deg', py_name='phitr_l2'),
        DgsProperty('phitr_l3', 'r', 'Phase Shift LV3 in deg', py_name='phitr_l3'),

        DgsProperty('oltc_h0', 'i', 'OLTC Available HV', py_name='oltc_h0'),
        DgsProperty('oltc_l1', 'i', 'OLTC Available LV1', py_name='oltc_l1'),
        DgsProperty('oltc_l2', 'i', 'OLTC Available LV2', py_name='oltc_l2'),
        DgsProperty('oltc_l3', 'i', 'OLTC Available LV3', py_name='oltc_l3'),

        DgsProperty('uk0_h0l1', 'r', 'Zero Sequence Short-Circuit Voltage HV-LV1 in percent', py_name='uk0_h0l1'),
        DgsProperty('uk0_h0l2', 'r', 'Zero Sequence Short-Circuit Voltage HV-LV2 in percent', py_name='uk0_h0l2'),
        DgsProperty('uk0_h0l3', 'r', 'Zero Sequence Short-Circuit Voltage HV-LV3 in percent', py_name='uk0_h0l3'),
        DgsProperty('uk0_l1l2', 'r', 'Zero Sequence Short-Circuit Voltage LV1-LV2 in percent', py_name='uk0_l1l2'),
        DgsProperty('uk0_l1l3', 'r', 'Zero Sequence Short-Circuit Voltage LV1-LV3 in percent', py_name='uk0_l1l3'),
        DgsProperty('uk0_l2l3', 'r', 'Zero Sequence Short-Circuit Voltage LV2-LV3 in percent', py_name='uk0_l2l3'),

        DgsProperty('ukr0_h0l1', 'r', 'Zero Sequence Resistive Short-Circuit Voltage HV-LV1 in percent',
                    py_name='ukr0_h0l1'),
        DgsProperty('ukr0_h0l2', 'r', 'Zero Sequence Resistive Short-Circuit Voltage HV-LV2 in percent',
                    py_name='ukr0_h0l2'),
        DgsProperty('ukr0_h0l3', 'r', 'Zero Sequence Resistive Short-Circuit Voltage HV-LV3 in percent',
                    py_name='ukr0_h0l3'),
        DgsProperty('ukr0_l1l2', 'r', 'Zero Sequence Resistive Short-Circuit Voltage LV1-LV2 in percent',
                    py_name='ukr0_l1l2'),
        DgsProperty('ukr0_l1l3', 'r', 'Zero Sequence Resistive Short-Circuit Voltage LV1-LV3 in percent',
                    py_name='ukr0_l1l3'),
        DgsProperty('ukr0_l2l3', 'r', 'Zero Sequence Resistive Short-Circuit Voltage LV2-LV3 in percent',
                    py_name='ukr0_l2l3'),

        DgsProperty('ukr_h0l1', 'r', 'Resistive Short-Circuit Voltage HV-LV1 in percent', py_name='ukr_h0l1'),
        DgsProperty('ukr_h0l2', 'r', 'Resistive Short-Circuit Voltage HV-LV2 in percent', py_name='ukr_h0l2'),
        DgsProperty('ukr_h0l3', 'r', 'Resistive Short-Circuit Voltage HV-LV3 in percent', py_name='ukr_h0l3'),
        DgsProperty('ukr_l1l2', 'r', 'Resistive Short-Circuit Voltage LV1-LV2 in percent', py_name='ukr_l1l2'),
        DgsProperty('ukr_l1l3', 'r', 'Resistive Short-Circuit Voltage LV1-LV3 in percent', py_name='ukr_l1l3'),
        DgsProperty('ukr_l2l3', 'r', 'Resistive Short-Circuit Voltage LV2-LV3 in percent', py_name='ukr_l2l3'),

        DgsProperty('xtor_h0l1', 'r', 'X/R Ratio HV-LV1', py_name='xtor_h0l1'),
        DgsProperty('xtor_h0l2', 'r', 'X/R Ratio HV-LV2', py_name='xtor_h0l2'),
        DgsProperty('xtor_h0l3', 'r', 'X/R Ratio HV-LV3', py_name='xtor_h0l3'),
        DgsProperty('xtor_l1l2', 'r', 'X/R Ratio LV1-LV2', py_name='xtor_l1l2'),
        DgsProperty('xtor_l1l3', 'r', 'X/R Ratio LV1-LV3', py_name='xtor_l1l3'),
        DgsProperty('xtor_l2l3', 'r', 'X/R Ratio LV2-LV3', py_name='xtor_l2l3'),

        DgsProperty('r1pu_h0l1', 'r', 'Positive Sequence Resistance HV-LV1 in p.u.', py_name='r1pu_h0l1'),
        DgsProperty('r1pu_h0l2', 'r', 'Positive Sequence Resistance HV-LV2 in p.u.', py_name='r1pu_h0l2'),
        DgsProperty('r1pu_h0l3', 'r', 'Positive Sequence Resistance HV-LV3 in p.u.', py_name='r1pu_h0l3'),
        DgsProperty('r1pu_l1l2', 'r', 'Positive Sequence Resistance LV1-LV2 in p.u.', py_name='r1pu_l1l2'),
        DgsProperty('r1pu_l1l3', 'r', 'Positive Sequence Resistance LV1-LV3 in p.u.', py_name='r1pu_l1l3'),
        DgsProperty('r1pu_l2l3', 'r', 'Positive Sequence Resistance LV2-LV3 in p.u.', py_name='r1pu_l2l3'),

        DgsProperty('x1pu_h0l1', 'r', 'Positive Sequence Reactance HV-LV1 in p.u.', py_name='x1pu_h0l1'),
        DgsProperty('x1pu_h0l2', 'r', 'Positive Sequence Reactance HV-LV2 in p.u.', py_name='x1pu_h0l2'),
        DgsProperty('x1pu_h0l3', 'r', 'Positive Sequence Reactance HV-LV3 in p.u.', py_name='x1pu_h0l3'),
        DgsProperty('x1pu_l1l2', 'r', 'Positive Sequence Reactance LV1-LV2 in p.u.', py_name='x1pu_l1l2'),
        DgsProperty('x1pu_l1l3', 'r', 'Positive Sequence Reactance LV1-LV3 in p.u.', py_name='x1pu_l1l3'),
        DgsProperty('x1pu_l2l3', 'r', 'Positive Sequence Reactance LV2-LV3 in p.u.', py_name='x1pu_l2l3'),

        DgsProperty('r0pu_h0', 'r', 'Zero Sequence Resistance HV in p.u.', py_name='r0pu_h0'),
        DgsProperty('r0pu_l1', 'r', 'Zero Sequence Resistance LV1 in p.u.', py_name='r0pu_l1'),
        DgsProperty('r0pu_l2', 'r', 'Zero Sequence Resistance LV2 in p.u.', py_name='r0pu_l2'),
        DgsProperty('r0pu_l3', 'r', 'Zero Sequence Resistance LV3 in p.u.', py_name='r0pu_l3'),

        DgsProperty('x0pu_h0', 'r', 'Zero Sequence Reactance HV in p.u.', py_name='x0pu_h0'),
        DgsProperty('x0pu_l1', 'r', 'Zero Sequence Reactance LV1 in p.u.', py_name='x0pu_l1'),
        DgsProperty('x0pu_l2', 'r', 'Zero Sequence Reactance LV2 in p.u.', py_name='x0pu_l2'),
        DgsProperty('x0pu_l3', 'r', 'Zero Sequence Reactance LV3 in p.u.', py_name='x0pu_l3'),

        DgsProperty('bm1', 'r', 'Positive Sequence Magnetizing Susceptance in p.u.', py_name='bm1'),
        DgsProperty('gm1', 'r', 'Positive Sequence Magnetizing Conductance in p.u.', py_name='gm1'),

        DgsProperty('desc:0', 'a', 'Description Line 0', py_name='desc_0'),
        DgsProperty('doc_id', 'p', 'Document Reference', py_name='doc_id'),
        DgsExactOptionalProperty("gnrl_modby", "a:80", "Stored TypTr4 field gnrl_modby", py_name="gnrl_modby", optional=True),
        DgsExactOptionalProperty("iSchemeStatus", "i", "Stored TypTr4 field iSchemeStatus", py_name="iSchemeStatus", optional=True),
        DgsExactOptionalProperty("i_auto", "i", "Stored TypTr4 field i_auto", py_name="i_auto", optional=True),
        DgsExactOptionalProperty("imagloc", "i", "Stored TypTr4 field imagloc", py_name="imagloc", optional=True),
        DgsExactOptionalProperty("itrmt", "i", "Stored TypTr4 field itrmt", py_name="itrmt", optional=True),
        DgsExactOptionalProperty("it0mt", "i", "Stored TypTr4 field it0mt", py_name="it0mt", optional=True),
        DgsExactOptionalProperty("itrtype", "i", "Stored TypTr4 field itrtype", py_name="itrtype", optional=True),
        DgsExactOptionalProperty("iTapLoading", "i", "Stored TypTr4 field iTapLoading", py_name="iTapLoading", optional=True),
        DgsExactOptionalProperty("useKt", "i", "Stored TypTr4 field useKt", py_name="useKt", optional=True),
        DgsExactOptionalProperty("itapzdep", "i", "Stored TypTr4 field itapzdep", py_name="itapzdep", optional=True),
        DgsExactOptionalProperty("itapzside", "i", "Stored TypTr4 field itapzside", py_name="itapzside", optional=True),
        DgsExactOptionalProperty("appr_status", "i", "Stored TypTr4 field appr_status", py_name="appr_status", optional=True),
        DgsExactOptionalProperty("itrldf", "i", "Stored TypTr4 field itrldf", py_name="itrldf", optional=True),
        DgsExactOptionalProperty("iIntPola", "i", "Stored TypTr4 field iIntPola", py_name="iIntPola", optional=True),
        DgsExactOptionalProperty("iFinalSlope", "i", "Stored TypTr4 field iFinalSlope", py_name="iFinalSlope", optional=True),
        DgsExactOptionalProperty("ksat", "i", "Stored TypTr4 field ksat", py_name="ksat", optional=True),
        DgsExactOptionalProperty("iLimb", "i", "Stored TypTr4 field iLimb", py_name="iLimb", optional=True),
        DgsExactOptionalProperty("iInterPol", "i", "Stored TypTr4 field iInterPol", py_name="iInterPol", optional=True),
        DgsExactOptionalProperty("iFit", "i", "Stored TypTr4 field iFit", py_name="iFit", optional=True),
        DgsExactOptionalProperty("iHyster", "i", "Stored TypTr4 field iHyster", py_name="iHyster", optional=True),
        DgsExactOptionalProperty("uk0_h0", "r", "Stored TypTr4 field uk0_h0", py_name="uk0_h0", optional=True),
        DgsExactOptionalProperty("uk0_l1", "r", "Stored TypTr4 field uk0_l1", py_name="uk0_l1", optional=True),
        DgsExactOptionalProperty("uk0_l2", "r", "Stored TypTr4 field uk0_l2", py_name="uk0_l2", optional=True),
        DgsExactOptionalProperty("uk0_l3", "r", "Stored TypTr4 field uk0_l3", py_name="uk0_l3", optional=True),
        DgsExactOptionalProperty("ukr0_h0", "r", "Stored TypTr4 field ukr0_h0", py_name="ukr0_h0", optional=True),
        DgsExactOptionalProperty("ukr0_l1", "r", "Stored TypTr4 field ukr0_l1", py_name="ukr0_l1", optional=True),
        DgsExactOptionalProperty("ukr0_l2", "r", "Stored TypTr4 field ukr0_l2", py_name="ukr0_l2", optional=True),
        DgsExactOptionalProperty("ukr0_l3", "r", "Stored TypTr4 field ukr0_l3", py_name="ukr0_l3", optional=True),
        DgsExactOptionalProperty("trangle_h0", "r", "Stored TypTr4 field trangle_h0", py_name="trangle_h0", optional=True),
        DgsExactOptionalProperty("trangle_l1", "r", "Stored TypTr4 field trangle_l1", py_name="trangle_l1", optional=True),
        DgsExactOptionalProperty("trangle_l2", "r", "Stored TypTr4 field trangle_l2", py_name="trangle_l2", optional=True),
        DgsExactOptionalProperty("trangle_l3", "r", "Stored TypTr4 field trangle_l3", py_name="trangle_l3", optional=True),
        DgsExactOptionalProperty("pict3", "r", "Stored TypTr4 field pict3", py_name="pict3", optional=True),
        DgsExactOptionalProperty("pitt3", "r", "Stored TypTr4 field pitt3", py_name="pitt3", optional=True),
        DgsExactOptionalProperty("pict4", "r", "Stored TypTr4 field pict4", py_name="pict4", optional=True),
        DgsExactOptionalProperty("pitt4", "r", "Stored TypTr4 field pitt4", py_name="pitt4", optional=True),
        DgsExactOptionalProperty("twct4", "r", "Stored TypTr4 field twct4", py_name="twct4", optional=True),
        DgsExactOptionalProperty("twtt4", "r", "Stored TypTr4 field twtt4", py_name="twtt4", optional=True),
        DgsExactOptionalProperty("rtox0_n", "r", "Stored TypTr4 field rtox0_n", py_name="rtox0_n", optional=True),
        DgsExactOptionalProperty("snfc_h", "r", "Stored TypTr4 field snfc_h", py_name="snfc_h", optional=True),
        DgsExactOptionalProperty("snfc_m", "r", "Stored TypTr4 field snfc_m", py_name="snfc_m", optional=True),
        DgsExactOptionalProperty("snfc_l", "r", "Stored TypTr4 field snfc_l", py_name="snfc_l", optional=True),
        DgsExactOptionalProperty("uktapmin_h0l1", "r", "Stored TypTr4 field uktapmin_h0l1", py_name="uktapmin_h0l1", optional=True),
        DgsExactOptionalProperty("uktapmin_h0l2", "r", "Stored TypTr4 field uktapmin_h0l2", py_name="uktapmin_h0l2", optional=True),
        DgsExactOptionalProperty("uktapmin_h0l3", "r", "Stored TypTr4 field uktapmin_h0l3", py_name="uktapmin_h0l3", optional=True),
        DgsExactOptionalProperty("uktapmin_l1l2", "r", "Stored TypTr4 field uktapmin_l1l2", py_name="uktapmin_l1l2", optional=True),
        DgsExactOptionalProperty("uktapmin_l1l3", "r", "Stored TypTr4 field uktapmin_l1l3", py_name="uktapmin_l1l3", optional=True),
        DgsExactOptionalProperty("uktapmin_l2l3", "r", "Stored TypTr4 field uktapmin_l2l3", py_name="uktapmin_l2l3", optional=True),
        DgsExactOptionalProperty("pcutapmin_h0l1", "r", "Stored TypTr4 field pcutapmin_h0l1", py_name="pcutapmin_h0l1", optional=True),
        DgsExactOptionalProperty("pcutapmin_h0l2", "r", "Stored TypTr4 field pcutapmin_h0l2", py_name="pcutapmin_h0l2", optional=True),
        DgsExactOptionalProperty("pcutapmin_h0l3", "r", "Stored TypTr4 field pcutapmin_h0l3", py_name="pcutapmin_h0l3", optional=True),
        DgsExactOptionalProperty("pcutapmin_l1l2", "r", "Stored TypTr4 field pcutapmin_l1l2", py_name="pcutapmin_l1l2", optional=True),
        DgsExactOptionalProperty("pcutapmin_l1l3", "r", "Stored TypTr4 field pcutapmin_l1l3", py_name="pcutapmin_l1l3", optional=True),
        DgsExactOptionalProperty("pcutapmin_l2l3", "r", "Stored TypTr4 field pcutapmin_l2l3", py_name="pcutapmin_l2l3", optional=True),
        DgsExactOptionalProperty("uktapmax_h0l1", "r", "Stored TypTr4 field uktapmax_h0l1", py_name="uktapmax_h0l1", optional=True),
        DgsExactOptionalProperty("uktapmax_h0l2", "r", "Stored TypTr4 field uktapmax_h0l2", py_name="uktapmax_h0l2", optional=True),
        DgsExactOptionalProperty("uktapmax_h0l3", "r", "Stored TypTr4 field uktapmax_h0l3", py_name="uktapmax_h0l3", optional=True),
        DgsExactOptionalProperty("uktapmax_l1l2", "r", "Stored TypTr4 field uktapmax_l1l2", py_name="uktapmax_l1l2", optional=True),
        DgsExactOptionalProperty("uktapmax_l1l3", "r", "Stored TypTr4 field uktapmax_l1l3", py_name="uktapmax_l1l3", optional=True),
        DgsExactOptionalProperty("uktapmax_l2l3", "r", "Stored TypTr4 field uktapmax_l2l3", py_name="uktapmax_l2l3", optional=True),
        DgsExactOptionalProperty("pcutapmax_h0l1", "r", "Stored TypTr4 field pcutapmax_h0l1", py_name="pcutapmax_h0l1", optional=True),
        DgsExactOptionalProperty("pcutapmax_h0l2", "r", "Stored TypTr4 field pcutapmax_h0l2", py_name="pcutapmax_h0l2", optional=True),
        DgsExactOptionalProperty("pcutapmax_h0l3", "r", "Stored TypTr4 field pcutapmax_h0l3", py_name="pcutapmax_h0l3", optional=True),
        DgsExactOptionalProperty("pcutapmax_l1l2", "r", "Stored TypTr4 field pcutapmax_l1l2", py_name="pcutapmax_l1l2", optional=True),
        DgsExactOptionalProperty("pcutapmax_l1l3", "r", "Stored TypTr4 field pcutapmax_l1l3", py_name="pcutapmax_l1l3", optional=True),
        DgsExactOptionalProperty("pcutapmax_l2l3", "r", "Stored TypTr4 field pcutapmax_l2l3", py_name="pcutapmax_l2l3", optional=True),
        DgsExactOptionalProperty("uk0tapmin_h0l1", "r", "Stored TypTr4 field uk0tapmin_h0l1", py_name="uk0tapmin_h0l1", optional=True),
        DgsExactOptionalProperty("uk0tapmin_h0l2", "r", "Stored TypTr4 field uk0tapmin_h0l2", py_name="uk0tapmin_h0l2", optional=True),
        DgsExactOptionalProperty("uk0tapmin_h0l3", "r", "Stored TypTr4 field uk0tapmin_h0l3", py_name="uk0tapmin_h0l3", optional=True),
        DgsExactOptionalProperty("uk0tapmin_l1l2", "r", "Stored TypTr4 field uk0tapmin_l1l2", py_name="uk0tapmin_l1l2", optional=True),
        DgsExactOptionalProperty("uk0tapmin_l1l3", "r", "Stored TypTr4 field uk0tapmin_l1l3", py_name="uk0tapmin_l1l3", optional=True),
        DgsExactOptionalProperty("uk0tapmin_l2l3", "r", "Stored TypTr4 field uk0tapmin_l2l3", py_name="uk0tapmin_l2l3", optional=True),
        DgsExactOptionalProperty("ukr0tapmin_h0l1", "r", "Stored TypTr4 field ukr0tapmin_h0l1", py_name="ukr0tapmin_h0l1", optional=True),
        DgsExactOptionalProperty("ukr0tapmin_h0l2", "r", "Stored TypTr4 field ukr0tapmin_h0l2", py_name="ukr0tapmin_h0l2", optional=True),
        DgsExactOptionalProperty("ukr0tapmin_h0l3", "r", "Stored TypTr4 field ukr0tapmin_h0l3", py_name="ukr0tapmin_h0l3", optional=True),
        DgsExactOptionalProperty("ukr0tapmin_l1l2", "r", "Stored TypTr4 field ukr0tapmin_l1l2", py_name="ukr0tapmin_l1l2", optional=True),
        DgsExactOptionalProperty("ukr0tapmin_l1l3", "r", "Stored TypTr4 field ukr0tapmin_l1l3", py_name="ukr0tapmin_l1l3", optional=True),
        DgsExactOptionalProperty("ukr0tapmin_l2l3", "r", "Stored TypTr4 field ukr0tapmin_l2l3", py_name="ukr0tapmin_l2l3", optional=True),
        DgsExactOptionalProperty("uk0tapmax_h0l1", "r", "Stored TypTr4 field uk0tapmax_h0l1", py_name="uk0tapmax_h0l1", optional=True),
        DgsExactOptionalProperty("uk0tapmax_h0l2", "r", "Stored TypTr4 field uk0tapmax_h0l2", py_name="uk0tapmax_h0l2", optional=True),
        DgsExactOptionalProperty("uk0tapmax_h0l3", "r", "Stored TypTr4 field uk0tapmax_h0l3", py_name="uk0tapmax_h0l3", optional=True),
        DgsExactOptionalProperty("uk0tapmax_l1l2", "r", "Stored TypTr4 field uk0tapmax_l1l2", py_name="uk0tapmax_l1l2", optional=True),
        DgsExactOptionalProperty("uk0tapmax_l1l3", "r", "Stored TypTr4 field uk0tapmax_l1l3", py_name="uk0tapmax_l1l3", optional=True),
        DgsExactOptionalProperty("uk0tapmax_l2l3", "r", "Stored TypTr4 field uk0tapmax_l2l3", py_name="uk0tapmax_l2l3", optional=True),
        DgsExactOptionalProperty("ukr0tapmax_h0l1", "r", "Stored TypTr4 field ukr0tapmax_h0l1", py_name="ukr0tapmax_h0l1", optional=True),
        DgsExactOptionalProperty("ukr0tapmax_h0l2", "r", "Stored TypTr4 field ukr0tapmax_h0l2", py_name="ukr0tapmax_h0l2", optional=True),
        DgsExactOptionalProperty("ukr0tapmax_h0l3", "r", "Stored TypTr4 field ukr0tapmax_h0l3", py_name="ukr0tapmax_h0l3", optional=True),
        DgsExactOptionalProperty("ukr0tapmax_l1l2", "r", "Stored TypTr4 field ukr0tapmax_l1l2", py_name="ukr0tapmax_l1l2", optional=True),
        DgsExactOptionalProperty("ukr0tapmax_l1l3", "r", "Stored TypTr4 field ukr0tapmax_l1l3", py_name="ukr0tapmax_l1l3", optional=True),
        DgsExactOptionalProperty("ukr0tapmax_l2l3", "r", "Stored TypTr4 field ukr0tapmax_l2l3", py_name="ukr0tapmax_l2l3", optional=True),
        DgsExactOptionalProperty("smoothf", "r", "Stored TypTr4 field smoothf", py_name="smoothf", optional=True),
        DgsExactOptionalProperty("c3nee", "r", "Stored TypTr4 field c3nee", py_name="c3nee", optional=True),
        DgsExactOptionalProperty("psi0", "r", "Stored TypTr4 field psi0", py_name="psi0", optional=True),
        DgsExactOptionalProperty("x4lin", "r", "Stored TypTr4 field x4lin", py_name="x4lin", optional=True),
        DgsExactOptionalProperty("x4air", "r", "Stored TypTr4 field x4air", py_name="x4air", optional=True),
        DgsExactOptionalProperty("smoothfac", "r", "Stored TypTr4 field smoothfac", py_name="smoothfac", optional=True),
        DgsExactOptionalProperty("Lwidth", "r", "Stored TypTr4 field Lwidth", py_name="Lwidth", optional=True),
        DgsExactOptionalProperty("gnrl_modif", "i", "Stored TypTr4 field gnrl_modif", py_name="gnrl_modif", optional=True),
        DgsProperty("root_id", "p", "Stored TypTr4 reference root_id", py_name="root_id", optional=True),
        DgsProperty("pStoch", "p", "Stored TypTr4 reference pStoch", py_name="pStoch", optional=True),
        DgsProperty("fcharl1_h0l1", "p", "Stored TypTr4 reference fcharl1_h0l1", py_name="fcharl1_h0l1", optional=True),
        DgsProperty("fcharr1_h0l1", "p", "Stored TypTr4 reference fcharr1_h0l1", py_name="fcharr1_h0l1", optional=True),
        DgsProperty("fcharl0_h0l1", "p", "Stored TypTr4 reference fcharl0_h0l1", py_name="fcharl0_h0l1", optional=True),
        DgsProperty("fcharr0_h0l1", "p", "Stored TypTr4 reference fcharr0_h0l1", py_name="fcharr0_h0l1", optional=True),
        DgsProperty("fcharl1_h0l2", "p", "Stored TypTr4 reference fcharl1_h0l2", py_name="fcharl1_h0l2", optional=True),
        DgsProperty("fcharr1_h0l2", "p", "Stored TypTr4 reference fcharr1_h0l2", py_name="fcharr1_h0l2", optional=True),
        DgsProperty("fcharl0_h0l2", "p", "Stored TypTr4 reference fcharl0_h0l2", py_name="fcharl0_h0l2", optional=True),
        DgsProperty("fcharr0_h0l2", "p", "Stored TypTr4 reference fcharr0_h0l2", py_name="fcharr0_h0l2", optional=True),
        DgsProperty("fcharl1_h0l3", "p", "Stored TypTr4 reference fcharl1_h0l3", py_name="fcharl1_h0l3", optional=True),
        DgsProperty("fcharr1_h0l3", "p", "Stored TypTr4 reference fcharr1_h0l3", py_name="fcharr1_h0l3", optional=True),
        DgsProperty("fcharl0_h0l3", "p", "Stored TypTr4 reference fcharl0_h0l3", py_name="fcharl0_h0l3", optional=True),
        DgsProperty("fcharr0_h0l3", "p", "Stored TypTr4 reference fcharr0_h0l3", py_name="fcharr0_h0l3", optional=True),
        DgsProperty("fcharl1_l1l2", "p", "Stored TypTr4 reference fcharl1_l1l2", py_name="fcharl1_l1l2", optional=True),
        DgsProperty("fcharr1_l1l2", "p", "Stored TypTr4 reference fcharr1_l1l2", py_name="fcharr1_l1l2", optional=True),
        DgsProperty("fcharl0_l1l2", "p", "Stored TypTr4 reference fcharl0_l1l2", py_name="fcharl0_l1l2", optional=True),
        DgsProperty("fcharr0_l1l2", "p", "Stored TypTr4 reference fcharr0_l1l2", py_name="fcharr0_l1l2", optional=True),
        DgsProperty("fcharl1_l1l3", "p", "Stored TypTr4 reference fcharl1_l1l3", py_name="fcharl1_l1l3", optional=True),
        DgsProperty("fcharr1_l1l3", "p", "Stored TypTr4 reference fcharr1_l1l3", py_name="fcharr1_l1l3", optional=True),
        DgsProperty("fcharl0_l1l3", "p", "Stored TypTr4 reference fcharl0_l1l3", py_name="fcharl0_l1l3", optional=True),
        DgsProperty("fcharr0_l1l3", "p", "Stored TypTr4 reference fcharr0_l1l3", py_name="fcharr0_l1l3", optional=True),
        DgsProperty("fcharl1_l2l3", "p", "Stored TypTr4 reference fcharl1_l2l3", py_name="fcharl1_l2l3", optional=True),
        DgsProperty("fcharr1_l2l3", "p", "Stored TypTr4 reference fcharr1_l2l3", py_name="fcharr1_l2l3", optional=True),
        DgsProperty("fcharl0_l2l3", "p", "Stored TypTr4 reference fcharl0_l2l3", py_name="fcharl0_l2l3", optional=True),
        DgsProperty("fcharr0_l2l3", "p", "Stored TypTr4 reference fcharr0_l2l3", py_name="fcharr0_l2l3", optional=True),
        DgsProperty("fcharl1_h0", "p", "Stored TypTr4 reference fcharl1_h0", py_name="fcharl1_h0", optional=True),
        DgsProperty("fcharr1_h0", "p", "Stored TypTr4 reference fcharr1_h0", py_name="fcharr1_h0", optional=True),
        DgsProperty("fcharl0_h0", "p", "Stored TypTr4 reference fcharl0_h0", py_name="fcharl0_h0", optional=True),
        DgsProperty("fcharr0_h0", "p", "Stored TypTr4 reference fcharr0_h0", py_name="fcharr0_h0", optional=True),
        DgsProperty("fcharl1_l1", "p", "Stored TypTr4 reference fcharl1_l1", py_name="fcharl1_l1", optional=True),
        DgsProperty("fcharr1_l1", "p", "Stored TypTr4 reference fcharr1_l1", py_name="fcharr1_l1", optional=True),
        DgsProperty("fcharl0_l1", "p", "Stored TypTr4 reference fcharl0_l1", py_name="fcharl0_l1", optional=True),
        DgsProperty("fcharr0_l1", "p", "Stored TypTr4 reference fcharr0_l1", py_name="fcharr0_l1", optional=True),
        DgsProperty("fcharl1_l2", "p", "Stored TypTr4 reference fcharl1_l2", py_name="fcharl1_l2", optional=True),
        DgsProperty("fcharr1_l2", "p", "Stored TypTr4 reference fcharr1_l2", py_name="fcharr1_l2", optional=True),
        DgsProperty("fcharl0_l2", "p", "Stored TypTr4 reference fcharl0_l2", py_name="fcharl0_l2", optional=True),
        DgsProperty("fcharr0_l2", "p", "Stored TypTr4 reference fcharr0_l2", py_name="fcharr0_l2", optional=True),
        DgsProperty("fcharl1_l3", "p", "Stored TypTr4 reference fcharl1_l3", py_name="fcharl1_l3", optional=True),
        DgsProperty("fcharr1_l3", "p", "Stored TypTr4 reference fcharr1_l3", py_name="fcharr1_l3", optional=True),
        DgsProperty("fcharl0_l3", "p", "Stored TypTr4 reference fcharl0_l3", py_name="fcharl0_l3", optional=True),
        DgsProperty("fcharr0_l3", "p", "Stored TypTr4 reference fcharr0_l3", py_name="fcharr0_l3", optional=True),
        DgsProperty("fcharbm", "p", "Stored TypTr4 reference fcharbm", py_name="fcharbm", optional=True),
        DgsProperty("fchargm", "p", "Stored TypTr4 reference fchargm", py_name="fchargm", optional=True),
    ]

    def __init__(self) -> None:
        self.ID: str = ""
        self.OP: str = ""
        self.loc_name: str = ""
        self.fold_id: str = ""
        self.inputData: int = 0

        self.pfe: float = 0.0
        self.chr_name: str = ""
        self.for_name: str = ""
        self.dat_src: str = ""

        self.trcon_h0: str = ""
        self.trcon_l1: str = ""
        self.trcon_l2: str = ""
        self.trcon_l3: str = ""
        self.vecgrp: str = ""

        self.ansiclass: str = ""
        self.manuf: str = ""
        self.appr_modby: str = ""
        self.appr_modif: int = 0

        self.sn_h0: float = 0.0
        self.sn_l1: float = 0.0
        self.sn_l2: float = 0.0
        self.sn_l3: float = 0.0

        self.un_h0: float = 0.0
        self.un_l1: float = 0.0
        self.un_l2: float = 0.0
        self.un_l3: float = 0.0

        self.uk_h0l1: float = 0.0
        self.uk_h0l2: float = 0.0
        self.uk_h0l3: float = 0.0
        self.uk_l1l2: float = 0.0
        self.uk_l1l3: float = 0.0
        self.uk_l2l3: float = 0.0

        self.pcu_h0l1: float = 0.0
        self.pcu_h0l2: float = 0.0
        self.pcu_h0l3: float = 0.0
        self.pcu_l1l2: float = 0.0
        self.pcu_l1l3: float = 0.0
        self.pcu_l2l3: float = 0.0

        self.uk_h0: float = 0.0
        self.uk_l1: float = 0.0
        self.uk_l2: float = 0.0
        self.uk_l3: float = 0.0

        self.pcu_h0: float = 0.0
        self.pcu_l1: float = 0.0
        self.pcu_l2: float = 0.0
        self.pcu_l3: float = 0.0

        self.curmag: float = 0.0
        self.cur0mag: float = 0.0

        self.ntapmin_h0: int = 0
        self.ntapmin_l1: int = 0
        self.ntapmin_l2: int = 0
        self.ntapmin_l3: int = 0

        self.ntapmax_h0: int = 0
        self.ntapmax_l1: int = 0
        self.ntapmax_l2: int = 0
        self.ntapmax_l3: int = 0

        self.ntapneu_h0: int = 0
        self.ntapneu_l1: int = 0
        self.ntapneu_l2: int = 0
        self.ntapneu_l3: int = 0

        self.dutap_h0: float = 0.0
        self.dutap_l1: float = 0.0
        self.dutap_l2: float = 0.0
        self.dutap_l3: float = 0.0

        self.phitr_h0: float = 0.0
        self.phitr_l1: float = 0.0
        self.phitr_l2: float = 0.0
        self.phitr_l3: float = 0.0

        self.oltc_h0: int = 0
        self.oltc_l1: int = 0
        self.oltc_l2: int = 0
        self.oltc_l3: int = 0

        self.uk0_h0l1: float = 0.0
        self.uk0_h0l2: float = 0.0
        self.uk0_h0l3: float = 0.0
        self.uk0_l1l2: float = 0.0
        self.uk0_l1l3: float = 0.0
        self.uk0_l2l3: float = 0.0

        self.ukr0_h0l1: float = 0.0
        self.ukr0_h0l2: float = 0.0
        self.ukr0_h0l3: float = 0.0
        self.ukr0_l1l2: float = 0.0
        self.ukr0_l1l3: float = 0.0
        self.ukr0_l2l3: float = 0.0

        self.ukr_h0l1: float = 0.0
        self.ukr_h0l2: float = 0.0
        self.ukr_h0l3: float = 0.0
        self.ukr_l1l2: float = 0.0
        self.ukr_l1l3: float = 0.0
        self.ukr_l2l3: float = 0.0

        self.xtor_h0l1: float = 0.0
        self.xtor_h0l2: float = 0.0
        self.xtor_h0l3: float = 0.0
        self.xtor_l1l2: float = 0.0
        self.xtor_l1l3: float = 0.0
        self.xtor_l2l3: float = 0.0

        self.r1pu_h0l1: float = 0.0
        self.r1pu_h0l2: float = 0.0
        self.r1pu_h0l3: float = 0.0
        self.r1pu_l1l2: float = 0.0
        self.r1pu_l1l3: float = 0.0
        self.r1pu_l2l3: float = 0.0

        self.x1pu_h0l1: float = 0.0
        self.x1pu_h0l2: float = 0.0
        self.x1pu_h0l3: float = 0.0
        self.x1pu_l1l2: float = 0.0
        self.x1pu_l1l3: float = 0.0
        self.x1pu_l2l3: float = 0.0

        self.r0pu_h0: float = 0.0
        self.r0pu_l1: float = 0.0
        self.r0pu_l2: float = 0.0
        self.r0pu_l3: float = 0.0

        self.x0pu_h0: float = 0.0
        self.x0pu_l1: float = 0.0
        self.x0pu_l2: float = 0.0
        self.x0pu_l3: float = 0.0

        self.bm1: float = 0.0
        self.gm1: float = 0.0

        self.desc_0: str = ""
        self.doc_id: str = ""
        self.gnrl_modby: str | None = None
        self.iSchemeStatus: int | None = None
        self.i_auto: int | None = None
        self.imagloc: int | None = None
        self.itrmt: int | None = None
        self.it0mt: int | None = None
        self.itrtype: int | None = None
        self.iTapLoading: int | None = None
        self.useKt: int | None = None
        self.itapzdep: int | None = None
        self.itapzside: int | None = None
        self.appr_status: int | None = None
        self.itrldf: int | None = None
        self.iIntPola: int | None = None
        self.iFinalSlope: int | None = None
        self.ksat: int | None = None
        self.iLimb: int | None = None
        self.iInterPol: int | None = None
        self.iFit: int | None = None
        self.iHyster: int | None = None
        self.uk0_h0: float | None = None
        self.uk0_l1: float | None = None
        self.uk0_l2: float | None = None
        self.uk0_l3: float | None = None
        self.ukr0_h0: float | None = None
        self.ukr0_l1: float | None = None
        self.ukr0_l2: float | None = None
        self.ukr0_l3: float | None = None
        self.trangle_h0: float | None = None
        self.trangle_l1: float | None = None
        self.trangle_l2: float | None = None
        self.trangle_l3: float | None = None
        self.pict3: float | None = None
        self.pitt3: float | None = None
        self.pict4: float | None = None
        self.pitt4: float | None = None
        self.twct4: float | None = None
        self.twtt4: float | None = None
        self.rtox0_n: float | None = None
        self.snfc_h: float | None = None
        self.snfc_m: float | None = None
        self.snfc_l: float | None = None
        self.uktapmin_h0l1: float | None = None
        self.uktapmin_h0l2: float | None = None
        self.uktapmin_h0l3: float | None = None
        self.uktapmin_l1l2: float | None = None
        self.uktapmin_l1l3: float | None = None
        self.uktapmin_l2l3: float | None = None
        self.pcutapmin_h0l1: float | None = None
        self.pcutapmin_h0l2: float | None = None
        self.pcutapmin_h0l3: float | None = None
        self.pcutapmin_l1l2: float | None = None
        self.pcutapmin_l1l3: float | None = None
        self.pcutapmin_l2l3: float | None = None
        self.uktapmax_h0l1: float | None = None
        self.uktapmax_h0l2: float | None = None
        self.uktapmax_h0l3: float | None = None
        self.uktapmax_l1l2: float | None = None
        self.uktapmax_l1l3: float | None = None
        self.uktapmax_l2l3: float | None = None
        self.pcutapmax_h0l1: float | None = None
        self.pcutapmax_h0l2: float | None = None
        self.pcutapmax_h0l3: float | None = None
        self.pcutapmax_l1l2: float | None = None
        self.pcutapmax_l1l3: float | None = None
        self.pcutapmax_l2l3: float | None = None
        self.uk0tapmin_h0l1: float | None = None
        self.uk0tapmin_h0l2: float | None = None
        self.uk0tapmin_h0l3: float | None = None
        self.uk0tapmin_l1l2: float | None = None
        self.uk0tapmin_l1l3: float | None = None
        self.uk0tapmin_l2l3: float | None = None
        self.ukr0tapmin_h0l1: float | None = None
        self.ukr0tapmin_h0l2: float | None = None
        self.ukr0tapmin_h0l3: float | None = None
        self.ukr0tapmin_l1l2: float | None = None
        self.ukr0tapmin_l1l3: float | None = None
        self.ukr0tapmin_l2l3: float | None = None
        self.uk0tapmax_h0l1: float | None = None
        self.uk0tapmax_h0l2: float | None = None
        self.uk0tapmax_h0l3: float | None = None
        self.uk0tapmax_l1l2: float | None = None
        self.uk0tapmax_l1l3: float | None = None
        self.uk0tapmax_l2l3: float | None = None
        self.ukr0tapmax_h0l1: float | None = None
        self.ukr0tapmax_h0l2: float | None = None
        self.ukr0tapmax_h0l3: float | None = None
        self.ukr0tapmax_l1l2: float | None = None
        self.ukr0tapmax_l1l3: float | None = None
        self.ukr0tapmax_l2l3: float | None = None
        self.smoothf: float | None = None
        self.c3nee: float | None = None
        self.psi0: float | None = None
        self.x4lin: float | None = None
        self.x4air: float | None = None
        self.smoothfac: float | None = None
        self.Lwidth: float | None = None
        self.gnrl_modif: int | None = None
        self.root_id: str | None = None
        self.pStoch: str | None = None
        self.fcharl1_h0l1: str | None = None
        self.fcharr1_h0l1: str | None = None
        self.fcharl0_h0l1: str | None = None
        self.fcharr0_h0l1: str | None = None
        self.fcharl1_h0l2: str | None = None
        self.fcharr1_h0l2: str | None = None
        self.fcharl0_h0l2: str | None = None
        self.fcharr0_h0l2: str | None = None
        self.fcharl1_h0l3: str | None = None
        self.fcharr1_h0l3: str | None = None
        self.fcharl0_h0l3: str | None = None
        self.fcharr0_h0l3: str | None = None
        self.fcharl1_l1l2: str | None = None
        self.fcharr1_l1l2: str | None = None
        self.fcharl0_l1l2: str | None = None
        self.fcharr0_l1l2: str | None = None
        self.fcharl1_l1l3: str | None = None
        self.fcharr1_l1l3: str | None = None
        self.fcharl0_l1l3: str | None = None
        self.fcharr0_l1l3: str | None = None
        self.fcharl1_l2l3: str | None = None
        self.fcharr1_l2l3: str | None = None
        self.fcharl0_l2l3: str | None = None
        self.fcharr0_l2l3: str | None = None
        self.fcharl1_h0: str | None = None
        self.fcharr1_h0: str | None = None
        self.fcharl0_h0: str | None = None
        self.fcharr0_h0: str | None = None
        self.fcharl1_l1: str | None = None
        self.fcharr1_l1: str | None = None
        self.fcharl0_l1: str | None = None
        self.fcharr0_l1: str | None = None
        self.fcharl1_l2: str | None = None
        self.fcharr1_l2: str | None = None
        self.fcharl0_l2: str | None = None
        self.fcharr0_l2: str | None = None
        self.fcharl1_l3: str | None = None
        self.fcharr1_l3: str | None = None
        self.fcharl0_l3: str | None = None
        self.fcharr0_l3: str | None = None
        self.fcharbm: str | None = None
        self.fchargm: str | None = None

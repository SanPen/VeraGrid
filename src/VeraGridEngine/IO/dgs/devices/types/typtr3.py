# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsexactoptionalproperty import DgsExactOptionalProperty
from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty

from typing import Any, Dict, List


from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement
from VeraGridEngine.IO.dgs.devices._parsing import parse_dgs_bounded_float_vector, split_dgs_line



class TypTr3(DGSElement):
    pfd_vector_names = ('satcue', 'satvol', 'satcur', 'satflux')
    __slots__ = (
        "ID",
        "loc_name",
        "fold_id",
        "curm3",
        "du3tp_h",
        "du3tp_l",
        "du3tp_m",
        "n3tmn_h",
        "n3tmn_l",
        "n3tmn_m",
        "n3tmx_h",
        "n3tmx_l",
        "n3tmx_m",
        "n3tp0_h",
        "n3tp0_l",
        "n3tp0_m",
        "nt3ag_h",
        "nt3ag_l",
        "nt3ag_m",
        "pcut3_h",
        "pcut3_l",
        "pcut3_m",
        "pfe",
        "ph3tr_h",
        "ph3tr_l",
        "ph3tr_m",
        "strn3_h",
        "strn3_l",
        "strn3_m",
        "tr3cn_h",
        "tr3cn_l",
        "tr3cn_m",
        "uk0hl",
        "uk0hm",
        "uk0ml",
        "uktr3_h",
        "uktr3_l",
        "uktr3_m",
        "ur0hl",
        "ur0hm",
        "ur0ml",
        "utrn3_h",
        "utrn3_l",
        "utrn3_m",
        "for_name",
        "itapos",
        "i3loc",
        "chr_name",
        "dat_src",
        "gnrl_modby",
        "ansiclass",
        "manuf",
        "appr_modby",
        "iSchemeStatus",
        "i30lc",
        "nt3ph",
        "itrmt",
        "it0mt",
        "itrtype",
        "oltc_h",
        "oltc_m",
        "oltc_l",
        "itapzdep",
        "itapzside",
        "iTapLoading",
        "appr_status",
        "itrldf",
        "iIntPola",
        "itratioadpt",
        "iFinalSlope",
        "ksat",
        "iLimb",
        "iInterPol",
        "iFit",
        "iHyster",
        "cr0m3",
        "pict3",
        "pitt3",
        "pict4",
        "pitt4",
        "twct3",
        "twtt3",
        "rtox0_n",
        "snfc_h",
        "snfc_m",
        "snfc_l",
        "uktr3mn_h",
        "uktr3mn_m",
        "uktr3mn_l",
        "pcut3mn_h",
        "pcut3mn_m",
        "pcut3mn_l",
        "uktr3mx_h",
        "uktr3mx_m",
        "uktr3mx_l",
        "pcut3mx_h",
        "pcut3mx_m",
        "pcut3mx_l",
        "uk0mnhm",
        "uk0mnml",
        "uk0mnhl",
        "ur0mnhm",
        "ur0mnml",
        "ur0mnhl",
        "uk0mxhm",
        "uk0mxml",
        "uk0mxhl",
        "ur0mxhm",
        "ur0mxml",
        "ur0mxhl",
        "smoothf",
        "c3nee",
        "psi0",
        "x3lin",
        "x3air",
        "smoothfac",
        "Lwidth",
        "gnrl_modif",
        "appr_modif",
        "typemetadata_version",
        "typemetadata_key",
        "typemetadata_changeLog",
        "desc",
        "pfd_vectors",
        "root_id",
        "doc_id",
        "pStoch",
        "fcharl1_h",
        "fcharr1_h",
        "fcharl0_h",
        "fcharr0_h",
        "fcharl1_m",
        "fcharr1_m",
        "fcharl0_m",
        "fcharr0_m",
        "fcharl1_l",
        "fcharr1_l",
        "fcharl0_l",
        "fcharr0_l",
        "fcharbm",
        "fchargm",
    )
    element_type = 'TypTr3'
    properties_list = [
        DgsProperty('ID', 'a:40', 'Unique identifier for DGS file', py_name='ID'),
        DgsProperty('loc_name', 'a', 'Name', py_name='loc_name'),
        DgsProperty('fold_id', 'p', 'In Folder', py_name='fold_id'),
        DgsProperty('curm3', 'r', 'No-Load Current in %', py_name='curm3'),
        DgsProperty('du3tp_h', 'r', 'Additional Voltage per Tap at HV Side in %', py_name='du3tp_h'),
        DgsProperty('du3tp_l', 'r', 'Additional Voltage per Tap at LV Side in %', py_name='du3tp_l'),
        DgsProperty('du3tp_m', 'r', 'Additional Voltage per Tap at MV Side in %', py_name='du3tp_m'),
        DgsProperty('n3tmn_h', 'i', 'Minimum Tap Position at HV Side', py_name='n3tmn_h'),
        DgsProperty('n3tmn_l', 'i', 'Minimum Tap Position at LV Side', py_name='n3tmn_l'),
        DgsProperty('n3tmn_m', 'i', 'Minimum Tap Position at MV Side', py_name='n3tmn_m'),
        DgsProperty('n3tmx_h', 'i', 'Maximum Tap Position at HV Side', py_name='n3tmx_h'),
        DgsProperty('n3tmx_l', 'i', 'Maximum Tap Position at LV Side', py_name='n3tmx_l'),
        DgsProperty('n3tmx_m', 'i', 'Maximum Tap Position at MV Side', py_name='n3tmx_m'),
        DgsProperty('n3tp0_h', 'i', 'Neutral Tap Position at HV Side', py_name='n3tp0_h'),
        DgsProperty('n3tp0_l', 'i', 'Neutral Tap Position at LV Side', py_name='n3tp0_l'),
        DgsProperty('n3tp0_m', 'i', 'Neutral Tap Position at MV Side', py_name='n3tp0_m'),
        DgsProperty('nt3ag_h', 'r', 'Vector Group Phase Shift at HV Side in multiples of 30 deg', py_name='nt3ag_h'),
        DgsProperty('nt3ag_l', 'r', 'Vector Group Phase Shift at LV Side in multiples of 30 deg', py_name='nt3ag_l'),
        DgsProperty('nt3ag_m', 'r', 'Vector Group Phase Shift at MV Side in multiples of 30 deg', py_name='nt3ag_m'),
        DgsProperty('pcut3_h', 'r', 'Copper Losses of HV-MV Branch in kW', py_name='pcut3_h'),
        DgsProperty('pcut3_l', 'r', 'Copper Losses of LV-HV Branch in kW', py_name='pcut3_l'),
        DgsProperty('pcut3_m', 'r', 'Copper Losses of MV-LV Branch in kW', py_name='pcut3_m'),
        DgsProperty('pfe', 'r', 'No-Load Losses in kW', py_name='pfe'),
        DgsProperty('ph3tr_h', 'r', 'Phase of du at HV Side in deg', py_name='ph3tr_h'),
        DgsProperty('ph3tr_l', 'r', 'Phase of du at LV Side in deg', py_name='ph3tr_l'),
        DgsProperty('ph3tr_m', 'r', 'Phase of du at MV Side in deg', py_name='ph3tr_m'),
        DgsProperty('strn3_h', 'r', 'Rated Power of HV Winding in MVA', py_name='strn3_h'),
        DgsProperty('strn3_l', 'r', 'Rated Power of LV Winding in MVA', py_name='strn3_l'),
        DgsProperty('strn3_m', 'r', 'Rated Power of MV Winding in MVA', py_name='strn3_m'),
        DgsProperty('tr3cn_h', 'a', 'Vector Group at HV Side: Y:YN:Z:ZN:D', py_name='tr3cn_h'),
        DgsProperty('tr3cn_l', 'a', 'Vector Group at LV Side: Y:YN:Z:ZN:D', py_name='tr3cn_l'),
        DgsProperty('tr3cn_m', 'a', 'Vector Group at MV Side: Y:YN:Z:ZN:D', py_name='tr3cn_m'),
        DgsProperty('uk0hl', 'r', 'Zero-Sequence Short-Circuit Voltage between HV and LV in %', py_name='uk0hl'),
        DgsProperty('uk0hm', 'r', 'Zero-Sequence Short-Circuit Voltage between HV and MV in %', py_name='uk0hm'),
        DgsProperty('uk0ml', 'r', 'Zero-Sequence Short-Circuit Voltage between MV and LV in %', py_name='uk0ml'),
        DgsProperty('uktr3_h', 'r', 'Positive-Sequence Short-Circuit Voltage of HV-MV Branch in %', py_name='uktr3_h'),
        DgsProperty('uktr3_l', 'r', 'Positive-Sequence Short-Circuit Voltage of LV-HV Branch in %', py_name='uktr3_l'),
        DgsProperty('uktr3_m', 'r', 'Positive-Sequence Short-Circuit Voltage of MV-LV Branch in %', py_name='uktr3_m'),
        DgsProperty('ur0hl', 'r', 'Real Part of uk0 between HV and LV in %', py_name='ur0hl'),
        DgsProperty('ur0hm', 'r', 'Real Part of uk0 between HV and MV in %', py_name='ur0hm'),
        DgsProperty('ur0ml', 'r', 'Real Part of uk0 between MV and LV in %', py_name='ur0ml'),
        DgsProperty('utrn3_h', 'r', 'Rated Voltage at HV Side in kV', py_name='utrn3_h'),
        DgsProperty('utrn3_l', 'r', 'Rated Voltage at LV Side in kV', py_name='utrn3_l'),
        DgsProperty('utrn3_m', 'r', 'Rated Voltage at MV Side in kV', py_name='utrn3_m'),
        DgsProperty('for_name', 'a:50', 'Foreign Key', py_name='for_name'),
        DgsProperty('itapos', 'i', 'Tapped Winding Position Code', py_name='itapos'),
        DgsProperty('i3loc', 'i', 'Transformer Model Layout Code', py_name='i3loc'),
        DgsExactOptionalProperty("chr_name", "a:40", "Stored TypTr3 field chr_name", py_name="chr_name", optional=True),
        DgsExactOptionalProperty("dat_src", "a:6", "Stored TypTr3 field dat_src", py_name="dat_src", optional=True),
        DgsExactOptionalProperty("gnrl_modby", "a:80", "Stored TypTr3 field gnrl_modby", py_name="gnrl_modby", optional=True),
        DgsExactOptionalProperty("ansiclass", "a:10", "Stored TypTr3 field ansiclass", py_name="ansiclass", optional=True),
        DgsExactOptionalProperty("manuf", "a:40", "Stored TypTr3 field manuf", py_name="manuf", optional=True),
        DgsExactOptionalProperty("appr_modby", "a:80", "Stored TypTr3 field appr_modby", py_name="appr_modby", optional=True),
        DgsExactOptionalProperty("iSchemeStatus", "i", "Stored TypTr3 field iSchemeStatus", py_name="iSchemeStatus", optional=True),
        DgsExactOptionalProperty("i30lc", "i", "Stored TypTr3 field i30lc", py_name="i30lc", optional=True),
        DgsExactOptionalProperty("nt3ph", "i", "Stored TypTr3 field nt3ph", py_name="nt3ph", optional=True),
        DgsExactOptionalProperty("itrmt", "i", "Stored TypTr3 field itrmt", py_name="itrmt", optional=True),
        DgsExactOptionalProperty("it0mt", "i", "Stored TypTr3 field it0mt", py_name="it0mt", optional=True),
        DgsExactOptionalProperty("itrtype", "i", "Stored TypTr3 field itrtype", py_name="itrtype", optional=True),
        DgsExactOptionalProperty("oltc_h", "i", "Stored TypTr3 field oltc_h", py_name="oltc_h", optional=True),
        DgsExactOptionalProperty("oltc_m", "i", "Stored TypTr3 field oltc_m", py_name="oltc_m", optional=True),
        DgsExactOptionalProperty("oltc_l", "i", "Stored TypTr3 field oltc_l", py_name="oltc_l", optional=True),
        DgsExactOptionalProperty("itapzdep", "i", "Stored TypTr3 field itapzdep", py_name="itapzdep", optional=True),
        DgsExactOptionalProperty("itapzside", "i", "Stored TypTr3 field itapzside", py_name="itapzside", optional=True),
        DgsExactOptionalProperty("iTapLoading", "i", "Stored TypTr3 field iTapLoading", py_name="iTapLoading", optional=True),
        DgsExactOptionalProperty("appr_status", "i", "Stored TypTr3 field appr_status", py_name="appr_status", optional=True),
        DgsExactOptionalProperty("itrldf", "i", "Stored TypTr3 field itrldf", py_name="itrldf", optional=True),
        DgsExactOptionalProperty("iIntPola", "i", "Stored TypTr3 field iIntPola", py_name="iIntPola", optional=True),
        DgsExactOptionalProperty("itratioadpt", "i", "Stored TypTr3 field itratioadpt", py_name="itratioadpt", optional=True),
        DgsExactOptionalProperty("iFinalSlope", "i", "Stored TypTr3 field iFinalSlope", py_name="iFinalSlope", optional=True),
        DgsExactOptionalProperty("ksat", "i", "Stored TypTr3 field ksat", py_name="ksat", optional=True),
        DgsExactOptionalProperty("iLimb", "i", "Stored TypTr3 field iLimb", py_name="iLimb", optional=True),
        DgsExactOptionalProperty("iInterPol", "i", "Stored TypTr3 field iInterPol", py_name="iInterPol", optional=True),
        DgsExactOptionalProperty("iFit", "i", "Stored TypTr3 field iFit", py_name="iFit", optional=True),
        DgsExactOptionalProperty("iHyster", "i", "Stored TypTr3 field iHyster", py_name="iHyster", optional=True),
        DgsExactOptionalProperty("cr0m3", "r", "Stored TypTr3 field cr0m3", py_name="cr0m3", optional=True),
        DgsExactOptionalProperty("pict3", "r", "Stored TypTr3 field pict3", py_name="pict3", optional=True),
        DgsExactOptionalProperty("pitt3", "r", "Stored TypTr3 field pitt3", py_name="pitt3", optional=True),
        DgsExactOptionalProperty("pict4", "r", "Stored TypTr3 field pict4", py_name="pict4", optional=True),
        DgsExactOptionalProperty("pitt4", "r", "Stored TypTr3 field pitt4", py_name="pitt4", optional=True),
        DgsExactOptionalProperty("twct3", "r", "Stored TypTr3 field twct3", py_name="twct3", optional=True),
        DgsExactOptionalProperty("twtt3", "r", "Stored TypTr3 field twtt3", py_name="twtt3", optional=True),
        DgsExactOptionalProperty("rtox0_n", "r", "Stored TypTr3 field rtox0_n", py_name="rtox0_n", optional=True),
        DgsExactOptionalProperty("snfc_h", "r", "Stored TypTr3 field snfc_h", py_name="snfc_h", optional=True),
        DgsExactOptionalProperty("snfc_m", "r", "Stored TypTr3 field snfc_m", py_name="snfc_m", optional=True),
        DgsExactOptionalProperty("snfc_l", "r", "Stored TypTr3 field snfc_l", py_name="snfc_l", optional=True),
        DgsExactOptionalProperty("uktr3mn_h", "r", "Stored TypTr3 field uktr3mn_h", py_name="uktr3mn_h", optional=True),
        DgsExactOptionalProperty("uktr3mn_m", "r", "Stored TypTr3 field uktr3mn_m", py_name="uktr3mn_m", optional=True),
        DgsExactOptionalProperty("uktr3mn_l", "r", "Stored TypTr3 field uktr3mn_l", py_name="uktr3mn_l", optional=True),
        DgsExactOptionalProperty("pcut3mn_h", "r", "Stored TypTr3 field pcut3mn_h", py_name="pcut3mn_h", optional=True),
        DgsExactOptionalProperty("pcut3mn_m", "r", "Stored TypTr3 field pcut3mn_m", py_name="pcut3mn_m", optional=True),
        DgsExactOptionalProperty("pcut3mn_l", "r", "Stored TypTr3 field pcut3mn_l", py_name="pcut3mn_l", optional=True),
        DgsExactOptionalProperty("uktr3mx_h", "r", "Stored TypTr3 field uktr3mx_h", py_name="uktr3mx_h", optional=True),
        DgsExactOptionalProperty("uktr3mx_m", "r", "Stored TypTr3 field uktr3mx_m", py_name="uktr3mx_m", optional=True),
        DgsExactOptionalProperty("uktr3mx_l", "r", "Stored TypTr3 field uktr3mx_l", py_name="uktr3mx_l", optional=True),
        DgsExactOptionalProperty("pcut3mx_h", "r", "Stored TypTr3 field pcut3mx_h", py_name="pcut3mx_h", optional=True),
        DgsExactOptionalProperty("pcut3mx_m", "r", "Stored TypTr3 field pcut3mx_m", py_name="pcut3mx_m", optional=True),
        DgsExactOptionalProperty("pcut3mx_l", "r", "Stored TypTr3 field pcut3mx_l", py_name="pcut3mx_l", optional=True),
        DgsExactOptionalProperty("uk0mnhm", "r", "Stored TypTr3 field uk0mnhm", py_name="uk0mnhm", optional=True),
        DgsExactOptionalProperty("uk0mnml", "r", "Stored TypTr3 field uk0mnml", py_name="uk0mnml", optional=True),
        DgsExactOptionalProperty("uk0mnhl", "r", "Stored TypTr3 field uk0mnhl", py_name="uk0mnhl", optional=True),
        DgsExactOptionalProperty("ur0mnhm", "r", "Stored TypTr3 field ur0mnhm", py_name="ur0mnhm", optional=True),
        DgsExactOptionalProperty("ur0mnml", "r", "Stored TypTr3 field ur0mnml", py_name="ur0mnml", optional=True),
        DgsExactOptionalProperty("ur0mnhl", "r", "Stored TypTr3 field ur0mnhl", py_name="ur0mnhl", optional=True),
        DgsExactOptionalProperty("uk0mxhm", "r", "Stored TypTr3 field uk0mxhm", py_name="uk0mxhm", optional=True),
        DgsExactOptionalProperty("uk0mxml", "r", "Stored TypTr3 field uk0mxml", py_name="uk0mxml", optional=True),
        DgsExactOptionalProperty("uk0mxhl", "r", "Stored TypTr3 field uk0mxhl", py_name="uk0mxhl", optional=True),
        DgsExactOptionalProperty("ur0mxhm", "r", "Stored TypTr3 field ur0mxhm", py_name="ur0mxhm", optional=True),
        DgsExactOptionalProperty("ur0mxml", "r", "Stored TypTr3 field ur0mxml", py_name="ur0mxml", optional=True),
        DgsExactOptionalProperty("ur0mxhl", "r", "Stored TypTr3 field ur0mxhl", py_name="ur0mxhl", optional=True),
        DgsExactOptionalProperty("smoothf", "r", "Stored TypTr3 field smoothf", py_name="smoothf", optional=True),
        DgsExactOptionalProperty("c3nee", "r", "Stored TypTr3 field c3nee", py_name="c3nee", optional=True),
        DgsExactOptionalProperty("psi0", "r", "Stored TypTr3 field psi0", py_name="psi0", optional=True),
        DgsExactOptionalProperty("x3lin", "r", "Stored TypTr3 field x3lin", py_name="x3lin", optional=True),
        DgsExactOptionalProperty("x3air", "r", "Stored TypTr3 field x3air", py_name="x3air", optional=True),
        DgsExactOptionalProperty("smoothfac", "r", "Stored TypTr3 field smoothfac", py_name="smoothfac", optional=True),
        DgsExactOptionalProperty("Lwidth", "r", "Stored TypTr3 field Lwidth", py_name="Lwidth", optional=True),
        DgsExactOptionalProperty("gnrl_modif", "i", "Stored TypTr3 field gnrl_modif", py_name="gnrl_modif", optional=True),
        DgsExactOptionalProperty("appr_modif", "i", "Stored TypTr3 field appr_modif", py_name="appr_modif", optional=True),
        DgsExactOptionalProperty("typemetadata_version", "a:2048", "Stored TypTr3 typemetadata_version", py_name="typemetadata_version", optional=True),
        DgsExactOptionalProperty("typemetadata_key", "a:2048", "Stored TypTr3 typemetadata_key", py_name="typemetadata_key", optional=True),
        DgsExactOptionalProperty("typemetadata_changeLog", "a:2048", "Stored TypTr3 typemetadata_changeLog", py_name="typemetadata_changeLog", optional=True),
        DgsExactOptionalProperty("desc", "a:2048", "Stored TypTr3 desc", py_name="desc", optional=True),
        DgsProperty("root_id", "p", "Stored TypTr3 reference root_id", py_name="root_id", optional=True),
        DgsProperty("doc_id", "p", "Stored TypTr3 reference doc_id", py_name="doc_id", optional=True),
        DgsProperty("pStoch", "p", "Stored TypTr3 reference pStoch", py_name="pStoch", optional=True),
        DgsProperty("fcharl1_h", "p", "Stored TypTr3 reference fcharl1_h", py_name="fcharl1_h", optional=True),
        DgsProperty("fcharr1_h", "p", "Stored TypTr3 reference fcharr1_h", py_name="fcharr1_h", optional=True),
        DgsProperty("fcharl0_h", "p", "Stored TypTr3 reference fcharl0_h", py_name="fcharl0_h", optional=True),
        DgsProperty("fcharr0_h", "p", "Stored TypTr3 reference fcharr0_h", py_name="fcharr0_h", optional=True),
        DgsProperty("fcharl1_m", "p", "Stored TypTr3 reference fcharl1_m", py_name="fcharl1_m", optional=True),
        DgsProperty("fcharr1_m", "p", "Stored TypTr3 reference fcharr1_m", py_name="fcharr1_m", optional=True),
        DgsProperty("fcharl0_m", "p", "Stored TypTr3 reference fcharl0_m", py_name="fcharl0_m", optional=True),
        DgsProperty("fcharr0_m", "p", "Stored TypTr3 reference fcharr0_m", py_name="fcharr0_m", optional=True),
        DgsProperty("fcharl1_l", "p", "Stored TypTr3 reference fcharl1_l", py_name="fcharl1_l", optional=True),
        DgsProperty("fcharr1_l", "p", "Stored TypTr3 reference fcharr1_l", py_name="fcharr1_l", optional=True),
        DgsProperty("fcharl0_l", "p", "Stored TypTr3 reference fcharl0_l", py_name="fcharl0_l", optional=True),
        DgsProperty("fcharr0_l", "p", "Stored TypTr3 reference fcharr0_l", py_name="fcharr0_l", optional=True),
        DgsProperty("fcharbm", "p", "Stored TypTr3 reference fcharbm", py_name="fcharbm", optional=True),
        DgsProperty("fchargm", "p", "Stored TypTr3 reference fchargm", py_name="fchargm", optional=True),
    ]

    def __init__(self) -> None:
        self.ID: str = ""
        self.loc_name: str = ""
        self.fold_id: str = ""

        # reals (r)
        self.curm3: float = 0.0
        self.du3tp_h: float = 0.0
        self.du3tp_l: float = 0.0
        self.du3tp_m: float = 0.0

        # ints (i)
        self.n3tmn_h: int = 0
        self.n3tmn_l: int = 0
        self.n3tmn_m: int = 0
        self.n3tmx_h: int = 0
        self.n3tmx_l: int = 0
        self.n3tmx_m: int = 0
        self.n3tp0_h: int = 0
        self.n3tp0_l: int = 0
        self.n3tp0_m: int = 0

        # reals (r)
        self.nt3ag_h: float = 0.0
        self.nt3ag_l: float = 0.0
        self.nt3ag_m: float = 0.0
        self.pcut3_h: float = 0.0
        self.pcut3_l: float = 0.0
        self.pcut3_m: float = 0.0
        self.pfe: float = 0.0
        self.ph3tr_h: float = 0.0
        self.ph3tr_l: float = 0.0
        self.ph3tr_m: float = 0.0
        self.strn3_h: float = 0.0
        self.strn3_l: float = 0.0
        self.strn3_m: float = 0.0

        # strings (a)
        self.tr3cn_h: str = ""
        self.tr3cn_l: str = ""
        self.tr3cn_m: str = ""

        # reals (r)
        self.uk0hl: float = 0.0
        self.uk0hm: float = 0.0
        self.uk0ml: float = 0.0
        self.uktr3_h: float = 0.0
        self.uktr3_l: float = 0.0
        self.uktr3_m: float = 0.0
        self.ur0hl: float = 0.0
        self.ur0hm: float = 0.0
        self.ur0ml: float = 0.0
        self.utrn3_h: float = 0.0
        self.utrn3_l: float = 0.0
        self.utrn3_m: float = 0.0

        # strings (a:50)
        self.for_name: str = ""

        # ints (i)
        self.itapos: int = 0
        self.i3loc: int = 0
        self.chr_name: str | None = None
        self.dat_src: str | None = None
        self.gnrl_modby: str | None = None
        self.ansiclass: str | None = None
        self.manuf: str | None = None
        self.appr_modby: str | None = None
        self.iSchemeStatus: int | None = None
        self.i30lc: int | None = None
        self.nt3ph: int | None = None
        self.itrmt: int | None = None
        self.it0mt: int | None = None
        self.itrtype: int | None = None
        self.oltc_h: int | None = None
        self.oltc_m: int | None = None
        self.oltc_l: int | None = None
        self.itapzdep: int | None = None
        self.itapzside: int | None = None
        self.iTapLoading: int | None = None
        self.appr_status: int | None = None
        self.itrldf: int | None = None
        self.iIntPola: int | None = None
        self.itratioadpt: int | None = None
        self.iFinalSlope: int | None = None
        self.ksat: int | None = None
        self.iLimb: int | None = None
        self.iInterPol: int | None = None
        self.iFit: int | None = None
        self.iHyster: int | None = None
        self.cr0m3: float | None = None
        self.pict3: float | None = None
        self.pitt3: float | None = None
        self.pict4: float | None = None
        self.pitt4: float | None = None
        self.twct3: float | None = None
        self.twtt3: float | None = None
        self.rtox0_n: float | None = None
        self.snfc_h: float | None = None
        self.snfc_m: float | None = None
        self.snfc_l: float | None = None
        self.uktr3mn_h: float | None = None
        self.uktr3mn_m: float | None = None
        self.uktr3mn_l: float | None = None
        self.pcut3mn_h: float | None = None
        self.pcut3mn_m: float | None = None
        self.pcut3mn_l: float | None = None
        self.uktr3mx_h: float | None = None
        self.uktr3mx_m: float | None = None
        self.uktr3mx_l: float | None = None
        self.pcut3mx_h: float | None = None
        self.pcut3mx_m: float | None = None
        self.pcut3mx_l: float | None = None
        self.uk0mnhm: float | None = None
        self.uk0mnml: float | None = None
        self.uk0mnhl: float | None = None
        self.ur0mnhm: float | None = None
        self.ur0mnml: float | None = None
        self.ur0mnhl: float | None = None
        self.uk0mxhm: float | None = None
        self.uk0mxml: float | None = None
        self.uk0mxhl: float | None = None
        self.ur0mxhm: float | None = None
        self.ur0mxml: float | None = None
        self.ur0mxhl: float | None = None
        self.smoothf: float | None = None
        self.c3nee: float | None = None
        self.psi0: float | None = None
        self.x3lin: float | None = None
        self.x3air: float | None = None
        self.smoothfac: float | None = None
        self.Lwidth: float | None = None
        self.gnrl_modif: int | None = None
        self.appr_modif: int | None = None
        self.typemetadata_version: str | None = None
        self.typemetadata_key: str | None = None
        self.typemetadata_changeLog: str | None = None
        self.desc: str | None = None
        self.pfd_vectors: dict[str, list[float]] = dict()
        self.root_id: str | None = None
        self.doc_id: str | None = None
        self.pStoch: str | None = None
        self.fcharl1_h: str | None = None
        self.fcharr1_h: str | None = None
        self.fcharl0_h: str | None = None
        self.fcharr0_h: str | None = None
        self.fcharl1_m: str | None = None
        self.fcharr1_m: str | None = None
        self.fcharl0_m: str | None = None
        self.fcharr0_m: str | None = None
        self.fcharl1_l: str | None = None
        self.fcharr1_l: str | None = None
        self.fcharl0_l: str | None = None
        self.fcharr0_l: str | None = None
        self.fcharbm: str | None = None
        self.fchargm: str | None = None

    @classmethod
    def parse_line(cls, line: str, header_map: dict[str, int]) -> "TypTr3":
        """Read the transformer type and its stored saturation vectors.

        :param line: Raw DGS row.
        :param header_map: DGS field-to-column mapping.
        :return: Parsed transformer type.
        """
        obj: TypTr3 = super().parse_line(line, header_map)
        parts: List[str] = split_dgs_line(line)
        for name in obj.pfd_vector_names:
            if f"{name}:SIZEROW" in header_map:
                obj.pfd_vectors[name] = parse_dgs_bounded_float_vector(parts, header_map, name, len(header_map))
            else:
                pass
        return obj

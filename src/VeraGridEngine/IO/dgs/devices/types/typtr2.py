# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsexactoptionalproperty import DgsExactOptionalProperty
from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty

from typing import Any, Dict, List


from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement
from VeraGridEngine.IO.dgs.devices._parsing import dgs_get, parse_dgs_bounded_float_vector, split_dgs_line



class TypTr2(DGSElement):
    pfd_vector_names = ('satcur', 'satflux', 'satcue', 'satvol')
    __slots__ = (
        "ID",
        "loc_name",
        "fold_id",
        "strn",
        "frnom",
        "utrn_h",
        "utrn_l",
        "uktr",
        "pcutr",
        "uk0tr",
        "ur0tr",
        "tr2cn_h",
        "tr2cn_l",
        "nt2ag",
        "curmg",
        "pfe",
        "zx0hl_n",
        "tap_side",
        "dutap",
        "phitr",
        "nntap0",
        "ntpmn",
        "ntpmx",
        "manuf",
        "chr_name",
        "for_name",
        "nt2ph",
        "itapch",
        "itapzdep",
        "uktmn",
        "uktmx",
        "pcutmn",
        "pcutmx",
        "dat_src",
        "gnrl_modby",
        "fdtr2r",
        "ansiclass",
        "appr_modby",
        "iSchemeStatus",
        "itapch2",
        "ntpmx2",
        "ntpmn2",
        "nntap02",
        "tap_side2",
        "tapchtype2",
        "iTapLoading",
        "iIntDelta",
        "itrmt",
        "it0mt",
        "iFinalSlope",
        "ksat",
        "iLimb",
        "iInterPol",
        "iFit",
        "iHyster",
        "itrtype",
        "tapchtype",
        "oltc",
        "oltc2",
        "appr_status",
        "itrldf",
        "iIntPola",
        "itratioadpt",
        "dphitap",
        "dutap2",
        "phitr2",
        "dphitap2",
        "uk0_hlo",
        "ur0_hlo",
        "uk0_lho",
        "ur0_lho",
        "uk0_hls",
        "ur0_hls",
        "itrdl",
        "itrdr",
        "cknee",
        "psi0",
        "xmlin",
        "xmair",
        "smoothfac",
        "Lwidth",
        "zx0hl_h",
        "itrdl0",
        "itrdr0",
        "rtox0_n",
        "pict1",
        "pitt1",
        "pict2",
        "pitt2",
        "twct2",
        "twtt2",
        "strnfc",
        "uk0tmn",
        "uk0rtmn",
        "uk0tmx",
        "uk0rtmx",
        "smoothf",
        "eddypc",
        "gnrl_modif",
        "appr_modif",
        "doc_id",
        "pStoch",
        "fcharl1",
        "fcharr1",
        "fcharl0",
        "fcharr0",
        "fcharbm",
        "fchargm",
        "root_id",
        "typemetadata_version",
        "typemetadata_key",
        "typemetadata_changeLog",
        "desc",
        "pfd_vectors",
    )
    element_type = 'TypTr2'
    properties_list = [
        DgsProperty('ID', 'a:40', 'Unique identifier for DGS file', py_name='ID'),
        DgsProperty('loc_name', 'a:40', 'Name', py_name='loc_name'),
        DgsProperty('fold_id', 'p', 'In Folder', py_name='fold_id'),
        DgsProperty('strn', 'r', 'Rated Power in MVA', py_name='strn'),
        DgsProperty('frnom', 'r', 'Nominal Frequency in Hz', py_name='frnom'),
        DgsProperty('utrn_h', 'r', 'Rated Voltage: HV-Side in kV', py_name='utrn_h'),
        DgsProperty('utrn_l', 'r', 'Rated Voltage: LV-Side in kV', py_name='utrn_l'),
        DgsProperty('uktr', 'r', 'Positive Sequence Impedance: Short-Circuit Voltage uk in %', py_name='uktr'),
        DgsProperty('pcutr', 'r', 'Positive Sequence Impedance: Copper Losses in kW', py_name='pcutr'),
        DgsProperty('uk0tr', 'r', 'Zero Sequence Impedance: Short-Circuit Voltage uk0 in %', py_name='uk0tr'),
        DgsProperty('ur0tr', 'r', 'Zero Sequence Impedance: SHC-Voltage (Re(uk0)) uk0r in %', py_name='ur0tr'),
        DgsProperty('tr2cn_h', 'a:2', 'Vector Group: HV-Side:Y :YN:Z :ZN:D', py_name='tr2cn_h'),
        DgsProperty('tr2cn_l', 'a:2', 'Vector Group: LV-Side:Y :YN:Z :ZN:D', py_name='tr2cn_l'),
        DgsProperty('nt2ag', 'r', 'Vector Group: Phase Shift in *30deg', py_name='nt2ag'),
        DgsProperty('curmg', 'r', 'Magnetizing Impedance: No Load Current in %', py_name='curmg'),
        DgsProperty('pfe', 'r', 'Magnetizing Impedance: No Load Losses in kW', py_name='pfe'),
        DgsProperty('zx0hl_n', 'r', 'Zero Sequence Magnetizing Impedance: Mag. Impedance/uk0', py_name='zx0hl_n'),
        DgsProperty('tap_side', 'i', 'Tap Changer 1: at Side:HV:LV', py_name='tap_side'),
        DgsProperty('dutap', 'r', 'Additional Voltage per Tap in %', py_name='dutap'),
        DgsProperty('phitr', 'r', 'Phase of du in deg', py_name='phitr'),
        DgsProperty('nntap0', 'i', 'Neutral Position', py_name='nntap0'),
        DgsProperty('ntpmn', 'i', 'Minimum Position', py_name='ntpmn'),
        DgsProperty('ntpmx', 'i', 'Maximum Position', py_name='ntpmx'),
        DgsProperty('manuf', 'a:20', 'Manufacturer', py_name='manuf'),
        DgsProperty('chr_name', 'a:20', 'Characteristic Name', py_name='chr_name'),
        DgsProperty('for_name', 'a:50', 'Foreign Key', py_name='for_name'),
        DgsProperty('nt2ph', 'i', 'Number of Phases', py_name='nt2ph'),
        DgsProperty('itapch', 'i', 'Tap Changer Type Code', py_name='itapch'),
        DgsExactOptionalProperty("dat_src", "a:6", "Stored TypTr2 field dat_src", py_name="dat_src", optional=True),
        DgsExactOptionalProperty("gnrl_modby", "a:80", "Stored TypTr2 field gnrl_modby", py_name="gnrl_modby", optional=True),
        DgsExactOptionalProperty("fdtr2r", "a:4", "Stored TypTr2 field fdtr2r", py_name="fdtr2r", optional=True),
        DgsExactOptionalProperty("ansiclass", "a:10", "Stored TypTr2 field ansiclass", py_name="ansiclass", optional=True),
        DgsExactOptionalProperty("appr_modby", "a:80", "Stored TypTr2 field appr_modby", py_name="appr_modby", optional=True),
        DgsExactOptionalProperty("iSchemeStatus", "i", "Stored TypTr2 field iSchemeStatus", py_name="iSchemeStatus", optional=True),
        DgsExactOptionalProperty("itapch2", "i", "Stored TypTr2 field itapch2", py_name="itapch2", optional=True),
        DgsExactOptionalProperty("ntpmx2", "i", "Stored TypTr2 field ntpmx2", py_name="ntpmx2", optional=True),
        DgsExactOptionalProperty("ntpmn2", "i", "Stored TypTr2 field ntpmn2", py_name="ntpmn2", optional=True),
        DgsExactOptionalProperty("nntap02", "i", "Stored TypTr2 field nntap02", py_name="nntap02", optional=True),
        DgsExactOptionalProperty("tap_side2", "i", "Stored TypTr2 field tap_side2", py_name="tap_side2", optional=True),
        DgsExactOptionalProperty("tapchtype2", "i", "Stored TypTr2 field tapchtype2", py_name="tapchtype2", optional=True),
        DgsExactOptionalProperty("iTapLoading", "i", "Stored TypTr2 field iTapLoading", py_name="iTapLoading", optional=True),
        DgsExactOptionalProperty("iIntDelta", "i", "Stored TypTr2 field iIntDelta", py_name="iIntDelta", optional=True),
        DgsExactOptionalProperty("itrmt", "i", "Stored TypTr2 field itrmt", py_name="itrmt", optional=True),
        DgsExactOptionalProperty("it0mt", "i", "Stored TypTr2 field it0mt", py_name="it0mt", optional=True),
        DgsExactOptionalProperty("iFinalSlope", "i", "Stored TypTr2 field iFinalSlope", py_name="iFinalSlope", optional=True),
        DgsExactOptionalProperty("ksat", "i", "Stored TypTr2 field ksat", py_name="ksat", optional=True),
        DgsExactOptionalProperty("iLimb", "i", "Stored TypTr2 field iLimb", py_name="iLimb", optional=True),
        DgsExactOptionalProperty("iInterPol", "i", "Stored TypTr2 field iInterPol", py_name="iInterPol", optional=True),
        DgsExactOptionalProperty("iFit", "i", "Stored TypTr2 field iFit", py_name="iFit", optional=True),
        DgsExactOptionalProperty("iHyster", "i", "Stored TypTr2 field iHyster", py_name="iHyster", optional=True),
        DgsExactOptionalProperty("itrtype", "i", "Stored TypTr2 field itrtype", py_name="itrtype", optional=True),
        DgsExactOptionalProperty("tapchtype", "i", "Stored TypTr2 field tapchtype", py_name="tapchtype", optional=True),
        DgsExactOptionalProperty("oltc", "i", "Stored TypTr2 field oltc", py_name="oltc", optional=True),
        DgsExactOptionalProperty("oltc2", "i", "Stored TypTr2 field oltc2", py_name="oltc2", optional=True),
        DgsExactOptionalProperty("itapzdep", "i", "Stored TypTr2 field itapzdep", py_name="itapzdep", optional=True),
        DgsExactOptionalProperty("appr_status", "i", "Stored TypTr2 field appr_status", py_name="appr_status", optional=True),
        DgsExactOptionalProperty("itrldf", "i", "Stored TypTr2 field itrldf", py_name="itrldf", optional=True),
        DgsExactOptionalProperty("iIntPola", "i", "Stored TypTr2 field iIntPola", py_name="iIntPola", optional=True),
        DgsExactOptionalProperty("itratioadpt", "i", "Stored TypTr2 field itratioadpt", py_name="itratioadpt", optional=True),
        DgsExactOptionalProperty("dphitap", "r", "Stored TypTr2 field dphitap", py_name="dphitap", optional=True),
        DgsExactOptionalProperty("dutap2", "r", "Stored TypTr2 field dutap2", py_name="dutap2", optional=True),
        DgsExactOptionalProperty("phitr2", "r", "Stored TypTr2 field phitr2", py_name="phitr2", optional=True),
        DgsExactOptionalProperty("dphitap2", "r", "Stored TypTr2 field dphitap2", py_name="dphitap2", optional=True),
        DgsExactOptionalProperty("uk0_hlo", "r", "Stored TypTr2 field uk0_hlo", py_name="uk0_hlo", optional=True),
        DgsExactOptionalProperty("ur0_hlo", "r", "Stored TypTr2 field ur0_hlo", py_name="ur0_hlo", optional=True),
        DgsExactOptionalProperty("uk0_lho", "r", "Stored TypTr2 field uk0_lho", py_name="uk0_lho", optional=True),
        DgsExactOptionalProperty("ur0_lho", "r", "Stored TypTr2 field ur0_lho", py_name="ur0_lho", optional=True),
        DgsExactOptionalProperty("uk0_hls", "r", "Stored TypTr2 field uk0_hls", py_name="uk0_hls", optional=True),
        DgsExactOptionalProperty("ur0_hls", "r", "Stored TypTr2 field ur0_hls", py_name="ur0_hls", optional=True),
        DgsExactOptionalProperty("itrdl", "r", "Stored TypTr2 field itrdl", py_name="itrdl", optional=True),
        DgsExactOptionalProperty("itrdr", "r", "Stored TypTr2 field itrdr", py_name="itrdr", optional=True),
        DgsExactOptionalProperty("cknee", "r", "Stored TypTr2 field cknee", py_name="cknee", optional=True),
        DgsExactOptionalProperty("psi0", "r", "Stored TypTr2 field psi0", py_name="psi0", optional=True),
        DgsExactOptionalProperty("xmlin", "r", "Stored TypTr2 field xmlin", py_name="xmlin", optional=True),
        DgsExactOptionalProperty("xmair", "r", "Stored TypTr2 field xmair", py_name="xmair", optional=True),
        DgsExactOptionalProperty("smoothfac", "r", "Stored TypTr2 field smoothfac", py_name="smoothfac", optional=True),
        DgsExactOptionalProperty("Lwidth", "r", "Stored TypTr2 field Lwidth", py_name="Lwidth", optional=True),
        DgsExactOptionalProperty("zx0hl_h", "r", "Stored TypTr2 field zx0hl_h", py_name="zx0hl_h", optional=True),
        DgsExactOptionalProperty("itrdl0", "r", "Stored TypTr2 field itrdl0", py_name="itrdl0", optional=True),
        DgsExactOptionalProperty("itrdr0", "r", "Stored TypTr2 field itrdr0", py_name="itrdr0", optional=True),
        DgsExactOptionalProperty("rtox0_n", "r", "Stored TypTr2 field rtox0_n", py_name="rtox0_n", optional=True),
        DgsExactOptionalProperty("pict1", "r", "Stored TypTr2 field pict1", py_name="pict1", optional=True),
        DgsExactOptionalProperty("pitt1", "r", "Stored TypTr2 field pitt1", py_name="pitt1", optional=True),
        DgsExactOptionalProperty("pict2", "r", "Stored TypTr2 field pict2", py_name="pict2", optional=True),
        DgsExactOptionalProperty("pitt2", "r", "Stored TypTr2 field pitt2", py_name="pitt2", optional=True),
        DgsExactOptionalProperty("twct2", "r", "Stored TypTr2 field twct2", py_name="twct2", optional=True),
        DgsExactOptionalProperty("twtt2", "r", "Stored TypTr2 field twtt2", py_name="twtt2", optional=True),
        DgsExactOptionalProperty("strnfc", "r", "Stored TypTr2 field strnfc", py_name="strnfc", optional=True),
        DgsExactOptionalProperty("uktmn", "r", "Stored TypTr2 field uktmn", py_name="uktmn", optional=True),
        DgsExactOptionalProperty("pcutmn", "r", "Stored TypTr2 field pcutmn", py_name="pcutmn", optional=True),
        DgsExactOptionalProperty("uktmx", "r", "Stored TypTr2 field uktmx", py_name="uktmx", optional=True),
        DgsExactOptionalProperty("pcutmx", "r", "Stored TypTr2 field pcutmx", py_name="pcutmx", optional=True),
        DgsExactOptionalProperty("uk0tmn", "r", "Stored TypTr2 field uk0tmn", py_name="uk0tmn", optional=True),
        DgsExactOptionalProperty("uk0rtmn", "r", "Stored TypTr2 field uk0rtmn", py_name="uk0rtmn", optional=True),
        DgsExactOptionalProperty("uk0tmx", "r", "Stored TypTr2 field uk0tmx", py_name="uk0tmx", optional=True),
        DgsExactOptionalProperty("uk0rtmx", "r", "Stored TypTr2 field uk0rtmx", py_name="uk0rtmx", optional=True),
        DgsExactOptionalProperty("smoothf", "r", "Stored TypTr2 field smoothf", py_name="smoothf", optional=True),
        DgsExactOptionalProperty("eddypc", "r", "Stored TypTr2 field eddypc", py_name="eddypc", optional=True),
        DgsExactOptionalProperty("gnrl_modif", "i", "Stored TypTr2 field gnrl_modif", py_name="gnrl_modif", optional=True),
        DgsExactOptionalProperty("appr_modif", "i", "Stored TypTr2 field appr_modif", py_name="appr_modif", optional=True),
        DgsProperty("doc_id", "p", "Stored TypTr2 reference doc_id", py_name="doc_id", optional=True),
        DgsProperty("pStoch", "p", "Stored TypTr2 reference pStoch", py_name="pStoch", optional=True),
        DgsProperty("fcharl1", "p", "Stored TypTr2 reference fcharl1", py_name="fcharl1", optional=True),
        DgsProperty("fcharr1", "p", "Stored TypTr2 reference fcharr1", py_name="fcharr1", optional=True),
        DgsProperty("fcharl0", "p", "Stored TypTr2 reference fcharl0", py_name="fcharl0", optional=True),
        DgsProperty("fcharr0", "p", "Stored TypTr2 reference fcharr0", py_name="fcharr0", optional=True),
        DgsProperty("fcharbm", "p", "Stored TypTr2 reference fcharbm", py_name="fcharbm", optional=True),
        DgsProperty("fchargm", "p", "Stored TypTr2 reference fchargm", py_name="fchargm", optional=True),
        DgsProperty("root_id", "p", "Stored TypTr2 reference root_id", py_name="root_id", optional=True),
        DgsExactOptionalProperty("typemetadata_version", "a:2048", "Stored TypTr2 typemetadata_version", py_name="typemetadata_version", optional=True),
        DgsExactOptionalProperty("typemetadata_key", "a:2048", "Stored TypTr2 typemetadata_key", py_name="typemetadata_key", optional=True),
        DgsExactOptionalProperty("typemetadata_changeLog", "a:2048", "Stored TypTr2 typemetadata_changeLog", py_name="typemetadata_changeLog", optional=True),
        DgsExactOptionalProperty("desc", "a:2048", "Stored TypTr2 desc", py_name="desc", optional=True),
    ]

    def __init__(self) -> None:
        self.ID: str = ""
        self.loc_name: str = ""
        self.fold_id: str = ""
        self.strn: float = 0.0
        self.frnom: float = 0.0
        self.utrn_h: float = 0.0
        self.utrn_l: float = 0.0
        self.uktr: float = 0.0
        self.pcutr: float = 0.0
        self.uk0tr: float = 0.0
        self.ur0tr: float = 0.0
        self.tr2cn_h: str = "D"  # Y,YN,Z,ZN,D.
        self.tr2cn_l: str = "Y"
        self.nt2ag: float = 0.0
        self.curmg: float = 0.0
        self.pfe: float = 0.0
        self.zx0hl_n: float = 0.0
        self.tap_side: int = 0
        self.dutap: float = 0.0
        self.phitr: float = 0.0
        self.nntap0: int = 0
        self.ntpmn: int = 0
        self.ntpmx: int = 0
        self.manuf: str = ""
        self.chr_name: str = ""
        self.for_name: str = ""
        self.nt2ph: int = 3  # 3-phase
        self.itapch: int = 0
        self.itapzdep: int = 0
        self.uktmn: float = 0.0
        self.uktmx: float = 0.0
        self.pcutmn: float = 0.0
        self.pcutmx: float = 0.0
        self.dat_src: str | None = None
        self.gnrl_modby: str | None = None
        self.fdtr2r: str | None = None
        self.ansiclass: str | None = None
        self.appr_modby: str | None = None
        self.iSchemeStatus: int | None = None
        self.itapch2: int | None = None
        self.ntpmx2: int | None = None
        self.ntpmn2: int | None = None
        self.nntap02: int | None = None
        self.tap_side2: int | None = None
        self.tapchtype2: int | None = None
        self.iTapLoading: int | None = None
        self.iIntDelta: int | None = None
        self.itrmt: int | None = None
        self.it0mt: int | None = None
        self.iFinalSlope: int | None = None
        self.ksat: int | None = None
        self.iLimb: int | None = None
        self.iInterPol: int | None = None
        self.iFit: int | None = None
        self.iHyster: int | None = None
        self.itrtype: int | None = None
        self.tapchtype: int | None = None
        self.oltc: int | None = None
        self.oltc2: int | None = None
        self.appr_status: int | None = None
        self.itrldf: int | None = None
        self.iIntPola: int | None = None
        self.itratioadpt: int | None = None
        self.dphitap: float | None = None
        self.dutap2: float | None = None
        self.phitr2: float | None = None
        self.dphitap2: float | None = None
        self.uk0_hlo: float | None = None
        self.ur0_hlo: float | None = None
        self.uk0_lho: float | None = None
        self.ur0_lho: float | None = None
        self.uk0_hls: float | None = None
        self.ur0_hls: float | None = None
        self.itrdl: float | None = None
        self.itrdr: float | None = None
        self.cknee: float | None = None
        self.psi0: float | None = None
        self.xmlin: float | None = None
        self.xmair: float | None = None
        self.smoothfac: float | None = None
        self.Lwidth: float | None = None
        self.zx0hl_h: float | None = None
        self.itrdl0: float | None = None
        self.itrdr0: float | None = None
        self.rtox0_n: float | None = None
        self.pict1: float | None = None
        self.pitt1: float | None = None
        self.pict2: float | None = None
        self.pitt2: float | None = None
        self.twct2: float | None = None
        self.twtt2: float | None = None
        self.strnfc: float | None = None
        self.uk0tmn: float | None = None
        self.uk0rtmn: float | None = None
        self.uk0tmx: float | None = None
        self.uk0rtmx: float | None = None
        self.smoothf: float | None = None
        self.eddypc: float | None = None
        self.gnrl_modif: int | None = None
        self.appr_modif: int | None = None
        self.doc_id: str | None = None
        self.pStoch: str | None = None
        self.fcharl1: str | None = None
        self.fcharr1: str | None = None
        self.fcharl0: str | None = None
        self.fcharr0: str | None = None
        self.fcharbm: str | None = None
        self.fchargm: str | None = None
        self.root_id: str | None = None
        self.typemetadata_version: str | None = None
        self.typemetadata_key: str | None = None
        self.typemetadata_changeLog: str | None = None
        self.desc: str | None = None
        self.pfd_vectors: dict[str, list[float]] = dict()

    @classmethod
    def parse_line(cls, line: str, header_map: dict[str, int]) -> "TypTr2":
        """Read the type, plus its tap-dependent impedance, which is read only and not written back to DGS.

        :param line: Raw DGS line.
        :param header_map: Column index by header name.
        :return: Parsed transformer type.
        """
        obj: TypTr2 = super().parse_line(line, header_map)
        parts: List[str] = split_dgs_line(line)
        integer: DgsProperty = DgsProperty('itapzdep', 'i', 'Tap dependent impedance', py_name='itapzdep')
        real: DgsProperty = DgsProperty('uktmn', 'r', 'Tap dependent uk or copper losses', py_name='uktmn')
        obj.itapzdep = int(integer.parse(dgs_get(parts, header_map, 'itapzdep')))
        obj.uktmn = float(real.parse(dgs_get(parts, header_map, 'uktmn')))
        obj.uktmx = float(real.parse(dgs_get(parts, header_map, 'uktmx')))
        obj.pcutmn = float(real.parse(dgs_get(parts, header_map, 'pcutmn')))
        obj.pcutmx = float(real.parse(dgs_get(parts, header_map, 'pcutmx')))
        for name in obj.pfd_vector_names:
            if f"{name}:SIZEROW" in header_map:
                obj.pfd_vectors[name] = parse_dgs_bounded_float_vector(parts, header_map, name, len(header_map))
            else:
                pass
        return obj

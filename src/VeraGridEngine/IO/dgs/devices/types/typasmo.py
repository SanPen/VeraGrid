# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsexactoptionalproperty import DgsExactOptionalProperty
from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty



from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement
from VeraGridEngine.IO.dgs.devices._parsing import parse_dgs_bounded_float_vector, split_dgs_line



class TypAsmo(DGSElement):
    pfd_vector_names = ("tab_w", "tab_Tpu", "tab_Ipu", "tab_pf", "tab_eff", "satV", "satIm")
    __slots__ = (
        "ID",
        "loc_name",
        "fold_id",
        "pfd_vectors",
        "raw_pfd_payload",
        "desc",
        "typemetadata_version",
        "typemetadata_key",
        "typemetadata_changeLog",
        "i_mode",
        "aiazn",
        "amazn",
        "amkzn",
        "anend",
        "cosn",
        "effic",
        "frequ",
        "i_cage",
        "nppol",
        "pgn",
        "ugn",
        "xmrtr",
        "xstr",
        "sgn",
        "nslty",
        "rstr",
        "xm",
        "rrtrA",
        "xrtrA",
        "J",
        "i_sat",
        "nphase",
        "i_cdisp",
        "i_trans",
        "chr_name",
        "for_name",
        "dat_src",
        "gnrl_modby",
        "manuf",
        "appr_modby",
        "iSchemeStatus",
        "i_1pModel",
        "istt",
        "n_cdisp",
        "i_optpn",
        "iansitp",
        "appr_status",
        "i_freqVar",
        "puSI",
        "tag",
        "rtox",
        "rrtrB",
        "xrtrB",
        "rstr_aux",
        "xstr_aux",
        "a",
        "rs",
        "cs",
        "rr",
        "cr",
        "aslkp",
        "asstl",
        "amstl",
        "coazn",
        "slp",
        "mslp",
        "islp",
        "iinrush",
        "Tinrush",
        "Tcold",
        "Thot",
        "rrsn",
        "xrsn",
        "rrs1",
        "xrs1",
        "rrtrA0",
        "xrtrA0",
        "r0",
        "x0",
        "r1",
        "x1",
        "xtorshc",
        "xdssshc",
        "rstrshc",
        "rzero",
        "xzero",
        "ishcmax",
        "Ibase",
        "Tbase",
        "sg10",
        "sg12",
        "satSmoothFac",
        "rtoxshc",
        "aiaznshc",
        "gnrl_modif",
        "appr_modif",
        "root_id",
        "fcharrstr",
        "fcharlss",
        "doc_id",
    )
    element_type = 'TypAsmo'
    properties_list = [
        DgsProperty('ID', 'a:40', 'Unique identifier for DGS file', py_name='ID'),
        DgsExactOptionalProperty("desc", "a:2048", "Stored description", py_name="desc", optional=True),
        DgsExactOptionalProperty("typemetadata_version", "a:2048", "Stored metadata version", py_name="typemetadata_version", optional=True),
        DgsExactOptionalProperty("typemetadata_key", "a:2048", "Stored metadata key", py_name="typemetadata_key", optional=True),
        DgsExactOptionalProperty("typemetadata_changeLog", "a:2048", "Stored metadata change log", py_name="typemetadata_changeLog", optional=True),
        DgsProperty('loc_name', 'a', 'Name', py_name='loc_name'),
        DgsProperty('fold_id', 'p', 'In Folder', py_name='fold_id'),
        DgsProperty('i_mode', 'i', 'Machine Model Type Code', py_name='i_mode'),
        DgsProperty('aiazn', 'r', 'Starting Current Ratio Ia / In', py_name='aiazn'),
        DgsProperty('amazn', 'r', 'Breakdown Torque Ratio Mk / Mn', py_name='amazn'),
        DgsProperty('amkzn', 'r', 'Locked-Rotor Torque Ratio Ma / Mn', py_name='amkzn'),
        DgsProperty('anend', 'r', 'Nominal Speed in rpm', py_name='anend'),
        DgsProperty('cosn', 'r', 'Rated Power Factor', py_name='cosn'),
        DgsProperty('effic', 'r', 'Efficiency in p.u.', py_name='effic'),
        DgsProperty('frequ', 'r', 'Rated Frequency in Hz', py_name='frequ'),
        DgsProperty('i_cage', 'i', 'Native rotor representation code', py_name='i_cage'),
        DgsProperty('nppol', 'i', 'Number of Pole Pairs', py_name='nppol'),
        DgsProperty('pgn', 'r', 'Rated Mechanical Power in kW', py_name='pgn'),
        DgsProperty('sgn', 'r', 'Rated Apparent Power in kVA', py_name='sgn'),
        DgsProperty('nslty', 'i', 'Neutral Grounding Type Code', py_name='nslty'),
        DgsProperty('rstr', 'r', 'Stator Resistance in p.u.', py_name='rstr'),
        DgsProperty('xm', 'r', 'Magnetizing Reactance in p.u.', py_name='xm'),
        DgsProperty('ugn', 'r', 'Rated Voltage in kV', py_name='ugn'),
        DgsProperty('xmrtr', 'r', 'Rotor Mutual Reactance in p.u.', py_name='xmrtr'),
        DgsProperty('xstr', 'r', 'Stator Reactance in p.u.', py_name='xstr'),
        DgsProperty('rrtrA', 'r', 'Rotor resistance in p.u.', py_name='rrtrA'),
        DgsProperty('xrtrA', 'r', 'Rotor reactance in p.u.', py_name='xrtrA'),
        DgsProperty('J', 'r', 'Machine inertia in kgm2', py_name='J', optional=True),
        DgsProperty('i_sat', 'i', 'Main flux saturation selector', py_name='i_sat', optional=True),
        DgsProperty('nphase', 'i', 'Number of phases', py_name='nphase', optional=True),
        DgsProperty('i_cdisp', 'i', 'Native induction model selector', py_name='i_cdisp', optional=True),
        DgsProperty('i_trans', 'i', 'Native induction model selector', py_name='i_trans', optional=True),
        DgsExactOptionalProperty("chr_name", "a:40", "Stored TypAsmo field chr_name", py_name="chr_name", optional=True),
        DgsExactOptionalProperty("for_name", "a:100", "Stored TypAsmo field for_name", py_name="for_name", optional=True),
        DgsExactOptionalProperty("dat_src", "a:6", "Stored TypAsmo field dat_src", py_name="dat_src", optional=True),
        DgsExactOptionalProperty("gnrl_modby", "a:80", "Stored TypAsmo field gnrl_modby", py_name="gnrl_modby", optional=True),
        DgsExactOptionalProperty("manuf", "a:40", "Stored TypAsmo field manuf", py_name="manuf", optional=True),
        DgsExactOptionalProperty("appr_modby", "a:80", "Stored TypAsmo field appr_modby", py_name="appr_modby", optional=True),
        DgsExactOptionalProperty("iSchemeStatus", "i", "Stored TypAsmo field iSchemeStatus", py_name="iSchemeStatus", optional=True),
        DgsExactOptionalProperty("i_1pModel", "i", "Stored TypAsmo field i_1pModel", py_name="i_1pModel", optional=True),
        DgsExactOptionalProperty("istt", "i", "Stored TypAsmo field istt", py_name="istt", optional=True),
        DgsExactOptionalProperty("n_cdisp", "i", "Stored TypAsmo field n_cdisp", py_name="n_cdisp", optional=True),
        DgsExactOptionalProperty("i_optpn", "i", "Stored TypAsmo field i_optpn", py_name="i_optpn", optional=True),
        DgsExactOptionalProperty("iansitp", "i", "Stored TypAsmo field iansitp", py_name="iansitp", optional=True),
        DgsExactOptionalProperty("appr_status", "i", "Stored TypAsmo field appr_status", py_name="appr_status", optional=True),
        DgsExactOptionalProperty("i_freqVar", "i", "Stored TypAsmo field i_freqVar", py_name="i_freqVar", optional=True),
        DgsExactOptionalProperty("puSI", "i", "Stored TypAsmo field puSI", py_name="puSI", optional=True),
        DgsExactOptionalProperty("tag", "r", "Stored TypAsmo field tag", py_name="tag", optional=True),
        DgsExactOptionalProperty("rtox", "r", "Stored TypAsmo field rtox", py_name="rtox", optional=True),
        DgsExactOptionalProperty("rrtrB", "r", "Stored TypAsmo field rrtrB", py_name="rrtrB", optional=True),
        DgsExactOptionalProperty("xrtrB", "r", "Stored TypAsmo field xrtrB", py_name="xrtrB", optional=True),
        DgsExactOptionalProperty("rstr_aux", "r", "Stored TypAsmo field rstr_aux", py_name="rstr_aux", optional=True),
        DgsExactOptionalProperty("xstr_aux", "r", "Stored TypAsmo field xstr_aux", py_name="xstr_aux", optional=True),
        DgsExactOptionalProperty("a", "r", "Stored TypAsmo field a", py_name="a", optional=True),
        DgsExactOptionalProperty("rs", "r", "Stored TypAsmo field rs", py_name="rs", optional=True),
        DgsExactOptionalProperty("cs", "r", "Stored TypAsmo field cs", py_name="cs", optional=True),
        DgsExactOptionalProperty("rr", "r", "Stored TypAsmo field rr", py_name="rr", optional=True),
        DgsExactOptionalProperty("cr", "r", "Stored TypAsmo field cr", py_name="cr", optional=True),
        DgsExactOptionalProperty("aslkp", "r", "Stored TypAsmo field aslkp", py_name="aslkp", optional=True),
        DgsExactOptionalProperty("asstl", "r", "Stored TypAsmo field asstl", py_name="asstl", optional=True),
        DgsExactOptionalProperty("amstl", "r", "Stored TypAsmo field amstl", py_name="amstl", optional=True),
        DgsExactOptionalProperty("coazn", "r", "Stored TypAsmo field coazn", py_name="coazn", optional=True),
        DgsExactOptionalProperty("slp", "r", "Stored TypAsmo field slp", py_name="slp", optional=True),
        DgsExactOptionalProperty("mslp", "r", "Stored TypAsmo field mslp", py_name="mslp", optional=True),
        DgsExactOptionalProperty("islp", "r", "Stored TypAsmo field islp", py_name="islp", optional=True),
        DgsExactOptionalProperty("iinrush", "r", "Stored TypAsmo field iinrush", py_name="iinrush", optional=True),
        DgsExactOptionalProperty("Tinrush", "r", "Stored TypAsmo field Tinrush", py_name="Tinrush", optional=True),
        DgsExactOptionalProperty("Tcold", "r", "Stored TypAsmo field Tcold", py_name="Tcold", optional=True),
        DgsExactOptionalProperty("Thot", "r", "Stored TypAsmo field Thot", py_name="Thot", optional=True),
        DgsExactOptionalProperty("rrsn", "r", "Stored TypAsmo field rrsn", py_name="rrsn", optional=True),
        DgsExactOptionalProperty("xrsn", "r", "Stored TypAsmo field xrsn", py_name="xrsn", optional=True),
        DgsExactOptionalProperty("rrs1", "r", "Stored TypAsmo field rrs1", py_name="rrs1", optional=True),
        DgsExactOptionalProperty("xrs1", "r", "Stored TypAsmo field xrs1", py_name="xrs1", optional=True),
        DgsExactOptionalProperty("rrtrA0", "r", "Stored TypAsmo field rrtrA0", py_name="rrtrA0", optional=True),
        DgsExactOptionalProperty("xrtrA0", "r", "Stored TypAsmo field xrtrA0", py_name="xrtrA0", optional=True),
        DgsExactOptionalProperty("r0", "r", "Stored TypAsmo field r0", py_name="r0", optional=True),
        DgsExactOptionalProperty("x0", "r", "Stored TypAsmo field x0", py_name="x0", optional=True),
        DgsExactOptionalProperty("r1", "r", "Stored TypAsmo field r1", py_name="r1", optional=True),
        DgsExactOptionalProperty("x1", "r", "Stored TypAsmo field x1", py_name="x1", optional=True),
        DgsExactOptionalProperty("xtorshc", "r", "Stored TypAsmo field xtorshc", py_name="xtorshc", optional=True),
        DgsExactOptionalProperty("xdssshc", "r", "Stored TypAsmo field xdssshc", py_name="xdssshc", optional=True),
        DgsExactOptionalProperty("rstrshc", "r", "Stored TypAsmo field rstrshc", py_name="rstrshc", optional=True),
        DgsExactOptionalProperty("rzero", "r", "Stored TypAsmo field rzero", py_name="rzero", optional=True),
        DgsExactOptionalProperty("xzero", "r", "Stored TypAsmo field xzero", py_name="xzero", optional=True),
        DgsExactOptionalProperty("ishcmax", "r", "Stored TypAsmo field ishcmax", py_name="ishcmax", optional=True),
        DgsExactOptionalProperty("Ibase", "r", "Stored TypAsmo field Ibase", py_name="Ibase", optional=True),
        DgsExactOptionalProperty("Tbase", "r", "Stored TypAsmo field Tbase", py_name="Tbase", optional=True),
        DgsExactOptionalProperty("sg10", "r", "Stored TypAsmo field sg10", py_name="sg10", optional=True),
        DgsExactOptionalProperty("sg12", "r", "Stored TypAsmo field sg12", py_name="sg12", optional=True),
        DgsExactOptionalProperty("satSmoothFac", "r", "Stored TypAsmo field satSmoothFac", py_name="satSmoothFac", optional=True),
        DgsExactOptionalProperty("rtoxshc", "r", "Stored TypAsmo field rtoxshc", py_name="rtoxshc", optional=True),
        DgsExactOptionalProperty("aiaznshc", "r", "Stored TypAsmo field aiaznshc", py_name="aiaznshc", optional=True),
        DgsExactOptionalProperty("gnrl_modif", "i", "Stored TypAsmo field gnrl_modif", py_name="gnrl_modif", optional=True),
        DgsExactOptionalProperty("appr_modif", "i", "Stored TypAsmo field appr_modif", py_name="appr_modif", optional=True),
        DgsProperty("root_id", "p", "Stored TypAsmo reference root_id", py_name="root_id", optional=True),
        DgsProperty("fcharrstr", "p", "Stored TypAsmo reference fcharrstr", py_name="fcharrstr", optional=True),
        DgsProperty("fcharlss", "p", "Stored TypAsmo reference fcharlss", py_name="fcharlss", optional=True),
        DgsProperty("doc_id", "p", "Stored TypAsmo reference doc_id", py_name="doc_id", optional=True),
    ]

    def __init__(self) -> None:
        self.ID: str = ""
        self.loc_name: str = ""
        self.fold_id: str = ""
        self.i_mode: int = 0
        self.aiazn: float = 0.0
        self.amazn: float = 0.0
        self.amkzn: float = 0.0
        self.anend: float = 0.0
        self.cosn: float = 0.0
        self.effic: float = 0.0
        self.frequ: float = 0.0
        self.i_cage: int = 0
        self.nppol: int = 0
        self.pgn: float = 0.0
        self.ugn: float = 0.0
        self.xmrtr: float = 0.0
        self.xstr: float = 0.0
        self.sgn: float = 0.0
        self.nslty: int = 0
        self.rstr: float = 0.0
        self.xm: float = 0.0
        self.rrtrA: float = 0.0
        self.xrtrA: float = 0.0
        self.J: float | None = None
        self.i_sat: int | None = None
        self.nphase: int | None = None
        self.i_cdisp: int | None = None
        self.i_trans: int | None = None
        self.chr_name: str | None = None
        self.for_name: str | None = None
        self.dat_src: str | None = None
        self.gnrl_modby: str | None = None
        self.manuf: str | None = None
        self.appr_modby: str | None = None
        self.iSchemeStatus: int | None = None
        self.i_1pModel: int | None = None
        self.istt: int | None = None
        self.n_cdisp: int | None = None
        self.i_optpn: int | None = None
        self.iansitp: int | None = None
        self.appr_status: int | None = None
        self.i_freqVar: int | None = None
        self.puSI: int | None = None
        self.tag: float | None = None
        self.rtox: float | None = None
        self.rrtrB: float | None = None
        self.xrtrB: float | None = None
        self.rstr_aux: float | None = None
        self.xstr_aux: float | None = None
        self.a: float | None = None
        self.rs: float | None = None
        self.cs: float | None = None
        self.rr: float | None = None
        self.cr: float | None = None
        self.aslkp: float | None = None
        self.asstl: float | None = None
        self.amstl: float | None = None
        self.coazn: float | None = None
        self.slp: float | None = None
        self.mslp: float | None = None
        self.islp: float | None = None
        self.iinrush: float | None = None
        self.Tinrush: float | None = None
        self.Tcold: float | None = None
        self.Thot: float | None = None
        self.rrsn: float | None = None
        self.xrsn: float | None = None
        self.rrs1: float | None = None
        self.xrs1: float | None = None
        self.rrtrA0: float | None = None
        self.xrtrA0: float | None = None
        self.r0: float | None = None
        self.x0: float | None = None
        self.r1: float | None = None
        self.x1: float | None = None
        self.xtorshc: float | None = None
        self.xdssshc: float | None = None
        self.rstrshc: float | None = None
        self.rzero: float | None = None
        self.xzero: float | None = None
        self.ishcmax: float | None = None
        self.Ibase: float | None = None
        self.Tbase: float | None = None
        self.sg10: float | None = None
        self.sg12: float | None = None
        self.satSmoothFac: float | None = None
        self.rtoxshc: float | None = None
        self.aiaznshc: float | None = None
        self.gnrl_modif: int | None = None
        self.appr_modif: int | None = None
        self.root_id: str | None = None
        self.fcharrstr: str | None = None
        self.fcharlss: str | None = None
        self.doc_id: str | None = None
        self.pfd_vectors: dict[str, list[float | None]] = dict()
        self.raw_pfd_payload: bytes | None = None
        self.desc: str | None = None
        self.typemetadata_version: str | None = None
        self.typemetadata_key: str | None = None
        self.typemetadata_changeLog: str | None = None

    @classmethod
    def parse_line(cls, line: str, header_map: dict[str, int]) -> "TypAsmo":
        """Read the induction motor type and its characteristic vectors.

        :param line: DGS data row.
        :param header_map: Column positions.
        :return: Parsed motor type.
        """
        obj: TypAsmo = super().parse_line(line, header_map)
        parts: list[str] = split_dgs_line(line)
        for name in obj.pfd_vector_names:
            if f"{name}:SIZEROW" in header_map:
                obj.pfd_vectors[name] = parse_dgs_bounded_float_vector(parts, header_map, name, len(header_map))
            else:
                pass
        return obj

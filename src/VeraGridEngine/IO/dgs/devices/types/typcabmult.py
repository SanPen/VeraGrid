# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty

from typing import Any, Dict, List


from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement
from VeraGridEngine.IO.dgs.devices._parsing import parse_dgs_float_vector, parse_dgs_real_matrix, parse_dgs_string_vector, split_dgs_line



class TypCabmult(DGSElement):
    """PowerFactory multicore cable type and its stored construction data."""

    __slots__ = (
        "ID",
        "fold_id",
        "loc_name",
        "chr_name",
        "for_name",
        "dat_src",
        "gnrl_modby",
        "typCon",
        "iopt_cores",
        "manuf",
        "appr_modby",
        "iSchemeStatus",
        "iopt_neutral",
        "iopt_type",
        "nphase",
        "has_ins2",
        "has_ins3",
        "has_arm",
        "has_sht",
        "has_shtcor",
        "has_scco",
        "has_scio",
        "adv_scco",
        "adv_scio",
        "has_ins2_c",
        "has_ins3_c",
        "has_arm_c",
        "has_sht_c",
        "has_scco_c",
        "has_scio_c",
        "appr_status",
        "iopt_armtyp",
        "fr_pipetype",
        "iopt_treated",
        "iopt_filler",
        "iopt_belted",
        "iopt_screen",
        "frmintercl",
        "frmOilDct",
        "cndRhoUsr",
        "numaw",
        "numat",
        "frmShtCorrug",
        "numew",
        "insRhoUsr",
        "frmArmourTyp",
        "iShtScreen",
        "frmScreenTyp",
        "diaTube",
        "diam_mltc",
        "shtd_eff",
        "diaCon",
        "thSht",
        "thArm",
        "thSht_c",
        "thArm_c",
        "uline",
        "Ithr",
        "rad_pipe",
        "th_pipe",
        "my_pipe",
        "epsr_fil",
        "rho_pipe",
        "th_ins",
        "epsr_ins",
        "pipeThermRes",
        "tmax",
        "tmax_screen",
        "rtemp",
        "eps_emiss",
        "vgauge",
        "tcrit",
        "thk_belt",
        "tshc",
        "ks",
        "kp",
        "As",
        "layf",
        "thkOilDct",
        "llaycc",
        "cndOutRho",
        "diaaw",
        "thkaw",
        "thkat",
        "wdthat",
        "gapat",
        "llayaw",
        "llayat",
        "betaArm",
        "gammaArm",
        "wvHt",
        "wvLt",
        "diaew",
        "thkew",
        "llayew",
        "insOutRho",
        "gnrl_modif",
        "appr_modif",
        "root_id",
        "FreqChar",
        "doc_id",
        "raw_pfd_payload",
        "thIns",
        "rho",
        "my",
        "rho_c",
        "my_c",
        "epsr",
        "tand",
        "thIns_c",
        "epsr_c",
        "tand_c",
        "rhoT",
        "rhoT_c",
        "Cf",
        "ralpha",
        "Cf_c",
        "ralpha_c",
        "rhoSc",
        "mySc",
        "epsrSc",
        "thSc",
        "rhoSc_c",
        "mySc_c",
        "epsrSc_c",
        "thSc_c",
        "materialCond",
        "materialCond_c",
        "materialIns",
        "materialIns_c",
        "Polar_c",
        "typemetadata_version",
        "typemetadata_key",
        "typemetadata_changeLog",
        "desc",
    )
    element_type = "TypCabmult"
    vector_names: tuple[str, ...] = (
        'thIns',
        'rho',
        'my',
        'rho_c',
        'my_c',
        'epsr',
        'tand',
        'thIns_c',
        'epsr_c',
        'tand_c',
        'rhoT',
        'rhoT_c',
        'Cf',
        'ralpha',
        'Cf_c',
        'ralpha_c',
        'rhoSc',
        'mySc',
        'epsrSc',
        'thSc',
        'rhoSc_c',
        'mySc_c',
        'epsrSc_c',
        'thSc_c',
        'materialCond',
        'materialCond_c',
        'materialIns',
        'materialIns_c',
    )
    matrix_names: tuple[str, ...] = ('Polar_c',)
    text_names: tuple[str, ...] = ('typemetadata_version', 'typemetadata_key', 'typemetadata_changeLog', 'desc')
    properties_list = [
        DgsProperty("ID", "a:40", "Object identifier", py_name="ID"),
        DgsProperty("fold_id", "p", "Parent", py_name="fold_id"),
        DgsProperty("loc_name", "a:80", "PowerFactory field loc_name", py_name="loc_name"),
        DgsProperty("chr_name", "a:40", "PowerFactory field chr_name", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "PowerFactory field for_name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "PowerFactory field dat_src", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "PowerFactory field gnrl_modby", py_name="gnrl_modby"),
        DgsProperty("typCon", "a:8", "PowerFactory field typCon", py_name="typCon"),
        DgsProperty("iopt_cores", "a:8", "PowerFactory field iopt_cores", py_name="iopt_cores"),
        DgsProperty("manuf", "a:40", "PowerFactory field manuf", py_name="manuf"),
        DgsProperty("appr_modby", "a:80", "PowerFactory field appr_modby", py_name="appr_modby"),
        DgsProperty("iSchemeStatus", "i", "PowerFactory field iSchemeStatus", py_name="iSchemeStatus"),
        DgsProperty("iopt_neutral", "i", "PowerFactory field iopt_neutral", py_name="iopt_neutral"),
        DgsProperty("iopt_type", "i", "PowerFactory field iopt_type", py_name="iopt_type"),
        DgsProperty("nphase", "i", "PowerFactory field nphase", py_name="nphase"),
        DgsProperty("has_ins2", "i", "PowerFactory field has_ins2", py_name="has_ins2"),
        DgsProperty("has_ins3", "i", "PowerFactory field has_ins3", py_name="has_ins3"),
        DgsProperty("has_arm", "i", "PowerFactory field has_arm", py_name="has_arm"),
        DgsProperty("has_sht", "i", "PowerFactory field has_sht", py_name="has_sht"),
        DgsProperty("has_shtcor", "i", "PowerFactory field has_shtcor", py_name="has_shtcor"),
        DgsProperty("has_scco", "i", "PowerFactory field has_scco", py_name="has_scco"),
        DgsProperty("has_scio", "i", "PowerFactory field has_scio", py_name="has_scio"),
        DgsProperty("adv_scco", "i", "PowerFactory field adv_scco", py_name="adv_scco"),
        DgsProperty("adv_scio", "i", "PowerFactory field adv_scio", py_name="adv_scio"),
        DgsProperty("has_ins2_c", "i", "PowerFactory field has_ins2_c", py_name="has_ins2_c"),
        DgsProperty("has_ins3_c", "i", "PowerFactory field has_ins3_c", py_name="has_ins3_c"),
        DgsProperty("has_arm_c", "i", "PowerFactory field has_arm_c", py_name="has_arm_c"),
        DgsProperty("has_sht_c", "i", "PowerFactory field has_sht_c", py_name="has_sht_c"),
        DgsProperty("has_scco_c", "i", "PowerFactory field has_scco_c", py_name="has_scco_c"),
        DgsProperty("has_scio_c", "i", "PowerFactory field has_scio_c", py_name="has_scio_c"),
        DgsProperty("appr_status", "i", "PowerFactory field appr_status", py_name="appr_status"),
        DgsProperty("iopt_armtyp", "i", "PowerFactory field iopt_armtyp", py_name="iopt_armtyp"),
        DgsProperty("fr_pipetype", "i", "PowerFactory field fr_pipetype", py_name="fr_pipetype"),
        DgsProperty("iopt_treated", "i", "PowerFactory field iopt_treated", py_name="iopt_treated"),
        DgsProperty("iopt_filler", "i", "PowerFactory field iopt_filler", py_name="iopt_filler"),
        DgsProperty("iopt_belted", "i", "PowerFactory field iopt_belted", py_name="iopt_belted"),
        DgsProperty("iopt_screen", "i", "PowerFactory field iopt_screen", py_name="iopt_screen"),
        DgsProperty("frmintercl", "i", "PowerFactory field frmintercl", py_name="frmintercl"),
        DgsProperty("frmOilDct", "i", "PowerFactory field frmOilDct", py_name="frmOilDct"),
        DgsProperty("cndRhoUsr", "i", "PowerFactory field cndRhoUsr", py_name="cndRhoUsr"),
        DgsProperty("numaw", "i", "PowerFactory field numaw", py_name="numaw"),
        DgsProperty("numat", "i", "PowerFactory field numat", py_name="numat"),
        DgsProperty("frmShtCorrug", "i", "PowerFactory field frmShtCorrug", py_name="frmShtCorrug"),
        DgsProperty("numew", "i", "PowerFactory field numew", py_name="numew"),
        DgsProperty("insRhoUsr", "i", "PowerFactory field insRhoUsr", py_name="insRhoUsr"),
        DgsProperty("frmArmourTyp", "i", "PowerFactory field frmArmourTyp", py_name="frmArmourTyp"),
        DgsProperty("iShtScreen", "i", "PowerFactory field iShtScreen", py_name="iShtScreen"),
        DgsProperty("frmScreenTyp", "i", "PowerFactory field frmScreenTyp", py_name="frmScreenTyp"),
        DgsProperty("diaTube", "r", "PowerFactory field diaTube", py_name="diaTube"),
        DgsProperty("diam_mltc", "r", "PowerFactory field diam_mltc", py_name="diam_mltc"),
        DgsProperty("shtd_eff", "r", "PowerFactory field shtd_eff", py_name="shtd_eff"),
        DgsProperty("diaCon", "r", "PowerFactory field diaCon", py_name="diaCon"),
        DgsProperty("thSht", "r", "PowerFactory field thSht", py_name="thSht"),
        DgsProperty("thArm", "r", "PowerFactory field thArm", py_name="thArm"),
        DgsProperty("thSht_c", "r", "PowerFactory field thSht_c", py_name="thSht_c"),
        DgsProperty("thArm_c", "r", "PowerFactory field thArm_c", py_name="thArm_c"),
        DgsProperty("uline", "r", "PowerFactory field uline", py_name="uline"),
        DgsProperty("Ithr", "r", "PowerFactory field Ithr", py_name="Ithr"),
        DgsProperty("rad_pipe", "r", "PowerFactory field rad_pipe", py_name="rad_pipe"),
        DgsProperty("th_pipe", "r", "PowerFactory field th_pipe", py_name="th_pipe"),
        DgsProperty("my_pipe", "r", "PowerFactory field my_pipe", py_name="my_pipe"),
        DgsProperty("epsr_fil", "r", "PowerFactory field epsr_fil", py_name="epsr_fil"),
        DgsProperty("rho_pipe", "r", "PowerFactory field rho_pipe", py_name="rho_pipe"),
        DgsProperty("th_ins", "r", "PowerFactory field th_ins", py_name="th_ins"),
        DgsProperty("epsr_ins", "r", "PowerFactory field epsr_ins", py_name="epsr_ins"),
        DgsProperty("pipeThermRes", "r", "PowerFactory field pipeThermRes", py_name="pipeThermRes"),
        DgsProperty("tmax", "r", "PowerFactory field tmax", py_name="tmax"),
        DgsProperty("tmax_screen", "r", "PowerFactory field tmax_screen", py_name="tmax_screen"),
        DgsProperty("rtemp", "r", "PowerFactory field rtemp", py_name="rtemp"),
        DgsProperty("eps_emiss", "r", "PowerFactory field eps_emiss", py_name="eps_emiss"),
        DgsProperty("vgauge", "r", "PowerFactory field vgauge", py_name="vgauge"),
        DgsProperty("tcrit", "r", "PowerFactory field tcrit", py_name="tcrit"),
        DgsProperty("thk_belt", "r", "PowerFactory field thk_belt", py_name="thk_belt"),
        DgsProperty("tshc", "r", "PowerFactory field tshc", py_name="tshc"),
        DgsProperty("ks", "r", "PowerFactory field ks", py_name="ks"),
        DgsProperty("kp", "r", "PowerFactory field kp", py_name="kp"),
        DgsProperty("As", "r", "PowerFactory field As", py_name="As"),
        DgsProperty("layf", "r", "PowerFactory field layf", py_name="layf"),
        DgsProperty("thkOilDct", "r", "PowerFactory field thkOilDct", py_name="thkOilDct"),
        DgsProperty("llaycc", "r", "PowerFactory field llaycc", py_name="llaycc"),
        DgsProperty("cndOutRho", "r", "PowerFactory field cndOutRho", py_name="cndOutRho"),
        DgsProperty("diaaw", "r", "PowerFactory field diaaw", py_name="diaaw"),
        DgsProperty("thkaw", "r", "PowerFactory field thkaw", py_name="thkaw"),
        DgsProperty("thkat", "r", "PowerFactory field thkat", py_name="thkat"),
        DgsProperty("wdthat", "r", "PowerFactory field wdthat", py_name="wdthat"),
        DgsProperty("gapat", "r", "PowerFactory field gapat", py_name="gapat"),
        DgsProperty("llayaw", "r", "PowerFactory field llayaw", py_name="llayaw"),
        DgsProperty("llayat", "r", "PowerFactory field llayat", py_name="llayat"),
        DgsProperty("betaArm", "r", "PowerFactory field betaArm", py_name="betaArm"),
        DgsProperty("gammaArm", "r", "PowerFactory field gammaArm", py_name="gammaArm"),
        DgsProperty("wvHt", "r", "PowerFactory field wvHt", py_name="wvHt"),
        DgsProperty("wvLt", "r", "PowerFactory field wvLt", py_name="wvLt"),
        DgsProperty("diaew", "r", "PowerFactory field diaew", py_name="diaew"),
        DgsProperty("thkew", "r", "PowerFactory field thkew", py_name="thkew"),
        DgsProperty("llayew", "r", "PowerFactory field llayew", py_name="llayew"),
        DgsProperty("insOutRho", "r", "PowerFactory field insOutRho", py_name="insOutRho"),
        DgsProperty("gnrl_modif", "i", "PowerFactory field gnrl_modif", py_name="gnrl_modif"),
        DgsProperty("appr_modif", "i", "PowerFactory field appr_modif", py_name="appr_modif"),
        DgsProperty("root_id", "p", "PowerFactory reference root_id", py_name="root_id"),
        DgsProperty("FreqChar", "p", "PowerFactory reference FreqChar", py_name="FreqChar"),
        DgsProperty("doc_id", "p", "PowerFactory reference doc_id", py_name="doc_id"),
    ]

    def __init__(self) -> None:
        """Initialize the multicore cable fields.

        :return: None.
        """
        self.ID: str = ""
        self.fold_id: str | None = None
        self.loc_name: str = ""
        self.chr_name: str = ""
        self.for_name: str = ""
        self.dat_src: str = ""
        self.gnrl_modby: str = ""
        self.typCon: str = ""
        self.iopt_cores: str = ""
        self.manuf: str = ""
        self.appr_modby: str = ""
        self.iSchemeStatus: int = 0
        self.iopt_neutral: int = 0
        self.iopt_type: int = 0
        self.nphase: int = 0
        self.has_ins2: int = 0
        self.has_ins3: int = 0
        self.has_arm: int = 0
        self.has_sht: int = 0
        self.has_shtcor: int = 0
        self.has_scco: int = 0
        self.has_scio: int = 0
        self.adv_scco: int = 0
        self.adv_scio: int = 0
        self.has_ins2_c: int = 0
        self.has_ins3_c: int = 0
        self.has_arm_c: int = 0
        self.has_sht_c: int = 0
        self.has_scco_c: int = 0
        self.has_scio_c: int = 0
        self.appr_status: int = 0
        self.iopt_armtyp: int = 0
        self.fr_pipetype: int = 0
        self.iopt_treated: int = 0
        self.iopt_filler: int = 0
        self.iopt_belted: int = 0
        self.iopt_screen: int = 0
        self.frmintercl: int = 0
        self.frmOilDct: int = 0
        self.cndRhoUsr: int = 0
        self.numaw: int = 0
        self.numat: int = 0
        self.frmShtCorrug: int = 0
        self.numew: int = 0
        self.insRhoUsr: int = 0
        self.frmArmourTyp: int = 0
        self.iShtScreen: int = 0
        self.frmScreenTyp: int = 0
        self.diaTube: float = 0.0
        self.diam_mltc: float = 0.0
        self.shtd_eff: float = 0.0
        self.diaCon: float = 0.0
        self.thSht: float = 0.0
        self.thArm: float = 0.0
        self.thSht_c: float = 0.0
        self.thArm_c: float = 0.0
        self.uline: float = 0.0
        self.Ithr: float = 0.0
        self.rad_pipe: float = 0.0
        self.th_pipe: float = 0.0
        self.my_pipe: float = 0.0
        self.epsr_fil: float = 0.0
        self.rho_pipe: float = 0.0
        self.th_ins: float = 0.0
        self.epsr_ins: float = 0.0
        self.pipeThermRes: float = 0.0
        self.tmax: float = 0.0
        self.tmax_screen: float = 0.0
        self.rtemp: float = 0.0
        self.eps_emiss: float = 0.0
        self.vgauge: float = 0.0
        self.tcrit: float = 0.0
        self.thk_belt: float = 0.0
        self.tshc: float = 0.0
        self.ks: float = 0.0
        self.kp: float = 0.0
        self.As: float = 0.0
        self.layf: float = 0.0
        self.thkOilDct: float = 0.0
        self.llaycc: float = 0.0
        self.cndOutRho: float = 0.0
        self.diaaw: float = 0.0
        self.thkaw: float = 0.0
        self.thkat: float = 0.0
        self.wdthat: float = 0.0
        self.gapat: float = 0.0
        self.llayaw: float = 0.0
        self.llayat: float = 0.0
        self.betaArm: float = 0.0
        self.gammaArm: float = 0.0
        self.wvHt: float = 0.0
        self.wvLt: float = 0.0
        self.diaew: float = 0.0
        self.thkew: float = 0.0
        self.llayew: float = 0.0
        self.insOutRho: float = 0.0
        self.gnrl_modif: int = 0
        self.appr_modif: int = 0
        self.root_id: str | None = None
        self.FreqChar: str | None = None
        self.doc_id: str | None = None
        self.raw_pfd_payload: bytes | None = None
        self.thIns: List[float | None] = list()
        self.rho: List[float | None] = list()
        self.my: List[float | None] = list()
        self.rho_c: List[float | None] = list()
        self.my_c: List[float | None] = list()
        self.epsr: List[float | None] = list()
        self.tand: List[float | None] = list()
        self.thIns_c: List[float | None] = list()
        self.epsr_c: List[float | None] = list()
        self.tand_c: List[float | None] = list()
        self.rhoT: List[float | None] = list()
        self.rhoT_c: List[float | None] = list()
        self.Cf: List[float | None] = list()
        self.ralpha: List[float | None] = list()
        self.Cf_c: List[float | None] = list()
        self.ralpha_c: List[float | None] = list()
        self.rhoSc: List[float | None] = list()
        self.mySc: List[float | None] = list()
        self.epsrSc: List[float | None] = list()
        self.thSc: List[float | None] = list()
        self.rhoSc_c: List[float | None] = list()
        self.mySc_c: List[float | None] = list()
        self.epsrSc_c: List[float | None] = list()
        self.thSc_c: List[float | None] = list()
        self.materialCond: List[float | None] = list()
        self.materialCond_c: List[float | None] = list()
        self.materialIns: List[float | None] = list()
        self.materialIns_c: List[float | None] = list()
        self.Polar_c: List[List[float | None]] = list()
        self.typemetadata_version: str = ""
        self.typemetadata_key: str = ""
        self.typemetadata_changeLog: str = ""
        self.desc: str = ""

    def vectors(self) -> tuple[List[float | None], ...]:
        """Return source vectors in DGS order.

        :return: Numeric vectors.
        """
        return (
            self.thIns,
            self.rho,
            self.my,
            self.rho_c,
            self.my_c,
            self.epsr,
            self.tand,
            self.thIns_c,
            self.epsr_c,
            self.tand_c,
            self.rhoT,
            self.rhoT_c,
            self.Cf,
            self.ralpha,
            self.Cf_c,
            self.ralpha_c,
            self.rhoSc,
            self.mySc,
            self.epsrSc,
            self.thSc,
            self.rhoSc_c,
            self.mySc_c,
            self.epsrSc_c,
            self.thSc_c,
            self.materialCond,
            self.materialCond_c,
            self.materialIns,
            self.materialIns_c,
        )

    def texts(self) -> tuple[str, ...]:
        """Return source descriptions in DGS order.

        :return: Text fields.
        """
        return (self.typemetadata_version, self.typemetadata_key, self.typemetadata_changeLog, self.desc)

    @classmethod
    def parse_line(cls, line: str, header_map: dict[str, int]) -> TypCabmult:
        """Read multicore cable vectors, geometry and metadata.

        :param line: Complete DGS record.
        :param header_map: Column names and indices.
        :return: Parsed multicore cable type.
        """
        parts: List[str] = split_dgs_line(line)
        obj: TypCabmult = super().parse_line(line, header_map)
        obj.thIns = parse_dgs_float_vector(parts, header_map, "thIns")
        obj.rho = parse_dgs_float_vector(parts, header_map, "rho")
        obj.my = parse_dgs_float_vector(parts, header_map, "my")
        obj.rho_c = parse_dgs_float_vector(parts, header_map, "rho_c")
        obj.my_c = parse_dgs_float_vector(parts, header_map, "my_c")
        obj.epsr = parse_dgs_float_vector(parts, header_map, "epsr")
        obj.tand = parse_dgs_float_vector(parts, header_map, "tand")
        obj.thIns_c = parse_dgs_float_vector(parts, header_map, "thIns_c")
        obj.epsr_c = parse_dgs_float_vector(parts, header_map, "epsr_c")
        obj.tand_c = parse_dgs_float_vector(parts, header_map, "tand_c")
        obj.rhoT = parse_dgs_float_vector(parts, header_map, "rhoT")
        obj.rhoT_c = parse_dgs_float_vector(parts, header_map, "rhoT_c")
        obj.Cf = parse_dgs_float_vector(parts, header_map, "Cf")
        obj.ralpha = parse_dgs_float_vector(parts, header_map, "ralpha")
        obj.Cf_c = parse_dgs_float_vector(parts, header_map, "Cf_c")
        obj.ralpha_c = parse_dgs_float_vector(parts, header_map, "ralpha_c")
        obj.rhoSc = parse_dgs_float_vector(parts, header_map, "rhoSc")
        obj.mySc = parse_dgs_float_vector(parts, header_map, "mySc")
        obj.epsrSc = parse_dgs_float_vector(parts, header_map, "epsrSc")
        obj.thSc = parse_dgs_float_vector(parts, header_map, "thSc")
        obj.rhoSc_c = parse_dgs_float_vector(parts, header_map, "rhoSc_c")
        obj.mySc_c = parse_dgs_float_vector(parts, header_map, "mySc_c")
        obj.epsrSc_c = parse_dgs_float_vector(parts, header_map, "epsrSc_c")
        obj.thSc_c = parse_dgs_float_vector(parts, header_map, "thSc_c")
        obj.materialCond = parse_dgs_float_vector(parts, header_map, "materialCond")
        obj.materialCond_c = parse_dgs_float_vector(parts, header_map, "materialCond_c")
        obj.materialIns = parse_dgs_float_vector(parts, header_map, "materialIns")
        obj.materialIns_c = parse_dgs_float_vector(parts, header_map, "materialIns_c")
        obj.Polar_c = parse_dgs_real_matrix(parts, header_map, "Polar_c")
        obj.typemetadata_version = parse_dgs_string_vector(parts, header_map, "typemetadata_version") or ""
        obj.typemetadata_key = parse_dgs_string_vector(parts, header_map, "typemetadata_key") or ""
        obj.typemetadata_changeLog = parse_dgs_string_vector(parts, header_map, "typemetadata_changeLog") or ""
        obj.desc = parse_dgs_string_vector(parts, header_map, "desc") or ""
        return obj

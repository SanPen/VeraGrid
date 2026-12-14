# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsexactoptionalproperty import DgsExactOptionalProperty
from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty

from typing import Any, Dict, List


from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement
from VeraGridEngine.IO.dgs.devices._parsing import parse_dgs_float_vector, parse_dgs_string_vector, split_dgs_line



class TypCab(DGSElement):
    """PowerFactory geometrical single-core cable type."""
    source_array_names: tuple[str, ...] = ("rho", "epsr", "tand", "rhoT", "ralpha", "rhoSc", "mySc", "epsrSc", "thSc")
    __slots__ = (
        "ID",
        "OP",
        "loc_name",
        "fold_id",
        "uline",
        "rpha",
        "diaCon",
        "diaTube",
        "diaCab",
        "thSht",
        "has_arm",
        "cHasEl_2",
        "thIns_SIZEROW",
        "thIns_0",
        "thIns_1",
        "thIns_2",
        "thIns",
        "crho_SIZEROW",
        "crho_0",
        "crho_1",
        "crho_2",
        "crho",
        "Cf_SIZEROW",
        "Cf_0",
        "Cf_1",
        "Cf_2",
        "Cf",
        "cepsr_SIZEROW",
        "cepsr_0",
        "cepsr_1",
        "cepsr_2",
        "cepsr",
        "ctand_SIZEROW",
        "ctand_0",
        "ctand_1",
        "ctand_2",
        "ctand",
        "my_SIZEROW",
        "my_0",
        "my_1",
        "my_2",
        "my",
        "ks",
        "kp",
        "root_id", "FreqChar", "doc_id", "materialCond", "materialIns", "pfd_rho", "pfd_epsr",
        "pfd_tand", "pfd_rhoT", "pfd_ralpha", "pfd_rhoSc", "pfd_mySc", "pfd_epsrSc", "pfd_thSc",
        "pfd_desc", "pfd_source_attributes", "raw_pfd_payload",
        "chr_name",
        "for_name",
        "dat_src",
        "gnrl_modby",
        "typCon",
        "manuf",
        "appr_modby",
        "iSchemeStatus",
        "has_ins3",
        "has_ins2",
        "has_sht",
        "has_scco",
        "has_scio",
        "adv_scco",
        "adv_scio",
        "appr_status",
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
        "thArm",
        "Ithr",
        "tmax",
        "tmax_screen",
        "rtemp",
        "eps_emiss",
        "vgauge",
        "tcrit",
        "thk_belt",
        "tshc",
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
    )

    element_type = 'TypCab'
    properties_list = list((
        DgsProperty('FID', 'a:40', 'Unique DGS identifier', py_name='ID'),
        DgsProperty('OP', 'a:1', 'Operation', py_name='OP'),
        DgsExactOptionalProperty('loc_name', 'a:80', 'Name', py_name='loc_name'),
        DgsProperty('fold_id', 'p', 'In Folder', py_name='fold_id'),
        DgsProperty('uline', 'r', 'Rated voltage in kV', py_name='uline'),
        DgsProperty('rpha', 'r', 'Core DC resistance at 20 C in Ohm/km', py_name='rpha', optional=True),
        DgsProperty('diaCon', 'r', 'Core outer diameter in mm', py_name='diaCon'),
        DgsProperty('diaTube', 'r', 'Core inner diameter in mm', py_name='diaTube'),
        DgsProperty('diaCab', 'r', 'Overall cable diameter in mm', py_name='diaCab', optional=True),
        DgsProperty('thSht', 'r', 'Metallic sheath thickness in mm', py_name='thSht'),
        DgsProperty('has_arm', 'i', 'Armour enabled', py_name='has_arm', optional=True),
        DgsProperty('cHasEl:2', 'i', 'Third conducting layer enabled', py_name='cHasEl_2', optional=True),
        DgsProperty('thIns:SIZEROW', 'i', 'Insulation vector size', py_name='thIns_SIZEROW'),
        DgsProperty('thIns:0', 'r', 'Insulation thickness 0', py_name='thIns_0'),
        DgsProperty('thIns:1', 'r', 'Insulation thickness 1', py_name='thIns_1'),
        DgsProperty('thIns:2', 'r', 'Insulation thickness 2', py_name='thIns_2'),
        DgsProperty('crho:SIZEROW', 'i', 'Resistivity vector size', py_name='crho_SIZEROW'),
        DgsProperty('crho:0', 'r', 'Conducting resistivity 0', py_name='crho_0', optional=True),
        DgsProperty('crho:1', 'r', 'Conducting resistivity 1', py_name='crho_1', optional=True),
        DgsProperty('crho:2', 'r', 'Conducting resistivity 2', py_name='crho_2', optional=True),
        DgsProperty('Cf:SIZEROW', 'i', 'Filling-factor vector size', py_name='Cf_SIZEROW'),
        DgsProperty('Cf:0', 'r', 'Filling factor 0', py_name='Cf_0'),
        DgsProperty('Cf:1', 'r', 'Filling factor 1', py_name='Cf_1'),
        DgsProperty('Cf:2', 'r', 'Filling factor 2', py_name='Cf_2'),
        DgsProperty('cepsr:SIZEROW', 'i', 'Permittivity vector size', py_name='cepsr_SIZEROW'),
        DgsProperty('cepsr:0', 'r', 'Relative permittivity 0', py_name='cepsr_0', optional=True),
        DgsProperty('cepsr:1', 'r', 'Relative permittivity 1', py_name='cepsr_1', optional=True),
        DgsProperty('cepsr:2', 'r', 'Relative permittivity 2', py_name='cepsr_2', optional=True),
        DgsProperty('ctand:SIZEROW', 'i', 'Loss-factor vector size', py_name='ctand_SIZEROW'),
        DgsProperty('ctand:0', 'r', 'Dielectric loss factor 0', py_name='ctand_0', optional=True),
        DgsProperty('ctand:1', 'r', 'Dielectric loss factor 1', py_name='ctand_1', optional=True),
        DgsProperty('ctand:2', 'r', 'Dielectric loss factor 2', py_name='ctand_2', optional=True),
        DgsProperty('my:SIZEROW', 'i', 'Permeability vector size', py_name='my_SIZEROW'),
        DgsProperty('my:0', 'r', 'Relative permeability 0', py_name='my_0'),
        DgsProperty('my:1', 'r', 'Relative permeability 1', py_name='my_1'),
        DgsProperty('my:2', 'r', 'Relative permeability 2', py_name='my_2'),
        DgsProperty('ks', 'r', 'Core skin-effect factor', py_name='ks'),
        DgsProperty('kp', 'r', 'Core proximity-effect factor', py_name='kp'),
        DgsProperty('root_id', 'p', 'Source root', py_name='root_id'),
        DgsProperty('FreqChar', 'p', 'Frequency characteristic', py_name='FreqChar'),
        DgsProperty('doc_id', 'p', 'Documentation', py_name='doc_id'),
        DgsExactOptionalProperty("chr_name", "a:40", "Stored cable field chr_name", py_name="chr_name", optional=True),
        DgsExactOptionalProperty("for_name", "a:100", "Stored cable field for_name", py_name="for_name", optional=True),
        DgsExactOptionalProperty("dat_src", "a:6", "Stored cable field dat_src", py_name="dat_src", optional=True),
        DgsExactOptionalProperty("gnrl_modby", "a:80", "Stored cable field gnrl_modby", py_name="gnrl_modby", optional=True),
        DgsExactOptionalProperty("typCon", "a:8", "Stored cable field typCon", py_name="typCon", optional=True),
        DgsExactOptionalProperty("manuf", "a:40", "Stored cable field manuf", py_name="manuf", optional=True),
        DgsExactOptionalProperty("appr_modby", "a:80", "Stored cable field appr_modby", py_name="appr_modby", optional=True),
        DgsProperty("iSchemeStatus", "i", "Stored cable field iSchemeStatus", py_name="iSchemeStatus", optional=True),
        DgsProperty("has_ins3", "i", "Stored cable field has_ins3", py_name="has_ins3", optional=True),
        DgsProperty("has_ins2", "i", "Stored cable field has_ins2", py_name="has_ins2", optional=True),
        DgsProperty("has_sht", "i", "Stored cable field has_sht", py_name="has_sht", optional=True),
        DgsProperty("has_scco", "i", "Stored cable field has_scco", py_name="has_scco", optional=True),
        DgsProperty("has_scio", "i", "Stored cable field has_scio", py_name="has_scio", optional=True),
        DgsProperty("adv_scco", "i", "Stored cable field adv_scco", py_name="adv_scco", optional=True),
        DgsProperty("adv_scio", "i", "Stored cable field adv_scio", py_name="adv_scio", optional=True),
        DgsProperty("appr_status", "i", "Stored cable field appr_status", py_name="appr_status", optional=True),
        DgsProperty("iopt_treated", "i", "Stored cable field iopt_treated", py_name="iopt_treated", optional=True),
        DgsProperty("iopt_filler", "i", "Stored cable field iopt_filler", py_name="iopt_filler", optional=True),
        DgsProperty("iopt_belted", "i", "Stored cable field iopt_belted", py_name="iopt_belted", optional=True),
        DgsProperty("iopt_screen", "i", "Stored cable field iopt_screen", py_name="iopt_screen", optional=True),
        DgsProperty("frmintercl", "i", "Stored cable field frmintercl", py_name="frmintercl", optional=True),
        DgsProperty("frmOilDct", "i", "Stored cable field frmOilDct", py_name="frmOilDct", optional=True),
        DgsProperty("cndRhoUsr", "i", "Stored cable field cndRhoUsr", py_name="cndRhoUsr", optional=True),
        DgsProperty("numaw", "i", "Stored cable field numaw", py_name="numaw", optional=True),
        DgsProperty("numat", "i", "Stored cable field numat", py_name="numat", optional=True),
        DgsProperty("frmShtCorrug", "i", "Stored cable field frmShtCorrug", py_name="frmShtCorrug", optional=True),
        DgsProperty("numew", "i", "Stored cable field numew", py_name="numew", optional=True),
        DgsProperty("insRhoUsr", "i", "Stored cable field insRhoUsr", py_name="insRhoUsr", optional=True),
        DgsProperty("frmArmourTyp", "i", "Stored cable field frmArmourTyp", py_name="frmArmourTyp", optional=True),
        DgsProperty("iShtScreen", "i", "Stored cable field iShtScreen", py_name="iShtScreen", optional=True),
        DgsProperty("frmScreenTyp", "i", "Stored cable field frmScreenTyp", py_name="frmScreenTyp", optional=True),
        DgsProperty("thArm", "r", "Stored cable field thArm", py_name="thArm", optional=True),
        DgsProperty("Ithr", "r", "Stored cable field Ithr", py_name="Ithr", optional=True),
        DgsProperty("tmax", "r", "Stored cable field tmax", py_name="tmax", optional=True),
        DgsProperty("tmax_screen", "r", "Stored cable field tmax_screen", py_name="tmax_screen", optional=True),
        DgsProperty("rtemp", "r", "Stored cable field rtemp", py_name="rtemp", optional=True),
        DgsProperty("eps_emiss", "r", "Stored cable field eps_emiss", py_name="eps_emiss", optional=True),
        DgsProperty("vgauge", "r", "Stored cable field vgauge", py_name="vgauge", optional=True),
        DgsProperty("tcrit", "r", "Stored cable field tcrit", py_name="tcrit", optional=True),
        DgsProperty("thk_belt", "r", "Stored cable field thk_belt", py_name="thk_belt", optional=True),
        DgsProperty("tshc", "r", "Stored cable field tshc", py_name="tshc", optional=True),
        DgsProperty("As", "r", "Stored cable field As", py_name="As", optional=True),
        DgsProperty("layf", "r", "Stored cable field layf", py_name="layf", optional=True),
        DgsProperty("thkOilDct", "r", "Stored cable field thkOilDct", py_name="thkOilDct", optional=True),
        DgsProperty("llaycc", "r", "Stored cable field llaycc", py_name="llaycc", optional=True),
        DgsProperty("cndOutRho", "r", "Stored cable field cndOutRho", py_name="cndOutRho", optional=True),
        DgsProperty("diaaw", "r", "Stored cable field diaaw", py_name="diaaw", optional=True),
        DgsProperty("thkaw", "r", "Stored cable field thkaw", py_name="thkaw", optional=True),
        DgsProperty("thkat", "r", "Stored cable field thkat", py_name="thkat", optional=True),
        DgsProperty("wdthat", "r", "Stored cable field wdthat", py_name="wdthat", optional=True),
        DgsProperty("gapat", "r", "Stored cable field gapat", py_name="gapat", optional=True),
        DgsProperty("llayaw", "r", "Stored cable field llayaw", py_name="llayaw", optional=True),
        DgsProperty("llayat", "r", "Stored cable field llayat", py_name="llayat", optional=True),
        DgsProperty("betaArm", "r", "Stored cable field betaArm", py_name="betaArm", optional=True),
        DgsProperty("gammaArm", "r", "Stored cable field gammaArm", py_name="gammaArm", optional=True),
        DgsProperty("wvHt", "r", "Stored cable field wvHt", py_name="wvHt", optional=True),
        DgsProperty("wvLt", "r", "Stored cable field wvLt", py_name="wvLt", optional=True),
        DgsProperty("diaew", "r", "Stored cable field diaew", py_name="diaew", optional=True),
        DgsProperty("thkew", "r", "Stored cable field thkew", py_name="thkew", optional=True),
        DgsProperty("llayew", "r", "Stored cable field llayew", py_name="llayew", optional=True),
        DgsProperty("insOutRho", "r", "Stored cable field insOutRho", py_name="insOutRho", optional=True),
        DgsProperty("gnrl_modif", "i", "Stored cable field gnrl_modif", py_name="gnrl_modif", optional=True),
        DgsProperty("appr_modif", "i", "Stored cable field appr_modif", py_name="appr_modif", optional=True),
    ))

    def __init__(self) -> None:
        """Create an empty typed cable row.

        :return: None.
        """
        self.ID: str = ''
        self.OP: str = ''
        self.loc_name: str = ''
        self.fold_id: str | None = None
        self.uline: float = 0.0
        self.rpha: float | None = None
        self.diaCon: float = 0.0
        self.diaTube: float = 0.0
        self.diaCab: float | None = None
        self.thSht: float = 0.0
        self.has_arm: int | None = None
        self.cHasEl_2: int | None = None
        self.thIns_SIZEROW: int = 0
        self.thIns_0: float = 0.0
        self.thIns_1: float = 0.0
        self.thIns_2: float = 0.0
        self.thIns: List[float] = list()
        self.crho_SIZEROW: int = 0
        self.crho_0: float | None = None
        self.crho_1: float | None = None
        self.crho_2: float | None = None
        self.crho: List[float | None] = list()
        self.Cf_SIZEROW: int = 0
        self.Cf_0: float = 0.0
        self.Cf_1: float = 0.0
        self.Cf_2: float = 0.0
        self.Cf: List[float] = list()
        self.cepsr_SIZEROW: int = 0
        self.cepsr_0: float | None = None
        self.cepsr_1: float | None = None
        self.cepsr_2: float | None = None
        self.cepsr: List[float | None] = list()
        self.ctand_SIZEROW: int = 0
        self.ctand_0: float | None = None
        self.ctand_1: float | None = None
        self.ctand_2: float | None = None
        self.ctand: List[float | None] = list()
        self.my_SIZEROW: int = 0
        self.my_0: float = 0.0
        self.my_1: float = 0.0
        self.my_2: float = 0.0
        self.my: List[float] = list()
        self.ks: float = 1.0
        self.kp: float = 1.0
        self.root_id: str | None = None
        self.FreqChar: str | None = None
        self.doc_id: str | None = None
        self.materialCond: List[float] = list()
        self.materialIns: List[float] = list()
        self.pfd_rho: List[float | None] = list()
        self.pfd_epsr: List[float | None] = list()
        self.pfd_tand: List[float | None] = list()
        self.pfd_rhoT: List[float | None] = list()
        self.pfd_ralpha: List[float | None] = list()
        self.pfd_rhoSc: List[float | None] = list()
        self.pfd_mySc: List[float | None] = list()
        self.pfd_epsrSc: List[float | None] = list()
        self.pfd_thSc: List[float | None] = list()
        self.pfd_desc: str = ''
        self.pfd_source_attributes: Dict[str, Any] = dict()
        self.raw_pfd_payload: bytes | None = None
        self.chr_name: str | None = None
        self.for_name: str | None = None
        self.dat_src: str | None = None
        self.gnrl_modby: str | None = None
        self.typCon: str | None = None
        self.manuf: str | None = None
        self.appr_modby: str | None = None
        self.iSchemeStatus: int | None = None
        self.has_ins3: int | None = None
        self.has_ins2: int | None = None
        self.has_sht: int | None = None
        self.has_scco: int | None = None
        self.has_scio: int | None = None
        self.adv_scco: int | None = None
        self.adv_scio: int | None = None
        self.appr_status: int | None = None
        self.iopt_treated: int | None = None
        self.iopt_filler: int | None = None
        self.iopt_belted: int | None = None
        self.iopt_screen: int | None = None
        self.frmintercl: int | None = None
        self.frmOilDct: int | None = None
        self.cndRhoUsr: int | None = None
        self.numaw: int | None = None
        self.numat: int | None = None
        self.frmShtCorrug: int | None = None
        self.numew: int | None = None
        self.insRhoUsr: int | None = None
        self.frmArmourTyp: int | None = None
        self.iShtScreen: int | None = None
        self.frmScreenTyp: int | None = None
        self.thArm: float | None = None
        self.Ithr: float | None = None
        self.tmax: float | None = None
        self.tmax_screen: float | None = None
        self.rtemp: float | None = None
        self.eps_emiss: float | None = None
        self.vgauge: float | None = None
        self.tcrit: float | None = None
        self.thk_belt: float | None = None
        self.tshc: float | None = None
        self.As: float | None = None
        self.layf: float | None = None
        self.thkOilDct: float | None = None
        self.llaycc: float | None = None
        self.cndOutRho: float | None = None
        self.diaaw: float | None = None
        self.thkaw: float | None = None
        self.thkat: float | None = None
        self.wdthat: float | None = None
        self.gapat: float | None = None
        self.llayaw: float | None = None
        self.llayat: float | None = None
        self.betaArm: float | None = None
        self.gammaArm: float | None = None
        self.wvHt: float | None = None
        self.wvLt: float | None = None
        self.diaew: float | None = None
        self.thkew: float | None = None
        self.llayew: float | None = None
        self.insOutRho: float | None = None
        self.gnrl_modif: int | None = None
        self.appr_modif: int | None = None

    def source_arrays(self) -> tuple[List[float | None], ...]:
        """Return the stored construction arrays in schema order.

        :return: Arrays as stored, without deriving material properties.
        """
        return (self.pfd_rho, self.pfd_epsr, self.pfd_tand, self.pfd_rhoT, self.pfd_ralpha,
                self.pfd_rhoSc, self.pfd_mySc, self.pfd_epsrSc, self.pfd_thSc)

    @classmethod
    def parse_line(cls, line: str, header_map: dict[str, int]) -> TypCab:
        """Parse scalar and three-layer cable fields.

        :param line: Raw DGS row.
        :param header_map: DGS column map.
        :return: Parsed cable type.
        """
        parts: List[str] = split_dgs_line(line)
        obj: TypCab = super().parse_line(line=line, header_map=header_map)
        obj.thIns = list((obj.thIns_0, obj.thIns_1, obj.thIns_2))
        obj.crho = list((obj.crho_0, obj.crho_1, obj.crho_2))
        obj.Cf = list((obj.Cf_0, obj.Cf_1, obj.Cf_2))
        obj.cepsr = list((obj.cepsr_0, obj.cepsr_1, obj.cepsr_2))
        obj.ctand = list((obj.ctand_0, obj.ctand_1, obj.ctand_2))
        obj.my = list((obj.my_0, obj.my_1, obj.my_2))
        obj.materialCond = parse_dgs_float_vector(parts, header_map, 'materialCond')
        obj.materialIns = parse_dgs_float_vector(parts, header_map, 'materialIns')
        obj.pfd_rho = parse_dgs_float_vector(parts, header_map, "rho")
        obj.pfd_epsr = parse_dgs_float_vector(parts, header_map, "epsr")
        obj.pfd_tand = parse_dgs_float_vector(parts, header_map, "tand")
        obj.pfd_rhoT = parse_dgs_float_vector(parts, header_map, "rhoT")
        obj.pfd_ralpha = parse_dgs_float_vector(parts, header_map, "ralpha")
        obj.pfd_rhoSc = parse_dgs_float_vector(parts, header_map, "rhoSc")
        obj.pfd_mySc = parse_dgs_float_vector(parts, header_map, "mySc")
        obj.pfd_epsrSc = parse_dgs_float_vector(parts, header_map, "epsrSc")
        obj.pfd_thSc = parse_dgs_float_vector(parts, header_map, "thSc")
        obj.pfd_desc = parse_dgs_string_vector(parts, header_map, 'desc') or ''
        return obj

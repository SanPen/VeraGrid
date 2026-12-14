# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsexactoptionalproperty import DgsExactOptionalProperty
from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty



from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement
from VeraGridEngine.IO.dgs.devices._parsing import parse_dgs_bounded_float_vector, split_dgs_line



class ElmScap(DGSElement):
    pfd_vector_names = ("Im", "Vm")
    __slots__ = (
        "ID",
        "OP",
        "loc_name",
        "for_name",
        "fold_id",
        "ucn",
        "Curn",
        "xcap",
        "ccap",
        "gcap",
        "nphases",
        "outserv",
        "pfd_vectors",
        "raw_pfd_payload",
        "desc",
        "cimRdfId",
        "chr_name",
        "dat_src",
        "gnrl_modby",
        "sernum",
        "manuf",
        "commissionDate",
        "appr_modby",
        "iSchemeStatus",
        "iZoneBus",
        "iAreaBus",
        "lossAssign",
        "i_enter",
        "constr",
        "appr_status",
        "systp",
        "iAstabint",
        "iInterPol",
        "i_sym",
        "ibypassed",
        "iSparkGap",
        "iBuiltIn",
        "iItrip",
        "iVtrip",
        "iEtrip",
        "iPtrip",
        "emtCinSig",
        "shcProt",
        "shcIenab",
        "shcVenab",
        "shcMov",
        "iperfect",
        "bcap",
        "tandc",
        "bcap_a",
        "bcap_b",
        "bcap_c",
        "B0toB1",
        "G0toG1",
        "Sn",
        "smoothfac",
        "Rdamp",
        "Xdamp",
        "Gpdamp",
        "Itrip",
        "Vtrip",
        "Etrip",
        "Ptrip",
        "maxload",
        "GPSlat",
        "GPSlon",
        "shcIprot",
        "shcVprot",
        "shcMovIpr",
        "gnrl_modif",
        "appr_modif",
        "bus1",
        "bus2",
        "doc_id",
        "pOwner",
        "pOperator",
        "pRating",
        "fcharC",
        "fcharG",
        "fcharC0",
        "fcharG0",
        "pStoch",
        "root_id",
    )
    element_type = 'ElmScap'
    properties_list = [
        DgsProperty('FID', 'a:40', 'DGS field FID (a:40)', py_name='ID'),
        DgsExactOptionalProperty("desc", "a:2048", "Stored description", py_name="desc", optional=True),
        DgsExactOptionalProperty("cimRdfId", "a:2048", "Stored CIM identifier", py_name="cimRdfId", optional=True),
        DgsProperty('OP', 'a:1', 'DGS field OP (a:1)', py_name='OP'),
        DgsProperty('loc_name', 'a:80', 'Name', py_name='loc_name'),
        DgsProperty('for_name', 'a:100', 'Foreign Key', py_name='for_name'),
        DgsProperty('fold_id', 'p', 'In Folder', py_name='fold_id'),

        DgsProperty('ucn', 'r', 'Rated Voltage in kV', py_name='ucn'),
        DgsProperty('Curn', 'r', 'Rated Current in kA', py_name='Curn'),
        DgsProperty('xcap', 'r', 'Reactance 1/B in Ohm', py_name='xcap'),
        DgsProperty('ccap', 'r', 'Capacitance in F', py_name='ccap', optional=True),
        DgsProperty('gcap', 'r', 'Parallel conductance in S', py_name='gcap', optional=True),
        DgsProperty('nphases', 'i', 'Number of phases', py_name='nphases', optional=True),

        DgsProperty('outserv', 'i', 'Out of Service', py_name='outserv'),
        DgsExactOptionalProperty("chr_name", "a:40", "Stored ElmScap field chr_name", py_name="chr_name", optional=True),
        DgsExactOptionalProperty("dat_src", "a:6", "Stored ElmScap field dat_src", py_name="dat_src", optional=True),
        DgsExactOptionalProperty("gnrl_modby", "a:80", "Stored ElmScap field gnrl_modby", py_name="gnrl_modby", optional=True),
        DgsExactOptionalProperty("sernum", "a:40", "Stored ElmScap field sernum", py_name="sernum", optional=True),
        DgsExactOptionalProperty("manuf", "a:40", "Stored ElmScap field manuf", py_name="manuf", optional=True),
        DgsExactOptionalProperty("commissionDate", "a:21", "Stored ElmScap field commissionDate", py_name="commissionDate", optional=True),
        DgsExactOptionalProperty("appr_modby", "a:80", "Stored ElmScap field appr_modby", py_name="appr_modby", optional=True),
        DgsExactOptionalProperty("iSchemeStatus", "i", "Stored ElmScap field iSchemeStatus", py_name="iSchemeStatus", optional=True),
        DgsExactOptionalProperty("iZoneBus", "i", "Stored ElmScap field iZoneBus", py_name="iZoneBus", optional=True),
        DgsExactOptionalProperty("iAreaBus", "i", "Stored ElmScap field iAreaBus", py_name="iAreaBus", optional=True),
        DgsExactOptionalProperty("lossAssign", "i", "Stored ElmScap field lossAssign", py_name="lossAssign", optional=True),
        DgsExactOptionalProperty("i_enter", "i", "Stored ElmScap field i_enter", py_name="i_enter", optional=True),
        DgsExactOptionalProperty("constr", "i", "Stored ElmScap field constr", py_name="constr", optional=True),
        DgsExactOptionalProperty("appr_status", "i", "Stored ElmScap field appr_status", py_name="appr_status", optional=True),
        DgsExactOptionalProperty("systp", "i", "Stored ElmScap field systp", py_name="systp", optional=True),
        DgsExactOptionalProperty("iAstabint", "i", "Stored ElmScap field iAstabint", py_name="iAstabint", optional=True),
        DgsExactOptionalProperty("iInterPol", "i", "Stored ElmScap field iInterPol", py_name="iInterPol", optional=True),
        DgsExactOptionalProperty("i_sym", "i", "Stored ElmScap field i_sym", py_name="i_sym", optional=True),
        DgsExactOptionalProperty("ibypassed", "i", "Stored ElmScap field ibypassed", py_name="ibypassed", optional=True),
        DgsExactOptionalProperty("iSparkGap", "i", "Stored ElmScap field iSparkGap", py_name="iSparkGap", optional=True),
        DgsExactOptionalProperty("iBuiltIn", "i", "Stored ElmScap field iBuiltIn", py_name="iBuiltIn", optional=True),
        DgsExactOptionalProperty("iItrip", "i", "Stored ElmScap field iItrip", py_name="iItrip", optional=True),
        DgsExactOptionalProperty("iVtrip", "i", "Stored ElmScap field iVtrip", py_name="iVtrip", optional=True),
        DgsExactOptionalProperty("iEtrip", "i", "Stored ElmScap field iEtrip", py_name="iEtrip", optional=True),
        DgsExactOptionalProperty("iPtrip", "i", "Stored ElmScap field iPtrip", py_name="iPtrip", optional=True),
        DgsExactOptionalProperty("emtCinSig", "i", "Stored ElmScap field emtCinSig", py_name="emtCinSig", optional=True),
        DgsExactOptionalProperty("shcProt", "i", "Stored ElmScap field shcProt", py_name="shcProt", optional=True),
        DgsExactOptionalProperty("shcIenab", "i", "Stored ElmScap field shcIenab", py_name="shcIenab", optional=True),
        DgsExactOptionalProperty("shcVenab", "i", "Stored ElmScap field shcVenab", py_name="shcVenab", optional=True),
        DgsExactOptionalProperty("shcMov", "i", "Stored ElmScap field shcMov", py_name="shcMov", optional=True),
        DgsExactOptionalProperty("iperfect", "i", "Stored ElmScap field iperfect", py_name="iperfect", optional=True),
        DgsExactOptionalProperty("bcap", "r", "Stored ElmScap field bcap", py_name="bcap", optional=True),
        DgsExactOptionalProperty("tandc", "r", "Stored ElmScap field tandc", py_name="tandc", optional=True),
        DgsExactOptionalProperty("bcap_a", "r", "Stored ElmScap field bcap_a", py_name="bcap_a", optional=True),
        DgsExactOptionalProperty("bcap_b", "r", "Stored ElmScap field bcap_b", py_name="bcap_b", optional=True),
        DgsExactOptionalProperty("bcap_c", "r", "Stored ElmScap field bcap_c", py_name="bcap_c", optional=True),
        DgsExactOptionalProperty("B0toB1", "r", "Stored ElmScap field B0toB1", py_name="B0toB1", optional=True),
        DgsExactOptionalProperty("G0toG1", "r", "Stored ElmScap field G0toG1", py_name="G0toG1", optional=True),
        DgsExactOptionalProperty("Sn", "r", "Stored ElmScap field Sn", py_name="Sn", optional=True),
        DgsExactOptionalProperty("smoothfac", "r", "Stored ElmScap field smoothfac", py_name="smoothfac", optional=True),
        DgsExactOptionalProperty("Rdamp", "r", "Stored ElmScap field Rdamp", py_name="Rdamp", optional=True),
        DgsExactOptionalProperty("Xdamp", "r", "Stored ElmScap field Xdamp", py_name="Xdamp", optional=True),
        DgsExactOptionalProperty("Gpdamp", "r", "Stored ElmScap field Gpdamp", py_name="Gpdamp", optional=True),
        DgsExactOptionalProperty("Itrip", "r", "Stored ElmScap field Itrip", py_name="Itrip", optional=True),
        DgsExactOptionalProperty("Vtrip", "r", "Stored ElmScap field Vtrip", py_name="Vtrip", optional=True),
        DgsExactOptionalProperty("Etrip", "r", "Stored ElmScap field Etrip", py_name="Etrip", optional=True),
        DgsExactOptionalProperty("Ptrip", "r", "Stored ElmScap field Ptrip", py_name="Ptrip", optional=True),
        DgsExactOptionalProperty("maxload", "r", "Stored ElmScap field maxload", py_name="maxload", optional=True),
        DgsExactOptionalProperty("GPSlat", "r", "Stored ElmScap field GPSlat", py_name="GPSlat", optional=True),
        DgsExactOptionalProperty("GPSlon", "r", "Stored ElmScap field GPSlon", py_name="GPSlon", optional=True),
        DgsExactOptionalProperty("shcIprot", "r", "Stored ElmScap field shcIprot", py_name="shcIprot", optional=True),
        DgsExactOptionalProperty("shcVprot", "r", "Stored ElmScap field shcVprot", py_name="shcVprot", optional=True),
        DgsExactOptionalProperty("shcMovIpr", "r", "Stored ElmScap field shcMovIpr", py_name="shcMovIpr", optional=True),
        DgsExactOptionalProperty("gnrl_modif", "i", "Stored ElmScap field gnrl_modif", py_name="gnrl_modif", optional=True),
        DgsExactOptionalProperty("appr_modif", "i", "Stored ElmScap field appr_modif", py_name="appr_modif", optional=True),
        DgsProperty("bus1", "p", "Stored ElmScap reference bus1", py_name="bus1", optional=True),
        DgsProperty("bus2", "p", "Stored ElmScap reference bus2", py_name="bus2", optional=True),
        DgsProperty("doc_id", "p", "Stored ElmScap reference doc_id", py_name="doc_id", optional=True),
        DgsProperty("pOwner", "p", "Stored ElmScap reference pOwner", py_name="pOwner", optional=True),
        DgsProperty("pOperator", "p", "Stored ElmScap reference pOperator", py_name="pOperator", optional=True),
        DgsProperty("pRating", "p", "Stored ElmScap reference pRating", py_name="pRating", optional=True),
        DgsProperty("fcharC", "p", "Stored ElmScap reference fcharC", py_name="fcharC", optional=True),
        DgsProperty("fcharG", "p", "Stored ElmScap reference fcharG", py_name="fcharG", optional=True),
        DgsProperty("fcharC0", "p", "Stored ElmScap reference fcharC0", py_name="fcharC0", optional=True),
        DgsProperty("fcharG0", "p", "Stored ElmScap reference fcharG0", py_name="fcharG0", optional=True),
        DgsProperty("pStoch", "p", "Stored ElmScap reference pStoch", py_name="pStoch", optional=True),
        DgsProperty("root_id", "p", "Stored ElmScap reference root_id", py_name="root_id", optional=True),
    ]

    def __init__(self):
        self.ID: str = ""
        self.OP: str = ""
        self.loc_name: str = ""
        self.for_name: str = ""
        self.fold_id: str = ""

        self.ucn: float = 0.0
        self.Curn: float = 0.0
        self.xcap: float = 0.0
        self.ccap: float | None = None
        self.gcap: float | None = None
        self.nphases: int | None = None

        self.outserv: int = 0
        self.chr_name: str | None = None
        self.dat_src: str | None = None
        self.gnrl_modby: str | None = None
        self.sernum: str | None = None
        self.manuf: str | None = None
        self.commissionDate: str | None = None
        self.appr_modby: str | None = None
        self.iSchemeStatus: int | None = None
        self.iZoneBus: int | None = None
        self.iAreaBus: int | None = None
        self.lossAssign: int | None = None
        self.i_enter: int | None = None
        self.constr: int | None = None
        self.appr_status: int | None = None
        self.systp: int | None = None
        self.iAstabint: int | None = None
        self.iInterPol: int | None = None
        self.i_sym: int | None = None
        self.ibypassed: int | None = None
        self.iSparkGap: int | None = None
        self.iBuiltIn: int | None = None
        self.iItrip: int | None = None
        self.iVtrip: int | None = None
        self.iEtrip: int | None = None
        self.iPtrip: int | None = None
        self.emtCinSig: int | None = None
        self.shcProt: int | None = None
        self.shcIenab: int | None = None
        self.shcVenab: int | None = None
        self.shcMov: int | None = None
        self.iperfect: int | None = None
        self.bcap: float | None = None
        self.tandc: float | None = None
        self.bcap_a: float | None = None
        self.bcap_b: float | None = None
        self.bcap_c: float | None = None
        self.B0toB1: float | None = None
        self.G0toG1: float | None = None
        self.Sn: float | None = None
        self.smoothfac: float | None = None
        self.Rdamp: float | None = None
        self.Xdamp: float | None = None
        self.Gpdamp: float | None = None
        self.Itrip: float | None = None
        self.Vtrip: float | None = None
        self.Etrip: float | None = None
        self.Ptrip: float | None = None
        self.maxload: float | None = None
        self.GPSlat: float | None = None
        self.GPSlon: float | None = None
        self.shcIprot: float | None = None
        self.shcVprot: float | None = None
        self.shcMovIpr: float | None = None
        self.gnrl_modif: int | None = None
        self.appr_modif: int | None = None
        self.bus1: str | None = None
        self.bus2: str | None = None
        self.doc_id: str | None = None
        self.pOwner: str | None = None
        self.pOperator: str | None = None
        self.pRating: str | None = None
        self.fcharC: str | None = None
        self.fcharG: str | None = None
        self.fcharC0: str | None = None
        self.fcharG0: str | None = None
        self.pStoch: str | None = None
        self.root_id: str | None = None
        self.pfd_vectors: dict[str, list[float | None]] = dict()
        self.raw_pfd_payload: bytes | None = None
        self.desc: str | None = None
        self.cimRdfId: str | None = None

    @classmethod
    def parse_line(cls, line: str, header_map: dict[str, int]) -> "ElmScap":
        """Read the series capacitor's current and voltage vectors.

        :param line: DGS data row.
        :param header_map: Column positions.
        :return: Parsed series capacitor.
        """
        obj: ElmScap = super().parse_line(line, header_map)
        parts: list[str] = split_dgs_line(line)
        for name in obj.pfd_vector_names:
            if f"{name}:SIZEROW" in header_map:
                obj.pfd_vectors[name] = parse_dgs_bounded_float_vector(parts, header_map, name, len(header_map))
            else:
                pass
        return obj

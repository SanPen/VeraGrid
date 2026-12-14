# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsexactoptionalproperty import DgsExactOptionalProperty
from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty



from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement
from VeraGridEngine.IO.dgs.devices._parsing import parse_dgs_bounded_float_vector, split_dgs_line



class ElmSind(DGSElement):
    pfd_vector_names = ("satcur", "satflux", "satcue", "satvol")
    __slots__ = (
        "ID",
        "OP",
        "loc_name",
        "for_name",
        "fold_id",
        "typ_id",
        "ucn",
        "Sn",
        "Curn",
        "systp",
        "uk",
        "ukr",
        "Pcu",
        "Zd",
        "rrea",
        "xrea",
        "lrea",
        "R0toR1",
        "X0toX1",
        "Rin",
        "initial_resistance_column_declared",
        "pfd_vectors",
        "raw_pfd_payload",
        "desc",
        "cimRdfId",
        "outserv",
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
        "nphases",
        "constr",
        "appr_status",
        "iAstabint",
        "itrmt",
        "iFinalSlope",
        "ksat",
        "iLimb",
        "iInterPol",
        "iFit",
        "iHyster",
        "iResFlux",
        "emtLinSig",
        "iperfect",
        "maxload",
        "cknee",
        "psi0",
        "xmair",
        "smoothfac",
        "Lwidth",
        "PsiresA",
        "PsiresB",
        "PsiresC",
        "GPSlat",
        "GPSlon",
        "gnrl_modif",
        "appr_modif",
        "root_id",
        "bus1",
        "bus2",
        "doc_id",
        "pOwner",
        "pOperator",
        "pRating",
        "fcharR",
        "fcharL",
        "fcharR0",
        "fcharL0",
        "pStoch",
    )
    element_type = 'ElmSind'
    properties_list = [
        # test_export_v5.dgs uses FID(...) not ID(...)
        DgsProperty('FID', 'a:40', 'DGS field FID (a:40)', py_name='ID'),
        # Optional alias (harmless if missing)
        DgsProperty('ID', 'a:40', 'DGS field ID (a:40)', py_name='ID'),
        DgsExactOptionalProperty("desc", "a:2048", "Stored description", py_name="desc", optional=True),
        DgsExactOptionalProperty("cimRdfId", "a:2048", "Stored CIM identifier", py_name="cimRdfId", optional=True),

        DgsProperty('OP', 'a:1', 'DGS field OP (a:1)', py_name='OP'),
        DgsProperty('loc_name', 'a:80', 'Name', py_name='loc_name'),
        DgsProperty('for_name', 'a:100', 'Foreign Key', py_name='for_name'),
        DgsProperty('fold_id', 'p', 'In Folder', py_name='fold_id'),

        DgsProperty('ucn', 'r', 'Rated Voltage in kV', py_name='ucn'),
        DgsProperty('Sn', 'r', 'Rated Power in MVA', py_name='Sn'),
        DgsProperty('Curn', 'r', 'Rated Current in kA', py_name='Curn', optional=True),
        DgsProperty('systp', 'i', 'AC, DC or AC/BI system type', py_name='systp', optional=True),
        DgsProperty('uk', 'r', 'Short-Circuit Voltage uk in %', py_name='uk'),
        DgsProperty('ukr', 'r', 'Real part of short-circuit voltage in %', py_name='ukr', optional=True),
        DgsProperty('Pcu', 'r', 'Copper Losses in kW', py_name='Pcu'),
        DgsProperty('Zd', 'r', 'Absolute impedance in Ohm', py_name='Zd', optional=True),
        DgsProperty('rrea', 'r', 'Series resistance in Ohm', py_name='rrea', optional=True),
        DgsProperty('xrea', 'r', 'Series reactance in Ohm', py_name='xrea', optional=True),
        DgsProperty('lrea', 'r', 'Series inductance in mH', py_name='lrea', optional=True),
        DgsProperty('R0toR1', 'r', 'Zero-to-positive resistance ratio', py_name='R0toR1', optional=True),
        DgsProperty('X0toX1', 'r', 'Zero-to-positive reactance ratio', py_name='X0toX1', optional=True),
        DgsProperty(
            's:Rin',
            'r',
            'Initial series resistance in Ohm',
            py_name='Rin',
            optional=True,
        ),

        DgsProperty('outserv', 'i', 'Out of Service', py_name='outserv'),
        DgsExactOptionalProperty("chr_name", "a:40", "Stored ElmSind field chr_name", py_name="chr_name", optional=True),
        DgsExactOptionalProperty("dat_src", "a:6", "Stored ElmSind field dat_src", py_name="dat_src", optional=True),
        DgsExactOptionalProperty("gnrl_modby", "a:80", "Stored ElmSind field gnrl_modby", py_name="gnrl_modby", optional=True),
        DgsExactOptionalProperty("sernum", "a:40", "Stored ElmSind field sernum", py_name="sernum", optional=True),
        DgsExactOptionalProperty("manuf", "a:40", "Stored ElmSind field manuf", py_name="manuf", optional=True),
        DgsExactOptionalProperty("commissionDate", "a:21", "Stored ElmSind field commissionDate", py_name="commissionDate", optional=True),
        DgsExactOptionalProperty("appr_modby", "a:80", "Stored ElmSind field appr_modby", py_name="appr_modby", optional=True),
        DgsExactOptionalProperty("iSchemeStatus", "i", "Stored ElmSind field iSchemeStatus", py_name="iSchemeStatus", optional=True),
        DgsExactOptionalProperty("iZoneBus", "i", "Stored ElmSind field iZoneBus", py_name="iZoneBus", optional=True),
        DgsExactOptionalProperty("iAreaBus", "i", "Stored ElmSind field iAreaBus", py_name="iAreaBus", optional=True),
        DgsExactOptionalProperty("lossAssign", "i", "Stored ElmSind field lossAssign", py_name="lossAssign", optional=True),
        DgsExactOptionalProperty("nphases", "i", "Stored ElmSind field nphases", py_name="nphases", optional=True),
        DgsExactOptionalProperty("constr", "i", "Stored ElmSind field constr", py_name="constr", optional=True),
        DgsExactOptionalProperty("appr_status", "i", "Stored ElmSind field appr_status", py_name="appr_status", optional=True),
        DgsExactOptionalProperty("iAstabint", "i", "Stored ElmSind field iAstabint", py_name="iAstabint", optional=True),
        DgsExactOptionalProperty("itrmt", "i", "Stored ElmSind field itrmt", py_name="itrmt", optional=True),
        DgsExactOptionalProperty("iFinalSlope", "i", "Stored ElmSind field iFinalSlope", py_name="iFinalSlope", optional=True),
        DgsExactOptionalProperty("ksat", "i", "Stored ElmSind field ksat", py_name="ksat", optional=True),
        DgsExactOptionalProperty("iLimb", "i", "Stored ElmSind field iLimb", py_name="iLimb", optional=True),
        DgsExactOptionalProperty("iInterPol", "i", "Stored ElmSind field iInterPol", py_name="iInterPol", optional=True),
        DgsExactOptionalProperty("iFit", "i", "Stored ElmSind field iFit", py_name="iFit", optional=True),
        DgsExactOptionalProperty("iHyster", "i", "Stored ElmSind field iHyster", py_name="iHyster", optional=True),
        DgsExactOptionalProperty("iResFlux", "i", "Stored ElmSind field iResFlux", py_name="iResFlux", optional=True),
        DgsExactOptionalProperty("emtLinSig", "i", "Stored ElmSind field emtLinSig", py_name="emtLinSig", optional=True),
        DgsExactOptionalProperty("iperfect", "i", "Stored ElmSind field iperfect", py_name="iperfect", optional=True),
        DgsExactOptionalProperty("maxload", "r", "Stored ElmSind field maxload", py_name="maxload", optional=True),
        DgsExactOptionalProperty("cknee", "r", "Stored ElmSind field cknee", py_name="cknee", optional=True),
        DgsExactOptionalProperty("psi0", "r", "Stored ElmSind field psi0", py_name="psi0", optional=True),
        DgsExactOptionalProperty("xmair", "r", "Stored ElmSind field xmair", py_name="xmair", optional=True),
        DgsExactOptionalProperty("smoothfac", "r", "Stored ElmSind field smoothfac", py_name="smoothfac", optional=True),
        DgsExactOptionalProperty("Lwidth", "r", "Stored ElmSind field Lwidth", py_name="Lwidth", optional=True),
        DgsExactOptionalProperty("PsiresA", "r", "Stored ElmSind field PsiresA", py_name="PsiresA", optional=True),
        DgsExactOptionalProperty("PsiresB", "r", "Stored ElmSind field PsiresB", py_name="PsiresB", optional=True),
        DgsExactOptionalProperty("PsiresC", "r", "Stored ElmSind field PsiresC", py_name="PsiresC", optional=True),
        DgsExactOptionalProperty("GPSlat", "r", "Stored ElmSind field GPSlat", py_name="GPSlat", optional=True),
        DgsExactOptionalProperty("GPSlon", "r", "Stored ElmSind field GPSlon", py_name="GPSlon", optional=True),
        DgsExactOptionalProperty("gnrl_modif", "i", "Stored ElmSind field gnrl_modif", py_name="gnrl_modif", optional=True),
        DgsExactOptionalProperty("appr_modif", "i", "Stored ElmSind field appr_modif", py_name="appr_modif", optional=True),
        DgsProperty("root_id", "p", "Stored ElmSind reference root_id", py_name="root_id", optional=True),
        DgsProperty("bus1", "p", "Stored ElmSind reference bus1", py_name="bus1", optional=True),
        DgsProperty("bus2", "p", "Stored ElmSind reference bus2", py_name="bus2", optional=True),
        DgsProperty("doc_id", "p", "Stored ElmSind reference doc_id", py_name="doc_id", optional=True),
        DgsProperty("pOwner", "p", "Stored ElmSind reference pOwner", py_name="pOwner", optional=True),
        DgsProperty("pOperator", "p", "Stored ElmSind reference pOperator", py_name="pOperator", optional=True),
        DgsProperty("pRating", "p", "Stored ElmSind reference pRating", py_name="pRating", optional=True),
        DgsProperty("fcharR", "p", "Stored ElmSind reference fcharR", py_name="fcharR", optional=True),
        DgsProperty("fcharL", "p", "Stored ElmSind reference fcharL", py_name="fcharL", optional=True),
        DgsProperty("fcharR0", "p", "Stored ElmSind reference fcharR0", py_name="fcharR0", optional=True),
        DgsProperty("fcharL0", "p", "Stored ElmSind reference fcharL0", py_name="fcharL0", optional=True),
        DgsProperty("pStoch", "p", "Stored ElmSind reference pStoch", py_name="pStoch", optional=True),
    ]

    def __init__(self):
        self.ID: str = ""
        self.OP: str = ""
        self.loc_name: str = ""
        self.for_name: str = ""
        self.fold_id: str = ""
        self.typ_id: str = ""

        self.ucn: float = 0.0
        self.Sn: float = 0.0
        self.Curn: float | None = None
        self.systp: int | None = None
        self.uk: float = 0.0
        self.ukr: float | None = None
        self.Pcu: float = 0.0
        self.Zd: float | None = None
        self.rrea: float | None = None
        self.xrea: float | None = None
        self.lrea: float | None = None
        self.R0toR1: float | None = None
        self.X0toX1: float | None = None
        self.Rin: float | None = None
        self.initial_resistance_column_declared: bool = False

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
        self.nphases: int | None = None
        self.constr: int | None = None
        self.appr_status: int | None = None
        self.iAstabint: int | None = None
        self.itrmt: int | None = None
        self.iFinalSlope: int | None = None
        self.ksat: int | None = None
        self.iLimb: int | None = None
        self.iInterPol: int | None = None
        self.iFit: int | None = None
        self.iHyster: int | None = None
        self.iResFlux: int | None = None
        self.emtLinSig: int | None = None
        self.iperfect: int | None = None
        self.maxload: float | None = None
        self.cknee: float | None = None
        self.psi0: float | None = None
        self.xmair: float | None = None
        self.smoothfac: float | None = None
        self.Lwidth: float | None = None
        self.PsiresA: float | None = None
        self.PsiresB: float | None = None
        self.PsiresC: float | None = None
        self.GPSlat: float | None = None
        self.GPSlon: float | None = None
        self.gnrl_modif: int | None = None
        self.appr_modif: int | None = None
        self.root_id: str | None = None
        self.bus1: str | None = None
        self.bus2: str | None = None
        self.doc_id: str | None = None
        self.pOwner: str | None = None
        self.pOperator: str | None = None
        self.pRating: str | None = None
        self.fcharR: str | None = None
        self.fcharL: str | None = None
        self.fcharR0: str | None = None
        self.fcharL0: str | None = None
        self.pStoch: str | None = None
        self.pfd_vectors: dict[str, list[float | None]] = dict()
        self.raw_pfd_payload: bytes | None = None
        self.desc: str | None = None
        self.cimRdfId: str | None = None

    @classmethod
    def parse_line(cls, line: str, header_map: dict[str, int]) -> "ElmSind":
        """Read the reactor and its saturation vectors.

        :param line: DGS data row.
        :param header_map: Column positions.
        :return: Parsed series reactor.
        """
        obj: ElmSind = super().parse_line(line, header_map)
        parts: list[str] = split_dgs_line(line)
        for name in obj.pfd_vector_names:
            if f"{name}:SIZEROW" in header_map:
                obj.pfd_vectors[name] = parse_dgs_bounded_float_vector(parts, header_map, name, len(header_map))
            else:
                pass
        return obj

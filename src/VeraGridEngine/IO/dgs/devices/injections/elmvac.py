# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsexactoptionalproperty import DgsExactOptionalProperty
from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty



from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement
from VeraGridEngine.IO.dgs.devices._parsing import dgs_get, parse_dgs_bounded_float_vector, parse_dgs_real_matrix, parse_dgs_size, split_dgs_line



class ElmVac(DGSElement):
    __slots__ = (
        "ID",
        "OP",
        "loc_name",
        "for_name",
        "fold_id",
        "outserv",
        "itype",
        "usetp",
        "phisetp",
        "R1",
        "X1",
        "R0",
        "X0",
        "R2",
        "X2",
        "Unom",
        "freq",
        "Kpf",
        "iAstabint",
        "iPossibleSlack",
        "iztreqz",
        "ifreq",
        "cospreld",
        "tdss",
        "tds",
        "contbar",
        "c_pmod",

        "Pload",
        "Qload",
        "Pgen",
        "Qgen",
        "Pzload",
        "Qzload",
        "nphase",
        "pfd_vectors",
        "pfd_matrices",
        "pfd_matrix_columns",
        "raw_pfd_payload",
        "desc", "cimRdfId", "root_id", "bus1", "fchardu", "fchardphi", "p_phictrl", "p_uctrl",
        "fcharR1", "fcharL1", "fcharR0", "fcharL0", "fcharR2", "fcharL2", "doc_id", "pOwner", "pOperator",
        "chr_name", "dat_src", "gnrl_modby", "sernum", "manuf", "commissionDate", "appr_modby",
        "iSchemeStatus", "iFreZ", "leadUinput", "leadUinputEMT", "leadFinput", "cosimModel", "cosimCtrlType",
        "constr", "appr_status", "iHmcType", "usetp2", "phisetp2", "usetp0", "phisetp0", "dudf", "dphidf",
        "Ksf", "curpreld", "Ikd", "GPSlat", "GPSlon", "R1s", "X1s", "Rext", "Xext", "phiSlackRef",
        "phiiniRef", "gnrl_modif", "appr_modif",
    )
    element_type = 'ElmVac'
    pfd_extra_vector_names = ("ifreqs", "u1_mag", "u1_phase", "u2_mag", "u2_phase", "u0_mag", "u0_phase", "umag_iec1", "ifreqs_iec2", "umag_iec2")
    pfd_extra_matrix_names = ("matZ",)
    properties_list = [
        DgsProperty('FID', 'a:40', 'DGS field FID (a:40)', py_name='ID'),
        DgsExactOptionalProperty("chr_name", "a:80", "Stored characteristic name", py_name="chr_name", optional=True),
        DgsExactOptionalProperty("dat_src", "a:80", "Stored data source", py_name="dat_src", optional=True),
        DgsExactOptionalProperty("gnrl_modby", "a:80", "Stored modifying user", py_name="gnrl_modby", optional=True),
        DgsExactOptionalProperty("sernum", "a:80", "Stored serial number", py_name="sernum", optional=True),
        DgsExactOptionalProperty("manuf", "a:80", "Stored manufacturer", py_name="manuf", optional=True),
        DgsExactOptionalProperty("commissionDate", "a:80", "Stored commissioning date", py_name="commissionDate", optional=True),
        DgsExactOptionalProperty("appr_modby", "a:80", "Stored approving user", py_name="appr_modby", optional=True),
        DgsExactOptionalProperty("iSchemeStatus", "i", "Stored scheme status", py_name="iSchemeStatus", optional=True),
        DgsExactOptionalProperty("iFreZ", "i", "Stored frequency impedance option", py_name="iFreZ", optional=True),
        DgsExactOptionalProperty("leadUinput", "i", "Stored voltage input option", py_name="leadUinput", optional=True),
        DgsExactOptionalProperty("leadUinputEMT", "i", "Stored EMT voltage input option", py_name="leadUinputEMT", optional=True),
        DgsExactOptionalProperty("leadFinput", "i", "Stored frequency input option", py_name="leadFinput", optional=True),
        DgsExactOptionalProperty("cosimModel", "i", "Stored co-simulation model", py_name="cosimModel", optional=True),
        DgsExactOptionalProperty("cosimCtrlType", "i", "Stored co-simulation control", py_name="cosimCtrlType", optional=True),
        DgsExactOptionalProperty("constr", "i", "Stored construction state", py_name="constr", optional=True),
        DgsExactOptionalProperty("appr_status", "i", "Stored approval status", py_name="appr_status", optional=True),
        DgsExactOptionalProperty("iHmcType", "i", "Stored harmonic model option", py_name="iHmcType", optional=True),
        DgsExactOptionalProperty("usetp2", "r", "Stored negative-sequence voltage", py_name="usetp2", optional=True),
        DgsExactOptionalProperty("phisetp2", "r", "Stored negative-sequence phase", py_name="phisetp2", optional=True),
        DgsExactOptionalProperty("usetp0", "r", "Stored zero-sequence voltage", py_name="usetp0", optional=True),
        DgsExactOptionalProperty("phisetp0", "r", "Stored zero-sequence phase", py_name="phisetp0", optional=True),
        DgsExactOptionalProperty("dudf", "r", "Stored voltage-frequency slope", py_name="dudf", optional=True),
        DgsExactOptionalProperty("dphidf", "r", "Stored phase-frequency slope", py_name="dphidf", optional=True),
        DgsExactOptionalProperty("Ksf", "r", "Stored frequency sensitivity", py_name="Ksf", optional=True),
        DgsExactOptionalProperty("curpreld", "r", "Stored preload current", py_name="curpreld", optional=True),
        DgsExactOptionalProperty("Ikd", "r", "Stored short-circuit current", py_name="Ikd", optional=True),
        DgsExactOptionalProperty("GPSlat", "r", "Stored latitude", py_name="GPSlat", optional=True),
        DgsExactOptionalProperty("GPSlon", "r", "Stored longitude", py_name="GPSlon", optional=True),
        DgsExactOptionalProperty("R1s", "r", "Stored resistance", py_name="R1s", optional=True),
        DgsExactOptionalProperty("X1s", "r", "Stored reactance", py_name="X1s", optional=True),
        DgsExactOptionalProperty("Rext", "r", "Stored external resistance", py_name="Rext", optional=True),
        DgsExactOptionalProperty("Xext", "r", "Stored external reactance", py_name="Xext", optional=True),
        DgsExactOptionalProperty("phiSlackRef", "r", "Stored slack angle reference", py_name="phiSlackRef", optional=True),
        DgsExactOptionalProperty("phiiniRef", "r", "Stored initial angle reference", py_name="phiiniRef", optional=True),
        DgsExactOptionalProperty("gnrl_modif", "i", "Stored modification timestamp", py_name="gnrl_modif", optional=True),
        DgsExactOptionalProperty("appr_modif", "i", "Stored approval timestamp", py_name="appr_modif", optional=True),
        DgsExactOptionalProperty("desc", "a:2048", "Stored description", py_name="desc", optional=True),
        DgsExactOptionalProperty("cimRdfId", "a:2048", "Stored CIM identifier", py_name="cimRdfId", optional=True),
        DgsProperty("root_id", "p", "Source root", py_name="root_id", optional=True),
        DgsProperty("bus1", "p", "Terminal cubicle", py_name="bus1", optional=True),
        DgsProperty("fchardu", "p", "Voltage characteristic", py_name="fchardu", optional=True),
        DgsProperty("fchardphi", "p", "Phase characteristic", py_name="fchardphi", optional=True),
        DgsProperty("p_phictrl", "p", "Phase controller", py_name="p_phictrl", optional=True),
        DgsProperty("p_uctrl", "p", "Voltage controller", py_name="p_uctrl", optional=True),
        DgsProperty("fcharR1", "p", "Positive-sequence resistance characteristic", py_name="fcharR1", optional=True),
        DgsProperty("fcharL1", "p", "Positive-sequence inductance characteristic", py_name="fcharL1", optional=True),
        DgsProperty("fcharR0", "p", "Zero-sequence resistance characteristic", py_name="fcharR0", optional=True),
        DgsProperty("fcharL0", "p", "Zero-sequence inductance characteristic", py_name="fcharL0", optional=True),
        DgsProperty("fcharR2", "p", "Negative-sequence resistance characteristic", py_name="fcharR2", optional=True),
        DgsProperty("fcharL2", "p", "Negative-sequence inductance characteristic", py_name="fcharL2", optional=True),
        DgsProperty("doc_id", "p", "Documentation", py_name="doc_id", optional=True),
        DgsProperty("pOwner", "p", "Owner", py_name="pOwner", optional=True),
        DgsProperty("pOperator", "p", "Operator", py_name="pOperator", optional=True),
        DgsProperty('OP', 'a:1', 'DGS field OP (a:1)', py_name='OP'),
        DgsProperty('loc_name', 'a:80', 'Name', py_name='loc_name'),
        DgsProperty('for_name', 'a:100', 'Foreign Key', py_name='for_name'),
        DgsProperty('fold_id', 'p', 'In Folder', py_name='fold_id'),

        DgsProperty('outserv', 'i', 'Out of Service', py_name='outserv'),
        DgsProperty('itype', 'i',
                    '0=Voltage Source, 1=Ideal RC-Source, 2=Ward Equivalent, 3=Extended Ward Equivalent',
                    py_name='itype'),

        DgsProperty('usetp', 'r', 'Internal positive-sequence voltage magnitude in p.u.', py_name='usetp'),
        DgsProperty('phisetp', 'r', 'Internal positive-sequence voltage angle in degrees', py_name='phisetp'),
        DgsProperty('R1', 'r', 'Positive-sequence resistance in ohms', py_name='R1'),
        DgsProperty('X1', 'r', 'Positive-sequence reactance in ohms', py_name='X1'),
        DgsProperty('R0', 'r', 'Zero-sequence resistance in ohms', py_name='R0'),
        DgsProperty('X0', 'r', 'Zero-sequence reactance in ohms', py_name='X0'),
        DgsProperty('R2', 'r', 'Negative-sequence resistance in ohms', py_name='R2'),
        DgsProperty('X2', 'r', 'Negative-sequence reactance in ohms', py_name='X2'),
        DgsProperty('Unom', 'r', 'Nominal line-to-line voltage in kV', py_name='Unom'),
        DgsProperty('freq', 'r', 'Nominal source frequency in Hz', py_name='freq'),
        DgsProperty('Kpf', 'r', 'Frequency control coefficient', py_name='Kpf'),
        DgsProperty('iAstabint', 'i', 'Automatic stability integration option', py_name='iAstabint'),
        DgsExactOptionalProperty('iPossibleSlack', 'i', 'Stored slack eligibility', py_name='iPossibleSlack', optional=True),
        DgsExactOptionalProperty('iztreqz', 'i', 'Stored impedance option', py_name='iztreqz', optional=True),
        DgsExactOptionalProperty('ifreq', 'r', 'Stored frequency setting', py_name='ifreq', optional=True),
        DgsExactOptionalProperty('cospreld', 'r', 'Stored preload power factor', py_name='cospreld', optional=True),
        DgsExactOptionalProperty('tdss', 'r', 'Stored subtransient time constant', py_name='tdss', optional=True),
        DgsExactOptionalProperty('tds', 'r', 'Stored transient time constant', py_name='tds', optional=True),
        DgsProperty('contbar', 'p', 'Controlled ElmTerm reference', py_name='contbar'),
        DgsProperty('c_pmod', 'p', 'Associated ElmComp reference', py_name='c_pmod'),

        DgsProperty('Pload', 'r', 'Constant P Load - Active Power in MW', py_name='Pload'),
        DgsProperty('Qload', 'r', 'Constant Q Load - Reactive Power in Mvar', py_name='Qload'),
        DgsProperty('Pgen', 'r', 'Generated Active Power in MW', py_name='Pgen'),
        DgsProperty('Qgen', 'r', 'Generated Reactive Power in Mvar', py_name='Qgen'),
        DgsProperty('Pzload', 'r', 'Constant Z Load - Active Power in MW', py_name='Pzload'),
        DgsProperty('Qzload', 'r', 'Constant Z Load - Reactive Power in Mvar', py_name='Qzload'),
        DgsProperty('nphase', 'i', 'Number of phases', py_name='nphase', optional=True),
    ]

    def __init__(self):
        self.ID: str = ""
        self.OP: str = ""
        self.loc_name: str = ""
        self.for_name: str = ""
        self.fold_id: str = ""

        self.outserv: int = 0
        self.itype: int = 0
        self.usetp: float = 1.0
        self.phisetp: float = 0.0
        self.R1: float = 0.0
        self.X1: float = 0.0
        self.R0: float = 0.0
        self.X0: float = 0.0
        self.R2: float = 0.0
        self.X2: float = 0.0
        self.Unom: float = 0.0
        self.freq: float = 0.0
        self.Kpf: float = 0.0
        self.iAstabint: int = 0
        self.iPossibleSlack: int | None = None
        self.iztreqz: int | None = None
        self.ifreq: float | None = None
        self.cospreld: float | None = None
        self.tdss: float | None = None
        self.tds: float | None = None
        self.contbar: str = ''
        self.c_pmod: str = ''


        self.Pload: float = 0.0
        self.Qload: float = 0.0
        self.Pgen: float = 0.0
        self.Qgen: float = 0.0
        self.Pzload: float = 0.0
        self.Qzload: float = 0.0
        self.nphase: int | None = None
        self.pfd_vectors: dict[str, list[float]] = dict()
        self.pfd_matrices: dict[str, list[list[float]]] = dict()
        self.pfd_matrix_columns: dict[str, int] = dict()
        self.raw_pfd_payload: bytes | None = None
        self.desc: str | None = None
        self.cimRdfId: str | None = None
        self.root_id: str | None = None
        self.bus1: str | None = None
        self.fchardu: str | None = None
        self.fchardphi: str | None = None
        self.p_phictrl: str | None = None
        self.p_uctrl: str | None = None
        self.fcharR1: str | None = None
        self.fcharL1: str | None = None
        self.fcharR0: str | None = None
        self.fcharL0: str | None = None
        self.fcharR2: str | None = None
        self.fcharL2: str | None = None
        self.doc_id: str | None = None
        self.pOwner: str | None = None
        self.pOperator: str | None = None
        self.chr_name: str | None = None
        self.dat_src: str | None = None
        self.gnrl_modby: str | None = None
        self.sernum: str | None = None
        self.manuf: str | None = None
        self.commissionDate: str | None = None
        self.appr_modby: str | None = None
        self.iSchemeStatus: int | None = None
        self.iFreZ: int | None = None
        self.leadUinput: int | None = None
        self.leadUinputEMT: int | None = None
        self.leadFinput: int | None = None
        self.cosimModel: int | None = None
        self.cosimCtrlType: int | None = None
        self.constr: int | None = None
        self.appr_status: int | None = None
        self.iHmcType: int | None = None
        self.usetp2: float | None = None
        self.phisetp2: float | None = None
        self.usetp0: float | None = None
        self.phisetp0: float | None = None
        self.dudf: float | None = None
        self.dphidf: float | None = None
        self.Ksf: float | None = None
        self.curpreld: float | None = None
        self.Ikd: float | None = None
        self.GPSlat: float | None = None
        self.GPSlon: float | None = None
        self.R1s: float | None = None
        self.X1s: float | None = None
        self.Rext: float | None = None
        self.Xext: float | None = None
        self.phiSlackRef: float | None = None
        self.phiiniRef: float | None = None
        self.gnrl_modif: int | None = None
        self.appr_modif: int | None = None

    @classmethod
    def parse_line(cls, line: str, header_map: dict[str, int]) -> "ElmVac":
        """Read voltage source vectors and matrix dimensions.

        :param line: DGS data row.
        :param header_map: Column names and positions.
        :return: Parsed voltage source.
        """
        obj: ElmVac = super().parse_line(line, header_map)
        parts: list[str] = split_dgs_line(line)
        for name in obj.pfd_extra_vector_names:
            if f"{name}:SIZEROW" in header_map:
                obj.pfd_vectors[name] = parse_dgs_bounded_float_vector(parts, header_map, name, len(header_map))
            else:
                pass
        for name in obj.pfd_extra_matrix_names:
            if f"{name}:SIZEROW" in header_map:
                obj.pfd_matrices[name] = parse_dgs_real_matrix(parts, header_map, name)
                rows: int = parse_dgs_size(dgs_get(parts, header_map, f"{name}:SIZEROW"))
                columns: int = parse_dgs_size(dgs_get(parts, header_map, f"{name}:SIZECOL"))
                if rows <= len(header_map) and columns <= len(header_map) and rows * columns <= len(header_map):
                    obj.pfd_matrix_columns[name] = columns
                else:
                    pass
            else:
                pass
        return obj

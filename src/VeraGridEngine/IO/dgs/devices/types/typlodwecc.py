# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty

from typing import Any, Dict, List, Tuple


from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement
from VeraGridEngine.IO.dgs.devices._parsing import dgs_get, parse_dgs_bounded_float_vector, split_dgs_line



class TypLodwecc(DGSElement):
    """PowerFactory TypLodwecc source settings."""

    __slots__ = ('ID', 'fold_id', 'loc_name', 'chr_name', 'for_name', 'dat_src', 'gnrl_modby', 'manuf', 'appr_modby', 'iSchemeStatus', 'Mtypa', 'Mtypb', 'Mtypc', 'Mtypd', 'i_csrc', 'i_pure', 'emtRLCSig', 'appr_status', 'MVA', 'Pmin', 'MVAfracmin', 'Xxf', 'Tfixhs', 'Tfixls', 'Tmin', 'Tmax', 'Step', 'Tdel', 'Ttap', 'Rcmp', 'Xcmp', 'Vldmin', 'PFs', 'P1e', 'P1c', 'P2e', 'P2c', 'Pfrq', 'Q1e', 'Q1c', 'Q2e', 'Q2c', 'Qfrq', 'V1min', 'PFel', 'Vd1', 'Vd2', 'frcel', 'LFma', 'LFmb', 'LFmc', 'LFmd', 'LFAdja', 'LFAdjb', 'LFAdjc', 'LFAdjd', 'kpu0', 'kpu1', 'kpu', 'kqu0', 'kqu1', 'kqu', 'aP', 'bP', 'aQ', 'bQ', 'pgrd', 'gnrl_modif', 'appr_modif', 'typemetadata_version', 'typemetadata_key', 'typemetadata_changeLog', 'desc', 'root_id', 'doc_id', 'motor3phA', 'motor1phA', 'motor3phB', 'motor1phB', 'motor3phC', 'motor1phC', 'motor3phD', 'motor1phD', 'TstallvecA', 'VstallvecA', 'TstallvecB', 'VstallvecB', 'TstallvecC', 'VstallvecC', 'TstallvecD', 'VstallvecD', 'raw_pfd_payload',)
    element_type = "TypLodwecc"
    pfd_field_kinds = [('loc_name', 200), ('chr_name', 200), ('for_name', 200), ('dat_src', 200), ('gnrl_modby', 200), ('manuf', 200), ('appr_modby', 200), ('iSchemeStatus', 101), ('Mtypa', 101), ('Mtypb', 101), ('Mtypc', 101), ('Mtypd', 101), ('i_csrc', 101), ('i_pure', 101), ('emtRLCSig', 101), ('appr_status', 101), ('MVA', 103), ('Pmin', 103), ('MVAfracmin', 103), ('Xxf', 103), ('Tfixhs', 103), ('Tfixls', 103), ('Tmin', 103), ('Tmax', 103), ('Step', 103), ('Tdel', 103), ('Ttap', 103), ('Rcmp', 103), ('Xcmp', 103), ('Vldmin', 103), ('PFs', 103), ('P1e', 103), ('P1c', 103), ('P2e', 103), ('P2c', 103), ('Pfrq', 103), ('Q1e', 103), ('Q1c', 103), ('Q2e', 103), ('Q2c', 103), ('Qfrq', 103), ('V1min', 103), ('PFel', 103), ('Vd1', 103), ('Vd2', 103), ('frcel', 103), ('LFma', 103), ('LFmb', 103), ('LFmc', 103), ('LFmd', 103), ('LFAdja', 103), ('LFAdjb', 103), ('LFAdjc', 103), ('LFAdjd', 103), ('kpu0', 103), ('kpu1', 103), ('kpu', 103), ('kqu0', 103), ('kqu1', 103), ('kqu', 103), ('aP', 103), ('bP', 103), ('aQ', 103), ('bQ', 103), ('pgrd', 103), ('gnrl_modif', 104), ('appr_modif', 104), ('motor3phA', 300), ('motor1phA', 300), ('motor3phB', 300), ('motor1phB', 300), ('motor3phC', 300), ('motor1phC', 300), ('motor3phD', 300), ('motor1phD', 300), ('TstallvecA', 300), ('VstallvecA', 300), ('TstallvecB', 300), ('VstallvecB', 300), ('TstallvecC', 300), ('VstallvecC', 300), ('TstallvecD', 300), ('VstallvecD', 300), ('typemetadata_version', 302), ('typemetadata_key', 302), ('typemetadata_changeLog', 302), ('desc', 302), ('dataExtBlob', 303), ('root_id', 400), ('fold_id', 400), ('doc_id', 400), ('charact', 500)]
    numeric_names = ('motor3phA', 'motor1phA', 'motor3phB', 'motor1phB', 'motor3phC', 'motor1phC', 'motor3phD', 'motor1phD', 'TstallvecA', 'VstallvecA', 'TstallvecB', 'VstallvecB', 'TstallvecC', 'VstallvecC', 'TstallvecD', 'VstallvecD')
    reference_names = ()
    properties_list = [
        DgsProperty("ID", "a:40", "ID", py_name="ID"),
        DgsProperty("fold_id", "p", "fold_id", py_name="fold_id"),
        DgsProperty("loc_name", "a:80", "loc_name", py_name="loc_name"),
        DgsProperty("chr_name", "a:40", "chr_name", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "for_name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "dat_src", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "gnrl_modby", py_name="gnrl_modby"),
        DgsProperty("manuf", "a:40", "manuf", py_name="manuf"),
        DgsProperty("appr_modby", "a:80", "appr_modby", py_name="appr_modby"),
        DgsProperty("iSchemeStatus", "i", "iSchemeStatus", py_name="iSchemeStatus"),
        DgsProperty("Mtypa", "i", "Mtypa", py_name="Mtypa"),
        DgsProperty("Mtypb", "i", "Mtypb", py_name="Mtypb"),
        DgsProperty("Mtypc", "i", "Mtypc", py_name="Mtypc"),
        DgsProperty("Mtypd", "i", "Mtypd", py_name="Mtypd"),
        DgsProperty("i_csrc", "i", "i_csrc", py_name="i_csrc"),
        DgsProperty("i_pure", "i", "i_pure", py_name="i_pure"),
        DgsProperty("emtRLCSig", "i", "emtRLCSig", py_name="emtRLCSig"),
        DgsProperty("appr_status", "i", "appr_status", py_name="appr_status"),
        DgsProperty("MVA", "r", "MVA", py_name="MVA"),
        DgsProperty("Pmin", "r", "Pmin", py_name="Pmin"),
        DgsProperty("MVAfracmin", "r", "MVAfracmin", py_name="MVAfracmin"),
        DgsProperty("Xxf", "r", "Xxf", py_name="Xxf"),
        DgsProperty("Tfixhs", "r", "Tfixhs", py_name="Tfixhs"),
        DgsProperty("Tfixls", "r", "Tfixls", py_name="Tfixls"),
        DgsProperty("Tmin", "r", "Tmin", py_name="Tmin"),
        DgsProperty("Tmax", "r", "Tmax", py_name="Tmax"),
        DgsProperty("Step", "r", "Step", py_name="Step"),
        DgsProperty("Tdel", "r", "Tdel", py_name="Tdel"),
        DgsProperty("Ttap", "r", "Ttap", py_name="Ttap"),
        DgsProperty("Rcmp", "r", "Rcmp", py_name="Rcmp"),
        DgsProperty("Xcmp", "r", "Xcmp", py_name="Xcmp"),
        DgsProperty("Vldmin", "r", "Vldmin", py_name="Vldmin"),
        DgsProperty("PFs", "r", "PFs", py_name="PFs"),
        DgsProperty("P1e", "r", "P1e", py_name="P1e"),
        DgsProperty("P1c", "r", "P1c", py_name="P1c"),
        DgsProperty("P2e", "r", "P2e", py_name="P2e"),
        DgsProperty("P2c", "r", "P2c", py_name="P2c"),
        DgsProperty("Pfrq", "r", "Pfrq", py_name="Pfrq"),
        DgsProperty("Q1e", "r", "Q1e", py_name="Q1e"),
        DgsProperty("Q1c", "r", "Q1c", py_name="Q1c"),
        DgsProperty("Q2e", "r", "Q2e", py_name="Q2e"),
        DgsProperty("Q2c", "r", "Q2c", py_name="Q2c"),
        DgsProperty("Qfrq", "r", "Qfrq", py_name="Qfrq"),
        DgsProperty("V1min", "r", "V1min", py_name="V1min"),
        DgsProperty("PFel", "r", "PFel", py_name="PFel"),
        DgsProperty("Vd1", "r", "Vd1", py_name="Vd1"),
        DgsProperty("Vd2", "r", "Vd2", py_name="Vd2"),
        DgsProperty("frcel", "r", "frcel", py_name="frcel"),
        DgsProperty("LFma", "r", "LFma", py_name="LFma"),
        DgsProperty("LFmb", "r", "LFmb", py_name="LFmb"),
        DgsProperty("LFmc", "r", "LFmc", py_name="LFmc"),
        DgsProperty("LFmd", "r", "LFmd", py_name="LFmd"),
        DgsProperty("LFAdja", "r", "LFAdja", py_name="LFAdja"),
        DgsProperty("LFAdjb", "r", "LFAdjb", py_name="LFAdjb"),
        DgsProperty("LFAdjc", "r", "LFAdjc", py_name="LFAdjc"),
        DgsProperty("LFAdjd", "r", "LFAdjd", py_name="LFAdjd"),
        DgsProperty("kpu0", "r", "kpu0", py_name="kpu0"),
        DgsProperty("kpu1", "r", "kpu1", py_name="kpu1"),
        DgsProperty("kpu", "r", "kpu", py_name="kpu"),
        DgsProperty("kqu0", "r", "kqu0", py_name="kqu0"),
        DgsProperty("kqu1", "r", "kqu1", py_name="kqu1"),
        DgsProperty("kqu", "r", "kqu", py_name="kqu"),
        DgsProperty("aP", "r", "aP", py_name="aP"),
        DgsProperty("bP", "r", "bP", py_name="bP"),
        DgsProperty("aQ", "r", "aQ", py_name="aQ"),
        DgsProperty("bQ", "r", "bQ", py_name="bQ"),
        DgsProperty("pgrd", "r", "pgrd", py_name="pgrd"),
        DgsProperty("gnrl_modif", "i", "gnrl_modif", py_name="gnrl_modif"),
        DgsProperty("appr_modif", "i", "appr_modif", py_name="appr_modif"),
        DgsProperty("typemetadata_version", "a:2048", "typemetadata_version", py_name="typemetadata_version"),
        DgsProperty("typemetadata_key", "a:2048", "typemetadata_key", py_name="typemetadata_key"),
        DgsProperty("typemetadata_changeLog", "a:2048", "typemetadata_changeLog", py_name="typemetadata_changeLog"),
        DgsProperty("desc", "a:2048", "desc", py_name="desc"),
        DgsProperty("root_id", "p", "root_id", py_name="root_id"),
        DgsProperty("doc_id", "p", "doc_id", py_name="doc_id"),
    ]

    def __init__(self) -> None:
        """Initialize source settings.

        :return: None.
        """
        self.ID: str = ""
        self.fold_id: str | None = None
        self.loc_name: str = ""
        self.chr_name: str = ""
        self.for_name: str = ""
        self.dat_src: str = ""
        self.gnrl_modby: str = ""
        self.manuf: str = ""
        self.appr_modby: str = ""
        self.iSchemeStatus: int = 0
        self.Mtypa: int = 0
        self.Mtypb: int = 0
        self.Mtypc: int = 0
        self.Mtypd: int = 0
        self.i_csrc: int = 0
        self.i_pure: int = 0
        self.emtRLCSig: int = 0
        self.appr_status: int = 0
        self.MVA: float = 0.0
        self.Pmin: float = 0.0
        self.MVAfracmin: float = 0.0
        self.Xxf: float = 0.0
        self.Tfixhs: float = 0.0
        self.Tfixls: float = 0.0
        self.Tmin: float = 0.0
        self.Tmax: float = 0.0
        self.Step: float = 0.0
        self.Tdel: float = 0.0
        self.Ttap: float = 0.0
        self.Rcmp: float = 0.0
        self.Xcmp: float = 0.0
        self.Vldmin: float = 0.0
        self.PFs: float = 0.0
        self.P1e: float = 0.0
        self.P1c: float = 0.0
        self.P2e: float = 0.0
        self.P2c: float = 0.0
        self.Pfrq: float = 0.0
        self.Q1e: float = 0.0
        self.Q1c: float = 0.0
        self.Q2e: float = 0.0
        self.Q2c: float = 0.0
        self.Qfrq: float = 0.0
        self.V1min: float = 0.0
        self.PFel: float = 0.0
        self.Vd1: float = 0.0
        self.Vd2: float = 0.0
        self.frcel: float = 0.0
        self.LFma: float = 0.0
        self.LFmb: float = 0.0
        self.LFmc: float = 0.0
        self.LFmd: float = 0.0
        self.LFAdja: float = 0.0
        self.LFAdjb: float = 0.0
        self.LFAdjc: float = 0.0
        self.LFAdjd: float = 0.0
        self.kpu0: float = 0.0
        self.kpu1: float = 0.0
        self.kpu: float = 0.0
        self.kqu0: float = 0.0
        self.kqu1: float = 0.0
        self.kqu: float = 0.0
        self.aP: float = 0.0
        self.bP: float = 0.0
        self.aQ: float = 0.0
        self.bQ: float = 0.0
        self.pgrd: float = 0.0
        self.gnrl_modif: int = 0
        self.appr_modif: int = 0
        self.typemetadata_version: str = ""
        self.typemetadata_key: str = ""
        self.typemetadata_changeLog: str = ""
        self.desc: str = ""
        self.root_id: str | None = None
        self.doc_id: str | None = None
        self.motor3phA: List[float | None] = list()
        self.motor1phA: List[float | None] = list()
        self.motor3phB: List[float | None] = list()
        self.motor1phB: List[float | None] = list()
        self.motor3phC: List[float | None] = list()
        self.motor1phC: List[float | None] = list()
        self.motor3phD: List[float | None] = list()
        self.motor1phD: List[float | None] = list()
        self.TstallvecA: List[float | None] = list()
        self.VstallvecA: List[float | None] = list()
        self.TstallvecB: List[float | None] = list()
        self.VstallvecB: List[float | None] = list()
        self.TstallvecC: List[float | None] = list()
        self.VstallvecC: List[float | None] = list()
        self.TstallvecD: List[float | None] = list()
        self.VstallvecD: List[float | None] = list()
        self.raw_pfd_payload: bytes | None = None

    def numeric_vectors(self) -> Tuple[List[float | None], ...]:
        """Return source vectors in field order.

        :return: Ordered source vectors.
        """
        return (self.motor3phA, self.motor1phA, self.motor3phB, self.motor1phB, self.motor3phC, self.motor1phC, self.motor3phD, self.motor1phD, self.TstallvecA, self.VstallvecA, self.TstallvecB, self.VstallvecB, self.TstallvecC, self.VstallvecC, self.TstallvecD, self.VstallvecD)

    def reference_vectors(self) -> Tuple[List[str | None], ...]:
        """Return source vectors in field order.

        :return: Ordered source vectors.
        """
        return ()

    @classmethod
    def parse_line(cls, line: str, header_map: dict[str, int]) -> TypLodwecc:
        """Read stored vectors and text.

        :param line: Complete DGS record.
        :param header_map: Column names and indices.
        :return: Parsed source object.
        """
        parts: List[str] = split_dgs_line(line)
        obj: TypLodwecc = super().parse_line(line, header_map)
        obj.motor3phA = parse_dgs_bounded_float_vector(parts, header_map, "motor3phA", len(header_map))
        obj.motor1phA = parse_dgs_bounded_float_vector(parts, header_map, "motor1phA", len(header_map))
        obj.motor3phB = parse_dgs_bounded_float_vector(parts, header_map, "motor3phB", len(header_map))
        obj.motor1phB = parse_dgs_bounded_float_vector(parts, header_map, "motor1phB", len(header_map))
        obj.motor3phC = parse_dgs_bounded_float_vector(parts, header_map, "motor3phC", len(header_map))
        obj.motor1phC = parse_dgs_bounded_float_vector(parts, header_map, "motor1phC", len(header_map))
        obj.motor3phD = parse_dgs_bounded_float_vector(parts, header_map, "motor3phD", len(header_map))
        obj.motor1phD = parse_dgs_bounded_float_vector(parts, header_map, "motor1phD", len(header_map))
        obj.TstallvecA = parse_dgs_bounded_float_vector(parts, header_map, "TstallvecA", len(header_map))
        obj.VstallvecA = parse_dgs_bounded_float_vector(parts, header_map, "VstallvecA", len(header_map))
        obj.TstallvecB = parse_dgs_bounded_float_vector(parts, header_map, "TstallvecB", len(header_map))
        obj.VstallvecB = parse_dgs_bounded_float_vector(parts, header_map, "VstallvecB", len(header_map))
        obj.TstallvecC = parse_dgs_bounded_float_vector(parts, header_map, "TstallvecC", len(header_map))
        obj.VstallvecC = parse_dgs_bounded_float_vector(parts, header_map, "VstallvecC", len(header_map))
        obj.TstallvecD = parse_dgs_bounded_float_vector(parts, header_map, "TstallvecD", len(header_map))
        obj.VstallvecD = parse_dgs_bounded_float_vector(parts, header_map, "VstallvecD", len(header_map))
        raw_typemetadata_version: str | None = dgs_get(parts, header_map, "typemetadata_version")
        if raw_typemetadata_version is not None and raw_typemetadata_version != "*":
            obj.typemetadata_version = raw_typemetadata_version
        else:
            pass
        raw_typemetadata_key: str | None = dgs_get(parts, header_map, "typemetadata_key")
        if raw_typemetadata_key is not None and raw_typemetadata_key != "*":
            obj.typemetadata_key = raw_typemetadata_key
        else:
            pass
        raw_typemetadata_changeLog: str | None = dgs_get(parts, header_map, "typemetadata_changeLog")
        if raw_typemetadata_changeLog is not None and raw_typemetadata_changeLog != "*":
            obj.typemetadata_changeLog = raw_typemetadata_changeLog
        else:
            pass
        raw_desc: str | None = dgs_get(parts, header_map, "desc")
        if raw_desc is not None and raw_desc != "*":
            obj.desc = raw_desc
        else:
            pass
        return obj

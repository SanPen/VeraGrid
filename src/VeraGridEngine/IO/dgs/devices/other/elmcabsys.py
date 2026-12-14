# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty

from typing import Any, Dict, List


from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement
from VeraGridEngine.IO.dgs.devices._parsing import parse_dgs_float_vector, parse_dgs_real_matrix, parse_dgs_reference_vector, parse_dgs_string_vector, split_dgs_line



class ElmCabsys(DGSElement):
    """PowerFactory cable system, its frequency data and line links."""

    __slots__ = (
        "ID",
        "fold_id",
        "loc_name",
        "chr_name",
        "for_name",
        "dat_src",
        "gnrl_modby",
        "appr_modby",
        "iSchemeStatus",
        "outserv",
        "appr_status",
        "i_dist",
        "c_dist",
        "c_lumped",
        "iterVFZ",
        "iterVFA",
        "polesVFZ",
        "polesVFA",
        "disp_mode",
        "disp_col",
        "disp_row",
        "disp_eig",
        "iopt_tem",
        "i_model",
        "strategy",
        "outputPoles",
        "dcCorr",
        "useDCcorr",
        "tuneDelays",
        "methodVFZ",
        "methodVFA",
        "passivity",
        "fd_model",
        "fd_fit",
        "useZorY",
        "internalDataLayout",
        "writeMats",
        "freqDepPiModel",
        "numStates",
        "modelPiSec",
        "fittingMethod",
        "numPiSec",
        "ftau",
        "fmin",
        "fmax",
        "maxErrVFY",
        "maxErrVFZ",
        "maxErrVFA",
        "stMarginZ",
        "stMarginA",
        "maxResPoleRatioZ",
        "maxResPoleRatioA",
        "gnrl_modif",
        "appr_modif",
        "root_id",
        "typ_id",
        "pRoute",
        "plines",
        "desc",
        "raw_pfd_payload",
        "dpolar",
        "pzs",
        "pys",
        "pa",
        "pTa",
        "polesZ_Re",
        "polesZ_Im",
        "resZ_Re",
        "resZ_Im",
        "polesY_Re",
        "polesY_Im",
        "resY_Re",
        "resY_Im",
        "polesA_Re",
        "polesA_Im",
        "resA_Re",
        "resA_Im",
        "delayIdx",
        "summandDelayIdx",
        "adcFR",
        "adc",
        "grpPoles",
        "dtmp",
        "tmat",
        "polesA",
        "zerosA",
        "Rsvec",
        "Lsvec",
    )
    element_type = "ElmCabsys"
    vector_names: tuple[str, ...] = ("dpolar", "pzs", "pys", "pa", "pTa", "polesZ_Re", "polesZ_Im",
                                     "resZ_Re", "resZ_Im", "polesY_Re", "polesY_Im", "resY_Re", "resY_Im",
                                     "polesA_Re", "polesA_Im", "resA_Re", "resA_Im", "delayIdx",
                                     "summandDelayIdx", "adcFR", "adc", "grpPoles", "dtmp")
    matrix_names: tuple[str, ...] = ('tmat', 'polesA', 'zerosA', 'Rsvec', 'Lsvec')
    properties_list = [
        DgsProperty("ID", "a:40", "Object identifier", py_name="ID"),
        DgsProperty("fold_id", "p", "Parent", py_name="fold_id"),
        DgsProperty("loc_name", "a:80", "PowerFactory field loc_name", py_name="loc_name"),
        DgsProperty("chr_name", "a:40", "PowerFactory field chr_name", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "PowerFactory field for_name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "PowerFactory field dat_src", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "PowerFactory field gnrl_modby", py_name="gnrl_modby"),
        DgsProperty("appr_modby", "a:80", "PowerFactory field appr_modby", py_name="appr_modby"),
        DgsProperty("iSchemeStatus", "i", "PowerFactory field iSchemeStatus", py_name="iSchemeStatus"),
        DgsProperty("outserv", "i", "PowerFactory field outserv", py_name="outserv"),
        DgsProperty("appr_status", "i", "PowerFactory field appr_status", py_name="appr_status"),
        DgsProperty("i_dist", "i", "PowerFactory field i_dist", py_name="i_dist"),
        DgsProperty("c_dist", "i", "PowerFactory field c_dist", py_name="c_dist"),
        DgsProperty("c_lumped", "i", "PowerFactory field c_lumped", py_name="c_lumped"),
        DgsProperty("iterVFZ", "i", "PowerFactory field iterVFZ", py_name="iterVFZ"),
        DgsProperty("iterVFA", "i", "PowerFactory field iterVFA", py_name="iterVFA"),
        DgsProperty("polesVFZ", "i", "PowerFactory field polesVFZ", py_name="polesVFZ"),
        DgsProperty("polesVFA", "i", "PowerFactory field polesVFA", py_name="polesVFA"),
        DgsProperty("disp_mode", "i", "PowerFactory field disp_mode", py_name="disp_mode"),
        DgsProperty("disp_col", "i", "PowerFactory field disp_col", py_name="disp_col"),
        DgsProperty("disp_row", "i", "PowerFactory field disp_row", py_name="disp_row"),
        DgsProperty("disp_eig", "i", "PowerFactory field disp_eig", py_name="disp_eig"),
        DgsProperty("iopt_tem", "i", "PowerFactory field iopt_tem", py_name="iopt_tem"),
        DgsProperty("i_model", "i", "PowerFactory field i_model", py_name="i_model"),
        DgsProperty("strategy", "i", "PowerFactory field strategy", py_name="strategy"),
        DgsProperty("outputPoles", "i", "PowerFactory field outputPoles", py_name="outputPoles"),
        DgsProperty("dcCorr", "i", "PowerFactory field dcCorr", py_name="dcCorr"),
        DgsProperty("useDCcorr", "i", "PowerFactory field useDCcorr", py_name="useDCcorr"),
        DgsProperty("tuneDelays", "i", "PowerFactory field tuneDelays", py_name="tuneDelays"),
        DgsProperty("methodVFZ", "i", "PowerFactory field methodVFZ", py_name="methodVFZ"),
        DgsProperty("methodVFA", "i", "PowerFactory field methodVFA", py_name="methodVFA"),
        DgsProperty("passivity", "i", "PowerFactory field passivity", py_name="passivity"),
        DgsProperty("fd_model", "i", "PowerFactory field fd_model", py_name="fd_model"),
        DgsProperty("fd_fit", "i", "PowerFactory field fd_fit", py_name="fd_fit"),
        DgsProperty("useZorY", "i", "PowerFactory field useZorY", py_name="useZorY"),
        DgsProperty("internalDataLayout", "i", "PowerFactory field internalDataLayout", py_name="internalDataLayout"),
        DgsProperty("writeMats", "i", "PowerFactory field writeMats", py_name="writeMats"),
        DgsProperty("freqDepPiModel", "i", "PowerFactory field freqDepPiModel", py_name="freqDepPiModel"),
        DgsProperty("numStates", "i", "PowerFactory field numStates", py_name="numStates"),
        DgsProperty("modelPiSec", "i", "PowerFactory field modelPiSec", py_name="modelPiSec"),
        DgsProperty("fittingMethod", "i", "PowerFactory field fittingMethod", py_name="fittingMethod"),
        DgsProperty("numPiSec", "i", "PowerFactory field numPiSec", py_name="numPiSec"),
        DgsProperty("ftau", "r", "PowerFactory field ftau", py_name="ftau"),
        DgsProperty("fmin", "r", "PowerFactory field fmin", py_name="fmin"),
        DgsProperty("fmax", "r", "PowerFactory field fmax", py_name="fmax"),
        DgsProperty("maxErrVFY", "r", "PowerFactory field maxErrVFY", py_name="maxErrVFY"),
        DgsProperty("maxErrVFZ", "r", "PowerFactory field maxErrVFZ", py_name="maxErrVFZ"),
        DgsProperty("maxErrVFA", "r", "PowerFactory field maxErrVFA", py_name="maxErrVFA"),
        DgsProperty("stMarginZ", "r", "PowerFactory field stMarginZ", py_name="stMarginZ"),
        DgsProperty("stMarginA", "r", "PowerFactory field stMarginA", py_name="stMarginA"),
        DgsProperty("maxResPoleRatioZ", "r", "PowerFactory field maxResPoleRatioZ", py_name="maxResPoleRatioZ"),
        DgsProperty("maxResPoleRatioA", "r", "PowerFactory field maxResPoleRatioA", py_name="maxResPoleRatioA"),
        DgsProperty("gnrl_modif", "i", "PowerFactory field gnrl_modif", py_name="gnrl_modif"),
        DgsProperty("appr_modif", "i", "PowerFactory field appr_modif", py_name="appr_modif"),
        DgsProperty("root_id", "p", "PowerFactory reference root_id", py_name="root_id"),
        DgsProperty("typ_id", "p", "PowerFactory reference typ_id", py_name="typ_id"),
        DgsProperty("pRoute", "p", "PowerFactory reference pRoute", py_name="pRoute"),
    ]

    def __init__(self) -> None:
        """Initialize cable-system fields.

        :return: None.
        """
        self.ID: str = ""
        self.fold_id: str | None = None
        self.loc_name: str = ""
        self.chr_name: str = ""
        self.for_name: str = ""
        self.dat_src: str = ""
        self.gnrl_modby: str = ""
        self.appr_modby: str = ""
        self.iSchemeStatus: int = 0
        self.outserv: int = 0
        self.appr_status: int = 0
        self.i_dist: int = 0
        self.c_dist: int = 0
        self.c_lumped: int = 0
        self.iterVFZ: int = 0
        self.iterVFA: int = 0
        self.polesVFZ: int = 0
        self.polesVFA: int = 0
        self.disp_mode: int = 0
        self.disp_col: int = 0
        self.disp_row: int = 0
        self.disp_eig: int = 0
        self.iopt_tem: int = 0
        self.i_model: int = 0
        self.strategy: int = 0
        self.outputPoles: int = 0
        self.dcCorr: int = 0
        self.useDCcorr: int = 0
        self.tuneDelays: int = 0
        self.methodVFZ: int = 0
        self.methodVFA: int = 0
        self.passivity: int = 0
        self.fd_model: int = 0
        self.fd_fit: int = 0
        self.useZorY: int = 0
        self.internalDataLayout: int = 0
        self.writeMats: int = 0
        self.freqDepPiModel: int = 0
        self.numStates: int = 0
        self.modelPiSec: int = 0
        self.fittingMethod: int = 0
        self.numPiSec: int = 0
        self.ftau: float = 0.0
        self.fmin: float = 0.0
        self.fmax: float = 0.0
        self.maxErrVFY: float = 0.0
        self.maxErrVFZ: float = 0.0
        self.maxErrVFA: float = 0.0
        self.stMarginZ: float = 0.0
        self.stMarginA: float = 0.0
        self.maxResPoleRatioZ: float = 0.0
        self.maxResPoleRatioA: float = 0.0
        self.gnrl_modif: int = 0
        self.appr_modif: int = 0
        self.root_id: str | None = None
        self.typ_id: str | None = None
        self.pRoute: str | None = None
        self.plines: List[str | None] = list()
        self.desc: str = ""
        self.raw_pfd_payload: bytes | None = None
        self.dpolar: List[float | None] = list()
        self.pzs: List[float | None] = list()
        self.pys: List[float | None] = list()
        self.pa: List[float | None] = list()
        self.pTa: List[float | None] = list()
        self.polesZ_Re: List[float | None] = list()
        self.polesZ_Im: List[float | None] = list()
        self.resZ_Re: List[float | None] = list()
        self.resZ_Im: List[float | None] = list()
        self.polesY_Re: List[float | None] = list()
        self.polesY_Im: List[float | None] = list()
        self.resY_Re: List[float | None] = list()
        self.resY_Im: List[float | None] = list()
        self.polesA_Re: List[float | None] = list()
        self.polesA_Im: List[float | None] = list()
        self.resA_Re: List[float | None] = list()
        self.resA_Im: List[float | None] = list()
        self.delayIdx: List[float | None] = list()
        self.summandDelayIdx: List[float | None] = list()
        self.adcFR: List[float | None] = list()
        self.adc: List[float | None] = list()
        self.grpPoles: List[float | None] = list()
        self.dtmp: List[float | None] = list()
        self.tmat: List[List[float | None]] = list()
        self.polesA: List[List[float | None]] = list()
        self.zerosA: List[List[float | None]] = list()
        self.Rsvec: List[List[float | None]] = list()
        self.Lsvec: List[List[float | None]] = list()

    def vectors(self) -> tuple[List[float | None], ...]:
        """Return the named numeric vectors in their DGS order.

        :return: Numeric vectors.
        """
        return (self.dpolar, self.pzs, self.pys, self.pa, self.pTa, self.polesZ_Re, self.polesZ_Im,
                self.resZ_Re, self.resZ_Im, self.polesY_Re, self.polesY_Im, self.resY_Re, self.resY_Im,
                self.polesA_Re, self.polesA_Im, self.resA_Re, self.resA_Im, self.delayIdx, self.summandDelayIdx,
                self.adcFR, self.adc, self.grpPoles, self.dtmp)

    def matrices(self) -> tuple[List[List[float | None]], ...]:
        """Return the named numeric matrices in their DGS order.

        :return: Numeric matrices.
        """
        return (self.tmat, self.polesA, self.zerosA, self.Rsvec, self.Lsvec)

    @classmethod
    def parse_line(cls, line: str, header_map: dict[str, int]) -> ElmCabsys:
        """Read cable-system vectors, matrices and connected lines.

        :param line: Complete DGS record.
        :param header_map: Column names and indices.
        :return: Parsed cable system.
        """
        parts: List[str] = split_dgs_line(line)
        obj: ElmCabsys = super().parse_line(line, header_map)
        obj.dpolar = parse_dgs_float_vector(parts, header_map, "dpolar")
        obj.pzs = parse_dgs_float_vector(parts, header_map, "pzs")
        obj.pys = parse_dgs_float_vector(parts, header_map, "pys")
        obj.pa = parse_dgs_float_vector(parts, header_map, "pa")
        obj.pTa = parse_dgs_float_vector(parts, header_map, "pTa")
        obj.polesZ_Re = parse_dgs_float_vector(parts, header_map, "polesZ_Re")
        obj.polesZ_Im = parse_dgs_float_vector(parts, header_map, "polesZ_Im")
        obj.resZ_Re = parse_dgs_float_vector(parts, header_map, "resZ_Re")
        obj.resZ_Im = parse_dgs_float_vector(parts, header_map, "resZ_Im")
        obj.polesY_Re = parse_dgs_float_vector(parts, header_map, "polesY_Re")
        obj.polesY_Im = parse_dgs_float_vector(parts, header_map, "polesY_Im")
        obj.resY_Re = parse_dgs_float_vector(parts, header_map, "resY_Re")
        obj.resY_Im = parse_dgs_float_vector(parts, header_map, "resY_Im")
        obj.polesA_Re = parse_dgs_float_vector(parts, header_map, "polesA_Re")
        obj.polesA_Im = parse_dgs_float_vector(parts, header_map, "polesA_Im")
        obj.resA_Re = parse_dgs_float_vector(parts, header_map, "resA_Re")
        obj.resA_Im = parse_dgs_float_vector(parts, header_map, "resA_Im")
        obj.delayIdx = parse_dgs_float_vector(parts, header_map, "delayIdx")
        obj.summandDelayIdx = parse_dgs_float_vector(parts, header_map, "summandDelayIdx")
        obj.adcFR = parse_dgs_float_vector(parts, header_map, "adcFR")
        obj.adc = parse_dgs_float_vector(parts, header_map, "adc")
        obj.grpPoles = parse_dgs_float_vector(parts, header_map, "grpPoles")
        obj.dtmp = parse_dgs_float_vector(parts, header_map, "dtmp")
        obj.tmat = parse_dgs_real_matrix(parts, header_map, "tmat")
        obj.polesA = parse_dgs_real_matrix(parts, header_map, "polesA")
        obj.zerosA = parse_dgs_real_matrix(parts, header_map, "zerosA")
        obj.Rsvec = parse_dgs_real_matrix(parts, header_map, "Rsvec")
        obj.Lsvec = parse_dgs_real_matrix(parts, header_map, "Lsvec")
        obj.plines = parse_dgs_reference_vector(parts, header_map, "plines")
        obj.desc = parse_dgs_string_vector(parts, header_map, "desc") or ""
        return obj

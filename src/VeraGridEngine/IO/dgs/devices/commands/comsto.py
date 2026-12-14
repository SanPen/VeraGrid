# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty

from typing import Any, Dict, List, Tuple


from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement
from VeraGridEngine.IO.dgs.devices._parsing import parse_dgs_bounded_float_vector, parse_dgs_reference_vector, split_dgs_line



class ComSto(DGSElement):
    """PowerFactory ComSto source settings."""

    __slots__ = ('ID', 'fold_id', 'loc_name', 'chr_name', 'for_name', 'dat_src', 'gnrl_modby', 'addoptions', 'iSchemeStatus', 'method', 'seedingType', 'stopStdLen', 'storeSampleExeRes', 'addAllToSampleExeRes', 'generateAlwaysNewFolder', 'considerCorrelations', 'outputType', 'sampleInitType', 'alwaysResetCalc', 'writeResSamples', 'writeResStats', 'rndValApplType', 'order', 'gnrl_modif', 'numSamples', 'seed', 'minNumSamples', 'root_id', 'comAnalysed', 'comAnalysed2', 'resStats', 'resSamples', 'folderSampleExeRes', 'stopEstNiv', 'stopEstThr', 'stopStdThr', 'tmpVals', 'est', 'estSp', 'mon', 'stopEstMon', 'stopStdMon', 'stopStdEst', 'raw_pfd_payload',)
    element_type = "ComSto"
    pfd_field_kinds = [('loc_name', 200), ('chr_name', 200), ('for_name', 200), ('dat_src', 200), ('gnrl_modby', 200), ('addoptions', 200), ('iSchemeStatus', 101), ('method', 101), ('seedingType', 101), ('stopStdLen', 101), ('storeSampleExeRes', 101), ('addAllToSampleExeRes', 101), ('generateAlwaysNewFolder', 101), ('considerCorrelations', 101), ('outputType', 101), ('sampleInitType', 101), ('alwaysResetCalc', 101), ('writeResSamples', 101), ('writeResStats', 101), ('rndValApplType', 101), ('order', 102), ('gnrl_modif', 104), ('numSamples', 104), ('seed', 104), ('minNumSamples', 104), ('stopEstNiv', 300), ('stopEstThr', 300), ('stopStdThr', 300), ('tmpVals', 300), ('dataExtBlob', 303), ('root_id', 400), ('fold_id', 400), ('comAnalysed', 400), ('comAnalysed2', 400), ('resStats', 400), ('resSamples', 400), ('folderSampleExeRes', 400), ('est', 401), ('estSp', 401), ('mon', 401), ('stopEstMon', 401), ('stopStdMon', 401), ('stopStdEst', 401), ('charact', 500), ('contents', 500)]
    numeric_names = ('stopEstNiv', 'stopEstThr', 'stopStdThr', 'tmpVals')
    reference_names = ('est', 'estSp', 'mon', 'stopEstMon', 'stopStdMon', 'stopStdEst')
    properties_list = [
        DgsProperty("ID", "a:40", "ID", py_name="ID"),
        DgsProperty("fold_id", "p", "fold_id", py_name="fold_id"),
        DgsProperty("loc_name", "a:80", "loc_name", py_name="loc_name"),
        DgsProperty("chr_name", "a:40", "chr_name", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "for_name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "dat_src", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "gnrl_modby", py_name="gnrl_modby"),
        DgsProperty("addoptions", "a:512", "addoptions", py_name="addoptions"),
        DgsProperty("iSchemeStatus", "i", "iSchemeStatus", py_name="iSchemeStatus"),
        DgsProperty("method", "i", "method", py_name="method"),
        DgsProperty("seedingType", "i", "seedingType", py_name="seedingType"),
        DgsProperty("stopStdLen", "i", "stopStdLen", py_name="stopStdLen"),
        DgsProperty("storeSampleExeRes", "i", "storeSampleExeRes", py_name="storeSampleExeRes"),
        DgsProperty("addAllToSampleExeRes", "i", "addAllToSampleExeRes", py_name="addAllToSampleExeRes"),
        DgsProperty("generateAlwaysNewFolder", "i", "generateAlwaysNewFolder", py_name="generateAlwaysNewFolder"),
        DgsProperty("considerCorrelations", "i", "considerCorrelations", py_name="considerCorrelations"),
        DgsProperty("outputType", "i", "outputType", py_name="outputType"),
        DgsProperty("sampleInitType", "i", "sampleInitType", py_name="sampleInitType"),
        DgsProperty("alwaysResetCalc", "i", "alwaysResetCalc", py_name="alwaysResetCalc"),
        DgsProperty("writeResSamples", "i", "writeResSamples", py_name="writeResSamples"),
        DgsProperty("writeResStats", "i", "writeResStats", py_name="writeResStats"),
        DgsProperty("rndValApplType", "i", "rndValApplType", py_name="rndValApplType"),
        DgsProperty("order", "r", "order", py_name="order"),
        DgsProperty("gnrl_modif", "i", "gnrl_modif", py_name="gnrl_modif"),
        DgsProperty("numSamples", "i", "numSamples", py_name="numSamples"),
        DgsProperty("seed", "i", "seed", py_name="seed"),
        DgsProperty("minNumSamples", "i", "minNumSamples", py_name="minNumSamples"),
        DgsProperty("root_id", "p", "root_id", py_name="root_id"),
        DgsProperty("comAnalysed", "p", "comAnalysed", py_name="comAnalysed"),
        DgsProperty("comAnalysed2", "p", "comAnalysed2", py_name="comAnalysed2"),
        DgsProperty("resStats", "p", "resStats", py_name="resStats"),
        DgsProperty("resSamples", "p", "resSamples", py_name="resSamples"),
        DgsProperty("folderSampleExeRes", "p", "folderSampleExeRes", py_name="folderSampleExeRes"),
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
        self.addoptions: str = ""
        self.iSchemeStatus: int = 0
        self.method: int = 0
        self.seedingType: int = 0
        self.stopStdLen: int = 0
        self.storeSampleExeRes: int = 0
        self.addAllToSampleExeRes: int = 0
        self.generateAlwaysNewFolder: int = 0
        self.considerCorrelations: int = 0
        self.outputType: int = 0
        self.sampleInitType: int = 0
        self.alwaysResetCalc: int = 0
        self.writeResSamples: int = 0
        self.writeResStats: int = 0
        self.rndValApplType: int = 0
        self.order: float = 0.0
        self.gnrl_modif: int = 0
        self.numSamples: int = 0
        self.seed: int = 0
        self.minNumSamples: int = 0
        self.root_id: str | None = None
        self.comAnalysed: str | None = None
        self.comAnalysed2: str | None = None
        self.resStats: str | None = None
        self.resSamples: str | None = None
        self.folderSampleExeRes: str | None = None
        self.stopEstNiv: List[float | None] = list()
        self.stopEstThr: List[float | None] = list()
        self.stopStdThr: List[float | None] = list()
        self.tmpVals: List[float | None] = list()
        self.est: List[str | None] = list()
        self.estSp: List[str | None] = list()
        self.mon: List[str | None] = list()
        self.stopEstMon: List[str | None] = list()
        self.stopStdMon: List[str | None] = list()
        self.stopStdEst: List[str | None] = list()
        self.raw_pfd_payload: bytes | None = None

    def numeric_vectors(self) -> Tuple[List[float | None], ...]:
        """Return source vectors in field order.

        :return: Ordered source vectors.
        """
        return (self.stopEstNiv, self.stopEstThr, self.stopStdThr, self.tmpVals)

    def reference_vectors(self) -> Tuple[List[str | None], ...]:
        """Return source vectors in field order.

        :return: Ordered source vectors.
        """
        return (self.est, self.estSp, self.mon, self.stopEstMon, self.stopStdMon, self.stopStdEst)

    @classmethod
    def parse_line(cls, line: str, header_map: dict[str, int]) -> ComSto:
        """Read stored vectors and text.

        :param line: Complete DGS record.
        :param header_map: Column names and indices.
        :return: Parsed source object.
        """
        parts: List[str] = split_dgs_line(line)
        obj: ComSto = super().parse_line(line, header_map)
        obj.stopEstNiv = parse_dgs_bounded_float_vector(parts, header_map, "stopEstNiv", len(header_map))
        obj.stopEstThr = parse_dgs_bounded_float_vector(parts, header_map, "stopEstThr", len(header_map))
        obj.stopStdThr = parse_dgs_bounded_float_vector(parts, header_map, "stopStdThr", len(header_map))
        obj.tmpVals = parse_dgs_bounded_float_vector(parts, header_map, "tmpVals", len(header_map))
        obj.est = parse_dgs_reference_vector(parts, header_map, "est")
        obj.estSp = parse_dgs_reference_vector(parts, header_map, "estSp")
        obj.mon = parse_dgs_reference_vector(parts, header_map, "mon")
        obj.stopEstMon = parse_dgs_reference_vector(parts, header_map, "stopEstMon")
        obj.stopStdMon = parse_dgs_reference_vector(parts, header_map, "stopStdMon")
        obj.stopStdEst = parse_dgs_reference_vector(parts, header_map, "stopStdEst")
        return obj

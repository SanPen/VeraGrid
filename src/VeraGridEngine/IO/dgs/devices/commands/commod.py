# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty

from typing import Any, Dict, List


from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement
from VeraGridEngine.IO.dgs.devices._parsing import dgs_get, split_dgs_line



class ComMod(DGSElement):
    """PowerFactory ComMod analysis settings."""

    __slots__ = ('ID', 'fold_id', 'loc_name', 'chr_name', 'for_name', 'dat_src', 'gnrl_modby', 'addoptions', 'iSchemeStatus', 'iopt_met', 'initMode', 'i_nr', 'iopt_which', 'iopt_noevec', 'iSparse', 'iExtra', 'iGnrlMode', 'iQRorQZ', 'useBalancing', 'MP_alg', 'iRight', 'iLeft', 'iPart', 'repBufferAndExtDll', 'repConstantStates', 'outputType', 'isRecOscModesOnly', 'isRecUnstabModesOnly', 'isRecMinReal', 'isRecMaxReal', 'isRecMinImag', 'isRecMaxImag', 'isRecMinMagn', 'isRecMaxMagn', 'isRecMinDampRat', 'isRecMaxDampRat', 'isShowFilteredEvals', 'iChkEVecs', 'iSysMatsMatl', 'iEValMatl', 'iLEVMatl', 'iREVMatl', 'iPartMatl', 'isWriteSimEigenElmRes', 'order', 'shiftr', 'shifti', 'errsm', 'erreq', 'tol', 'epsIdent', 'minReal', 'maxReal', 'minImag', 'maxImag', 'ignoreBelow', 'ignoreAbove', 'minDampRat', 'maxDampRat', 'stepSizeSim', 'periodLengthSim', 'gnrl_modif', 'dirMatl', 'root_id', 'ResultFile', 'pInitCond', 'resultsSimEigen', "raw_pfd_payload")
    element_type = "ComMod"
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
        DgsProperty("iopt_met", "i", "iopt_met", py_name="iopt_met"),
        DgsProperty("initMode", "i", "initMode", py_name="initMode"),
        DgsProperty("i_nr", "i", "i_nr", py_name="i_nr"),
        DgsProperty("iopt_which", "i", "iopt_which", py_name="iopt_which"),
        DgsProperty("iopt_noevec", "i", "iopt_noevec", py_name="iopt_noevec"),
        DgsProperty("iSparse", "i", "iSparse", py_name="iSparse"),
        DgsProperty("iExtra", "i", "iExtra", py_name="iExtra"),
        DgsProperty("iGnrlMode", "i", "iGnrlMode", py_name="iGnrlMode"),
        DgsProperty("iQRorQZ", "i", "iQRorQZ", py_name="iQRorQZ"),
        DgsProperty("useBalancing", "i", "useBalancing", py_name="useBalancing"),
        DgsProperty("MP_alg", "i", "MP_alg", py_name="MP_alg"),
        DgsProperty("iRight", "i", "iRight", py_name="iRight"),
        DgsProperty("iLeft", "i", "iLeft", py_name="iLeft"),
        DgsProperty("iPart", "i", "iPart", py_name="iPart"),
        DgsProperty("repBufferAndExtDll", "i", "repBufferAndExtDll", py_name="repBufferAndExtDll"),
        DgsProperty("repConstantStates", "i", "repConstantStates", py_name="repConstantStates"),
        DgsProperty("outputType", "i", "outputType", py_name="outputType"),
        DgsProperty("isRecOscModesOnly", "i", "isRecOscModesOnly", py_name="isRecOscModesOnly"),
        DgsProperty("isRecUnstabModesOnly", "i", "isRecUnstabModesOnly", py_name="isRecUnstabModesOnly"),
        DgsProperty("isRecMinReal", "i", "isRecMinReal", py_name="isRecMinReal"),
        DgsProperty("isRecMaxReal", "i", "isRecMaxReal", py_name="isRecMaxReal"),
        DgsProperty("isRecMinImag", "i", "isRecMinImag", py_name="isRecMinImag"),
        DgsProperty("isRecMaxImag", "i", "isRecMaxImag", py_name="isRecMaxImag"),
        DgsProperty("isRecMinMagn", "i", "isRecMinMagn", py_name="isRecMinMagn"),
        DgsProperty("isRecMaxMagn", "i", "isRecMaxMagn", py_name="isRecMaxMagn"),
        DgsProperty("isRecMinDampRat", "i", "isRecMinDampRat", py_name="isRecMinDampRat"),
        DgsProperty("isRecMaxDampRat", "i", "isRecMaxDampRat", py_name="isRecMaxDampRat"),
        DgsProperty("isShowFilteredEvals", "i", "isShowFilteredEvals", py_name="isShowFilteredEvals"),
        DgsProperty("iChkEVecs", "i", "iChkEVecs", py_name="iChkEVecs"),
        DgsProperty("iSysMatsMatl", "i", "iSysMatsMatl", py_name="iSysMatsMatl"),
        DgsProperty("iEValMatl", "i", "iEValMatl", py_name="iEValMatl"),
        DgsProperty("iLEVMatl", "i", "iLEVMatl", py_name="iLEVMatl"),
        DgsProperty("iREVMatl", "i", "iREVMatl", py_name="iREVMatl"),
        DgsProperty("iPartMatl", "i", "iPartMatl", py_name="iPartMatl"),
        DgsProperty("isWriteSimEigenElmRes", "i", "isWriteSimEigenElmRes", py_name="isWriteSimEigenElmRes"),
        DgsProperty("order", "r", "order", py_name="order"),
        DgsProperty("shiftr", "r", "shiftr", py_name="shiftr"),
        DgsProperty("shifti", "r", "shifti", py_name="shifti"),
        DgsProperty("errsm", "r", "errsm", py_name="errsm"),
        DgsProperty("erreq", "r", "erreq", py_name="erreq"),
        DgsProperty("tol", "r", "tol", py_name="tol"),
        DgsProperty("epsIdent", "r", "epsIdent", py_name="epsIdent"),
        DgsProperty("minReal", "r", "minReal", py_name="minReal"),
        DgsProperty("maxReal", "r", "maxReal", py_name="maxReal"),
        DgsProperty("minImag", "r", "minImag", py_name="minImag"),
        DgsProperty("maxImag", "r", "maxImag", py_name="maxImag"),
        DgsProperty("ignoreBelow", "r", "ignoreBelow", py_name="ignoreBelow"),
        DgsProperty("ignoreAbove", "r", "ignoreAbove", py_name="ignoreAbove"),
        DgsProperty("minDampRat", "r", "minDampRat", py_name="minDampRat"),
        DgsProperty("maxDampRat", "r", "maxDampRat", py_name="maxDampRat"),
        DgsProperty("stepSizeSim", "r", "stepSizeSim", py_name="stepSizeSim"),
        DgsProperty("periodLengthSim", "r", "periodLengthSim", py_name="periodLengthSim"),
        DgsProperty("gnrl_modif", "i", "gnrl_modif", py_name="gnrl_modif"),
        DgsProperty("dirMatl", "a:2048", "dirMatl", py_name="dirMatl"),
        DgsProperty("root_id", "p", "root_id", py_name="root_id"),
        DgsProperty("ResultFile", "p", "ResultFile", py_name="ResultFile"),
        DgsProperty("pInitCond", "p", "pInitCond", py_name="pInitCond"),
        DgsProperty("resultsSimEigen", "p", "resultsSimEigen", py_name="resultsSimEigen"),
    ]

    def __init__(self) -> None:
        """Initialize analysis settings.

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
        self.iopt_met: int = 0
        self.initMode: int = 0
        self.i_nr: int = 0
        self.iopt_which: int = 0
        self.iopt_noevec: int = 0
        self.iSparse: int = 0
        self.iExtra: int = 0
        self.iGnrlMode: int = 0
        self.iQRorQZ: int = 0
        self.useBalancing: int = 0
        self.MP_alg: int = 0
        self.iRight: int = 0
        self.iLeft: int = 0
        self.iPart: int = 0
        self.repBufferAndExtDll: int = 0
        self.repConstantStates: int = 0
        self.outputType: int = 0
        self.isRecOscModesOnly: int = 0
        self.isRecUnstabModesOnly: int = 0
        self.isRecMinReal: int = 0
        self.isRecMaxReal: int = 0
        self.isRecMinImag: int = 0
        self.isRecMaxImag: int = 0
        self.isRecMinMagn: int = 0
        self.isRecMaxMagn: int = 0
        self.isRecMinDampRat: int = 0
        self.isRecMaxDampRat: int = 0
        self.isShowFilteredEvals: int = 0
        self.iChkEVecs: int = 0
        self.iSysMatsMatl: int = 0
        self.iEValMatl: int = 0
        self.iLEVMatl: int = 0
        self.iREVMatl: int = 0
        self.iPartMatl: int = 0
        self.isWriteSimEigenElmRes: int = 0
        self.order: float = 0.0
        self.shiftr: float = 0.0
        self.shifti: float = 0.0
        self.errsm: float = 0.0
        self.erreq: float = 0.0
        self.tol: float = 0.0
        self.epsIdent: float = 0.0
        self.minReal: float = 0.0
        self.maxReal: float = 0.0
        self.minImag: float = 0.0
        self.maxImag: float = 0.0
        self.ignoreBelow: float = 0.0
        self.ignoreAbove: float = 0.0
        self.minDampRat: float = 0.0
        self.maxDampRat: float = 0.0
        self.stepSizeSim: float = 0.0
        self.periodLengthSim: float = 0.0
        self.gnrl_modif: int = 0
        self.dirMatl: str = ""
        self.root_id: str | None = None
        self.ResultFile: str | None = None
        self.pInitCond: str | None = None
        self.resultsSimEigen: str | None = None
        self.raw_pfd_payload: bytes | None = None

    @classmethod
    def parse_line(cls, line: str, header_map: dict[str, int]) -> ComMod:
        """Read source vectors or file paths.

        :param line: Complete DGS record.
        :param header_map: Column names and indices.
        :return: Parsed analysis command.
        """
        parts: List[str] = split_dgs_line(line)
        obj: ComMod = super().parse_line(line, header_map)
        raw_path: str | None = dgs_get(parts, header_map, "dirMatl")
        if raw_path is not None and raw_path != "*":
            obj.dirMatl = raw_path
        else:
            pass
        return obj

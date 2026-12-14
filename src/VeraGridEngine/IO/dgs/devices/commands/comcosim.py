# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty

from typing import Any, Dict, List, Tuple


from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement
from VeraGridEngine.IO.dgs.devices._parsing import parse_dgs_reference_vector, split_dgs_line



class ComCosim(DGSElement):
    """PowerFactory ComCosim co-simulation settings."""

    __slots__ = ('ID', 'fold_id', 'loc_name', 'chr_name', 'for_name', 'dat_src', 'gnrl_modby', 'addoptions', 'encryptionKey', 'iSchemeStatus', 'task', 'iopt_type', 'iopt_mde', 'loadLdf', 'remoteRepr', 'equivalentType', 'convertEmtStable', 'eqEmtMethod', 'eqImpAdjustment', 'capParallel', 'useVacTheveninEquivalents', 'writeEquivalentDataToFile', 'nRegions', 'configDistr', 'onlyDistr', 'bdyExclusionEvt', 'seedingType', 'nodeWghtMeth', 'edgeWghtMeth', 'partMeth', 'iOnlinePlot', 'iShowSlaveMsg', 'iReuseSlave', 'iopt_transf', 'caseNum', 'iopt_comm', 'iopt_sentin', 'iopt_rcvin', 'iopt_setting', 'agentPort', 'cosimLoggerOn', 'iPredExp', 'order', 'data_timeout', 'data_buffer', 'dtpar', 'tstart', 'damp', 'maxImpedanceThrSrc', 'gnrl_modif', 'partSeed', 'root_id', 'results', 'slackLocation', 'bdyExclusionUser', 'tempSetting', 'pBounds', 'pComInc', 'pBound1', 'pBound2', 'pCoup', 'pTrSetting', 'elmcosim', 'cosimset', 'keepLdfMeth', 'doNotExeInc', "raw_pfd_payload")
    element_type = "ComCosim"
    numeric_names = ()
    reference_names = ('pBounds', 'pComInc', 'pBound1', 'pBound2', 'pCoup', 'pTrSetting', 'elmcosim', 'cosimset')
    properties_list = [
        DgsProperty("ID", "a:40", "ID", py_name="ID"),
        DgsProperty("fold_id", "p", "fold_id", py_name="fold_id"),
        DgsProperty("loc_name", "a:80", "loc_name", py_name="loc_name"),
        DgsProperty("chr_name", "a:40", "chr_name", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "for_name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "dat_src", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "gnrl_modby", py_name="gnrl_modby"),
        DgsProperty("addoptions", "a:512", "addoptions", py_name="addoptions"),
        DgsProperty("encryptionKey", "a:128", "encryptionKey", py_name="encryptionKey"),
        DgsProperty("iSchemeStatus", "i", "iSchemeStatus", py_name="iSchemeStatus"),
        DgsProperty("keepLdfMeth", "i", "keepLdfMeth", py_name="keepLdfMeth", optional=True),
        DgsProperty("doNotExeInc", "i", "doNotExeInc", py_name="doNotExeInc", optional=True),
        DgsProperty("task", "i", "task", py_name="task"),
        DgsProperty("iopt_type", "i", "iopt_type", py_name="iopt_type"),
        DgsProperty("iopt_mde", "i", "iopt_mde", py_name="iopt_mde"),
        DgsProperty("loadLdf", "i", "loadLdf", py_name="loadLdf"),
        DgsProperty("remoteRepr", "i", "remoteRepr", py_name="remoteRepr"),
        DgsProperty("equivalentType", "i", "equivalentType", py_name="equivalentType"),
        DgsProperty("convertEmtStable", "i", "convertEmtStable", py_name="convertEmtStable"),
        DgsProperty("eqEmtMethod", "i", "eqEmtMethod", py_name="eqEmtMethod"),
        DgsProperty("eqImpAdjustment", "i", "eqImpAdjustment", py_name="eqImpAdjustment"),
        DgsProperty("capParallel", "i", "capParallel", py_name="capParallel"),
        DgsProperty("useVacTheveninEquivalents", "i", "useVacTheveninEquivalents", py_name="useVacTheveninEquivalents"),
        DgsProperty("writeEquivalentDataToFile", "i", "writeEquivalentDataToFile", py_name="writeEquivalentDataToFile"),
        DgsProperty("nRegions", "i", "nRegions", py_name="nRegions"),
        DgsProperty("configDistr", "i", "configDistr", py_name="configDistr"),
        DgsProperty("onlyDistr", "i", "onlyDistr", py_name="onlyDistr"),
        DgsProperty("bdyExclusionEvt", "i", "bdyExclusionEvt", py_name="bdyExclusionEvt"),
        DgsProperty("seedingType", "i", "seedingType", py_name="seedingType"),
        DgsProperty("nodeWghtMeth", "i", "nodeWghtMeth", py_name="nodeWghtMeth"),
        DgsProperty("edgeWghtMeth", "i", "edgeWghtMeth", py_name="edgeWghtMeth"),
        DgsProperty("partMeth", "i", "partMeth", py_name="partMeth"),
        DgsProperty("iOnlinePlot", "i", "iOnlinePlot", py_name="iOnlinePlot"),
        DgsProperty("iShowSlaveMsg", "i", "iShowSlaveMsg", py_name="iShowSlaveMsg"),
        DgsProperty("iReuseSlave", "i", "iReuseSlave", py_name="iReuseSlave"),
        DgsProperty("iopt_transf", "i", "iopt_transf", py_name="iopt_transf"),
        DgsProperty("caseNum", "i", "caseNum", py_name="caseNum"),
        DgsProperty("iopt_comm", "i", "iopt_comm", py_name="iopt_comm"),
        DgsProperty("iopt_sentin", "i", "iopt_sentin", py_name="iopt_sentin"),
        DgsProperty("iopt_rcvin", "i", "iopt_rcvin", py_name="iopt_rcvin"),
        DgsProperty("iopt_setting", "i", "iopt_setting", py_name="iopt_setting"),
        DgsProperty("agentPort", "i", "agentPort", py_name="agentPort"),
        DgsProperty("cosimLoggerOn", "i", "cosimLoggerOn", py_name="cosimLoggerOn"),
        DgsProperty("iPredExp", "i", "iPredExp", py_name="iPredExp"),
        DgsProperty("order", "r", "order", py_name="order"),
        DgsProperty("data_timeout", "r", "data_timeout", py_name="data_timeout"),
        DgsProperty("data_buffer", "r", "data_buffer", py_name="data_buffer"),
        DgsProperty("dtpar", "r", "dtpar", py_name="dtpar"),
        DgsProperty("tstart", "r", "tstart", py_name="tstart"),
        DgsProperty("damp", "r", "damp", py_name="damp"),
        DgsProperty("maxImpedanceThrSrc", "r", "maxImpedanceThrSrc", py_name="maxImpedanceThrSrc"),
        DgsProperty("gnrl_modif", "i", "gnrl_modif", py_name="gnrl_modif"),
        DgsProperty("partSeed", "i", "partSeed", py_name="partSeed"),
        DgsProperty("root_id", "p", "root_id", py_name="root_id"),
        DgsProperty("results", "p", "results", py_name="results"),
        DgsProperty("slackLocation", "p", "slackLocation", py_name="slackLocation"),
        DgsProperty("bdyExclusionUser", "p", "bdyExclusionUser", py_name="bdyExclusionUser"),
        DgsProperty("tempSetting", "p", "tempSetting", py_name="tempSetting"),
    ]

    def __init__(self) -> None:
        """Initialize co-simulation settings.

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
        self.encryptionKey: str = ""
        self.iSchemeStatus: int = 0
        self.keepLdfMeth: int | None = None
        self.doNotExeInc: int | None = None
        self.task: int = 0
        self.iopt_type: int = 0
        self.iopt_mde: int = 0
        self.loadLdf: int = 0
        self.remoteRepr: int = 0
        self.equivalentType: int = 0
        self.convertEmtStable: int = 0
        self.eqEmtMethod: int = 0
        self.eqImpAdjustment: int = 0
        self.capParallel: int = 0
        self.useVacTheveninEquivalents: int = 0
        self.writeEquivalentDataToFile: int = 0
        self.nRegions: int = 0
        self.configDistr: int = 0
        self.onlyDistr: int = 0
        self.bdyExclusionEvt: int = 0
        self.seedingType: int = 0
        self.nodeWghtMeth: int = 0
        self.edgeWghtMeth: int = 0
        self.partMeth: int = 0
        self.iOnlinePlot: int = 0
        self.iShowSlaveMsg: int = 0
        self.iReuseSlave: int = 0
        self.iopt_transf: int = 0
        self.caseNum: int = 0
        self.iopt_comm: int = 0
        self.iopt_sentin: int = 0
        self.iopt_rcvin: int = 0
        self.iopt_setting: int = 0
        self.agentPort: int = 0
        self.cosimLoggerOn: int = 0
        self.iPredExp: int = 0
        self.order: float = 0.0
        self.data_timeout: float = 0.0
        self.data_buffer: float = 0.0
        self.dtpar: float = 0.0
        self.tstart: float = 0.0
        self.damp: float = 0.0
        self.maxImpedanceThrSrc: float = 0.0
        self.gnrl_modif: int = 0
        self.partSeed: int = 0
        self.root_id: str | None = None
        self.results: str | None = None
        self.slackLocation: str | None = None
        self.bdyExclusionUser: str | None = None
        self.tempSetting: str | None = None
        self.pBounds: List[str | None] = list()
        self.pComInc: List[str | None] = list()
        self.pBound1: List[str | None] = list()
        self.pBound2: List[str | None] = list()
        self.pCoup: List[str | None] = list()
        self.pTrSetting: List[str | None] = list()
        self.elmcosim: List[str | None] = list()
        self.cosimset: List[str | None] = list()
        self.raw_pfd_payload: bytes | None = None

    def numeric_vectors(self) -> Tuple[List[float | None], ...]:
        """Return the source vectors in field order.

        :return: Ordered vectors.
        """
        return ()

    def reference_vectors(self) -> Tuple[List[str | None], ...]:
        """Return the source vectors in field order.

        :return: Ordered vectors.
        """
        return (self.pBounds, self.pComInc, self.pBound1, self.pBound2, self.pCoup, self.pTrSetting, self.elmcosim, self.cosimset)

    @classmethod
    def parse_line(cls, line: str, header_map: dict[str, int]) -> ComCosim:
        """Read co-simulation vectors and stored text.

        :param line: Complete DGS record.
        :param header_map: Column names and indices.
        :return: Parsed co-simulation command.
        """
        parts: List[str] = split_dgs_line(line)
        obj: ComCosim = super().parse_line(line, header_map)
        obj.pBounds = parse_dgs_reference_vector(parts, header_map, "pBounds")
        obj.pComInc = parse_dgs_reference_vector(parts, header_map, "pComInc")
        obj.pBound1 = parse_dgs_reference_vector(parts, header_map, "pBound1")
        obj.pBound2 = parse_dgs_reference_vector(parts, header_map, "pBound2")
        obj.pCoup = parse_dgs_reference_vector(parts, header_map, "pCoup")
        obj.pTrSetting = parse_dgs_reference_vector(parts, header_map, "pTrSetting")
        obj.elmcosim = parse_dgs_reference_vector(parts, header_map, "elmcosim")
        obj.cosimset = parse_dgs_reference_vector(parts, header_map, "cosimset")
        return obj

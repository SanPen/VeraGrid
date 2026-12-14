# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty

from typing import Any, Dict, List, Tuple


from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement
from VeraGridEngine.IO.dgs.devices._parsing import dgs_get, parse_dgs_bounded_float_vector, parse_dgs_reference_vector, split_dgs_line



class ComCosimsetup(DGSElement):
    """PowerFactory ComCosimsetup co-simulation settings."""

    __slots__ = ('ID', 'fold_id', 'loc_name', 'chr_name', 'for_name', 'dat_src', 'gnrl_modby', 'addoptions', 'ipSingle', 'portSingle', 'fmuName', 'fmuNameSingle', 'fmuAuthor', 'fmuVersion', 'fmuCopyright', 'pathLoadDef', 'pathSaveDef', 'externalIp', 'iSchemeStatus', 'operation', 'runNetworkSingle', 'method', 'comOutput', 'iopt_transf', 'overwriteFmu', 'port', 'fmuPortSingle', 'encryptComm', 'remoteRepr', 'equivalentType', 'convertEmtStable', 'eqEmtMethod', 'eqImpAdjustment', 'capParallel', 'useVacTheveninEquivalents', 'writeEquivalentDataToFile', 'createVariationPerStep', 'createNewEqvEltsPerStep', 'isimType', 'loadDef', 'iopt_var', 'saveDef', 'outputType', 'overrideIpPort', 'externalPort', 'order', 'damp', 'maxImpedanceThrSrc', 'gnrl_modif', 'boundIp', 'boundPort', 'fmuDescription', 'fmuLicense', 'fmuLocation', 'root_id', 'slackLocation', 'boundary', 'variation', 'active', 'boundSim', 'runNetwork', 'use_localip', 'pBounds', 'pBound1', 'pBound2', 'pTrSetting', 'keepLdfMeth', 'doNotExeInc', "raw_pfd_payload")
    element_type = "ComCosimsetup"
    numeric_names = ('active', 'boundSim', 'runNetwork', 'use_localip')
    reference_names = ('pBounds', 'pBound1', 'pBound2', 'pTrSetting')
    properties_list = [
        DgsProperty("ID", "a:40", "ID", py_name="ID"),
        DgsProperty("fold_id", "p", "fold_id", py_name="fold_id"),
        DgsProperty("loc_name", "a:80", "loc_name", py_name="loc_name"),
        DgsProperty("chr_name", "a:40", "chr_name", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "for_name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "dat_src", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "gnrl_modby", py_name="gnrl_modby"),
        DgsProperty("addoptions", "a:512", "addoptions", py_name="addoptions"),
        DgsProperty("ipSingle", "a:2048", "ipSingle", py_name="ipSingle"),
        DgsProperty("portSingle", "a:2048", "portSingle", py_name="portSingle"),
        DgsProperty("fmuName", "a:2048", "fmuName", py_name="fmuName"),
        DgsProperty("fmuNameSingle", "a:2048", "fmuNameSingle", py_name="fmuNameSingle"),
        DgsProperty("fmuAuthor", "a:2048", "fmuAuthor", py_name="fmuAuthor"),
        DgsProperty("fmuVersion", "a:2048", "fmuVersion", py_name="fmuVersion"),
        DgsProperty("fmuCopyright", "a:2048", "fmuCopyright", py_name="fmuCopyright"),
        DgsProperty("pathLoadDef", "a:2048", "pathLoadDef", py_name="pathLoadDef"),
        DgsProperty("pathSaveDef", "a:2048", "pathSaveDef", py_name="pathSaveDef"),
        DgsProperty("externalIp", "a:2048", "externalIp", py_name="externalIp"),
        DgsProperty("iSchemeStatus", "i", "iSchemeStatus", py_name="iSchemeStatus"),
        DgsProperty("keepLdfMeth", "i", "keepLdfMeth", py_name="keepLdfMeth", optional=True),
        DgsProperty("doNotExeInc", "i", "doNotExeInc", py_name="doNotExeInc", optional=True),
        DgsProperty("operation", "i", "operation", py_name="operation"),
        DgsProperty("runNetworkSingle", "i", "runNetworkSingle", py_name="runNetworkSingle"),
        DgsProperty("method", "i", "method", py_name="method"),
        DgsProperty("comOutput", "i", "comOutput", py_name="comOutput"),
        DgsProperty("iopt_transf", "i", "iopt_transf", py_name="iopt_transf"),
        DgsProperty("overwriteFmu", "i", "overwriteFmu", py_name="overwriteFmu"),
        DgsProperty("port", "i", "port", py_name="port"),
        DgsProperty("fmuPortSingle", "i", "fmuPortSingle", py_name="fmuPortSingle"),
        DgsProperty("encryptComm", "i", "encryptComm", py_name="encryptComm"),
        DgsProperty("remoteRepr", "i", "remoteRepr", py_name="remoteRepr"),
        DgsProperty("equivalentType", "i", "equivalentType", py_name="equivalentType"),
        DgsProperty("convertEmtStable", "i", "convertEmtStable", py_name="convertEmtStable"),
        DgsProperty("eqEmtMethod", "i", "eqEmtMethod", py_name="eqEmtMethod"),
        DgsProperty("eqImpAdjustment", "i", "eqImpAdjustment", py_name="eqImpAdjustment"),
        DgsProperty("capParallel", "i", "capParallel", py_name="capParallel"),
        DgsProperty("useVacTheveninEquivalents", "i", "useVacTheveninEquivalents", py_name="useVacTheveninEquivalents"),
        DgsProperty("writeEquivalentDataToFile", "i", "writeEquivalentDataToFile", py_name="writeEquivalentDataToFile"),
        DgsProperty("createVariationPerStep", "i", "createVariationPerStep", py_name="createVariationPerStep"),
        DgsProperty("createNewEqvEltsPerStep", "i", "createNewEqvEltsPerStep", py_name="createNewEqvEltsPerStep"),
        DgsProperty("isimType", "i", "isimType", py_name="isimType"),
        DgsProperty("loadDef", "i", "loadDef", py_name="loadDef"),
        DgsProperty("iopt_var", "i", "iopt_var", py_name="iopt_var"),
        DgsProperty("saveDef", "i", "saveDef", py_name="saveDef"),
        DgsProperty("outputType", "i", "outputType", py_name="outputType"),
        DgsProperty("overrideIpPort", "i", "overrideIpPort", py_name="overrideIpPort"),
        DgsProperty("externalPort", "i", "externalPort", py_name="externalPort"),
        DgsProperty("order", "r", "order", py_name="order"),
        DgsProperty("damp", "r", "damp", py_name="damp"),
        DgsProperty("maxImpedanceThrSrc", "r", "maxImpedanceThrSrc", py_name="maxImpedanceThrSrc"),
        DgsProperty("gnrl_modif", "i", "gnrl_modif", py_name="gnrl_modif"),
        DgsProperty("boundIp", "a:2048", "boundIp", py_name="boundIp"),
        DgsProperty("boundPort", "a:2048", "boundPort", py_name="boundPort"),
        DgsProperty("fmuDescription", "a:2048", "fmuDescription", py_name="fmuDescription"),
        DgsProperty("fmuLicense", "a:2048", "fmuLicense", py_name="fmuLicense"),
        DgsProperty("fmuLocation", "a:2048", "fmuLocation", py_name="fmuLocation"),
        DgsProperty("root_id", "p", "root_id", py_name="root_id"),
        DgsProperty("slackLocation", "p", "slackLocation", py_name="slackLocation"),
        DgsProperty("boundary", "p", "boundary", py_name="boundary"),
        DgsProperty("variation", "p", "variation", py_name="variation"),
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
        self.ipSingle: str = ""
        self.portSingle: str = ""
        self.fmuName: str = ""
        self.fmuNameSingle: str = ""
        self.fmuAuthor: str = ""
        self.fmuVersion: str = ""
        self.fmuCopyright: str = ""
        self.pathLoadDef: str = ""
        self.pathSaveDef: str = ""
        self.externalIp: str = ""
        self.iSchemeStatus: int = 0
        self.keepLdfMeth: int | None = None
        self.doNotExeInc: int | None = None
        self.operation: int = 0
        self.runNetworkSingle: int = 0
        self.method: int = 0
        self.comOutput: int = 0
        self.iopt_transf: int = 0
        self.overwriteFmu: int = 0
        self.port: int = 0
        self.fmuPortSingle: int = 0
        self.encryptComm: int = 0
        self.remoteRepr: int = 0
        self.equivalentType: int = 0
        self.convertEmtStable: int = 0
        self.eqEmtMethod: int = 0
        self.eqImpAdjustment: int = 0
        self.capParallel: int = 0
        self.useVacTheveninEquivalents: int = 0
        self.writeEquivalentDataToFile: int = 0
        self.createVariationPerStep: int = 0
        self.createNewEqvEltsPerStep: int = 0
        self.isimType: int = 0
        self.loadDef: int = 0
        self.iopt_var: int = 0
        self.saveDef: int = 0
        self.outputType: int = 0
        self.overrideIpPort: int = 0
        self.externalPort: int = 0
        self.order: float = 0.0
        self.damp: float = 0.0
        self.maxImpedanceThrSrc: float = 0.0
        self.gnrl_modif: int = 0
        self.boundIp: str = ""
        self.boundPort: str = ""
        self.fmuDescription: str = ""
        self.fmuLicense: str = ""
        self.fmuLocation: str = ""
        self.root_id: str | None = None
        self.slackLocation: str | None = None
        self.boundary: str | None = None
        self.variation: str | None = None
        self.active: List[float | None] = list()
        self.boundSim: List[float | None] = list()
        self.runNetwork: List[float | None] = list()
        self.use_localip: List[float | None] = list()
        self.pBounds: List[str | None] = list()
        self.pBound1: List[str | None] = list()
        self.pBound2: List[str | None] = list()
        self.pTrSetting: List[str | None] = list()
        self.raw_pfd_payload: bytes | None = None

    def numeric_vectors(self) -> Tuple[List[float | None], ...]:
        """Return the source vectors in field order.

        :return: Ordered vectors.
        """
        return (self.active, self.boundSim, self.runNetwork, self.use_localip)

    def reference_vectors(self) -> Tuple[List[str | None], ...]:
        """Return the source vectors in field order.

        :return: Ordered vectors.
        """
        return (self.pBounds, self.pBound1, self.pBound2, self.pTrSetting)

    @classmethod
    def parse_line(cls, line: str, header_map: dict[str, int]) -> ComCosimsetup:
        """Read co-simulation vectors and stored text.

        :param line: Complete DGS record.
        :param header_map: Column names and indices.
        :return: Parsed co-simulation command.
        """
        parts: List[str] = split_dgs_line(line)
        obj: ComCosimsetup = super().parse_line(line, header_map)
        obj.active = parse_dgs_bounded_float_vector(parts, header_map, "active", len(header_map))
        obj.boundSim = parse_dgs_bounded_float_vector(parts, header_map, "boundSim", len(header_map))
        obj.runNetwork = parse_dgs_bounded_float_vector(parts, header_map, "runNetwork", len(header_map))
        obj.use_localip = parse_dgs_bounded_float_vector(parts, header_map, "use_localip", len(header_map))
        obj.pBounds = parse_dgs_reference_vector(parts, header_map, "pBounds")
        obj.pBound1 = parse_dgs_reference_vector(parts, header_map, "pBound1")
        obj.pBound2 = parse_dgs_reference_vector(parts, header_map, "pBound2")
        obj.pTrSetting = parse_dgs_reference_vector(parts, header_map, "pTrSetting")
        raw_boundIp: str | None = dgs_get(parts, header_map, "boundIp")
        if raw_boundIp is not None and raw_boundIp != "*":
            obj.boundIp = raw_boundIp
        else:
            pass
        raw_boundPort: str | None = dgs_get(parts, header_map, "boundPort")
        if raw_boundPort is not None and raw_boundPort != "*":
            obj.boundPort = raw_boundPort
        else:
            pass
        raw_fmuDescription: str | None = dgs_get(parts, header_map, "fmuDescription")
        if raw_fmuDescription is not None and raw_fmuDescription != "*":
            obj.fmuDescription = raw_fmuDescription
        else:
            pass
        raw_fmuLicense: str | None = dgs_get(parts, header_map, "fmuLicense")
        if raw_fmuLicense is not None and raw_fmuLicense != "*":
            obj.fmuLicense = raw_fmuLicense
        else:
            pass
        raw_fmuLocation: str | None = dgs_get(parts, header_map, "fmuLocation")
        if raw_fmuLocation is not None and raw_fmuLocation != "*":
            obj.fmuLocation = raw_fmuLocation
        else:
            pass
        return obj

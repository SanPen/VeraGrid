# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty

from typing import Any, Dict, List


from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement
from VeraGridEngine.IO.dgs.devices._parsing import dgs_get, split_dgs_line



class ComNntrain(DGSElement):
    """PowerFactory ComNntrain command settings."""

    __slots__ = ('ID', 'fold_id', 'loc_name', 'chr_name', 'for_name', 'dat_src', 'gnrl_modby', 'addoptions', 'iSchemeStatus', 'tasks', 'methods', 'considerCorrsProbAna', 'internalVars', 'exportPfd', 'stopCrit', 'stpEpochs', 'stpTime', 'stpTimeUnit', 'nnArchType', 'numHidLayers', 'fcnNumNeuronsPerLayer', 'optimizer', 'gcnNumNeighbors', 'gcnNumFilters', 'gcnFirstLayerConFrac', 'calcCov', 'seedingType', 'order', 'stpLoss', 'stdZeroThreshold', 'gnrl_modif', 'numSamplesTotal', 'chunkSize', 'seed', 'newDataDir', 'nnDir', 'root_id', 'contDataset', 'contNeurNet', 'trainedDataset', "raw_pfd_payload")
    element_type = "ComNntrain"
    pfd_field_kinds = [('loc_name', 200), ('chr_name', 200), ('for_name', 200), ('dat_src', 200), ('gnrl_modby', 200), ('addoptions', 200), ('iSchemeStatus', 101), ('tasks', 101), ('methods', 101), ('considerCorrsProbAna', 101), ('internalVars', 101), ('exportPfd', 101), ('stopCrit', 101), ('stpEpochs', 101), ('stpTime', 101), ('stpTimeUnit', 101), ('nnArchType', 101), ('numHidLayers', 101), ('fcnNumNeuronsPerLayer', 101), ('optimizer', 101), ('gcnNumNeighbors', 101), ('gcnNumFilters', 101), ('gcnFirstLayerConFrac', 101), ('calcCov', 101), ('seedingType', 101), ('order', 102), ('stpLoss', 102), ('stdZeroThreshold', 103), ('gnrl_modif', 104), ('numSamplesTotal', 104), ('chunkSize', 104), ('seed', 104), ('newDataDir', 302), ('nnDir', 302), ('dataExtBlob', 303), ('root_id', 400), ('fold_id', 400), ('contDataset', 400), ('contNeurNet', 400), ('trainedDataset', 400), ('charact', 500), ('contents', 500)]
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
        DgsProperty("tasks", "i", "tasks", py_name="tasks"),
        DgsProperty("methods", "i", "methods", py_name="methods"),
        DgsProperty("considerCorrsProbAna", "i", "considerCorrsProbAna", py_name="considerCorrsProbAna"),
        DgsProperty("internalVars", "i", "internalVars", py_name="internalVars"),
        DgsProperty("exportPfd", "i", "exportPfd", py_name="exportPfd"),
        DgsProperty("stopCrit", "i", "stopCrit", py_name="stopCrit"),
        DgsProperty("stpEpochs", "i", "stpEpochs", py_name="stpEpochs"),
        DgsProperty("stpTime", "i", "stpTime", py_name="stpTime"),
        DgsProperty("stpTimeUnit", "i", "stpTimeUnit", py_name="stpTimeUnit"),
        DgsProperty("nnArchType", "i", "nnArchType", py_name="nnArchType"),
        DgsProperty("numHidLayers", "i", "numHidLayers", py_name="numHidLayers"),
        DgsProperty("fcnNumNeuronsPerLayer", "i", "fcnNumNeuronsPerLayer", py_name="fcnNumNeuronsPerLayer"),
        DgsProperty("optimizer", "i", "optimizer", py_name="optimizer"),
        DgsProperty("gcnNumNeighbors", "i", "gcnNumNeighbors", py_name="gcnNumNeighbors"),
        DgsProperty("gcnNumFilters", "i", "gcnNumFilters", py_name="gcnNumFilters"),
        DgsProperty("gcnFirstLayerConFrac", "i", "gcnFirstLayerConFrac", py_name="gcnFirstLayerConFrac"),
        DgsProperty("calcCov", "i", "calcCov", py_name="calcCov"),
        DgsProperty("seedingType", "i", "seedingType", py_name="seedingType"),
        DgsProperty("order", "r", "order", py_name="order"),
        DgsProperty("stpLoss", "r", "stpLoss", py_name="stpLoss"),
        DgsProperty("stdZeroThreshold", "r", "stdZeroThreshold", py_name="stdZeroThreshold"),
        DgsProperty("gnrl_modif", "i", "gnrl_modif", py_name="gnrl_modif"),
        DgsProperty("numSamplesTotal", "i", "numSamplesTotal", py_name="numSamplesTotal"),
        DgsProperty("chunkSize", "i", "chunkSize", py_name="chunkSize"),
        DgsProperty("seed", "i", "seed", py_name="seed"),
        DgsProperty("newDataDir", "a:2048", "newDataDir", py_name="newDataDir"),
        DgsProperty("nnDir", "a:2048", "nnDir", py_name="nnDir"),
        DgsProperty("root_id", "p", "root_id", py_name="root_id"),
        DgsProperty("contDataset", "p", "contDataset", py_name="contDataset"),
        DgsProperty("contNeurNet", "p", "contNeurNet", py_name="contNeurNet"),
        DgsProperty("trainedDataset", "p", "trainedDataset", py_name="trainedDataset"),
    ]

    def __init__(self) -> None:
        """Initialize source command settings.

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
        self.tasks: int = 0
        self.methods: int = 0
        self.considerCorrsProbAna: int = 0
        self.internalVars: int = 0
        self.exportPfd: int = 0
        self.stopCrit: int = 0
        self.stpEpochs: int = 0
        self.stpTime: int = 0
        self.stpTimeUnit: int = 0
        self.nnArchType: int = 0
        self.numHidLayers: int = 0
        self.fcnNumNeuronsPerLayer: int = 0
        self.optimizer: int = 0
        self.gcnNumNeighbors: int = 0
        self.gcnNumFilters: int = 0
        self.gcnFirstLayerConFrac: int = 0
        self.calcCov: int = 0
        self.seedingType: int = 0
        self.order: float = 0.0
        self.stpLoss: float = 0.0
        self.stdZeroThreshold: float = 0.0
        self.gnrl_modif: int = 0
        self.numSamplesTotal: int = 0
        self.chunkSize: int = 0
        self.seed: int = 0
        self.newDataDir: str = ""
        self.nnDir: str = ""
        self.root_id: str | None = None
        self.contDataset: str | None = None
        self.contNeurNet: str | None = None
        self.trainedDataset: str | None = None
        self.raw_pfd_payload: bytes | None = None

    @classmethod
    def parse_line(cls, line: str, header_map: dict[str, int]) -> ComNntrain:
        """Read command text without trimming it.

        :param line: Complete DGS record.
        :param header_map: Column names and indices.
        :return: Parsed source command.
        """
        parts: List[str] = split_dgs_line(line)
        obj: ComNntrain = super().parse_line(line, header_map)
        raw_newDataDir: str | None = dgs_get(parts, header_map, "newDataDir")
        if raw_newDataDir is not None and raw_newDataDir != "*":
            obj.newDataDir = raw_newDataDir
        else:
            pass
        raw_nnDir: str | None = dgs_get(parts, header_map, "nnDir")
        if raw_nnDir is not None and raw_nnDir != "*":
            obj.nnDir = raw_nnDir
        else:
            pass
        return obj

# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsexactoptionalproperty import DgsExactOptionalProperty
from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty

from typing import Any, Dict, List


from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement
from VeraGridEngine.IO.dgs.devices._parsing import dgs_get, parse_dgs_bounded_float_vector, parse_dgs_reference_vector, parse_dgs_size, parse_dgs_string_vector, split_dgs_line



class TypMdl(DGSElement):
    """PowerFactory Modelica or FMU model type."""

    pfd_vector_names = ('logFmuVals', 'inputType', 'inputVariability', 'inputInit', 'inputInitFmu', 'outputType', 'outputVariability', 'outputInit', 'outputInitFmu', 'stateType', 'paramType', 'interType')
    pfd_scalar_text_names = ('typemetadata_version', 'typemetadata_key', 'typemetadata_changeLog', 'logFmuNames', 'author', 'copyright', 'inputName', 'inputSize', 'inputStart', 'inputMin', 'inputMax', 'inputUnit', 'inputDesc', 'inputAnnot', 'outputName', 'outputSize', 'outputStart', 'outputMin', 'outputMax', 'outputUnit', 'outputDesc', 'outputAnnot', 'stateName', 'stateSize', 'stateStart', 'stateMin', 'stateMax', 'stateUnit', 'stateDesc', 'paramName', 'paramSize', 'paramDefault', 'paramMin', 'paramMax', 'paramUnit', 'paramDesc', 'interName', 'interSize', 'interStart', 'interMin', 'interMax', 'interUnit', 'interDesc', 'blockName', 'blockParams', 'blockDesc', 'blockAnnot', 'initEquation', 'equation', 'connectFirstBlock', 'connectFirstConnector', 'connectSecondBlock', 'connectSecondConnector', 'connectAnnot', 'localInputDefinition', 'initAlgorithm', 'algorithm', 'annotation', 'desc', 'autoCompCheckSum')
    pfd_path_names = ('filePath',)
    pfd_text_vector_names = ('inputCond', 'outputCond', 'blockSize', 'senderLabelName', 'senderLabelUnit', 'senderLabelDesc', 'senderLabelAnnot', 'receiverLabelName', 'receiverLabelLink', 'receiverLabelAnnot', 'connectFirstIndex', 'connectSecondIndex')
    __slots__ = (
        'ID',
        'fold_id',
        'loc_name',
        'chr_name',
        'for_name',
        'dat_src',
        'gnrl_modby',
        'aCategory',
        'iSchemeStatus',
        'modelType',
        'singleInstanceType',
        'modMethod',
        'i_partinc',
        'level',
        'showDef',
        'showMinMax',
        'noArrayFmu',
        'isEncrypted',
        'hideModelLogic',
        'gnrl_modif',
        'typemetadata_version',
        'typemetadata_key',
        'typemetadata_changeLog',
        'logFmuNames',
        'author',
        'copyright',
        'inputName',
        'inputSize',
        'inputStart',
        'inputMin',
        'inputMax',
        'inputUnit',
        'inputDesc',
        'inputAnnot',
        'outputName',
        'outputSize',
        'outputStart',
        'outputMin',
        'outputMax',
        'outputUnit',
        'outputDesc',
        'outputAnnot',
        'stateName',
        'stateSize',
        'stateStart',
        'stateMin',
        'stateMax',
        'stateUnit',
        'stateDesc',
        'paramName',
        'paramSize',
        'paramDefault',
        'paramMin',
        'paramMax',
        'paramUnit',
        'paramDesc',
        'interName',
        'interSize',
        'interStart',
        'interMin',
        'interMax',
        'interUnit',
        'interDesc',
        'blockName',
        'blockParams',
        'blockDesc',
        'blockAnnot',
        'initEquation',
        'equation',
        'connectFirstBlock',
        'connectFirstConnector',
        'connectSecondBlock',
        'connectSecondConnector',
        'connectAnnot',
        'localInputDefinition',
        'initAlgorithm',
        'algorithm',
        'annotation',
        'desc',
        'autoCompCheckSum',
        'filePath',
        'root_id',
        'configScript',
        'pfd_vectors',
        'pfd_text_vectors',
        'blockTypeRef',
        'dataExtBlob',
        'raw_pfd_payload',
        'applyLocalInit',
        'cCategory',
    )
    element_type = "TypMdl"
    properties_list = [
        DgsProperty("ID", "a:40", "Object ID", py_name="ID"),
        DgsProperty("fold_id", "p", "Parent", py_name="fold_id"),
        DgsExactOptionalProperty('loc_name', 'a:2048', "Stored model type field", py_name='loc_name', optional=True),
        DgsExactOptionalProperty('chr_name', 'a:2048', "Stored model type field", py_name='chr_name', optional=True),
        DgsExactOptionalProperty('for_name', 'a:2048', "Stored model type field", py_name='for_name', optional=True),
        DgsExactOptionalProperty('dat_src', 'a:2048', "Stored model type field", py_name='dat_src', optional=True),
        DgsExactOptionalProperty('gnrl_modby', 'a:2048', "Stored model type field", py_name='gnrl_modby', optional=True),
        DgsExactOptionalProperty('aCategory', 'a:2048', "Stored model type field", py_name='aCategory', optional=True),
        DgsExactOptionalProperty('iSchemeStatus', 'i', "Stored model type field", py_name='iSchemeStatus', optional=True),
        DgsExactOptionalProperty('modelType', 'i', "Stored model type field", py_name='modelType', optional=True),
        DgsExactOptionalProperty('singleInstanceType', 'i', "Stored model type field", py_name='singleInstanceType', optional=True),
        DgsExactOptionalProperty('modMethod', 'i', "Stored model type field", py_name='modMethod', optional=True),
        DgsExactOptionalProperty('i_partinc', 'i', "Stored model type field", py_name='i_partinc', optional=True),
        DgsExactOptionalProperty('level', 'i', "Stored model type field", py_name='level', optional=True),
        DgsExactOptionalProperty('showDef', 'i', "Stored model type field", py_name='showDef', optional=True),
        DgsExactOptionalProperty('showMinMax', 'i', "Stored model type field", py_name='showMinMax', optional=True),
        DgsExactOptionalProperty('noArrayFmu', 'i', "Stored model type field", py_name='noArrayFmu', optional=True),
        DgsExactOptionalProperty('isEncrypted', 'i', "Stored model type field", py_name='isEncrypted', optional=True),
        DgsExactOptionalProperty('hideModelLogic', 'i', "Stored model type field", py_name='hideModelLogic', optional=True),
        DgsExactOptionalProperty('gnrl_modif', 'i', "Stored model type field", py_name='gnrl_modif', optional=True),
        DgsExactOptionalProperty('typemetadata_version', 'a:2048', "Stored model type field", py_name='typemetadata_version', optional=True),
        DgsExactOptionalProperty('typemetadata_key', 'a:2048', "Stored model type field", py_name='typemetadata_key', optional=True),
        DgsExactOptionalProperty('typemetadata_changeLog', 'a:2048', "Stored model type field", py_name='typemetadata_changeLog', optional=True),
        DgsExactOptionalProperty('logFmuNames', 'a:2048', "Stored model type field", py_name='logFmuNames', optional=True),
        DgsExactOptionalProperty('author', 'a:2048', "Stored model type field", py_name='author', optional=True),
        DgsExactOptionalProperty('copyright', 'a:2048', "Stored model type field", py_name='copyright', optional=True),
        DgsExactOptionalProperty('inputName', 'a:2048', "Stored model type field", py_name='inputName', optional=True),
        DgsExactOptionalProperty('inputSize', 'a:2048', "Stored model type field", py_name='inputSize', optional=True),
        DgsExactOptionalProperty('inputStart', 'a:2048', "Stored model type field", py_name='inputStart', optional=True),
        DgsExactOptionalProperty('inputMin', 'a:2048', "Stored model type field", py_name='inputMin', optional=True),
        DgsExactOptionalProperty('inputMax', 'a:2048', "Stored model type field", py_name='inputMax', optional=True),
        DgsExactOptionalProperty('inputUnit', 'a:2048', "Stored model type field", py_name='inputUnit', optional=True),
        DgsExactOptionalProperty('inputDesc', 'a:2048', "Stored model type field", py_name='inputDesc', optional=True),
        DgsExactOptionalProperty('inputAnnot', 'a:2048', "Stored model type field", py_name='inputAnnot', optional=True),
        DgsExactOptionalProperty('outputName', 'a:2048', "Stored model type field", py_name='outputName', optional=True),
        DgsExactOptionalProperty('outputSize', 'a:2048', "Stored model type field", py_name='outputSize', optional=True),
        DgsExactOptionalProperty('outputStart', 'a:2048', "Stored model type field", py_name='outputStart', optional=True),
        DgsExactOptionalProperty('outputMin', 'a:2048', "Stored model type field", py_name='outputMin', optional=True),
        DgsExactOptionalProperty('outputMax', 'a:2048', "Stored model type field", py_name='outputMax', optional=True),
        DgsExactOptionalProperty('outputUnit', 'a:2048', "Stored model type field", py_name='outputUnit', optional=True),
        DgsExactOptionalProperty('outputDesc', 'a:2048', "Stored model type field", py_name='outputDesc', optional=True),
        DgsExactOptionalProperty('outputAnnot', 'a:2048', "Stored model type field", py_name='outputAnnot', optional=True),
        DgsExactOptionalProperty('stateName', 'a:2048', "Stored model type field", py_name='stateName', optional=True),
        DgsExactOptionalProperty('stateSize', 'a:2048', "Stored model type field", py_name='stateSize', optional=True),
        DgsExactOptionalProperty('stateStart', 'a:2048', "Stored model type field", py_name='stateStart', optional=True),
        DgsExactOptionalProperty('stateMin', 'a:2048', "Stored model type field", py_name='stateMin', optional=True),
        DgsExactOptionalProperty('stateMax', 'a:2048', "Stored model type field", py_name='stateMax', optional=True),
        DgsExactOptionalProperty('stateUnit', 'a:2048', "Stored model type field", py_name='stateUnit', optional=True),
        DgsExactOptionalProperty('stateDesc', 'a:2048', "Stored model type field", py_name='stateDesc', optional=True),
        DgsExactOptionalProperty('paramName', 'a:2048', "Stored model type field", py_name='paramName', optional=True),
        DgsExactOptionalProperty('paramSize', 'a:2048', "Stored model type field", py_name='paramSize', optional=True),
        DgsExactOptionalProperty('paramDefault', 'a:2048', "Stored model type field", py_name='paramDefault', optional=True),
        DgsExactOptionalProperty('paramMin', 'a:2048', "Stored model type field", py_name='paramMin', optional=True),
        DgsExactOptionalProperty('paramMax', 'a:2048', "Stored model type field", py_name='paramMax', optional=True),
        DgsExactOptionalProperty('paramUnit', 'a:2048', "Stored model type field", py_name='paramUnit', optional=True),
        DgsExactOptionalProperty('paramDesc', 'a:2048', "Stored model type field", py_name='paramDesc', optional=True),
        DgsExactOptionalProperty('interName', 'a:2048', "Stored model type field", py_name='interName', optional=True),
        DgsExactOptionalProperty('interSize', 'a:2048', "Stored model type field", py_name='interSize', optional=True),
        DgsExactOptionalProperty('interStart', 'a:2048', "Stored model type field", py_name='interStart', optional=True),
        DgsExactOptionalProperty('interMin', 'a:2048', "Stored model type field", py_name='interMin', optional=True),
        DgsExactOptionalProperty('interMax', 'a:2048', "Stored model type field", py_name='interMax', optional=True),
        DgsExactOptionalProperty('interUnit', 'a:2048', "Stored model type field", py_name='interUnit', optional=True),
        DgsExactOptionalProperty('interDesc', 'a:2048', "Stored model type field", py_name='interDesc', optional=True),
        DgsExactOptionalProperty('blockName', 'a:2048', "Stored model type field", py_name='blockName', optional=True),
        DgsExactOptionalProperty('blockParams', 'a:2048', "Stored model type field", py_name='blockParams', optional=True),
        DgsExactOptionalProperty('blockDesc', 'a:2048', "Stored model type field", py_name='blockDesc', optional=True),
        DgsExactOptionalProperty('blockAnnot', 'a:2048', "Stored model type field", py_name='blockAnnot', optional=True),
        DgsExactOptionalProperty('initEquation', 'a:2048', "Stored model type field", py_name='initEquation', optional=True),
        DgsExactOptionalProperty('equation', 'a:2048', "Stored model type field", py_name='equation', optional=True),
        DgsExactOptionalProperty('connectFirstBlock', 'a:2048', "Stored model type field", py_name='connectFirstBlock', optional=True),
        DgsExactOptionalProperty('connectFirstConnector', 'a:2048', "Stored model type field", py_name='connectFirstConnector', optional=True),
        DgsExactOptionalProperty('connectSecondBlock', 'a:2048', "Stored model type field", py_name='connectSecondBlock', optional=True),
        DgsExactOptionalProperty('connectSecondConnector', 'a:2048', "Stored model type field", py_name='connectSecondConnector', optional=True),
        DgsExactOptionalProperty('connectAnnot', 'a:2048', "Stored model type field", py_name='connectAnnot', optional=True),
        DgsExactOptionalProperty('localInputDefinition', 'a:2048', "Stored model type field", py_name='localInputDefinition', optional=True),
        DgsExactOptionalProperty('initAlgorithm', 'a:2048', "Stored model type field", py_name='initAlgorithm', optional=True),
        DgsExactOptionalProperty('algorithm', 'a:2048', "Stored model type field", py_name='algorithm', optional=True),
        DgsExactOptionalProperty('annotation', 'a:2048', "Stored model type field", py_name='annotation', optional=True),
        DgsExactOptionalProperty('desc', 'a:2048', "Stored model type field", py_name='desc', optional=True),
        DgsExactOptionalProperty('autoCompCheckSum', 'a:2048', "Stored model type field", py_name='autoCompCheckSum', optional=True),
        DgsExactOptionalProperty('filePath', 'a:2048', "Stored model type field", py_name='filePath', optional=True),
        DgsProperty('root_id', "p", "Stored model type reference", py_name='root_id', optional=True),
        DgsProperty('configScript', "p", "Stored model type reference", py_name='configScript', optional=True),
        DgsExactOptionalProperty("cCategory", "a:2048", "Exported category", py_name="cCategory", optional=True),
    ]

    def __init__(self) -> None:
        """Initialize decoded fields and the retained source record.

        :return: None.
        """
        self.ID: str = ""
        self.fold_id: str | None = None
        self.loc_name: str | None = None
        self.chr_name: str | None = None
        self.for_name: str | None = None
        self.dat_src: str | None = None
        self.gnrl_modby: str | None = None
        self.aCategory: str | None = None
        self.iSchemeStatus: int | None = None
        self.modelType: int | None = None
        self.singleInstanceType: int | None = None
        self.modMethod: int | None = None
        self.i_partinc: int | None = None
        self.level: int | None = None
        self.showDef: int | None = None
        self.showMinMax: int | None = None
        self.noArrayFmu: int | None = None
        self.isEncrypted: int | None = None
        self.hideModelLogic: int | None = None
        self.gnrl_modif: int | None = None
        self.typemetadata_version: str | None = None
        self.typemetadata_key: str | None = None
        self.typemetadata_changeLog: str | None = None
        self.logFmuNames: str | None = None
        self.author: str | None = None
        self.copyright: str | None = None
        self.inputName: str | None = None
        self.inputSize: str | None = None
        self.inputStart: str | None = None
        self.inputMin: str | None = None
        self.inputMax: str | None = None
        self.inputUnit: str | None = None
        self.inputDesc: str | None = None
        self.inputAnnot: str | None = None
        self.outputName: str | None = None
        self.outputSize: str | None = None
        self.outputStart: str | None = None
        self.outputMin: str | None = None
        self.outputMax: str | None = None
        self.outputUnit: str | None = None
        self.outputDesc: str | None = None
        self.outputAnnot: str | None = None
        self.stateName: str | None = None
        self.stateSize: str | None = None
        self.stateStart: str | None = None
        self.stateMin: str | None = None
        self.stateMax: str | None = None
        self.stateUnit: str | None = None
        self.stateDesc: str | None = None
        self.paramName: str | None = None
        self.paramSize: str | None = None
        self.paramDefault: str | None = None
        self.paramMin: str | None = None
        self.paramMax: str | None = None
        self.paramUnit: str | None = None
        self.paramDesc: str | None = None
        self.interName: str | None = None
        self.interSize: str | None = None
        self.interStart: str | None = None
        self.interMin: str | None = None
        self.interMax: str | None = None
        self.interUnit: str | None = None
        self.interDesc: str | None = None
        self.blockName: str | None = None
        self.blockParams: str | None = None
        self.blockDesc: str | None = None
        self.blockAnnot: str | None = None
        self.initEquation: str | None = None
        self.equation: str | None = None
        self.connectFirstBlock: str | None = None
        self.connectFirstConnector: str | None = None
        self.connectSecondBlock: str | None = None
        self.connectSecondConnector: str | None = None
        self.connectAnnot: str | None = None
        self.localInputDefinition: str | None = None
        self.initAlgorithm: str | None = None
        self.algorithm: str | None = None
        self.annotation: str | None = None
        self.desc: str | None = None
        self.autoCompCheckSum: str | None = None
        self.filePath: str | None = None
        self.root_id: str | None = None
        self.configScript: str | None = None
        self.pfd_vectors: dict[str, list[float]] = dict()
        self.pfd_text_vectors: dict[str, list[str]] = dict()
        self.blockTypeRef: list[str | None] = list()
        self.dataExtBlob: bytes = b""
        self.raw_pfd_payload: bytes | None = None
        self.applyLocalInit: list[float | None] = list()
        self.cCategory: str | None = None

    @classmethod
    def parse_line(cls, line: str, header_map: dict[str, int]) -> "TypMdl":
        """Read model-type numerical, text and reference vectors.

        :param line: Raw DGS row.
        :param header_map: DGS field-to-column mapping.
        :return: Parsed model type.
        """
        obj: TypMdl = super().parse_line(line, header_map)
        parts: List[str] = split_dgs_line(line)
        if obj.typemetadata_version is None:
            obj.typemetadata_version = parse_dgs_string_vector(parts, header_map, "typemetadata_version")
        else:
            pass
        if obj.typemetadata_key is None:
            obj.typemetadata_key = parse_dgs_string_vector(parts, header_map, "typemetadata_key")
        else:
            pass
        if obj.typemetadata_changeLog is None:
            obj.typemetadata_changeLog = parse_dgs_string_vector(parts, header_map, "typemetadata_changeLog")
        else:
            pass
        for name in obj.pfd_vector_names:
            if f"{name}:SIZEROW" in header_map:
                obj.pfd_vectors[name] = parse_dgs_bounded_float_vector(parts, header_map, name, len(header_map))
            else:
                pass
        for name in obj.pfd_text_vector_names:
            raw_count: str | None = dgs_get(parts, header_map, f"{name}:SIZEROW")
            if raw_count is not None:
                count: int = parse_dgs_size(raw_count)
                if count <= len(header_map):
                    obj.pfd_text_vectors[name] = [(dgs_get(parts, header_map, f"{name}:{index}") or "")
                                                  for index in range(count)]
                else:
                    pass
            else:
                pass
        obj.blockTypeRef = parse_dgs_reference_vector(parts, header_map, "blockTypeRef")
        obj.applyLocalInit = parse_dgs_bounded_float_vector(parts, header_map, "applyLocalInit", len(header_map))
        return obj

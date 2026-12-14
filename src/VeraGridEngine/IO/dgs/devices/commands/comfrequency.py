# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsexactoptionalproperty import DgsExactOptionalProperty
from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty

from typing import Any, Dict, List


from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement
from VeraGridEngine.IO.dgs.devices._parsing import parse_dgs_reference_vector, split_dgs_line



class ComFrequency(DGSElement):
    """PowerFactory ComFrequency command."""

    pfd_reference_names = ('inputRes', 'inputElt')
    __slots__ = (
        'ID',
        'fold_id',
        'loc_name',
        'chr_name',
        'for_name',
        'dat_src',
        'gnrl_modby',
        'addoptions',
        'iSchemeStatus',
        'calcMethod',
        'calcRange',
        'stepSize',
        'resHdling',
        'rmsRepr',
        'fftWinSize',
        'fftThdBasedFund',
        'pronyWinSize',
        'pronyNumModes',
        'pronySorting',
        'setFreqZero',
        'prResample',
        'fftResample',
        'order',
        'rangeStart',
        'rangeEnd',
        'anaBegin',
        'fftFundFreq',
        'thrConjDamp',
        'thrConjFreq',
        'thrConjAmpl',
        'thrConjPhase',
        'thrEnZeroFreq',
        'thrEnZeroDamp',
        'thrZeroFreq',
        'prResampleRate',
        'gnrl_modif',
        'inputVar',
        'root_id',
        'inputRes',
        'inputElt',
        'raw_pfd_payload',
    )
    element_type = 'ComFrequency'
    properties_list = [
        DgsProperty("ID", "a:40", "Object ID", py_name="ID"),
        DgsProperty("fold_id", "p", "Parent", py_name="fold_id"),
        DgsExactOptionalProperty('loc_name', 'a:2048', "Stored command field", py_name='loc_name', optional=True),
        DgsExactOptionalProperty('chr_name', 'a:2048', "Stored command field", py_name='chr_name', optional=True),
        DgsExactOptionalProperty('for_name', 'a:2048', "Stored command field", py_name='for_name', optional=True),
        DgsExactOptionalProperty('dat_src', 'a:2048', "Stored command field", py_name='dat_src', optional=True),
        DgsExactOptionalProperty('gnrl_modby', 'a:2048', "Stored command field", py_name='gnrl_modby', optional=True),
        DgsExactOptionalProperty('addoptions', 'a:2048', "Stored command field", py_name='addoptions', optional=True),
        DgsExactOptionalProperty('iSchemeStatus', 'i', "Stored command field", py_name='iSchemeStatus', optional=True),
        DgsExactOptionalProperty('calcMethod', 'i', "Stored command field", py_name='calcMethod', optional=True),
        DgsExactOptionalProperty('calcRange', 'i', "Stored command field", py_name='calcRange', optional=True),
        DgsExactOptionalProperty('stepSize', 'i', "Stored command field", py_name='stepSize', optional=True),
        DgsExactOptionalProperty('resHdling', 'i', "Stored command field", py_name='resHdling', optional=True),
        DgsExactOptionalProperty('rmsRepr', 'i', "Stored command field", py_name='rmsRepr', optional=True),
        DgsExactOptionalProperty('fftWinSize', 'i', "Stored command field", py_name='fftWinSize', optional=True),
        DgsExactOptionalProperty('fftThdBasedFund', 'i', "Stored command field", py_name='fftThdBasedFund', optional=True),
        DgsExactOptionalProperty('pronyWinSize', 'i', "Stored command field", py_name='pronyWinSize', optional=True),
        DgsExactOptionalProperty('pronyNumModes', 'i', "Stored command field", py_name='pronyNumModes', optional=True),
        DgsExactOptionalProperty('pronySorting', 'i', "Stored command field", py_name='pronySorting', optional=True),
        DgsExactOptionalProperty('setFreqZero', 'i', "Stored command field", py_name='setFreqZero', optional=True),
        DgsExactOptionalProperty('prResample', 'i', "Stored command field", py_name='prResample', optional=True),
        DgsExactOptionalProperty('fftResample', 'i', "Stored command field", py_name='fftResample', optional=True),
        DgsExactOptionalProperty('order', 'r', "Stored command field", py_name='order', optional=True),
        DgsExactOptionalProperty('rangeStart', 'r', "Stored command field", py_name='rangeStart', optional=True),
        DgsExactOptionalProperty('rangeEnd', 'r', "Stored command field", py_name='rangeEnd', optional=True),
        DgsExactOptionalProperty('anaBegin', 'r', "Stored command field", py_name='anaBegin', optional=True),
        DgsExactOptionalProperty('fftFundFreq', 'r', "Stored command field", py_name='fftFundFreq', optional=True),
        DgsExactOptionalProperty('thrConjDamp', 'r', "Stored command field", py_name='thrConjDamp', optional=True),
        DgsExactOptionalProperty('thrConjFreq', 'r', "Stored command field", py_name='thrConjFreq', optional=True),
        DgsExactOptionalProperty('thrConjAmpl', 'r', "Stored command field", py_name='thrConjAmpl', optional=True),
        DgsExactOptionalProperty('thrConjPhase', 'r', "Stored command field", py_name='thrConjPhase', optional=True),
        DgsExactOptionalProperty('thrEnZeroFreq', 'r', "Stored command field", py_name='thrEnZeroFreq', optional=True),
        DgsExactOptionalProperty('thrEnZeroDamp', 'r', "Stored command field", py_name='thrEnZeroDamp', optional=True),
        DgsExactOptionalProperty('thrZeroFreq', 'r', "Stored command field", py_name='thrZeroFreq', optional=True),
        DgsExactOptionalProperty('prResampleRate', 'r', "Stored command field", py_name='prResampleRate', optional=True),
        DgsExactOptionalProperty('gnrl_modif', 'i', "Stored command field", py_name='gnrl_modif', optional=True),
        DgsExactOptionalProperty('inputVar', 'a:2048', "Stored command field", py_name='inputVar', optional=True),
        DgsProperty('root_id', "p", "Stored command reference", py_name='root_id', optional=True),
    ]

    def __init__(self) -> None:
        """Initialize command fields.

        :return: None.
        """
        self.ID: str = ""
        self.fold_id: str | None = None
        self.loc_name: str | None = None
        self.chr_name: str | None = None
        self.for_name: str | None = None
        self.dat_src: str | None = None
        self.gnrl_modby: str | None = None
        self.addoptions: str | None = None
        self.iSchemeStatus: int | None = None
        self.calcMethod: int | None = None
        self.calcRange: int | None = None
        self.stepSize: int | None = None
        self.resHdling: int | None = None
        self.rmsRepr: int | None = None
        self.fftWinSize: int | None = None
        self.fftThdBasedFund: int | None = None
        self.pronyWinSize: int | None = None
        self.pronyNumModes: int | None = None
        self.pronySorting: int | None = None
        self.setFreqZero: int | None = None
        self.prResample: int | None = None
        self.fftResample: int | None = None
        self.order: float | None = None
        self.rangeStart: float | None = None
        self.rangeEnd: float | None = None
        self.anaBegin: float | None = None
        self.fftFundFreq: float | None = None
        self.thrConjDamp: float | None = None
        self.thrConjFreq: float | None = None
        self.thrConjAmpl: float | None = None
        self.thrConjPhase: float | None = None
        self.thrEnZeroFreq: float | None = None
        self.thrEnZeroDamp: float | None = None
        self.thrZeroFreq: float | None = None
        self.prResampleRate: float | None = None
        self.gnrl_modif: int | None = None
        self.inputVar: str | None = None
        self.root_id: str | None = None
        self.inputRes: list[str | None] = list()
        self.inputElt: list[str | None] = list()
        self.raw_pfd_payload: bytes | None = None

    @classmethod
    def parse_line(cls, line: str, header_map: dict[str, int]) -> "ComFrequency":
        """Read the command and its reference vectors.

        :param line: Raw DGS row.
        :param header_map: DGS field-to-column mapping.
        :return: Parsed command.
        """
        obj: ComFrequency = super().parse_line(line, header_map)
        parts: List[str] = split_dgs_line(line)
        obj.inputRes = parse_dgs_reference_vector(parts, header_map, 'inputRes')
        obj.inputElt = parse_dgs_reference_vector(parts, header_map, 'inputElt')
        return obj

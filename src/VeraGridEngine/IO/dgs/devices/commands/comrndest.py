# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty

from typing import Any, Dict, List, Tuple


from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement
from VeraGridEngine.IO.dgs.devices._parsing import parse_dgs_bounded_float_vector, split_dgs_line



class ComRndest(DGSElement):
    """PowerFactory ComRndest source settings."""

    __slots__ = ('ID', 'fold_id', 'loc_name', 'chr_name', 'for_name', 'dat_src', 'gnrl_modby', 'addoptions', 'iSchemeStatus', 'convertPV', 'convLvProfile', 'convertGA', 'dependenceGA', 'convertRel', 'convertCha', 'allOrUserCha', 'estMethod', 'addRndToVar', 'histAlgo', 'useTimeRange', 'correlation', 'fr_corr', 'order', 'gnrl_modif', 'root_id', 'inputGA', 'inputRel', 'inputCha', 'pTimeRange', 'pCorrelation', 'tmpVals', 'raw_pfd_payload',)
    element_type = "ComRndest"
    pfd_field_kinds = [('loc_name', 200), ('chr_name', 200), ('for_name', 200), ('dat_src', 200), ('gnrl_modby', 200), ('addoptions', 200), ('iSchemeStatus', 101), ('convertPV', 101), ('convLvProfile', 101), ('convertGA', 101), ('dependenceGA', 101), ('convertRel', 101), ('convertCha', 101), ('allOrUserCha', 101), ('estMethod', 101), ('addRndToVar', 101), ('histAlgo', 101), ('useTimeRange', 101), ('correlation', 101), ('fr_corr', 101), ('order', 102), ('gnrl_modif', 104), ('tmpVals', 300), ('dataExtBlob', 303), ('root_id', 400), ('fold_id', 400), ('inputGA', 400), ('inputRel', 400), ('inputCha', 400), ('pTimeRange', 400), ('pCorrelation', 400), ('charact', 500)]
    numeric_names = ('tmpVals',)
    reference_names = ()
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
        DgsProperty("convertPV", "i", "convertPV", py_name="convertPV"),
        DgsProperty("convLvProfile", "i", "convLvProfile", py_name="convLvProfile"),
        DgsProperty("convertGA", "i", "convertGA", py_name="convertGA"),
        DgsProperty("dependenceGA", "i", "dependenceGA", py_name="dependenceGA"),
        DgsProperty("convertRel", "i", "convertRel", py_name="convertRel"),
        DgsProperty("convertCha", "i", "convertCha", py_name="convertCha"),
        DgsProperty("allOrUserCha", "i", "allOrUserCha", py_name="allOrUserCha"),
        DgsProperty("estMethod", "i", "estMethod", py_name="estMethod"),
        DgsProperty("addRndToVar", "i", "addRndToVar", py_name="addRndToVar"),
        DgsProperty("histAlgo", "i", "histAlgo", py_name="histAlgo"),
        DgsProperty("useTimeRange", "i", "useTimeRange", py_name="useTimeRange"),
        DgsProperty("correlation", "i", "correlation", py_name="correlation"),
        DgsProperty("fr_corr", "i", "fr_corr", py_name="fr_corr"),
        DgsProperty("order", "r", "order", py_name="order"),
        DgsProperty("gnrl_modif", "i", "gnrl_modif", py_name="gnrl_modif"),
        DgsProperty("root_id", "p", "root_id", py_name="root_id"),
        DgsProperty("inputGA", "p", "inputGA", py_name="inputGA"),
        DgsProperty("inputRel", "p", "inputRel", py_name="inputRel"),
        DgsProperty("inputCha", "p", "inputCha", py_name="inputCha"),
        DgsProperty("pTimeRange", "p", "pTimeRange", py_name="pTimeRange"),
        DgsProperty("pCorrelation", "p", "pCorrelation", py_name="pCorrelation"),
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
        self.convertPV: int = 0
        self.convLvProfile: int = 0
        self.convertGA: int = 0
        self.dependenceGA: int = 0
        self.convertRel: int = 0
        self.convertCha: int = 0
        self.allOrUserCha: int = 0
        self.estMethod: int = 0
        self.addRndToVar: int = 0
        self.histAlgo: int = 0
        self.useTimeRange: int = 0
        self.correlation: int = 0
        self.fr_corr: int = 0
        self.order: float = 0.0
        self.gnrl_modif: int = 0
        self.root_id: str | None = None
        self.inputGA: str | None = None
        self.inputRel: str | None = None
        self.inputCha: str | None = None
        self.pTimeRange: str | None = None
        self.pCorrelation: str | None = None
        self.tmpVals: List[float | None] = list()
        self.raw_pfd_payload: bytes | None = None

    def numeric_vectors(self) -> Tuple[List[float | None], ...]:
        """Return source vectors in field order.

        :return: Ordered source vectors.
        """
        return (self.tmpVals,)

    def reference_vectors(self) -> Tuple[List[str | None], ...]:
        """Return source vectors in field order.

        :return: Ordered source vectors.
        """
        return ()

    @classmethod
    def parse_line(cls, line: str, header_map: dict[str, int]) -> ComRndest:
        """Read stored vectors and text.

        :param line: Complete DGS record.
        :param header_map: Column names and indices.
        :return: Parsed source object.
        """
        parts: List[str] = split_dgs_line(line)
        obj: ComRndest = super().parse_line(line, header_map)
        obj.tmpVals = parse_dgs_bounded_float_vector(parts, header_map, "tmpVals", len(header_map))
        return obj

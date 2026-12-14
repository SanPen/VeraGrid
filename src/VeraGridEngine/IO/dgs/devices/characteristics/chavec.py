# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsexactoptionalproperty import DgsExactOptionalProperty
from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty



from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement
from VeraGridEngine.IO.dgs.devices._parsing import parse_dgs_bounded_float_vector, split_dgs_line



class ChaVec(DGSElement):
    __slots__ = (
        "ID",
        "loc_name",
        "fold_id",
        "scale",
        "usage",
        "approx",
        "vector_SIZEROW",
        "vector_0",
        "vector_1",
        "vector_2",
        "chr_name",
        "for_name",
        "dat_src",
        "gnrl_modby",
        "exponent",
        "iSchemeStatus",
        "degree",
        "useExponent",
        "gnrl_modif",
        "vector",
        "raw_pfd_payload",
        "desc",
        "typemetadata_version",
        "typemetadata_key",
        "typemetadata_changeLog",
        "root_id",
    )
    element_type = 'ChaVec'
    properties_list = [
        DgsProperty('ID', 'a:40', 'DGS field ID (a:40)', py_name='ID'),
        DgsProperty('loc_name', 'a:40', 'DGS field loc_name (a:40)', py_name='loc_name'),
        DgsProperty('fold_id', 'p', 'DGS field fold_id (p)', py_name='fold_id'),
        DgsProperty('scale', 'p', 'DGS field scale (p)', py_name='scale'),
        DgsProperty('usage', 'i', 'DGS field usage (i)', py_name='usage'),
        DgsProperty('approx', 'i', 'DGS field approx (i)', py_name='approx'),
        DgsProperty('vector:SIZEROW', 'i', 'DGS field vector:SIZEROW (i)', py_name='vector_SIZEROW'),
        DgsProperty('vector:0', 'r', 'DGS field vector:0 (r)', py_name='vector_0'),
        DgsProperty('vector:1', 'r', 'DGS field vector:1 (r)', py_name='vector_1'),
        DgsProperty('vector:2', 'r', 'DGS field vector:2 (r)', py_name='vector_2'),
        DgsExactOptionalProperty("chr_name", "a:40", "Stored ChaVec field chr_name", py_name="chr_name", optional=True),
        DgsExactOptionalProperty("for_name", "a:100", "Stored ChaVec field for_name", py_name="for_name", optional=True),
        DgsExactOptionalProperty("dat_src", "a:6", "Stored ChaVec field dat_src", py_name="dat_src", optional=True),
        DgsExactOptionalProperty("gnrl_modby", "a:80", "Stored ChaVec field gnrl_modby", py_name="gnrl_modby", optional=True),
        DgsExactOptionalProperty("exponent", "a:6", "Stored ChaVec field exponent", py_name="exponent", optional=True),
        DgsExactOptionalProperty("iSchemeStatus", "i", "Stored ChaVec field iSchemeStatus", py_name="iSchemeStatus", optional=True),
        DgsExactOptionalProperty("degree", "i", "Stored ChaVec field degree", py_name="degree", optional=True),
        DgsExactOptionalProperty("useExponent", "i", "Stored ChaVec field useExponent", py_name="useExponent", optional=True),
        DgsExactOptionalProperty("gnrl_modif", "i", "Stored ChaVec field gnrl_modif", py_name="gnrl_modif", optional=True),
        DgsExactOptionalProperty("desc", "a:2048", "Stored description", py_name="desc", optional=True),
        DgsExactOptionalProperty("typemetadata_version", "a:2048", "Stored metadata version", py_name="typemetadata_version", optional=True),
        DgsExactOptionalProperty("typemetadata_key", "a:2048", "Stored metadata key", py_name="typemetadata_key", optional=True),
        DgsExactOptionalProperty("typemetadata_changeLog", "a:2048", "Stored metadata change log", py_name="typemetadata_changeLog", optional=True),
        DgsProperty("root_id", "p", "Source root", py_name="root_id", optional=True),
    ]

    def __init__(self) -> None:
        self.ID: str = ""
        self.loc_name: str = ""
        self.fold_id: str = ""
        self.scale: str = ""
        self.usage: int = 0
        self.approx: int = 0
        self.vector_SIZEROW: int = 0
        self.vector_0: float = 0.0
        self.vector_1: float = 0.0
        self.vector_2: float = 0.0
        self.chr_name: str | None = None
        self.for_name: str | None = None
        self.dat_src: str | None = None
        self.gnrl_modby: str | None = None
        self.exponent: str | None = None
        self.iSchemeStatus: int | None = None
        self.degree: int | None = None
        self.useExponent: int | None = None
        self.gnrl_modif: int | None = None
        self.vector: list[float | None] = list()
        self.raw_pfd_payload: bytes | None = None
        self.desc: str | None = None
        self.typemetadata_version: str | None = None
        self.typemetadata_key: str | None = None
        self.typemetadata_changeLog: str | None = None
        self.root_id: str | None = None

    @classmethod
    def parse_line(cls, line: str, header_map: dict[str, int]) -> "ChaVec":
        """Parse the complete characteristic vector.

        :param line: DGS data row.
        :param header_map: Column positions.
        :return: Characteristic with its values.
        """
        obj: ChaVec = super().parse_line(line, header_map)
        parts: list[str] = split_dgs_line(line)
        obj.vector = parse_dgs_bounded_float_vector(parts, header_map, "vector", len(header_map))
        return obj

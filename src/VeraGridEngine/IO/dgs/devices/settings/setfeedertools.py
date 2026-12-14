# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty

from typing import Any, Dict, List, Tuple


from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement
from VeraGridEngine.IO.dgs.devices._parsing import parse_dgs_bounded_float_vector, parse_dgs_reference_vector, split_dgs_line



class SetFeedertools(DGSElement):
    """PowerFactory SetFeedertools source settings."""

    __slots__ = ('ID', 'fold_id', 'loc_name', 'chr_name', 'for_name', 'dat_src', 'gnrl_modby', 'iSchemeStatus', 'vtol', 'gnrl_modif', 'root_id', 'newvolt', 'ph_tech', 'status', 'pTypOld', 'pTypNew', 'raw_pfd_payload',)
    element_type = "SetFeedertools"
    pfd_field_kinds = [('loc_name', 200), ('chr_name', 200), ('for_name', 200), ('dat_src', 200), ('gnrl_modby', 200), ('iSchemeStatus', 101), ('vtol', 102), ('gnrl_modif', 104), ('newvolt', 300), ('ph_tech', 300), ('status', 300), ('dataExtBlob', 303), ('root_id', 400), ('fold_id', 400), ('pTypOld', 401), ('pTypNew', 401), ('charact', 500)]
    numeric_names = ('newvolt', 'ph_tech', 'status')
    reference_names = ('pTypOld', 'pTypNew')
    properties_list = [
        DgsProperty("ID", "a:40", "ID", py_name="ID"),
        DgsProperty("fold_id", "p", "fold_id", py_name="fold_id"),
        DgsProperty("loc_name", "a:80", "loc_name", py_name="loc_name"),
        DgsProperty("chr_name", "a:40", "chr_name", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "for_name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "dat_src", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "gnrl_modby", py_name="gnrl_modby"),
        DgsProperty("iSchemeStatus", "i", "iSchemeStatus", py_name="iSchemeStatus"),
        DgsProperty("vtol", "r", "vtol", py_name="vtol"),
        DgsProperty("gnrl_modif", "i", "gnrl_modif", py_name="gnrl_modif"),
        DgsProperty("root_id", "p", "root_id", py_name="root_id"),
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
        self.iSchemeStatus: int = 0
        self.vtol: float = 0.0
        self.gnrl_modif: int = 0
        self.root_id: str | None = None
        self.newvolt: List[float | None] = list()
        self.ph_tech: List[float | None] = list()
        self.status: List[float | None] = list()
        self.pTypOld: List[str | None] = list()
        self.pTypNew: List[str | None] = list()
        self.raw_pfd_payload: bytes | None = None

    def numeric_vectors(self) -> Tuple[List[float | None], ...]:
        """Return source vectors in field order.

        :return: Ordered source vectors.
        """
        return (self.newvolt, self.ph_tech, self.status)

    def reference_vectors(self) -> Tuple[List[str | None], ...]:
        """Return source vectors in field order.

        :return: Ordered source vectors.
        """
        return (self.pTypOld, self.pTypNew)

    @classmethod
    def parse_line(cls, line: str, header_map: dict[str, int]) -> SetFeedertools:
        """Read stored vectors and text.

        :param line: Complete DGS record.
        :param header_map: Column names and indices.
        :return: Parsed source object.
        """
        parts: List[str] = split_dgs_line(line)
        obj: SetFeedertools = super().parse_line(line, header_map)
        obj.newvolt = parse_dgs_bounded_float_vector(parts, header_map, "newvolt", len(header_map))
        obj.ph_tech = parse_dgs_bounded_float_vector(parts, header_map, "ph_tech", len(header_map))
        obj.status = parse_dgs_bounded_float_vector(parts, header_map, "status", len(header_map))
        obj.pTypOld = parse_dgs_reference_vector(parts, header_map, "pTypOld")
        obj.pTypNew = parse_dgs_reference_vector(parts, header_map, "pTypNew")
        return obj

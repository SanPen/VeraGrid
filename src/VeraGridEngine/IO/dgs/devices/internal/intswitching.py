# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty

from typing import Any, Dict, List


from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement
from VeraGridEngine.IO.dgs.devices._parsing import dgs_get, parse_dgs_real_matrix, parse_dgs_reference_vector, parse_dgs_size, split_dgs_line



class IntSwitching(DGSElement):
    """PowerFactory switching matrix and its referenced elements."""

    __slots__ = ('ID', 'fold_id', 'loc_name', 'chr_name', 'for_name', 'dat_src', 'gnrl_modby', 'appr_modby', 'iSchemeStatus', 'appr_status', 'gnrl_modif', 'appr_modif', 'desc', 'root_id', "MyMatrix", "matrix_columns", "Switches", "Faults", "raw_pfd_payload")
    element_type = "IntSwitching"
    pfd_field_kinds = [('loc_name', 200), ('chr_name', 200), ('for_name', 200), ('dat_src', 200), ('gnrl_modby', 200), ('appr_modby', 200), ('iSchemeStatus', 101), ('appr_status', 101), ('gnrl_modif', 104), ('appr_modif', 104), ('MyMatrix', 301), ('desc', 302), ('dataExtBlob', 303), ('root_id', 400), ('fold_id', 400), ('Switches', 401), ('Faults', 401), ('charact', 500)]
    properties_list = [
        DgsProperty("ID", "a:40", "ID", py_name="ID"),
        DgsProperty("fold_id", "p", "fold_id", py_name="fold_id"),
        DgsProperty("loc_name", "a:80", "loc_name", py_name="loc_name"),
        DgsProperty("chr_name", "a:40", "chr_name", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "for_name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "dat_src", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "gnrl_modby", py_name="gnrl_modby"),
        DgsProperty("appr_modby", "a:80", "appr_modby", py_name="appr_modby"),
        DgsProperty("iSchemeStatus", "i", "iSchemeStatus", py_name="iSchemeStatus"),
        DgsProperty("appr_status", "i", "appr_status", py_name="appr_status"),
        DgsProperty("gnrl_modif", "i", "gnrl_modif", py_name="gnrl_modif"),
        DgsProperty("appr_modif", "i", "appr_modif", py_name="appr_modif"),
        DgsProperty("desc", "a:2048", "desc", py_name="desc"),
        DgsProperty("root_id", "p", "root_id", py_name="root_id"),
    ]

    def __init__(self) -> None:
        """Initialize source switching settings.

        :return: None.
        """
        self.ID: str = ""
        self.fold_id: str | None = None
        self.loc_name: str = ""
        self.chr_name: str = ""
        self.for_name: str = ""
        self.dat_src: str = ""
        self.gnrl_modby: str = ""
        self.appr_modby: str = ""
        self.iSchemeStatus: int = 0
        self.appr_status: int = 0
        self.gnrl_modif: int = 0
        self.appr_modif: int = 0
        self.desc: str = ""
        self.root_id: str | None = None
        self.MyMatrix: List[List[float | None]] = list()
        self.matrix_columns: int = 0
        self.Switches: List[str | None] = list()
        self.Faults: List[str | None] = list()
        self.raw_pfd_payload: bytes | None = None

    @classmethod
    def parse_line(cls, line: str, header_map: dict[str, int]) -> IntSwitching:
        """Read the matrix, element references and description.

        :param line: DGS record.
        :param header_map: Column names and indices.
        :return: Parsed switching object.
        """
        parts: List[str] = split_dgs_line(line)
        obj: IntSwitching = super().parse_line(line, header_map)
        obj.MyMatrix = parse_dgs_real_matrix(parts, header_map, "MyMatrix")
        obj.matrix_columns = parse_dgs_size(dgs_get(parts, header_map, "MyMatrix:SIZECOL"))
        obj.Switches = parse_dgs_reference_vector(parts, header_map, "Switches")
        obj.Faults = parse_dgs_reference_vector(parts, header_map, "Faults")
        raw_desc: str | None = dgs_get(parts, header_map, "desc")
        if raw_desc is not None and raw_desc != "*":
            obj.desc = raw_desc
        else:
            pass
        return obj

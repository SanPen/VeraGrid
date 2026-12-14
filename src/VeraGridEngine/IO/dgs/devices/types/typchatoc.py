# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty

from typing import Any, Dict, List


from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement
from VeraGridEngine.IO.dgs.devices._parsing import dgs_get, parse_dgs_real_matrix, parse_dgs_size, parse_dgs_string_vector, split_dgs_line



class TypChatoc(DGSElement):
    """PowerFactory time-overcurrent characteristic, including its curve matrix."""

    __slots__ = ("ID", "loc_name", "fold_id", "chr_name", "for_name", "dat_src", "gnrl_modby", "rTp", "rResetT",
                 "rudeftmin", "rudeftmax", "iSchemeStatus", "i_use", "i_type", "i_multx", "i_curves", "i_drawt",
                 "tresunit", "imin", "imax", "tmin", "gnrl_modif", "typemetadata_version", "typemetadata_key",
                 "typemetadata_changeLog", "vmat", "expr", "root_id", "vmat_SIZECOL", "raw_pfd_payload")
    element_type = "TypChatoc"
    properties_list = [
        DgsProperty("ID", "a:40", "Object ID", py_name="ID"),
        DgsProperty("loc_name", "a:80", "Name", py_name="loc_name"),
        DgsProperty("fold_id", "p", "Parent", py_name="fold_id"),
        DgsProperty("chr_name", "a:40", "Description", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "Foreign name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "Data source", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "Last modifying user", py_name="gnrl_modby"),
        DgsProperty("rTp", "a:80", "Time multiplier range", py_name="rTp"),
        DgsProperty("rResetT", "a:80", "Reset time range", py_name="rResetT"),
        DgsProperty("rudeftmin", "a:80", "Minimum time range", py_name="rudeftmin"),
        DgsProperty("rudeftmax", "a:80", "Maximum time range", py_name="rudeftmax"),
        DgsProperty("iSchemeStatus", "i", "Scheme status", py_name="iSchemeStatus"),
        DgsProperty("i_use", "i", "Use option", py_name="i_use"),
        DgsProperty("i_type", "i", "Characteristic type", py_name="i_type"),
        DgsProperty("i_multx", "i", "Current multiplier option", py_name="i_multx"),
        DgsProperty("i_curves", "i", "Curve count", py_name="i_curves"),
        DgsProperty("i_drawt", "i", "Drawing option", py_name="i_drawt"),
        DgsProperty("tresunit", "i", "Reset time unit", py_name="tresunit"),
        DgsProperty("imin", "r", "Minimum current", py_name="imin"),
        DgsProperty("imax", "r", "Maximum current", py_name="imax"),
        DgsProperty("tmin", "r", "Minimum time", py_name="tmin"),
        DgsProperty("gnrl_modif", "i", "Modification timestamp", py_name="gnrl_modif"),
        DgsProperty("root_id", "p", "Source root", py_name="root_id", optional=True),
    ]

    def __init__(self) -> None:
        """Initialize characteristic fields and variable-length data.

        :return: None.
        """
        self.ID: str = ""
        self.loc_name: str = ""
        self.fold_id: str | None = None
        self.chr_name: str = ""
        self.for_name: str = ""
        self.dat_src: str = ""
        self.gnrl_modby: str = ""
        self.rTp: str = ""
        self.rResetT: str = ""
        self.rudeftmin: str = ""
        self.rudeftmax: str = ""
        self.iSchemeStatus: int = 0
        self.i_use: int = 0
        self.i_type: int = 0
        self.i_multx: int = 0
        self.i_curves: int = 0
        self.i_drawt: int = 0
        self.tresunit: int = 0
        self.imin: float = 0.0
        self.imax: float = 0.0
        self.tmin: float = 0.0
        self.gnrl_modif: int = 0
        self.typemetadata_version: str = ""
        self.typemetadata_key: str = ""
        self.typemetadata_changeLog: str = ""
        self.vmat: List[List[float | None]] = list()
        self.expr: str = ""
        self.root_id: str | None = None
        self.vmat_SIZECOL: int = 0
        self.raw_pfd_payload: bytes | None = None

    @classmethod
    def parse_line(cls, line: str, header_map: dict[str, int]) -> TypChatoc:
        """Read the characteristic matrix and expression lines.

        :param line: Complete DGS record.
        :param header_map: Column names and indices.
        :return: Parsed protection characteristic.
        """
        parts: List[str] = split_dgs_line(line)
        obj: TypChatoc = super().parse_line(line, header_map)
        version: str | None = parse_dgs_string_vector(parts, header_map, "typemetadata_version")
        key: str | None = parse_dgs_string_vector(parts, header_map, "typemetadata_key")
        change_log: str | None = parse_dgs_string_vector(parts, header_map, "typemetadata_changeLog")
        if version is not None:
            obj.typemetadata_version = version
        else:
            pass
        if key is not None:
            obj.typemetadata_key = key
        else:
            pass
        if change_log is not None:
            obj.typemetadata_changeLog = change_log
        else:
            pass
        rows: int = parse_dgs_size(dgs_get(parts, header_map, "vmat:SIZEROW"))
        columns: int = parse_dgs_size(dgs_get(parts, header_map, "vmat:SIZECOL"))
        if rows <= len(header_map) and columns <= len(header_map) and rows * columns <= len(header_map):
            obj.vmat_SIZECOL = columns
            obj.vmat = parse_dgs_real_matrix(parts, header_map, "vmat")
        else:
            pass
        raw_expr: str | None = parse_dgs_string_vector(parts, header_map, "expr")
        if raw_expr is not None:
            obj.expr = raw_expr
        else:
            pass
        return obj

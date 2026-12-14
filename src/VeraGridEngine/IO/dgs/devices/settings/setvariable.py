# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty

from typing import Any, Dict, List


from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement
from VeraGridEngine.IO.dgs.devices._parsing import dgs_get, split_dgs_line



class SetVariable(DGSElement):
    """PowerFactory SetVariable command settings."""

    __slots__ = ('ID', 'fold_id', 'loc_name', 'chr_name', 'for_name', 'dat_src', 'gnrl_modby', 'filtvar', 'digunit', 'cdigexp', 'userunit', 'cuserexp', 'iSchemeStatus', 'digexp', 'userexp', 'ufacA', 'ufacB', 'gnrl_modif', 'filtclass', 'root_id', "raw_pfd_payload")
    element_type = "SetVariable"
    pfd_field_kinds = [('loc_name', 200), ('chr_name', 200), ('for_name', 200), ('dat_src', 200), ('gnrl_modby', 200), ('filtvar', 200), ('digunit', 200), ('cdigexp', 200), ('userunit', 200), ('cuserexp', 200), ('iSchemeStatus', 101), ('digexp', 101), ('userexp', 101), ('ufacA', 103), ('ufacB', 103), ('gnrl_modif', 104), ('filtclass', 302), ('dataExtBlob', 303), ('root_id', 400), ('fold_id', 400), ('charact', 500)]
    properties_list = [
        DgsProperty("ID", "a:40", "ID", py_name="ID"),
        DgsProperty("fold_id", "p", "fold_id", py_name="fold_id"),
        DgsProperty("loc_name", "a:80", "loc_name", py_name="loc_name"),
        DgsProperty("chr_name", "a:40", "chr_name", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "for_name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "dat_src", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "gnrl_modby", py_name="gnrl_modby"),
        DgsProperty("filtvar", "a:80", "filtvar", py_name="filtvar"),
        DgsProperty("digunit", "a:80", "digunit", py_name="digunit"),
        DgsProperty("cdigexp", "a:6", "cdigexp", py_name="cdigexp"),
        DgsProperty("userunit", "a:80", "userunit", py_name="userunit"),
        DgsProperty("cuserexp", "a:6", "cuserexp", py_name="cuserexp"),
        DgsProperty("iSchemeStatus", "i", "iSchemeStatus", py_name="iSchemeStatus"),
        DgsProperty("digexp", "i", "digexp", py_name="digexp"),
        DgsProperty("userexp", "i", "userexp", py_name="userexp"),
        DgsProperty("ufacA", "r", "ufacA", py_name="ufacA"),
        DgsProperty("ufacB", "r", "ufacB", py_name="ufacB"),
        DgsProperty("gnrl_modif", "i", "gnrl_modif", py_name="gnrl_modif"),
        DgsProperty("filtclass", "a:2048", "filtclass", py_name="filtclass"),
        DgsProperty("root_id", "p", "root_id", py_name="root_id"),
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
        self.filtvar: str = ""
        self.digunit: str = ""
        self.cdigexp: str = ""
        self.userunit: str = ""
        self.cuserexp: str = ""
        self.iSchemeStatus: int = 0
        self.digexp: int = 0
        self.userexp: int = 0
        self.ufacA: float = 0.0
        self.ufacB: float = 0.0
        self.gnrl_modif: int = 0
        self.filtclass: str = ""
        self.root_id: str | None = None
        self.raw_pfd_payload: bytes | None = None

    @classmethod
    def parse_line(cls, line: str, header_map: dict[str, int]) -> SetVariable:
        """Read command text without trimming it.

        :param line: Complete DGS record.
        :param header_map: Column names and indices.
        :return: Parsed source command.
        """
        parts: List[str] = split_dgs_line(line)
        obj: SetVariable = super().parse_line(line, header_map)
        raw_filtclass: str | None = dgs_get(parts, header_map, "filtclass")
        if raw_filtclass is not None and raw_filtclass != "*":
            obj.filtclass = raw_filtclass
        else:
            pass
        return obj

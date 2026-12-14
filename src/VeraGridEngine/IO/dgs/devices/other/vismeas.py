# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty

from typing import Any, Dict, List


from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement
from VeraGridEngine.IO.dgs.devices._parsing import parse_dgs_bounded_float_vector, split_dgs_line



class VisMeas(DGSElement):
    """PowerFactory VisMeas plot display."""

    __slots__ = ('ID', 'fold_id', 'loc_name', 'chr_name', 'for_name', 'dat_src', 'gnrl_modby', 'Variable', 'aleg', 'inum', 'iSchemeStatus', 'FrmVis', 'Depth', 'iBordFont', 'Color', 'fit', 'ishort', 'ityp', 'ileg', 'ichar', 'ipost', 'istl', 'istl_hor', 'ibar', 'Stack', 'min', 'max', 'gnrl_modif', 'root_id', 'pObj', "Position", "raw_pfd_payload")
    element_type = "VisMeas"
    pfd_field_kinds = [('loc_name', 200), ('chr_name', 200), ('for_name', 200), ('dat_src', 200), ('gnrl_modby', 200), ('Variable', 200), ('aleg', 200), ('inum', 200), ('iSchemeStatus', 101), ('FrmVis', 101), ('Depth', 101), ('iBordFont', 101), ('Color', 101), ('fit', 101), ('ishort', 101), ('ityp', 101), ('ileg', 101), ('ichar', 101), ('ipost', 101), ('istl', 101), ('istl_hor', 101), ('ibar', 101), ('Stack', 102), ('min', 102), ('max', 102), ('Position', 202), ('gnrl_modif', 104), ('root_id', 400), ('fold_id', 400), ('pObj', 400), ('charact', 500), ('Utils', 500)]
    properties_list = [
        DgsProperty("ID", "a:40", "ID", py_name="ID"),
        DgsProperty("fold_id", "p", "fold_id", py_name="fold_id"),
        DgsProperty("loc_name", "a:80", "loc_name", py_name="loc_name"),
        DgsProperty("chr_name", "a:40", "chr_name", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "for_name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "dat_src", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "gnrl_modby", py_name="gnrl_modby"),
        DgsProperty("Variable", "a:512", "Variable", py_name="Variable"),
        DgsProperty("aleg", "a:512", "aleg", py_name="aleg"),
        DgsProperty("inum", "a:6", "inum", py_name="inum"),
        DgsProperty("iSchemeStatus", "i", "iSchemeStatus", py_name="iSchemeStatus"),
        DgsProperty("FrmVis", "i", "FrmVis", py_name="FrmVis"),
        DgsProperty("Depth", "i", "Depth", py_name="Depth"),
        DgsProperty("iBordFont", "i", "iBordFont", py_name="iBordFont"),
        DgsProperty("Color", "i", "Color", py_name="Color"),
        DgsProperty("fit", "i", "fit", py_name="fit"),
        DgsProperty("ishort", "i", "ishort", py_name="ishort"),
        DgsProperty("ityp", "i", "ityp", py_name="ityp"),
        DgsProperty("ileg", "i", "ileg", py_name="ileg"),
        DgsProperty("ichar", "i", "ichar", py_name="ichar"),
        DgsProperty("ipost", "i", "ipost", py_name="ipost"),
        DgsProperty("istl", "i", "istl", py_name="istl"),
        DgsProperty("istl_hor", "i", "istl_hor", py_name="istl_hor"),
        DgsProperty("ibar", "i", "ibar", py_name="ibar"),
        DgsProperty("Stack", "r", "Stack", py_name="Stack"),
        DgsProperty("min", "r", "min", py_name="min"),
        DgsProperty("max", "r", "max", py_name="max"),
        DgsProperty("gnrl_modif", "i", "gnrl_modif", py_name="gnrl_modif"),
        DgsProperty("root_id", "p", "root_id", py_name="root_id"),
        DgsProperty("pObj", "p", "pObj", py_name="pObj"),
    ]

    def __init__(self) -> None:
        """Initialize plot display settings.

        :return: None.
        """
        self.ID: str = ""
        self.fold_id: str | None = None
        self.loc_name: str = ""
        self.chr_name: str = ""
        self.for_name: str = ""
        self.dat_src: str = ""
        self.gnrl_modby: str = ""
        self.Variable: str = ""
        self.aleg: str = ""
        self.inum: str = ""
        self.iSchemeStatus: int = 0
        self.FrmVis: int = 0
        self.Depth: int = 0
        self.iBordFont: int = 0
        self.Color: int = 0
        self.fit: int = 0
        self.ishort: int = 0
        self.ityp: int = 0
        self.ileg: int = 0
        self.ichar: int = 0
        self.ipost: int = 0
        self.istl: int = 0
        self.istl_hor: int = 0
        self.ibar: int = 0
        self.Stack: float = 0.0
        self.min: float = 0.0
        self.max: float = 0.0
        self.gnrl_modif: int = 0
        self.root_id: str | None = None
        self.pObj: str | None = None
        self.Position: List[float | None] = list()
        self.raw_pfd_payload: bytes | None = None

    @classmethod
    def parse_line(cls, line: str, header_map: dict[str, int]) -> VisMeas:
        """Read geometry and source text.

        :param line: Complete DGS record.
        :param header_map: Column names and indices.
        :return: Parsed plot display.
        """
        parts: List[str] = split_dgs_line(line)
        obj: VisMeas = super().parse_line(line, header_map)
        obj.Position = parse_dgs_bounded_float_vector(parts, header_map, "Position", 4)
        return obj

# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty

from typing import Any, Dict, List, Tuple


from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement
from VeraGridEngine.IO.dgs.devices._parsing import dgs_get, parse_dgs_bounded_float_vector, split_dgs_line



class VisBitmap(DGSElement):
    """PowerFactory VisBitmap source settings."""

    __slots__ = ('ID', 'fold_id', 'loc_name', 'chr_name', 'for_name', 'dat_src', 'gnrl_modby', 'aleg', 'iSchemeStatus', 'FrmVis', 'Depth', 'iBordFont', 'AdaptSize', 'ileg', 'Stack', 'gnrl_modif', 'FileName', 'root_id', 'Position', 'raw_pfd_payload',)
    element_type = "VisBitmap"
    pfd_field_kinds = [('loc_name', 200), ('chr_name', 200), ('for_name', 200), ('dat_src', 200), ('gnrl_modby', 200), ('aleg', 200), ('iSchemeStatus', 101), ('FrmVis', 101), ('Depth', 101), ('iBordFont', 101), ('AdaptSize', 101), ('ileg', 101), ('Stack', 102), ('Position', 202), ('gnrl_modif', 104), ('FileName', 307), ('root_id', 400), ('fold_id', 400), ('charact', 500), ('Utils', 500)]
    numeric_names = ()
    reference_names = ()
    properties_list = [
        DgsProperty("ID", "a:40", "ID", py_name="ID"),
        DgsProperty("fold_id", "p", "fold_id", py_name="fold_id"),
        DgsProperty("loc_name", "a:80", "loc_name", py_name="loc_name"),
        DgsProperty("chr_name", "a:40", "chr_name", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "for_name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "dat_src", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "gnrl_modby", py_name="gnrl_modby"),
        DgsProperty("aleg", "a:512", "aleg", py_name="aleg"),
        DgsProperty("iSchemeStatus", "i", "iSchemeStatus", py_name="iSchemeStatus"),
        DgsProperty("FrmVis", "i", "FrmVis", py_name="FrmVis"),
        DgsProperty("Depth", "i", "Depth", py_name="Depth"),
        DgsProperty("iBordFont", "i", "iBordFont", py_name="iBordFont"),
        DgsProperty("AdaptSize", "i", "AdaptSize", py_name="AdaptSize"),
        DgsProperty("ileg", "i", "ileg", py_name="ileg"),
        DgsProperty("Stack", "r", "Stack", py_name="Stack"),
        DgsProperty("gnrl_modif", "i", "gnrl_modif", py_name="gnrl_modif"),
        DgsProperty("FileName", "a:2048", "FileName", py_name="FileName"),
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
        self.aleg: str = ""
        self.iSchemeStatus: int = 0
        self.FrmVis: int = 0
        self.Depth: int = 0
        self.iBordFont: int = 0
        self.AdaptSize: int = 0
        self.ileg: int = 0
        self.Stack: float = 0.0
        self.gnrl_modif: int = 0
        self.FileName: str = ""
        self.root_id: str | None = None
        self.Position: List[float | None] = list()
        self.raw_pfd_payload: bytes | None = None

    def numeric_vectors(self) -> Tuple[List[float | None], ...]:
        """Return source vectors in field order.

        :return: Ordered source vectors.
        """
        return ()

    def reference_vectors(self) -> Tuple[List[str | None], ...]:
        """Return source vectors in field order.

        :return: Ordered source vectors.
        """
        return ()

    @classmethod
    def parse_line(cls, line: str, header_map: dict[str, int]) -> VisBitmap:
        """Read stored vectors and text.

        :param line: Complete DGS record.
        :param header_map: Column names and indices.
        :return: Parsed source object.
        """
        parts: List[str] = split_dgs_line(line)
        obj: VisBitmap = super().parse_line(line, header_map)
        obj.Position = parse_dgs_bounded_float_vector(parts, header_map, "Position", 4)
        raw_FileName: str | None = dgs_get(parts, header_map, "FileName")
        if raw_FileName is not None and raw_FileName != "*":
            obj.FileName = raw_FileName
        else:
            pass
        return obj

# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty

from typing import Any, Dict, List, Tuple


from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement
from VeraGridEngine.IO.dgs.devices._parsing import dgs_get, parse_dgs_bounded_float_vector, split_dgs_line



class VisText(DGSElement):
    """PowerFactory VisText source settings."""

    __slots__ = ('ID', 'fold_id', 'loc_name', 'chr_name', 'for_name', 'dat_src', 'gnrl_modby', 'iSchemeStatus', 'FrmVis', 'Depth', 'iBordFont', 'moveable', 'fr_dist', 'shw_table', 'hor_width', 'ver_width', 'hor_style', 'ver_style', 'Font', 'FontCol', 'Stack', 'lne_dist', 'gnrl_modif', 'Text', 'root_id', 'Position', 'raw_pfd_payload',)
    element_type = "VisText"
    pfd_field_kinds = [('loc_name', 200), ('chr_name', 200), ('for_name', 200), ('dat_src', 200), ('gnrl_modby', 200), ('iSchemeStatus', 101), ('FrmVis', 101), ('Depth', 101), ('iBordFont', 101), ('moveable', 101), ('fr_dist', 101), ('shw_table', 101), ('hor_width', 101), ('ver_width', 101), ('hor_style', 101), ('ver_style', 101), ('Font', 101), ('FontCol', 101), ('Stack', 102), ('Position', 202), ('lne_dist', 103), ('gnrl_modif', 104), ('Text', 302), ('root_id', 400), ('fold_id', 400), ('charact', 500), ('Utils', 500)]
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
        DgsProperty("iSchemeStatus", "i", "iSchemeStatus", py_name="iSchemeStatus"),
        DgsProperty("FrmVis", "i", "FrmVis", py_name="FrmVis"),
        DgsProperty("Depth", "i", "Depth", py_name="Depth"),
        DgsProperty("iBordFont", "i", "iBordFont", py_name="iBordFont"),
        DgsProperty("moveable", "i", "moveable", py_name="moveable"),
        DgsProperty("fr_dist", "i", "fr_dist", py_name="fr_dist"),
        DgsProperty("shw_table", "i", "shw_table", py_name="shw_table"),
        DgsProperty("hor_width", "i", "hor_width", py_name="hor_width"),
        DgsProperty("ver_width", "i", "ver_width", py_name="ver_width"),
        DgsProperty("hor_style", "i", "hor_style", py_name="hor_style"),
        DgsProperty("ver_style", "i", "ver_style", py_name="ver_style"),
        DgsProperty("Font", "i", "Font", py_name="Font"),
        DgsProperty("FontCol", "i", "FontCol", py_name="FontCol"),
        DgsProperty("Stack", "r", "Stack", py_name="Stack"),
        DgsProperty("lne_dist", "r", "lne_dist", py_name="lne_dist"),
        DgsProperty("gnrl_modif", "i", "gnrl_modif", py_name="gnrl_modif"),
        DgsProperty("Text", "a:2048", "Text", py_name="Text"),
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
        self.FrmVis: int = 0
        self.Depth: int = 0
        self.iBordFont: int = 0
        self.moveable: int = 0
        self.fr_dist: int = 0
        self.shw_table: int = 0
        self.hor_width: int = 0
        self.ver_width: int = 0
        self.hor_style: int = 0
        self.ver_style: int = 0
        self.Font: int = 0
        self.FontCol: int = 0
        self.Stack: float = 0.0
        self.lne_dist: float = 0.0
        self.gnrl_modif: int = 0
        self.Text: str = ""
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
    def parse_line(cls, line: str, header_map: dict[str, int]) -> VisText:
        """Read stored vectors and text.

        :param line: Complete DGS record.
        :param header_map: Column names and indices.
        :return: Parsed source object.
        """
        parts: List[str] = split_dgs_line(line)
        obj: VisText = super().parse_line(line, header_map)
        obj.Position = parse_dgs_bounded_float_vector(parts, header_map, "Position", 4)
        raw_Text: str | None = dgs_get(parts, header_map, "Text")
        if raw_Text is not None and raw_Text != "*":
            obj.Text = raw_Text
        else:
            pass
        return obj

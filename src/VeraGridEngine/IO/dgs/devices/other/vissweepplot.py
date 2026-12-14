# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty

from typing import Any, Dict, List, Tuple


from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement
from VeraGridEngine.IO.dgs.devices._parsing import dgs_get, parse_dgs_bounded_float_vector, parse_dgs_reference_vector, split_dgs_line



class VisSweepplot(DGSElement):
    """PowerFactory VisSweepplot source settings."""

    __slots__ = ('ID', 'fold_id', 'loc_name', 'chr_name', 'for_name', 'dat_src', 'gnrl_modby', 'subResName', 'iSchemeStatus', 'outserv', 'FrmVis', 'Depth', 'iBordFont', 'lengthUnit', 'AutoCol', 'AutoStl', 'AutoWdt', 'refColor', 'refStyle', 'refWidth', 'yfit', 'Stack', 'ymin', 'ymax', 'xmin', 'xmax', 'gnrl_modif', 'selectedVars', 'thresholdVars', 'root_id', 'typ_id', 'path', 'refDevice', 'Color', 'Style', 'Width', 'Objects', 'thresholdElms', 'Position', 'raw_pfd_payload',)
    element_type = "VisSweepplot"
    pfd_field_kinds = [('loc_name', 200), ('chr_name', 200), ('for_name', 200), ('dat_src', 200), ('gnrl_modby', 200), ('subResName', 200), ('iSchemeStatus', 101), ('outserv', 101), ('FrmVis', 101), ('Depth', 101), ('iBordFont', 101), ('lengthUnit', 101), ('AutoCol', 101), ('AutoStl', 101), ('AutoWdt', 101), ('refColor', 101), ('refStyle', 101), ('refWidth', 101), ('yfit', 101), ('Stack', 102), ('Position', 202), ('ymin', 103), ('ymax', 103), ('xmin', 103), ('xmax', 103), ('gnrl_modif', 104), ('Color', 300), ('Style', 300), ('Width', 300), ('selectedVars', 302), ('thresholdVars', 302), ('root_id', 400), ('fold_id', 400), ('typ_id', 400), ('path', 400), ('refDevice', 400), ('Objects', 401), ('thresholdElms', 401), ('charact', 500), ('Utils', 500)]
    numeric_names = ('Color', 'Style', 'Width')
    reference_names = ('Objects', 'thresholdElms')
    properties_list = [
        DgsProperty("ID", "a:40", "ID", py_name="ID"),
        DgsProperty("fold_id", "p", "fold_id", py_name="fold_id"),
        DgsProperty("loc_name", "a:80", "loc_name", py_name="loc_name"),
        DgsProperty("chr_name", "a:40", "chr_name", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "for_name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "dat_src", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "gnrl_modby", py_name="gnrl_modby"),
        DgsProperty("subResName", "a:80", "subResName", py_name="subResName"),
        DgsProperty("iSchemeStatus", "i", "iSchemeStatus", py_name="iSchemeStatus"),
        DgsProperty("outserv", "i", "outserv", py_name="outserv"),
        DgsProperty("FrmVis", "i", "FrmVis", py_name="FrmVis"),
        DgsProperty("Depth", "i", "Depth", py_name="Depth"),
        DgsProperty("iBordFont", "i", "iBordFont", py_name="iBordFont"),
        DgsProperty("lengthUnit", "i", "lengthUnit", py_name="lengthUnit"),
        DgsProperty("AutoCol", "i", "AutoCol", py_name="AutoCol"),
        DgsProperty("AutoStl", "i", "AutoStl", py_name="AutoStl"),
        DgsProperty("AutoWdt", "i", "AutoWdt", py_name="AutoWdt"),
        DgsProperty("refColor", "i", "refColor", py_name="refColor"),
        DgsProperty("refStyle", "i", "refStyle", py_name="refStyle"),
        DgsProperty("refWidth", "i", "refWidth", py_name="refWidth"),
        DgsProperty("yfit", "i", "yfit", py_name="yfit"),
        DgsProperty("Stack", "r", "Stack", py_name="Stack"),
        DgsProperty("ymin", "r", "ymin", py_name="ymin"),
        DgsProperty("ymax", "r", "ymax", py_name="ymax"),
        DgsProperty("xmin", "r", "xmin", py_name="xmin"),
        DgsProperty("xmax", "r", "xmax", py_name="xmax"),
        DgsProperty("gnrl_modif", "i", "gnrl_modif", py_name="gnrl_modif"),
        DgsProperty("selectedVars", "a:2048", "selectedVars", py_name="selectedVars"),
        DgsProperty("thresholdVars", "a:2048", "thresholdVars", py_name="thresholdVars"),
        DgsProperty("root_id", "p", "root_id", py_name="root_id"),
        DgsProperty("typ_id", "p", "typ_id", py_name="typ_id"),
        DgsProperty("path", "p", "path", py_name="path"),
        DgsProperty("refDevice", "p", "refDevice", py_name="refDevice"),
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
        self.subResName: str = ""
        self.iSchemeStatus: int = 0
        self.outserv: int = 0
        self.FrmVis: int = 0
        self.Depth: int = 0
        self.iBordFont: int = 0
        self.lengthUnit: int = 0
        self.AutoCol: int = 0
        self.AutoStl: int = 0
        self.AutoWdt: int = 0
        self.refColor: int = 0
        self.refStyle: int = 0
        self.refWidth: int = 0
        self.yfit: int = 0
        self.Stack: float = 0.0
        self.ymin: float = 0.0
        self.ymax: float = 0.0
        self.xmin: float = 0.0
        self.xmax: float = 0.0
        self.gnrl_modif: int = 0
        self.selectedVars: str = ""
        self.thresholdVars: str = ""
        self.root_id: str | None = None
        self.typ_id: str | None = None
        self.path: str | None = None
        self.refDevice: str | None = None
        self.Color: List[float | None] = list()
        self.Style: List[float | None] = list()
        self.Width: List[float | None] = list()
        self.Objects: List[str | None] = list()
        self.thresholdElms: List[str | None] = list()
        self.Position: List[float | None] = list()
        self.raw_pfd_payload: bytes | None = None

    def numeric_vectors(self) -> Tuple[List[float | None], ...]:
        """Return source vectors in field order.

        :return: Ordered source vectors.
        """
        return (self.Color, self.Style, self.Width)

    def reference_vectors(self) -> Tuple[List[str | None], ...]:
        """Return source vectors in field order.

        :return: Ordered source vectors.
        """
        return (self.Objects, self.thresholdElms)

    @classmethod
    def parse_line(cls, line: str, header_map: dict[str, int]) -> VisSweepplot:
        """Read stored vectors and text.

        :param line: Complete DGS record.
        :param header_map: Column names and indices.
        :return: Parsed source object.
        """
        parts: List[str] = split_dgs_line(line)
        obj: VisSweepplot = super().parse_line(line, header_map)
        obj.Position = parse_dgs_bounded_float_vector(parts, header_map, "Position", 4)
        obj.Color = parse_dgs_bounded_float_vector(parts, header_map, "Color", len(header_map))
        obj.Style = parse_dgs_bounded_float_vector(parts, header_map, "Style", len(header_map))
        obj.Width = parse_dgs_bounded_float_vector(parts, header_map, "Width", len(header_map))
        obj.Objects = parse_dgs_reference_vector(parts, header_map, "Objects")
        obj.thresholdElms = parse_dgs_reference_vector(parts, header_map, "thresholdElms")
        raw_selectedVars: str | None = dgs_get(parts, header_map, "selectedVars")
        if raw_selectedVars is not None and raw_selectedVars != "*":
            obj.selectedVars = raw_selectedVars
        else:
            pass
        raw_thresholdVars: str | None = dgs_get(parts, header_map, "thresholdVars")
        if raw_thresholdVars is not None and raw_thresholdVars != "*":
            obj.thresholdVars = raw_thresholdVars
        else:
            pass
        return obj

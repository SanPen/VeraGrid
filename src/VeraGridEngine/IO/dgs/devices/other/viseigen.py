# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty

from typing import Any, Dict, List, Tuple


from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement
from VeraGridEngine.IO.dgs.devices._parsing import dgs_get, parse_dgs_bounded_float_vector, split_dgs_line



class VisEigen(DGSElement):
    """PowerFactory VisEigen source settings."""

    __slots__ = ('ID', 'fold_id', 'loc_name', 'chr_name', 'for_name', 'dat_src', 'gnrl_modby', 'iSchemeStatus', 'outserv', 'FrmVis', 'Depth', 'iBordFont', 'y_val', 'lColor', 'rColor', 'shw_leg', 'shw_stb', 'stb_color', 'stb_brush', 'stb_width', 'filter', 'fil_no', 'fil_val', 'fil_sel', 'fil_osc', 'fil_x', 'fil_y', 'adp_scl', 'autoscl_x', 'autoscl_y', 'Stack', 'fil_xmin', 'fil_xmax', 'fil_ymin_img', 'fil_ymax_img', 'fil_ymin_fre', 'fil_ymax_fre', 'x_max', 'x_min', 'y_max', 'y_min', 'gnrl_modif', 'sel_idx', 'root_id', 'typ_id', 'pRes_user', 'Position', 'raw_pfd_payload',)
    element_type = "VisEigen"
    pfd_field_kinds = [('loc_name', 200), ('chr_name', 200), ('for_name', 200), ('dat_src', 200), ('gnrl_modby', 200), ('iSchemeStatus', 101), ('outserv', 101), ('FrmVis', 101), ('Depth', 101), ('iBordFont', 101), ('y_val', 101), ('lColor', 101), ('rColor', 101), ('shw_leg', 101), ('shw_stb', 101), ('stb_color', 101), ('stb_brush', 101), ('stb_width', 101), ('filter', 101), ('fil_no', 101), ('fil_val', 101), ('fil_sel', 101), ('fil_osc', 101), ('fil_x', 101), ('fil_y', 101), ('adp_scl', 101), ('autoscl_x', 101), ('autoscl_y', 101), ('Stack', 102), ('fil_xmin', 102), ('fil_xmax', 102), ('fil_ymin_img', 102), ('fil_ymax_img', 102), ('fil_ymin_fre', 102), ('fil_ymax_fre', 102), ('x_max', 102), ('x_min', 102), ('y_max', 102), ('y_min', 102), ('Position', 202), ('gnrl_modif', 104), ('sel_idx', 302), ('root_id', 400), ('fold_id', 400), ('typ_id', 400), ('pRes_user', 400), ('charact', 500), ('Utils', 500)]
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
        DgsProperty("outserv", "i", "outserv", py_name="outserv"),
        DgsProperty("FrmVis", "i", "FrmVis", py_name="FrmVis"),
        DgsProperty("Depth", "i", "Depth", py_name="Depth"),
        DgsProperty("iBordFont", "i", "iBordFont", py_name="iBordFont"),
        DgsProperty("y_val", "i", "y_val", py_name="y_val"),
        DgsProperty("lColor", "i", "lColor", py_name="lColor"),
        DgsProperty("rColor", "i", "rColor", py_name="rColor"),
        DgsProperty("shw_leg", "i", "shw_leg", py_name="shw_leg"),
        DgsProperty("shw_stb", "i", "shw_stb", py_name="shw_stb"),
        DgsProperty("stb_color", "i", "stb_color", py_name="stb_color"),
        DgsProperty("stb_brush", "i", "stb_brush", py_name="stb_brush"),
        DgsProperty("stb_width", "i", "stb_width", py_name="stb_width"),
        DgsProperty("filter", "i", "filter", py_name="filter"),
        DgsProperty("fil_no", "i", "fil_no", py_name="fil_no"),
        DgsProperty("fil_val", "i", "fil_val", py_name="fil_val"),
        DgsProperty("fil_sel", "i", "fil_sel", py_name="fil_sel"),
        DgsProperty("fil_osc", "i", "fil_osc", py_name="fil_osc"),
        DgsProperty("fil_x", "i", "fil_x", py_name="fil_x"),
        DgsProperty("fil_y", "i", "fil_y", py_name="fil_y"),
        DgsProperty("adp_scl", "i", "adp_scl", py_name="adp_scl"),
        DgsProperty("autoscl_x", "i", "autoscl_x", py_name="autoscl_x"),
        DgsProperty("autoscl_y", "i", "autoscl_y", py_name="autoscl_y"),
        DgsProperty("Stack", "r", "Stack", py_name="Stack"),
        DgsProperty("fil_xmin", "r", "fil_xmin", py_name="fil_xmin"),
        DgsProperty("fil_xmax", "r", "fil_xmax", py_name="fil_xmax"),
        DgsProperty("fil_ymin_img", "r", "fil_ymin_img", py_name="fil_ymin_img"),
        DgsProperty("fil_ymax_img", "r", "fil_ymax_img", py_name="fil_ymax_img"),
        DgsProperty("fil_ymin_fre", "r", "fil_ymin_fre", py_name="fil_ymin_fre"),
        DgsProperty("fil_ymax_fre", "r", "fil_ymax_fre", py_name="fil_ymax_fre"),
        DgsProperty("x_max", "r", "x_max", py_name="x_max"),
        DgsProperty("x_min", "r", "x_min", py_name="x_min"),
        DgsProperty("y_max", "r", "y_max", py_name="y_max"),
        DgsProperty("y_min", "r", "y_min", py_name="y_min"),
        DgsProperty("gnrl_modif", "i", "gnrl_modif", py_name="gnrl_modif"),
        DgsProperty("sel_idx", "a:2048", "sel_idx", py_name="sel_idx"),
        DgsProperty("root_id", "p", "root_id", py_name="root_id"),
        DgsProperty("typ_id", "p", "typ_id", py_name="typ_id"),
        DgsProperty("pRes_user", "p", "pRes_user", py_name="pRes_user"),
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
        self.outserv: int = 0
        self.FrmVis: int = 0
        self.Depth: int = 0
        self.iBordFont: int = 0
        self.y_val: int = 0
        self.lColor: int = 0
        self.rColor: int = 0
        self.shw_leg: int = 0
        self.shw_stb: int = 0
        self.stb_color: int = 0
        self.stb_brush: int = 0
        self.stb_width: int = 0
        self.filter: int = 0
        self.fil_no: int = 0
        self.fil_val: int = 0
        self.fil_sel: int = 0
        self.fil_osc: int = 0
        self.fil_x: int = 0
        self.fil_y: int = 0
        self.adp_scl: int = 0
        self.autoscl_x: int = 0
        self.autoscl_y: int = 0
        self.Stack: float = 0.0
        self.fil_xmin: float = 0.0
        self.fil_xmax: float = 0.0
        self.fil_ymin_img: float = 0.0
        self.fil_ymax_img: float = 0.0
        self.fil_ymin_fre: float = 0.0
        self.fil_ymax_fre: float = 0.0
        self.x_max: float = 0.0
        self.x_min: float = 0.0
        self.y_max: float = 0.0
        self.y_min: float = 0.0
        self.gnrl_modif: int = 0
        self.sel_idx: str = ""
        self.root_id: str | None = None
        self.typ_id: str | None = None
        self.pRes_user: str | None = None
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
    def parse_line(cls, line: str, header_map: dict[str, int]) -> VisEigen:
        """Read stored vectors and text.

        :param line: Complete DGS record.
        :param header_map: Column names and indices.
        :return: Parsed source object.
        """
        parts: List[str] = split_dgs_line(line)
        obj: VisEigen = super().parse_line(line, header_map)
        obj.Position = parse_dgs_bounded_float_vector(parts, header_map, "Position", 4)
        raw_sel_idx: str | None = dgs_get(parts, header_map, "sel_idx")
        if raw_sel_idx is not None and raw_sel_idx != "*":
            obj.sel_idx = raw_sel_idx
        else:
            pass
        return obj

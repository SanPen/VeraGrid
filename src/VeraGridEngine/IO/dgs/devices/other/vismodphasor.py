# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty

from typing import Any, Dict, List, Tuple


from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement
from VeraGridEngine.IO.dgs.devices._parsing import dgs_get, parse_dgs_bounded_float_vector, parse_dgs_reference_vector, split_dgs_line



class VisModphasor(DGSElement):
    """PowerFactory VisModphasor source settings."""

    __slots__ = ('ID', 'fold_id', 'loc_name', 'chr_name', 'for_name', 'dat_src', 'gnrl_modby', 'relSigs', 'iSchemeStatus', 'outserv', 'FrmVis', 'Depth', 'iBordFont', 'iopt_which', 'values', 'filter', 'fil_no', 'fil_val', 'fil_sel', 'vec_style', 'vec_color', 'vec_width', 'poi_width', 'shw_circ', 'shw_leg', 'shw_gleg', 'cluster', 'cluster_lim', 'autoScale', 'Stack', 'ref_r', 'ref_i', 'min_mag', 'maxRadius', 'gnrl_modif', 'pSelSig', 'root_id', 'typ_id', 'pRes_user', 'pSelGen', 'Position', 'raw_pfd_payload',)
    element_type = "VisModphasor"
    pfd_field_kinds = [('loc_name', 200), ('chr_name', 200), ('for_name', 200), ('dat_src', 200), ('gnrl_modby', 200), ('relSigs', 200), ('iSchemeStatus', 101), ('outserv', 101), ('FrmVis', 101), ('Depth', 101), ('iBordFont', 101), ('iopt_which', 101), ('values', 101), ('filter', 101), ('fil_no', 101), ('fil_val', 101), ('fil_sel', 101), ('vec_style', 101), ('vec_color', 101), ('vec_width', 101), ('poi_width', 101), ('shw_circ', 101), ('shw_leg', 101), ('shw_gleg', 101), ('cluster', 101), ('cluster_lim', 101), ('autoScale', 101), ('Stack', 102), ('Position', 202), ('ref_r', 103), ('ref_i', 103), ('min_mag', 103), ('maxRadius', 103), ('gnrl_modif', 104), ('pSelSig', 302), ('root_id', 400), ('fold_id', 400), ('typ_id', 400), ('pRes_user', 400), ('pSelGen', 401), ('charact', 500), ('Utils', 500)]
    numeric_names = ()
    reference_names = ('pSelGen',)
    properties_list = [
        DgsProperty("ID", "a:40", "ID", py_name="ID"),
        DgsProperty("fold_id", "p", "fold_id", py_name="fold_id"),
        DgsProperty("loc_name", "a:80", "loc_name", py_name="loc_name"),
        DgsProperty("chr_name", "a:40", "chr_name", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "for_name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "dat_src", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "gnrl_modby", py_name="gnrl_modby"),
        DgsProperty("relSigs", "a:82", "relSigs", py_name="relSigs"),
        DgsProperty("iSchemeStatus", "i", "iSchemeStatus", py_name="iSchemeStatus"),
        DgsProperty("outserv", "i", "outserv", py_name="outserv"),
        DgsProperty("FrmVis", "i", "FrmVis", py_name="FrmVis"),
        DgsProperty("Depth", "i", "Depth", py_name="Depth"),
        DgsProperty("iBordFont", "i", "iBordFont", py_name="iBordFont"),
        DgsProperty("iopt_which", "i", "iopt_which", py_name="iopt_which"),
        DgsProperty("values", "i", "values", py_name="values"),
        DgsProperty("filter", "i", "filter", py_name="filter"),
        DgsProperty("fil_no", "i", "fil_no", py_name="fil_no"),
        DgsProperty("fil_val", "i", "fil_val", py_name="fil_val"),
        DgsProperty("fil_sel", "i", "fil_sel", py_name="fil_sel"),
        DgsProperty("vec_style", "i", "vec_style", py_name="vec_style"),
        DgsProperty("vec_color", "i", "vec_color", py_name="vec_color"),
        DgsProperty("vec_width", "i", "vec_width", py_name="vec_width"),
        DgsProperty("poi_width", "i", "poi_width", py_name="poi_width"),
        DgsProperty("shw_circ", "i", "shw_circ", py_name="shw_circ"),
        DgsProperty("shw_leg", "i", "shw_leg", py_name="shw_leg"),
        DgsProperty("shw_gleg", "i", "shw_gleg", py_name="shw_gleg"),
        DgsProperty("cluster", "i", "cluster", py_name="cluster"),
        DgsProperty("cluster_lim", "i", "cluster_lim", py_name="cluster_lim"),
        DgsProperty("autoScale", "i", "autoScale", py_name="autoScale"),
        DgsProperty("Stack", "r", "Stack", py_name="Stack"),
        DgsProperty("ref_r", "r", "ref_r", py_name="ref_r"),
        DgsProperty("ref_i", "r", "ref_i", py_name="ref_i"),
        DgsProperty("min_mag", "r", "min_mag", py_name="min_mag"),
        DgsProperty("maxRadius", "r", "maxRadius", py_name="maxRadius"),
        DgsProperty("gnrl_modif", "i", "gnrl_modif", py_name="gnrl_modif"),
        DgsProperty("pSelSig", "a:2048", "pSelSig", py_name="pSelSig"),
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
        self.relSigs: str = ""
        self.iSchemeStatus: int = 0
        self.outserv: int = 0
        self.FrmVis: int = 0
        self.Depth: int = 0
        self.iBordFont: int = 0
        self.iopt_which: int = 0
        self.values: int = 0
        self.filter: int = 0
        self.fil_no: int = 0
        self.fil_val: int = 0
        self.fil_sel: int = 0
        self.vec_style: int = 0
        self.vec_color: int = 0
        self.vec_width: int = 0
        self.poi_width: int = 0
        self.shw_circ: int = 0
        self.shw_leg: int = 0
        self.shw_gleg: int = 0
        self.cluster: int = 0
        self.cluster_lim: int = 0
        self.autoScale: int = 0
        self.Stack: float = 0.0
        self.ref_r: float = 0.0
        self.ref_i: float = 0.0
        self.min_mag: float = 0.0
        self.maxRadius: float = 0.0
        self.gnrl_modif: int = 0
        self.pSelSig: str = ""
        self.root_id: str | None = None
        self.typ_id: str | None = None
        self.pRes_user: str | None = None
        self.pSelGen: List[str | None] = list()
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
        return (self.pSelGen,)

    @classmethod
    def parse_line(cls, line: str, header_map: dict[str, int]) -> VisModphasor:
        """Read stored vectors and text.

        :param line: Complete DGS record.
        :param header_map: Column names and indices.
        :return: Parsed source object.
        """
        parts: List[str] = split_dgs_line(line)
        obj: VisModphasor = super().parse_line(line, header_map)
        obj.Position = parse_dgs_bounded_float_vector(parts, header_map, "Position", 4)
        obj.pSelGen = parse_dgs_reference_vector(parts, header_map, "pSelGen")
        raw_pSelSig: str | None = dgs_get(parts, header_map, "pSelSig")
        if raw_pSelSig is not None and raw_pSelSig != "*":
            obj.pSelSig = raw_pSelSig
        else:
            pass
        return obj

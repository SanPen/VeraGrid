# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty

from typing import Any, Dict, List, Tuple


from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement
from VeraGridEngine.IO.dgs.devices._parsing import parse_dgs_bounded_float_vector, parse_dgs_reference_vector, split_dgs_line



class ComAuditreport(DGSElement):
    """PowerFactory ComAuditreport source settings."""

    __slots__ = ('ID', 'fold_id', 'loc_name', 'chr_name', 'for_name', 'dat_src', 'gnrl_modby', 'addoptions', 'iSchemeStatus', 'iopt_coord', 'iopt_trip', 'iopt_fct', 'iopt_style', 'iopt_sel', 'useBreaker', 'order', 'coordMargin', 'safetyMargin', 'defaultDelay', 'gnrl_modif', 'root_id', 'p_res', 'colours', 'coordSev', 'trip3ph', 'trip2ph', 'trip1ph', 'trip3phSev', 'trip2phSev', 'trip1phSev', 'clearingTime', 'fctSev', 'vecCritTime', 'p_sel', 'vecCritElm', 'raw_pfd_payload',)
    element_type = "ComAuditreport"
    pfd_field_kinds = [('loc_name', 200), ('chr_name', 200), ('for_name', 200), ('dat_src', 200), ('gnrl_modby', 200), ('addoptions', 200), ('iSchemeStatus', 101), ('iopt_coord', 101), ('iopt_trip', 101), ('iopt_fct', 101), ('iopt_style', 101), ('iopt_sel', 101), ('useBreaker', 101), ('order', 102), ('coordMargin', 102), ('safetyMargin', 102), ('defaultDelay', 102), ('gnrl_modif', 104), ('colours', 300), ('coordSev', 300), ('trip3ph', 300), ('trip2ph', 300), ('trip1ph', 300), ('trip3phSev', 300), ('trip2phSev', 300), ('trip1phSev', 300), ('clearingTime', 300), ('fctSev', 300), ('vecCritTime', 300), ('dataExtBlob', 303), ('root_id', 400), ('fold_id', 400), ('p_res', 400), ('p_sel', 401), ('vecCritElm', 401), ('charact', 500)]
    numeric_names = ('colours', 'coordSev', 'trip3ph', 'trip2ph', 'trip1ph', 'trip3phSev', 'trip2phSev', 'trip1phSev', 'clearingTime', 'fctSev', 'vecCritTime')
    reference_names = ('p_sel', 'vecCritElm')
    properties_list = [
        DgsProperty("ID", "a:40", "ID", py_name="ID"),
        DgsProperty("fold_id", "p", "fold_id", py_name="fold_id"),
        DgsProperty("loc_name", "a:80", "loc_name", py_name="loc_name"),
        DgsProperty("chr_name", "a:40", "chr_name", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "for_name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "dat_src", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "gnrl_modby", py_name="gnrl_modby"),
        DgsProperty("addoptions", "a:512", "addoptions", py_name="addoptions"),
        DgsProperty("iSchemeStatus", "i", "iSchemeStatus", py_name="iSchemeStatus"),
        DgsProperty("iopt_coord", "i", "iopt_coord", py_name="iopt_coord"),
        DgsProperty("iopt_trip", "i", "iopt_trip", py_name="iopt_trip"),
        DgsProperty("iopt_fct", "i", "iopt_fct", py_name="iopt_fct"),
        DgsProperty("iopt_style", "i", "iopt_style", py_name="iopt_style"),
        DgsProperty("iopt_sel", "i", "iopt_sel", py_name="iopt_sel"),
        DgsProperty("useBreaker", "i", "useBreaker", py_name="useBreaker"),
        DgsProperty("order", "r", "order", py_name="order"),
        DgsProperty("coordMargin", "r", "coordMargin", py_name="coordMargin"),
        DgsProperty("safetyMargin", "r", "safetyMargin", py_name="safetyMargin"),
        DgsProperty("defaultDelay", "r", "defaultDelay", py_name="defaultDelay"),
        DgsProperty("gnrl_modif", "i", "gnrl_modif", py_name="gnrl_modif"),
        DgsProperty("root_id", "p", "root_id", py_name="root_id"),
        DgsProperty("p_res", "p", "p_res", py_name="p_res"),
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
        self.addoptions: str = ""
        self.iSchemeStatus: int = 0
        self.iopt_coord: int = 0
        self.iopt_trip: int = 0
        self.iopt_fct: int = 0
        self.iopt_style: int = 0
        self.iopt_sel: int = 0
        self.useBreaker: int = 0
        self.order: float = 0.0
        self.coordMargin: float = 0.0
        self.safetyMargin: float = 0.0
        self.defaultDelay: float = 0.0
        self.gnrl_modif: int = 0
        self.root_id: str | None = None
        self.p_res: str | None = None
        self.colours: List[float | None] = list()
        self.coordSev: List[float | None] = list()
        self.trip3ph: List[float | None] = list()
        self.trip2ph: List[float | None] = list()
        self.trip1ph: List[float | None] = list()
        self.trip3phSev: List[float | None] = list()
        self.trip2phSev: List[float | None] = list()
        self.trip1phSev: List[float | None] = list()
        self.clearingTime: List[float | None] = list()
        self.fctSev: List[float | None] = list()
        self.vecCritTime: List[float | None] = list()
        self.p_sel: List[str | None] = list()
        self.vecCritElm: List[str | None] = list()
        self.raw_pfd_payload: bytes | None = None

    def numeric_vectors(self) -> Tuple[List[float | None], ...]:
        """Return source vectors in field order.

        :return: Ordered source vectors.
        """
        return (self.colours, self.coordSev, self.trip3ph, self.trip2ph, self.trip1ph, self.trip3phSev, self.trip2phSev, self.trip1phSev, self.clearingTime, self.fctSev, self.vecCritTime)

    def reference_vectors(self) -> Tuple[List[str | None], ...]:
        """Return source vectors in field order.

        :return: Ordered source vectors.
        """
        return (self.p_sel, self.vecCritElm)

    @classmethod
    def parse_line(cls, line: str, header_map: dict[str, int]) -> ComAuditreport:
        """Read stored vectors and text.

        :param line: Complete DGS record.
        :param header_map: Column names and indices.
        :return: Parsed source object.
        """
        parts: List[str] = split_dgs_line(line)
        obj: ComAuditreport = super().parse_line(line, header_map)
        obj.colours = parse_dgs_bounded_float_vector(parts, header_map, "colours", len(header_map))
        obj.coordSev = parse_dgs_bounded_float_vector(parts, header_map, "coordSev", len(header_map))
        obj.trip3ph = parse_dgs_bounded_float_vector(parts, header_map, "trip3ph", len(header_map))
        obj.trip2ph = parse_dgs_bounded_float_vector(parts, header_map, "trip2ph", len(header_map))
        obj.trip1ph = parse_dgs_bounded_float_vector(parts, header_map, "trip1ph", len(header_map))
        obj.trip3phSev = parse_dgs_bounded_float_vector(parts, header_map, "trip3phSev", len(header_map))
        obj.trip2phSev = parse_dgs_bounded_float_vector(parts, header_map, "trip2phSev", len(header_map))
        obj.trip1phSev = parse_dgs_bounded_float_vector(parts, header_map, "trip1phSev", len(header_map))
        obj.clearingTime = parse_dgs_bounded_float_vector(parts, header_map, "clearingTime", len(header_map))
        obj.fctSev = parse_dgs_bounded_float_vector(parts, header_map, "fctSev", len(header_map))
        obj.vecCritTime = parse_dgs_bounded_float_vector(parts, header_map, "vecCritTime", len(header_map))
        obj.p_sel = parse_dgs_reference_vector(parts, header_map, "p_sel")
        obj.vecCritElm = parse_dgs_reference_vector(parts, header_map, "vecCritElm")
        return obj

# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsexactoptionalproperty import DgsExactOptionalProperty
from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty

from typing import Any, Dict, List


from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement
from VeraGridEngine.IO.dgs.devices._parsing import parse_dgs_bounded_float_vector, parse_dgs_real_matrix, parse_dgs_string_vector, split_dgs_line



class IntQlim(DGSElement):
    """PowerFactory generator capability curve and voltage-dependent limits."""
    __slots__ = (
        "ID",
        "loc_name",
        "fold_id",
        "inputmod",
        "voltagedep",
        "active_power",
        "reactive_power_min",
        "reactive_power_max",
        "cap_P", "cap_Qmn", "cap_Qmx", "cap_Ppu", "cap_Qmnpu", "cap_Qmxpu",
        "volevel", "volevelpu", "psetpoin", "psetpoinpu", "MatrixQmax", "MatQmaxpu", "MatrixQmin",
        "MatQminpu", "pfd_desc", "pfd_root_id", "raw_pfd_payload",
        "chr_name",
        "for_name",
        "dat_src",
        "gnrl_modby",
        "appr_modby",
        "iSchemeStatus",
        "appr_status",
        "gnrl_modif",
        "appr_modif",
    )
    element_type = 'IntQlim'
    properties_list = [
        DgsProperty('ID', 'a:40', 'Unique identifier for DGS file', py_name='ID'),
        DgsProperty('loc_name', 'a:80', 'Name', py_name='loc_name'),
        DgsProperty('fold_id', 'p', 'In Folder', py_name='fold_id'),
        DgsProperty('inputmod', 'i', 'Input mode: 1 in p.u. of the machine, 0 in MW and Mvar', py_name='inputmod'),
        DgsProperty('voltagedep', 'i', 'Voltage-dependent capability', py_name='voltagedep'),
        DgsProperty('root_id', 'p', 'Source root', py_name='pfd_root_id', optional=True),
        DgsExactOptionalProperty("chr_name", "a:40", "Stored IntQlim field chr_name", py_name="chr_name", optional=True),
        DgsExactOptionalProperty("for_name", "a:100", "Stored IntQlim field for_name", py_name="for_name", optional=True),
        DgsExactOptionalProperty("dat_src", "a:6", "Stored IntQlim field dat_src", py_name="dat_src", optional=True),
        DgsExactOptionalProperty("gnrl_modby", "a:80", "Stored IntQlim field gnrl_modby", py_name="gnrl_modby", optional=True),
        DgsExactOptionalProperty("appr_modby", "a:80", "Stored IntQlim field appr_modby", py_name="appr_modby", optional=True),
        DgsExactOptionalProperty("iSchemeStatus", "i", "Stored IntQlim field iSchemeStatus", py_name="iSchemeStatus", optional=True),
        DgsExactOptionalProperty("appr_status", "i", "Stored IntQlim field appr_status", py_name="appr_status", optional=True),
        DgsExactOptionalProperty("gnrl_modif", "i", "Stored IntQlim field gnrl_modif", py_name="gnrl_modif", optional=True),
        DgsExactOptionalProperty("appr_modif", "i", "Stored IntQlim field appr_modif", py_name="appr_modif", optional=True),
    ]

    def __init__(self) -> None:
        self.ID: str = ""
        self.loc_name: str = ""
        self.fold_id: str = ""
        self.inputmod: int = 0
        self.voltagedep: int = 0
        self.active_power: List[float] = list()
        self.reactive_power_min: List[float] = list()
        self.reactive_power_max: List[float] = list()
        self.cap_P: List[float | None] = list()
        self.cap_Qmn: List[float | None] = list()
        self.cap_Qmx: List[float | None] = list()
        self.cap_Ppu: List[float | None] = list()
        self.cap_Qmnpu: List[float | None] = list()
        self.cap_Qmxpu: List[float | None] = list()
        self.volevel: List[float | None] = list()
        self.volevelpu: List[float | None] = list()
        self.psetpoin: List[float | None] = list()
        self.psetpoinpu: List[float | None] = list()
        self.MatrixQmax: List[List[float | None]] = list()
        self.MatQmaxpu: List[List[float | None]] = list()
        self.MatrixQmin: List[List[float | None]] = list()
        self.MatQminpu: List[List[float | None]] = list()
        self.pfd_desc: str = ""
        self.pfd_root_id: str | None = None
        self.raw_pfd_payload: bytes | None = None
        self.chr_name: str | None = None
        self.for_name: str | None = None
        self.dat_src: str | None = None
        self.gnrl_modby: str | None = None
        self.appr_modby: str | None = None
        self.iSchemeStatus: int | None = None
        self.appr_status: int | None = None
        self.gnrl_modif: int | None = None
        self.appr_modif: int | None = None

    @classmethod
    def parse_line(cls, line: str, header_map: dict[str, int]) -> "IntQlim":
        """Read the capability points in the units the curve declares.

        A curve with a missing point is left empty, so its machines keep their
        declared limits instead of the import failing on an optional table.

        :param line: Raw DGS line.
        :param header_map: Column index by header name.
        :return: Parsed capability curve.
        """
        obj: IntQlim = super().parse_line(line, header_map)
        parts: List[str] = split_dgs_line(line)
        obj.cap_P = parse_dgs_bounded_float_vector(parts, header_map, "cap_P", len(header_map))
        obj.cap_Qmn = parse_dgs_bounded_float_vector(parts, header_map, "cap_Qmn", len(header_map))
        obj.cap_Qmx = parse_dgs_bounded_float_vector(parts, header_map, "cap_Qmx", len(header_map))
        obj.cap_Ppu = parse_dgs_bounded_float_vector(parts, header_map, "cap_Ppu", len(header_map))
        obj.cap_Qmnpu = parse_dgs_bounded_float_vector(parts, header_map, "cap_Qmnpu", len(header_map))
        obj.cap_Qmxpu = parse_dgs_bounded_float_vector(parts, header_map, "cap_Qmxpu", len(header_map))
        obj.volevel = parse_dgs_bounded_float_vector(parts, header_map, "volevel", len(header_map))
        obj.volevelpu = parse_dgs_bounded_float_vector(parts, header_map, "volevelpu", len(header_map))
        obj.psetpoin = parse_dgs_bounded_float_vector(parts, header_map, "psetpoin", len(header_map))
        obj.psetpoinpu = parse_dgs_bounded_float_vector(parts, header_map, "psetpoinpu", len(header_map))
        obj.MatrixQmax = parse_dgs_real_matrix(parts, header_map, "MatrixQmax")
        obj.MatQmaxpu = parse_dgs_real_matrix(parts, header_map, "MatQmaxpu")
        obj.MatrixQmin = parse_dgs_real_matrix(parts, header_map, "MatrixQmin")
        obj.MatQminpu = parse_dgs_real_matrix(parts, header_map, "MatQminpu")
        obj.pfd_desc = parse_dgs_string_vector(parts, header_map, "desc") or ""
        suffix: str
        if obj.inputmod == 1:
            suffix = "pu"
        else:
            suffix = ""
        if suffix:
            active_power: List[float | None] = obj.cap_Ppu
            reactive_power_min: List[float | None] = obj.cap_Qmnpu
            reactive_power_max: List[float | None] = obj.cap_Qmxpu
        else:
            active_power = obj.cap_P
            reactive_power_min = obj.cap_Qmn
            reactive_power_max = obj.cap_Qmx
        if (len(active_power) == len(reactive_power_min) == len(reactive_power_max)
                and None not in active_power + reactive_power_min + reactive_power_max):
            obj.active_power = active_power
            obj.reactive_power_min = reactive_power_min
            obj.reactive_power_max = reactive_power_max
        else:
            pass
        return obj

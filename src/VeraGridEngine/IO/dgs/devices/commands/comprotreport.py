# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty

from typing import Any, Dict, List


from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement
from VeraGridEngine.IO.dgs.devices._parsing import dgs_get, split_dgs_line



class ComProtreport(DGSElement):
    """PowerFactory ComProtreport command settings."""

    __slots__ = ('ID', 'fold_id', 'loc_name', 'chr_name', 'for_name', 'dat_src', 'gnrl_modby', 'addoptions', 'iSchemeStatus', 'iopt_ctvt', 'iopt_oc', 'iopt_dist', 'iopt_volt', 'iopt_freq', 'iopt_device', 'deci_priA', 'deci_secA', 'deci_priOhm', 'deci_secOhm', 'deci_priV', 'deci_secV', 'deci_Hz', 'deci_Hzdt', 'deci_pu', 'deci_s', 'iopt_incltrf', 'iopt_onlyset', 'iopt_block', 'iopt_funcode', 'oc_phase', 'oc_earth', 'volt_phase', 'volt_earth', 'dist_phase', 'dist_earth', 'freq_phase', 'order', 'gnrl_modif', 'info_select', 'oc_select', 'volt_select', 'root_id', 'p_selection', "raw_pfd_payload")
    element_type = "ComProtreport"
    pfd_field_kinds = [('loc_name', 200), ('chr_name', 200), ('for_name', 200), ('dat_src', 200), ('gnrl_modby', 200), ('addoptions', 200), ('iSchemeStatus', 101), ('iopt_ctvt', 101), ('iopt_oc', 101), ('iopt_dist', 101), ('iopt_volt', 101), ('iopt_freq', 101), ('iopt_device', 101), ('deci_priA', 101), ('deci_secA', 101), ('deci_priOhm', 101), ('deci_secOhm', 101), ('deci_priV', 101), ('deci_secV', 101), ('deci_Hz', 101), ('deci_Hzdt', 101), ('deci_pu', 101), ('deci_s', 101), ('iopt_incltrf', 101), ('iopt_onlyset', 101), ('iopt_block', 101), ('iopt_funcode', 101), ('oc_phase', 101), ('oc_earth', 101), ('volt_phase', 101), ('volt_earth', 101), ('dist_phase', 101), ('dist_earth', 101), ('freq_phase', 101), ('order', 102), ('gnrl_modif', 104), ('info_select', 302), ('oc_select', 302), ('volt_select', 302), ('dataExtBlob', 303), ('root_id', 400), ('fold_id', 400), ('p_selection', 400), ('charact', 500)]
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
        DgsProperty("iopt_ctvt", "i", "iopt_ctvt", py_name="iopt_ctvt"),
        DgsProperty("iopt_oc", "i", "iopt_oc", py_name="iopt_oc"),
        DgsProperty("iopt_dist", "i", "iopt_dist", py_name="iopt_dist"),
        DgsProperty("iopt_volt", "i", "iopt_volt", py_name="iopt_volt"),
        DgsProperty("iopt_freq", "i", "iopt_freq", py_name="iopt_freq"),
        DgsProperty("iopt_device", "i", "iopt_device", py_name="iopt_device"),
        DgsProperty("deci_priA", "i", "deci_priA", py_name="deci_priA"),
        DgsProperty("deci_secA", "i", "deci_secA", py_name="deci_secA"),
        DgsProperty("deci_priOhm", "i", "deci_priOhm", py_name="deci_priOhm"),
        DgsProperty("deci_secOhm", "i", "deci_secOhm", py_name="deci_secOhm"),
        DgsProperty("deci_priV", "i", "deci_priV", py_name="deci_priV"),
        DgsProperty("deci_secV", "i", "deci_secV", py_name="deci_secV"),
        DgsProperty("deci_Hz", "i", "deci_Hz", py_name="deci_Hz"),
        DgsProperty("deci_Hzdt", "i", "deci_Hzdt", py_name="deci_Hzdt"),
        DgsProperty("deci_pu", "i", "deci_pu", py_name="deci_pu"),
        DgsProperty("deci_s", "i", "deci_s", py_name="deci_s"),
        DgsProperty("iopt_incltrf", "i", "iopt_incltrf", py_name="iopt_incltrf"),
        DgsProperty("iopt_onlyset", "i", "iopt_onlyset", py_name="iopt_onlyset"),
        DgsProperty("iopt_block", "i", "iopt_block", py_name="iopt_block"),
        DgsProperty("iopt_funcode", "i", "iopt_funcode", py_name="iopt_funcode"),
        DgsProperty("oc_phase", "i", "oc_phase", py_name="oc_phase"),
        DgsProperty("oc_earth", "i", "oc_earth", py_name="oc_earth"),
        DgsProperty("volt_phase", "i", "volt_phase", py_name="volt_phase"),
        DgsProperty("volt_earth", "i", "volt_earth", py_name="volt_earth"),
        DgsProperty("dist_phase", "i", "dist_phase", py_name="dist_phase"),
        DgsProperty("dist_earth", "i", "dist_earth", py_name="dist_earth"),
        DgsProperty("freq_phase", "i", "freq_phase", py_name="freq_phase"),
        DgsProperty("order", "r", "order", py_name="order"),
        DgsProperty("gnrl_modif", "i", "gnrl_modif", py_name="gnrl_modif"),
        DgsProperty("info_select", "a:2048", "info_select", py_name="info_select"),
        DgsProperty("oc_select", "a:2048", "oc_select", py_name="oc_select"),
        DgsProperty("volt_select", "a:2048", "volt_select", py_name="volt_select"),
        DgsProperty("root_id", "p", "root_id", py_name="root_id"),
        DgsProperty("p_selection", "p", "p_selection", py_name="p_selection"),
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
        self.addoptions: str = ""
        self.iSchemeStatus: int = 0
        self.iopt_ctvt: int = 0
        self.iopt_oc: int = 0
        self.iopt_dist: int = 0
        self.iopt_volt: int = 0
        self.iopt_freq: int = 0
        self.iopt_device: int = 0
        self.deci_priA: int = 0
        self.deci_secA: int = 0
        self.deci_priOhm: int = 0
        self.deci_secOhm: int = 0
        self.deci_priV: int = 0
        self.deci_secV: int = 0
        self.deci_Hz: int = 0
        self.deci_Hzdt: int = 0
        self.deci_pu: int = 0
        self.deci_s: int = 0
        self.iopt_incltrf: int = 0
        self.iopt_onlyset: int = 0
        self.iopt_block: int = 0
        self.iopt_funcode: int = 0
        self.oc_phase: int = 0
        self.oc_earth: int = 0
        self.volt_phase: int = 0
        self.volt_earth: int = 0
        self.dist_phase: int = 0
        self.dist_earth: int = 0
        self.freq_phase: int = 0
        self.order: float = 0.0
        self.gnrl_modif: int = 0
        self.info_select: str = ""
        self.oc_select: str = ""
        self.volt_select: str = ""
        self.root_id: str | None = None
        self.p_selection: str | None = None
        self.raw_pfd_payload: bytes | None = None

    @classmethod
    def parse_line(cls, line: str, header_map: dict[str, int]) -> ComProtreport:
        """Read command text without trimming it.

        :param line: Complete DGS record.
        :param header_map: Column names and indices.
        :return: Parsed source command.
        """
        parts: List[str] = split_dgs_line(line)
        obj: ComProtreport = super().parse_line(line, header_map)
        raw_info_select: str | None = dgs_get(parts, header_map, "info_select")
        if raw_info_select is not None and raw_info_select != "*":
            obj.info_select = raw_info_select
        else:
            pass
        raw_oc_select: str | None = dgs_get(parts, header_map, "oc_select")
        if raw_oc_select is not None and raw_oc_select != "*":
            obj.oc_select = raw_oc_select
        else:
            pass
        raw_volt_select: str | None = dgs_get(parts, header_map, "volt_select")
        if raw_volt_select is not None and raw_volt_select != "*":
            obj.volt_select = raw_volt_select
        else:
            pass
        return obj

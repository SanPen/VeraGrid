# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty



from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement



class ComCoordreport(DGSElement):
    """PowerFactory ComCoordreport command settings."""

    __slots__ = ('ID', 'fold_id', 'loc_name', 'chr_name', 'for_name', 'dat_src', 'gnrl_modby', 'addoptions', 'iSchemeStatus', 'reportCurr', 'iopt_repCurr', 'iopt_diaCurr', 'reportDist', 'iopt_repDist', 'iopt_diaDist', 'order', 'gnrl_modif', 'root_id', 'p_res', 'p_pathCurr', 'p_pathDist', "raw_pfd_payload")
    element_type = "ComCoordreport"
    pfd_field_kinds = [('loc_name', 200), ('chr_name', 200), ('for_name', 200), ('dat_src', 200), ('gnrl_modby', 200), ('addoptions', 200), ('iSchemeStatus', 101), ('reportCurr', 101), ('iopt_repCurr', 101), ('iopt_diaCurr', 101), ('reportDist', 101), ('iopt_repDist', 101), ('iopt_diaDist', 101), ('order', 102), ('gnrl_modif', 104), ('dataExtBlob', 303), ('root_id', 400), ('fold_id', 400), ('p_res', 400), ('p_pathCurr', 400), ('p_pathDist', 400), ('charact', 500)]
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
        DgsProperty("reportCurr", "i", "reportCurr", py_name="reportCurr"),
        DgsProperty("iopt_repCurr", "i", "iopt_repCurr", py_name="iopt_repCurr"),
        DgsProperty("iopt_diaCurr", "i", "iopt_diaCurr", py_name="iopt_diaCurr"),
        DgsProperty("reportDist", "i", "reportDist", py_name="reportDist"),
        DgsProperty("iopt_repDist", "i", "iopt_repDist", py_name="iopt_repDist"),
        DgsProperty("iopt_diaDist", "i", "iopt_diaDist", py_name="iopt_diaDist"),
        DgsProperty("order", "r", "order", py_name="order"),
        DgsProperty("gnrl_modif", "i", "gnrl_modif", py_name="gnrl_modif"),
        DgsProperty("root_id", "p", "root_id", py_name="root_id"),
        DgsProperty("p_res", "p", "p_res", py_name="p_res"),
        DgsProperty("p_pathCurr", "p", "p_pathCurr", py_name="p_pathCurr"),
        DgsProperty("p_pathDist", "p", "p_pathDist", py_name="p_pathDist"),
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
        self.reportCurr: int = 0
        self.iopt_repCurr: int = 0
        self.iopt_diaCurr: int = 0
        self.reportDist: int = 0
        self.iopt_repDist: int = 0
        self.iopt_diaDist: int = 0
        self.order: float = 0.0
        self.gnrl_modif: int = 0
        self.root_id: str | None = None
        self.p_res: str | None = None
        self.p_pathCurr: str | None = None
        self.p_pathDist: str | None = None
        self.raw_pfd_payload: bytes | None = None

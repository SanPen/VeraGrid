# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty



from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement



class ComEcho(DGSElement):
    """PowerFactory ComEcho calculation settings."""

    __slots__ = ('ID', 'fold_id', 'loc_name', 'chr_name', 'for_name', 'dat_src', 'gnrl_modby', 'addoptions', 'iSchemeStatus', 'iopt_err', 'iopt_wrng', 'iopt_info', 'iopt_pcl', 'iopt_dpl', 'iopt_oth', 'iopt_datm', 'iopt_grph', 'iopt_updm', 'order', 'gnrl_modif', 'root_id', "raw_pfd_payload")
    element_type = "ComEcho"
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
        DgsProperty("iopt_err", "i", "iopt_err", py_name="iopt_err"),
        DgsProperty("iopt_wrng", "i", "iopt_wrng", py_name="iopt_wrng"),
        DgsProperty("iopt_info", "i", "iopt_info", py_name="iopt_info"),
        DgsProperty("iopt_pcl", "i", "iopt_pcl", py_name="iopt_pcl"),
        DgsProperty("iopt_dpl", "i", "iopt_dpl", py_name="iopt_dpl"),
        DgsProperty("iopt_oth", "i", "iopt_oth", py_name="iopt_oth"),
        DgsProperty("iopt_datm", "i", "iopt_datm", py_name="iopt_datm"),
        DgsProperty("iopt_grph", "i", "iopt_grph", py_name="iopt_grph"),
        DgsProperty("iopt_updm", "i", "iopt_updm", py_name="iopt_updm"),
        DgsProperty("order", "r", "order", py_name="order"),
        DgsProperty("gnrl_modif", "i", "gnrl_modif", py_name="gnrl_modif"),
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
        self.addoptions: str = ""
        self.iSchemeStatus: int = 0
        self.iopt_err: int = 0
        self.iopt_wrng: int = 0
        self.iopt_info: int = 0
        self.iopt_pcl: int = 0
        self.iopt_dpl: int = 0
        self.iopt_oth: int = 0
        self.iopt_datm: int = 0
        self.iopt_grph: int = 0
        self.iopt_updm: int = 0
        self.order: float = 0.0
        self.gnrl_modif: int = 0
        self.root_id: str | None = None
        self.raw_pfd_payload: bytes | None = None

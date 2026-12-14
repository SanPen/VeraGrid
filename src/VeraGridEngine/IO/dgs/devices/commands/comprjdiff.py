# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty



from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement



class ComPrjdiff(DGSElement):
    """PowerFactory ComPrjdiff command settings."""

    __slots__ = ('ID', 'fold_id', 'loc_name', 'chr_name', 'for_name', 'dat_src', 'gnrl_modby', 'addoptions', 'varname', 'iSchemeStatus', 'iopt_rep', 'iopt_cub', 'iopt_msg', 'iopt_ignloc', 'iCopyGrf', 'order', 'gnrl_modif', 'root_id', 'baseprj_id', 'diffprj_id', "raw_pfd_payload")
    element_type = "ComPrjdiff"
    properties_list = [
        DgsProperty("ID", "a:40", "ID", py_name="ID"),
        DgsProperty("fold_id", "p", "fold_id", py_name="fold_id"),
        DgsProperty("loc_name", "a:80", "loc_name", py_name="loc_name"),
        DgsProperty("chr_name", "a:40", "chr_name", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "for_name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "dat_src", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "gnrl_modby", py_name="gnrl_modby"),
        DgsProperty("addoptions", "a:512", "addoptions", py_name="addoptions"),
        DgsProperty("varname", "a:80", "varname", py_name="varname"),
        DgsProperty("iSchemeStatus", "i", "iSchemeStatus", py_name="iSchemeStatus"),
        DgsProperty("iopt_rep", "i", "iopt_rep", py_name="iopt_rep"),
        DgsProperty("iopt_cub", "i", "iopt_cub", py_name="iopt_cub"),
        DgsProperty("iopt_msg", "i", "iopt_msg", py_name="iopt_msg"),
        DgsProperty("iopt_ignloc", "i", "iopt_ignloc", py_name="iopt_ignloc"),
        DgsProperty("iCopyGrf", "i", "iCopyGrf", py_name="iCopyGrf"),
        DgsProperty("order", "r", "order", py_name="order"),
        DgsProperty("gnrl_modif", "i", "gnrl_modif", py_name="gnrl_modif"),
        DgsProperty("root_id", "p", "root_id", py_name="root_id"),
        DgsProperty("baseprj_id", "p", "baseprj_id", py_name="baseprj_id"),
        DgsProperty("diffprj_id", "p", "diffprj_id", py_name="diffprj_id"),
    ]

    def __init__(self) -> None:
        """Initialize command settings.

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
        self.varname: str = ""
        self.iSchemeStatus: int = 0
        self.iopt_rep: int = 0
        self.iopt_cub: int = 0
        self.iopt_msg: int = 0
        self.iopt_ignloc: int = 0
        self.iCopyGrf: int = 0
        self.order: float = 0.0
        self.gnrl_modif: int = 0
        self.root_id: str | None = None
        self.baseprj_id: str | None = None
        self.diffprj_id: str | None = None
        self.raw_pfd_payload: bytes | None = None

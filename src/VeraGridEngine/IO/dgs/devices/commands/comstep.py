# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty



from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement



class ComStep(DGSElement):
    """PowerFactory ComStep calculation settings."""

    __slots__ = ('ID', 'fold_id', 'loc_name', 'chr_name', 'for_name', 'dat_src', 'gnrl_modby', 'addoptions', 'iSchemeStatus', 'ninc', 'order', 'stepmin', 'stepmax', 'errmax', 'errinc', 'valstart', 'valstop', 'limval', 'gnrl_modif', 'root_id', 'p_resvar', "raw_pfd_payload")
    element_type = "ComStep"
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
        DgsProperty("ninc", "i", "ninc", py_name="ninc"),
        DgsProperty("order", "r", "order", py_name="order"),
        DgsProperty("stepmin", "r", "stepmin", py_name="stepmin"),
        DgsProperty("stepmax", "r", "stepmax", py_name="stepmax"),
        DgsProperty("errmax", "r", "errmax", py_name="errmax"),
        DgsProperty("errinc", "r", "errinc", py_name="errinc"),
        DgsProperty("valstart", "r", "valstart", py_name="valstart"),
        DgsProperty("valstop", "r", "valstop", py_name="valstop"),
        DgsProperty("limval", "r", "limval", py_name="limval"),
        DgsProperty("gnrl_modif", "i", "gnrl_modif", py_name="gnrl_modif"),
        DgsProperty("root_id", "p", "root_id", py_name="root_id"),
        DgsProperty("p_resvar", "p", "p_resvar", py_name="p_resvar"),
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
        self.ninc: int = 0
        self.order: float = 0.0
        self.stepmin: float = 0.0
        self.stepmax: float = 0.0
        self.errmax: float = 0.0
        self.errinc: float = 0.0
        self.valstart: float = 0.0
        self.valstop: float = 0.0
        self.limval: float = 0.0
        self.gnrl_modif: int = 0
        self.root_id: str | None = None
        self.p_resvar: str | None = None
        self.raw_pfd_payload: bytes | None = None

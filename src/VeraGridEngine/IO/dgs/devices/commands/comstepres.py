# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty



from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement



class ComStepres(DGSElement):
    """PowerFactory step response test settings."""

    __slots__ = ('ID', 'fold_id', 'loc_name', 'chr_name', 'for_name', 'dat_src', 'gnrl_modby', 'addoptions', 'iSchemeStatus', 'i_studycase', 'order', 'pgon', 'pgoff', 'usetp', 'ustep', 'gnrl_modif', 'root_id', 'ptarget', 'ptrgpath', 'ptemplat', "raw_pfd_payload")
    element_type = "ComStepres"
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
        DgsProperty("i_studycase", "i", "i_studycase", py_name="i_studycase"),
        DgsProperty("order", "r", "order", py_name="order"),
        DgsProperty("pgon", "r", "pgon", py_name="pgon"),
        DgsProperty("pgoff", "r", "pgoff", py_name="pgoff"),
        DgsProperty("usetp", "r", "usetp", py_name="usetp"),
        DgsProperty("ustep", "r", "ustep", py_name="ustep"),
        DgsProperty("gnrl_modif", "i", "gnrl_modif", py_name="gnrl_modif"),
        DgsProperty("root_id", "p", "root_id", py_name="root_id"),
        DgsProperty("ptarget", "p", "ptarget", py_name="ptarget"),
        DgsProperty("ptrgpath", "p", "ptrgpath", py_name="ptrgpath"),
        DgsProperty("ptemplat", "p", "ptemplat", py_name="ptemplat"),
    ]

    def __init__(self) -> None:
        """Initialize step response settings.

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
        self.i_studycase: int = 0
        self.order: float = 0.0
        self.pgon: float = 0.0
        self.pgoff: float = 0.0
        self.usetp: float = 0.0
        self.ustep: float = 0.0
        self.gnrl_modif: int = 0
        self.root_id: str | None = None
        self.ptarget: str | None = None
        self.ptrgpath: str | None = None
        self.ptemplat: str | None = None
        self.raw_pfd_payload: bytes | None = None

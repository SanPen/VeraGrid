# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty



from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement



class ComSim(DGSElement):
    """PowerFactory ComSim calculation settings."""

    __slots__ = ('ID', 'fold_id', 'loc_name', 'chr_name', 'for_name', 'dat_src', 'gnrl_modby', 'addoptions', 'iSchemeStatus', 'iopt_show', 'iopt_dslw', 'iopt_dbev', 'iopt_auto', 'stopType', 'iTrialMsg', 'iopt_action', 'order', 'tstop', 'dtstop', 'gnrl_modif', 'root_id', "raw_pfd_payload")
    element_type = "ComSim"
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
        DgsProperty("iopt_show", "i", "iopt_show", py_name="iopt_show"),
        DgsProperty("iopt_dslw", "i", "iopt_dslw", py_name="iopt_dslw"),
        DgsProperty("iopt_dbev", "i", "iopt_dbev", py_name="iopt_dbev"),
        DgsProperty("iopt_auto", "i", "iopt_auto", py_name="iopt_auto"),
        DgsProperty("stopType", "i", "stopType", py_name="stopType"),
        DgsProperty("iTrialMsg", "i", "iTrialMsg", py_name="iTrialMsg"),
        DgsProperty("iopt_action", "i", "iopt_action", py_name="iopt_action"),
        DgsProperty("order", "r", "order", py_name="order"),
        DgsProperty("tstop", "r", "tstop", py_name="tstop"),
        DgsProperty("dtstop", "r", "dtstop", py_name="dtstop"),
        DgsProperty("gnrl_modif", "i", "gnrl_modif", py_name="gnrl_modif"),
        DgsProperty("root_id", "p", "root_id", py_name="root_id"),
    ]

    def __init__(self) -> None:
        """Initialize calculation settings.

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
        self.iopt_show: int = 0
        self.iopt_dslw: int = 0
        self.iopt_dbev: int = 0
        self.iopt_auto: int = 0
        self.stopType: int = 0
        self.iTrialMsg: int = 0
        self.iopt_action: int = 0
        self.order: float = 0.0
        self.tstop: float = 0.0
        self.dtstop: float = 0.0
        self.gnrl_modif: int = 0
        self.root_id: str | None = None
        self.raw_pfd_payload: bytes | None = None

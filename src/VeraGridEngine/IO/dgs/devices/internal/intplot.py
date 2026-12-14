# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty



from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement



class IntPlot(DGSElement):
    """PowerFactory IntPlot presentation settings."""

    __slots__ = ('ID', 'fold_id', 'loc_name', 'chr_name', 'for_name', 'dat_src', 'gnrl_modby', 'iSchemeStatus', 'XGridMain', 'XGridHlp', 'YGridMain', 'YGridHlp', 'y_fit', 'y_map', 'mxpos', 'txpos', 'mypos', 'typos', 'sh_off', 'auto_yscl', 'y_min', 'y_max', 'y_off', 'gnrl_modif', 'root_id', "raw_pfd_payload")
    element_type = "IntPlot"
    properties_list = [
        DgsProperty("ID", "a:40", "ID", py_name="ID"),
        DgsProperty("fold_id", "p", "fold_id", py_name="fold_id"),
        DgsProperty("loc_name", "a:80", "loc_name", py_name="loc_name"),
        DgsProperty("chr_name", "a:40", "chr_name", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "for_name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "dat_src", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "gnrl_modby", py_name="gnrl_modby"),
        DgsProperty("iSchemeStatus", "i", "iSchemeStatus", py_name="iSchemeStatus"),
        DgsProperty("XGridMain", "i", "XGridMain", py_name="XGridMain"),
        DgsProperty("XGridHlp", "i", "XGridHlp", py_name="XGridHlp"),
        DgsProperty("YGridMain", "i", "YGridMain", py_name="YGridMain"),
        DgsProperty("YGridHlp", "i", "YGridHlp", py_name="YGridHlp"),
        DgsProperty("y_fit", "i", "y_fit", py_name="y_fit"),
        DgsProperty("y_map", "i", "y_map", py_name="y_map"),
        DgsProperty("mxpos", "i", "mxpos", py_name="mxpos"),
        DgsProperty("txpos", "i", "txpos", py_name="txpos"),
        DgsProperty("mypos", "i", "mypos", py_name="mypos"),
        DgsProperty("typos", "i", "typos", py_name="typos"),
        DgsProperty("sh_off", "i", "sh_off", py_name="sh_off"),
        DgsProperty("auto_yscl", "i", "auto_yscl", py_name="auto_yscl"),
        DgsProperty("y_min", "r", "y_min", py_name="y_min"),
        DgsProperty("y_max", "r", "y_max", py_name="y_max"),
        DgsProperty("y_off", "r", "y_off", py_name="y_off"),
        DgsProperty("gnrl_modif", "i", "gnrl_modif", py_name="gnrl_modif"),
        DgsProperty("root_id", "p", "root_id", py_name="root_id"),
    ]

    def __init__(self) -> None:
        """Initialize presentation settings.

        :return: None.
        """
        self.ID: str = ""
        self.fold_id: str | None = None
        self.loc_name: str = ""
        self.chr_name: str = ""
        self.for_name: str = ""
        self.dat_src: str = ""
        self.gnrl_modby: str = ""
        self.iSchemeStatus: int = 0
        self.XGridMain: int = 0
        self.XGridHlp: int = 0
        self.YGridMain: int = 0
        self.YGridHlp: int = 0
        self.y_fit: int = 0
        self.y_map: int = 0
        self.mxpos: int = 0
        self.txpos: int = 0
        self.mypos: int = 0
        self.typos: int = 0
        self.sh_off: int = 0
        self.auto_yscl: int = 0
        self.y_min: float = 0.0
        self.y_max: float = 0.0
        self.y_off: float = 0.0
        self.gnrl_modif: int = 0
        self.root_id: str | None = None
        self.raw_pfd_payload: bytes | None = None

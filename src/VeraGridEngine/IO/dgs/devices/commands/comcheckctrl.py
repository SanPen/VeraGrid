# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty



from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement



class ComCheckctrl(DGSElement):
    """PowerFactory ComCheckctrl command settings."""

    __slots__ = ('ID', 'fold_id', 'loc_name', 'chr_name', 'for_name', 'dat_src', 'gnrl_modby', 'addoptions', 'obj', 'iSchemeStatus', 'iopt_type', 'iRepAtLimit', 'iPatLim', 'iQatLim', 'iVatLim', 'iRepVio', 'iPVio', 'iQVio', 'iVVio', 'iopt_gen', 'iopt_trf', 'iopt_shnt', 'iopt_sta', 'iopt_tapc', 'iopt_oth', 'order', 'Pthresh', 'Qthresh', 'Vthresh', 'gnrl_modif', 'root_id', "raw_pfd_payload")
    element_type = "ComCheckctrl"
    properties_list = [
        DgsProperty("ID", "a:40", "ID", py_name="ID"),
        DgsProperty("fold_id", "p", "fold_id", py_name="fold_id"),
        DgsProperty("loc_name", "a:80", "loc_name", py_name="loc_name"),
        DgsProperty("chr_name", "a:40", "chr_name", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "for_name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "dat_src", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "gnrl_modby", py_name="gnrl_modby"),
        DgsProperty("addoptions", "a:512", "addoptions", py_name="addoptions"),
        DgsProperty("obj", "a:512", "obj", py_name="obj"),
        DgsProperty("iSchemeStatus", "i", "iSchemeStatus", py_name="iSchemeStatus"),
        DgsProperty("iopt_type", "i", "iopt_type", py_name="iopt_type"),
        DgsProperty("iRepAtLimit", "i", "iRepAtLimit", py_name="iRepAtLimit"),
        DgsProperty("iPatLim", "i", "iPatLim", py_name="iPatLim"),
        DgsProperty("iQatLim", "i", "iQatLim", py_name="iQatLim"),
        DgsProperty("iVatLim", "i", "iVatLim", py_name="iVatLim"),
        DgsProperty("iRepVio", "i", "iRepVio", py_name="iRepVio"),
        DgsProperty("iPVio", "i", "iPVio", py_name="iPVio"),
        DgsProperty("iQVio", "i", "iQVio", py_name="iQVio"),
        DgsProperty("iVVio", "i", "iVVio", py_name="iVVio"),
        DgsProperty("iopt_gen", "i", "iopt_gen", py_name="iopt_gen"),
        DgsProperty("iopt_trf", "i", "iopt_trf", py_name="iopt_trf"),
        DgsProperty("iopt_shnt", "i", "iopt_shnt", py_name="iopt_shnt"),
        DgsProperty("iopt_sta", "i", "iopt_sta", py_name="iopt_sta"),
        DgsProperty("iopt_tapc", "i", "iopt_tapc", py_name="iopt_tapc"),
        DgsProperty("iopt_oth", "i", "iopt_oth", py_name="iopt_oth"),
        DgsProperty("order", "r", "order", py_name="order"),
        DgsProperty("Pthresh", "r", "Pthresh", py_name="Pthresh"),
        DgsProperty("Qthresh", "r", "Qthresh", py_name="Qthresh"),
        DgsProperty("Vthresh", "r", "Vthresh", py_name="Vthresh"),
        DgsProperty("gnrl_modif", "i", "gnrl_modif", py_name="gnrl_modif"),
        DgsProperty("root_id", "p", "root_id", py_name="root_id"),
    ]

    def __init__(self) -> None:
        """Initialize command fields.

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
        self.obj: str = ""
        self.iSchemeStatus: int = 0
        self.iopt_type: int = 0
        self.iRepAtLimit: int = 0
        self.iPatLim: int = 0
        self.iQatLim: int = 0
        self.iVatLim: int = 0
        self.iRepVio: int = 0
        self.iPVio: int = 0
        self.iQVio: int = 0
        self.iVVio: int = 0
        self.iopt_gen: int = 0
        self.iopt_trf: int = 0
        self.iopt_shnt: int = 0
        self.iopt_sta: int = 0
        self.iopt_tapc: int = 0
        self.iopt_oth: int = 0
        self.order: float = 0.0
        self.Pthresh: float = 0.0
        self.Qthresh: float = 0.0
        self.Vthresh: float = 0.0
        self.gnrl_modif: int = 0
        self.root_id: str | None = None
        self.raw_pfd_payload: bytes | None = None

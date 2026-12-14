# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty



from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement



class TypFdetalst(DGSElement):
    """PowerFactory TypFdetalst fault-start settings."""

    __slots__ = ('ID', 'fold_id', 'loc_name', 'chr_name', 'for_name', 'dat_src', 'gnrl_modby', 'prodname', 'rlinelen', 'rR1', 'rX1', 'rSIr', 'rSUr', 'rTemp', 'rS1', 'rS2', 'rR01', 'rX01', 'rR02', 'rX02', 'iSchemeStatus', 'model', 'iovercconf', 'iimpedconf', 'KrI', 'KrRX', 'Ts', 'Tr', 'gnrl_modif', 'root_id', 'pz01refblock', 'pz02refblock', "raw_pfd_payload")
    element_type = "TypFdetalst"
    properties_list = [
        DgsProperty("ID", "a:40", "ID", py_name="ID"),
        DgsProperty("fold_id", "p", "fold_id", py_name="fold_id"),
        DgsProperty("loc_name", "a:80", "loc_name", py_name="loc_name"),
        DgsProperty("chr_name", "a:40", "chr_name", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "for_name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "dat_src", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "gnrl_modby", py_name="gnrl_modby"),
        DgsProperty("prodname", "a:20", "prodname", py_name="prodname"),
        DgsProperty("rlinelen", "a:20", "rlinelen", py_name="rlinelen"),
        DgsProperty("rR1", "a:20", "rR1", py_name="rR1"),
        DgsProperty("rX1", "a:20", "rX1", py_name="rX1"),
        DgsProperty("rSIr", "a:80", "rSIr", py_name="rSIr"),
        DgsProperty("rSUr", "a:80", "rSUr", py_name="rSUr"),
        DgsProperty("rTemp", "a:80", "rTemp", py_name="rTemp"),
        DgsProperty("rS1", "a:80", "rS1", py_name="rS1"),
        DgsProperty("rS2", "a:80", "rS2", py_name="rS2"),
        DgsProperty("rR01", "a:20", "rR01", py_name="rR01"),
        DgsProperty("rX01", "a:20", "rX01", py_name="rX01"),
        DgsProperty("rR02", "a:20", "rR02", py_name="rR02"),
        DgsProperty("rX02", "a:20", "rX02", py_name="rX02"),
        DgsProperty("iSchemeStatus", "i", "iSchemeStatus", py_name="iSchemeStatus"),
        DgsProperty("model", "i", "model", py_name="model"),
        DgsProperty("iovercconf", "i", "iovercconf", py_name="iovercconf"),
        DgsProperty("iimpedconf", "i", "iimpedconf", py_name="iimpedconf"),
        DgsProperty("KrI", "r", "KrI", py_name="KrI"),
        DgsProperty("KrRX", "r", "KrRX", py_name="KrRX"),
        DgsProperty("Ts", "r", "Ts", py_name="Ts"),
        DgsProperty("Tr", "r", "Tr", py_name="Tr"),
        DgsProperty("gnrl_modif", "i", "gnrl_modif", py_name="gnrl_modif"),
        DgsProperty("root_id", "p", "root_id", py_name="root_id"),
        DgsProperty("pz01refblock", "p", "pz01refblock", py_name="pz01refblock"),
        DgsProperty("pz02refblock", "p", "pz02refblock", py_name="pz02refblock"),
    ]

    def __init__(self) -> None:
        """Initialize fault-start settings.

        :return: None.
        """
        self.ID: str = ""
        self.fold_id: str | None = None
        self.loc_name: str = ""
        self.chr_name: str = ""
        self.for_name: str = ""
        self.dat_src: str = ""
        self.gnrl_modby: str = ""
        self.prodname: str = ""
        self.rlinelen: str = ""
        self.rR1: str = ""
        self.rX1: str = ""
        self.rSIr: str = ""
        self.rSUr: str = ""
        self.rTemp: str = ""
        self.rS1: str = ""
        self.rS2: str = ""
        self.rR01: str = ""
        self.rX01: str = ""
        self.rR02: str = ""
        self.rX02: str = ""
        self.iSchemeStatus: int = 0
        self.model: int = 0
        self.iovercconf: int = 0
        self.iimpedconf: int = 0
        self.KrI: float = 0.0
        self.KrRX: float = 0.0
        self.Ts: float = 0.0
        self.Tr: float = 0.0
        self.gnrl_modif: int = 0
        self.root_id: str | None = None
        self.pz01refblock: str | None = None
        self.pz02refblock: str | None = None
        self.raw_pfd_payload: bytes | None = None

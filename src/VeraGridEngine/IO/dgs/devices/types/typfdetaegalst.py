# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty



from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement



class TypFdetaegalst(DGSElement):
    """PowerFactory TypFdetaegalst source settings."""

    __slots__ = ('ID', 'fold_id', 'loc_name', 'chr_name', 'for_name', 'dat_src', 'gnrl_modby', 'rINM', 'rtINM', 'rINMM', 'rVNGM', 'rVNGMM', 'rtVNGMM', 'rEstabfac', 'rIM1', 'rIM2', 'rIMM', 'rIMMM', 'rXfw', 'rZbwZfw', 'rRfPP', 'rRfPG', 'rZfPP', 'rZfPG', 'rBeta', 'rUm', 'iSchemeStatus', 'iprodno', 'model', 'ioverc', 'iundu', 'igrnd', 'iimped', 'Ts', 'Tr', 'KrI', 'KrZ', 'KrU', 'Kre', 'gnrl_modif', 'root_id', "raw_pfd_payload")
    element_type = "TypFdetaegalst"
    properties_list = [
        DgsProperty("ID", "a:40", "ID", py_name="ID"),
        DgsProperty("fold_id", "p", "fold_id", py_name="fold_id"),
        DgsProperty("loc_name", "a:80", "loc_name", py_name="loc_name"),
        DgsProperty("chr_name", "a:40", "chr_name", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "for_name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "dat_src", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "gnrl_modby", py_name="gnrl_modby"),
        DgsProperty("rINM", "a:80", "rINM", py_name="rINM"),
        DgsProperty("rtINM", "a:80", "rtINM", py_name="rtINM"),
        DgsProperty("rINMM", "a:80", "rINMM", py_name="rINMM"),
        DgsProperty("rVNGM", "a:80", "rVNGM", py_name="rVNGM"),
        DgsProperty("rVNGMM", "a:80", "rVNGMM", py_name="rVNGMM"),
        DgsProperty("rtVNGMM", "a:80", "rtVNGMM", py_name="rtVNGMM"),
        DgsProperty("rEstabfac", "a:80", "rEstabfac", py_name="rEstabfac"),
        DgsProperty("rIM1", "a:80", "rIM1", py_name="rIM1"),
        DgsProperty("rIM2", "a:80", "rIM2", py_name="rIM2"),
        DgsProperty("rIMM", "a:80", "rIMM", py_name="rIMM"),
        DgsProperty("rIMMM", "a:80", "rIMMM", py_name="rIMMM"),
        DgsProperty("rXfw", "a:80", "rXfw", py_name="rXfw"),
        DgsProperty("rZbwZfw", "a:80", "rZbwZfw", py_name="rZbwZfw"),
        DgsProperty("rRfPP", "a:80", "rRfPP", py_name="rRfPP"),
        DgsProperty("rRfPG", "a:80", "rRfPG", py_name="rRfPG"),
        DgsProperty("rZfPP", "a:80", "rZfPP", py_name="rZfPP"),
        DgsProperty("rZfPG", "a:80", "rZfPG", py_name="rZfPG"),
        DgsProperty("rBeta", "a:80", "rBeta", py_name="rBeta"),
        DgsProperty("rUm", "a:80", "rUm", py_name="rUm"),
        DgsProperty("iSchemeStatus", "i", "iSchemeStatus", py_name="iSchemeStatus"),
        DgsProperty("iprodno", "i", "iprodno", py_name="iprodno"),
        DgsProperty("model", "i", "model", py_name="model"),
        DgsProperty("ioverc", "i", "ioverc", py_name="ioverc"),
        DgsProperty("iundu", "i", "iundu", py_name="iundu"),
        DgsProperty("igrnd", "i", "igrnd", py_name="igrnd"),
        DgsProperty("iimped", "i", "iimped", py_name="iimped"),
        DgsProperty("Ts", "r", "Ts", py_name="Ts"),
        DgsProperty("Tr", "r", "Tr", py_name="Tr"),
        DgsProperty("KrI", "r", "KrI", py_name="KrI"),
        DgsProperty("KrZ", "r", "KrZ", py_name="KrZ"),
        DgsProperty("KrU", "r", "KrU", py_name="KrU"),
        DgsProperty("Kre", "r", "Kre", py_name="Kre"),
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
        self.rINM: str = ""
        self.rtINM: str = ""
        self.rINMM: str = ""
        self.rVNGM: str = ""
        self.rVNGMM: str = ""
        self.rtVNGMM: str = ""
        self.rEstabfac: str = ""
        self.rIM1: str = ""
        self.rIM2: str = ""
        self.rIMM: str = ""
        self.rIMMM: str = ""
        self.rXfw: str = ""
        self.rZbwZfw: str = ""
        self.rRfPP: str = ""
        self.rRfPG: str = ""
        self.rZfPP: str = ""
        self.rZfPG: str = ""
        self.rBeta: str = ""
        self.rUm: str = ""
        self.iSchemeStatus: int = 0
        self.iprodno: int = 0
        self.model: int = 0
        self.ioverc: int = 0
        self.iundu: int = 0
        self.igrnd: int = 0
        self.iimped: int = 0
        self.Ts: float = 0.0
        self.Tr: float = 0.0
        self.KrI: float = 0.0
        self.KrZ: float = 0.0
        self.KrU: float = 0.0
        self.Kre: float = 0.0
        self.gnrl_modif: int = 0
        self.root_id: str | None = None
        self.raw_pfd_payload: bytes | None = None

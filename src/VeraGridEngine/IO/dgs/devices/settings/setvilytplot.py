# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty



from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement



class SetVilytplot(DGSElement):
    """PowerFactory SetVilytplot plot-layout settings."""

    __slots__ = ('ID', 'loc_name', 'chr_name', 'for_name', 'dat_src', 'gnrl_modby', 'iSchemeStatus', 'WidthMain', 'WidthHlp', 'StyleMain', 'StyleHlp', 'FrmVis', 'iFont', 'ColorMain', 'ColorHlp', 'titleFont', 'DistLeft', 'DistRight', 'DistTop', 'DistBot', 'DistLgdLgd', 'DistCrvLgd', 'DistDiag', 'gnrl_modif', 'fold_id', 'root_id')
    element_type = "SetVilytplot"
    properties_list = [
        DgsProperty("ID", "a:40", "ID", py_name="ID"),
        DgsProperty("loc_name", "a:80", "loc_name", py_name="loc_name"),
        DgsProperty("chr_name", "a:40", "chr_name", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "for_name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "dat_src", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "gnrl_modby", py_name="gnrl_modby"),
        DgsProperty("iSchemeStatus", "i", "iSchemeStatus", py_name="iSchemeStatus"),
        DgsProperty("WidthMain", "i", "WidthMain", py_name="WidthMain"),
        DgsProperty("WidthHlp", "i", "WidthHlp", py_name="WidthHlp"),
        DgsProperty("StyleMain", "i", "StyleMain", py_name="StyleMain"),
        DgsProperty("StyleHlp", "i", "StyleHlp", py_name="StyleHlp"),
        DgsProperty("FrmVis", "i", "FrmVis", py_name="FrmVis"),
        DgsProperty("iFont", "i", "iFont", py_name="iFont"),
        DgsProperty("ColorMain", "i", "ColorMain", py_name="ColorMain"),
        DgsProperty("ColorHlp", "i", "ColorHlp", py_name="ColorHlp"),
        DgsProperty("titleFont", "i", "titleFont", py_name="titleFont"),
        DgsProperty("DistLeft", "r", "DistLeft", py_name="DistLeft"),
        DgsProperty("DistRight", "r", "DistRight", py_name="DistRight"),
        DgsProperty("DistTop", "r", "DistTop", py_name="DistTop"),
        DgsProperty("DistBot", "r", "DistBot", py_name="DistBot"),
        DgsProperty("DistLgdLgd", "r", "DistLgdLgd", py_name="DistLgdLgd"),
        DgsProperty("DistCrvLgd", "r", "DistCrvLgd", py_name="DistCrvLgd"),
        DgsProperty("DistDiag", "r", "DistDiag", py_name="DistDiag"),
        DgsProperty("gnrl_modif", "i", "gnrl_modif", py_name="gnrl_modif"),
        DgsProperty("fold_id", "p", "fold_id", py_name="fold_id"),
        DgsProperty("root_id", "p", "root_id", py_name="root_id"),
    ]

    def __init__(self) -> None:
        """Initialize SetVilytplot fields.

        :return: None.
        """
        self.ID: str = ""
        self.loc_name: str = ""
        self.chr_name: str = ""
        self.for_name: str = ""
        self.dat_src: str = ""
        self.gnrl_modby: str = ""
        self.iSchemeStatus: int = 0
        self.WidthMain: int = 0
        self.WidthHlp: int = 0
        self.StyleMain: int = 0
        self.StyleHlp: int = 0
        self.FrmVis: int = 0
        self.iFont: int = 0
        self.ColorMain: int = 0
        self.ColorHlp: int = 0
        self.titleFont: int = 0
        self.DistLeft: float = 0.0
        self.DistRight: float = 0.0
        self.DistTop: float = 0.0
        self.DistBot: float = 0.0
        self.DistLgdLgd: float = 0.0
        self.DistCrvLgd: float = 0.0
        self.DistDiag: float = 0.0
        self.gnrl_modif: int = 0
        self.fold_id: str | None = None
        self.root_id: str | None = None

# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty



from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement



class SetVilytaxis(DGSElement):
    """PowerFactory SetVilytaxis plot-layout settings."""

    __slots__ = ('ID', 'loc_name', 'chr_name', 'for_name', 'dat_src', 'gnrl_modby', 'iSchemeStatus', 'LineStyle', 'Width', 'Ticks', 'mTicks', 'Font', 'Charac', 'Precision', 'ShowArrow', 'Filled', 'DistText', 'LenArrow', 'WidthArrow', 'gnrl_modif', 'fold_id', 'root_id')
    element_type = "SetVilytaxis"
    properties_list = [
        DgsProperty("ID", "a:40", "ID", py_name="ID"),
        DgsProperty("loc_name", "a:80", "loc_name", py_name="loc_name"),
        DgsProperty("chr_name", "a:40", "chr_name", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "for_name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "dat_src", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "gnrl_modby", py_name="gnrl_modby"),
        DgsProperty("iSchemeStatus", "i", "iSchemeStatus", py_name="iSchemeStatus"),
        DgsProperty("LineStyle", "i", "LineStyle", py_name="LineStyle"),
        DgsProperty("Width", "i", "Width", py_name="Width"),
        DgsProperty("Ticks", "i", "Ticks", py_name="Ticks"),
        DgsProperty("mTicks", "i", "mTicks", py_name="mTicks"),
        DgsProperty("Font", "i", "Font", py_name="Font"),
        DgsProperty("Charac", "i", "Charac", py_name="Charac"),
        DgsProperty("Precision", "i", "Precision", py_name="Precision"),
        DgsProperty("ShowArrow", "i", "ShowArrow", py_name="ShowArrow"),
        DgsProperty("Filled", "i", "Filled", py_name="Filled"),
        DgsProperty("DistText", "r", "DistText", py_name="DistText"),
        DgsProperty("LenArrow", "r", "LenArrow", py_name="LenArrow"),
        DgsProperty("WidthArrow", "r", "WidthArrow", py_name="WidthArrow"),
        DgsProperty("gnrl_modif", "i", "gnrl_modif", py_name="gnrl_modif"),
        DgsProperty("fold_id", "p", "fold_id", py_name="fold_id"),
        DgsProperty("root_id", "p", "root_id", py_name="root_id"),
    ]

    def __init__(self) -> None:
        """Initialize SetVilytaxis fields.

        :return: None.
        """
        self.ID: str = ""
        self.loc_name: str = ""
        self.chr_name: str = ""
        self.for_name: str = ""
        self.dat_src: str = ""
        self.gnrl_modby: str = ""
        self.iSchemeStatus: int = 0
        self.LineStyle: int = 0
        self.Width: int = 0
        self.Ticks: int = 0
        self.mTicks: int = 0
        self.Font: int = 0
        self.Charac: int = 0
        self.Precision: int = 0
        self.ShowArrow: int = 0
        self.Filled: int = 0
        self.DistText: float = 0.0
        self.LenArrow: float = 0.0
        self.WidthArrow: float = 0.0
        self.gnrl_modif: int = 0
        self.fold_id: str | None = None
        self.root_id: str | None = None

# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty



from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement



class PltLegend(DGSElement):
    """PowerFactory PltLegend plot configuration."""

    __slots__ = ('ID', 'loc_name', 'chr_name', 'for_name', 'dat_src', 'gnrl_modby', 'iSchemeStatus', 'showLegend', 'position', 'layoutMode', 'numColumns', 'includeOnlyDrawnCurves', 'reverseItemOrder', 'fontID', 'fontColor', 'useShortVarDesc', 'alwaysShowUnits', 'drawBorder', 'fillBackground', 'borderColor', 'fillColor', 'margin', 'padding', 'maxRelativeSize', 'lineSpacingFactor', 'floatingPosLeft', 'floatingPosBottom', 'floatingPosRight', 'floatingPosTop', 'gnrl_modif', 'fold_id', 'root_id')
    element_type = "PltLegend"
    properties_list = [
        DgsProperty("ID", "a:40", "ID", py_name="ID"),
        DgsProperty("loc_name", "a:80", "loc_name", py_name="loc_name"),
        DgsProperty("chr_name", "a:40", "chr_name", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "for_name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "dat_src", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "gnrl_modby", py_name="gnrl_modby"),
        DgsProperty("iSchemeStatus", "i", "iSchemeStatus", py_name="iSchemeStatus"),
        DgsProperty("showLegend", "i", "showLegend", py_name="showLegend"),
        DgsProperty("position", "i", "position", py_name="position"),
        DgsProperty("layoutMode", "i", "layoutMode", py_name="layoutMode"),
        DgsProperty("numColumns", "i", "numColumns", py_name="numColumns"),
        DgsProperty("includeOnlyDrawnCurves", "i", "includeOnlyDrawnCurves", py_name="includeOnlyDrawnCurves"),
        DgsProperty("reverseItemOrder", "i", "reverseItemOrder", py_name="reverseItemOrder"),
        DgsProperty("fontID", "i", "fontID", py_name="fontID"),
        DgsProperty("fontColor", "i", "fontColor", py_name="fontColor"),
        DgsProperty("useShortVarDesc", "i", "useShortVarDesc", py_name="useShortVarDesc"),
        DgsProperty("alwaysShowUnits", "i", "alwaysShowUnits", py_name="alwaysShowUnits"),
        DgsProperty("drawBorder", "i", "drawBorder", py_name="drawBorder"),
        DgsProperty("fillBackground", "i", "fillBackground", py_name="fillBackground"),
        DgsProperty("borderColor", "i", "borderColor", py_name="borderColor"),
        DgsProperty("fillColor", "i", "fillColor", py_name="fillColor"),
        DgsProperty("margin", "r", "margin", py_name="margin"),
        DgsProperty("padding", "r", "padding", py_name="padding"),
        DgsProperty("maxRelativeSize", "r", "maxRelativeSize", py_name="maxRelativeSize"),
        DgsProperty("lineSpacingFactor", "r", "lineSpacingFactor", py_name="lineSpacingFactor"),
        DgsProperty("floatingPosLeft", "r", "floatingPosLeft", py_name="floatingPosLeft"),
        DgsProperty("floatingPosBottom", "r", "floatingPosBottom", py_name="floatingPosBottom"),
        DgsProperty("floatingPosRight", "r", "floatingPosRight", py_name="floatingPosRight"),
        DgsProperty("floatingPosTop", "r", "floatingPosTop", py_name="floatingPosTop"),
        DgsProperty("gnrl_modif", "i", "gnrl_modif", py_name="gnrl_modif"),
        DgsProperty("fold_id", "p", "fold_id", py_name="fold_id"),
        DgsProperty("root_id", "p", "root_id", py_name="root_id"),
    ]

    def __init__(self) -> None:
        """Initialize PltLegend fields.

        :return: None.
        """
        self.ID: str = ""
        self.loc_name: str = ""
        self.chr_name: str = ""
        self.for_name: str = ""
        self.dat_src: str = ""
        self.gnrl_modby: str = ""
        self.iSchemeStatus: int = 0
        self.showLegend: int = 0
        self.position: int = 0
        self.layoutMode: int = 0
        self.numColumns: int = 0
        self.includeOnlyDrawnCurves: int = 0
        self.reverseItemOrder: int = 0
        self.fontID: int = 0
        self.fontColor: int = 0
        self.useShortVarDesc: int = 0
        self.alwaysShowUnits: int = 0
        self.drawBorder: int = 0
        self.fillBackground: int = 0
        self.borderColor: int = 0
        self.fillColor: int = 0
        self.margin: float = 0.0
        self.padding: float = 0.0
        self.maxRelativeSize: float = 0.0
        self.lineSpacingFactor: float = 0.0
        self.floatingPosLeft: float = 0.0
        self.floatingPosBottom: float = 0.0
        self.floatingPosRight: float = 0.0
        self.floatingPosTop: float = 0.0
        self.gnrl_modif: int = 0
        self.fold_id: str | None = None
        self.root_id: str | None = None

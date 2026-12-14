# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty



from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement



class PltLinebarplot(DGSElement):
    """PowerFactory PltLinebarplot plot configuration."""

    __slots__ = ('ID', 'loc_name', 'chr_name', 'for_name', 'dat_src', 'gnrl_modby', 'iSchemeStatus', 'xAxisSharing', 'yAxisSharing', 'xAxis2Sharing', 'yAxis2Sharing', 'drawBorder', 'fillBackground', 'borderColor', 'borderStyle', 'borderWidth', 'fillColor', 'axisVisibilityX', 'axisVisibilityX2', 'axisVisibilityY', 'axisVisibilityY2', 'pageOrderIndex', 'plotAreaLeft', 'plotAreaBottom', 'plotAreaRight', 'plotAreaTop', 'elementPaddingLeft', 'elementPaddingBottom', 'elementPaddingRight', 'elementPaddingTop', 'gnrl_modif', 'fold_id', 'root_id')
    element_type = "PltLinebarplot"
    properties_list = [
        DgsProperty("ID", "a:40", "ID", py_name="ID"),
        DgsProperty("loc_name", "a:80", "loc_name", py_name="loc_name"),
        DgsProperty("chr_name", "a:40", "chr_name", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "for_name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "dat_src", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "gnrl_modby", py_name="gnrl_modby"),
        DgsProperty("iSchemeStatus", "i", "iSchemeStatus", py_name="iSchemeStatus"),
        DgsProperty("xAxisSharing", "i", "xAxisSharing", py_name="xAxisSharing"),
        DgsProperty("yAxisSharing", "i", "yAxisSharing", py_name="yAxisSharing"),
        DgsProperty("xAxis2Sharing", "i", "xAxis2Sharing", py_name="xAxis2Sharing"),
        DgsProperty("yAxis2Sharing", "i", "yAxis2Sharing", py_name="yAxis2Sharing"),
        DgsProperty("drawBorder", "i", "drawBorder", py_name="drawBorder"),
        DgsProperty("fillBackground", "i", "fillBackground", py_name="fillBackground"),
        DgsProperty("borderColor", "i", "borderColor", py_name="borderColor"),
        DgsProperty("borderStyle", "i", "borderStyle", py_name="borderStyle"),
        DgsProperty("borderWidth", "i", "borderWidth", py_name="borderWidth"),
        DgsProperty("fillColor", "i", "fillColor", py_name="fillColor"),
        DgsProperty("axisVisibilityX", "i", "axisVisibilityX", py_name="axisVisibilityX"),
        DgsProperty("axisVisibilityX2", "i", "axisVisibilityX2", py_name="axisVisibilityX2"),
        DgsProperty("axisVisibilityY", "i", "axisVisibilityY", py_name="axisVisibilityY"),
        DgsProperty("axisVisibilityY2", "i", "axisVisibilityY2", py_name="axisVisibilityY2"),
        DgsProperty("pageOrderIndex", "i", "pageOrderIndex", py_name="pageOrderIndex"),
        DgsProperty("plotAreaLeft", "r", "plotAreaLeft", py_name="plotAreaLeft"),
        DgsProperty("plotAreaBottom", "r", "plotAreaBottom", py_name="plotAreaBottom"),
        DgsProperty("plotAreaRight", "r", "plotAreaRight", py_name="plotAreaRight"),
        DgsProperty("plotAreaTop", "r", "plotAreaTop", py_name="plotAreaTop"),
        DgsProperty("elementPaddingLeft", "r", "elementPaddingLeft", py_name="elementPaddingLeft"),
        DgsProperty("elementPaddingBottom", "r", "elementPaddingBottom", py_name="elementPaddingBottom"),
        DgsProperty("elementPaddingRight", "r", "elementPaddingRight", py_name="elementPaddingRight"),
        DgsProperty("elementPaddingTop", "r", "elementPaddingTop", py_name="elementPaddingTop"),
        DgsProperty("gnrl_modif", "i", "gnrl_modif", py_name="gnrl_modif"),
        DgsProperty("fold_id", "p", "fold_id", py_name="fold_id"),
        DgsProperty("root_id", "p", "root_id", py_name="root_id"),
    ]

    def __init__(self) -> None:
        """Initialize PltLinebarplot fields.

        :return: None.
        """
        self.ID: str = ""
        self.loc_name: str = ""
        self.chr_name: str = ""
        self.for_name: str = ""
        self.dat_src: str = ""
        self.gnrl_modby: str = ""
        self.iSchemeStatus: int = 0
        self.xAxisSharing: int = 0
        self.yAxisSharing: int = 0
        self.xAxis2Sharing: int = 0
        self.yAxis2Sharing: int = 0
        self.drawBorder: int = 0
        self.fillBackground: int = 0
        self.borderColor: int = 0
        self.borderStyle: int = 0
        self.borderWidth: int = 0
        self.fillColor: int = 0
        self.axisVisibilityX: int = 0
        self.axisVisibilityX2: int = 0
        self.axisVisibilityY: int = 0
        self.axisVisibilityY2: int = 0
        self.pageOrderIndex: int = 0
        self.plotAreaLeft: float = 0.0
        self.plotAreaBottom: float = 0.0
        self.plotAreaRight: float = 0.0
        self.plotAreaTop: float = 0.0
        self.elementPaddingLeft: float = 0.0
        self.elementPaddingBottom: float = 0.0
        self.elementPaddingRight: float = 0.0
        self.elementPaddingTop: float = 0.0
        self.gnrl_modif: int = 0
        self.fold_id: str | None = None
        self.root_id: str | None = None

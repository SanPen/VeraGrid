# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty



from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement



class GrpPage(DGSElement):
    """PowerFactory GrpPage source record."""

    __slots__ = ('ID', 'fold_id', 'loc_name', 'chr_name', 'for_name', 'dat_src', 'gnrl_modby', 'legacyStyleName', 'iSchemeStatus', 'autoLayoutMode', 'numLayoutColumns', 'curveAreaAlignment', 'visible', 'tabGroupIndex', 'selectedInTabGroup', 'viewportWidth', 'viewportHeight', 'order', 'zoomAreaLeft', 'zoomAreaBottom', 'zoomAreaRight', 'zoomAreaTop', 'gnrl_modif', 'root_id', 'colourPalette', 'resultFile', 'plotStyle', "raw_pfd_payload")
    element_type = "GrpPage"
    properties_list = [
        DgsProperty("ID", "a:40", "ID", py_name="ID"),
        DgsProperty("fold_id", "p", "fold_id", py_name="fold_id"),
        DgsProperty("loc_name", "a:80", "loc_name", py_name="loc_name"),
        DgsProperty("chr_name", "a:40", "chr_name", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "for_name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "dat_src", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "gnrl_modby", py_name="gnrl_modby"),
        DgsProperty("legacyStyleName", "a:80", "legacyStyleName", py_name="legacyStyleName"),
        DgsProperty("iSchemeStatus", "i", "iSchemeStatus", py_name="iSchemeStatus"),
        DgsProperty("autoLayoutMode", "i", "autoLayoutMode", py_name="autoLayoutMode"),
        DgsProperty("numLayoutColumns", "i", "numLayoutColumns", py_name="numLayoutColumns"),
        DgsProperty("curveAreaAlignment", "i", "curveAreaAlignment", py_name="curveAreaAlignment"),
        DgsProperty("visible", "i", "visible", py_name="visible"),
        DgsProperty("tabGroupIndex", "i", "tabGroupIndex", py_name="tabGroupIndex"),
        DgsProperty("selectedInTabGroup", "i", "selectedInTabGroup", py_name="selectedInTabGroup"),
        DgsProperty("viewportWidth", "i", "viewportWidth", py_name="viewportWidth"),
        DgsProperty("viewportHeight", "i", "viewportHeight", py_name="viewportHeight"),
        DgsProperty("order", "r", "order", py_name="order"),
        DgsProperty("zoomAreaLeft", "r", "zoomAreaLeft", py_name="zoomAreaLeft"),
        DgsProperty("zoomAreaBottom", "r", "zoomAreaBottom", py_name="zoomAreaBottom"),
        DgsProperty("zoomAreaRight", "r", "zoomAreaRight", py_name="zoomAreaRight"),
        DgsProperty("zoomAreaTop", "r", "zoomAreaTop", py_name="zoomAreaTop"),
        DgsProperty("gnrl_modif", "i", "gnrl_modif", py_name="gnrl_modif"),
        DgsProperty("root_id", "p", "root_id", py_name="root_id"),
        DgsProperty("colourPalette", "p", "colourPalette", py_name="colourPalette"),
        DgsProperty("resultFile", "p", "resultFile", py_name="resultFile"),
        DgsProperty("plotStyle", "p", "plotStyle", py_name="plotStyle"),
    ]

    def __init__(self) -> None:
        """Initialize source fields.

        :return: None.
        """
        self.ID: str = ""
        self.fold_id: str | None = None
        self.loc_name: str = ""
        self.chr_name: str = ""
        self.for_name: str = ""
        self.dat_src: str = ""
        self.gnrl_modby: str = ""
        self.legacyStyleName: str = ""
        self.iSchemeStatus: int = 0
        self.autoLayoutMode: int = 0
        self.numLayoutColumns: int = 0
        self.curveAreaAlignment: int = 0
        self.visible: int = 0
        self.tabGroupIndex: int = 0
        self.selectedInTabGroup: int = 0
        self.viewportWidth: int = 0
        self.viewportHeight: int = 0
        self.order: float = 0.0
        self.zoomAreaLeft: float = 0.0
        self.zoomAreaBottom: float = 0.0
        self.zoomAreaRight: float = 0.0
        self.zoomAreaTop: float = 0.0
        self.gnrl_modif: int = 0
        self.root_id: str | None = None
        self.colourPalette: str | None = None
        self.resultFile: str | None = None
        self.plotStyle: str | None = None
        self.raw_pfd_payload: bytes | None = None

# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty



from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement



class SetDeskpage(DGSElement):
    """PowerFactory SetDeskpage presentation settings."""

    __slots__ = ('ID', 'fold_id', 'loc_name', 'chr_name', 'for_name', 'dat_src', 'gnrl_modby', 'iSchemeStatus', 'visible', 'viewportWidth', 'viewportHeight', 'tabGroupIndex', 'selectedInTabGroup', 'showSearchField', 'rZoomLBX', 'rZoomLBY', 'rZoomRTX', 'rZoomRTY', 'order', 'gnrl_modif', 'pageStateStr', 'root_id', 'pGrph', "raw_pfd_payload")
    element_type = "SetDeskpage"
    properties_list = [
        DgsProperty("ID", "a:40", "ID", py_name="ID"),
        DgsProperty("fold_id", "p", "fold_id", py_name="fold_id"),
        DgsProperty("loc_name", "a:80", "loc_name", py_name="loc_name"),
        DgsProperty("chr_name", "a:40", "chr_name", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "for_name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "dat_src", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "gnrl_modby", py_name="gnrl_modby"),
        DgsProperty("iSchemeStatus", "i", "iSchemeStatus", py_name="iSchemeStatus"),
        DgsProperty("visible", "i", "visible", py_name="visible"),
        DgsProperty("viewportWidth", "i", "viewportWidth", py_name="viewportWidth"),
        DgsProperty("viewportHeight", "i", "viewportHeight", py_name="viewportHeight"),
        DgsProperty("tabGroupIndex", "i", "tabGroupIndex", py_name="tabGroupIndex"),
        DgsProperty("selectedInTabGroup", "i", "selectedInTabGroup", py_name="selectedInTabGroup"),
        DgsProperty("showSearchField", "i", "showSearchField", py_name="showSearchField"),
        DgsProperty("rZoomLBX", "r", "rZoomLBX", py_name="rZoomLBX"),
        DgsProperty("rZoomLBY", "r", "rZoomLBY", py_name="rZoomLBY"),
        DgsProperty("rZoomRTX", "r", "rZoomRTX", py_name="rZoomRTX"),
        DgsProperty("rZoomRTY", "r", "rZoomRTY", py_name="rZoomRTY"),
        DgsProperty("order", "r", "order", py_name="order"),
        DgsProperty("gnrl_modif", "i", "gnrl_modif", py_name="gnrl_modif"),
        DgsProperty("pageStateStr", "a:2048", "pageStateStr", py_name="pageStateStr"),
        DgsProperty("root_id", "p", "root_id", py_name="root_id"),
        DgsProperty("pGrph", "p", "pGrph", py_name="pGrph"),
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
        self.visible: int = 0
        self.viewportWidth: int = 0
        self.viewportHeight: int = 0
        self.tabGroupIndex: int = 0
        self.selectedInTabGroup: int = 0
        self.showSearchField: int = 0
        self.rZoomLBX: float = 0.0
        self.rZoomLBY: float = 0.0
        self.rZoomRTX: float = 0.0
        self.rZoomRTY: float = 0.0
        self.order: float = 0.0
        self.gnrl_modif: int = 0
        self.pageStateStr: str = ""
        self.root_id: str | None = None
        self.pGrph: str | None = None
        self.raw_pfd_payload: bytes | None = None

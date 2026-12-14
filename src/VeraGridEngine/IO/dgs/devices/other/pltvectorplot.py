# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty

from typing import Any, Dict, List, Tuple


from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement



class PltVectorplot(DGSElement):
    """PowerFactory PltVectorplot source settings."""

    __slots__ = ('ID', 'fold_id', 'loc_name', 'chr_name', 'for_name', 'dat_src', 'gnrl_modby', 'iSchemeStatus', 'drawBorder', 'fillBackground', 'borderColor', 'borderStyle', 'borderWidth', 'fillColor', 'axisVisibilityX', 'axisVisibilityY', 'pageOrderIndex', 'createVectorPlot', 'plotAreaLeft', 'plotAreaBottom', 'plotAreaRight', 'plotAreaTop', 'elementPaddingLeft', 'elementPaddingBottom', 'elementPaddingRight', 'elementPaddingTop', 'gnrl_modif', 'root_id', 'raw_pfd_payload',)
    element_type = "PltVectorplot"
    pfd_field_kinds = [('loc_name', 200), ('chr_name', 200), ('for_name', 200), ('dat_src', 200), ('gnrl_modby', 200), ('iSchemeStatus', 101), ('drawBorder', 101), ('fillBackground', 101), ('borderColor', 101), ('borderStyle', 101), ('borderWidth', 101), ('fillColor', 101), ('axisVisibilityX', 101), ('axisVisibilityY', 101), ('pageOrderIndex', 101), ('createVectorPlot', 101), ('plotAreaLeft', 103), ('plotAreaBottom', 103), ('plotAreaRight', 103), ('plotAreaTop', 103), ('elementPaddingLeft', 103), ('elementPaddingBottom', 103), ('elementPaddingRight', 103), ('elementPaddingTop', 103), ('gnrl_modif', 104), ('dataExtBlob', 303), ('root_id', 400), ('fold_id', 400), ('charact', 500), ('Internals', 500)]
    numeric_names = ()
    reference_names = ()
    properties_list = [
        DgsProperty("ID", "a:40", "ID", py_name="ID"),
        DgsProperty("fold_id", "p", "fold_id", py_name="fold_id"),
        DgsProperty("loc_name", "a:80", "loc_name", py_name="loc_name"),
        DgsProperty("chr_name", "a:40", "chr_name", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "for_name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "dat_src", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "gnrl_modby", py_name="gnrl_modby"),
        DgsProperty("iSchemeStatus", "i", "iSchemeStatus", py_name="iSchemeStatus"),
        DgsProperty("drawBorder", "i", "drawBorder", py_name="drawBorder"),
        DgsProperty("fillBackground", "i", "fillBackground", py_name="fillBackground"),
        DgsProperty("borderColor", "i", "borderColor", py_name="borderColor"),
        DgsProperty("borderStyle", "i", "borderStyle", py_name="borderStyle"),
        DgsProperty("borderWidth", "i", "borderWidth", py_name="borderWidth"),
        DgsProperty("fillColor", "i", "fillColor", py_name="fillColor"),
        DgsProperty("axisVisibilityX", "i", "axisVisibilityX", py_name="axisVisibilityX"),
        DgsProperty("axisVisibilityY", "i", "axisVisibilityY", py_name="axisVisibilityY"),
        DgsProperty("pageOrderIndex", "i", "pageOrderIndex", py_name="pageOrderIndex"),
        DgsProperty("createVectorPlot", "i", "createVectorPlot", py_name="createVectorPlot"),
        DgsProperty("plotAreaLeft", "r", "plotAreaLeft", py_name="plotAreaLeft"),
        DgsProperty("plotAreaBottom", "r", "plotAreaBottom", py_name="plotAreaBottom"),
        DgsProperty("plotAreaRight", "r", "plotAreaRight", py_name="plotAreaRight"),
        DgsProperty("plotAreaTop", "r", "plotAreaTop", py_name="plotAreaTop"),
        DgsProperty("elementPaddingLeft", "r", "elementPaddingLeft", py_name="elementPaddingLeft"),
        DgsProperty("elementPaddingBottom", "r", "elementPaddingBottom", py_name="elementPaddingBottom"),
        DgsProperty("elementPaddingRight", "r", "elementPaddingRight", py_name="elementPaddingRight"),
        DgsProperty("elementPaddingTop", "r", "elementPaddingTop", py_name="elementPaddingTop"),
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
        self.iSchemeStatus: int = 0
        self.drawBorder: int = 0
        self.fillBackground: int = 0
        self.borderColor: int = 0
        self.borderStyle: int = 0
        self.borderWidth: int = 0
        self.fillColor: int = 0
        self.axisVisibilityX: int = 0
        self.axisVisibilityY: int = 0
        self.pageOrderIndex: int = 0
        self.createVectorPlot: int = 0
        self.plotAreaLeft: float = 0.0
        self.plotAreaBottom: float = 0.0
        self.plotAreaRight: float = 0.0
        self.plotAreaTop: float = 0.0
        self.elementPaddingLeft: float = 0.0
        self.elementPaddingBottom: float = 0.0
        self.elementPaddingRight: float = 0.0
        self.elementPaddingTop: float = 0.0
        self.gnrl_modif: int = 0
        self.root_id: str | None = None
        self.raw_pfd_payload: bytes | None = None

    def numeric_vectors(self) -> Tuple[List[float | None], ...]:
        """Return source vectors in field order.

        :return: Ordered source vectors.
        """
        return ()

    def reference_vectors(self) -> Tuple[List[str | None], ...]:
        """Return source vectors in field order.

        :return: Ordered source vectors.
        """
        return ()

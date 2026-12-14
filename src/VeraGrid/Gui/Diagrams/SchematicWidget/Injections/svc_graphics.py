# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations
from typing import TYPE_CHECKING

from VeraGrid.Gui.Diagrams.generic_graphics import SvcSymbol
from VeraGridEngine.Devices.Injections.svc import SVC
from VeraGrid.Gui.Diagrams.SchematicWidget.Injections.injections_template_graphics import InjectionTemplateGraphicItem
from VeraGrid.Gui.DeviceEditors.SvcEditor.svc_device_editor import SvcDeviceEditor
from VeraGrid.Gui.dialog_lifecycle import exec_dialog_safely

if TYPE_CHECKING:
    from VeraGrid.Gui.Diagrams.SchematicWidget.schematic_widget import SchematicWidget
    from VeraGrid.Gui.OperatorsView.operator_schematic import OperatorSchematic


class SvcGraphicItem(InjectionTemplateGraphicItem):
    """SVC graphic item."""

    def __init__(
        self,
        parent,
        api_obj: SVC,
        editor: SchematicWidget | OperatorSchematic,
        draw_labels: bool = True,
    ):
        """
        Initialize an SVC schematic item.

        :param parent: Parent bus graphic item.
        :param api_obj: SVC device instance.
        :param editor: Schematic widget.
        :param draw_labels: Whether to draw labels.
        """
        InjectionTemplateGraphicItem.__init__(
            self,
            parent=parent,
            api_obj=api_obj,
            editor=editor,
            device_type_name="svc",
            w=40,
            h=40,
            draw_labels=draw_labels,
        )
        self.set_glyph(glyph=SvcSymbol(self, h=self.h, w=self.w))

    @property
    def api_object(self) -> SVC:
        """Return the underlying SVC API object."""
        return self._api_object

    def open_device_editor(self) -> bool:
        """Open the dedicated SVC device editor."""
        dialog = SvcDeviceEditor(api_object=self.api_object, circuit=self.editor.circuit)
        exec_dialog_safely(dialog=dialog)
        return True

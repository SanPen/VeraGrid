# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations
from typing import TYPE_CHECKING

from VeraGrid.Gui.Diagrams.generic_graphics import SynchronousCompensatorSymbol
from VeraGridEngine.Devices.Injections.synchronous_compensator import SynchronousCompensator
from VeraGrid.Gui.Diagrams.SchematicWidget.Injections.injections_template_graphics import InjectionTemplateGraphicItem
from VeraGrid.Gui.DeviceEditors.SynchronousCompensatorEditor.synchronous_compensator_device_editor import (
    SynchronousCompensatorDeviceEditor,
)
from VeraGrid.Gui.dialog_lifecycle import exec_dialog_safely

if TYPE_CHECKING:
    from VeraGrid.Gui.Diagrams.SchematicWidget.schematic_widget import SchematicWidget
    from VeraGrid.Gui.OperatorsView.operator_schematic import OperatorSchematic


class SynchronousCompensatorGraphicItem(InjectionTemplateGraphicItem):
    """Synchronous compensator graphic item."""

    def __init__(
        self,
        parent,
        api_obj: SynchronousCompensator,
        editor: SchematicWidget | OperatorSchematic,
        draw_labels: bool = True,
    ):
        """
        Initialize a SynchronousCompensator schematic item.

        :param parent: Parent bus graphic item.
        :param api_obj: SynchronousCompensator device instance.
        :param editor: Schematic widget.
        :param draw_labels: Whether to draw labels.
        """
        InjectionTemplateGraphicItem.__init__(
            self,
            parent=parent,
            api_obj=api_obj,
            editor=editor,
            device_type_name="synchronous_compensator",
            w=40,
            h=40,
            draw_labels=draw_labels,
        )
        self.set_glyph(glyph=SynchronousCompensatorSymbol(self, h=self.h, w=self.w))

    @property
    def api_object(self) -> SynchronousCompensator:
        """Return the underlying SynchronousCompensator API object."""
        return self._api_object

    def open_device_editor(self) -> bool:
        """Open the generic device editor for this SynchronousCompensator."""
        dialog = SynchronousCompensatorDeviceEditor(api_object=self.api_object, circuit=self.editor.circuit)
        exec_dialog_safely(dialog=dialog)
        return True

    def contextMenuEvent(self, event) -> None:
        """Display the SynchronousCompensator context menu."""
        if self.api_object is not None:
            menu = self.get_base_context_menu()
            menu.exec(event.screenPos())
        else:
            self.editor.gui.show_error_toast("The graphic has no API object!")

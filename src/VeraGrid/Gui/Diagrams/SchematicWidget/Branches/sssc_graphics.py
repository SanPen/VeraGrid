# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations
from typing import TYPE_CHECKING
from PySide6.QtGui import QIcon, QPixmap
from PySide6.QtWidgets import QMenu

from VeraGrid.Gui.DeviceEditors.SsscEditor.sssc_device_editor import SsscDeviceEditor
from VeraGrid.Gui.gui_functions import add_menu_entry, translate_context_menu_text
from VeraGrid.Gui.dialog_lifecycle import exec_dialog_safely
from VeraGrid.Gui.Diagrams.SchematicWidget.terminal_item import BarTerminalItem
from VeraGridEngine.Devices.Branches.sssc import SSSC
from VeraGrid.Gui.Diagrams.SchematicWidget.Branches.line_graphics_template import LineGraphicTemplateItem
from VeraGridEngine.enumerations import DynamicSimulationMode

if TYPE_CHECKING:
    from VeraGrid.Gui.Diagrams.SchematicWidget.schematic_widget import SchematicWidget


class SsscGraphicItem(LineGraphicTemplateItem):
    """SSSC branch graphic item."""

    def __init__(
        self,
        from_port: BarTerminalItem,
        to_port: BarTerminalItem,
        editor: SchematicWidget,
        width: int = 5,
        api_object: SSSC | None = None,
        draw_labels: bool = True,
    ) -> None:
        """Initialize an SSSC branch graphic item."""
        LineGraphicTemplateItem.__init__(
            self=self,
            from_port=from_port,
            to_port=to_port,
            editor=editor,
            width=width,
            api_object=api_object,
            draw_labels=draw_labels,
        )

    @property
    def api_object(self) -> SSSC:
        """Return the underlying SSSC API object."""
        return self._api_object

    def open_device_editor(self) -> bool:
        """Open the generic device editor for this SSSC."""
        dialog = SsscDeviceEditor(api_object=self.api_object, circuit=self.editor.circuit)
        exec_dialog_safely(dialog=dialog)
        return True

    def contextMenuEvent(self, event) -> None:
        """Show context menu for the SSSC."""
        if self.api_object is not None:
            menu = QMenu()
            pe = add_menu_entry(
                menu=menu,
                text=translate_context_menu_text("Enable/Disable"),
                icon_path=":/Icons/icons/schematic_active.png",
            )
            pe_icon = QIcon()
            if self.api_object.active:
                pe_icon.addPixmap(QPixmap(":/Icons/icons/uncheck_all.png"))
            else:
                pe_icon.addPixmap(QPixmap(":/Icons/icons/check_all.png"))
            pe.setIcon(pe_icon)
            pe.triggered.connect(self.enable_disable_toggle)

            add_menu_entry(
                menu=menu,
                text=translate_context_menu_text("Draw labels"),
                icon_path=":/Icons/icons/schematic_labels.png",
                function_ptr=self.enable_disable_label_drawing,
                checkeable=True,
                checked_value=self.draw_labels,
            )
            add_menu_entry(
                menu=menu,
                text=translate_context_menu_text("Editor"),
                function_ptr=self.edit,
                icon_path=":/Icons/icons/edit.png",
            )
            add_menu_entry(
                menu=menu,
                text=translate_context_menu_text("RMS Editor"),
                function_ptr=self.edit_dynamic_rms,
                icon_path=":/Icons/icons/dyn_edit.png",
            )
            add_menu_entry(
                menu=menu,
                text=translate_context_menu_text("EMT Editor"),
                function_ptr=self.edit_dynamic_emt,
                icon_path=":/Icons/icons/dyn_emt_edit.png",
            )
            add_menu_entry(
                menu=menu,
                text=translate_context_menu_text("Change bus"),
                icon_path=":/Icons/icons/move_bus.png",
                function_ptr=self.change_bus,
            )
            menu.addSeparator()
            add_menu_entry(
                menu=menu,
                text=translate_context_menu_text("Delete"),
                icon_path=":/Icons/icons/delete3.png",
                function_ptr=self.delete,
            )
            menu.addSeparator()
            self.add_auto_route_style_menu(menu=menu)
            menu.addSeparator()
            add_menu_entry(
                menu=menu,
                text=translate_context_menu_text("Plot profiles"),
                icon_path=":/Icons/icons/plot.png",
                function_ptr=self.plot_profiles,
            )
            menu.exec_(event.screenPos())
        else:
            pass

    def mouseDoubleClickEvent(self, event) -> None:
        """Open the SSSC editor on double click."""
        if self.api_object is not None:
            self.open_device_editor()
        else:
            pass

    def edit(self) -> None:
        """Open the SSSC editor."""
        self.open_device_editor()

    def edit_dynamic_rms(self) -> None:
        """Open the RMS editor."""
        self.editor.gui.open_dynamic_editor(
            api_object=self.api_object,
            circuit=self.editor.circuit,
            preferred_mode=DynamicSimulationMode.RMS,
        )

    def edit_dynamic_emt(self) -> None:
        """Open the EMT editor."""
        self.editor.gui.open_dynamic_editor(
            api_object=self.api_object,
            circuit=self.editor.circuit,
            preferred_mode=DynamicSimulationMode.EMT,
        )

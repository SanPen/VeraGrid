# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.  
# SPDX-License-Identifier: MPL-2.0

from __future__ import annotations
from typing import TYPE_CHECKING, Union

from PySide6.QtCore import Qt, QRectF
from PySide6.QtGui import QPen, QBrush
from PySide6.QtWidgets import QMenu, QGraphicsRectItem, QGraphicsSceneContextMenuEvent
from VeraGrid.Gui.gui_functions import add_menu_entry, translate_context_menu_text
from VeraGrid.Gui.dialog_lifecycle import exec_dialog_safely
from VeraGrid.Gui.Diagrams.SchematicWidget.terminal_item import BarTerminalItem, RoundTerminalItem
from VeraGrid.Gui.DeviceEditors.LineEditor.line_device_editor import LineDeviceEditorDialog
from VeraGrid.Gui.messages import yes_no_question, warning_msg
from VeraGrid.Gui.Diagrams.SchematicWidget.Branches.line_graphics_template import LineGraphicTemplateItem
from VeraGridEngine.Devices.Branches.line import Line, SequenceLineType
from VeraGridEngine.enumerations import DeviceType
from VeraGridEngine.enumerations import DynamicSimulationMode

if TYPE_CHECKING:  # Only imports the below statements during type checking
    from VeraGrid.Gui.Diagrams.SchematicWidget.schematic_widget import SchematicWidget


class LineGraphicItem(LineGraphicTemplateItem):
    """
    LineGraphicItem
    """

    def __init__(self,
                 from_port: Union[BarTerminalItem, RoundTerminalItem],
                 to_port: Union[BarTerminalItem, RoundTerminalItem, None],
                 editor: SchematicWidget,
                 width=5,
                 api_object: Line = None,
                 draw_labels: bool = True):
        """

        :param from_port:
        :param to_port:
        :param editor:
        :param width:
        :param api_object:
        :param draw_labels:
        """
        LineGraphicTemplateItem.__init__(self,
                                         from_port=from_port,
                                         to_port=to_port,
                                         editor=editor,
                                         width=width,
                                         api_object=api_object,
                                         draw_labels=draw_labels)

    @property
    def api_object(self) -> Line:
        return self._api_object

    def open_device_editor(self) -> bool:
        """
        Open the line editor.

        :return: ``True`` when the editor was opened.
        """
        dlg = LineDeviceEditorDialog(api_object=self.api_object, circuit=self.editor.circuit)
        if exec_dialog_safely(dialog=dlg):
            return True
        else:
            return True

    def make_switch_symbol(self):
        """
        Mathe the switch symbol
        :return:
        """
        h = 40.0
        w = h
        self.symbol = QGraphicsRectItem(QRectF(0, 0, w, h), parent=self)
        self.symbol.setPen(QPen(self.color, self.width, self.style))
        if self.api_object.active:
            self.symbol.setBrush(self.color)
        else:
            self.symbol.setBrush(QBrush(Qt.GlobalColor.white))

    def make_reactance_symbol(self):
        """
        Make the reactance symbol
        :return:
        """
        h = 40.0
        w = 2 * h
        self.symbol = QGraphicsRectItem(QRectF(0, 0, w, h), parent=self)
        self.symbol.setPen(QPen(self.color, self.width, self.style))
        self.symbol.setBrush(self.color)

    def mouseDoubleClickEvent(self, event):
        """
        On double click, edit
        :param event:
        :return:
        """
        if self.api_object is not None:
            if self.api_object.device_type in [DeviceType.Transformer2WDevice, DeviceType.LineDevice]:
                self.open_device_editor()
            elif self.api_object.device_type is DeviceType.SwitchDevice:
                # change state
                self.enable_disable_toggle()

    def contextMenuEvent(self, event: QGraphicsSceneContextMenuEvent):
        """
        Show context menu
        @param event:
        @return:
        """
        if self.api_object is not None:
            menu = QMenu()

            menu.addSection(translate_context_menu_text("Line"))

            add_menu_entry(menu=menu,
                           text=translate_context_menu_text("Active"),
                           icon_path=":/Icons/icons/schematic_active.png",
                           function_ptr=self.enable_disable_toggle,
                           checkeable=True,
                           checked_value=self.api_object.active)

            add_menu_entry(menu=menu,
                           text=translate_context_menu_text("Draw labels"),
                           icon_path=":/Icons/icons/schematic_labels.png",
                           function_ptr=self.enable_disable_label_drawing,
                           checkeable=True,
                           checked_value=self.draw_labels)

            add_menu_entry(menu=menu,
                           text=translate_context_menu_text("Editor"),
                           function_ptr=self.edit,
                           icon_path=":/Icons/icons/edit.png")

            add_menu_entry(menu=menu,
                           text=translate_context_menu_text("RMS Editor"),
                           function_ptr=self.edit_dynamic_rms,
                           icon_path=":/Icons/icons/dyn_edit.png")

            add_menu_entry(menu=menu,
                           text=translate_context_menu_text("EMT Editor"),
                           function_ptr=self.edit_dynamic_emt,
                           icon_path=":/Icons/icons/dyn_emt_edit.png")

            add_menu_entry(menu=menu,
                           text=translate_context_menu_text("Change bus"),
                           function_ptr=self.change_bus,
                           icon_path=":/Icons/icons/move_bus.png")

            menu.addSeparator()

            add_menu_entry(menu=menu,
                           text=translate_context_menu_text("Plot profiles"),
                           function_ptr=self.plot_profiles,
                           icon_path=":/Icons/icons/plot.png")

            add_menu_entry(menu=menu,
                           text=translate_context_menu_text("Assign rate to profile"),
                           function_ptr=self.assign_rate_to_profile,
                           icon_path=":/Icons/icons/assign_to_profile.png")

            add_menu_entry(menu=menu,
                           text=translate_context_menu_text("Assign active state to profile"),
                           function_ptr=self.assign_status_to_profile,
                           icon_path=":/Icons/icons/assign_to_profile.png")

            add_menu_entry(menu=menu,
                           text=translate_context_menu_text("Add to catalogue"),
                           function_ptr=self.add_to_catalogue,
                           icon_path=":/Icons/icons/Catalogue.png")

            add_menu_entry(menu=menu,
                           text=translate_context_menu_text("Split line"),
                           function_ptr=self.split_line,
                           icon_path=":/Icons/icons/divide.png")

            add_menu_entry(menu=menu,
                           text=translate_context_menu_text("Split line with in/out"),
                           function_ptr=self.split_line_in_out,
                           icon_path=":/Icons/icons/divide.png")

            menu.addSeparator()
            self.add_auto_route_style_menu(menu=menu)
            menu.addSeparator()

            add_menu_entry(menu=menu,
                           text=translate_context_menu_text("Delete"),
                           function_ptr=self.delete,
                           icon_path=":/Icons/icons/delete_schematic.png")

            menu.addSection(translate_context_menu_text("Convert to"))

            add_menu_entry(menu=menu,
                           text=translate_context_menu_text("Transformer"),
                           function_ptr=self.to_transformer,
                           icon_path=":/Icons/icons/to_transformer.png")

            add_menu_entry(menu=menu,
                           text=translate_context_menu_text("HVDC"),
                           function_ptr=self.to_hvdc,
                           icon_path=":/Icons/icons/to_hvdc.png")

            add_menu_entry(menu=menu,
                           text=translate_context_menu_text("VSC"),
                           function_ptr=self.to_vsc,
                           icon_path=":/Icons/icons/to_vsc.png")

            add_menu_entry(menu=menu,
                           text=translate_context_menu_text("LCC"),
                           function_ptr=self.to_lcc,
                           icon_path=":/Icons/icons/to_vsc.png")

            add_menu_entry(menu=menu,
                           text=translate_context_menu_text("UPFC"),
                           function_ptr=self.to_upfc,
                           icon_path=":/Icons/icons/to_upfc.png")

            add_menu_entry(menu=menu,
                           text=translate_context_menu_text("TCSC"),
                           function_ptr=self.to_tcsc,
                           icon_path=":/Icons/icons/tcsc.png")

            add_menu_entry(menu=menu,
                           text=translate_context_menu_text("SSSC"),
                           function_ptr=self.to_sssc,
                           icon_path=":/Icons/icons/sssc.png")

            add_menu_entry(menu=menu,
                           text=translate_context_menu_text("IPFC"),
                           function_ptr=self.to_ipfc,
                           icon_path=":/Icons/icons/ipfc.png")

            add_menu_entry(menu=menu,
                           text=translate_context_menu_text("Series reactance"),
                           function_ptr=self.to_series_reactance,
                           icon_path=":/Icons/icons/to_series_reactance.png")

            add_menu_entry(menu=menu,
                           text=translate_context_menu_text("Switch"),
                           function_ptr=self.to_switch,
                           icon_path=":/Icons/icons/switch.png")

            self.add_protection_menu(menu)

            menu.exec(event.screenPos())
        else:
            pass

    def plot_profiles(self) -> None:
        """
        Plot the time series profiles
        @return:
        """
        # get the index of this object
        i = self.editor.circuit.get_branches().index(self.api_object)
        self.editor.plot_branch(i, self.api_object)

    def edit(self):
        """
        Open the appropriate editor dialogue
        :return:
        """
        self.open_device_editor()

    def edit_dynamic_rms(self):
        """
        Open the unified dynamic editor workspace for this generator.
        """

        self.editor.gui.open_dynamic_editor(api_object=self.api_object, circuit=self.editor.circuit,
                                            preferred_mode=DynamicSimulationMode.RMS)

    def edit_dynamic_emt(self):
        """
        Open the unified dynamic editor workspace for this generator.
        """

        self.editor.gui.open_dynamic_editor(api_object=self.api_object, circuit=self.editor.circuit,
                                            preferred_mode=DynamicSimulationMode.EMT)

    def add_to_catalogue(self):
        """
        Add this to the catalogue
        """
        ok = yes_no_question(text=self.tr("A template will be generated using this line values per unit of length"),
                             title=self.tr("Add sequence line type"))

        if ok:
            # rate = I
            rated_current = self.api_object.rate / (self.api_object.Vf * 1.73205080757)  # MVA = kA * kV * sqrt(3)

            tpe = SequenceLineType(name='SequenceLine from ' + self.api_object.name,
                                   idtag=None,
                                   Imax=rated_current,
                                   Vnom=self.api_object.Vf,
                                   R=self.api_object.R / self.api_object.length,
                                   X=self.api_object.X / self.api_object.length,
                                   B=self.api_object.B / self.api_object.length,
                                   R0=self.api_object.R0 / self.api_object.length,
                                   X0=self.api_object.X0 / self.api_object.length,
                                   B0=self.api_object.B0 / self.api_object.length)

            self.editor.circuit.add_sequence_line(tpe)

    def split_line(self):
        """
        Split the line
        :return:
        """
        self.editor.split_line(line_graphics=self)

    def split_line_in_out(self):
        """
        Split the line
        :return:
        """
        self.editor.split_line_in_out(line_graphics=self)

    def to_transformer(self):
        """
        Convert this object to transformer
        :return:
        """
        ok = yes_no_question(self.tr('Are you sure that you want to convert this line into a transformer?'), self.tr('Convert line'))
        if ok:
            self.editor.convert_line_to_transformer(line=self.api_object, line_graphic=self)

    def to_hvdc(self):
        """
        Convert this object to HVDC
        :return:
        """
        ok = yes_no_question(self.tr('Are you sure that you want to convert this line into a HVDC line?'), self.tr('Convert line'))
        if ok:
            self.editor.convert_line_to_hvdc(line=self.api_object, line_graphic=self)

    def to_vsc(self):
        """
        Convert this object to VSC
        :return:
        """
        if self.api_object.convertible_to_vsc():
            ok = yes_no_question(self.tr('Are you sure that you want to convert this line into a VSC device?'),
                                 self.tr('Convert line'))
            if ok:
                self.editor.convert_line_to_vsc(line=self.api_object, line_graphic=self)
        else:
            warning_msg(self.tr('Unable to convert to VSC. One of the buses must be DC and the other AC.'))

    def to_lcc(self) -> None:
        """Convert an AC/DC line to an LCC after confirming the new parameters.

        :return: None.
        """
        if self.api_object.convertible_to_vsc():
            if yes_no_question(self.tr('Convert this line to an LCC? The LCC will use default bridge parameters; '
                                       'line impedance is not transferred.'), self.tr('Convert line')):
                self.editor.convert_line_to_lcc(line=self.api_object, line_graphic=self)
            else:
                pass
        else:
            warning_msg(self.tr('Unable to convert to LCC. One bus must be DC and the other AC.'))

    def to_upfc(self):
        """
        Convert this object to UPFC
        :return:
        """
        ok = yes_no_question(self.tr('Are you sure that you want to convert this line into a UPFC device?'),
                             self.tr('Convert line'))
        if ok:
            self.editor.convert_line_to_upfc(line=self.api_object, line_graphic=self)

    def to_tcsc(self):
        """
        Convert this object to TCSC.
        """
        ok = yes_no_question(self.tr('Are you sure that you want to convert this line into a TCSC device?'),
                             self.tr('Convert line'))
        if ok:
            self.editor.convert_line_to_tcsc(line=self.api_object, line_graphic=self)

    def to_sssc(self):
        """
        Convert this object to SSSC.
        """
        ok = yes_no_question(self.tr('Are you sure that you want to convert this line into an SSSC device?'),
                             self.tr('Convert line'))
        if ok:
            self.editor.convert_line_to_sssc(line=self.api_object, line_graphic=self)

    def to_ipfc(self):
        """
        Convert this object to IPFC.
        """
        ok = yes_no_question(self.tr('Are you sure that you want to convert this line into an IPFC device?'),
                             self.tr('Convert line'))
        if ok:
            self.editor.convert_line_to_ipfc(line=self.api_object, line_graphic=self)

    def to_series_reactance(self):
        """
        Convert this object to series reactance
        :return:
        """
        ok = yes_no_question(self.tr('Are you sure that you want to convert this line into a series reactance device?'),
                             self.tr('Convert line'))
        if ok:
            self.editor.convert_line_to_series_reactance(line=self.api_object, line_graphic=self)

    def to_switch(self):
        """
        Convert this object to switch
        :return:
        """
        ok = yes_no_question(self.tr('Are you sure that you want to convert this line into a switch device?'),
                             self.tr('Convert line'))
        if ok:
            self.editor.convert_line_to_switch(line=self.api_object, line_graphic=self)

    def __str__(self):

        if self.api_object is None:
            return f"Line graphics {hex(id(self))}"
        else:
            return f"Graphics of {self.api_object.name} [{hex(id(self))}]"

    def __repr__(self):
        return str(self)

# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

import json
import os
from datetime import datetime
from enum import Enum
from functools import partial
from typing import Dict, TYPE_CHECKING, Union, Any
from PySide6 import QtCore, QtGui, QtWidgets

import VeraGrid.ThirdParty.qdarktheme as qdarktheme
from VeraGridEngine.IO.file_system import get_create_veragrid_folder
from VeraGrid.Gui.Diagrams.SchematicWidget.schematic_widget import SchematicWidget
from VeraGrid.Gui.Diagrams.generic_graphics import set_dark_mode, set_light_mode
from VeraGrid.Gui.i18n import (
    ApplicationLanguage,
    ApplicationTranslator,
    get_language_display_text,
    get_language_flag_icon_path,
    language_from_name,
)
from VeraGrid.Gui.Settings.configuration_io import (
    config_data_to_struct,
    config_file_exists,
    config_file_path,
    get_combo_box_config_value,
    gui_struct_to_data,
    set_combo_box_config_value,
)
from VeraGrid.plugins import PluginsInfo, PluginFunction
from VeraGrid.Gui.gui_functions import ComboModel, ComboStableKey, add_menu_entry

if TYPE_CHECKING:
    from VeraGrid.Gui.Main.VeraGridMain import VeraGridMainGUI


def get_combo_box_config_value(combo_box: QtWidgets.QComboBox) -> Any:
    """
    Return a stable value for combo-box settings when item data is available.

    :param combo_box: Combo box to serialize.
    :return: Serializable combo value.
    """
    stable_key: ComboStableKey = combo_box.currentData(ComboModel.StableKeyRole)
    if stable_key is None:
        runtime_data: Any = combo_box.currentData()
        if isinstance(runtime_data, Enum):
            return str(runtime_data.value)
        elif isinstance(runtime_data, (str, int, float, bool)):
            return runtime_data
        else:
            return combo_box.currentText()
    else:
        return stable_key


def set_combo_box_config_value(combo_box: QtWidgets.QComboBox, value: Any) -> None:
    """
    Restore a combo-box setting using item data first, then legacy text.

    :param combo_box: Combo box to restore.
    :param value: Stored setting value.
    :return: Nothing.
    """
    index: int = combo_box.findData(value, role=ComboModel.StableKeyRole)
    if index < 0:
        index = combo_box.findData(str(value), role=ComboModel.StableKeyRole)
    else:
        pass

    if index < 0:
        index = combo_box.findData(value)
    else:
        pass

    if index < 0:
        index = combo_box.findData(str(value))
    else:
        pass

    if index < 0:
        for i in range(combo_box.count()):
            runtime_data: Any = combo_box.itemData(i)
            if isinstance(runtime_data, Enum):
                if str(runtime_data.value) == str(value):
                    index = i
                    break
                else:
                    pass
            else:
                pass
    else:
        pass

    if index < 0:
        for i in range(combo_box.count()):
            item_data: ComboStableKey = combo_box.itemData(i, ComboModel.StableKeyRole)
            if str(item_data) == str(value):
                index = i
                break
            else:
                pass

    if index < 0:
        index = combo_box.findText(str(value))
    else:
        pass

    if -1 < index < combo_box.count():
        combo_box.setCurrentIndex(index)
    else:
        pass


def gui_struct_to_data(data_: Dict[str, Union[float, int, str, bool, Dict[str, Union[float, int, str, bool, Dict]]]],
                       struct_: Dict[str, Dict[str, Any]]):
    """
    Recursive function to get the config dictionary from the GUI values
    :param data_: Dictionary to fill
    :param struct_: the result with self.get_config_structure()
    """
    for key, value in struct_.items():
        if isinstance(value, dict):
            sub_data: Dict[str, Union[float, int, str, bool, Dict[str, Any]]] = dict()
            data_[key] = sub_data
            gui_struct_to_data(sub_data, value)
        elif isinstance(value, QtWidgets.QComboBox):
            data_[key] = get_combo_box_config_value(value)
        elif isinstance(value, QtWidgets.QDoubleSpinBox):
            data_[key] = value.value()
        elif isinstance(value, QtWidgets.QSpinBox):
            data_[key] = value.value()
        elif isinstance(value, QtWidgets.QAbstractButton):
            data_[key] = value.isChecked()
        elif isinstance(value, str):
            data_[key] = value
        elif isinstance(value, int):
            data_[key] = value
        elif isinstance(value, float):
            data_[key] = value
        elif isinstance(value, bool):
            data_[key] = value
        else:
            raise Exception(f'unknown structure {value}')


def config_data_to_struct(data_: Dict[str, Union[Dict[str, Any], str, Any]],
                          struct_: Dict[str, Dict[str, Any]]) -> None:
    """
    Recursive function to set the GUI objects' values from the config dictionary
    :param data_: config dictionary with values from the file
    :param struct_: result of self.get_config_structure()
    """
    for key, object_to_set in struct_.items():

        # get the value in data_ that corresponds to the object to be set
        corresponding_data = data_.get(key, None)

        if corresponding_data is not None:

            # print("config debug:", key, corresponding_data)

            if isinstance(object_to_set, dict):
                if isinstance(corresponding_data, dict):
                    config_data_to_struct(corresponding_data, object_to_set)
                else:
                    pass

            elif isinstance(object_to_set, QtWidgets.QComboBox):
                set_combo_box_config_value(combo_box=object_to_set, value=corresponding_data)

            elif isinstance(object_to_set, QtWidgets.QDoubleSpinBox):
                if isinstance(corresponding_data, (int, float)):
                    object_to_set.setValue(float(corresponding_data))
                else:
                    pass

            elif isinstance(object_to_set, QtWidgets.QSpinBox):
                if isinstance(corresponding_data, (int, float)):
                    object_to_set.setValue(int(corresponding_data))
                else:
                    pass

            elif isinstance(object_to_set, QtWidgets.QAbstractButton):
                object_to_set.setChecked(bool(corresponding_data))

            elif isinstance(object_to_set, str):
                pass
            elif isinstance(object_to_set, float):
                pass
            elif isinstance(object_to_set, int):
                pass
            elif isinstance(object_to_set, bool):
                pass
            else:
                raise Exception('unknown structure')
        else:
            print(f"{key} has no entry in config")


class ConfigurationMain(QtCore.QObject):
    """
    Configuration, theme, language, and plugin controller.
    """

    def __init__(self, main: VeraGridMainGUI) -> None:
        """
        Initialize the configuration controller with a reference to the main window.

        :param main: Main GUI window instance.
        :return: None.
        """
        QtCore.QObject.__init__(self, parent=main)
        self.main: VeraGridMainGUI = main

        # plugins
        self.plugins_info = PluginsInfo()

        # The language widgets are owned by SettingsWindow; keep attributes for compatibility.
        self.language_label: QtWidgets.QLabel = self.main.settings_window.general_ui.language_label
        self.language_combo_box: QtWidgets.QComboBox = self.main.settings_window.general_ui.language_combo_box
        self.create_language_controls()

        # Use the checkbox state-change signal so the theme refresh path runs for both
        # user clicks and programmatic setChecked() calls during configuration loading.
        self.main.settings_window.general_ui.dark_mode_checkBox.toggled.connect(
            self.on_dark_mode_checkBox_toggled
        )

        self.plugins_investment_evaluation_method_dict = dict()

        # DateTime change
        self.main.settings_window.general_ui.snapshot_dateTimeEdit.dateTimeChanged.connect(
            self.snapshot_datetime_changed
        )

        self.plugin_windows_list = list()
        self.translation_controller: ApplicationTranslator | None = None

    def create_language_controls(self) -> None:
        """
        Wire the language selector hosted in the SettingsWindow.

        :returns: None.
        """
        self.refresh_language_combo_box_texts()
        self.language_combo_box.currentIndexChanged.connect(self.language_selection_changed)

    def refresh_language_combo_box_texts(self) -> None:
        """
        Rebuild the language selector labels in the currently active language.

        :returns: None.
        """
        self.main.settings_window.refresh_language_combo_box_texts()

    def set_translation_controller(self, translation_controller: ApplicationTranslator) -> None:
        """
        Attach the application translation controller to this settings controller.

        :param translation_controller: Shared application translation controller.
        :returns: None.
        """
        self.translation_controller = translation_controller
        self.refresh_language_combo_box_texts()

        current_language: ApplicationLanguage = translation_controller.get_current_language()
        self.set_selected_language(current_language)

    def get_selected_language(self) -> ApplicationLanguage:
        """
        Return the language currently selected in the GUI.

        :returns: Selected application language.
        """
        return self.main.settings_window.get_selected_language()

    def set_selected_language(self, language: ApplicationLanguage) -> None:
        """
        Select one language option in the GUI without triggering signal loops.

        :param language: Language to select.
        :returns: None.
        """
        self.main.settings_window.set_selected_language(language)

    def language_selection_changed(self, _index: int) -> None:
        """
        Apply the newly selected language to the running application.

        :param _index: Qt combo-box index.
        :returns: None.
        """
        if self.translation_controller is not None:
            selected_language: ApplicationLanguage = self.get_selected_language()
            self.translation_controller.set_language(selected_language)
            self.main.retranslate_ui()
            self.save_gui_config()
        else:
            pass

    def refresh_runtime_translations(self) -> None:
        """
        Refresh runtime-owned configuration strings after a language change.

        :returns: None.
        """
        self.refresh_language_combo_box_texts()

    @QtCore.Slot(bool)
    def on_dark_mode_checkBox_toggled(self, checked: bool) -> None:
        """
        Apply the GUI theme after the Main dark-mode checkbox changes.

        :param checked: Current checkbox state.
        :return: None.
        """
        self.change_theme_mode(checked)

    def change_theme_mode(self, _checked: bool | None = None) -> None:
        """
        Change the GUI theme.

        :param _checked: Checkbox state provided by the Qt signal when available.
        :return: None.
        """
        custom_colors: dict[str, str | dict[str, str]] = {
            "primary": "#00aa88ff",
            "primary>list.selectionBackground": "#00aa88be",
        }

        if _checked is None:
            dark_theme: bool = self.main.settings_window.is_dark_mode_checked()
        else:
            dark_theme = _checked

        if dark_theme:
            qdarktheme.setup_theme(theme='dark',
                                   custom_colors=custom_colors,
                                   additional_qss="QToolTip {color: white; background-color: black; border: 0px; }")
            set_dark_mode()

            # note: The 0px border on the tooltips allow it to render properly
            for diagram in self.main.diagrams_tab.diagram_widgets_list:
                if isinstance(diagram, SchematicWidget):
                    diagram.set_dark_mode()

            self.main.dynamic_editor_workspace_session.set_dark_mode()

            self.main.diagrams_tab.colour_diagrams()

        else:
            qdarktheme.setup_theme(theme='light',
                                   custom_colors=custom_colors,
                                   additional_qss="QToolTip {color: black; background-color: white; border: 0px;}")
            set_light_mode()

            # note: The 0px border on the tooltips allow it to render properly
            for diagram in self.main.diagrams_tab.diagram_widgets_list:
                if isinstance(diagram, SchematicWidget):
                    diagram.set_light_mode()

            self.main.dynamic_editor_workspace_session.set_light_mode()

            self.main.diagrams_tab.colour_diagrams()

    @staticmethod
    def config_file_path() -> str:
        """
        get the config file path
        :return: config file path
        """
        return os.path.join(get_create_veragrid_folder(), 'gui_config.json')

    def config_file_exists(self) -> bool:
        """
        Check if the config file exists
        :return: True / False
        """
        return os.path.exists(self.config_file_path())

    def get_config_structure(self) -> Dict[str, Dict[str, Any]]:
        """
        Get the persistent GUI preferences used by both save and restore.

        Language is handled by get_gui_config_data/apply_gui_config and server
        settings by ServerMain. Circuit data, searches, and model-dependent
        selections are not global preferences.

        :return: Settings sections mapped to their GUI controls.
        """
        struct: Dict[str, Dict[str, Any]] = self.main.settings_window.get_config_structure()
        struct["results"] = {
            "transpose": self.main.results_tab.ui.results_transpose_button,
            "as_abs": self.main.results_tab.ui.results_as_abs_button,
            "colouring": self.main.results_tab.ui.colouringComboBox,
        }
        struct["profiles"] = {
            "scale_factor": self.main.database_tab.ui.profile_factor_doubleSpinBox,
        }
        return struct

    def get_gui_config_data(self) -> Dict[str, Dict[str, Union[float, int, str, bool]]]:
        """
        Get a dictionary with the GUI configuration data
        :return:
        """
        struct = self.get_config_structure()
        data = dict()
        gui_struct_to_data(data, struct)

        # Persist the language as an enum name so the saved value remains stable
        # even when the visible language labels themselves are translated.
        graphics_data: object = data.get("graphics", None)
        if isinstance(graphics_data, dict):
            graphics_data["language"] = self.get_selected_language().name
        else:
            pass

        return data

    def save_gui_config(self):
        """
        Save the GUI configuration
        :return:
        """
        data = self.get_gui_config_data()
        with open(self.config_file_path(), "w") as f:
            f.write(json.dumps(data, indent=4))

    def apply_gui_config(self, data: Dict[str, Dict[str, Any]]):
        """
        Apply GUI configuration dictionary
        :param data: GUI configuration dictionary
        """

        struct = self.get_config_structure()
        config_data_to_struct(data_=data, struct_=struct)

        # Apply the theme through the same path used by the dark-mode checkbox,
        # so the main editor, console, diagrams, and dynamic editor stay aligned.
        self.change_theme_mode()

        graphics_data: object = data.get("graphics", None)
        if isinstance(graphics_data, dict):
            saved_language_name: object = graphics_data.get("language", None)
            if isinstance(saved_language_name, str):
                selected_language: ApplicationLanguage = language_from_name(saved_language_name)
                self.set_selected_language(selected_language)

                if self.translation_controller is not None:
                    self.translation_controller.set_language(selected_language)
                else:
                    pass
            else:
                pass
        else:
            pass

    def load_gui_config(self) -> None:
        """
        Load GUI configuration from the local user folder
        """
        if self.config_file_exists():
            with open(self.config_file_path(), "r") as f:
                try:
                    data = json.load(f)
                    self.apply_gui_config(data=data)
                    self.change_theme_mode()
                except json.decoder.JSONDecodeError as e:
                    print(e)
                    self.save_gui_config()
                    print("GUI config file was erroneous, wrote a new one")

    def snapshot_datetime_changed(self):
        """
        Upon change of the snapshot datetime, change the circuit snapshot datetime
        """
        date_time_value = self.main.settings_window.general_ui.snapshot_dateTimeEdit.dateTime().toPython()

        if isinstance(date_time_value, datetime):
            self.main.circuit.snapshot_time = date_time_value
        else:
            pass

    def add_plugins(self):
        """
        Add the plugins information and create the menu entries
        """
        self.main.ui.menuplugins.clear()

        add_menu_entry(menu=self.main.ui.menuplugins,
                       text=QtCore.QCoreApplication.translate("ContextMenu", "Reload"),
                       icon_path=":/Icons/icons/undo.png",
                       function_ptr=self.add_plugins)

        self.plugins_info.read()  # force refresh

        self.plugins_investment_evaluation_method_dict = dict()

        # for every plugin...
        for key, plugin_info in self.plugins_info.plugins.items():

            # maybe add the main function
            if plugin_info.main_fcn.function_ptr is not None:
                # Bind this action to its plugin before the loop advances.
                add_menu_entry(
                    menu=self.main.ui.menuplugins,
                    text=plugin_info.name,
                    icon_path=":/Icons/icons/plugin.png",
                    icon_pixmap=plugin_info.icon,
                    function_ptr=partial(self.launch_plugin, plugin_info.main_fcn)
                )

            # maybe add the investments function
            if plugin_info.investments_fcn.function_ptr is not None:
                self.plugins_investment_evaluation_method_dict[
                    plugin_info.investments_fcn.alias
                ] = plugin_info.investments_fcn.function_ptr

    def launch_plugin(self, fcn: PluginFunction):
        """
        Action wrapper to launch the plugin
        :param fcn: some PluginFunction
        """

        # call the main function of the plugin
        ret = fcn.get_pointer_lambda(gui_instance=self.main)()

        if fcn.call_gui and ret is not None:
            if isinstance(ret, QtWidgets.QWidget):
                self.plugin_windows_list.append(ret)  # This avoids the window to be garbage collected and be displayed
                ret.show()
            else:
                pass

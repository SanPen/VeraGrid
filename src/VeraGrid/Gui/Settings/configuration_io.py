# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

import os
from enum import Enum
from typing import Any, Dict, Union
from PySide6 import QtWidgets

from VeraGridEngine.IO.file_system import get_create_veragrid_folder
from VeraGrid.Gui.gui_functions import ComboModel, ComboStableKey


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


def gui_struct_to_data(
    data_: Dict[str, Union[float, int, str, bool, Dict[str, Any]]],
    struct_: Dict[str, Any],
) -> None:
    """
    Recursive function to get the config dictionary from the GUI values.

    :param data_: Dictionary to fill.
    :param struct_: The result of ``get_config_structure()``.
    :return: None.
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
        elif isinstance(value, QtWidgets.QCheckBox):
            data_[key] = value.isChecked()
        elif isinstance(value, QtWidgets.QRadioButton):
            data_[key] = value.isChecked()
        elif isinstance(value, (str, int, float, bool)):
            data_[key] = value
        else:
            raise Exception(f'unknown structure {value}')


def config_data_to_struct(
    data_: Dict[str, Union[Dict[str, Any], str, Any]],
    struct_: Dict[str, Any],
) -> None:
    """
    Recursive function to set the GUI objects' values from the config dictionary.

    :param data_: Config dictionary with values from the file.
    :param struct_: Result of ``get_config_structure()``.
    :return: None.
    """
    for key, object_to_set in struct_.items():
        val = data_.get(key, None)

        if val is not None:
            if isinstance(object_to_set, dict):
                if isinstance(val, dict):
                    config_data_to_struct(val, object_to_set)
                else:
                    pass
            elif isinstance(object_to_set, QtWidgets.QComboBox):
                set_combo_box_config_value(object_to_set, val)
            elif isinstance(object_to_set, QtWidgets.QDoubleSpinBox):
                if isinstance(val, (int, float, str)):
                    object_to_set.setValue(float(val))
                else:
                    pass
            elif isinstance(object_to_set, QtWidgets.QSpinBox):
                if isinstance(val, (int, float, str)):
                    object_to_set.setValue(int(val))
                else:
                    pass
            elif isinstance(object_to_set, QtWidgets.QCheckBox):
                object_to_set.setChecked(bool(val))
            elif isinstance(object_to_set, QtWidgets.QRadioButton):
                object_to_set.setChecked(bool(val))
            else:
                pass
        else:
            pass


def config_file_path() -> str:
    """
    Get the persistent GUI configuration file path.

    :return: Config file path.
    """
    return os.path.join(get_create_veragrid_folder(), 'gui_config.json')


def config_file_exists() -> bool:
    """
    Check if the persistent GUI configuration file exists.

    :return: True if the file exists, False otherwise.
    """
    return os.path.exists(config_file_path())

# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

import unicodedata
from typing import Dict, List, Mapping, Sequence

from PySide6 import QtCore, QtGui, QtWidgets

from VeraGrid.Gui.Icons.icon_associations import DEV_ICONS_DICT
from VeraGrid.Gui.popup_resize_grip import PopupResizeGrip
from VeraGridEngine.Devices.Events.dynamic_plot import DynamicPlot
from VeraGridEngine.Devices.Events.emt_events_group import EmtEventsGroup
from VeraGridEngine.Devices.types import ALL_DEV_TYPES
from VeraGridEngine.enumerations import DeviceType


class DeviceSelectorPanel(QtWidgets.QFrame):
    """
    Searchable panel to select one device from a device tree.
    """

    selection_made = QtCore.Signal(object)
    selection_cancelled = QtCore.Signal()

    def __init__(self,
                 devices_by_type: Mapping[DeviceType, Sequence[ALL_DEV_TYPES | DynamicPlot | EmtEventsGroup]],
                 allow_none: bool = False,
                 parent: QtWidgets.QWidget | None = None) -> None:
        """
        Constructor.

        :param devices_by_type: Dictionary with device types and their devices.
        :param allow_none: Add a selectable None entry.
        :param parent: Parent widget.
        """
        QtWidgets.QFrame.__init__(self, parent=parent)

        self.devices_by_type: Mapping[DeviceType, Sequence[ALL_DEV_TYPES | DynamicPlot | EmtEventsGroup]] = devices_by_type
        self.allow_none: bool = allow_none
        self.selected_device: ALL_DEV_TYPES | DynamicPlot | EmtEventsGroup | None = None
        self.has_selection: bool = False
        self.resize_grip_at_top: bool = False

        # Build the visible search controls before the model is populated.
        self.main_layout: QtWidgets.QVBoxLayout = QtWidgets.QVBoxLayout(self)
        self.search_box: QtWidgets.QLineEdit = QtWidgets.QLineEdit(self)
        self.search_box.setPlaceholderText(self.tr("Search"))
        self.search_box.setAttribute(QtCore.Qt.WidgetAttribute.WA_InputMethodEnabled, True)
        self.tree_view: QtWidgets.QTreeView = QtWidgets.QTreeView(self)
        self.tree_view.setHeaderHidden(True)
        self.tree_view.setSelectionMode(QtWidgets.QAbstractItemView.SelectionMode.SingleSelection)

        # Keep a source model and filter proxy so the item payloads survive searches.
        self.source_model: QtGui.QStandardItemModel = QtGui.QStandardItemModel(self)
        self.proxy_model: QtCore.QSortFilterProxyModel = QtCore.QSortFilterProxyModel(self)
        self.proxy_model.setSourceModel(self.source_model)
        self.proxy_model.setFilterCaseSensitivity(QtCore.Qt.CaseSensitivity.CaseInsensitive)
        self.proxy_model.setFilterKeyColumn(0)
        self.proxy_model.setFilterRole(QtCore.Qt.ItemDataRole.UserRole + 2)
        self.proxy_model.setRecursiveFilteringEnabled(True)
        self.tree_view.setModel(self.proxy_model)

        self.button_box: QtWidgets.QDialogButtonBox = QtWidgets.QDialogButtonBox(
            QtWidgets.QDialogButtonBox.StandardButton.Ok | QtWidgets.QDialogButtonBox.StandardButton.Cancel,
            parent=self,
        )
        self.size_grip: PopupResizeGrip = PopupResizeGrip(parent=self)

        self.main_layout.addWidget(self.search_box)
        self.main_layout.addWidget(self.tree_view)
        self.main_layout.addWidget(self.button_box)

        self.search_box.textChanged.connect(self.apply_filter)
        self.tree_view.doubleClicked.connect(self.accept_index)
        self.button_box.accepted.connect(self.accept)
        self.button_box.rejected.connect(self.reject)

        self.fill_tree()
        self.position_size_grip()

    @staticmethod
    def normalize_search_text(text: str) -> str:
        """
        Normalize case and diacritics for selector matching.

        The visible text remains unchanged, so composed characters and input
        methods keep working while an unaccented query can match accented names.

        :param text: Visible device name or user query.
        :return: Case-folded text without combining diacritical marks.
        """
        decomposed_text: str = unicodedata.normalize('NFD', text)
        normalized_text: str = ''.join(
            character for character in decomposed_text if unicodedata.combining(character) == 0
        ).casefold()
        return normalized_text

    def showEvent(self, event: QtGui.QShowEvent) -> None:
        """
        Focus the search field when the selector popup opens.

        :param event: Widget show event.
        :return: None.
        """
        super().showEvent(event)
        self.search_box.setFocus(QtCore.Qt.FocusReason.PopupFocusReason)

    def set_resize_grip_at_top(self, value: bool) -> None:
        """
        Select the vertical edge used by the resize handle.

        :param value: True to place the handle on the top edge.
        :return: None.
        """
        self.resize_grip_at_top = value
        self.size_grip.set_resize_from_top(value=value)
        self.position_size_grip()

    def position_size_grip(self) -> None:
        """
        Place the resize handle on the active right border corner of the popup.

        :return: None.
        """
        x_position: int = max(0, self.width() - self.size_grip.width())

        if self.resize_grip_at_top:
            y_position: int = 0
        else:
            y_position = max(0, self.height() - self.size_grip.height())

        self.size_grip.move(x_position, y_position)
        self.size_grip.raise_()

    def resizeEvent(self, event: QtGui.QResizeEvent) -> None:
        """
        Keep the resize handle attached to the border while the popup changes size.

        :param event: Resize event.
        :return: None.
        """
        super().resizeEvent(event)
        self.position_size_grip()

    def _finish_selection(self, selected_device: ALL_DEV_TYPES | DynamicPlot | EmtEventsGroup | None) -> None:
        """
        Store and emit one valid selection.

        :param selected_device: Selected device or None.
        :return: None.
        """
        self.selected_device = selected_device
        self.has_selection = True
        self.selection_made.emit(selected_device)

    def fill_tree(self) -> None:
        """
        Fill the tree model with one top-level row per device type.

        :return: None.
        """
        self.source_model.clear()

        if self.allow_none:
            # The None row clears an existing object link through the same selector flow.
            none_item: QtGui.QStandardItem = QtGui.QStandardItem(self.tr("None"))
            none_item.setEditable(False)
            none_item.setData(True, QtCore.Qt.ItemDataRole.UserRole + 1)
            none_item.setData(
                self.normalize_search_text(none_item.text()),
                QtCore.Qt.ItemDataRole.UserRole + 2,
            )
            self.source_model.appendRow(none_item)
        else:
            pass

        for device_type, devices in self.devices_by_type.items():
            if len(devices) > 0:
                # Device type rows group leaves but are not assignable values.
                device_type_item: QtGui.QStandardItem = QtGui.QStandardItem(device_type.value)
                icon_path: str | None = DEV_ICONS_DICT.get(device_type, None)
                if icon_path is not None:
                    device_type_item.setIcon(QtGui.QIcon(icon_path))
                else:
                    pass

                device_type_item.setEditable(False)
                device_type_item.setSelectable(False)
                device_type_item.setData(
                    self.normalize_search_text(device_type_item.text()),
                    QtCore.Qt.ItemDataRole.UserRole + 2,
                )

                for device in devices:
                    # Device objects are stored in UserRole while names remain the visible text.
                    device_item: QtGui.QStandardItem = QtGui.QStandardItem(device.name)
                    if icon_path is not None:
                        device_item.setIcon(QtGui.QIcon(icon_path))
                    else:
                        pass

                    device_item.setEditable(False)
                    device_item.setData(device, QtCore.Qt.ItemDataRole.UserRole)
                    device_item.setData(True, QtCore.Qt.ItemDataRole.UserRole + 1)
                    device_item.setData(
                        self.normalize_search_text(device_item.text()),
                        QtCore.Qt.ItemDataRole.UserRole + 2,
                    )
                    device_type_item.appendRow(device_item)

                self.source_model.appendRow(device_type_item)
            else:
                pass

        self.tree_view.expandAll()

    def apply_filter(self, text: str) -> None:
        """
        Apply the search text to the tree proxy model.

        :param text: Text to search.
        :return: None.
        """
        # Qt's proxy handles recursive matching through the device tree.
        normalized_text: str = self.normalize_search_text(text)
        escaped_text: str = QtCore.QRegularExpression.escape(normalized_text)
        expression: QtCore.QRegularExpression = QtCore.QRegularExpression(escaped_text)
        expression.setPatternOptions(QtCore.QRegularExpression.PatternOption.CaseInsensitiveOption)
        self.proxy_model.setFilterRegularExpression(expression)
        self.tree_view.expandAll()

    def accept_index(self, proxy_index: QtCore.QModelIndex) -> None:
        """
        Accept the dialogue when a device leaf is double-clicked.

        :param proxy_index: Index received from the filtered tree view.
        :return: None.
        """
        source_index: QtCore.QModelIndex = self.proxy_model.mapToSource(proxy_index)
        selected_device: ALL_DEV_TYPES | None = self.source_model.data(
            source_index,
            QtCore.Qt.ItemDataRole.UserRole,
        )
        is_selectable_value: bool = self.source_model.data(
            source_index,
            QtCore.Qt.ItemDataRole.UserRole + 1,
        ) is True

        if is_selectable_value:
            self._finish_selection(selected_device=selected_device)
        else:
            pass

    def accept(self) -> None:
        """
        Accept the dialogue if one device is selected.

        :return: None.
        """
        selected_index: QtCore.QModelIndex = self.tree_view.currentIndex()

        if selected_index.isValid():
            source_index: QtCore.QModelIndex = self.proxy_model.mapToSource(selected_index)
            selected_device: ALL_DEV_TYPES | None = self.source_model.data(
                source_index,
                QtCore.Qt.ItemDataRole.UserRole,
            )
            is_selectable_value: bool = self.source_model.data(
                source_index,
                QtCore.Qt.ItemDataRole.UserRole + 1,
            ) is True

            if is_selectable_value:
                self._finish_selection(selected_device=selected_device)
            else:
                pass
        else:
            pass

    def reject(self) -> None:
        """
        Emit cancellation.

        :return: None.
        """
        self.selection_cancelled.emit()

    def get_selected_device(self) -> ALL_DEV_TYPES | DynamicPlot | EmtEventsGroup | None:
        """
        Get the selected device.

        :return: Selected device or None.
        """
        return self.selected_device

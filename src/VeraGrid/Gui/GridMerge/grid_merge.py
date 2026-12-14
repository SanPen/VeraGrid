# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from PySide6 import QtWidgets
from PySide6.QtCore import Qt

from VeraGrid.Gui.GridMerge.build_diff_tree import populate_tree
from VeraGrid.Gui.GridMerge.grid_merge_gui import Ui_Dialog
from VeraGrid.Gui.dialog_lifecycle import exec_dialog_safely
from VeraGrid.Gui.general_dialogues import LogsDialogue
from VeraGridEngine.basic_structures import Logger
from VeraGridEngine.Devices.multi_circuit import MultiCircuit
from VeraGridEngine.enumerations import ActionType


class GridMergeDialogue(QtWidgets.QDialog):
    """
    GridMergeDialogue
    """

    def __init__(self, grid: MultiCircuit, diff: MultiCircuit):
        """

        :param grid:
        """
        QtWidgets.QDialog.__init__(self)
        self.ui = Ui_Dialog()
        self.ui.setupUi(self)
        self.setWindowTitle(self.tr('Grid merges & acquisitions'))

        self.ui.treeWidget.setHeaderLabels(
            ["Grid", "Object type", "action", "idtag", "name", "property", "value", "new value"]
        )

        self.logger = Logger()

        self._base_grid: MultiCircuit = grid

        self.all_elms_base_dict, ok = self._base_grid.get_all_elements_dict(logger=self.logger)

        if not ok:
            dlg = LogsDialogue(self.tr('The base circuit has duplicated idtags and cannot be merged :('),
                               self.logger, parent=self)
            exec_dialog_safely(dialog=dlg)
            return

        self._diff: MultiCircuit = diff

        self.diff_objects_dict, ok2 = self._diff.get_all_elements_dict(logger=self.logger)

        if not ok2:
            dlg = LogsDialogue(self.tr('The diff circuit has duplicated idtags and cannot be merged :('),
                               self.logger, parent=self)
            exec_dialog_safely(dialog=dlg)
            return

        self.build_tree()

        self.added_grid: bool = False
        self.merged_grid: bool = False

        # tree item changes
        self.ui.treeWidget.itemChanged.connect(self.handle_item_changed)

        self.ui.acceptButton.clicked.connect(self.merge_grid)

        self.ui.addButton.clicked.connect(self.add_grid)

    def handle_item_changed(self, item: QtWidgets.QTreeWidgetItem, column: int):
        """

        :param item:
        :param column: THis must be here because this is an event handler
        :return:
        """
        if column != 0:
            return

        if item.parent() is None:
            idtag = item.text(3)
            elm = self.diff_objects_dict.get(idtag)

            if elm is None:
                return

            selected = item.checkState(0) == Qt.CheckState.Checked
            elm.selected_to_merge = selected

            previous_signals_blocked = self.ui.treeWidget.blockSignals(True)
            try:
                for i in range(item.childCount()):
                    child = item.child(i)
                    child.setCheckState(0, item.checkState(0))
                    elm.set_diff_change(property_name=child.text(5), selected=selected)
            finally:
                self.ui.treeWidget.blockSignals(previous_signals_blocked)

            print(f"obj: {elm.name}.selected_to_merge={elm.selected_to_merge}")
            return

        parent_item = item.parent()
        idtag = parent_item.text(3)
        elm = self.diff_objects_dict.get(idtag)

        if elm is None:
            return

        prop_name = item.text(5)
        selected = item.checkState(0) == Qt.CheckState.Checked
        elm.set_diff_change(property_name=prop_name, selected=selected)

        print(f"prop: {elm.name}.{prop_name}.selected_to_merge={selected}")

    @property
    def grid(self) -> MultiCircuit:
        """
        Return the base circuit after merge/add operations.

        :return: Base MultiCircuit instance.
        """
        return self._base_grid

    def set_diff(self, diff: MultiCircuit):
        """

        :param diff:
        :return:
        """
        self._diff = diff

    def build_tree(self):
        """
        Build the display tree
        """

        all_no_action = populate_tree(tree_widget=self.ui.treeWidget,
                                      base=self._base_grid,
                                      diff=self._diff,
                                      all_elms_base_dict=self.all_elms_base_dict)

        # if all_no_action: we cannot merge
        self.ui.acceptButton.setVisible(not all_no_action)

    def merge_grid(self):
        """
        Apply the changes
        :return:
        """

        self._base_grid.merge_circuit(new_grid=self._diff)

        # Done
        self.added_grid: bool = False
        self.merged_grid: bool = True
        self.close()

    def add_grid(self):
        """
        The elements of the grid will be added with new idtags.
        This is useful in the case you want to compose a new grid from grids that are the same.
        :return:
        """
        # A full import contains ordinary objects, not a precomputed diff.
        for element in self._diff.items():
            element.action = ActionType.Add
            element.selected_to_merge = True
        self._base_grid.add_circuit(self._diff)
        self.added_grid: bool = True
        self.merged_grid: bool = False
        self.close()

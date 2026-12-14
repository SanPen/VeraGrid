# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
from __future__ import annotations

from PySide6 import QtGui, QtWidgets

from VeraGrid.Gui.DeviceEditors.TemplateDeviceEditor.template_device_editor import TemplateDeviceEditor
from VeraGrid.Gui.DeviceEditors.TransformerNWEditor.transformer_nw_impedances_editor import (
    Ui_TransformerNWImpedancesWidget,
)
from VeraGridEngine.Devices.Branches.transformerNw import ImpedanceTripletList, TransformerNW
from VeraGridEngine.Devices.multi_circuit import MultiCircuit


class TransformerNWDeviceEditor(TemplateDeviceEditor):
    """Specialized editor for an N-winding transformer."""

    def __init__(self, api_object: TransformerNW, circuit: MultiCircuit) -> None:
        """Build the N-winding transformer editor.

        :param api_object: N-winding transformer edited in place.
        :param circuit: Optional circuit context.
        :return: None.
        """
        TemplateDeviceEditor.__init__(self, api_object=api_object, circuit=circuit)
        self.api_object: TransformerNW = api_object
        self.setWindowTitle(self.tr("Transformer NW editor"))
        self._build_impedance_triplets_tab()

    def _build_impedance_triplets_tab(self) -> None:
        """Build the page that edits the transformer's internal impedances.

        :return: None.
        """
        self.impedance_triplets_tab: QtWidgets.QWidget = QtWidgets.QWidget(self.tab_widget)
        self.impedance_triplets_ui: Ui_TransformerNWImpedancesWidget = Ui_TransformerNWImpedancesWidget()
        self.impedance_triplets_ui.setupUi(self.impedance_triplets_tab)
        self.impedance_triplets_table: QtWidgets.QTableWidget = self.impedance_triplets_ui.impedance_triplets_table
        self.impedance_triplets_table.horizontalHeader().setStretchLastSection(True)
        self.add_impedance_triplet_button: QtWidgets.QPushButton = self.impedance_triplets_ui.add_impedance_triplet_button
        self.remove_impedance_triplet_button: QtWidgets.QPushButton = self.impedance_triplets_ui.remove_impedance_triplet_button
        self.apply_impedance_triplets_button: QtWidgets.QPushButton = self.impedance_triplets_ui.apply_impedance_triplets_button
        self.apply_impedance_triplets_button.setIcon(QtGui.QIcon(":/Icons/icons/accept.png"))
        self.add_impedance_triplet_button.clicked.connect(self.add_impedance_triplet_row)
        self.remove_impedance_triplet_button.clicked.connect(self.remove_impedance_triplet_row)
        self.apply_impedance_triplets_button.clicked.connect(self.apply_impedance_triplets)

        self._load_impedance_triplets()
        tab_index: int = self.tab_widget.addTab(self.impedance_triplets_tab, self.tr("Internal impedances"))
        self.tab_widget.setTabIcon(tab_index, QtGui.QIcon(":/Icons/icons/transformer3w.png"))

    def _load_impedance_triplets(self) -> None:
        """Load the device impedance-triplet list into the editable table.

        :return: None.
        """
        impedance_rows = self.api_object.internal_impedances.to_list()
        self.impedance_triplets_table.setRowCount(len(impedance_rows))

        row_index: int
        for row_index, impedance_row in enumerate(impedance_rows):
            column_index: int
            value: int | float
            for column_index, value in enumerate(impedance_row):
                table_item: QtWidgets.QTableWidgetItem = QtWidgets.QTableWidgetItem(str(value))
                self.impedance_triplets_table.setItem(row_index, column_index, table_item)

    def add_impedance_triplet_row(self) -> None:
        """Append one zero-valued impedance triplet to the editable table.

        :return: None.
        """
        row_index: int = self.impedance_triplets_table.rowCount()
        default_values: list[str] = ["0", "1", "0.0", "0.0"]
        self.impedance_triplets_table.insertRow(row_index)

        column_index: int
        value: str
        for column_index, value in enumerate(default_values):
            table_item: QtWidgets.QTableWidgetItem = QtWidgets.QTableWidgetItem(value)
            self.impedance_triplets_table.setItem(row_index, column_index, table_item)

    def remove_impedance_triplet_row(self) -> None:
        """Remove the selected impedance triplet row.

        :return: None.
        """
        row_index: int = self.impedance_triplets_table.currentRow()
        if row_index >= 0:
            self.impedance_triplets_table.removeRow(row_index)
        else:
            self.show_warning_toast(self.tr("Select an impedance row to remove."))

    def apply_impedance_triplets(self) -> None:
        """Validate table cells and replace the transformer's impedance-triplet list.

        :return: None.
        """
        impedance_rows: list[list[int | float]] = list()
        row_index: int
        for row_index in range(self.impedance_triplets_table.rowCount()):
            i_item: QtWidgets.QTableWidgetItem | None = self.impedance_triplets_table.item(row_index, 0)
            j_item: QtWidgets.QTableWidgetItem | None = self.impedance_triplets_table.item(row_index, 1)
            r_item: QtWidgets.QTableWidgetItem | None = self.impedance_triplets_table.item(row_index, 2)
            x_item: QtWidgets.QTableWidgetItem | None = self.impedance_triplets_table.item(row_index, 3)

            if i_item is not None and j_item is not None and r_item is not None and x_item is not None:
                try:
                    impedance_row: list[int | float] = [
                        int(i_item.text()),
                        int(j_item.text()),
                        float(r_item.text()),
                        float(x_item.text()),
                    ]
                except ValueError:
                    self.show_warning_toast(self.tr("Impedance rows require integer indices and numeric R and X values."))
                    return
                impedance_rows.append(impedance_row)
            else:
                self.show_warning_toast(self.tr("Complete every impedance row before applying it."))
                return

        impedance_triplets: ImpedanceTripletList = ImpedanceTripletList()
        impedance_triplets.parse(data=impedance_rows)
        self.api_object.internal_impedances = impedance_triplets
        self.properties_model.set_time_index(time_index=self._get_current_time_index())
        self.show_info_toast(self.tr("Internal impedances applied."))


TransformerNWDeviceEditorDialog = TransformerNWDeviceEditor

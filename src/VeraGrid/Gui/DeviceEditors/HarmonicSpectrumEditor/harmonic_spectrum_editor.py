# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0

import numpy as np
from PySide6 import QtCore, QtWidgets
from VeraGrid.Gui.DeviceEditors.HarmonicSpectrumEditor.harmonic_spectrum_editor_ui import Ui_HarmonicSpectrumEditorDialog
from VeraGrid.Gui.gui_functions import FloatDelegate
from VeraGridEngine.Devices.harmonic_spectrum import HarmonicSpectrum


class SpectrumNumberItem(QtWidgets.QTableWidgetItem):
    """Reject invalid numeric values even when data bypasses the cell editor."""

    def __init__(self, column: int, value: str) -> None:
        """Create a number cell for one spectrum column.

        :param column: Order, magnitude, or angle column.
        :param value: Initial cell value.
        :return: None.
        """
        QtWidgets.QTableWidgetItem.__init__(self)
        self.spectrum_column: int = column
        self.setData(QtCore.Qt.ItemDataRole.EditRole, value)

    def setData(self, role: int, value: object) -> None:
        """Accept only finite numeric edits within the column's physical bounds.

        :param role: Qt data role.
        :param value: Proposed cell value.
        :return: None.
        """
        if role in (QtCore.Qt.ItemDataRole.EditRole, QtCore.Qt.ItemDataRole.DisplayRole):
            if not isinstance(value, (int, float, str)):
                return
            else:
                pass
            try:
                number: float = float(value)
            except (ValueError, TypeError, OverflowError):
                return
            if not np.isfinite(number) or (self.spectrum_column == 0 and number <= 1.0) or (self.spectrum_column == 1 and number < 0.0):
                return
            else:
                QtWidgets.QTableWidgetItem.setData(self, role, value)
        else:
            QtWidgets.QTableWidgetItem.setData(self, role, value)


class HarmonicSpectrumEditor(QtWidgets.QDialog):
    """Edit spectrum points without changing the device until accepted."""

    def __init__(self, spectrum: HarmonicSpectrum, parent: QtWidgets.QWidget | None = None) -> None:
        """Create the spectrum editor.

        :param spectrum: Spectrum to edit.
        :param parent: Parent window.
        :return: None.
        """
        QtWidgets.QDialog.__init__(self, parent)
        self.ui: Ui_HarmonicSpectrumEditorDialog = Ui_HarmonicSpectrumEditorDialog()
        self.ui.setupUi(self)
        self.spectrum: HarmonicSpectrum = spectrum
        self.setWindowTitle(self.tr('Harmonic spectrum: ') + spectrum.name)
        self.table: QtWidgets.QTableWidget = self.ui.table
        self.table.horizontalHeader().setSectionResizeMode(QtWidgets.QHeaderView.ResizeMode.Stretch)
        self.table.setItemDelegateForColumn(0, FloatDelegate(self.table, min_=1.000000000001, decimals=12))
        self.table.setItemDelegateForColumn(1, FloatDelegate(self.table, min_=0.0, decimals=12))
        self.table.setItemDelegateForColumn(2, FloatDelegate(self.table, decimals=12))
        for record in spectrum.entries.split(';') if spectrum.entries.strip() else list():
            row: int = self.table.rowCount()
            self.table.insertRow(row)
            for column, value in enumerate(record.split(',')[:3]):
                self.table.setItem(row, column, SpectrumNumberItem(column, value.strip()))
            for column in range(len(record.split(',')[:3]), 3):
                self.table.setItem(row, column, SpectrumNumberItem(column, ''))
        self.ui.addButton.clicked.connect(self.add_row)
        self.ui.removeButton.clicked.connect(self.remove_rows)
        self.table.itemChanged.connect(self.update_plot)
        self.ui.acceptButton.clicked.connect(self.accept)
        self.update_plot()

    def add_row(self) -> None:
        """Append a valid point at the next available integer order.

        :return: None.
        """
        row: int = self.table.rowCount()
        existing_orders: set[float] = set()
        for index in range(row):
            item: QtWidgets.QTableWidgetItem | None = self.table.item(index, 0)
            if item is not None and item.text():
                existing_orders.add(float(item.text()))
            else:
                pass
        order: int = 2
        while float(order) in existing_orders:
            order += 1
        self.table.insertRow(row)
        self.table.setItem(row, 0, SpectrumNumberItem(0, str(order)))
        self.table.setItem(row, 1, SpectrumNumberItem(1, '0'))
        self.table.setItem(row, 2, SpectrumNumberItem(2, '0'))

    def remove_rows(self) -> None:
        """Remove selected points and refresh the plot.

        :return: None.
        """
        rows: list[int] = sorted({index.row() for index in self.table.selectedIndexes()}, reverse=True)
        for row in rows:
            self.table.removeRow(row)
        self.update_plot()

    def read_entries(self) -> str:
        """Validate and serialize the table using the device's existing format.

        :return: Serialized spectrum entries.
        """
        records: list[str] = list()
        for row in range(self.table.rowCount()):
            values: list[str] = list()
            for column in range(3):
                item: QtWidgets.QTableWidgetItem | None = self.table.item(row, column)
                values.append(item.text().strip() if item is not None else '')
            records.append(','.join(values))
        entries: str = ';'.join(records)
        candidate: HarmonicSpectrum = HarmonicSpectrum(entries=entries)
        candidate.get_values()
        return entries

    def update_plot(self) -> None:
        """Plot valid points while allowing intermediate edits.

        :return: None.
        """
        self.ui.spectrumPlot.clear()
        self.ui.spectrumPlot.set_legend_visible(False)
        self.ui.spectrumPlot.set_axis_titles(self.tr('Harmonic order'), self.tr('Magnitude (pu)'))
        try:
            candidate: HarmonicSpectrum = HarmonicSpectrum(entries=self.read_entries())
            orders, values = candidate.get_values()
            if orders.size:
                sorted_indices: np.ndarray = np.argsort(orders)
                x_values: np.ndarray = np.repeat(orders[sorted_indices], 3)
                y_values: np.ndarray = np.zeros(3 * orders.size, dtype=float)
                y_values[1::3] = np.abs(values[sorted_indices])
                self.ui.spectrumPlot.add_line_series(self.tr('Spectrum'), x_values, y_values)
            else:
                pass
        except ValueError:
            pass
        self.ui.spectrumPlot.redraw()

    def done(self, result: int) -> None:
        """Release native plotting resources when the editor closes.

        :param result: Qt dialog result.
        :return: None.
        """
        self.ui.spectrumPlot.dispose()
        QtWidgets.QDialog.done(self, result)

    def accept(self) -> None:
        """Apply valid changes and keep the dialog open on invalid input.

        :return: None.
        """
        try:
            entries: str = self.read_entries()
        except ValueError as error:
            QtWidgets.QMessageBox.warning(self, self.tr('Invalid spectrum'), str(error))
        else:
            self.spectrum.entries = entries
            QtWidgets.QDialog.accept(self)

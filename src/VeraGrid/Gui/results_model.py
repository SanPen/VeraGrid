# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
import io
from enum import Enum
from typing import Any

import numpy as np
import pandas as pd
from PySide6 import QtCore, QtGui, QtWidgets

from VeraGrid.Gui.wrappable_table_model import WrappableTableModel
from VeraGrid.Gui.Visualization.visualization import NativeColorMap, get_results_color_map
from VeraGridEngine.Simulations.results_table import ResultsTable
from VeraGridEngine.Utils.Filtering.results_table_filtering import FilterResultsTable


def is_missing_result_value(value: object) -> bool:
    """
    Check whether a scalar result value should be displayed as an empty cell.

    :param value: Results-table scalar value.
    :return: ``True`` for ``None`` or a real/complex NaN value.
    """
    if value is None:
        return True
    else:
        pass

    if isinstance(value, (float, np.floating)):
        return bool(np.isnan(value))
    else:
        pass

    if isinstance(value, (complex, np.complexfloating)):
        return bool(np.isnan(value.real) or np.isnan(value.imag))
    else:
        return False


def fast_data_to_numpy_text(data: np.ndarray) -> str:
    """
    Convert numpy array to text (as to copy/paste in a python console)
    :param data: numpy array
    :return: numpy declarative string
    """
    if len(data.shape) == 1:
        txt = '[' + ', '.join(['{0:.6f}'.format(x) for x in data]) + ']'

    elif len(data.shape) == 2:

        if data.shape[1] > 1:
            # header first
            txt = '['

            # data
            for t in range(data.shape[0]):
                txt += '[' + ', '.join(['{0:.6f}'.format(x) for x in data[t, :]]) + '],\n'

            txt += ']'
        else:
            txt = '[' + ', '.join(['{0:.6f}'.format(x) for x in data[:, 0]]) + ']'
    else:
        txt = '[]'

    return txt


class ResultsModel(WrappableTableModel):
    """
    Class to populate a Qt table view with data from the results
    """
    def __init__(self, table: ResultsTable, parent: QtWidgets.QTableView | None = None):
        """

        :param table:
        """
        WrappableTableModel.__init__(self, parent)

        self.table = table

        self.units = table.units

        self.max_to_min = np.ones(self.table.c, dtype=bool)
        self.colour_map: NativeColorMap | None = None
        self.colour_palette: str | None = None
        self.colour_min: float = 0.0
        self.colour_max: float = 0.0

    def set_colouring(self, palette: str | None) -> None:
        """Set the palette and normalize finite numeric values across the table.

        :param palette: Palette name, or None to disable colouring.
        :return: None.
        """
        self.colour_palette = palette
        self.colour_map = get_results_color_map(palette) if palette is not None else None
        values: np.ndarray = self.table.data_c
        if self.colour_map is not None and np.issubdtype(values.dtype, np.number):
            magnitudes: np.ndarray = np.abs(values) if np.iscomplexobj(values) else values
            finite: np.ndarray = magnitudes[np.isfinite(magnitudes)]
            if finite.size:
                self.colour_min = float(np.min(finite))
                self.colour_max = float(np.max(finite))
            else:
                self.colour_map = None
        else:
            self.colour_map = None
        if self.table.r > 0 and self.table.c > 0:
            self.dataChanged.emit(self.index(0, 0), self.index(self.table.r - 1, self.table.c - 1),
                                  [QtCore.Qt.ItemDataRole.BackgroundRole, QtCore.Qt.ItemDataRole.ForegroundRole])
        else:
            pass

    def flags(self, index: QtCore.QModelIndex) -> QtCore.Qt.ItemFlag:
        """

        :param index:
        :return:
        """
        if self.table.editable and index.column() > self.table.editable_min_idx:
            return QtCore.Qt.ItemFlag.ItemIsEditable | QtCore.Qt.ItemFlag.ItemIsEnabled | QtCore.Qt.ItemFlag.ItemIsSelectable
        else:
            return QtCore.Qt.ItemFlag.ItemIsEnabled | QtCore.Qt.ItemFlag.ItemIsSelectable

    def update(self) -> None:
        """
        update table
        """
        self.layoutAboutToBeChanged.emit()
        self.set_colouring(self.colour_palette)
        self.layoutChanged.emit()

    def rowCount(self, parent: QtCore.QModelIndex = QtCore.QModelIndex()) -> int:
        """

        :param parent:
        :return:
        """
        return self.table.r

    def columnCount(self, parent: QtCore.QModelIndex = QtCore.QModelIndex()) -> int:
        """

        :param parent:
        :return:
        """
        return self.table.c

    def data(self, index: QtCore.QModelIndex, role=QtCore.Qt.ItemDataRole.DisplayRole):
        """

        :param index:
        :param role:
        :return:
        """
        if index.isValid():

            val = self.table.data_c[index.row(), index.column()]

            if role == QtCore.Qt.ItemDataRole.DisplayRole:

                # Filtered-out values are stored as NaN and rendered as empty
                # cells so only values satisfying the expression remain visible.
                if is_missing_result_value(value=val):
                    return ""
                else:
                    pass

                if isinstance(val, str):
                    return val
                elif isinstance(val, Enum):
                    return str(val)
                elif isinstance(val, complex):
                    if val.real != 0 or val.imag != 0:
                        return val.__format__(self.table.format_string)
                    else:
                        return '0'
                else:
                    if val != 0:
                        return val.__format__(self.table.format_string)
                    else:
                        return '0'

            elif role in (QtCore.Qt.ItemDataRole.BackgroundRole, QtCore.Qt.ItemDataRole.ForegroundRole):
                if self.colour_map is not None and np.isfinite(val):
                    value: float = float(abs(val) if np.iscomplexobj(val) else val)
                    span: float = self.colour_max - self.colour_min
                    position: float = (value - self.colour_min) / span if span > 0 else 0.5
                    rgba = self.colour_map(position)
                    color: QtGui.QColor = QtGui.QColor.fromRgbF(*rgba)
                    if role == QtCore.Qt.ItemDataRole.BackgroundRole:
                        return color
                    else:
                        return QtGui.QColor('black' if color.lightnessF() > 0.5 else 'white')
                else:
                    return None

        return None

    def headerData(self,
                   section: int,
                   orientation: QtCore.Qt.Orientation,
                   role=QtCore.Qt.ItemDataRole.DisplayRole):
        """
        Get the header value
        :param section: header index
        :param orientation: Orientation {QtCore.Qt.Horizontal, QtCore.Qt.Vertical}
        :param role:
        :return:
        """
        if self._hide_headers_mode is True:
            return None

        if role == QtCore.Qt.ItemDataRole.DisplayRole:
            if orientation == QtCore.Qt.Orientation.Horizontal:
                if len(self.table.cols_c) > section:
                    val = self.table.cols_c[section]
                else:
                    return ""

            elif orientation == QtCore.Qt.Orientation.Vertical:
                if self.table.index_c is None:
                    return str(section)
                else:
                    val = f"{section}: {self.table.index_c[section]}"
            else:
                return ""

            if isinstance(val, pd.Timestamp):
                return val.strftime('%Y/%m/%d  %H:%M:%S')
            else:
                # Imported labels can be arrays; Qt header sizing and painting require text.
                return str(val)
        return None

    def slice_cols(self, col_idx) -> "ResultsModel":
        """
        Make column slicing
        :param col_idx: indices of the columns
        :return: Nothing
        """
        return ResultsModel(self.table.slice_cols(col_idx))

    def search_in_columns(self, txt):
        """
        Search stuff
        :param txt:
        :return:
        """
        print('Searching', txt)
        mdl = self.table.search_in_columns(txt)

        if mdl is not None:
            return ResultsModel(mdl)
        else:
            return None

    def transpose(self):
        """
        Transpose the results in-place
        """
        self.table.transpose()

    def search(self, txt: str):
        """
        Search stuff
        :param txt:
        :return:
        """
        filter_ = FilterResultsTable(self.table)
        filter_.parse(expression=txt)
        mdl = filter_.apply()

        if mdl is not None:
            return ResultsModel(mdl)
        else:
            return None

    def sort_column(self, c: int):
        """
        Sort column, initially max to min, but fliping the side each time
        :param c:
        :return:
        """

        self.table.sort_column(c=c, max_to_min=self.max_to_min[c])
        self.max_to_min[c] = not self.max_to_min[c]

    def copy_to_column(self, row, col):
        """
        Copies one value to all the column
        @param row: Row of the value
        @param col: Column of the value
        @return: Nothing
        """
        self.table.copy_to_column(row, col)

    def is_complex(self):
        return self.table.is_complex()

    def get_data(self):
        """
        Returns: index, columns, data
        """
        return self.table.get_data()

    def convert_to_cdf(self):
        """
        Convert the data in-place to CDF based
        :return:
        """

        # calculate the proportional values of samples
        self.table.convert_to_cdf()

    def convert_to_abs(self):
        """
        Convert the data to abs
        :return:
        """
        self.table.convert_to_abs()

    def to_df(self):
        """
        get DataFrame
        """
        return self.table.to_df()

    def save_to_excel(self, file_name):
        """
        save data to excel
        :param file_name:
        """
        self.to_df().to_excel(file_name)

    def save_to_csv(self, file_name):
        """
        Save data to csv
        :param file_name:
        """
        self.to_df().to_csv(file_name)

    def get_data_frame(self):
        """
        Save data to csv
        """
        return self.table.get_data_frame()

    def copy_to_clipboard(self):
        """
        Copy profiles to clipboard
        """
        n = len(self.table.cols_c)

        if n > 0:

            df = self.get_data_frame()
            s = io.StringIO()
            df.to_csv(s, sep='\t')
            txt = s.getvalue()

            # copy to clipboard
            cb = QtWidgets.QApplication.clipboard()
            cb.clear()
            cb.setText(txt)

        else:
            # there are no elements
            pass

    def copy_numpy_to_clipboard(self):
        """
        Copy profiles to clipboard
        """
        n = len(self.table.cols_c)

        if n > 0:

            index, columns, data = self.get_data()

            txt = fast_data_to_numpy_text(data)

            # copy to clipboard
            cb = QtWidgets.QApplication.clipboard()
            cb.clear()
            cb.setText(txt)

        else:
            # there are no elements
            pass

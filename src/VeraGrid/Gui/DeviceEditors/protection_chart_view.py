# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Protection plots that follow the application palette."""

from PySide6 import QtCore, QtGui, QtWidgets
from PySide6.QtCharts import QChart, QChartView


class ProtectionChartView(QChartView):
    """Keep chart backgrounds, labels and grids in the current application theme."""

    def __init__(self, chart: QChart, parent: QtWidgets.QWidget | None = None) -> None:
        """Attach the chart and apply the current palette.

        :param chart: Protection chart to display.
        :param parent: Owning widget.
        :return: None.
        """
        QChartView.__init__(self, chart, parent)
        self.apply_theme()

    def changeEvent(self, event: QtCore.QEvent) -> None:
        """Refresh an open chart when the application changes theme.

        :param event: Qt palette or style event.
        :return: None.
        """
        QChartView.changeEvent(self, event)
        if event.type() in (QtCore.QEvent.Type.PaletteChange,
                            QtCore.QEvent.Type.ApplicationPaletteChange,
                            QtCore.QEvent.Type.StyleChange):
            self.apply_theme()
        else:
            pass

    def apply_theme(self) -> None:
        """Apply palette colours without resetting curve styles or visibility.

        :return: None.
        """
        palette: QtGui.QPalette = self.palette()
        background: QtGui.QColor = palette.color(QtGui.QPalette.ColorRole.Window)
        plot_background: QtGui.QColor = palette.color(QtGui.QPalette.ColorRole.Base)
        foreground: QtGui.QColor = palette.color(QtGui.QPalette.ColorRole.Text)
        grid: QtGui.QColor = QtGui.QColor(foreground)
        grid.setAlpha(55)
        chart: QChart = self.chart()
        self.setBackgroundBrush(QtGui.QBrush(background))
        chart.setBackgroundBrush(QtGui.QBrush(background))
        chart.setPlotAreaBackgroundVisible(True)
        chart.setPlotAreaBackgroundBrush(QtGui.QBrush(plot_background))
        chart.setTitleBrush(QtGui.QBrush(foreground))
        chart.legend().setLabelColor(foreground)
        for axis in chart.axes():
            axis.setLabelsBrush(QtGui.QBrush(foreground))
            axis.setTitleBrush(QtGui.QBrush(foreground))
            axis.setLinePenColor(foreground)
            axis.setGridLinePen(QtGui.QPen(grid))
            axis.setMinorGridLinePen(QtGui.QPen(grid))
        chart.update()

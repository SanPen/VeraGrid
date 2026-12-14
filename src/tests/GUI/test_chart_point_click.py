# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from typing import List

import numpy as np
from PySide6 import QtCore, QtWidgets
from PySide6.QtTest import QTest

from VeraGrid.Gui.PlotDialogue.qt_chart_widget import GraphsWidget


class ClickCollector:
    """
    Record the (series, point) pairs emitted by GraphsWidget.point_clicked.
    """
    __slots__ = ("received", "__weakref__")

    def __init__(self) -> None:
        self.received: List[tuple[int, int]] = list()

    def on_click(self, series_index: int, point_index: int) -> None:
        """
        :param series_index: clicked series
        :param point_index: clicked point
        """
        self.received.append((series_index, point_index))


def make_chart() -> GraphsWidget:
    """
    Build a laid-out chart with two scatter series so points can be mapped to pixels.

    :return: shown GraphsWidget
    """
    chart: GraphsWidget = GraphsWidget()
    chart.resize(400, 300)
    chart.add_scatter_series(name="A",
                             x_values=np.array([1.0, 2.0, 3.0]),
                             y_values=np.array([1.0, 3.0, 2.0]),
                             color="#ff0000")
    chart.add_scatter_series(name="B",
                             x_values=np.array([1.5, 2.5]),
                             y_values=np.array([2.5, 1.5]),
                             color="#0000ff")
    chart.show()
    QtWidgets.QApplication.processEvents()
    return chart


def test_scatter_point_hit_test(qt_app: QtWidgets.QApplication) -> None:
    """
    get_scatter_point_at returns the (series, point) under the pointer and None elsewhere.

    :param qt_app: shared Qt application
    """
    chart: GraphsWidget = make_chart()
    plot_rect: QtCore.QRectF = chart._get_plot_rect()

    # the second point of series B
    position: QtCore.QPointF = chart._map_xy_point(x_value=2.5, y_value=1.5, plot_rect=plot_rect)
    assert chart.get_scatter_point_at(position=position) == (1, 1)

    # the third point of series A
    position = chart._map_xy_point(x_value=3.0, y_value=2.0, plot_rect=plot_rect)
    assert chart.get_scatter_point_at(position=position) == (0, 2)

    # far from any point
    position = chart._map_xy_point(x_value=1.0, y_value=3.0, plot_rect=plot_rect)
    assert chart.get_scatter_point_at(position=position) is None

    chart.dispose()


def test_click_on_scatter_point_emits_signal(qt_app: QtWidgets.QApplication) -> None:
    """
    A plain left click on a scatter point emits point_clicked with its (series, point) indices.

    :param qt_app: shared Qt application
    """
    chart: GraphsWidget = make_chart()
    collector: ClickCollector = ClickCollector()
    chart.point_clicked.connect(collector.on_click)

    plot_rect: QtCore.QRectF = chart._get_plot_rect()
    position: QtCore.QPointF = chart._map_xy_point(x_value=2.0, y_value=3.0, plot_rect=plot_rect)
    QTest.mouseClick(chart, QtCore.Qt.MouseButton.LeftButton, QtCore.Qt.KeyboardModifier.NoModifier,
                     position.toPoint())

    assert collector.received == [(0, 1)]
    chart.dispose()

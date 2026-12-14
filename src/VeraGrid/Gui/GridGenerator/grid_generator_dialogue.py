# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0

import sys
import numpy as np
from numpy.random import default_rng
import networkx as nx
from PySide6 import QtWidgets

from VeraGrid.Gui.GridGenerator.grid_generator_gui import Ui_MainWindow
from VeraGrid.Gui.dialog_lifecycle import exec_dialog_safely
import VeraGridEngine.Devices as dev
from VeraGridEngine.Devices.multi_circuit import MultiCircuit
from VeraGridEngine.Utils.ThirdParty.SyntheticNetworks.rpgm_algo import RpgAlgorithm


class GridGeneratorGUI(QtWidgets.QDialog):

    def __init__(self, parent=None, ):
        """

        :param parent:
        """
        QtWidgets.QDialog.__init__(self, parent)
        self.ui = Ui_MainWindow()
        self.ui.setupUi(self)
        self.setWindowTitle(self.tr("Grid Generator"))

        self.g = RpgAlgorithm()
        self.circuit = MultiCircuit()
        self.applied = False

        self.ui.applyButton.clicked.connect(self.apply)
        self.ui.previewButton.clicked.connect(self.preview)

    def done(self, result: int) -> None:
        """
        Release plot resources before the modal dialog closes.

        :param result: Qt dialog result code.
        :return: None.
        """
        self.ui.plotwidget.dispose()
        QtWidgets.QDialog.done(self, result)

    def msg(self, text: str, title: str | None = None) -> None:
        """
        Message box
        :param text: Text to display
        :param title: Name of the window
        """
        if title is None:
            message_title: str = self.tr("Warning")
        else:
            message_title = title

        msg = QtWidgets.QMessageBox()
        msg.setIcon(QtWidgets.QMessageBox.Icon.Information)
        msg.setText(text)
        # msg.setInformativeText("This is additional information")
        msg.setWindowTitle(message_title)
        # msg.setDetailedText("The details are as follows:")
        msg.setStandardButtons(QtWidgets.QMessageBox.StandardButton.Ok)
        retval = exec_dialog_safely(dialog=msg)

    def fill_graph(self):
        """
        # set desired parameters and perform algorithm
        :return:
        """
        self.g = RpgAlgorithm()

        n = self.ui.nodes_spinBox.value()
        n0 = 10
        r = self.ui.ratio_SpinBox.value()
        if n0 >= n:
            n0 = n - 1

        self.g.set_params(n=n, n0=n0, r=r)
        self.g.initialise()
        self.g.grow()

    def preview(self):
        """

        :return:
        """
        self.fill_graph()
        G = nx.Graph(self.g.edges)
        pos = {i: (self.g.lat[i], self.g.lon[i]) for i in range(self.g.added_nodes)}

        series_data: list[tuple[np.ndarray, np.ndarray, str | None]] = list()
        for edge_from, edge_to in G.edges:
            x_values: np.ndarray = np.asarray([pos[edge_from][0], pos[edge_to][0]], dtype=float)
            y_values: np.ndarray = np.asarray([pos[edge_from][1], pos[edge_to][1]], dtype=float)
            series_data.append((x_values, y_values, "#8b9dad"))

        node_indices: np.ndarray = np.asarray(list(G.nodes), dtype=int)
        node_x: np.ndarray = np.asarray([pos[node][0] for node in node_indices], dtype=float)
        node_y: np.ndarray = np.asarray([pos[node][1] for node in node_indices], dtype=float)
        series_data.append((node_x, node_y, "#8ac6e8"))
        updated: bool = self.ui.plotwidget.replace_xy_series_data(series_data=series_data)
        if not updated:
            self.ui.plotwidget.clear()
            edge_index: int
            for edge_index in range(len(G.edges)):
                edge_data: tuple[np.ndarray, np.ndarray, str | None] = series_data[edge_index]
                self.ui.plotwidget.add_line_series(name="",
                                                   x_values=edge_data[0],
                                                   y_values=edge_data[1],
                                                   color=edge_data[2])
            self.ui.plotwidget.add_scatter_series(name=self.tr("Buses"),
                                                  x_values=node_x,
                                                  y_values=node_y,
                                                  color="#8ac6e8")
        else:
            pass
        self.ui.plotwidget.setTitle(self.tr("Generated grid"))
        self.ui.plotwidget.set_axis_titles(self.tr("Latitude"), self.tr("Longitude"))
        self.ui.plotwidget.redraw()

    def apply(self):
        """
        Create graph, then the circuit and close
        :return: Nothing
        """
        self.fill_graph()

        self.circuit = MultiCircuit()

        explosion_factor = 10000.0

        # number of nodes
        n = self.g.added_nodes

        # assign the load and generation buses
        genbus = self.ui.generation_nodes_SpinBox.value()
        loadbus = self.ui.load_nodes_SpinBox.value()

        if (genbus + loadbus) > 100:
            s = genbus + loadbus
            genbus /= s
            loadbus /= s

        gen_buses_num = int(np.floor(n * genbus / 100))
        load_buses_num = int(np.floor(n * loadbus / 100))

        rng = default_rng()
        numbers = rng.choice(n, size=gen_buses_num + load_buses_num, replace=False)

        gen_buses = numbers[:gen_buses_num]
        load_buses = numbers[gen_buses_num:]

        pmax = self.ui.power_SpinBox.value()

        # generate buses
        bus_dict = dict()
        for i in range(n):
            bus = dev.Bus(name='Bus ' + str(i + 1),
                          xpos=self.g.lat[i] * explosion_factor,
                          ypos=-self.g.lon[i] * explosion_factor)

            bus_dict[i] = bus

            self.circuit.add_bus(bus)

        # generate loads
        factor = np.random.random(load_buses_num)
        factor /= factor.sum()
        pf = self.ui.power_factor_SpinBox.value()
        for k, i in enumerate(load_buses):
            bus = bus_dict[i]
            p = pmax * factor[k]
            q = p * pf
            load = dev.Load(name='Load@bus' + str(i + 1), P=p, Q=q)
            self.circuit.add_load(bus, load)

        # generate generators
        factor = np.random.random(gen_buses_num)
        factor /= factor.sum()
        for k, i in enumerate(gen_buses):
            bus = bus_dict[i]
            gen = dev.Generator(name='Generator@bus' + str(i + 1),
                                P=pmax * factor[k])
            self.circuit.add_generator(bus, gen)

        # generate lines
        r = self.ui.r_SpinBox.value()
        x = self.ui.x_SpinBox.value()
        b = self.ui.b_SpinBox.value()

        for f, t in self.g.edges:
            dx = (self.g.lat[f] - self.g.lat[t]) * explosion_factor
            dy = (self.g.lon[f] - self.g.lon[t]) * explosion_factor
            m = np.sqrt(dx * dx + dy * dy) / 10.0  # divided by 10 to have more meaningful values

            b1 = bus_dict[f]
            b2 = bus_dict[t]
            lne = dev.Line(bus_from=b1,
                           bus_to=b2,
                           name='Line ' + str(f) + '-' + str(t),
                           r=r * m,
                           x=x * m,
                           b=b * m,
                           length=m)
            self.circuit.add_line(lne)

        # quit
        self.applied = True
        self.close()


if __name__ == "__main__":
    app = QtWidgets.QApplication(sys.argv)
    window = GridGeneratorGUI()
    window.resize(int(1.61 * 700.0), 600)  # golden ratio
    window.show()
    sys.exit(app.exec())

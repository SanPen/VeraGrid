# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

import os
from typing import TYPE_CHECKING

import numpy as np
from PySide6 import QtCore, QtGui, QtWidgets

import VeraGrid.Gui.gui_functions as gf
from VeraGrid.Gui.CompiledArraysWindow.compiled_arrays_window import Ui_CompiledArraysWindow
from VeraGrid.Gui.Icons import icons_rc
from VeraGrid.Gui.CompiledArraysWindow.compiled_arrays_model import CompiledArraysModule
from VeraGrid.Gui.pandas_model import PandasModel
from VeraGrid.Gui.PlotDialogue.plot_dialogue import PlotDialogue
from VeraGridEngine.enumerations import BranchImpedanceMode

if TYPE_CHECKING:
    from VeraGrid.Gui.Main.VeraGridMain import VeraGridMainGUI


class CompiledArraysWindow(QtWidgets.QDialog):
    """Dedicated window for compiling, inspecting, plotting, and exporting arrays."""

    def __init__(self, main_gui: VeraGridMainGUI) -> None:
        """Build the compiled arrays window for one main GUI.

        :param main_gui: Owning main GUI that provides circuit and simulation settings.
        :return: None.
        """
        QtWidgets.QDialog.__init__(self, parent=main_gui)
        self.main_gui: VeraGridMainGUI = main_gui
        self.ui: Ui_CompiledArraysWindow = Ui_CompiledArraysWindow()
        self.ui.setupUi(self)
        self.compiled_arrays: CompiledArraysModule | None = None
        self.ui.arrayModeComboBox.setModel(gf.ComboModel(text_items=[('real', 'real'), ('imag', 'imag'),
                                                                      ('abs', 'abs'), ('complex', 'complex')]))
        self.ui.simulationDataStructuresTreeView.setModel(
            gf.get_tree_model(d=CompiledArraysModule.available_structures, top='Arrays'))
        self.ui.compute_simulation_data_pushButton.clicked.connect(self.update_islands_to_display)
        self.ui.exportSimulationDataButton.clicked.connect(self.export_simulation_data)
        self.ui.plotArraysButton.clicked.connect(self.plot_simulation_objects_data)
        self.ui.copyArraysButton.clicked.connect(self.copy_simulation_objects_data)
        self.ui.copyArraysToNumpyButton.clicked.connect(self.copy_simulation_objects_data_to_numpy)
        self.ui.simulationDataStructuresTreeView.clicked.connect(self.view_simulation_objects_data)
        self.ui.compiled_arrays_step_slider.valueChanged.connect(self.update_compiled_arrays_time_slider_texts)
        self.setup_time_slider()

    def setup_time_slider(self) -> None:
        """Synchronize the window time slider with the active circuit.

        :return: None.
        """
        if self.main_gui.circuit.has_time_series:
            self.ui.compiled_arrays_step_slider.setRange(-1, self.main_gui.circuit.get_time_number() - 1)
        else:
            self.ui.compiled_arrays_step_slider.setRange(-1, -1)
        self.ui.compiled_arrays_step_slider.setValue(-1)
        self.update_compiled_arrays_time_slider_texts()

    def invalidate_circuit(self) -> None:
        """Discard arrays and selections belonging to the previous circuit.

        :return: None.
        """
        self.compiled_arrays = None
        self.ui.simulationDataStructureTableView.setModel(None)
        self.ui.simulation_data_island_comboBox.clear()
        self.ui.simulationDataStructuresTreeView.clearSelection()
        self.setup_time_slider()

    def recompile_circuits_for_display(self, clear_table: bool = True) -> None:
        """Compile the current circuit using the MainWindow simulation options.

        :param clear_table: Whether the table must be cleared before the next selection.
        :return: None.
        """
        pf_options = self.main_gui.get_selected_power_flow_options()
        tolerance_mode: BranchImpedanceMode = (
            BranchImpedanceMode.Upper
            if self.main_gui.settings_window.get_apply_impedance_tolerances()
            else BranchImpedanceMode.Specified
        )
        time_index: int = self.ui.compiled_arrays_step_slider.value()
        self.compiled_arrays = CompiledArraysModule(
            grid=self.main_gui.circuit, t_idx=time_index if time_index > -1 else None,
            scn_idx=self.main_gui.database_tab.get_time_series_scn_idx(), engine=self.main_gui.get_preferred_engine(),
            branch_tolerance_mode=tolerance_mode,
            use_stored_guess=pf_options.use_stored_guess,
            control_taps_phase=pf_options.control_taps_phase,
            control_taps_modules=pf_options.control_taps_modules,
            control_remote_voltage=pf_options.control_remote_voltage,
        )
        if clear_table:
            self.ui.simulationDataStructureTableView.setModel(None)
        else:
            pass

    def update_islands_to_display(self) -> None:
        """Compile the circuit and populate the available electrical islands.

        :return: None.
        """
        self.recompile_circuits_for_display()
        self.ui.simulation_data_island_comboBox.clear()
        if self.compiled_arrays is not None:
            labels: list[str] = [f'Island {index}' for index, _ in enumerate(self.compiled_arrays.islands)]
            self.ui.simulation_data_island_comboBox.addItems(labels)
        else:
            pass

    def update_compiled_arrays_time_slider_texts(self) -> None:
        """Update the selected time label and refresh a previously compiled view.

        :return: None.
        """
        time_index: int = self.ui.compiled_arrays_step_slider.value()
        if time_index > -1:
            self.ui.compiled_arrays_step_label.setText(f'[{time_index}] {self.main_gui.circuit.time_profile[time_index]}')
        else:
            self.ui.compiled_arrays_step_label.setText(f'Snapshot [{self.main_gui.circuit.get_snapshot_time_str()}]')
        if self.compiled_arrays is not None:
            selected_indices: list[QtCore.QModelIndex] = self.ui.simulationDataStructuresTreeView.selectedIndexes()
            self.recompile_circuits_for_display(clear_table=False)
            if len(selected_indices) > 0:
                self.view_simulation_objects_data(index=selected_indices[0])
            else:
                pass
        else:
            pass

    def view_simulation_objects_data(self, index: QtCore.QModelIndex) -> None:
        """Display the selected compiled structure.

        :param index: Selected tree index.
        :return: None.
        """
        if self.compiled_arrays is None:
            self.main_gui.show_warning_toast('Calculate islands first!')
            return
        tree_model = self.ui.simulationDataStructuresTreeView.model()
        if not isinstance(tree_model, QtGui.QStandardItemModel):
            return
        else:
            pass
        item = tree_model.itemFromIndex(index)
        path: list[str] = gf.get_tree_item_path(item)
        island_index: int = self.ui.simulation_data_island_comboBox.currentIndex()
        if len(path) == 2 and island_index > -1 and self.main_gui.circuit.valid_for_simulation():
            self.ui.simulationDataStructureTableView.setModel(PandasModel(self.compiled_arrays.get_structure(island_index, path[1])))
        else:
            self.ui.simulationDataStructureTableView.setModel(None)

    def copy_simulation_objects_data(self) -> None:
        """Copy the displayed structure using the selected display mode.

        :return: None.
        """
        model = self.ui.simulationDataStructureTableView.model()
        if isinstance(model, PandasModel):
            model.copy_to_clipboard(mode=self.ui.arrayModeComboBox.currentData())
            self.main_gui.show_info_toast('Copied!')
        else:
            self.main_gui.show_warning_toast('Select an array first.')

    def copy_simulation_objects_data_to_numpy(self) -> None:
        """Copy the displayed structure in NumPy format.

        :return: None.
        """
        model = self.ui.simulationDataStructureTableView.model()
        if isinstance(model, PandasModel):
            model.copy_to_clipboard(mode='numpy')
            self.main_gui.show_info_toast('Copied!')
        else:
            self.main_gui.show_warning_toast('Select an array first.')

    def plot_simulation_objects_data(self) -> None:
        """Plot the selected compiled array with the existing native chart dialog.

        :return: None.
        """
        model = self.ui.simulationDataStructureTableView.model()
        if isinstance(model, PandasModel):
            data: np.ndarray = np.asarray(model.data_c)
            dialog: PlotDialogue = PlotDialogue(title=self.tr('Array plot'), parent=self)
            values: np.ndarray = np.asarray(np.real(data) if model.is_complex() else data, dtype=float).reshape(-1)
            dialog.chart.add_scatter_series(name=self.tr('Array values'), x_values=np.arange(len(values)), y_values=values, color='#2563eb')
            self.main_gui.register_open_plot_dialog(dialog)
            dialog.show()
        else:
            self.main_gui.show_warning_toast('Select an array first.')

    def export_simulation_data(self) -> None:
        """Export the current compiled arrays to an Excel workbook.

        :return: None.
        """
        if self.compiled_arrays is None:
            self.recompile_circuits_for_display()
        filename, _ = QtWidgets.QFileDialog.getSaveFileName(self, self.tr('Save file'), '', self.tr('Excel file (*.xlsx)'))
        if filename != '' and self.compiled_arrays is not None:
            export_name: str = filename if filename.endswith('.xlsx') else filename + '.xlsx'
            self.compiled_arrays.export_to_excel(file_name=export_name)
            self.main_gui.show_info_toast(self.tr('Done!'))
        else:
            pass

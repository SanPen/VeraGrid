# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from typing import TYPE_CHECKING
from enum import Enum

from PySide6.QtCore import QSignalBlocker
from PySide6.QtWidgets import QCheckBox, QDialog, QGroupBox, QVBoxLayout

from VeraGrid.Gui.Diagrams.MapSettings.map_settings import Ui_MapSettingsWindow
from VeraGrid.Gui.Diagrams.MapWidget.Tiles.TileProviders.openfreemap import OpenFreeMapTiles
from VeraGrid.Gui.Diagrams.MapWidget.Tiles.tiles import Tiles
from VeraGrid.Gui.Diagrams.MapWidget.Tiles.vector_tile_renderer import MapLayer, MapStyle

if TYPE_CHECKING:
    from VeraGrid.Gui.Diagrams.MapWidget.grid_map_widget import GridMapWidget


class MapSizePreset(Enum):
    """Graphic sizes and representative zoom levels for map scales."""

    Country = (6, 2.0, 8.0, 1.0, 3.0, 1.5)
    Region = (10, 1.0, 2.0, 0.1, 0.2, 0.15)
    Municipality = (14, 0.1, 0.2, 0.01, 0.02, 0.015)
    Street = (18, 0.01, 0.02, 0.001, 0.002, 0.0015)


class MapSettingsWindow(QDialog):
    """Settings window owned by one map diagram."""

    def __init__(self, editor: "GridMapWidget") -> None:
        """Create controls bound to one map editor.

        :param editor: Map editor that receives every setting change.
        :return: None.
        """
        QDialog.__init__(self, parent=editor)
        self.editor: GridMapWidget = editor
        self.ui: Ui_MapSettingsWindow = Ui_MapSettingsWindow()
        self.ui.setupUi(self)
        self.layers_group: QGroupBox = QGroupBox(self.tr('Map layers'), self)
        layers_layout: QVBoxLayout = QVBoxLayout(self.layers_group)
        self.layer_checkboxes: list[tuple[MapLayer, QCheckBox]] = list()
        for layer, title in ((MapLayer.Land, self.tr('Land cover')),
                             (MapLayer.Water, self.tr('Water')),
                             (MapLayer.Buildings, self.tr('Buildings')),
                             (MapLayer.Roads, self.tr('Roads')),
                             (MapLayer.Borders, self.tr('Borders')),
                             (MapLayer.Labels, self.tr('Labels')),
                             (MapLayer.Maritime, self.tr('Maritime routes and borders')),
                             (MapLayer.Railways, self.tr('Railways')),
                             (MapLayer.PowerLines, self.tr('Power lines and towers')),
                             (MapLayer.PowerSites, self.tr('Substations and power plants')),
                             (MapLayer.Petroleum, self.tr('Oil and gas infrastructure')),
                             (MapLayer.Telecoms, self.tr('Telecommunications infrastructure')),
                             (MapLayer.WaterInfrastructure, self.tr('Water infrastructure')),
                             (MapLayer.OtherPipelines, self.tr('Other pipelines'))):
            checkbox: QCheckBox = QCheckBox(title, self.layers_group)
            layers_layout.addWidget(checkbox)
            self.layer_checkboxes.append((layer, checkbox))
            checkbox.toggled.connect(self.set_layers)
        self.ui.verticalLayout.addWidget(self.layers_group)
        self.update_layer_controls()
        self.ui.min_branch_size_spinBox.setDecimals(6)
        self.ui.max_branch_size_spinBox.setDecimals(6)
        self.ui.min_node_size_spinBox.setDecimals(6)
        self.ui.max_node_size_spinBox.setDecimals(6)
        self.ui.arrow_size_size_spinBox.setDecimals(6)
        self.ui.min_branch_size_spinBox.setValue(editor.diagram.min_branch_width)
        self.ui.max_branch_size_spinBox.setValue(editor.diagram.max_branch_width)
        self.ui.min_node_size_spinBox.setValue(editor.diagram.min_bus_width)
        self.ui.max_node_size_spinBox.setValue(editor.diagram.max_bus_width)
        self.ui.arrow_size_size_spinBox.setValue(editor.diagram.arrow_size)
        self.ui.branch_width_based_on_flow_checkBox.setChecked(editor.diagram.use_flow_based_width)
        self.update_size_controls()
        self.ui.redraw_pushButton.clicked.connect(self.redraw)
        self.ui.min_branch_size_spinBox.valueChanged.connect(self.set_sizes)
        self.ui.max_branch_size_spinBox.valueChanged.connect(self.set_sizes)
        self.ui.min_node_size_spinBox.valueChanged.connect(self.set_sizes)
        self.ui.max_node_size_spinBox.valueChanged.connect(self.set_sizes)
        self.ui.arrow_size_size_spinBox.valueChanged.connect(self.set_sizes)
        self.ui.branch_width_based_on_flow_checkBox.clicked.connect(self.set_sizes)

    def update_layer_controls(self) -> None:
        """Reflect this map's layer settings and the selected provider.

        :return: None.
        """
        source: Tiles = self.editor.map.tile_src
        self.layers_group.setEnabled(isinstance(source, OpenFreeMapTiles))
        if isinstance(source, OpenFreeMapTiles):
            self.layers_group.setToolTip('')
        else:
            self.layers_group.setToolTip(self.tr('Layer selection is unavailable for raster maps.'))
        for layer, checkbox in self.layer_checkboxes:
            with QSignalBlocker(checkbox):
                checkbox.setChecked(bool(MapLayer(self.editor.diagram.map_layers) & layer))
            if isinstance(source, OpenFreeMapTiles):
                checkbox.setEnabled(source.style in (MapStyle.Colour, MapStyle.OSM) or layer not in (MapLayer.Land, MapLayer.Buildings))
                if source.style in (MapStyle.Light, MapStyle.Dark) and layer in (MapLayer.Land, MapLayer.Buildings):
                    checkbox.setToolTip(self.tr('This layer is not drawn in the selected map style.'))
                else:
                    checkbox.setToolTip('')
            else:
                checkbox.setEnabled(False)

    def update_size_controls(self) -> None:
        """Show whether the diagram's size controls are automatic or manual.

        :return: None.
        """
        automatic: bool = self.editor.diagram.automatic_device_scaling
        self.ui.min_branch_size_spinBox.setEnabled(not automatic)
        self.ui.max_branch_size_spinBox.setEnabled(not automatic)
        self.ui.min_node_size_spinBox.setEnabled(not automatic)
        self.ui.max_node_size_spinBox.setEnabled(not automatic)
        self.ui.arrow_size_size_spinBox.setEnabled(not automatic)
        self.ui.branch_width_based_on_flow_checkBox.setEnabled(not automatic)

    def set_layers(self) -> None:
        """Apply the checked vector-layer groups to this map.

        :return: None.
        """
        layers: MapLayer = MapLayer(0)
        for layer, checkbox in self.layer_checkboxes:
            if checkbox.isChecked():
                layers |= layer
            else:
                pass
        self.editor.set_map_layers(layers)

    def set_sizes(self) -> None:
        """Apply graphic-size controls to the owned map diagram.

        :return: None.
        """
        self.editor.set_size_constraints(use_flow_based_width=self.ui.branch_width_based_on_flow_checkBox.isChecked(),
                                         min_branch_width=self.ui.min_branch_size_spinBox.value(),
                                         max_branch_width=self.ui.max_branch_size_spinBox.value(),
                                         min_bus_width=self.ui.min_node_size_spinBox.value(),
                                         max_bus_width=self.ui.max_node_size_spinBox.value(),
                                         arrow_size=self.ui.arrow_size_size_spinBox.value())
        self.editor.update_device_sizes()

    def set_country_preset(self) -> None:
        """Set country-scale drawing sizes.

        :return: None.
        """
        self.set_preset(MapSizePreset.Country)

    def set_region_preset(self) -> None:
        """Set region-scale drawing sizes.

        :return: None.
        """
        self.set_preset(MapSizePreset.Region)

    def set_municipality_preset(self) -> None:
        """Set municipality-scale drawing sizes.

        :return: None.
        """
        self.set_preset(MapSizePreset.Municipality)

    def set_street_preset(self) -> None:
        """Set street-scale drawing sizes.

        :return: None.
        """
        self.set_preset(MapSizePreset.Street)

    def set_preset(self, preset: MapSizePreset) -> None:
        """Set every size control for one map scale preset.

        :param preset: Map scale and its size values.
        :return: None.
        """
        self.ui.min_node_size_spinBox.setValue(preset.value[1])
        self.ui.max_node_size_spinBox.setValue(preset.value[2])
        self.ui.min_branch_size_spinBox.setValue(preset.value[3])
        self.ui.max_branch_size_spinBox.setValue(preset.value[4])
        self.ui.arrow_size_size_spinBox.setValue(preset.value[5])

    def redraw(self) -> None:
        """Redraw the owned map using its current graphics settings.

        :return: None.
        """
        self.editor.gui.diagrams_tab.redraw_current_diagram()

# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations
import sys
import os
import math
import numpy as np
import networkx as nx
from sklearn.cluster import DBSCAN
from typing import Any, List, Set, Dict, Union, Tuple, TYPE_CHECKING, Iterable, TypeVar
from collections.abc import Callable
from collections import defaultdict
from itertools import chain
from warnings import warn

from PySide6.QtCore import (Qt, QPoint, QSize, QPointF, QRect, QRectF, QMimeData, QIODevice, QByteArray,
                            QDataStream, QModelIndex, QTimer, QCoreApplication, QSignalBlocker)
from PySide6.QtGui import (QAction, QIcon, QPixmap, QImage, QPainter, QStandardItemModel, QStandardItem, QColor, QPen, QBrush,
                           QDragEnterEvent, QDragMoveEvent, QDragLeaveEvent, QDropEvent, QWheelEvent, QKeyEvent,
                           QMouseEvent,
                           QContextMenuEvent, QPainterPath, QKeySequence, QShortcut)
from PySide6.QtWidgets import (QGraphicsView, QGraphicsScene, QGraphicsSceneMouseEvent, QGraphicsItem, QGraphicsLineItem, QMenu,
                               QStyleOptionGraphicsItem, QToolBar, QToolButton,
                               QInputDialog)
from PySide6.QtSvg import QSvgGenerator

from VeraGridEngine.Devices.types import ALL_DEV_TYPES, INJECTION_DEVICE_TYPES, FLUID_TYPES, BRANCH_TYPES
from VeraGridEngine.Devices.Parents.branch_parent import BranchParent
from VeraGridEngine.Devices.Parents.injection_parent import InjectionParent
from VeraGridEngine.Devices.multi_circuit import MultiCircuit
from VeraGridEngine.Devices.Substation.bus import Bus
from VeraGridEngine.Devices.Branches.line import Line
from VeraGridEngine.Devices.Branches.dc_line import DcLine
from VeraGridEngine.Devices.Branches.transformer import Transformer2W
from VeraGridEngine.Devices.Branches.vsc import VSC
from VeraGridEngine.Devices.Branches.lcc import LCC
from VeraGridEngine.Devices.Branches.upfc import UPFC
from VeraGridEngine.Devices.Branches.tcsc import TCSC
from VeraGridEngine.Devices.Branches.sssc import SSSC
from VeraGridEngine.Devices.Branches.ipfc import IPFC
from VeraGridEngine.Devices.Branches.switch import Switch
from VeraGridEngine.Devices.Branches.series_reactance import SeriesReactance
from VeraGridEngine.Devices.Branches.hvdc_line import HvdcLine
from VeraGridEngine.Devices.Branches.transformer3w import Transformer3W, Winding
from VeraGridEngine.Devices.Branches.transformerNw import TransformerNW
from VeraGridEngine.Devices.Injections.generator import Generator
from VeraGridEngine.Devices.Injections.battery import Battery
from VeraGridEngine.Devices.Injections.controllable_shunt import ControllableShunt
from VeraGridEngine.Devices.Injections.static_generator import StaticGenerator
from VeraGridEngine.Devices.Injections.load import Load
from VeraGridEngine.Devices.Injections.external_grid import ExternalGrid
from VeraGridEngine.Devices.Injections.current_injection import CurrentInjection
from VeraGridEngine.Devices.Fluid import FluidNode, FluidPath
from VeraGridEngine.Devices.Diagrams.schematic_diagram import SchematicDiagram
from VeraGridEngine.Devices.Diagrams.diagram_group import DiagramGroup
from VeraGridEngine.Devices.Diagrams.diagram_virtual_node import DiagramVirtualNode
from VeraGridEngine.Devices.Diagrams.grouped_schematic_graph import build_grouped_schematic_graph
from VeraGridEngine.Devices.Diagrams.graphic_location import GraphicLocation
from VeraGridEngine.Topology.VoltageLevels.vl_creation_common_functions import transform_bus_to_connectivity_grid
from VeraGridEngine.enumerations import DeviceType, BusGraphicType, SchematicAutoRouteStyle
from VeraGridEngine.basic_structures import Vec, CxVec, IntVec, Logger
import VeraGridEngine.Devices.Diagrams.palettes as palettes
from VeraGridEngine.Topology.VoltageLevels import vl_creation_common_functions as substation_wizards
from VeraGridEngine.enumerations import TerminalType

from VeraGrid.Gui.SubstationDesigner.voltage_level_conversion import VoltageLevelConversionWizard
from VeraGrid.Gui.Diagrams.SchematicWidget.terminal_item import BarTerminalItem, RoundTerminalItem
from VeraGrid.Gui.Diagrams.SchematicWidget.Substation.bus_graphics import BusGraphicItem, INJECTION_GRAPHICS
from VeraGrid.Gui.Diagrams.SchematicWidget.diagram_group_graphics import DiagramGroupGraphic
from VeraGrid.Gui.Diagrams.SchematicWidget.virtual_node_graphics import VirtualNodeGraphic
from VeraGrid.Gui.Diagrams.SchematicWidget.grouping_dialog import GroupingDistanceDialog
from VeraGrid.Gui.Diagrams.SchematicWidget.Fluid.fluid_node_graphics import FluidNodeGraphicItem
from VeraGrid.Gui.Diagrams.SchematicWidget.Fluid.fluid_path_graphics import FluidPathGraphicItem
from VeraGrid.Gui.Diagrams.SchematicWidget.Branches.line_graphics import LineGraphicItem
from VeraGrid.Gui.Diagrams.SchematicWidget.Branches.winding_graphics import WindingGraphicItem
from VeraGrid.Gui.Diagrams.SchematicWidget.Branches.dc_line_graphics import DcLineGraphicItem
from VeraGrid.Gui.Diagrams.SchematicWidget.Branches.transformer2w_graphics import TransformerGraphicItem
from VeraGrid.Gui.Diagrams.SchematicWidget.Branches.hvdc_graphics import HvdcGraphicItem
from VeraGrid.Gui.Diagrams.SchematicWidget.Branches.vsc_graphics_3term import VscGraphicItem3Term
from VeraGrid.Gui.Diagrams.SchematicWidget.Branches.vsc_graphics import VscGraphicItem
from VeraGrid.Gui.Diagrams.SchematicWidget.Branches.upfc_graphics import UpfcGraphicItem
from VeraGrid.Gui.Diagrams.SchematicWidget.Branches.tcsc_graphics import TcscGraphicItem
from VeraGrid.Gui.Diagrams.SchematicWidget.Branches.sssc_graphics import SsscGraphicItem
from VeraGrid.Gui.Diagrams.SchematicWidget.Branches.ipfc_graphics import IpfcGraphicItem
from VeraGrid.Gui.Diagrams.SchematicWidget.Branches.series_reactance_graphics import SeriesReactanceGraphicItem
from VeraGrid.Gui.Diagrams.SchematicWidget.Branches.switch_graphics import SwitchGraphicItem
from VeraGrid.Gui.Diagrams.SchematicWidget.Branches.transformer3w_graphics import Transformer3WGraphicItem
from VeraGrid.Gui.Diagrams.SchematicWidget.Branches.transformerNw_graphics import TransformerNWGraphicItem
from VeraGrid.Gui.Diagrams.SchematicWidget.Injections.generator_graphics import GeneratorGraphicItem
from VeraGrid.Gui.Diagrams.SchematicWidget.Injections.injections_template_graphics import InjectionTemplateGraphicItem
from VeraGrid.Gui.Diagrams.generic_graphics import ACTIVE, GenericDiagramWidget, DraggableLabelItem
from VeraGrid.Gui.Diagrams.graphics_manager import ALL_GRAPHICS
from VeraGrid.Gui.Diagrams.base_diagram_widget import BaseDiagramWidget
from VeraGrid.Gui.Diagrams.SchematicWidget.ui_schematic_widget import Ui_SchematicWidget
from VeraGrid.Gui.Diagrams.SchematicWidget.schematic_palette import SchematicPaletteWidget
from VeraGrid.Gui.general_dialogues import InputNumberDialogue
from VeraGrid.Gui.dialog_lifecycle import (exec_dialog_safely, is_dialog_available, delete_dialog_safely,
                                           is_qt_object_available)
from VeraGrid.Gui.Main.object_select_window import ListSelectWindow
from VeraGrid.Gui.PlotDialogue.plot_dialogue import PlotDialogue
from VeraGrid.Gui.PlotDialogue.qt_chart_widget import GraphsWidget
import VeraGrid.Gui.Visualization.visualization as viz
from VeraGrid.Gui.messages import error_msg, warning_msg, yes_no_question, info_msg
import VeraGrid.Gui.gui_functions as gf
from VeraGrid.Gui.Icons.icon_associations import DEV_ICONS_DICT
from VeraGrid.Gui.Diagrams.SchematicWidget.Branches.line_graphics_template import LineGraphicTemplateItem
from VeraGrid.Gui.Diagrams.SchematicWidget.schematic_auto_layout import (
    calculate_schematic_layout,
    should_auto_layout_before_first_draw,
    apply_initial_auto_layout_to_diagram,
)
from VeraGrid.Gui.Diagrams.DiagramSettings.diagram_settings_window import DiagramSettingsWindow
from VeraGrid.Gui.Diagrams.LayoutSettings.layout_settings_window import LayoutSettingsWindow

if TYPE_CHECKING:
    from VeraGrid.Gui.Diagrams.diagrams_tab import DiagramsTabWidget
    from VeraGrid.Gui.Main.VeraGridMain import VeraGridMainGUI

BRANCH_GRAPHICS = Union[
    LineGraphicItem,
    WindingGraphicItem,
    DcLineGraphicItem,
    TransformerGraphicItem,
    HvdcGraphicItem,
    VscGraphicItem,
    UpfcGraphicItem,
    TcscGraphicItem,
    SsscGraphicItem,
    IpfcGraphicItem,
    SeriesReactanceGraphicItem,
    SwitchGraphicItem
]

SCHEMATIC_BRANCH_DEVICE_TYPES: Tuple[DeviceType, ...] = (
    DeviceType.LineDevice,
    DeviceType.DCLineDevice,
    DeviceType.HVDCLineDevice,
    DeviceType.VscDevice,
    DeviceType.LccDevice,
    DeviceType.UpfcDevice,
    DeviceType.Transformer2WDevice,
    DeviceType.SeriesReactanceDevice,
    DeviceType.SwitchDevice,
    DeviceType.WindingDevice,
    DeviceType.FluidPathDevice,
)

OPTIONAL_PORT = Union[BarTerminalItem, RoundTerminalItem, None]
TERMINAL_OWNER_GRAPHICS = BusGraphicItem | FluidNodeGraphicItem
_GRAPHIC_T = TypeVar("_GRAPHIC_T")
_LINE_GRAPHIC_T = TypeVar("_LINE_GRAPHIC_T", bound=LineGraphicTemplateItem)


def group_branch_sort_key(branch: LineGraphicTemplateItem) -> str:
    """
    Give parallel collapsed branches a stable drawing order.

    :param branch: Branch graphic.
    :return: Device identifier or connector identity.
    """
    if branch.api_object is None:
        return str(id(branch))
    else:
        return branch.api_object.idtag


BUS_INJECTION_DEVICE_TYPES: Tuple[DeviceType, ...] = (
    DeviceType.LoadDevice,
    DeviceType.CurrentInjectionDevice,
    DeviceType.ShuntDevice,
    DeviceType.ControllableShuntDevice,
    DeviceType.StatcomDevice,
    DeviceType.SvcDevice,
    DeviceType.SynchronousCompensatorDevice,
    DeviceType.GeneratorDevice,
    DeviceType.StaticGeneratorDevice,
    DeviceType.BatteryDevice,
    DeviceType.ExternalGridDevice,
)

FLUID_INJECTION_DEVICE_TYPES: Tuple[DeviceType, ...] = (
    DeviceType.FluidTurbineDevice,
    DeviceType.FluidPumpDevice,
    DeviceType.FluidP2XDevice,
)


BRANCH_DROP_DEVICE_TYPES: Tuple[DeviceType, ...] = (
    DeviceType.LineDevice,
    DeviceType.DCLineDevice,
    DeviceType.Transformer2WDevice,
    DeviceType.HVDCLineDevice,
    DeviceType.SeriesReactanceDevice,
    DeviceType.SwitchDevice,
    DeviceType.UpfcDevice,
    DeviceType.TcscDevice,
    DeviceType.SsscDevice,
    DeviceType.IpfcDevice,
    DeviceType.FluidPathDevice,
)


def _is_bus_injection_device_type(device_type: DeviceType) -> bool:
    """
    Check whether a device type is a bus-mounted injection.

    :param device_type: Device type to check.
    :return: True if the device must be dropped onto a bus.
    """
    return device_type in BUS_INJECTION_DEVICE_TYPES


def _is_fluid_injection_device_type(device_type: DeviceType) -> bool:
    """
    Check whether a device type is a fluid-node-mounted injection.

    :param device_type: Device type to check.
    :return: True if the device must be dropped onto a fluid node.
    """
    return device_type in FLUID_INJECTION_DEVICE_TYPES


def _is_branch_drop_device_type(device_type: DeviceType, is_branch_mode: bool) -> bool:
    """
    Check whether a dragged component starts an interactive branch connection from a node.

    :param device_type: Dragged device type.
    :param is_branch_mode: Whether a branch-mode variant (e.g. monopole converter) was dragged.
    :return: True if dropping starts a two-node branch connection.
    """
    if device_type in BRANCH_DROP_DEVICE_TYPES:
        return True
    elif is_branch_mode and device_type in (DeviceType.VscDevice, DeviceType.LccDevice):
        return True
    else:
        return False


def _decode_component_mime_data(raw_data: QByteArray) -> Tuple[Union[DeviceType, None], str]:
    """
    Decode a dragged component payload into its DeviceType and variant tag.

    :param raw_data: Serialized MIME payload for 'component/name'.
    :return: Tuple of (matching DeviceType or None, variant tag such as '', 'branch', or 'dc').
    """
    stream: QDataStream = QDataStream(raw_data, QIODevice.OpenModeFlag.ReadOnly)
    payload: str = stream.readQString()
    variant: str = ""
    type_name: str = payload

    if ":" in payload:
        type_name, variant = payload.split(":", 1)
    else:
        pass

    device_type: Union[DeviceType, None] = DeviceType.__members__.get(type_name, None)
    return device_type, variant


def _get_schematic_library_categories() -> List[Tuple[str, str, str]]:
    """
    Return the ordered schematic library category definitions.

    Each entry contains (category_key, translated_label, icon_path).

    :return: List of category tuples.
    """
    categories: List[Tuple[str, str, str]] = list()
    categories.append(("Nodes", QCoreApplication.translate("SchematicLibraryModel", "Nodes"), DEV_ICONS_DICT.get(DeviceType.BusBarDevice, ":/Icons/icons/bus_bar_icon.png")))
    categories.append(("Branches", QCoreApplication.translate("SchematicLibraryModel", "Branches"), DEV_ICONS_DICT.get(DeviceType.LineDevice, ":/Icons/icons/ac_line.png")))
    categories.append(("Injections", QCoreApplication.translate("SchematicLibraryModel", "Injections"), DEV_ICONS_DICT.get(DeviceType.LoadDevice, ":/Icons/icons/load_dev.png")))
    categories.append(("Fluid injections", QCoreApplication.translate("SchematicLibraryModel", "Fluid injections"), DEV_ICONS_DICT.get(DeviceType.FluidNodeDevice, ":/Icons/icons/fluid_node.png")))
    return categories


def _get_schematic_library_entries() -> List[Tuple[str, DeviceType, str, str, str]]:
    """
    Return the ordered schematic library catalogue entries with translated labels.

    Each entry contains (category_key, device_type, variant, display_name, icon_path).

    :return: List of library entry tuples.
    """
    entries: List[Tuple[str, DeviceType, str, str, str]] = list()

    # Nodes dropped onto the canvas
    entries.append(("Nodes", DeviceType.BusBarDevice, "", QCoreApplication.translate("SchematicLibraryModel", "Bus"), DEV_ICONS_DICT.get(DeviceType.BusBarDevice, ":/Icons/icons/bus_bar_icon.png")))
    entries.append(("Nodes", DeviceType.BusBarDevice, "dc", QCoreApplication.translate("SchematicLibraryModel", "DC bus"), DEV_ICONS_DICT.get(DeviceType.DCLineDevice, ":/Icons/icons/dc.png")))
    entries.append(("Nodes", DeviceType.BusDevice, "", QCoreApplication.translate("SchematicLibraryModel", "Connectivity bus"), ":/Icons/icons/cn_icon.png"))
    entries.append(("Nodes", DeviceType.FluidNodeDevice, "", QCoreApplication.translate("SchematicLibraryModel", "Fluid-node"), DEV_ICONS_DICT.get(DeviceType.FluidNodeDevice, ":/Icons/icons/fluid_node.png")))

    # Branches: 2-terminal (dropped onto a node to start a line), multi-winding transformers, and converters
    entries.append(("Branches", DeviceType.LineDevice, "branch", QCoreApplication.translate("SchematicLibraryModel", "Line"), DEV_ICONS_DICT.get(DeviceType.LineDevice, ":/Icons/icons/ac_line.png")))
    entries.append(("Branches", DeviceType.DCLineDevice, "branch", QCoreApplication.translate("SchematicLibraryModel", "DC line"), DEV_ICONS_DICT.get(DeviceType.DCLineDevice, ":/Icons/icons/dc.png")))
    entries.append(("Branches", DeviceType.Transformer2WDevice, "branch", QCoreApplication.translate("SchematicLibraryModel", "2W-Transformer"), DEV_ICONS_DICT.get(DeviceType.Transformer2WDevice, ":/Icons/icons/to_transformer.png")))
    entries.append(("Branches", DeviceType.Transformer3WDevice, "", QCoreApplication.translate("SchematicLibraryModel", "3W-Transformer"), DEV_ICONS_DICT.get(DeviceType.Transformer3WDevice, ":/Icons/icons/transformer3w.png")))
    entries.append(("Branches", DeviceType.TransformerNwDevice, "", QCoreApplication.translate("SchematicLibraryModel", "NW-Transformer"), DEV_ICONS_DICT.get(DeviceType.TransformerNwDevice, ":/Icons/icons/transformerNw.png")))
    entries.append(("Branches", DeviceType.HVDCLineDevice, "branch", QCoreApplication.translate("SchematicLibraryModel", "HVDC line"), DEV_ICONS_DICT.get(DeviceType.HVDCLineDevice, ":/Icons/icons/to_hvdc.png")))
    entries.append(("Branches", DeviceType.VscDevice, "", QCoreApplication.translate("SchematicLibraryModel", "VSC (bipolar)"), DEV_ICONS_DICT.get(DeviceType.VscDevice, ":/Icons/icons/vsc_gray.png")))
    entries.append(("Branches", DeviceType.LccDevice, "", QCoreApplication.translate("SchematicLibraryModel", "LCC (bipolar)"), DEV_ICONS_DICT.get(DeviceType.LccDevice, ":/Icons/icons/vsc_gray.png")))
    entries.append(("Branches", DeviceType.VscDevice, "branch", QCoreApplication.translate("SchematicLibraryModel", "VSC (monopole)"), DEV_ICONS_DICT.get(DeviceType.VscDevice, ":/Icons/icons/vsc_gray.png")))
    entries.append(("Branches", DeviceType.LccDevice, "branch", QCoreApplication.translate("SchematicLibraryModel", "LCC (monopole)"), DEV_ICONS_DICT.get(DeviceType.LccDevice, ":/Icons/icons/vsc_gray.png")))
    entries.append(("Branches", DeviceType.SeriesReactanceDevice, "branch", QCoreApplication.translate("SchematicLibraryModel", "Series reactance"), DEV_ICONS_DICT.get(DeviceType.SeriesReactanceDevice, ":/Icons/icons/reactance.png")))
    entries.append(("Branches", DeviceType.SwitchDevice, "branch", QCoreApplication.translate("SchematicLibraryModel", "Switch"), DEV_ICONS_DICT.get(DeviceType.SwitchDevice, ":/Icons/icons/switch.png")))
    entries.append(("Branches", DeviceType.UpfcDevice, "branch", QCoreApplication.translate("SchematicLibraryModel", "UPFC"), DEV_ICONS_DICT.get(DeviceType.UpfcDevice, ":/Icons/icons/upfc_gray.png")))
    entries.append(("Branches", DeviceType.TcscDevice, "branch", QCoreApplication.translate("SchematicLibraryModel", "TCSC"), DEV_ICONS_DICT.get(DeviceType.TcscDevice, ":/Icons/icons/reactance.png")))
    entries.append(("Branches", DeviceType.SsscDevice, "branch", QCoreApplication.translate("SchematicLibraryModel", "SSSC"), DEV_ICONS_DICT.get(DeviceType.SsscDevice, ":/Icons/icons/reactance.png")))
    entries.append(("Branches", DeviceType.IpfcDevice, "branch", QCoreApplication.translate("SchematicLibraryModel", "IPFC"), DEV_ICONS_DICT.get(DeviceType.IpfcDevice, ":/Icons/icons/upfc_gray.png")))
    entries.append(("Branches", DeviceType.FluidPathDevice, "branch", QCoreApplication.translate("SchematicLibraryModel", "Fluid path"), DEV_ICONS_DICT.get(DeviceType.FluidPathDevice, ":/Icons/icons/fluid_path.png")))

    # Bus injection elements dropped onto an existing bus (icons from Gui.Icons.icon_associations.DEV_ICONS_DICT)
    entries.append(("Injections", DeviceType.LoadDevice, "", QCoreApplication.translate("SchematicLibraryModel", "Load"), DEV_ICONS_DICT.get(DeviceType.LoadDevice, ":/Icons/icons/load_dev.png")))
    entries.append(("Injections", DeviceType.CurrentInjectionDevice, "", QCoreApplication.translate("SchematicLibraryModel", "Current injection"), DEV_ICONS_DICT.get(DeviceType.CurrentInjectionDevice, ":/Icons/icons/load_dev.png")))
    entries.append(("Injections", DeviceType.ShuntDevice, "", QCoreApplication.translate("SchematicLibraryModel", "Shunt"), DEV_ICONS_DICT.get(DeviceType.ShuntDevice, ":/Icons/icons/shunt.png")))
    entries.append(("Injections", DeviceType.ControllableShuntDevice, "", QCoreApplication.translate("SchematicLibraryModel", "Controllable shunt"), DEV_ICONS_DICT.get(DeviceType.ControllableShuntDevice, ":/Icons/icons/controllable_shunt.png")))
    entries.append(("Injections", DeviceType.StatcomDevice, "", QCoreApplication.translate("SchematicLibraryModel", "STATCOM"), DEV_ICONS_DICT.get(DeviceType.StatcomDevice, ":/Icons/icons/statcom.png")))
    entries.append(("Injections", DeviceType.SvcDevice, "", QCoreApplication.translate("SchematicLibraryModel", "SVC"), DEV_ICONS_DICT.get(DeviceType.SvcDevice, ":/Icons/icons/svc.png")))
    entries.append(("Injections", DeviceType.SynchronousCompensatorDevice, "", QCoreApplication.translate("SchematicLibraryModel", "Synchronous compensator"), DEV_ICONS_DICT.get(DeviceType.SynchronousCompensatorDevice, ":/Icons/icons/synchronous_compensator.png")))
    entries.append(("Injections", DeviceType.GeneratorDevice, "", QCoreApplication.translate("SchematicLibraryModel", "Generator"), DEV_ICONS_DICT.get(DeviceType.GeneratorDevice, ":/Icons/icons/gen.png")))
    entries.append(("Injections", DeviceType.StaticGeneratorDevice, "", QCoreApplication.translate("SchematicLibraryModel", "Static generator"), DEV_ICONS_DICT.get(DeviceType.StaticGeneratorDevice, ":/Icons/icons/sta_gen.png")))
    entries.append(("Injections", DeviceType.BatteryDevice, "", QCoreApplication.translate("SchematicLibraryModel", "Battery"), DEV_ICONS_DICT.get(DeviceType.BatteryDevice, ":/Icons/icons/batt.png")))
    entries.append(("Injections", DeviceType.ExternalGridDevice, "", QCoreApplication.translate("SchematicLibraryModel", "External grid"), DEV_ICONS_DICT.get(DeviceType.ExternalGridDevice, ":/Icons/icons/external_grid.png")))

    # Fluid node injections dropped onto an existing fluid node
    entries.append(("Fluid injections", DeviceType.FluidTurbineDevice, "", QCoreApplication.translate("SchematicLibraryModel", "Turbine"), DEV_ICONS_DICT.get(DeviceType.FluidTurbineDevice, ":/Icons/icons/fluid_turbine.png")))
    entries.append(("Fluid injections", DeviceType.FluidPumpDevice, "", QCoreApplication.translate("SchematicLibraryModel", "Pump"), DEV_ICONS_DICT.get(DeviceType.FluidPumpDevice, ":/Icons/icons/fluid_pump.png")))
    entries.append(("Fluid injections", DeviceType.FluidP2XDevice, "", QCoreApplication.translate("SchematicLibraryModel", "P2X"), DEV_ICONS_DICT.get(DeviceType.FluidP2XDevice, ":/Icons/icons/fluid_p2x.png")))

    return entries


def _build_library_tooltip(name: str, device_type: DeviceType, is_branch_mode: bool = False) -> str:
    """
    Build the localized drag-and-drop tooltip for a schematic library entry.

    :param name: Translated display name of the component.
    :param device_type: Component device type.
    :param is_branch_mode: Whether the component starts a branch connection on drop.
    :return: Localized tooltip string.
    """
    if _is_bus_injection_device_type(device_type=device_type):
        return QCoreApplication.translate(
            "SchematicLibraryModel",
            "Drag & drop {name} onto a bus",
        ).format(name=name)
    elif _is_fluid_injection_device_type(device_type=device_type) or device_type == DeviceType.FluidPathDevice:
        return QCoreApplication.translate(
            "SchematicLibraryModel",
            "Drag & drop {name} onto a fluid node",
        ).format(name=name)
    elif _is_branch_drop_device_type(device_type=device_type, is_branch_mode=is_branch_mode):
        return QCoreApplication.translate(
            "SchematicLibraryModel",
            "Drag & drop {name} onto a bus, then click a second bus",
        ).format(name=name)
    else:
        return QCoreApplication.translate(
            "SchematicLibraryModel",
            "Drag & drop {name} into the schematic",
        ).format(name=name)


class SchematicLibraryModel(QStandardItemModel):
    """
    Items model to host the categorized draggable schematic components tree.
    """

    def __init__(self) -> None:
        """
        Build the categorized tree of draggable schematic items.
        """
        QStandardItemModel.__init__(self)

        self.setColumnCount(1)

        category_items: dict[str, QStandardItem] = dict()
        category_key: str
        category_label: str
        category_icon_path: str
        for category_key, category_label, category_icon_path in _get_schematic_library_categories():
            cat_item: QStandardItem = self.add_category(
                category_key=category_key,
                name=category_label,
                icon_path=category_icon_path,
            )
            category_items[category_key] = cat_item

        device_type: DeviceType
        variant: str
        name: str
        icon_path: str
        for category_key, device_type, variant, name, icon_path in _get_schematic_library_entries():
            parent_item: Union[QStandardItem, None] = category_items.get(category_key, None)
            self.add(name=name,
                     device_type=device_type,
                     icon_path=icon_path,
                     variant=variant,
                     parent_item=parent_item)

    def add_category(self, category_key: str, name: str, icon_path: str) -> QStandardItem:
        """
        Add a non-draggable category group item to the tree root.

        :param category_key: Stable key used to retranslate the category label.
        :param name: Translated category display name.
        :param icon_path: Resource path to the category icon.
        :return: Created QStandardItem for the category.
        """
        icon: QIcon = QIcon()
        icon.addPixmap(QPixmap(icon_path))
        item: QStandardItem = QStandardItem(icon, name)
        item.setEditable(False)
        item.setData(None, Qt.ItemDataRole.UserRole)
        item.setData(category_key, Qt.ItemDataRole.UserRole + 1)
        self.appendRow(item)
        return item

    def add(self,
            name: str,
            device_type: DeviceType,
            icon_path: str,
            variant: str = "",
            parent_item: Union[QStandardItem, None] = None) -> None:
        """
        Add element to the library under ``parent_item`` (or root if None).
        :param name: Name of the element
        :param device_type: Device type to identify the element independently of the translated label.
        :param icon_path: Resource path to the element icon.
        :param variant: Optional variant tag (e.g. 'branch' or 'dc').
        :param parent_item: Optional parent category item in the tree.
        :return:
        """
        _icon = QIcon()
        _icon.addPixmap(QPixmap(icon_path))
        _item = QStandardItem(_icon, name)
        _item.setEditable(False)
        _item.setData(device_type, Qt.ItemDataRole.UserRole)
        _item.setData(variant, Qt.ItemDataRole.UserRole + 2)
        _item.setToolTip(_build_library_tooltip(name=name, device_type=device_type, is_branch_mode=(variant == "branch")))
        if parent_item is not None:
            parent_item.appendRow(_item)
        else:
            self.appendRow(_item)

    def retranslate(self) -> None:
        """
        Refresh translated category and item labels without changing the drag/drop device type data.

        :return: None.
        """
        category_by_key: dict[str, str] = dict()
        cat_key: str
        cat_label: str
        cat_icon: str
        for cat_key, cat_label, cat_icon in _get_schematic_library_categories():
            category_by_key[cat_key] = cat_label

        entry_by_key: dict[Tuple[DeviceType, str], str] = dict()
        entry_cat: str
        entry_type: DeviceType
        entry_variant: str
        entry_name: str
        entry_icon: str
        for entry_cat, entry_type, entry_variant, entry_name, entry_icon in _get_schematic_library_entries():
            entry_by_key[(entry_type, entry_variant)] = entry_name

        row: int
        for row in range(self.rowCount()):
            top_item: Union[QStandardItem, None] = self.item(row, 0)
            if top_item is not None:
                key_data: Any = top_item.data(Qt.ItemDataRole.UserRole + 1)
                if isinstance(key_data, str):
                    translated_cat: Union[str, None] = category_by_key.get(key_data, None)
                    if translated_cat is not None:
                        top_item.setText(translated_cat)
                    else:
                        pass
                else:
                    pass

                child_row: int
                for child_row in range(top_item.rowCount()):
                    child_item: Union[QStandardItem, None] = top_item.child(child_row, 0)
                    if child_item is not None:
                        device_type: Any = child_item.data(Qt.ItemDataRole.UserRole)
                        if isinstance(device_type, DeviceType):
                            variant_data: Any = child_item.data(Qt.ItemDataRole.UserRole + 2)
                            variant: str = str(variant_data) if isinstance(variant_data, str) else ""
                            translated_name: Union[str, None] = entry_by_key.get((device_type, variant), None)
                            name: str = translated_name if translated_name is not None else child_item.text()
                            child_item.setText(name)
                            child_item.setToolTip(_build_library_tooltip(
                                name=name,
                                device_type=device_type,
                                is_branch_mode=(variant == "branch"),
                            ))
                        else:
                            pass
                    else:
                        pass
            else:
                pass

    @staticmethod
    def to_bytes_array(val: str) -> QByteArray:
        """
        Convert string to QByteArray
        :param val: string
        :return: QByteArray
        """
        data = QByteArray()
        stream = QDataStream(data, QIODevice.OpenModeFlag.WriteOnly)
        stream.writeQString(val)
        return data

    def get_bus_mime_data(self) -> QByteArray:
        """

        :return:
        """
        return self.to_bytes_array(DeviceType.BusBarDevice.name)

    def get_3w_transformer_mime_data(self) -> QByteArray:
        """

        :return:
        """
        return self.to_bytes_array(DeviceType.Transformer3WDevice.name)

    def get_nw_transformer_mime_data(self) -> QByteArray:
        """

        :return:
        """
        return self.to_bytes_array(DeviceType.TransformerNwDevice.name)

    def get_fluid_node_mime_data(self) -> QByteArray:
        """

        :return:
        """
        return self.to_bytes_array(DeviceType.FluidNodeDevice.name)

    def get_connectivity_node_mime_data(self) -> QByteArray:
        """

        :return:
        """
        return self.to_bytes_array(DeviceType.BusDevice.name)

    def mimeTypes(self) -> List[str]:
        """

        @return:
        """
        return ['component/name']

    def get_vsc_mime_data(self) -> QByteArray:
        """
        Get mime data for VSC.
        :return:
        """
        return self.to_bytes_array(DeviceType.VscDevice.name)

    def get_lcc_mime_data(self) -> QByteArray:
        """Return the drag payload for an LCC station.

        :return: Serialized LCC device type.
        """
        return self.to_bytes_array(DeviceType.LccDevice.name)

    def mimeData(self, idxs: List[QModelIndex]) -> QMimeData:
        """

        @param idxs:
        @return:
        """
        mimedata = QMimeData()
        for idx in idxs:
            if idx.isValid():
                device_type = self.data(idx, Qt.ItemDataRole.UserRole)

                if isinstance(device_type, DeviceType):
                    variant_data: Any = self.data(idx, Qt.ItemDataRole.UserRole + 2)
                    variant: str = str(variant_data) if isinstance(variant_data, str) else ""
                    payload: str = f"{device_type.name}:{variant}" if variant else device_type.name
                    data = QByteArray()
                    stream = QDataStream(data, QIODevice.OpenModeFlag.WriteOnly)
                    stream.writeQString(payload)

                    mimedata.setData('component/name', data)
                else:
                    pass
            else:
                pass
        return mimedata

    def flags(self, index: QModelIndex) -> Qt.ItemFlag:
        """
        Return item flags, enabling drag only for leaf component items.

        :param index: Model index.
        :return: Qt item flags.
        """
        device_type: Any = self.data(index, Qt.ItemDataRole.UserRole)
        if isinstance(device_type, DeviceType):
            return Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable | Qt.ItemFlag.ItemIsDragEnabled
        else:
            return Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable


class SchematicScene(QGraphicsScene):
    """
    SchematicScene
    This class is needed to augment the mouse move and release events
    """

    def __init__(self, parent: "SchematicWidget"):
        """

        :param parent:
        """
        super(SchematicScene, self).__init__(parent)
        self.parent_ = parent
        self.displacement = QPoint(0, 0)

    def drawBackground(self, painter: QPainter, rect: QRectF) -> None:
        """Draw the optional grid only over the exposed portion of the scene.

        :param painter: Scene painter.
        :param rect: Exposed scene rectangle.
        :return: None.
        """
        super().drawBackground(painter, rect)
        if self.parent_.diagram.orthogonal_grid_enabled:
            spacing: float = self.parent_.diagram.orthogonal_grid_spacing
            level: float = QStyleOptionGraphicsItem.levelOfDetailFromTransform(painter.worldTransform())
            if level > 0:
                while spacing * level < 8.0:
                    spacing *= 2.0
                first_x: int = math.ceil(rect.left() / spacing)
                last_x: int = math.floor(rect.right() / spacing)
                first_y: int = math.ceil(rect.top() / spacing)
                last_y: int = math.floor(rect.bottom() / spacing)
                points: list[QPointF] = [QPointF(x * spacing, y * spacing)
                                         for x in range(first_x, last_x + 1)
                                         for y in range(first_y, last_y + 1)]
                painter.save()
                try:
                    pen: QPen = QPen(QColor(170, 170, 170, 180))
                    pen.setCosmetic(True)
                    pen.setWidth(2)
                    painter.setPen(pen)
                    painter.drawPoints(points)
                finally:
                    painter.restore()
            else:
                pass
        else:
            pass

    def mouseMoveEvent(self, event: QGraphicsSceneMouseEvent) -> None:
        """

        @param event:
        @return:
        """
        self.parent_.scene_mouse_move_event(event)

        # call the parent event
        super(SchematicScene, self).mouseMoveEvent(event)
        grabbed: QGraphicsItem | None = self.mouseGrabberItem()
        if (self.parent_.diagram.orthogonal_grid_enabled
                and isinstance(grabbed, (GenericDiagramWidget, DiagramGroupGraphic, VirtualNodeGraphic, DraggableLabelItem))
                and grabbed.flags() & QGraphicsItem.GraphicsItemFlag.ItemIsMovable):
            moved: list[QGraphicsItem] = self.selectedItems() if grabbed.isSelected() else [grabbed]
            # Snap parents before children so a moved parent cannot displace a snapped child.
            for top_level in (True, False):
                for item in moved:
                    if (isinstance(item, (GenericDiagramWidget, DiagramGroupGraphic, VirtualNodeGraphic, DraggableLabelItem))
                            and item.flags() & QGraphicsItem.GraphicsItemFlag.ItemIsMovable):
                        parent: QGraphicsItem | None = item.parentItem()
                        if (parent is None) == top_level:
                            snapped: QPointF = self.parent_.snap_scene_position(item.scenePos())
                            item.setPos(snapped if parent is None else parent.mapFromScene(snapped))
                        else:
                            pass
                    else:
                        pass
        else:
            pass
        self.parent_.refresh_overview_connections()

    def mousePressEvent(self, event: QGraphicsSceneMouseEvent) -> None:
        """

        :param event:
        :return:
        """
        self.parent_.scene_mouse_press_event(event)
        self.displacement = QPointF(0, 0)
        if event.button() == Qt.MouseButton.LeftButton and self.parent_.started_branch is not None:
            # Keep the active started_branch intact so clicking the target terminal
            # completes the connection on mouse release instead of starting a new one.
            event.accept()
        else:
            super(SchematicScene, self).mousePressEvent(event)

    def mouseReleaseEvent(self, event: QGraphicsSceneMouseEvent) -> None:
        """

        @param event:
        @return:
        """
        self.parent_.create_branch_on_mouse_release_event(event)

        # call mouseReleaseEvent on "me" (conti
        #
        # nue with the rest of the actions)
        super(SchematicScene, self).mouseReleaseEvent(event)
        self.parent_.persist_selected_item_positions()


class CustomGraphicsView(QGraphicsView):
    """
    CustomGraphicsView to handle the panning of the grid
    """

    def __init__(self, scene: QGraphicsScene, parent: "SchematicWidget"):
        """
        Constructor
        :param scene: QGraphicsScene
        """
        super().__init__(scene)
        self._parent = parent
        self.drag_mode = QGraphicsView.DragMode.ScrollHandDrag
        self.setDragMode(self.drag_mode)
        self.setRubberBandSelectionMode(Qt.ItemSelectionMode.IntersectsItemShape)
        self.setAcceptDrops(True)
        self.viewport().setAcceptDrops(True)
        self.setMouseTracking(True)
        self.setInteractive(True)
        self.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.SmoothPixmapTransform)
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._canvas_press_selection: List[QGraphicsItem] = list()

    @staticmethod
    def get_drag_mode_for_modifiers(modifiers: Qt.KeyboardModifiers) -> QGraphicsView.DragMode:
        """
        Resolve the view drag mode for the current keyboard modifiers.

        The default interaction should pan the schematic, while holding
        ``Ctrl`` should temporarily switch to rubber-band selection.

        :param modifiers: Active keyboard modifiers.
        :return: Matching graphics-view drag mode.
        """
        if modifiers & Qt.KeyboardModifier.ControlModifier:
            return QGraphicsView.DragMode.RubberBandDrag
        else:
            return QGraphicsView.DragMode.ScrollHandDrag

    def mousePressEvent(self, event: QMouseEvent) -> None:
        """
        Mouse press event
        :param event: QMouseEvent
        """
        self._canvas_press_selection = list()
        if event.button() == Qt.MouseButton.RightButton:
            self._canvas_press_selection = self.scene().selectedItems()
        else:
            pass
        if event.button() == Qt.MouseButton.RightButton and self.itemAt(event.position().toPoint()) is None:
            # An empty-space context click must not clear the selected objects.
            event.accept()
        elif event.button() == Qt.MouseButton.LeftButton and self._parent.started_branch is not None:
            # Disable scroll-hand panning while completing a pending branch connection.
            self.drag_mode = QGraphicsView.DragMode.NoDrag
            self.setDragMode(self.drag_mode)
            super().mousePressEvent(event)
        else:
            self.drag_mode = self.get_drag_mode_for_modifiers(event.modifiers())
            self.setDragMode(self.drag_mode)
            super().mousePressEvent(event)
        for item in self._canvas_press_selection:
            item.setSelected(True)

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        """Restore the existing selection after Qt completes a right-click."""
        super().mouseReleaseEvent(event)
        for item in self._canvas_press_selection:
            if is_qt_object_available(item):
                item.setSelected(True)
            else:
                pass
        self._canvas_press_selection = list()

    def contextMenuEvent(self, event: QContextMenuEvent) -> None:
        """
        Open the schematic canvas menu when no diagram item owns the click.

        :param event: Qt context-menu event.
        :return: None.
        """
        # Graphics items keep their specialised menus; the canvas menu is only for empty diagram space.
        item: QGraphicsItem | None = self.itemAt(event.pos())
        while item is not None and not isinstance(item, VirtualNodeGraphic):
            item = item.parentItem()
        if isinstance(item, VirtualNodeGraphic):
            event.accept()
            item.show_context_menu(event.globalPos())
        elif self.itemAt(event.pos()) is None:
            self._parent.show_diagram_context_menu(global_position=event.globalPos())
            event.accept()
        else:
            super().contextMenuEvent(event)


def is_bus_terminal(arriving_widget: Union[BarTerminalItem, RoundTerminalItem, QGraphicsItem]) -> bool:
    """
    Check if the terminal is a bus terminal
    :param arriving_widget:
    :return: True / False
    """
    if isinstance(arriving_widget, BusGraphicItem):
        return True
    else:
        return isinstance(arriving_widget.parent, BusGraphicItem)


def is_tr3_terminal(arriving_widget: Union[BarTerminalItem, RoundTerminalItem, QGraphicsItem]) -> bool:
    """
    Check if the terminal is a 3-winding transformer terminal
    :param arriving_widget:
    :return: True / False
    """
    return isinstance(arriving_widget.parent, (Transformer3WGraphicItem, TransformerNWGraphicItem))


def is_vsc3_terminal(arriving_widget: Union[BarTerminalItem, RoundTerminalItem, QGraphicsItem]) -> bool:
    """
    Check if the terminal is a 3-terminal VSC terminal
    :param arriving_widget:
    :return: True / False
    """
    return isinstance(arriving_widget.parent, VscGraphicItem3Term)


def _hide_zero_result_value(value: float) -> float | None:
    """
    Hide exact zeros so result badges only show meaningful channels.

    :param value: Resolved channel value.
    :return: ``None`` for zero, else the original value.
    """
    if value == 0.0:
        return None
    else:
        return value


def _get_injection_result_index(device_name: str,
                                fallback_index: int,
                                lookup: dict[str, int]) -> int:
    """
    Resolve one device result index, preferring the engine-provided name mapping.

    :param device_name: Device name to look up.
    :param fallback_index: Local device order fallback.
    :param lookup: Result name lookup.
    :return: Resolved result index.
    """
    normalized_name: str = str(device_name).strip()

    if normalized_name:
        return lookup.get(normalized_name, fallback_index)
    else:
        return fallback_index


def _get_branch_result_index(branch_index: int,
                             phase_index: int,
                             values: Vec | CxVec | None,
                             is_three_phase: bool) -> int:
    """
    Resolve the right index for branch-like result arrays.

    Three-phase flows are flattened per phase, but some companion arrays such as
    transformer taps are still stored once per branch.
    """
    if values is None or not is_three_phase:
        return branch_index

    if len(values) % 3 == 0 and len(values) > branch_index:
        branch_count = len(values) // 3
        if branch_count > branch_index:
            return 3 * branch_index + phase_index

    return branch_index


def _has_single_phase_explicit_injection_results(gen_p: Vec | None,
                                                 gen_q: Vec | None,
                                                 battery_p: Vec | None,
                                                 battery_q: Vec | None,
                                                 shunt_q: Vec | None) -> bool:
    """
    Tell whether the active study exported explicit single-phase injection results.

    :param gen_p: Generator active powers.
    :param gen_q: Generator reactive powers.
    :param battery_p: Battery active powers.
    :param battery_q: Battery reactive powers.
    :param shunt_q: Shunt-like reactive powers.
    :return: ``True`` when at least one explicit injection result channel is present.
    """
    # Dynamic and fallback colouring paths can reuse ``colour_results()``
    # without providing any per-device injection arrays. In those cases the
    # GUI must clear stale overlays and stop, otherwise profile-backed
    # setpoints get painted as if they were simulation results.
    if gen_p is not None or gen_q is not None:
        return True
    else:
        pass

    if battery_p is not None or battery_q is not None:
        return True
    else:
        pass

    if shunt_q is not None:
        return True
    else:
        return False


def _has_three_phase_explicit_injection_results(gen_q_a: Vec | None,
                                                gen_q_b: Vec | None,
                                                gen_q_c: Vec | None,
                                                battery_q_a: Vec | None,
                                                battery_q_b: Vec | None,
                                                battery_q_c: Vec | None,
                                                shunt_q_a: Vec | None,
                                                shunt_q_b: Vec | None,
                                                shunt_q_c: Vec | None) -> bool:
    """
    Tell whether the active study exported explicit three-phase injection results.

    :param gen_q_a: Generator phase-a reactive powers.
    :param gen_q_b: Generator phase-b reactive powers.
    :param gen_q_c: Generator phase-c reactive powers.
    :param battery_q_a: Battery phase-a reactive powers.
    :param battery_q_b: Battery phase-b reactive powers.
    :param battery_q_c: Battery phase-c reactive powers.
    :param shunt_q_a: Shunt-like phase-a reactive powers.
    :param shunt_q_b: Shunt-like phase-b reactive powers.
    :param shunt_q_c: Shunt-like phase-c reactive powers.
    :return: ``True`` when at least one explicit 3-phase injection result channel is present.
    """
    if gen_q_a is not None or gen_q_b is not None or gen_q_c is not None:
        return True
    else:
        pass

    if battery_q_a is not None or battery_q_b is not None or battery_q_c is not None:
        return True
    else:
        pass

    if shunt_q_a is not None or shunt_q_b is not None or shunt_q_c is not None:
        return True
    else:
        return False


def _get_injection_result_color(graphic_object: InjectionTemplateGraphicItem) -> QColor:
    """
    Get the result overlay color for an injection graphic.

    :param graphic_object: Injection graphic item.
    :return: Overlay color.
    """
    parent_graphic = graphic_object.parent
    color: QColor = ACTIVE['color']

    # Use the host bus color when available so the overlay remains visually tied to the node state.
    if isinstance(parent_graphic, BusGraphicItem):
        if parent_graphic.tile is None:
            color = parent_graphic.terminal.brush().color()
        else:
            color = parent_graphic.tile.brush().color()
    else:
        pass

    return color


def _get_optional_result_value(values: Vec | None,
                               index: int) -> float | None:
    """
    Read one optional result channel safely.

    :param values: Optional result vector.
    :param index: Requested index.
    :return: Float value when present, else ``None``.
    """
    if values is not None and index < len(values):
        return float(values[index])
    else:
        return None


def _apply_single_phase_injection_result(graphic_object: InjectionTemplateGraphicItem,
                                         device_name: str,
                                         tooltip_title: str,
                                         p_value: float | None,
                                         q_value: float | None) -> None:
    """
    Apply a single-phase result badge to an injection graphic.

    :param graphic_object: Injection graphic item.
    :param device_name: Injection device name.
    :param tooltip_title: Tooltip title.
    :param p_value: Active power value.
    :param q_value: Reactive power value.
    :return: ``None``.
    """
    if p_value is None and q_value is None:
        pass
    else:
        color: QColor = _get_injection_result_color(graphic_object=graphic_object)
        lines: list[str] = list()

        # Only show channels that are present in the resolved result for this device.
        if p_value is None:
            pass
        else:
            lines.append(f"P {p_value:+.1f} MW")

        if q_value is None:
            pass
        else:
            lines.append(f"Q {q_value:+.1f} MVAr")

        tooltip_lines: list[str] = [device_name, tooltip_title]
        tooltip_lines.extend(lines)
        graphic_object.set_result_visuals(lines=lines,
                                          tooltip="\n".join(tooltip_lines),
                                          color=color)


class SchematicWidget(BaseDiagramWidget):
    """
    This is the bus-branch editor

    Structure:

    {SchematicWidget: BaseDiagramWidget}
     |
      - .editor_graphics_view {QGraphicsView} (Handles the drag and drop)
     |
      - .diagram_scene {SchematicScene: QGraphicsScene}
     |
      - .circuit {MultiCircuit} (Calculation engine)
     |
      - .diagram {SchematicDiagram} records the DB objects and their position to load and save diagrams
     |
      - .graphics_manager {GraphicsManager} records the DB objects and their diagram widgets

    The graphic objects need to call the API objects and functions inside the MultiCircuit instance.
    To do this the graphic objects call "parent.circuit.<function or object>"
    """

    ui: Ui_SchematicWidget
    diagram: SchematicDiagram

    def __init__(self,
                 gui: VeraGridMainGUI,
                 diagram: SchematicDiagram,
                 default_bus_voltage: float = 10.0,
                 time_index: Union[None, int] = None):
        """
        Creates the Diagram Editor (DiagramEditorWidget)
        :param diagram: SchematicDiagram to use (optional)
        :param default_bus_voltage: Default bus voltages (kV)
        :param time_index: time index to represent
        """

        BaseDiagramWidget.__init__(self,
                                   gui=gui,
                                   diagram=diagram,
                                   library_model=SchematicLibraryModel(),
                                   ui=Ui_SchematicWidget(),
                                   time_index=time_index)

        # create all the schematic objects and replace the existing ones
        self.diagram_scene = SchematicScene(parent=self)  # scene to add to the QGraphicsView

        # add the actual editor
        self.editor_graphics_view = CustomGraphicsView(self.diagram_scene, parent=self)
        self.register_video_time_label_canvas(view=self.editor_graphics_view)

        # override events
        self.editor_graphics_view.dragEnterEvent = self.graphicsDragEnterEvent
        self.editor_graphics_view.dragMoveEvent = self.graphicsDragMoveEvent
        self.editor_graphics_view.dragLeaveEvent = self.graphicsDragLeaveEvent
        self.editor_graphics_view.dropEvent = self.graphicsDropEvent
        self.editor_graphics_view.wheelEvent = self.graphicsWheelEvent
        self.editor_graphics_view.keyPressEvent = self.graphicsKeyPressEvent

        # Scope diagram commands to the schematic canvas.
        center_shortcut: QShortcut = QShortcut(QKeySequence("Ctrl+E"), self.editor_graphics_view)
        center_shortcut.setContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
        center_shortcut.activated.connect(self.center_view)

        zoom_in_shortcut: QShortcut = QShortcut(QKeySequence("Ctrl++"), self.editor_graphics_view)
        zoom_in_shortcut.setContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
        zoom_in_shortcut.activated.connect(self.zoom_in)

        zoom_out_shortcut: QShortcut = QShortcut(QKeySequence("Ctrl+-"), self.editor_graphics_view)
        zoom_out_shortcut.setContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
        zoom_out_shortcut.activated.connect(self.zoom_out)

        expand_shortcut: QShortcut = QShortcut(QKeySequence("Ctrl+Shift++"), self.editor_graphics_view)
        expand_shortcut.setContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
        expand_shortcut.activated.connect(self.expand_and_center_nodes)

        shrink_shortcut: QShortcut = QShortcut(QKeySequence("Ctrl+Shift+-"), self.editor_graphics_view)
        shrink_shortcut.setContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
        shrink_shortcut.activated.connect(self.shrink_and_center_nodes)

        group_shortcut: QShortcut = QShortcut(QKeySequence("Ctrl+G"), self.editor_graphics_view)
        group_shortcut.setContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
        group_shortcut.activated.connect(self.group_selected_buses)

        ungroup_shortcut: QShortcut = QShortcut(QKeySequence("Ctrl+Shift+G"), self.editor_graphics_view)
        ungroup_shortcut.setContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
        ungroup_shortcut.activated.connect(self.ungroup_all_groups)

        select_all_shortcut: QShortcut = QShortcut(QKeySequence("Ctrl+A"), self.editor_graphics_view)
        select_all_shortcut.setContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
        select_all_shortcut.activated.connect(self.select_all_diagram_items)

        layout_shortcut: QShortcut = QShortcut(QKeySequence("Ctrl+L"), self.editor_graphics_view)
        layout_shortcut.setContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
        layout_shortcut.activated.connect(self.run_automatic_layout)

        # Designer owns the toolbar and the layout; the editor supplies its live canvas.
        self.schematic_toolbar: QToolBar = self.ui.schematicToolbar
        self.ui.view_layout.addWidget(self.editor_graphics_view)
        self.orthogonal_grid_action: QAction = self.ui.action_grid
        self.orthogonal_grid_action.setChecked(self.diagram.orthogonal_grid_enabled)
        self.object_colours_action: QAction = self.ui.action_colors
        self.object_colours_action.setChecked(self.diagram.use_api_colors)
        self.ui.action_settings.triggered.connect(self.show_settings)
        self.ui.action_grid.toggled.connect(self.set_orthogonal_grid_enabled)
        self.ui.action_colors.toggled.connect(self.set_use_object_colours)
        self.ui.action_zoom_in.triggered.connect(self.zoom_in)
        self.ui.action_zoom_out.triggered.connect(self.zoom_out)
        self.ui.action_center.triggered.connect(self.center_view)
        self.ui.action_expand.triggered.connect(self.expand_and_center_nodes)
        self.ui.action_shrink.triggered.connect(self.shrink_and_center_nodes)
        self.ui.action_layout.triggered.connect(self.run_automatic_layout)
        self.ui.action_rotate.triggered.connect(self.rotate_diagram)
        self.ui.action_geography.triggered.connect(self.set_xy_from_lat_lon)
        self.ui.action_repair.triggered.connect(self.repair_diagram)
        self.ui.action_auto_group.triggered.connect(self.automatically_group_buses)
        self.ui.action_ungroup.triggered.connect(self.ungroup_all_groups)
        self.ui.action_reticular.triggered.connect(self.set_reticular_branch_style)
        self.ui.action_straight.triggered.connect(self.set_straight_branch_style)
        self.ui.action_show_tags.triggered.connect(self.enable_all_results_tags)
        self.ui.action_hide_tags.triggered.connect(self.disable_all_results_tags)
        self.ui.action_color_buses.triggered.connect(self.color_buses_by)
        self.ui.action_color_lines.triggered.connect(self.color_lines_by)
        self.ui.action_select_buses.triggered.connect(self.select_buses_by)
        self.ui.action_clear.triggered.connect(self.clear_big_bus_markers)
        self.ui.action_picture.triggered.connect(self.show_picture_settings)
        self.ui.action_video.triggered.connect(self.show_video_settings)
        self.geometry_menu_button: QToolButton = gf.create_menu_button(
            self, self.schematic_toolbar, self.ui.action_rotate, [self.ui.action_rotate, self.ui.action_geography, self.ui.action_repair])
        self.geometry_menu_button.setIconSize(self.schematic_toolbar.iconSize())
        self.grouping_menu_button: QToolButton = gf.create_menu_button(
            self, self.schematic_toolbar, self.ui.action_auto_group, [self.ui.action_auto_group, self.ui.action_ungroup])
        self.grouping_menu_button.setIconSize(self.schematic_toolbar.iconSize())
        self.branches_menu_button: QToolButton = gf.create_menu_button(
            self, self.schematic_toolbar, self.ui.action_reticular, [self.ui.action_reticular, self.ui.action_straight])
        self.branches_menu_button.setIconSize(self.schematic_toolbar.iconSize())
        self.tags_menu_button: QToolButton = gf.create_menu_button(
            self, self.schematic_toolbar, self.ui.action_show_tags, [self.ui.action_show_tags, self.ui.action_hide_tags])
        self.tags_menu_button.setIconSize(self.schematic_toolbar.iconSize())
        self.colour_select_button: QToolButton = gf.create_menu_button(
            self, self.schematic_toolbar, self.ui.action_color_buses, [self.ui.action_color_buses, self.ui.action_color_lines, self.ui.action_select_buses])
        self.colour_select_button.setIconSize(self.schematic_toolbar.iconSize())
        self.export_menu_button: QToolButton = gf.create_menu_button(
            self, self.schematic_toolbar, self.ui.action_picture, [self.ui.action_picture, self.ui.action_video])
        self.export_menu_button.setIconSize(self.schematic_toolbar.iconSize())
        self.setStretchFactor(0, 0)
        self.setStretchFactor(1, 2000)

        # Replace the default library view with the searchable, collapsible icon-grid palette
        legacy_library_view = self.library_view
        self.frame1_layout.removeWidget(legacy_library_view)
        legacy_library_view.setVisible(False)
        legacy_library_view.deleteLater()
        self.library_view = SchematicPaletteWidget(library_model=self.library_model, parent=self.frame1)
        self.frame1_layout.addWidget(self.library_view)

        # default_bus_voltage (kV)
        self.default_bus_voltage = default_bus_voltage

        # nodes distance "explosion" factor
        self.expand_factor = 1.1

        # Scale the view / do the zoom
        self.scale_factor = 1.15  # 1.15
        self.zoom_angle_step: float = 120.0
        self.zoom_pixel_step: float = 240.0
        self.zoom_max_event_steps: float = 1.0

        # Zoom indicator
        self._zoom = 0

        # line drawing vars
        self.started_branch: Union[LineGraphicTemplateItem, None] = None
        self.setMouseTracking(True)
        self.startPos = QPoint()
        self.newCenterPos = QPoint()
        self.displacement = QPoint()
        self.startPos: Union[QPoint, None] = None

        # for vicinity diagram purposes
        self.root_bus: Union[Bus, None] = None

        # for graphics dev purposes
        # self.pos_label = QGraphicsTextItem()
        # self.add_to_scene(self.pos_label)
        self._needs_post_show_branch_refresh: bool = False
        self._branch_refresh_scheduled: bool = False
        self._is_loading_diagram: bool = False
        self._pending_branch_device_type: Union[DeviceType, None] = None
        self._is_batch_refreshing_branches: bool = False
        self._saved_viewport_update_mode: QGraphicsView.ViewportUpdateMode | None = None
        self._settings_window: DiagramSettingsWindow | None = None
        self._layout_settings_window: LayoutSettingsWindow | None = None
        self._group_graphics: Dict[str, DiagramGroupGraphic] = dict()
        self._group_branches: Dict[str, set[LineGraphicTemplateItem]] = dict()
        self._group_nodes: Dict[
            str, list[Transformer3WGraphicItem | TransformerNWGraphicItem | VscGraphicItem3Term]] = dict()
        self._virtual_node_graphics: Dict[str, VirtualNodeGraphic] = dict()
        self._overview_connections: list[tuple[QGraphicsItem, QGraphicsItem, QGraphicsLineItem, float]] = list()
        self._overview_connection_branches: Dict[str, list[QGraphicsLineItem]] = dict()

        if diagram is not None:
            self.draw()

        # -------------------------------------------------------------------------------------------------
        # Note: Do not declare any variable beyond here, as it may not be considered if draw is called :/

    def populate_diagram_context_menu(self, menu: QMenu) -> None:
        """
        Add schematic-specific commands to the diagram canvas context menu.

        :param menu: Context menu owned by this schematic widget.
        :return: None.
        """
        gf.add_menu_entry(menu=menu, text=self.tr("New schematic from selection"),
                          icon_path=":/Icons/icons/schematic.png",
                          function_ptr=self.new_schematic_from_selection)
        gf.add_menu_entry(menu=menu, text=self.tr("Group selected buses"),
                          icon_path=":/Icons/icons/schematic_group.png",
                          function_ptr=self.group_selected_buses)
        gf.add_menu_entry(menu=menu, text=self.tr("Correct buses location"),
                          icon_path=":/Icons/icons/move_bus.png",
                          function_ptr=self.correct_selected_buses_location)
        gf.add_menu_entry(menu=menu, text=self.tr("Delete selected"),
                          icon_path=":/Icons/icons/delete_schematic.png",
                          function_ptr=self.delete_selected_from_context)
        menu.addSeparator()
        gf.add_menu_entry(menu=menu, text=self.tr("Consolidate coordinates"),
                          icon_path=":/Icons/icons/assign_to_profile.png",
                          function_ptr=self.gui.diagrams_tab.consolidate_diagram_coordinates)

    def color_buses_by(self) -> None:
        """Choose bus colors for this schematic.

        :return: None.
        """
        circuit: MultiCircuit = self.circuit
        diagram: SchematicDiagram = self.diagram
        dialog: ListSelectWindow = ListSelectWindow(title='Select association',
                                                    elements=['area', 'zone', 'country', 'substation', 'voltage level'],
                                                    parent=self)
        dialog.setModal(True)
        try:
            exec_dialog_safely(dialog=dialog)
            selected: str | None = dialog.selected_object if is_dialog_available(dialog) else None
        finally:
            delete_dialog_safely(dialog=dialog)
        if not is_dialog_available(self) or not is_dialog_available(self.gui) or self.circuit is not circuit or self.diagram is not diagram or selected is None:
            return
        elif selected == 'voltage level':
            self.colour_by_voltage(colour_buses=True, colour_lines=False)
        else:
            changed: bool = False
            for index, bus, graphic in self.get_buses():
                if selected == 'area':
                    color: str | None = bus.area.color if bus.area is not None else None
                elif selected == 'zone':
                    color = bus.zone.color if bus.zone is not None else None
                elif selected == 'country':
                    color = bus.country.color if bus.country is not None else None
                elif selected == 'substation':
                    color = bus.substation.color if bus.substation is not None else None
                else:
                    color = None
                if color is not None:
                    graphic.color = QBrush(QColor(color))
                    graphic.set_tile_color(graphic.color)
                    changed = True
                else:
                    pass
            if not changed:
                self.gui.show_warning_toast(f"Nothing coloured, check the buses {selected} property.")
            else:
                pass

    def color_lines_by(self) -> None:
        """Choose line colors for this schematic.

        :return: None.
        """
        circuit: MultiCircuit = self.circuit
        diagram: SchematicDiagram = self.diagram
        dialog: ListSelectWindow = ListSelectWindow(title='Color lines by', elements=['voltage level'], parent=self)
        dialog.setModal(True)
        try:
            exec_dialog_safely(dialog=dialog)
            selected: str | None = dialog.selected_object if is_dialog_available(dialog) else None
        finally:
            delete_dialog_safely(dialog=dialog)
        if is_dialog_available(self) and is_dialog_available(self.gui) and self.circuit is circuit and self.diagram is diagram and selected == 'voltage level':
            self.colour_by_voltage(colour_buses=False, colour_lines=True)
        else:
            pass

    def select_buses_by(self) -> None:
        """Select buses by association in this schematic.

        :return: None.
        """
        self.gui.diagrams_tab.select_buses_by(diagram_widget=self)

    def sync_schematic_toggles(self) -> None:
        """Synchronize both toolbar and open settings with the current diagram.

        :return: None.
        """
        with QSignalBlocker(self.orthogonal_grid_action):
            self.orthogonal_grid_action.setChecked(self.diagram.orthogonal_grid_enabled)
        with QSignalBlocker(self.object_colours_action):
            self.object_colours_action.setChecked(self.diagram.use_api_colors)
        if is_dialog_available(self._settings_window):
            with QSignalBlocker(self._settings_window.ui.gridSpacingSpinBox):
                self._settings_window.ui.gridSpacingSpinBox.setValue(self.diagram.orthogonal_grid_spacing)
        else:
            pass

    def set_orthogonal_grid_enabled(self, enabled: bool) -> None:
        """Set grid visibility and snapping for this schematic.

        :param enabled: Whether the grid and snapping are enabled.
        :return: None.
        """
        self.diagram.orthogonal_grid_enabled = enabled
        self.sync_schematic_toggles()
        self.diagram_scene.update()

    def set_use_object_colours(self, enabled: bool) -> None:
        """Set whether the schematic uses stored device colours.

        :param enabled: Whether to use device colours.
        :return: None.
        """
        self.diagram.use_api_colors = enabled
        self.sync_schematic_toggles()
        self.recolour_mode()

    def set_data(self, diagram: SchematicDiagram) -> None:
        """Replace the displayed diagram and refresh its toolbar state.

        :param diagram: Schematic to display.
        :return: None.
        """
        super().set_data(diagram)
        self.sync_schematic_toggles()

    def show_settings(self) -> None:
        """Open the settings window owned by this schematic editor.

        :return: None.
        """
        if not is_dialog_available(self._settings_window):
            self._settings_window = DiagramSettingsWindow(editor=self)
        else:
            pass
        self._settings_window.show()
        self._settings_window.raise_()
        self._settings_window.activateWindow()

    def new_schematic_from_selection(self) -> None:
        """Create and register a schematic containing this schematic's selected devices."""
        diagram: SchematicDiagram = self.create_schematic_from_selection()
        self.open_new_schematic(diagram)

    def open_new_schematic(self, diagram: SchematicDiagram) -> None:
        """
        Open and register a newly created schematic.

        :param diagram: Diagram to add to the project.
        """
        diagram_widget: SchematicWidget = SchematicWidget(
            gui=self.gui,
            diagram=diagram,
            default_bus_voltage=self.default_bus_voltage,
            time_index=self.get_time_index(),
        )
        self.gui.diagrams_tab.add_diagram_widget_and_diagram(diagram_widget=diagram_widget, diagram=diagram)
        self.gui.diagrams_tab.set_diagrams_list_view()

    def new_schematic_from_group(self, group: DiagramGroup) -> None:
        """
        Open a separate schematic containing the group's internal equipment.

        :param group: Group to copy.
        """
        self.open_new_schematic(self.create_schematic_from_group(group))

    def create_schematic_from_group(self, group: DiagramGroup) -> SchematicDiagram:
        """
        Copy the group's expanded layout into a separate diagram.

        :param group: Collapsed group to copy.
        :return: Independent schematic containing the group's internal devices.
        """
        # Populate this group's graphics before copying its detailed layout.
        if self.diagram.grouped_overview and group.collapsed:
            self.draw_grouped_overview(materialize_group=group, materialize_descendants=True)
        else:
            pass
        diagram: SchematicDiagram = SchematicDiagram(name=group.name)
        dx: float = group.x - group.anchor_x
        dy: float = group.y - group.anchor_y
        members: set[str] = self.diagram.get_group_bus_ids(group)
        children: Dict[str, DiagramGroup] = {child.idtag: child for child in self.diagram.groups
                                             if child.idtag in group.child_group_ids}
        child_by_bus: Dict[str, str] = dict()
        for child in children.values():
            for bus_id in self.diagram.get_group_bus_ids(child):
                child_by_bus[bus_id] = child.idtag
        child_by_node: Dict[QGraphicsItem, str] = dict()
        for node in self._group_nodes.get(group.idtag, list()):
            owners: set[str] = set()
            for connection in node.get_associated_widgets():
                if isinstance(connection, LineGraphicTemplateItem):
                    from_owner = connection.get_terminal_from_parent()
                    to_owner = connection.get_terminal_to_parent()
                    bus_owner = from_owner if isinstance(from_owner, BusGraphicItem) else to_owner
                    if isinstance(bus_owner, BusGraphicItem):
                        owners.add(child_by_bus.get(bus_owner.api_object.idtag, ''))
                    else:
                        pass
                else:
                    pass
            if len(owners) == 1 and '' not in owners:
                child_by_node[node] = next(iter(owners))
            else:
                pass

        # Copy member geometry and injection routes without changing the original diagram.
        for _, bus, graphic in self.get_buses():
            if bus.idtag in members:
                location: GraphicLocation | None = self.diagram.query_point(bus)
                bus_dx: float = 0.0 if bus.idtag in child_by_bus else dx
                bus_dy: float = 0.0 if bus.idtag in child_by_bus else dy
                if location is not None:
                    copied_location: GraphicLocation = location.copy()
                    copied_location.x += bus_dx
                    copied_location.y += bus_dy
                    diagram.set_point(device=bus, location=copied_location)
                else:
                    pass
                for child in graphic.get_associated_shunt_graphics():
                    child_location: GraphicLocation | None = self.diagram.query_point(child.api_object)
                    if child_location is not None:
                        copied_location = child_location.copy()
                        copied_location.x += bus_dx
                        copied_location.y += bus_dy
                        diagram.set_point(device=child.api_object, location=copied_location)
                        dock: Dict[str, Any] = diagram.get_dock(child.api_object)
                        nexus_points: Any = dock.get('nexus_route_points', None)
                        if isinstance(nexus_points, list) and nexus_points:
                            dock['nexus_route_points'] = [(point[0] + bus_dx, point[1] + bus_dy) for point in
                                                          nexus_points]
                            diagram.set_dock(child.api_object, dock)
                        else:
                            pass
                    else:
                        pass
            else:
                pass

        # Multi-terminal devices are internal only when all their terminals belong to this group.
        for node in self._group_nodes.get(group.idtag, list()):
            node_location: GraphicLocation | None = self.diagram.query_point(node.api_object)
            if node_location is not None:
                node_dx: float = 0.0 if node in child_by_node else dx
                node_dy: float = 0.0 if node in child_by_node else dy
                copied_location = node_location.copy()
                copied_location.x += node_dx
                copied_location.y += node_dy
                if isinstance(node, VscGraphicItem3Term):
                    connections: Any = copied_location.layout_metadata.get('vsc_terminal_connections', None)
                    if isinstance(connections, dict):
                        for connection in connections.values():
                            if isinstance(connection, dict) and isinstance(connection.get('points', None), list):
                                connection['points'] = [(point[0] + node_dx, point[1] + node_dy) for point in
                                                        connection['points']]
                            else:
                                pass
                    else:
                        pass
                else:
                    pass
                diagram.set_point(device=node.api_object, location=copied_location)
            else:
                pass

        # Boundary branches are omitted because their other bus is not in the new diagram.
        for branch in self._group_branches.get(group.idtag, set()):
            if branch.group_from is group and branch.group_to is group and branch.api_object is not None:
                from_owner = branch.get_terminal_from_parent()
                to_owner = branch.get_terminal_to_parent()
                from_child: str | None = child_by_bus.get(from_owner.api_object.idtag, None) if isinstance(from_owner,
                                                                                                           BusGraphicItem) else child_by_node.get(
                    from_owner, None)
                to_child: str | None = child_by_bus.get(to_owner.api_object.idtag, None) if isinstance(to_owner,
                                                                                                       BusGraphicItem) else child_by_node.get(
                    to_owner, None)
                deferred: bool = from_child is not None and from_child == to_child
                branch_location: GraphicLocation | None = self.diagram.query_point(branch.api_object)
                if branch_location is None:
                    branch_location = GraphicLocation(api_object=branch.api_object)
                else:
                    branch_location = branch_location.copy()
                diagram.set_point(device=branch.api_object, location=branch_location)
                points: List[Tuple[float, float]] = diagram.get_branch_route_points(branch.api_object)
                if points and not deferred:
                    diagram.sync_branch_route_points(branch.api_object, [(x + dx, y + dy) for x, y in points])
                else:
                    pass
            else:
                pass
        descendants: set[str] = set(group.child_group_ids)
        pending: List[str] = list(group.child_group_ids)
        groups_by_id: Dict[str, DiagramGroup] = {item.idtag: item for item in self.diagram.groups}
        while pending:
            descendant: DiagramGroup | None = groups_by_id.get(pending.pop(), None)
            if descendant is not None:
                for child_id in descendant.child_group_ids:
                    if child_id not in descendants:
                        descendants.add(child_id)
                        pending.append(child_id)
                    else:
                        pass
            else:
                pass
        remaining: List[DiagramGroup] = [item.copy() for item in self.diagram.groups if item.idtag in descendants]
        while remaining:
            previous_count: int = len(remaining)
            for child in list(remaining):
                if diagram.add_group(child):
                    if child.idtag in children:
                        child.x += dx
                        child.y += dy
                    else:
                        pass
                    remaining.remove(child)
                else:
                    pass
            if len(remaining) == previous_count:
                break
            else:
                pass
        # Preserve stored branch styling and routes when adding the group's boundary.
        existing_branch_ids: set[str] = {location.api_object.idtag for points in diagram.data.values()
                                         for location in points.locations.values()
                                         if isinstance(location.api_object, BranchParent)}
        diagram.add_boundary_branches(circuit=self.circuit)
        for branch_list in self.circuit.get_branch_lists(add_vsc=True, add_hvdc=True, add_switch=True):
            for branch in branch_list:
                if branch.idtag not in existing_branch_ids and diagram.query_point(branch) is not None:
                    source_location: GraphicLocation | None = self.diagram.query_point(branch)
                    if source_location is not None:
                        diagram.set_point(branch, source_location.copy())
                    else:
                        pass
                else:
                    pass
        # External buses already represented by a collapsed group share one endpoint.
        parents: Dict[str, DiagramGroup] = {child_id: parent for parent in self.diagram.groups
                                            for child_id in parent.child_group_ids}
        external_owners: Dict[str, DiagramGroup] = dict()
        for source_group in self.diagram.groups:
            owner: DiagramGroup | None = None
            current: DiagramGroup | None = source_group
            seen: set[str] = set()
            while current is not None and current.idtag not in seen:
                seen.add(current.idtag)
                if current.collapsed:
                    owner = current
                else:
                    pass
                current = parents.get(current.idtag, None)
            if owner is not None:
                for bus_id in source_group.bus_ids:
                    if bus_id not in members:
                        external_owners[bus_id] = owner
                    else:
                        pass
            else:
                pass
        grouped_external: Dict[str, set[str]] = dict()
        grouped_owners: Dict[str, DiagramGroup] = dict()
        grouped_anchors: Dict[str, GraphicLocation] = dict()
        for branch_list in self.circuit.get_branch_lists(add_vsc=True, add_hvdc=True, add_switch=True):
            for branch in branch_list:
                if diagram.query_point(branch) is not None:
                    branch_buses: list[Bus | None] = [branch.bus_from, branch.bus_to]
                    if isinstance(branch, (VSC, LCC)) and branch.is_3term():
                        branch_buses.append(branch.bus_dc_n)
                    else:
                        pass
                    anchor: GraphicLocation | None = None
                    for branch_bus in branch_buses:
                        if branch_bus is not None:
                            candidate: GraphicLocation | None = diagram.query_point(branch_bus)
                            if isinstance(candidate, GraphicLocation):
                                anchor = candidate
                            else:
                                pass
                        else:
                            pass
                    for bus in branch_buses:
                        if bus is not None and diagram.query_point(bus) is None:
                            owner = external_owners.get(bus.idtag, None)
                            if owner is not None and anchor is not None:
                                if owner.idtag not in grouped_external:
                                    grouped_external[owner.idtag] = set()
                                    grouped_owners[owner.idtag] = owner
                                    grouped_anchors[owner.idtag] = anchor
                                else:
                                    pass
                                grouped_external[owner.idtag].add(bus.idtag)
                            else:
                                pass
                        else:
                            pass
                else:
                    pass
        for index, (owner_id, bus_ids) in enumerate(grouped_external.items()):
            owner = grouped_owners[owner_id]
            anchor = grouped_anchors[owner_id]
            diagram.add_virtual_node(DiagramVirtualNode(name=owner.name, bus_ids=sorted(bus_ids),
                                                        x=anchor.x + 300.0 * math.cos(index * 2.4),
                                                        y=anchor.y + 300.0 * math.sin(index * 2.4),
                                                        target_diagram_id=self.diagram.idtag,
                                                        target_group_id=owner.idtag))
        diagram.ensure_virtual_nodes()
        return diagram

    def expand_and_center_nodes(self) -> None:
        """Expand schematic node distances and recenter the resulting view."""
        self.expand_node_distances()
        self.center_nodes()

    def shrink_and_center_nodes(self) -> None:
        """Shrink schematic node distances and recenter the resulting view."""
        self.shrink_node_distances()
        self.center_nodes()

    def run_automatic_layout(self) -> None:
        """Open the automatic-layout controls for this schematic.

        :return: None.
        """
        if not is_dialog_available(self._layout_settings_window):
            self._layout_settings_window = LayoutSettingsWindow(editor=self)
        else:
            pass
        self._layout_settings_window.show()
        self._layout_settings_window.raise_()
        self._layout_settings_window.activateWindow()

    def correct_selected_buses_location(self) -> None:
        """Move the selected buses toward their neighbours when a selection exists."""
        selected_buses: List[Tuple[int, Bus, BusGraphicItem | None]] = self.get_selected_buses()
        if len(selected_buses) > 0:
            self.try_to_fix_buses_location(buses_selection=selected_buses)
        else:
            info_msg(self.tr("Choose some elements from the schematic"), self.tr("Fix buses locations"))

    def repair_diagram(self) -> None:
        """Repair legacy manual injection locations and report the repair count."""
        repaired_count: int = self.repair_suspicious_injection_positions()
        self.gui.show_info_toast(f"Repaired {repaired_count} suspicious injection positions")

    def rotate_diagram(self) -> None:
        """Prompt for a rotation angle and apply it to this schematic."""
        diagram: SchematicDiagram = self.diagram
        dialogue: InputNumberDialogue = InputNumberDialogue(min_value=-180, max_value=180,
                                                            default_value=-90, is_int=False,
                                                            title=self.tr("Rotate diagram"),
                                                            text=self.tr("Rotation angle (degrees)"))
        if (exec_dialog_safely(dialog=dialogue) and is_dialog_available(self)
                and is_dialog_available(dialogue) and self.diagram is diagram):
            self.rotate(angle_degrees=dialogue.value)
        else:
            pass

    def set_reticular_branch_style(self) -> None:
        """Apply reticular auto-routing to every schematic branch."""
        self.set_all_branch_drawing_styles(SchematicAutoRouteStyle.RETICULAR)

    def set_straight_branch_style(self) -> None:
        """Apply straight auto-routing to every schematic branch."""
        self.set_all_branch_drawing_styles(SchematicAutoRouteStyle.STRAIGHT)

    def snap_scene_position(self, position: QPointF) -> QPointF:
        """Apply this schematic's optional grid to a scene coordinate.

        :param position: Requested position in scene coordinates.
        :return: Grid position, or the original position when snapping is disabled.
        """
        if self.diagram.orthogonal_grid_enabled:
            spacing: float = self.diagram.orthogonal_grid_spacing
            return QPointF(round(position.x() / spacing) * spacing, round(position.y() / spacing) * spacing)
        else:
            return position

    def snap_route_segment_delta(self, points: list[tuple[float, float]],
                                 segment_index: int, delta: QPointF) -> QPointF:
        """Snap a segment's draggable midpoint while preserving its shape.

        :param points: Route coordinates at the start of the drag.
        :param segment_index: Index of the segment being moved.
        :param delta: Requested scene-coordinate displacement.
        :return: Displacement placing the segment marker on the grid.
        """
        if self.diagram.orthogonal_grid_enabled and 0 <= segment_index < len(points) - 1:
            start: tuple[float, float] = points[segment_index]
            end: tuple[float, float] = points[segment_index + 1]
            origin: QPointF = QPointF((start[0] + end[0]) * 0.5, (start[1] + end[1]) * 0.5)
            return self.snap_scene_position(origin + delta) - origin
        else:
            return delta

    def select_all_diagram_items(self) -> None:
        """Select all selectable items in the schematic scene.

        :return: None.
        """
        # The selection area covers off-screen items as well as the viewport.
        path: QPainterPath = QPainterPath()
        path.addRect(self.diagram_scene.itemsBoundingRect())
        self.diagram_scene.setSelectionArea(path)

    def center_view(self) -> None:
        """Center the selected buses, or the complete schematic when none are selected."""
        selected_buses: List[Tuple[int, Bus, BusGraphicItem | None]] = self.get_selected_buses()
        buses: List[Bus] = [bus for _, bus, _ in selected_buses]
        if len(buses) > 0:
            self.center_nodes(elements=buses)
        else:
            self.center_nodes(elements=None)

    def set_xy_from_lat_lon(self) -> None:
        """Set schematic coordinates from bus geographical coordinates after user confirmation."""
        if self.circuit.valid_for_simulation():
            circuit: MultiCircuit = self.circuit
            diagram: SchematicDiagram = self.diagram
            confirmed: bool = yes_no_question(
                text=self.tr("All buses will be positioned to a 2D plane projection of their latitude and longitude. "
                             "This updates the current diagram and the stored bus x, y, so diagrams created afterwards "
                             "use the new positions. Are you sure of this?"),
                parent=self,
            )
            if confirmed and is_dialog_available(self) and self.circuit is circuit and self.diagram is diagram:
                self.fill_xy_from_lat_lon(destructive=True)
                self.center_nodes()
            else:
                pass
        else:
            self.gui.show_warning_toast(self.tr("The circuit is not valid for simulation."))

    def _find_bus_graphic_at_scene_pos(self, scene_pos: QPointF) -> Union[BusGraphicItem, None]:
        """
        Find the BusGraphicItem under a scene coordinate, including its child items.

        :param scene_pos: Position in schematic scene coordinates.
        :return: Matching BusGraphicItem or None if no bus is under the position.
        """
        scene_items: List[QGraphicsItem] = self.diagram_scene.items(scene_pos)
        item: QGraphicsItem
        for item in scene_items:
            current: Union[QGraphicsItem, None] = item
            while current is not None:
                if isinstance(current, BusGraphicItem):
                    return current
                else:
                    current = current.parentItem()
        return None

    def _find_fluid_node_graphic_at_scene_pos(self, scene_pos: QPointF) -> Union[FluidNodeGraphicItem, None]:
        """
        Find the FluidNodeGraphicItem under a scene coordinate, including its child items.

        :param scene_pos: Position in schematic scene coordinates.
        :return: Matching FluidNodeGraphicItem or None if no fluid node is under the position.
        """
        scene_items: List[QGraphicsItem] = self.diagram_scene.items(scene_pos)
        item: QGraphicsItem
        for item in scene_items:
            current: Union[QGraphicsItem, None] = item
            while current is not None:
                if isinstance(current, FluidNodeGraphicItem):
                    return current
                else:
                    current = current.parentItem()
        return None

    def graphicsDragEnterEvent(self, event: QDragEnterEvent) -> None:
        """Show a copy cursor when a library component can be dropped.

        :param event: Drag-enter event from the schematic canvas.
        :return: None.
        """
        if event.mimeData().hasFormat('component/name'):
            self.editor_graphics_view.viewport().setCursor(Qt.CursorShape.DragCopyCursor)
            event.acceptProposedAction()
        else:
            event.ignore()

    def graphicsDragMoveEvent(self, event: QDragMoveEvent) -> None:
        """Update the cursor and drop acceptance while dragging a library component.

        :param event: Drag-move event from the schematic canvas.
        :return: None.
        """
        if event.mimeData().hasFormat('component/name'):
            obj_type: QByteArray = event.mimeData().data('component/name')
            device_type: Union[DeviceType, None]
            variant: str
            device_type, variant = _decode_component_mime_data(raw_data=obj_type)
            is_branch_mode: bool = (variant == "branch")
            scene_pos: QPointF = self.editor_graphics_view.mapToScene(
                int(event.position().x()),
                int(event.position().y()),
            )

            # Bus injections and electrical branches require a bus; fluid items require a fluid node.
            if device_type is not None and (
                _is_bus_injection_device_type(device_type=device_type)
                or (_is_branch_drop_device_type(device_type=device_type, is_branch_mode=is_branch_mode)
                    and device_type != DeviceType.FluidPathDevice)
            ):
                target_bus: Union[BusGraphicItem, None] = self._find_bus_graphic_at_scene_pos(scene_pos=scene_pos)
                if target_bus is not None:
                    self.editor_graphics_view.viewport().setCursor(Qt.CursorShape.DragCopyCursor)
                    event.acceptProposedAction()
                else:
                    self.editor_graphics_view.viewport().setCursor(Qt.CursorShape.ForbiddenCursor)
                    event.ignore()
            elif device_type is not None and (
                _is_fluid_injection_device_type(device_type=device_type)
                or device_type == DeviceType.FluidPathDevice
            ):
                target_fluid: Union[FluidNodeGraphicItem, None] = self._find_fluid_node_graphic_at_scene_pos(scene_pos=scene_pos)
                if target_fluid is not None:
                    self.editor_graphics_view.viewport().setCursor(Qt.CursorShape.DragCopyCursor)
                    event.acceptProposedAction()
                else:
                    self.editor_graphics_view.viewport().setCursor(Qt.CursorShape.ForbiddenCursor)
                    event.ignore()
            else:
                self.editor_graphics_view.viewport().setCursor(Qt.CursorShape.DragCopyCursor)
                event.acceptProposedAction()
        else:
            event.ignore()

    def graphicsDragLeaveEvent(self, event: QDragLeaveEvent) -> None:
        """Restore the regular canvas cursor after a drag leaves it.

        :param event: Drag-leave event from the schematic canvas.
        :return: None.
        """
        self.editor_graphics_view.viewport().unsetCursor()
        event.accept()

    def graphicsDropEvent(self, event: QDropEvent) -> None:
        """
        Create an element
        @param event:
        @return:
        """
        self.editor_graphics_view.viewport().unsetCursor()
        if event.mimeData().hasFormat('component/name'):
            obj_type: QByteArray = event.mimeData().data('component/name')
            device_type: Union[DeviceType, None]
            variant: str
            device_type, variant = _decode_component_mime_data(raw_data=obj_type)
            is_branch_mode: bool = (variant == "branch")

            point0: QPointF = self.editor_graphics_view.mapToScene(
                int(event.position().x()),
                int(event.position().y()),
            )
            x0: float = point0.x()
            y0: float = point0.y()

            # Bus and fluid injections attach directly to the targeted host node rather than the canvas.
            if device_type is not None and _is_bus_injection_device_type(device_type=device_type):
                target_bus: Union[BusGraphicItem, None] = self._find_bus_graphic_at_scene_pos(scene_pos=point0)
                if target_bus is not None:
                    target_bus.add_injection_by_type(device_type=device_type)
                    event.acceptProposedAction()
                else:
                    event.ignore()
                return
            elif device_type is not None and _is_fluid_injection_device_type(device_type=device_type):
                target_fluid: Union[FluidNodeGraphicItem, None] = self._find_fluid_node_graphic_at_scene_pos(scene_pos=point0)
                if target_fluid is not None:
                    target_fluid.add_injection_by_type(device_type=device_type)
                    event.acceptProposedAction()
                else:
                    event.ignore()
                return
            elif device_type is not None and _is_branch_drop_device_type(device_type=device_type, is_branch_mode=is_branch_mode):
                if device_type == DeviceType.FluidPathDevice:
                    target_fluid = self._find_fluid_node_graphic_at_scene_pos(scene_pos=point0)
                    if target_fluid is not None:
                        self._pending_branch_device_type = device_type
                        self.start_connection(port=target_fluid.terminal)
                        self.started_branch.setEndPos(point0)
                        event.acceptProposedAction()
                    else:
                        event.ignore()
                else:
                    target_bus = self._find_bus_graphic_at_scene_pos(scene_pos=point0)
                    if target_bus is not None:
                        self._pending_branch_device_type = device_type
                        self.start_connection(port=target_bus.terminal)
                        self.started_branch.setEndPos(point0)
                        event.acceptProposedAction()
                    else:
                        event.ignore()
                return
            else:
                event.acceptProposedAction()

            if device_type == DeviceType.BusBarDevice:
                obj = Bus(name=f'Bus {self.circuit.get_bus_number()}',
                          Vnom=self.default_bus_voltage,
                          graphic_type=BusGraphicType.BusBar,
                          is_dc=(variant == "dc"))
                graphic_object = self.create_bus_graphics(bus=obj, x=x0, y=y0, h=20, w=80)
                self.circuit.add_bus(obj=obj)

            elif obj_type == self.library_model.get_connectivity_node_mime_data():
                obj = Bus(name=f'Bus {self.circuit.get_bus_number()}', Vnom=self.default_bus_voltage,
                          graphic_type=BusGraphicType.Connectivity)
                graphic_object = self.create_bus_graphics(bus=obj, x=x0, y=y0, h=40, w=40)
                self.circuit.add_bus(obj)

            elif obj_type == self.library_model.get_3w_transformer_mime_data():
                obj = Transformer3W(name=f"Transformer 3W {len(self.circuit.transformers3w)}")
                graphic_object = self.create_transformer_3w_graphics(elm=obj, x=x0, y=y0)
                self.circuit.add_transformer3w(obj)

            elif obj_type == self.library_model.get_nw_transformer_mime_data():
                dlg = InputNumberDialogue(min_value=3,
                                          max_value=20,
                                          default_value=4,
                                          is_int=True,
                                          title=self.tr('NW transformer'),
                                          text=self.tr('Select the number of windings'))
                exec_dialog_safely(dialog=dlg)

                if not dlg.is_accepted:
                    return

                obj = TransformerNW(name=f"Transformer NW {len(self.circuit.transformers_nw)}",
                                    winding_count=dlg.value)
                graphic_object = self.create_transformer_nw_graphics(elm=obj, x=x0, y=y0)
                self.circuit.add_transformer_nw(obj)

            elif obj_type == self.library_model.get_fluid_node_mime_data():
                obj = FluidNode(name=f"Fluid node {self.circuit.get_fluid_nodes_number()}")
                graphic_object = self.create_fluid_node_graphics(node=obj, x=x0, y=y0, h=20, w=80)
                self.circuit.add_fluid_node(obj)

            elif obj_type == self.library_model.get_vsc_mime_data():
                # Create VSC API object
                obj = VSC(name=f'VSC {len(self.circuit.vsc_devices)}')
                graphic_object = self.create_vsc_graphics_3term(elm=obj, x=x0, y=y0)
                self.circuit.add_vsc(obj)

            elif obj_type == self.library_model.get_lcc_mime_data():
                obj = LCC(name=f'LCC {self.circuit.get_lcc_number()}')
                graphic_object = self.create_vsc_graphics_3term(elm=obj, x=x0, y=y0)
                self.circuit.add_lcc(obj)

            else:
                # unrecognized drop
                return

            # add to the scene
            self.add_to_scene(graphic_object=graphic_object)

            # add to the diagram list
            self.update_diagram_element(device=obj,
                                        x=x0,
                                        y=y0,
                                        w=graphic_object.w,
                                        h=graphic_object.h,
                                        r=0,
                                        draw_labels=graphic_object.draw_labels,
                                        graphic_object=graphic_object)
        else:
            event.ignore()

    def refresh_runtime_translations(self) -> None:
        """
        Refresh runtime translations for the diagram toolbox, model, and palette.

        :return: None.
        """
        super().refresh_runtime_translations()
        if isinstance(self.library_view, SchematicPaletteWidget):
            self.library_view.retranslate()
        else:
            pass

    def _query_graphic_of_type(self,
                               elm: ALL_DEV_TYPES | None,
                               graphic_type: type[_GRAPHIC_T]) -> _GRAPHIC_T | None:
        """
        Query one registered graphic and narrow it to the expected widget class.
        """
        graphic_object = self.graphics_manager.query(elm)

        if isinstance(graphic_object, graphic_type):
            return graphic_object
        else:
            return None

    def _get_device_type_graphics(self,
                                  device_type: DeviceType,
                                  graphic_type: type[_GRAPHIC_T]) -> list[_GRAPHIC_T]:
        """
        Return only graphics of the requested widget class for one device type bucket.
        """
        return [
            graphic_object
            for graphic_object in self.graphics_manager.get_device_type_list(device_type)
            if isinstance(graphic_object, graphic_type)
        ]

    def _query_generic_graphic(self, elm: ALL_DEV_TYPES | None) -> GenericDiagramWidget | None:
        return self._query_graphic_of_type(elm=elm, graphic_type=GenericDiagramWidget)

    def _query_bus_graphic(self, bus: Bus | None) -> BusGraphicItem | None:
        return self._query_graphic_of_type(elm=bus, graphic_type=BusGraphicItem)

    def _query_fluid_node_graphic(self, node: FluidNode | None) -> FluidNodeGraphicItem | None:
        return self._query_graphic_of_type(elm=node, graphic_type=FluidNodeGraphicItem)

    def _query_terminal_owner_graphic(self,
                                      elm: Bus | FluidNode | None) -> TERMINAL_OWNER_GRAPHICS | None:
        if isinstance(elm, Bus):
            raw_graphic_object: ALL_GRAPHICS | None = self.graphics_manager.query(elm=elm)
            if isinstance(raw_graphic_object, (BusGraphicItem, FluidNodeGraphicItem)):
                graphic_object: TERMINAL_OWNER_GRAPHICS | None = raw_graphic_object
            else:
                graphic_object = None
        else:
            graphic_object = self._query_fluid_node_graphic(elm)

        return graphic_object

    def _query_line_graphic(self, elm: ALL_DEV_TYPES | None) -> LineGraphicTemplateItem | None:
        return self._query_graphic_of_type(elm=elm, graphic_type=LineGraphicTemplateItem)

    def _query_transformer3w_graphic(self, elm: Transformer3W | None) -> Transformer3WGraphicItem | None:
        return self._query_graphic_of_type(elm=elm, graphic_type=Transformer3WGraphicItem)

    def _query_transformer_nw_graphic(self, elm: TransformerNW | None) -> TransformerNWGraphicItem | None:
        return self._query_graphic_of_type(elm=elm, graphic_type=TransformerNWGraphicItem)

    def _query_vsc_graphic(self, elm: VSC | None) -> VscGraphicItem | None:
        return self._query_graphic_of_type(elm=elm, graphic_type=VscGraphicItem)

    def _query_hvdc_graphic(self, elm: HvdcLine | None) -> HvdcGraphicItem | None:
        return self._query_graphic_of_type(elm=elm, graphic_type=HvdcGraphicItem)

    def _query_fluid_path_graphic(self, elm: FluidPath | None) -> FluidPathGraphicItem | None:
        return self._query_graphic_of_type(elm=elm, graphic_type=FluidPathGraphicItem)

    def _query_injection_graphic(self, elm: INJECTION_DEVICE_TYPES | None) -> InjectionTemplateGraphicItem | None:
        return self._query_graphic_of_type(elm=elm, graphic_type=InjectionTemplateGraphicItem)

    def graphicsWheelEvent(self, event: QWheelEvent) -> None:
        """
        Zoom
        @param event:
        @return:
        """
        self.editor_graphics_view.setTransformationAnchor(QGraphicsView.ViewportAnchor.AnchorUnderMouse)

        zoom_steps: float = self.get_wheel_zoom_steps(event=event)
        if zoom_steps != 0.0:
            # Use the wheel magnitude so high-resolution touchpad events produce small smooth zoom increments.
            self.zoom_by_steps(steps=zoom_steps)
            event.accept()
        else:
            event.ignore()

    def get_wheel_zoom_steps(self, event: QWheelEvent) -> float:
        """
        Convert a wheel event into a normalized zoom step count.

        A mouse wheel commonly emits an angle delta of 120 units per notch, while laptop touchpads emit many smaller
        high-resolution events and may provide pixel deltas. Normalizing by the event magnitude keeps mouse-wheel zoom
        unchanged and makes touchpad zoom proportional to the gesture instead of applying one full zoom step per event.

        :param event: Wheel event coming from the graphics view.
        :return: Signed zoom step count.
        """
        pixel_delta_y: int = event.pixelDelta().y()
        angle_delta_y: int = event.angleDelta().y()

        if pixel_delta_y != 0:
            zoom_steps: float = float(pixel_delta_y) / self.zoom_pixel_step
        else:
            zoom_steps = float(angle_delta_y) / self.zoom_angle_step

        if zoom_steps > self.zoom_max_event_steps:
            normalized_zoom_steps: float = self.zoom_max_event_steps
        else:
            if zoom_steps < -self.zoom_max_event_steps:
                normalized_zoom_steps = -self.zoom_max_event_steps
            else:
                normalized_zoom_steps = zoom_steps

        return normalized_zoom_steps

    def zoom_by_steps(self, steps: float) -> None:
        """
        Apply zoom using a normalized number of mouse-wheel steps.

        :param steps: Signed zoom step count. One positive step matches one traditional mouse-wheel zoom-in notch.
        :return: None.
        """
        zoom_factor: float = self.scale_factor ** steps
        self.editor_graphics_view.scale(zoom_factor, zoom_factor)

    def graphicsKeyPressEvent(self, event: QKeyEvent):
        """
        Key press event cature
        :param event:
        :return:
        """
        if event.key() == Qt.Key.Key_Delete:
            self.delete_selected_from_widget(delete_from_db=True)

    def zoom_in(self) -> None:
        """
        zoom in
        """
        self.editor_graphics_view.scale(self.scale_factor, self.scale_factor)

    def zoom_out(self) -> None:
        """
        Zoom out
        """
        self.editor_graphics_view.scale(1.0 / self.scale_factor, 1.0 / self.scale_factor)

    def create_bus_graphics(self, bus: Bus, x: float, y: float, h: float, w: float,
                            draw_labels: bool = True, r: float = 0.0) -> BusGraphicItem:
        """
        create the Bus graphics
        :param bus: VeraGrid Bus object
        :param x: x coordinate
        :param y: y coordinate
        :param h: height (px)
        :param w: width (px)
        :param draw_labels: Draw labels?
        :param r: rotation angle (deg)
        :return: BusGraphicItem
        """
        return BusGraphicItem(editor=self,
                              bus=bus,
                              x=x,
                              y=y,
                              h=h,
                              w=w,
                              draw_labels=draw_labels,
                              r=r)

    def create_transformer_3w_graphics(self, elm: Transformer3W, x: float, y: float) -> Transformer3WGraphicItem:
        """
        Add Transformer3W to the graphics
        :param elm: Transformer3W
        :param x: x coordinate
        :param y: y coordinate
        :return: Transformer3WGraphicItem
        """
        graphic_object = Transformer3WGraphicItem(editor=self, elm=elm)
        graphic_object.setPos(QPointF(x, y))
        return graphic_object

    def create_transformer_nw_graphics(self, elm: TransformerNW, x: float, y: float) -> TransformerNWGraphicItem:
        """
        Add TransformerNW to the graphics
        :param elm: TransformerNW
        :param x: x coordinate
        :param y: y coordinate
        :return: TransformerNWGraphicItem
        """
        graphic_object = TransformerNWGraphicItem(editor=self, elm=elm)
        graphic_object.setPos(QPointF(x, y))
        return graphic_object

    def create_fluid_node_graphics(self, node: FluidNode, x: float, y: float, h: float, w: float,
                                   draw_labels: bool = True) -> FluidNodeGraphicItem:
        """
        Add fluid node to graphics
        :param node: VeraGrid FluidNode object
        :param x: x coordinate
        :param y: y coordinate
        :param h: height (px)
        :param w: width (px)
        :param draw_labels: Draw labels?
        :return: FluidNodeGraphicItem
        """

        graphic_object = FluidNodeGraphicItem(editor=self, fluid_node=node, x=x, y=y, h=h, w=w,
                                              draw_labels=draw_labels)
        return graphic_object

    def create_vsc_graphics_3term(self, elm: VSC | LCC, x: float, y: float) -> VscGraphicItem3Term:
        """
        Add VSC to the graphics
        :param elm: VSC
        :param x: x coordinate
        :param y: y coordinate
        :return: VscGraphicItem3Term
        """
        graphic_object = VscGraphicItem3Term(editor=self, api_object=elm)
        graphic_object.setPos(QPointF(x, y))
        return graphic_object

    def create_vsc_terminal_connection(self,
                                       bus_port: Union[BarTerminalItem, RoundTerminalItem],
                                       vsc_terminal: Union[BarTerminalItem, RoundTerminalItem]) -> bool:
        """
        Create a bus-to-terminal graphical connection for a 3-terminal VSC and
        assign the corresponding API bus to that terminal.
        :param bus_port: Bus terminal
        :param vsc_terminal: VSC terminal
        :return: connection success
        """
        if not isinstance(bus_port, (BarTerminalItem, RoundTerminalItem)):
            return False
        if not isinstance(vsc_terminal, RoundTerminalItem):
            return False

        vsc_graphic = vsc_terminal.get_parent()
        if not isinstance(vsc_graphic, VscGraphicItem3Term):
            return False

        bus_graphic = bus_port.get_parent()
        if not isinstance(bus_graphic, BusGraphicItem):
            return False

        conn_line = LineGraphicTemplateItem(from_port=bus_port,
                                            to_port=vsc_terminal,
                                            editor=self)

        success = vsc_graphic.set_connection(terminal_type=vsc_terminal.terminal_type,
                                             bus=bus_graphic.api_object,
                                             conn_line=conn_line)
        if success:
            self.add_to_scene(conn_line)
            conn_line.setZValue(-1)
            if self.diagram.groups and not self.is_loading_diagram():
                self.refresh_diagram_groups()
            else:
                pass
            return True

        # Revert terminal callbacks when the connection is rejected.
        conn_line.unregister_port_from()
        conn_line.unregister_port_to()
        return False

    def draw_additional_diagram(self,
                                diagram: SchematicDiagram,
                                logger: Logger | None = None,
                                merge: bool = True) -> None:
        """
        Draw a new diagram
        :param diagram: SchematicDiagram
        :param logger: Logger
        :param merge: Persist new records in the owning schematic.
        """
        if logger is None:
            logger = Logger()
        if diagram is not self.diagram and merge:
            # Persist newly added device locations before drawing the partial schematic.
            for points in diagram.data.values():
                for location in points.locations.values():
                    if (isinstance(location, GraphicLocation) and location.api_object is not None
                            and self.diagram.query_point(location.api_object) is None):
                        self.diagram.set_point(location.api_object, location.copy())
                    else:
                        pass
            # Adding a partial schematic must also bring its diagram-owned endpoints.
            diagram.ensure_virtual_nodes()
            real_buses = self.diagram.query_by_type(DeviceType.BusDevice)
            for source_node in diagram.virtual_nodes:
                missing_ids: list[str] = [bus_id for bus_id in source_node.bus_ids
                                          if (real_buses is None or bus_id not in real_buses.locations)
                                          and bus_id not in self._virtual_node_graphics]
                if missing_ids:
                    node: DiagramVirtualNode = source_node.copy()
                    node.bus_ids = missing_ids
                    if self.diagram.add_virtual_node(node):
                        virtual: VirtualNodeGraphic = VirtualNodeGraphic(editor=self, node=node)
                        self.add_to_scene(virtual)
                        for bus_id in missing_ids:
                            self._virtual_node_graphics[bus_id] = virtual
                    else:
                        pass
                else:
                    pass
        else:
            pass
        self._is_loading_diagram = True
        self.suspend_viewport_updates_for_loading()
        inj_dev_by_bus = self.circuit.get_injection_devices_grouped_by_bus()
        inj_dev_by_fluid_node = self.circuit.get_injection_devices_grouped_by_fluid_node()
        category_items = list(diagram.data.items())

        # add node-like elements first
        for category, points_group in category_items:
            try:
                category_enum: DeviceType = DeviceType(category)
            except ValueError:
                category_enum = DeviceType.NoDevice

            if category_enum == DeviceType.BusDevice:

                location_items = list(points_group.locations.items())

                for idtag, location in location_items:

                    # search for the api object, because it may be created already
                    graphic_object = self.graphics_manager.query(elm=location.api_object)

                    if graphic_object is None:
                        # add the graphic object to the diagram view
                        graphic_object = self.create_bus_graphics(bus=location.api_object,
                                                                  x=location.x,
                                                                  y=location.y,
                                                                  h=location.h,
                                                                  w=location.w,
                                                                  draw_labels=location.draw_labels,
                                                                  r=location.r)
                        self.add_to_scene(graphic_object=graphic_object)

                        # create the bus children
                        graphic_object.create_children_widgets(
                            injections_by_tpe=inj_dev_by_bus.get(location.api_object, dict())
                        )

                        graphic_object.change_size(w=location.w)

                        # add buses reference for later
                        # bus_dict[idtag] = graphic_object
                        self.graphics_manager.add_device(elm=location.api_object, graphic=graphic_object)
                        self.resolve_virtual_node_for_bus(location.api_object, graphic_object)

            elif category_enum == DeviceType.FluidNodeDevice:

                location_items = list(points_group.locations.items())

                for idtag, location in location_items:

                    if isinstance(location, GraphicLocation):
                        # search for the api object, because it may be created already
                        graphic_object = self.graphics_manager.query(elm=location.api_object)

                        if graphic_object is None:
                            # add the graphic object to the diagram view
                            graphic_object = self.create_fluid_node_graphics(node=location.api_object,
                                                                             x=location.x,
                                                                             y=location.y,
                                                                             h=location.h,
                                                                             w=location.w,
                                                                             draw_labels=location.draw_labels)
                            self.add_to_scene(graphic_object=graphic_object)

                            # create the bus children
                            graphic_object.create_children_widgets(
                                injections_by_tpe=inj_dev_by_fluid_node.get(location.api_object, dict()))

                            graphic_object.change_size(h=location.h, w=location.w)

                            # add fluid node reference for later
                            self.graphics_manager.add_device(elm=location.api_object, graphic=graphic_object)
                            if location.api_object.bus is not None:
                                self.graphics_manager.add_device(elm=location.api_object.bus, graphic=graphic_object)

            else:
                # pass for now...
                pass

        # add 3W transformers after the node devices
        for category, points_group in category_items:
            try:
                category_enum = DeviceType(category)
            except ValueError:
                category_enum = DeviceType.NoDevice

            if category_enum == DeviceType.Transformer3WDevice:

                location_items = list(points_group.locations.items())

                for idtag, location in location_items:

                    # search for the api object, because it may be created already
                    graphic_object = self.graphics_manager.query(elm=location.api_object)

                    if graphic_object is None:
                        elm: Transformer3W = location.api_object

                        graphic_object = self.create_transformer_3w_graphics(elm=elm,
                                                                             x=location.x,
                                                                             y=location.y)
                        self.graphics_manager.add_device(elm=elm, graphic=graphic_object)
                        self.add_to_scene(graphic_object=graphic_object)

                        w1_graphics = self.add_api_winding(
                            branch=elm.winding1,
                            from_port=graphic_object.terminals[0],
                            draw_labels=location.draw_labels,
                            logger=logger
                        )
                        if w1_graphics is not None:
                            self.graphics_manager.add_device(elm=elm.winding1, graphic=w1_graphics)
                            graphic_object.connection_lines[0] = w1_graphics

                        w2_graphics = self.add_api_winding(
                            branch=elm.winding2,
                            from_port=graphic_object.terminals[1],
                            draw_labels=location.draw_labels,
                            logger=logger
                        )
                        if w2_graphics is not None:
                            self.graphics_manager.add_device(elm=elm.winding2, graphic=w2_graphics)
                            graphic_object.connection_lines[1] = w2_graphics

                        w3_graphics = self.add_api_winding(
                            branch=elm.winding3,
                            from_port=graphic_object.terminals[2],
                            draw_labels=location.draw_labels,
                            logger=logger
                        )
                        if w3_graphics is not None:
                            self.graphics_manager.add_device(elm=elm.winding3, graphic=w3_graphics)
                            graphic_object.connection_lines[2] = w3_graphics

                        graphic_object.set_position(x=location.x, y=location.y)
                        graphic_object.change_size(h=location.h, w=location.w)

                        # graphic_object.update_conn()
                        self.graphics_manager.add_device(elm=elm, graphic=graphic_object)
                    elif isinstance(graphic_object, Transformer3WGraphicItem) and self.diagram.grouped_overview:
                        # A bus may have become available since this transformer was first drawn.
                        transformer: Transformer3W = location.api_object
                        for index, winding in enumerate((transformer.winding1, transformer.winding2,
                                                         transformer.winding3)):
                            if graphic_object.connection_lines[index] is None:
                                winding_graphic = self.add_api_winding(branch=winding,
                                                                       from_port=graphic_object.terminals[index],
                                                                       draw_labels=location.draw_labels,
                                                                       logger=logger)
                                if winding_graphic is not None:
                                    self.graphics_manager.add_device(elm=winding, graphic=winding_graphic)
                                    graphic_object.connection_lines[index] = winding_graphic
                                else:
                                    pass
                            else:
                                pass
                    else:
                        pass

            elif category_enum == DeviceType.TransformerNwDevice:

                location_items = list(points_group.locations.items())

                for idtag, location in location_items:

                    graphic_object = self.graphics_manager.query(elm=location.api_object)

                    if graphic_object is None:
                        elm: TransformerNW = location.api_object

                        graphic_object = self.create_transformer_nw_graphics(elm=elm,
                                                                             x=location.x,
                                                                             y=location.y)
                        self.graphics_manager.add_device(elm=elm, graphic=graphic_object)
                        self.add_to_scene(graphic_object=graphic_object)

                        for i, winding in enumerate(elm.windings[:graphic_object.n_windings]):
                            winding_graphics = self.add_api_winding(
                                branch=winding,
                                from_port=graphic_object.terminals[i],
                                draw_labels=location.draw_labels,
                                logger=logger
                            )
                            if winding_graphics is not None:
                                self.graphics_manager.add_device(elm=winding, graphic=winding_graphics)
                                graphic_object.connection_lines[i] = winding_graphics
                                graphic_object.slot_windings[i] = winding

                        graphic_object.set_position(x=location.x, y=location.y)
                        graphic_object.change_size(h=location.h, w=location.w)
                        self.graphics_manager.add_device(elm=elm, graphic=graphic_object)
                    elif isinstance(graphic_object, TransformerNWGraphicItem) and self.diagram.grouped_overview:
                        # Complete only windings whose buses have become visible.
                        transformer_nw: TransformerNW = location.api_object
                        for index, winding in enumerate(transformer_nw.windings[:graphic_object.n_windings]):
                            if graphic_object.connection_lines[index] is None:
                                winding_graphic = self.add_api_winding(branch=winding,
                                                                       from_port=graphic_object.terminals[index],
                                                                       draw_labels=location.draw_labels,
                                                                       logger=logger)
                                if winding_graphic is not None:
                                    self.graphics_manager.add_device(elm=winding, graphic=winding_graphic)
                                    graphic_object.connection_lines[index] = winding_graphic
                                    graphic_object.slot_windings[index] = winding
                                else:
                                    pass
                            else:
                                pass
                    else:
                        pass

        # add the rest of the branches
        for category, points_group in category_items:
            try:
                category_enum = DeviceType(category)
            except ValueError:
                category_enum = DeviceType.NoDevice

            if category_enum == DeviceType.LineDevice:

                location_items = list(points_group.locations.items())

                for idtag, location in location_items:
                    self.add_api_line(branch=location.api_object,
                                      draw_labels=location.draw_labels,
                                      logger=logger)

            elif category_enum == DeviceType.DCLineDevice:

                location_items = list(points_group.locations.items())

                for idtag, location in location_items:
                    self.add_api_dc_line(branch=location.api_object,
                                         draw_labels=location.draw_labels,
                                         logger=logger)

            elif category_enum == DeviceType.HVDCLineDevice:

                location_items = list(points_group.locations.items())

                for idtag, location in location_items:
                    self.add_api_hvdc(branch=location.api_object,
                                      draw_labels=location.draw_labels,
                                      logger=logger)

            elif category_enum in (DeviceType.VscDevice, DeviceType.LccDevice):

                location_items = list(points_group.locations.items())

                for idtag, location in location_items:
                    # Use add_api_vsc to create VSC with connections instead of just graphics
                    self.add_api_vsc(elm=location.api_object,
                                     x=location.x,
                                     y=location.y,
                                     r=location.r,
                                     logger=logger)

            elif category_enum == DeviceType.UpfcDevice:

                location_items = list(points_group.locations.items())

                for idtag, location in location_items:
                    self.add_api_upfc(branch=location.api_object,
                                      draw_labels=location.draw_labels,
                                      logger=logger)

            elif category_enum == DeviceType.TcscDevice:
                location_items = list(points_group.locations.items())
                for idtag, location in location_items:
                    self.add_api_tcsc(branch=location.api_object,
                                      draw_labels=location.draw_labels,
                                      logger=logger)

            elif category_enum == DeviceType.SsscDevice:
                location_items = list(points_group.locations.items())
                for idtag, location in location_items:
                    self.add_api_sssc(branch=location.api_object,
                                      draw_labels=location.draw_labels,
                                      logger=logger)

            elif category_enum == DeviceType.IpfcDevice:
                location_items = list(points_group.locations.items())
                for idtag, location in location_items:
                    self.add_api_ipfc(branch=location.api_object,
                                      draw_labels=location.draw_labels,
                                      logger=logger)

            elif category_enum == DeviceType.Transformer2WDevice:

                location_items = list(points_group.locations.items())

                for idtag, location in location_items:
                    self.add_api_transformer(branch=location.api_object,
                                             draw_labels=location.draw_labels,
                                             logger=logger)

            elif category_enum == DeviceType.SeriesReactanceDevice:

                location_items = list(points_group.locations.items())

                for idtag, location in location_items:
                    self.add_api_series_reactance(branch=location.api_object,
                                                  draw_labels=location.draw_labels,
                                                  logger=logger)

            elif category_enum == DeviceType.SwitchDevice:

                location_items = list(points_group.locations.items())

                for idtag, location in location_items:
                    self.add_api_switch(branch=location.api_object,
                                        draw_labels=location.draw_labels,
                                        logger=logger)

            elif category_enum == DeviceType.WindingDevice:

                location_items = list(points_group.locations.items())

                for idtag, location in location_items:

                    # search for the api object, because it may be created already
                    graphic_object = self.graphics_manager.query(elm=location.api_object)

                    if graphic_object is not None:
                        if self.is_loading_diagram():
                            pass
                        else:
                            graphic_object.redraw()
                        self.graphics_manager.add_device(elm=location.api_object, graphic=graphic_object)

            elif category_enum == DeviceType.FluidPathDevice:

                location_items = list(points_group.locations.items())

                for idtag, location in location_items:

                    # search for the api object, because it may be created already
                    graphic_object = self.graphics_manager.query(elm=location.api_object)

                    if graphic_object is None:

                        from_port, to_port = self.find_ports(branch=location.api_object)

                        if from_port is not None and to_port is not None:
                            graphic_object = FluidPathGraphicItem(from_port=from_port,
                                                                  to_port=to_port,
                                                                  editor=self,
                                                                  api_object=location.api_object,
                                                                  draw_labels=location.draw_labels)
                            self.add_to_scene(graphic_object=graphic_object)

                            if self.is_loading_diagram():
                                pass
                            else:
                                graphic_object.redraw()
                            self.graphics_manager.add_device(elm=location.api_object, graphic=graphic_object)

            else:
                pass
                # print('draw: Unrecognized category: {}'.format(category))

        # last pass: arrange children immediately, then defer the connection refresh until Qt has settled
        for category in [DeviceType.BusDevice, DeviceType.BusBarDevice, DeviceType.FluidNodeDevice]:
            graphics_dict = self.graphics_manager.get_device_type_dict(device_type=category)
            for idtag, graphic in graphics_dict.items():
                graphic.arrange_children()

        if self.diagram is not None:
            self.refresh_diagram_groups()
        else:
            pass
        self.schedule_branch_callbacks_after_draw()
        if diagram is not self.diagram and merge and self.diagram.grouped_overview:
            self.draw_grouped_overview()
        else:
            pass

    def suspend_viewport_updates_for_loading(self) -> None:
        """
        Freeze viewport repaint work while the diagram scene is rebuilt.

        Large diagram loads create many intermediate geometry states. Suppressing
        incremental viewport updates during that batch avoids repainting those
        transient states and leaves one final redraw for the post-load refresh.

        :return: ``None``.
        """
        if self._saved_viewport_update_mode is None:
            self._saved_viewport_update_mode = self.editor_graphics_view.viewportUpdateMode()
            self.editor_graphics_view.setViewportUpdateMode(QGraphicsView.ViewportUpdateMode.NoViewportUpdate)
        else:
            pass

    def restore_viewport_updates_after_loading(self) -> None:
        """
        Restore the viewport update mode captured at the start of loading.

        :return: ``None``.
        """
        if self._saved_viewport_update_mode is None:
            pass
        elif is_qt_object_available(self.editor_graphics_view):
            self.editor_graphics_view.setViewportUpdateMode(self._saved_viewport_update_mode)
            self._saved_viewport_update_mode = None
        else:
            self._saved_viewport_update_mode = None

    def schedule_branch_callbacks_after_draw(self) -> None:
        """
        Coalesce expensive post-draw branch refresh work into a single pass.

        During initial startup, ``draw()`` can run before the widget is shown.
        In that case we must defer the refresh until ``showEvent()``. Once the
        widget is visible, repeated draw/update paths should still collapse into
        one queued refresh instead of replaying the full callback and redraw
        sweep multiple times.

        :return: ``None``.
        """
        if not self.isVisible():
            self._needs_post_show_branch_refresh = True
        elif self._branch_refresh_scheduled:
            pass
        else:
            self._branch_refresh_scheduled = True
            QTimer.singleShot(0, self.refresh_branch_callbacks_after_draw)

    def refresh_branch_callbacks_after_draw(self) -> None:
        """
        Refresh terminal-hosted branch callbacks after the scene graph has settled.
        """
        if not is_qt_object_available(self) or not is_qt_object_available(self.editor_graphics_view):
            return
        else:
            pass

        self._branch_refresh_scheduled = False
        branch_graphics_to_refresh: set = set()
        self._is_batch_refreshing_branches = True

        try:
            for category in [DeviceType.BusDevice, DeviceType.BusBarDevice, DeviceType.FluidNodeDevice]:
                graphics_dict = self.graphics_manager.get_device_type_dict(device_type=category)

                for idtag, graphic in graphics_dict.items():
                    if is_qt_object_available(graphic):
                        terminal = graphic.get_terminal()
                        if is_qt_object_available(terminal):
                            terminal.update()
                            terminal.process_callbacks(terminal.scenePos())
                            graphic.auto_assign_branch_slots()

                            for branch_graphic in graphic.get_associated_branch_graphics():
                                if is_qt_object_available(branch_graphic):
                                    branch_graphics_to_refresh.add(branch_graphic)
                                else:
                                    pass

                            graphic.arrange_children()
                        else:
                            pass
                    else:
                        pass

            self._is_batch_refreshing_branches = False

            for branch_graphic in branch_graphics_to_refresh:
                if is_qt_object_available(branch_graphic):
                    branch_graphic.upgrade_legacy_layout_from_diagram()
                    branch_graphic.load_route_points_from_diagram()
                    branch_graphic.redraw()
                else:
                    pass
        finally:
            self._is_batch_refreshing_branches = False
            self._is_loading_diagram = False
            self.restore_viewport_updates_after_loading()

    def is_loading_diagram(self) -> bool:
        """
        Determine whether the schematic is still reconstructing diagram geometry.

        :return: ``True`` while diagram items are being loaded and callbacks are settling.
        """
        return self._is_loading_diagram

    def is_batch_refreshing_branches(self) -> bool:
        """
        Determine whether branch endpoints are being updated in a batched refresh.

        During this phase terminal callbacks should only update endpoint
        positions. A single final redraw pass is executed afterwards.

        :return: ``True`` while branch callbacks are being coalesced.
        """
        return self._is_batch_refreshing_branches

    def refresh_overview_connections(self) -> None:
        """Update group-level lines after an endpoint moves.

        :return: None.
        """
        for source, target, line, offset in self._overview_connections:
            if is_qt_object_available(source) and is_qt_object_available(target) and is_qt_object_available(line):
                start: QPointF = source.sceneBoundingRect().center()
                end: QPointF = target.sceneBoundingRect().center()
                # Bus widgets include labels and controls; branches attach to the electrical terminal.
                if isinstance(source, BusGraphicItem):
                    start = source.terminal.mapToScene(source.terminal.rect().center())
                else:
                    pass
                if isinstance(target, BusGraphicItem):
                    end = target.terminal.mapToScene(target.terminal.rect().center())
                else:
                    pass
                distance: float = float(np.hypot(end.x() - start.x(), end.y() - start.y()))
                if distance > 0:
                    shift_x: float = -(end.y() - start.y()) * offset / distance
                    shift_y: float = (end.x() - start.x()) * offset / distance
                else:
                    shift_x = 0.0
                    shift_y = 0.0
                start += QPointF(shift_x, shift_y)
                end += QPointF(shift_x, shift_y)
                # Project parallel offsets back onto the bar, including rotated buses.
                if isinstance(source, BusGraphicItem):
                    terminal = source.terminal
                    point: QPointF = terminal.mapFromScene(start)
                    rect: QRectF = terminal.rect()
                    if isinstance(terminal, BarTerminalItem):
                        start = terminal.mapToScene(QPointF(max(rect.left(), min(point.x(), rect.right())),
                                                            rect.center().y()))
                    else:
                        start = terminal.mapToScene(rect.center())
                else:
                    pass
                if isinstance(target, BusGraphicItem):
                    terminal = target.terminal
                    point = terminal.mapFromScene(end)
                    rect = terminal.rect()
                    if isinstance(terminal, BarTerminalItem):
                        end = terminal.mapToScene(QPointF(max(rect.left(), min(point.x(), rect.right())),
                                                          rect.center().y()))
                    else:
                        end = terminal.mapToScene(rect.center())
                else:
                    pass
                line.setLine(start.x(), start.y(), end.x(), end.y())
            else:
                pass

    def draw_grouped_overview(self, materialize_group: DiagramGroup | None = None,
                              materialize_descendants: bool = False) -> None:
        """Draw visible devices and group boundaries from the reduced graph.

        :param materialize_group: Group whose immediate members must be drawn for expansion.
        :param materialize_descendants: Include nested groups when creating a separate schematic.
        :return: None.
        """
        # Expand only the requested group in the temporary drawing projection.
        graph: nx.MultiDiGraph
        if materialize_group is not None:
            groups_by_id: Dict[str, DiagramGroup] = {group.idtag: group for group in self.diagram.groups}
            pending: list[DiagramGroup] = [materialize_group]
            changed: list[DiagramGroup] = list()
            while pending:
                group: DiagramGroup = pending.pop()
                if group.collapsed:
                    group.collapsed = False
                    changed.append(group)
                else:
                    pass
                if materialize_descendants:
                    for child_id in group.child_group_ids:
                        child: DiagramGroup | None = groups_by_id.get(child_id, None)
                        if child is not None:
                            pending.append(child)
                        else:
                            pass
                else:
                    pass
            try:
                graph = build_grouped_schematic_graph(self.diagram)
            finally:
                for group in changed:
                    group.collapsed = True
        else:
            graph = build_grouped_schematic_graph(self.diagram)
        device_ids: set[str] = {key[1] for key in graph.nodes if key[0] == 'device'}
        visible_edges: set[str] = {attributes.get('branch_id', edge_key)
                                   for source, target, edge_key, attributes in graph.edges(keys=True, data=True)
                                   if source[0] != 'group' and target[0] != 'group'}
        nodes: set[DeviceType] = {DeviceType.BusDevice, DeviceType.BusBarDevice, DeviceType.FluidNodeDevice,
                                  DeviceType.Transformer3WDevice, DeviceType.TransformerNwDevice}
        branches: set[DeviceType] = {DeviceType.LineDevice, DeviceType.DCLineDevice, DeviceType.HVDCLineDevice,
                                     DeviceType.VscDevice, DeviceType.LccDevice, DeviceType.UpfcDevice, DeviceType.Transformer2WDevice,
                                     DeviceType.SeriesReactanceDevice, DeviceType.SwitchDevice, DeviceType.WindingDevice,
                                     DeviceType.FluidPathDevice}
        visible_diagram: SchematicDiagram = SchematicDiagram(name=self.diagram.name)
        # Keep the original locations; only the temporary drawing list is filtered.
        for category, points in self.diagram.data.items():
            try:
                category_type: DeviceType = DeviceType(category)
            except ValueError:
                category_type = DeviceType.NoDevice
            for idtag, location in points.locations.items():
                if ((category_type in nodes and idtag in device_ids)
                        or (category_type in branches and (idtag in visible_edges or idtag in device_ids))
                        or (category_type not in nodes and category_type not in branches)):
                    visible_diagram.set_point(location.api_object, location)
                else:
                    pass
        self.draw_additional_diagram(visible_diagram, merge=False)

        if materialize_group is not None:
            return
        else:
            pass

        # Replace the previous projected connections after group membership changes.
        for _, _, line, _ in self._overview_connections:
            if is_qt_object_available(line):
                self.diagram_scene.removeItem(line)
            else:
                pass
        self._overview_connections.clear()
        self._overview_connection_branches.clear()

        # Group boundary connections are lightweight scene lines, not bus graphics.
        edge_counts: Dict[Tuple[tuple[str, str], tuple[str, str]], int] = dict()
        for source, target, _ in graph.edges(keys=True):
            pair: Tuple[tuple[str, str], tuple[str, str]] = tuple(sorted((source, target)))
            edge_counts[pair] = edge_counts.get(pair, 0) + 1
        edge_indices: Dict[Tuple[tuple[str, str], tuple[str, str]], int] = dict()
        for source, target, edge_key in graph.edges(keys=True):
            if source[0] == 'group' or target[0] == 'group':
                edge_data: dict = graph.edges[source, target, edge_key]
                try:
                    edge_type: DeviceType = DeviceType(edge_data.get('kind', ''))
                except ValueError:
                    edge_type = DeviceType.NoDevice
                existing: ALL_GRAPHICS | None = self.graphics_manager.get_device_type_dict(edge_type).get(
                    edge_data.get('branch_id', ''), None)
                if (isinstance(existing, LineGraphicTemplateItem) and existing.isVisible()
                        and (existing.group_from is not None or existing.group_to is not None)):
                    pass
                else:
                    source_item: QGraphicsItem | None
                    target_item: QGraphicsItem | None
                    if source[0] == 'group':
                        source_item = self._group_graphics.get(source[1], None)
                    elif source[0] == 'virtual':
                        source_node: DiagramVirtualNode = graph.nodes[source]['virtual']
                        source_item = next((self._virtual_node_graphics[bus_id] for bus_id in source_node.bus_ids
                                            if bus_id in self._virtual_node_graphics), None)
                    else:
                        source_item = self.graphics_manager.query(graph.nodes[source]['device'])
                    if target[0] == 'group':
                        target_item = self._group_graphics.get(target[1], None)
                    elif target[0] == 'virtual':
                        target_node: DiagramVirtualNode = graph.nodes[target]['virtual']
                        target_item = next((self._virtual_node_graphics[bus_id] for bus_id in target_node.bus_ids
                                            if bus_id in self._virtual_node_graphics), None)
                    else:
                        target_item = self.graphics_manager.query(graph.nodes[target]['device'])
                    if source_item is not None and target_item is not None:
                        line: QGraphicsLineItem = QGraphicsLineItem()
                        line.setPen(QPen(QColor(ACTIVE['color']), 2.0))
                        line.setZValue(-1)
                        line.setToolTip(str(edge_key))
                        self.add_to_scene(line)
                        pair = tuple(sorted((source, target)))
                        index: int = edge_indices.get(pair, 0)
                        edge_indices[pair] = index + 1
                        direction: float = 1.0 if source == pair[0] else -1.0
                        offset: float = direction * (index - (edge_counts[pair] - 1) * 0.5) * 20.0
                        self._overview_connections.append((source_item, target_item, line, offset))
                        branch_id: str = str(edge_data.get('branch_id', ''))
                        if branch_id:
                            bucket: list[QGraphicsLineItem] | None = self._overview_connection_branches.get(
                                branch_id, None)
                            if bucket is None:
                                bucket = list()
                                self._overview_connection_branches[branch_id] = bucket
                            else:
                                pass
                            bucket.append(line)
                        else:
                            pass
                    else:
                        pass
            else:
                pass
        self.refresh_overview_connections()

    def draw(self) -> None:
        """
        Draw the stored diagram
        """
        if self.diagram is not None:
            # Existing partial schematics also need their external circuit connections.
            self.diagram.add_boundary_branches(circuit=self.circuit)
            # A first layout pass on the stored coordinates avoids creating every
            # Qt item at the origin, which is the expensive case for scene setup.
            if not self.diagram.grouped_overview and should_auto_layout_before_first_draw(diagram=self.diagram):
                apply_initial_auto_layout_to_diagram(diagram=self.diagram,
                                                     layout_name="power_system_layout")
            else:
                pass

            # Diagram-owned endpoints let stored boundary branches find their missing buses.
            self.diagram.ensure_virtual_nodes()
            for node in self.diagram.virtual_nodes:
                missing_ids: list[str] = [bus_id for bus_id in node.bus_ids
                                          if bus_id not in self._virtual_node_graphics]
                if missing_ids:
                    graphic: VirtualNodeGraphic = VirtualNodeGraphic(editor=self, node=node)
                    self.add_to_scene(graphic)
                    for bus_id in missing_ids:
                        self._virtual_node_graphics[bus_id] = graphic
                else:
                    pass

            if self.diagram.grouped_overview:
                self.draw_grouped_overview()
            else:
                self.draw_additional_diagram(diagram=self.diagram, logger=self.logger)
        else:
            pass

    def showEvent(self, event) -> None:
        """
        Trigger a final branch refresh once the widget is actually shown.
        """
        super().showEvent(event)

        if self._needs_post_show_branch_refresh:
            self._needs_post_show_branch_refresh = False
            self.schedule_branch_callbacks_after_draw()
        else:
            pass

    def expand_diagram_from_bus(self, root_bus: Bus, anchor: QPointF | None = None) -> None:
        """
        Expand the diagram from one bus
        :param root_bus: Root bus to expand from
        :param anchor: Optional scene position for a bus replacing a virtual endpoint.
        """
        extra_diagram = make_vicinity_diagram(circuit=self.circuit,
                                              root_bus=root_bus,
                                              max_level=1)

        if anchor is not None:
            # Lay out new nearby equipment, then place the root where the virtual node was.
            if should_auto_layout_before_first_draw(extra_diagram):
                apply_initial_auto_layout_to_diagram(extra_diagram, layout_name='power_system_layout')
            else:
                pass
            root_location: GraphicLocation | None = extra_diagram.query_point(root_bus)
            if root_location is not None:
                dx: float = anchor.x() - root_location.x - root_location.w * 0.5
                dy: float = anchor.y() - root_location.y - root_location.h * 0.5
                for points in extra_diagram.data.values():
                    for location in points.locations.values():
                        if isinstance(location, GraphicLocation) and not isinstance(location.api_object, BranchParent):
                            location.x += dx
                            location.y += dy
                        else:
                            pass
                for node in extra_diagram.virtual_nodes:
                    node.x += dx
                    node.y += dy
            else:
                pass
        else:
            pass

        self.draw_additional_diagram(diagram=extra_diagram, logger=self.logger)
        if anchor is not None:
            # Bus graphics can enforce a minimum size larger than their stored dimensions.
            root_graphic: BusGraphicItem | None = self._query_bus_graphic(root_bus)
            if root_graphic is not None:
                displacement: QPointF = anchor - root_graphic.mapToScene(root_graphic.rect().center())
                root_graphic.set_position(root_graphic.pos().x() + displacement.x(),
                                          root_graphic.pos().y() + displacement.y())
                self.diagram.update_xy(root_bus, root_graphic.pos().x(), root_graphic.pos().y())
            else:
                pass
        else:
            pass

    def update_diagram_element(self, device: ALL_DEV_TYPES,
                               x: float = 0, y: float = 0, w: float = 0, h: float = 0, r: float = 0,
                               draw_labels: bool = True,
                               graphic_object: QGraphicsItem = None) -> None:
        """
        Set the position of a device in the diagram
        :param device: EditableDevice
        :param x: x position (px)
        :param y: y position (px)
        :param h: height (px)
        :param w: width (px)
        :param r: rotation (deg)
        :param draw_labels: Draw the labels?
        :param graphic_object: Graphic object associated
        """
        self.diagram.update_graphic_location(api_object=device,
                                             x=x,
                                             y=y,
                                             h=h,
                                             w=w,
                                             r=r,
                                             draw_labels=draw_labels)

        if self.is_loading_diagram():
            pass
        else:
            self.diagram.sync_branch_attachments(api_object=device)

        self.graphics_manager.add_device(elm=device, graphic=graphic_object)

    def add_to_scene(self, graphic_object: QGraphicsItem = None) -> None:
        """
        Add item to the diagram and the diagram scene
        :param graphic_object: Graphic object associated
        """
        if graphic_object is not None:
            self.diagram_scene.addItem(graphic_object)
            # Newly created graphics must immediately reflect the device active state
            # and the current GUI theme instead of waiting for a later recolour pass.
            if isinstance(graphic_object, GenericDiagramWidget):
                graphic_object.recolour_mode()
            else:
                pass
        else:
            warn("Null graphics skipped")

    def _remove_from_scene(self, graphic_object: QGraphicsItem | GenericDiagramWidget) -> None:
        """
        Remove item from the diagram scene
        :param graphic_object: Graphic object associated
        """
        if graphic_object is not None:
            if graphic_object.scene() is not None:
                self.diagram_scene.removeItem(graphic_object)
            else:
                # self.gui.show_warning_toast(f"Null scene for {graphic_object}, was it deleted already?")
                pass

    def persist_selected_item_positions(self) -> None:
        """
        Persist the final position of every selected movable diagram widget.
        """
        graphic_object: QGraphicsItem

        for graphic_object in self.diagram_scene.selectedItems():
            if graphic_object.flags() & QGraphicsItem.GraphicsItemFlag.ItemIsMovable:
                if isinstance(graphic_object, GenericDiagramWidget):
                    api_object = graphic_object.api_object
                    draw_labels_value: bool = graphic_object.draw_labels
                else:
                    try:
                        api_object = graphic_object.api_object
                        draw_labels_value = graphic_object.draw_labels
                    except AttributeError:
                        api_object = None
                        draw_labels_value = True
            else:
                api_object = None
                draw_labels_value = True

            if api_object is not None:
                # Only the resizable diagram widgets persist their stored width and
                # height. All other movable graphics only need the new position.
                if isinstance(graphic_object,
                              (BusGraphicItem,
                               FluidNodeGraphicItem,
                               InjectionTemplateGraphicItem,
                               Transformer3WGraphicItem,
                               TransformerNWGraphicItem,
                               VscGraphicItem3Term)):
                    width_value: float = float(graphic_object.w)
                    height_value: float = float(graphic_object.h)
                else:
                    width_value = 0.0
                    height_value = 0.0

                scene_position: QPointF = graphic_object.scenePos()

                self.update_diagram_element(device=api_object,
                                            x=scene_position.x(),
                                            y=scene_position.y(),
                                            w=width_value,
                                            h=height_value,
                                            r=graphic_object.rotation(),
                                            draw_labels=draw_labels_value,
                                            graphic_object=graphic_object)
            else:
                pass

    @staticmethod
    def _clamp_manual_injection_alignment(alignment: Any) -> float:
        """
        Clamp one optional manual injection alignment value.

        :param alignment: Raw alignment value.
        :return: Clamped normalized alignment.
        """
        if alignment is None:
            return 0.5
        else:
            pass

        alignment_value: float = float(alignment)

        if alignment_value < 0.0:
            return 0.0
        elif alignment_value > 1.0:
            return 1.0
        else:
            return alignment_value

    @staticmethod
    def _is_plausible_manual_injection_local_position(owner_graphic: Any,
                                                      injection_graphic: Any,
                                                      local_position: QPointF,
                                                      multiplier: float) -> bool:
        """
        Check whether one manual child position is broadly plausible in owner-local coordinates.

        :param owner_graphic: Parent node graphic.
        :param injection_graphic: Child injection graphic.
        :param local_position: Candidate position in owner-local coordinates.
        :param multiplier: Width-based plausibility margin multiplier.
        :return: ``True`` when the local point looks reasonable.
        """
        margin: float = max(0.0, float(multiplier) * float(owner_graphic.w))
        min_x: float = -float(injection_graphic.w) - margin
        max_x: float = float(owner_graphic.w) + margin
        min_y: float = -float(injection_graphic.h) - margin
        max_y: float = float(owner_graphic.h) + margin

        return min_x <= float(local_position.x()) <= max_x and min_y <= float(local_position.y()) <= max_y

    @staticmethod
    def _build_manual_injection_local_position_from_dock(owner_graphic: Any,
                                                         injection_graphic: Any,
                                                         dock: dict[str, Any]) -> QPointF:
        """
        Rebuild the expected owner-local position from persisted manual dock metadata.

        The dock metadata stores side, alignment, and offset derived from the
        child local coordinates. Rebuilding that position gives a stronger
        legacy-repair signal than a large plausibility box because it preserves
        the user's original dock intent.

        :param owner_graphic: Parent node graphic.
        :param injection_graphic: Child injection graphic.
        :param dock: Persisted dock metadata.
        :return: Expected owner-local child origin.
        """
        side_value: str = str(dock.get("side", "bottom")).strip().lower()
        alignment: float = SchematicWidget._clamp_manual_injection_alignment(dock.get("alignment", None))
        offset: float = max(0.0, float(dock.get("offset", 0.0)))

        if side_value == "top":
            x_pos = float(owner_graphic.w) * alignment - float(injection_graphic.w) * 0.5
            y_pos = -float(injection_graphic.h) - 40.0 - offset
        elif side_value == "left":
            x_pos = -float(injection_graphic.w) - 40.0 - offset
            y_pos = float(owner_graphic.h) * alignment - float(injection_graphic.h) * 0.5
        elif side_value == "right":
            x_pos = float(owner_graphic.w) + 40.0 + offset
            y_pos = float(owner_graphic.h) * alignment - float(injection_graphic.h) * 0.5
        else:
            x_pos = float(owner_graphic.w) * alignment - float(injection_graphic.w) * 0.5
            y_pos = float(owner_graphic.get_bottom_dock_baseline()) + offset

        return QPointF(x_pos, y_pos)

    def repair_suspicious_injection_positions(self, multiplier: float = 4.0) -> int:
        """
        Repair legacy manual injection positions that were accidentally persisted in owner-local space.

        Only injections with ``auto_layout == False`` are considered. The helper
        repairs a point only when the canonical scene-space interpretation is not
        plausible but the raw stored value treated as owner-local is plausible.

        :param multiplier: Width-based plausibility margin multiplier.
        :return: Number of repaired injections.
        """
        repaired_count: int = 0
        owners_to_refresh: list[BusGraphicItem] = list()
        device_type: DeviceType

        for device_type in (
                DeviceType.GeneratorDevice,
                DeviceType.BatteryDevice,
                DeviceType.StaticGeneratorDevice,
                DeviceType.ShuntDevice,
                DeviceType.ControllableShuntDevice,
                DeviceType.LoadDevice,
                DeviceType.ExternalGridDevice,
                DeviceType.CurrentInjectionDevice,
        ):
            for graphic_object in self._get_device_type_graphics(device_type, InjectionTemplateGraphicItem):
                location: GraphicLocation | None = self.diagram.query_point(graphic_object.api_object)
                should_inspect_graphic: bool = location is not None
                dock: dict[str, Any] = dict()
                owner_graphic: BusGraphicItem | None = None

                # The repair only makes sense for persisted manual layouts.
                # Automatic layouts and graphics without stored coordinates are ignored explicitly.
                if should_inspect_graphic:
                    dock = self.diagram.get_dock(graphic_object.api_object)
                    if bool(dock.get("auto_layout", True)):
                        should_inspect_graphic = False
                    else:
                        should_inspect_graphic = True
                else:
                    should_inspect_graphic = False

                # The repair logic needs a concrete owner graphic because the legacy bug
                # mixed owner-local coordinates with scene coordinates.
                if should_inspect_graphic:
                    owner_graphic = graphic_object.parent

                    if owner_graphic is None:
                        should_inspect_graphic = False
                    else:
                        should_inspect_graphic = True
                else:
                    owner_graphic = None

                if should_inspect_graphic and owner_graphic is not None and location is not None:
                    # Evaluate the stored point both as canonical scene coordinates and
                    # as the legacy broken owner-local coordinates.
                    scene_candidate_local: QPointF = owner_graphic.mapFromScene(QPointF(float(location.x),
                                                                                        float(location.y)))
                    raw_candidate_local: QPointF = QPointF(float(location.x), float(location.y))

                    # Rebuild the expected docked local position from the saved dock metadata.
                    # This gives a much stronger signal than a wide plausibility box alone.
                    expected_local: QPointF = SchematicWidget._build_manual_injection_local_position_from_dock(
                        owner_graphic=owner_graphic,
                        injection_graphic=graphic_object,
                        dock=dock
                    )
                    raw_distance_to_expected: float = float(np.hypot(float(raw_candidate_local.x()
                                                                           - expected_local.x()),
                                                                     float(raw_candidate_local.y()
                                                                           - expected_local.y())))
                    scene_distance_to_expected: float = float(np.hypot(float(scene_candidate_local.x()
                                                                             - expected_local.x()),
                                                                       float(scene_candidate_local.y()
                                                                             - expected_local.y())))
                    repair_distance_margin: float = max(20.0, float(owner_graphic.w) * 0.1)

                    # The legacy bug stores the intended owner-local point directly in the
                    # scene-space slots. When that happens, the raw stored values remain much
                    # closer to the dock-derived expectation than the scene-space interpretation.
                    # A clear distance win is enough for the manual repair tool.
                    scene_is_plausible: bool = SchematicWidget._is_plausible_manual_injection_local_position(
                        owner_graphic=owner_graphic,
                        injection_graphic=graphic_object,
                        local_position=scene_candidate_local,
                        multiplier=multiplier
                    )
                    raw_is_plausible: bool = SchematicWidget._is_plausible_manual_injection_local_position(
                        owner_graphic=owner_graphic,
                        injection_graphic=graphic_object,
                        local_position=raw_candidate_local,
                        multiplier=multiplier
                    )

                    if raw_distance_to_expected + repair_distance_margin < scene_distance_to_expected:
                        should_repair: bool = True
                    elif raw_is_plausible and not scene_is_plausible:
                        should_repair = True
                    else:
                        should_repair = False

                    # Rewrite the stored point back to canonical scene coordinates.
                    if should_repair:
                        graphic_object.setPos(float(raw_candidate_local.x()), float(raw_candidate_local.y()))
                        scene_position: QPointF = graphic_object.scenePos()
                        self.update_diagram_element(device=graphic_object.api_object,
                                                    x=scene_position.x(),
                                                    y=scene_position.y(),
                                                    w=float(graphic_object.w),
                                                    h=float(graphic_object.h),
                                                    r=float(graphic_object.rotation()),
                                                    draw_labels=graphic_object.draw_labels,
                                                    graphic_object=graphic_object)
                        repaired_count += 1

                        if not any(owner_graphic is existing_owner for existing_owner in owners_to_refresh):
                            owners_to_refresh.append(owner_graphic)
                        else:
                            pass
                    else:
                        pass
                else:
                    pass

        owner_graphic: BusGraphicItem
        for owner_graphic in owners_to_refresh:
            owner_graphic.arrange_children()

        return repaired_count

    def set_selected_buses(self, buses: List[Bus]):
        """
        Select the buses
        :param buses: list of Buses
        """
        for bus in buses:
            graphic_object = self._query_bus_graphic(bus)
            if graphic_object is not None:
                graphic_object.setSelected(True)

    def get_selected_buses(self) -> List[Tuple[int, Bus, BusGraphicItem]]:
        """
        Get the selected buses
        :return:
        """
        lst: List[Tuple[int, Bus, BusGraphicItem]] = list()
        bus_graphic_dict = self.graphics_manager.get_device_type_dict(DeviceType.BusDevice)

        bus_dict: Dict[str, Tuple[int, Bus]] = {b.idtag: (i, b) for i, b in enumerate(self.circuit.get_buses())}

        for idtag, graphic_object in bus_graphic_dict.items():
            if isinstance(graphic_object, BusGraphicItem):
                if graphic_object.isSelected():
                    bus_tuple: Tuple[int, Bus] | None = bus_dict.get(idtag, None)
                    if bus_tuple is None:
                        pass
                    else:
                        idx, bus = bus_tuple
                        lst.append((idx, bus, graphic_object))
                else:
                    pass
            else:
                pass
        return lst

    def group_selected_buses(self) -> None:
        """Create a collapsed group from selected buses and group circles."""
        selected: List[Tuple[int, Bus, BusGraphicItem]] = self.get_selected_buses()
        selected_groups: List[DiagramGroupGraphic] = [graphic for graphic in self._group_graphics.values()
                                                      if graphic.isVisible() and graphic.isSelected()]
        selected_ids: set[str] = {bus.idtag for _, bus, _ in selected}
        existing_ids: set[str] = {bus_id for group in self.diagram.groups for bus_id in group.bus_ids}
        if len(selected_ids) + len(selected_groups) < 2:
            warning_msg(self.tr('Select at least two buses or groups to create a group.'))
        elif selected_ids.intersection(existing_ids):
            warning_msg(self.tr('A bus can only belong to one diagram group.'))
        else:
            name, accepted = QInputDialog.getText(self, self.tr('Group buses'), self.tr('Group name:'))
            if accepted and name.strip():
                self.add_bus_group(name=name.strip(), buses=selected, groups=selected_groups)
                self.refresh_diagram_groups()
                if self.diagram.grouped_overview:
                    self.draw_grouped_overview()
                else:
                    pass
            else:
                pass

    def add_bus_group(self, name: str, buses: List[Tuple[int, Bus, BusGraphicItem]],
                      groups: List[DiagramGroupGraphic] | None = None) -> None:
        """
        Add a group sized to half the selected buses' bounding area.

        :param name: Group name.
        :param buses: Bus graphics belonging to the group.
        :param groups: Immediate child group graphics.
        """
        graphics: List[QGraphicsItem] = [graphic for _, _, graphic in buses]
        if groups is not None:
            graphics.extend(groups)
        else:
            pass
        bounds: QRectF = graphics[0].sceneBoundingRect()
        for graphic in graphics[1:]:
            bounds = bounds.united(graphic.sceneBoundingRect())
        diameter: float = max(80.0, float(np.sqrt(2.0 * bounds.width() * bounds.height() / np.pi)))
        group: DiagramGroup = DiagramGroup(name=name, bus_ids=[bus.idtag for _, bus, _ in buses],
                                           x=bounds.center().x(), y=bounds.center().y(), diameter=diameter,
                                           child_group_ids=[graphic.group.idtag for graphic in groups]
                                           if groups is not None else None)
        if self.diagram.add_group(group):
            pass
        else:
            warning_msg(self.tr('Could not create the group because its members are already grouped.'))

    def automatically_group_buses(self) -> None:
        """Cluster the diagram's ungrouped buses by their schematic positions."""
        existing_ids: set[str] = {bus_id for group in self.diagram.groups for bus_id in group.bus_ids}
        buses: List[Tuple[int, Bus, BusGraphicItem]] = [entry for entry in self.get_buses()
                                                        if entry[1].idtag not in existing_ids and entry[2].isVisible()]
        if len(buses) < 2:
            self.gui.show_warning_toast(self.tr('At least two ungrouped buses are needed.'))
        else:
            dialog: GroupingDistanceDialog = GroupingDistanceDialog(self)
            if (exec_dialog_safely(dialog=dialog) and is_dialog_available(self) and is_dialog_available(dialog)
                    and all(is_qt_object_available(graphic) and graphic.scene() is self.diagram_scene
                            for _, _, graphic in buses)):
                distance: float = float(dialog.distance.value())
            else:
                return
            # DBSCAN groups nearby buses and leaves isolated buses visible.
            positions: np.ndarray = np.empty((len(buses), 2), dtype=float)
            for index, (_, _, graphic) in enumerate(buses):
                center: QPointF = graphic.sceneBoundingRect().center()
                positions[index, :] = (center.x(), center.y())
            labels: np.ndarray = DBSCAN(eps=distance, min_samples=2).fit_predict(positions)
            existing_names: set[str] = {group.name for group in self.diagram.groups}
            group_number: int = 1
            for label in np.unique(labels):
                if label >= 0:
                    name: str = self.tr('Group {number}').format(number=group_number)
                    while name in existing_names:
                        group_number += 1
                        name = self.tr('Group {number}').format(number=group_number)
                    self.add_bus_group(name=name,
                                       buses=[buses[int(index)] for index in np.flatnonzero(labels == label)])
                    existing_names.add(name)
                    group_number += 1
                else:
                    pass
            if np.any(labels >= 0):
                self.refresh_diagram_groups()
                if self.diagram.grouped_overview:
                    self.draw_grouped_overview()
                else:
                    pass
            else:
                self.gui.show_warning_toast(self.tr('No ungrouped buses are close enough to form a group.'))

    def ungroup_all_groups(self) -> None:
        """Restore every group and remove its group record from the diagram."""
        while self.diagram.groups:
            child_ids: set[str] = {child_id for group in self.diagram.groups for child_id in group.child_group_ids}
            roots: List[DiagramGroup] = [group for group in self.diagram.groups if group.idtag not in child_ids]
            if roots:
                self.expand_diagram_group(group=roots[0], remove=True)
            else:
                break

    def collapse_selected_group(self) -> None:
        """Collapse an expanded group identified by its selected member buses."""
        selected_ids: set[str] = {bus.idtag for _, bus, _ in self.get_selected_buses()}
        matches: list[DiagramGroup] = [group for group in self.diagram.groups
                                       if not group.collapsed and selected_ids and
                                       selected_ids.issubset(set(group.bus_ids))]
        if len(matches) == 1:
            group: DiagramGroup = matches[0]
            members: list[BusGraphicItem] = [graphic for _, bus, graphic in self.get_buses()
                                             if bus.idtag in group.bus_ids]
            if members:
                group.x = sum(graphic.sceneBoundingRect().center().x() for graphic in members) / len(members)
                group.y = sum(graphic.sceneBoundingRect().center().y() for graphic in members) / len(members)
                group.anchor_x = group.x
                group.anchor_y = group.y
                group_graphic: DiagramGroupGraphic | None = self._group_graphics.get(group.idtag, None)
                if group_graphic is not None:
                    group_graphic.setPos(group.x, group.y)
                else:
                    pass
            else:
                pass
            group.collapsed = True
            self.refresh_diagram_groups()
            if self.diagram.grouped_overview:
                self.draw_grouped_overview()
            else:
                pass
        else:
            warning_msg(self.tr('Select buses belonging to one expanded group.'))

    def ungroup_selected_buses(self) -> None:
        """Remove the expanded group identified by its selected buses."""
        selected_ids: set[str] = {bus.idtag for _, bus, _ in self.get_selected_buses()}
        matches: list[DiagramGroup] = [group for group in self.diagram.groups
                                       if not group.collapsed and selected_ids and
                                       selected_ids.issubset(set(group.bus_ids))]
        if len(matches) == 1:
            self.diagram.remove_group(matches[0])
            self.refresh_diagram_groups()
            if self.diagram.grouped_overview:
                self.draw_grouped_overview()
            else:
                pass
        else:
            warning_msg(self.tr('Select buses belonging to one expanded group.'))

    def delete_element_utility_function(self, device: ALL_DEV_TYPES, propagate: bool = True,
                                        graphic_object: ALL_GRAPHICS | None = None) -> None:
        """
        Restore a moved group before deleting one of its members.

        :param device: Device being removed.
        :param propagate: Also remove the device from other diagrams.
        :param graphic_object: Optional existing graphic.
        """
        group: DiagramGroup | None = None
        if device.device_type == DeviceType.BusDevice:
            for candidate in self.diagram.groups:
                if device.idtag in candidate.bus_ids:
                    group = candidate
                else:
                    pass
        else:
            pass
        was_collapsed: bool = group is not None and group.collapsed
        if was_collapsed and group is not None:
            self.expand_diagram_group(group=group, remove=False)
        else:
            pass
        super().delete_element_utility_function(device=device, propagate=propagate, graphic_object=graphic_object)
        if group is not None and group in self.diagram.groups and was_collapsed:
            group.collapsed = True
        else:
            pass
        if group is not None or self.diagram.groups:
            self.refresh_diagram_groups()
        else:
            pass

    def refresh_diagram_groups(self) -> None:
        """Rebuild group visibility and temporary branch endpoints from engine data."""
        active_ids: set[str] = {group.idtag for group in self.diagram.groups}
        parents: Dict[str, DiagramGroup] = {child_id: group for group in self.diagram.groups
                                            for child_id in group.child_group_ids}
        visible_owner: Dict[str, DiagramGroup] = dict()
        for group in self.diagram.groups:
            current: DiagramGroup | None = group
            seen: set[str] = set()
            while current is not None and current.idtag not in seen:
                seen.add(current.idtag)
                if current.collapsed:
                    visible_owner[group.idtag] = current
                else:
                    pass
                current = parents.get(current.idtag, None)
        for group_id in list(self._group_graphics):
            if group_id not in active_ids:
                self._remove_from_scene(self._group_graphics.pop(group_id))
            else:
                pass
        for group in self.diagram.groups:
            graphic: DiagramGroupGraphic | None = self._group_graphics.get(group.idtag, None)
            visible: bool = group.collapsed and visible_owner.get(group.idtag, None) is group
            if graphic is None and (visible or not self.diagram.grouped_overview):
                graphic = DiagramGroupGraphic(editor=self, group=group)
                self._group_graphics[group.idtag] = graphic
                self.add_to_scene(graphic)
            else:
                pass
            if graphic is not None:
                graphic.refresh_label()
                graphic.setVisible(visible)
            else:
                pass

        by_bus: Dict[str, DiagramGroup] = {bus_id: visible_owner[group.idtag] for group in self.diagram.groups
                                           if group.idtag in visible_owner for bus_id in group.bus_ids}
        branches: set[LineGraphicTemplateItem] = set()
        for _, bus, graphic in self.get_buses():
            visible: bool = bus.idtag not in by_bus
            graphic.setVisible(visible)
            for child in graphic.get_associated_shunt_graphics():
                child.setVisible(visible)
                child.nexus.setVisible(visible)
            branches.update(graphic.get_associated_branch_graphics())

        # A multi-terminal symbol belongs inside a group only when every terminal
        # is connected to a bus in the same group.
        node_groups: Dict[QGraphicsItem, DiagramGroup] = dict()
        self._group_nodes = {group.idtag: list() for group in self.diagram.groups}
        for node in self.items():
            if isinstance(node, (Transformer3WGraphicItem, TransformerNWGraphicItem, VscGraphicItem3Term)):
                connections = node.get_associated_widgets()
                expected: int = 3 if isinstance(node, VscGraphicItem3Term) else len(connections)
                member_groups: list[DiagramGroup] = list()
                for connection in connections:
                    if isinstance(connection, LineGraphicTemplateItem):
                        from_owner = connection.get_terminal_from_parent()
                        to_owner = connection.get_terminal_to_parent()
                        bus_owner = from_owner if isinstance(from_owner, BusGraphicItem) else to_owner
                        if isinstance(bus_owner, BusGraphicItem):
                            member_group: DiagramGroup | None = by_bus.get(bus_owner.api_object.idtag, None)
                            if member_group is not None:
                                member_groups.append(member_group)
                            else:
                                pass
                        else:
                            pass
                    else:
                        pass
                if expected >= 2 and len(member_groups) == expected and all(group is member_groups[0]
                                                                            for group in member_groups):
                    node_groups[node] = member_groups[0]
                    self._group_nodes[member_groups[0].idtag].append(node)
                    node.setVisible(False)
                else:
                    node.setVisible(True)
            else:
                pass

        self._group_branches = {group.idtag: set() for group in self.diagram.groups}
        parallel: Dict[Tuple[str, str], List[LineGraphicTemplateItem]] = dict()
        for branch in branches:
            from_owner = branch.get_terminal_from_parent()
            to_owner = branch.get_terminal_to_parent()
            branch.group_from = by_bus.get(from_owner.api_object.idtag, None) if isinstance(from_owner,
                                                                                            BusGraphicItem) else node_groups.get(
                from_owner, None)
            branch.group_to = by_bus.get(to_owner.api_object.idtag, None) if isinstance(to_owner,
                                                                                        BusGraphicItem) else node_groups.get(
                to_owner, None)
            branch.group_offset = 0.0
            if branch.group_from is not None:
                self._group_branches[branch.group_from.idtag].add(branch)
            else:
                pass
            if branch.group_to is not None:
                self._group_branches[branch.group_to.idtag].add(branch)
            else:
                pass
            branch.setVisible(branch.group_from is None or branch.group_from is not branch.group_to)
            if (branch.group_from is not None or branch.group_to is not None) and branch.isVisible():
                from_id: str = branch.group_from.idtag if branch.group_from is not None else str(id(from_owner))
                to_id: str = branch.group_to.idtag if branch.group_to is not None else str(id(to_owner))
                key: Tuple[str, str] = (min(from_id, to_id), max(from_id, to_id))
                if key not in parallel:
                    parallel[key] = list()
                else:
                    pass
                parallel[key].append(branch)
            else:
                pass

        for key, parallel_branches in parallel.items():
            parallel_branches.sort(key=group_branch_sort_key)
            for index, branch in enumerate(parallel_branches):
                from_owner = branch.get_terminal_from_parent()
                from_id = branch.group_from.idtag if branch.group_from is not None else str(id(from_owner))
                direction: float = 1.0 if from_id == key[0] else -1.0
                branch.group_offset = direction * (index - (len(parallel_branches) - 1) * 0.5) * 24.0
        for branch in branches:
            branch.redraw()

    def refresh_group_branches(self, group: DiagramGroup) -> None:
        """
        Redraw boundary branches after a group circle moves.

        :param group: Group whose position changed.
        """
        branches: set[LineGraphicTemplateItem] = self._group_branches.get(group.idtag, set())
        for branch in branches:
            if is_qt_object_available(branch) and (branch.group_from is not None or branch.group_to is not None):
                branch.redraw()
            else:
                pass
        self.refresh_overview_connections()

    def expand_diagram_group(self, group: DiagramGroup, remove: bool, refresh: bool = True) -> None:
        """
        Restore members at the circle's translated position.

        :param group: Persistent group to expand.
        :param remove: Remove the group after expansion.
        :param refresh: Refresh the scene after expansion.
        """
        if self.diagram.grouped_overview and group.collapsed:
            self.draw_grouped_overview(materialize_group=group)
        else:
            pass
        dx: float = group.x - group.anchor_x
        dy: float = group.y - group.anchor_y
        members: set[str] = set(group.bus_ids)
        branches: set[LineGraphicTemplateItem] = set(self._group_branches.get(group.idtag, set()))
        child_by_bus: Dict[str, str] = dict()
        children: Dict[str, DiagramGroup] = {child.idtag: child for child in self.diagram.groups
                                             if child.idtag in group.child_group_ids}
        for child in children.values():
            for bus_id in self.diagram.get_group_bus_ids(child):
                child_by_bus[bus_id] = child.idtag
        child_by_node: Dict[QGraphicsItem, str] = dict()
        for node in self._group_nodes.get(group.idtag, list()):
            owners: set[str] = set()
            for connection in node.get_associated_widgets():
                if isinstance(connection, LineGraphicTemplateItem):
                    from_owner = connection.get_terminal_from_parent()
                    to_owner = connection.get_terminal_to_parent()
                    bus_owner = from_owner if isinstance(from_owner, BusGraphicItem) else to_owner
                    if isinstance(bus_owner, BusGraphicItem):
                        owners.add(child_by_bus.get(bus_owner.api_object.idtag, ''))
                    else:
                        pass
                else:
                    pass
            if len(owners) == 1 and '' not in owners:
                child_by_node[node] = next(iter(owners))
            else:
                pass
        was_loading: bool = self._is_loading_diagram
        self._is_loading_diagram = True
        try:
            # Child circles carry their pending displacement until they are ungrouped.
            for child in children.values():
                child_graphic: DiagramGroupGraphic | None = self._group_graphics.get(child.idtag, None)
                if child_graphic is not None:
                    child_graphic.setPos(child.x + dx, child.y + dy)
                else:
                    child.x += dx
                    child.y += dy
            # Internal multi-terminal symbols travel with their member buses.
            for node in self._group_nodes.get(group.idtag, list()):
                node_location: GraphicLocation | None = self.diagram.query_point(node.api_object)
                if node_location is not None and node not in child_by_node:
                    node_location.x += dx
                    node_location.y += dy
                    if isinstance(node, VscGraphicItem3Term):
                        connections: Any = node_location.layout_metadata.get('vsc_terminal_connections', None)
                        if isinstance(connections, dict):
                            for connection_metadata in connections.values():
                                if isinstance(connection_metadata, dict):
                                    points = connection_metadata.get('points', None)
                                    if isinstance(points, list):
                                        connection_metadata['points'] = [(point[0] + dx, point[1] + dy)
                                                                         for point in points]
                                    else:
                                        pass
                                else:
                                    pass
                        else:
                            pass
                    else:
                        pass
                    node.setPos(node_location.x, node_location.y)
                else:
                    pass
            for _, bus, graphic in self.get_buses():
                if bus.idtag in members:
                    # Injection positions and manual nexus elbows are stored in scene coordinates.
                    for child in graphic.get_associated_shunt_graphics():
                        child_location = self.diagram.query_point(child.api_object)
                        if child_location is not None:
                            child_location.x += dx
                            child_location.y += dy
                        else:
                            pass
                        dock: Dict[str, Any] = self.diagram.get_dock(child.api_object)
                        nexus_points: Any = dock.get('nexus_route_points', None)
                        if isinstance(nexus_points, list) and nexus_points:
                            dock['nexus_route_points'] = [(point[0] + dx, point[1] + dy) for point in nexus_points]
                            self.diagram.set_dock(child.api_object, dock)
                        else:
                            pass
                    location = self.diagram.query_point(bus)
                    if location is not None:
                        location.x += dx
                        location.y += dy
                        graphic.set_position(location.x, location.y)
                    else:
                        pass
                    branches.update(graphic.get_associated_branch_graphics())
                else:
                    pass
            for branch in branches:
                from_owner = branch.get_terminal_from_parent()
                to_owner = branch.get_terminal_to_parent()
                from_child: str | None = child_by_bus.get(from_owner.api_object.idtag, None) if isinstance(from_owner,
                                                                                                           BusGraphicItem) else child_by_node.get(
                    from_owner, None)
                to_child: str | None = child_by_bus.get(to_owner.api_object.idtag, None) if isinstance(to_owner,
                                                                                                       BusGraphicItem) else child_by_node.get(
                    to_owner, None)
                deferred: bool = from_child is not None and from_child == to_child
                if branch.group_from is group and branch.group_to is group and branch.api_object is not None and not deferred:
                    points: List[Tuple[float, float]] = self.diagram.get_branch_route_points(branch.api_object)
                    if points:
                        self.diagram.sync_branch_route_points(branch.api_object, [(x + dx, y + dy) for x, y in points])
                        branch.load_route_points_from_diagram()
                    else:
                        pass
                else:
                    pass
        finally:
            self._is_loading_diagram = was_loading
        group.anchor_x = group.x
        group.anchor_y = group.y
        group.collapsed = False
        if remove:
            self.diagram.remove_group(group)
        else:
            pass
        if refresh:
            self.refresh_diagram_groups()
            self.schedule_branch_callbacks_after_draw()
            if self.diagram.grouped_overview:
                self.draw_grouped_overview()
            else:
                pass
        else:
            pass

    def expand_groups_for_geometry_change(self) -> None:
        """Materialize moved groups before a command changes member geometry."""
        by_id: Dict[str, DiagramGroup] = {group.idtag: group for group in self.diagram.groups}
        children: set[str] = {child_id for group in self.diagram.groups for child_id in group.child_group_ids}
        pending: List[DiagramGroup] = [group for group in self.diagram.groups if group.idtag not in children]
        visited: set[str] = set()
        while pending:
            group: DiagramGroup = pending.pop()
            if group.idtag not in visited:
                visited.add(group.idtag)
                if group.collapsed:
                    self.expand_diagram_group(group=group, remove=False)
                else:
                    pass
                for child_id in group.child_group_ids:
                    child: DiagramGroup | None = by_id.get(child_id, None)
                    if child is not None:
                        pending.append(child)
                    else:
                        pass
            else:
                pass

    def get_buses(self) -> List[Tuple[int, Bus, BusGraphicItem]]:
        """
        Get all the buses
        :return: tuple(bus index, bus_api_object, bus_graphic_object)
        """
        lst: List[Tuple[int, Bus, BusGraphicItem]] = list()
        bus_graphics_dict = self.graphics_manager.get_device_type_dict(DeviceType.BusDevice)
        bus_dict: Dict[str, Tuple[int, Bus]] = {b.idtag: (i, b) for i, b in enumerate(self.circuit.get_buses())}

        for bus_idtag, graphic_object in bus_graphics_dict.items():
            if isinstance(graphic_object, BusGraphicItem):
                bus_tuple: Tuple[int, Bus] | None = bus_dict.get(bus_idtag, None)
                if bus_tuple is None:
                    pass
                else:
                    idx, bus = bus_tuple
                    lst.append((idx, bus, graphic_object))
            else:
                pass

        return lst

    def start_connection(self, port: Union[BarTerminalItem, RoundTerminalItem]) -> LineGraphicTemplateItem:
        """
        Start the branch creation
        @param port:
        @return:
        """
        if self.started_branch is not None:
            return self.started_branch
        else:
            pass

        self.started_branch = LineGraphicTemplateItem(from_port=port,
                                                      to_port=None,
                                                      editor=self)
        self.add_to_scene(self.started_branch)

        port.setZValue(0)

        return self.started_branch

    def scene_mouse_move_event(self, event: QGraphicsSceneMouseEvent) -> None:
        """

        @param event:
        @return:
        """
        if self.started_branch:
            pos = event.scenePos()
            self.started_branch.setEndPos(pos)

        # for graphics dev porpuses
        # self.pos_label.setPlainText(f"{event.scenePos().x()}, {event.scenePos().y()}")

    def scene_mouse_press_event(self, event: QGraphicsSceneMouseEvent) -> None:
        """

        :param event:
        :return:
        """
        # Mouse pan
        if event.button() == Qt.MouseButton.RightButton:
            viewport_rect = self.editor_graphics_view.viewport().rect()
            top_left_scene = self.editor_graphics_view.mapToScene(viewport_rect.topLeft())
            bottom_right_scene = self.editor_graphics_view.mapToScene(viewport_rect.bottomRight())
            center_x = (top_left_scene.x() + bottom_right_scene.x()) / 2
            center_y = (top_left_scene.y() + bottom_right_scene.y()) / 2
            center_scene = QPointF(center_x, center_y)
            self.startPos = event.scenePos()
            self.newCenterPos = center_scene
            self.displacement = self.newCenterPos - self.startPos
            self.editor_graphics_view.setDragMode(QGraphicsView.DragMode.NoDrag)

    def create_line(self,
                    from_port: BarTerminalItem,
                    to_port: BarTerminalItem,
                    bus_from: Union[None, Bus] = None,
                    bus_to: Union[None, Bus] = None):
        """

        :param from_port:
        :param to_port:
        :param bus_from:
        :param bus_to:
        :return:
        """
        name = 'Line ' + str(len(self.circuit.lines) + 1)
        obj = Line(bus_from=bus_from, bus_to=bus_to, name=name)

        graphic_object = LineGraphicItem(from_port=from_port,
                                         to_port=to_port,
                                         editor=self,
                                         api_object=obj)

        self.add_to_scene(graphic_object=graphic_object)

        self.update_diagram_element(device=obj,
                                    draw_labels=graphic_object.draw_labels,
                                    graphic_object=graphic_object)

        # add the new object to the circuit
        self.circuit.add_line(obj)

        # update the connection placement
        graphic_object.update_ports()

        # set the connection placement
        graphic_object.setZValue(-1)
        return graphic_object

    def create_dc_line(self, bus_from: Bus, bus_to: Bus, from_port: BarTerminalItem, to_port: BarTerminalItem):
        """

        :param bus_from:
        :param bus_to:
        :param from_port:
        :param to_port:
        :return:
        """
        name = 'Dc line ' + str(len(self.circuit.dc_lines) + 1)
        obj = DcLine(bus_from=bus_from,
                     bus_to=bus_to,
                     name=name)

        graphic_object = DcLineGraphicItem(from_port=from_port,
                                           to_port=to_port,
                                           editor=self,
                                           api_object=obj)

        self.add_to_scene(graphic_object=graphic_object)

        self.update_diagram_element(device=obj,
                                    draw_labels=graphic_object.draw_labels,
                                    graphic_object=graphic_object)

        # add the new object to the circuit
        self.circuit.add_dc_line(obj)

        # update the connection placement
        graphic_object.update_ports()

        # set the connection placement
        graphic_object.setZValue(-1)
        return graphic_object

    def create_winding(self, from_port: BarTerminalItem, to_port: BarTerminalItem, api_object: Winding):
        """

        :param from_port:
        :param to_port:
        :param api_object:
        :return:
        """

        winding_graphics = WindingGraphicItem(from_port=from_port,
                                              to_port=to_port,
                                              editor=self,
                                              api_object=api_object)

        self.add_to_scene(graphic_object=winding_graphics)

        self.update_diagram_element(device=winding_graphics._api_object,
                                    draw_labels=winding_graphics.draw_labels,
                                    graphic_object=winding_graphics)

        self.started_branch.update_ports()

        # set the connection placement
        winding_graphics.setZValue(-1)

        return winding_graphics

    def create_transformer(self, bus_from: Bus, bus_to: Bus, from_port: BarTerminalItem, to_port: BarTerminalItem):
        """

        :param bus_from:
        :param bus_to:
        :param from_port:
        :param to_port:
        :return:
        """
        name = 'Transformer ' + str(len(self.circuit.transformers2w) + 1)
        obj = Transformer2W(bus_from=bus_from,
                            bus_to=bus_to,
                            name=name)

        graphic_object = TransformerGraphicItem(from_port=from_port,
                                                to_port=to_port,
                                                editor=self,
                                                api_object=obj)

        self.add_to_scene(graphic_object=graphic_object)

        self.update_diagram_element(device=obj,
                                    draw_labels=graphic_object.draw_labels,
                                    graphic_object=graphic_object)

        # add the new object to the circuit
        self.circuit.add_transformer2w(obj)

        # update the connection placement
        graphic_object.update_ports()

        # set the connection placement
        graphic_object.setZValue(-1)
        return graphic_object

    def _build_converter_graphics_2term(self,
                                        obj: Union[VSC, LCC],
                                        from_port: BarTerminalItem,
                                        to_port: BarTerminalItem) -> VscGraphicItem:
        """
        Create, register, and add a 2-terminal converter graphic item to the scene.

        :param obj: VSC or LCC API object.
        :param from_port: Source terminal.
        :param to_port: Target terminal.
        :return: Created VscGraphicItem.
        """
        graphic_object: VscGraphicItem = VscGraphicItem(from_port=from_port,
                                                        to_port=to_port,
                                                        editor=self,
                                                        api_object=obj)

        self.add_to_scene(graphic_object=graphic_object)

        self.update_diagram_element(device=obj,
                                    draw_labels=graphic_object.draw_labels,
                                    graphic_object=graphic_object)

        graphic_object.setZValue(-1)
        return graphic_object

    def create_vsc_graphics_2term(self, bus_from: Bus, bus_to: Bus, from_port: BarTerminalItem,
                                  to_port: BarTerminalItem) -> VscGraphicItem:
        """
        Create a 2-terminal VSC converter between ``bus_from`` and ``bus_to``.

        :param bus_from: Source bus.
        :param bus_to: Target bus.
        :param from_port: Source terminal.
        :param to_port: Target terminal.
        :return: Created VscGraphicItem.
        """
        name: str = 'VSC ' + str(len(self.circuit.vsc_devices) + 1)
        obj: VSC = VSC(bus_from=bus_from,
                       bus_to=bus_to,
                       name=name)
        graphic_object: VscGraphicItem = self._build_converter_graphics_2term(
            obj=obj,
            from_port=from_port,
            to_port=to_port,
        )
        self.circuit.add_vsc(obj)
        return graphic_object

    def create_lcc_graphics_2term(self, bus_from: Bus, bus_to: Bus, from_port: BarTerminalItem,
                                  to_port: BarTerminalItem) -> VscGraphicItem:
        """
        Create a 2-terminal LCC converter between ``bus_from`` and ``bus_to``.

        :param bus_from: Source bus.
        :param bus_to: Target bus.
        :param from_port: Source terminal.
        :param to_port: Target terminal.
        :return: Created VscGraphicItem.
        """
        name: str = 'LCC ' + str(self.circuit.get_lcc_number() + 1)
        obj: LCC = LCC(bus_from=bus_from,
                       bus_to=bus_to,
                       name=name)
        graphic_object: VscGraphicItem = self._build_converter_graphics_2term(
            obj=obj,
            from_port=from_port,
            to_port=to_port,
        )
        self.circuit.add_lcc(obj)
        return graphic_object

    def create_fluid_path(self, source: FluidNode, target: FluidNode, from_port: BarTerminalItem,
                          to_port: BarTerminalItem):
        """

        :param source:
        :param target:
        :param from_port:
        :param to_port:
        :return:
        """
        name = 'FluidPath ' + str(len(self.circuit.fluid_paths) + 1)
        obj = FluidPath(source=source,
                        target=target,
                        name=name)

        graphic_object = FluidPathGraphicItem(from_port=from_port,
                                              to_port=to_port,
                                              editor=self,
                                              api_object=obj)

        self.add_to_scene(graphic_object=graphic_object)

        self.update_diagram_element(device=obj,
                                    draw_labels=graphic_object.draw_labels,
                                    graphic_object=graphic_object)

        # update the connection placement
        graphic_object.update_ports()

        # set the connection placement
        graphic_object.setZValue(-1)
        self.circuit.add_fluid_path(obj=obj)
        return graphic_object

    def _create_pending_branch_between_buses(self, pending_type: DeviceType) -> None:
        """
        Create and convert a bus-to-bus branch according to a dragged branch device type.

        :param pending_type: Dropped branch device type.
        :return: None.
        """
        bus_from: Bus = self.started_branch.get_bus_from()
        bus_to: Bus = self.started_branch.get_bus_to()
        from_port: Union[BarTerminalItem, RoundTerminalItem] = self.started_branch.get_terminal_from()
        to_port: Union[BarTerminalItem, RoundTerminalItem] = self.started_branch.get_terminal_to()

        if pending_type == DeviceType.LineDevice:
            self.create_line(bus_from=bus_from, bus_to=bus_to, from_port=from_port, to_port=to_port)
        elif pending_type == DeviceType.DCLineDevice:
            self.create_dc_line(bus_from=bus_from, bus_to=bus_to, from_port=from_port, to_port=to_port)
        elif pending_type == DeviceType.Transformer2WDevice:
            self.create_transformer(bus_from=bus_from, bus_to=bus_to, from_port=from_port, to_port=to_port)
        else:
            line_graphic: LineGraphicItem = self.create_line(
                bus_from=bus_from,
                bus_to=bus_to,
                from_port=from_port,
                to_port=to_port,
            )
            if pending_type == DeviceType.HVDCLineDevice:
                self.convert_line_to_hvdc(line=line_graphic.api_object, line_graphic=line_graphic)
            elif pending_type == DeviceType.VscDevice:
                self.convert_line_to_vsc(line=line_graphic.api_object, line_graphic=line_graphic)
            elif pending_type == DeviceType.LccDevice:
                self.convert_line_to_lcc(line=line_graphic.api_object, line_graphic=line_graphic)
            elif pending_type == DeviceType.SeriesReactanceDevice:
                self.convert_line_to_series_reactance(line=line_graphic.api_object, line_graphic=line_graphic)
            elif pending_type == DeviceType.SwitchDevice:
                self.convert_line_to_switch(line=line_graphic.api_object, line_graphic=line_graphic)
            elif pending_type == DeviceType.UpfcDevice:
                self.convert_line_to_upfc(line=line_graphic.api_object, line_graphic=line_graphic)
            elif pending_type == DeviceType.TcscDevice:
                self.convert_line_to_tcsc(line=line_graphic.api_object, line_graphic=line_graphic)
            elif pending_type == DeviceType.SsscDevice:
                self.convert_line_to_sssc(line=line_graphic.api_object, line_graphic=line_graphic)
            elif pending_type == DeviceType.IpfcDevice:
                self.convert_line_to_ipfc(line=line_graphic.api_object, line_graphic=line_graphic)
            else:
                pass

    def create_branch_on_mouse_release_event(self, event: QGraphicsSceneMouseEvent) -> None:
        """
        Finalize the branch creation if its drawing ends in a terminal
        @param event:
        @return:
        """
        if self.started_branch is None:
            self._pending_branch_device_type = None
            return None
        else:
            pass

        items = self.diagram_scene.items(event.scenePos())  # get the widgets at the mouse position
        arriving_port: Union[BarTerminalItem, RoundTerminalItem, None] = None

        for arriving_widget in items:
            if isinstance(arriving_widget, Union[BarTerminalItem, RoundTerminalItem]):
                arriving_port = arriving_widget
                break
            else:
                pass

        # When finishing a catalogue-dropped branch, clicking anywhere on the target bus or fluid node also resolves its terminal.
        if arriving_port is None and self._pending_branch_device_type is not None:
            if self._pending_branch_device_type == DeviceType.FluidPathDevice:
                target_fluid: Union[FluidNodeGraphicItem, None] = self._find_fluid_node_graphic_at_scene_pos(scene_pos=event.scenePos())
                if target_fluid is not None:
                    arriving_port = target_fluid.terminal
                else:
                    pass
            else:
                target_bus: Union[BusGraphicItem, None] = self._find_bus_graphic_at_scene_pos(scene_pos=event.scenePos())
                if target_bus is not None:
                    arriving_port = target_bus.terminal
                else:
                    pass
        else:
            pass

        if arriving_port is not None:
            # arriving to a bus or bus-bar

            if True:

                if arriving_port.get_parent() is not self.started_branch.get_terminal_from_parent():  # forbid connecting to itself

                    self.started_branch.set_to_port(arriving_port)

                    if self.started_branch.connected_between_buses():  # electrical branch between electrical buses

                        if self._pending_branch_device_type is not None:
                            self._create_pending_branch_between_buses(pending_type=self._pending_branch_device_type)

                        elif self.started_branch.should_be_a_converter():
                            # different DC status -> default to LCC

                            self.create_lcc_graphics_2term(bus_from=self.started_branch.get_bus_from(),
                                                           bus_to=self.started_branch.get_bus_to(),
                                                           from_port=self.started_branch.get_terminal_from(),
                                                           to_port=self.started_branch.get_terminal_to())

                        elif self.started_branch.should_be_a_dc_line():
                            # both buses are DC

                            self.create_dc_line(bus_from=self.started_branch.get_bus_from(),
                                                bus_to=self.started_branch.get_bus_to(),
                                                from_port=self.started_branch.get_terminal_from(),
                                                to_port=self.started_branch.get_terminal_to())

                        elif self.started_branch.should_be_a_transformer():

                            self.create_transformer(bus_from=self.started_branch.get_bus_from(),
                                                    bus_to=self.started_branch.get_bus_to(),
                                                    from_port=self.started_branch.get_terminal_from(),
                                                    to_port=self.started_branch.get_terminal_to())

                        else:

                            self.create_line(bus_from=self.started_branch.get_bus_from(),
                                             bus_to=self.started_branch.get_bus_to(),
                                             from_port=self.started_branch.get_terminal_from(),
                                             to_port=self.started_branch.get_terminal_to())

                    elif self.started_branch.conneted_between_tr3_and_bus():

                        tr3_graphic_object: Transformer3WGraphicItem = self.started_branch.get_from_graphic_object()

                        if self.started_branch.is_to_port_a_bus():
                            # if the bus "from" is the TR3W, the "to" is the bus
                            bus = self.started_branch.get_bus_to()
                        else:
                            raise Exception('Nor the from or to connection points are a bus!')

                        i = tr3_graphic_object.get_connection_winding(
                            from_port=self.started_branch.get_terminal_from(),
                            to_port=self.started_branch.get_terminal_to()
                        )

                        if tr3_graphic_object.connection_lines[i] is None:
                            winding = tr3_graphic_object.api_object.get_winding(i)

                            winding_graphics = self.create_winding(
                                from_port=self.started_branch.get_terminal_from(),
                                to_port=self.started_branch.get_terminal_to(),
                                api_object=winding
                            )

                            if winding not in self.circuit.windings:
                                self.circuit.add_winding(winding)

                            tr3_graphic_object.set_connection(i=i,
                                                              bus=bus,
                                                              conn=winding_graphics,
                                                              set_voltage=True)

                    elif self.started_branch.connected_between_bus_and_tr3():

                        tr3_graphic_object = self.started_branch.get_to_graphic_object()

                        if self.started_branch.is_from_port_a_bus():
                            # if the bus "to" is the TR3W, the "from" is the bus
                            bus = self.started_branch.get_bus_from()
                        else:
                            raise Exception('Nor the from or to connection points are a bus!')

                        i = tr3_graphic_object.get_connection_winding(
                            from_port=self.started_branch.get_terminal_from(),
                            to_port=self.started_branch.get_terminal_to()
                        )

                        if tr3_graphic_object.connection_lines[i] is None:

                            winding = tr3_graphic_object.api_object.get_winding(i)

                            winding_graphics = self.create_winding(
                                from_port=self.started_branch.get_terminal_from(),
                                to_port=self.started_branch.get_terminal_to(),
                                api_object=winding)

                            if winding not in self.circuit.windings:
                                self.circuit.add_winding(winding)

                            tr3_graphic_object.set_connection(i=i,
                                                              bus=bus,
                                                              conn=winding_graphics,
                                                              set_voltage=True)

                    elif self.started_branch.connected_between_bus_and_vsc3():
                        self.create_vsc_terminal_connection(
                            bus_port=self.started_branch.get_terminal_from(),
                            vsc_terminal=self.started_branch.get_terminal_to()
                        )

                    elif self.started_branch.connected_between_vsc3_and_bus():
                        self.create_vsc_terminal_connection(
                            bus_port=self.started_branch.get_terminal_to(),
                            vsc_terminal=self.started_branch.get_terminal_from()
                        )

                    elif self.started_branch.connected_between_fluid_nodes():  # fluid path

                        self.create_fluid_path(source=self.started_branch.get_fluid_node_from(),
                                               target=self.started_branch.get_fluid_node_to(),
                                               from_port=self.started_branch.get_terminal_from(),
                                               to_port=self.started_branch.get_terminal_to())

                    elif self.started_branch.connected_between_fluid_node_and_bus():

                        # electrical bus
                        bus = self.started_branch.get_bus_to()

                        # check if the fluid node has a bus
                        fn = self.started_branch.get_fluid_node_from()

                        if fn.bus is None:
                            # the fluid node does not have a bus, make one
                            fn_bus = Bus(fn.name, Vnom=bus.Vnom)
                            self.circuit.add_bus(fn_bus)
                            fn.bus = fn_bus
                        else:
                            fn_bus = fn.bus
                            fn_bus.Vnom = bus.Vnom

                        self.create_line(bus_from=fn_bus,
                                         bus_to=bus,
                                         from_port=self.started_branch.get_terminal_from(),
                                         to_port=self.started_branch.get_terminal_to())

                    elif self.started_branch.connected_between_bus_and_fluid_node():
                        # electrical bus
                        bus = self.started_branch.get_bus_from()

                        # check if the fluid node has a bus
                        fn = self.started_branch.get_fluid_node_to()

                        if fn.bus is None:
                            # the fluid node does not have a bus, make one
                            fn_bus = Bus(fn.name, Vnom=bus.Vnom)
                            self.circuit.add_bus(fn_bus)
                            fn.bus = fn_bus
                        else:
                            fn_bus = fn.bus
                            fn_bus.Vnom = bus.Vnom

                        self.create_line(bus_from=bus,
                                         bus_to=fn_bus,
                                         from_port=self.started_branch.get_terminal_from(),
                                         to_port=self.started_branch.get_terminal_to())

                    else:
                        warn('unknown connection')
                else:
                    pass

                if self.started_branch is not None:
                    self.started_branch.unregister_port_from()
                    self.started_branch.unregister_port_to()
                    self._remove_from_scene(self.started_branch)
                else:
                    pass

                # release this pointer
                self.started_branch = None
                self._pending_branch_device_type = None
                return None
            else:
                pass

        if self.started_branch is not None:
            self.started_branch.unregister_port_from()
            self.started_branch.unregister_port_to()
            self._remove_from_scene(self.started_branch)
        else:
            pass

        # release this pointer after no terminal accepted the branch
        self.started_branch = None
        self._pending_branch_device_type = None

    def apply_expansion_factor(self, factor: float) -> None:
        """
        separate or get closer the drawn elements
        :param factor: expansion factor (i.e 1.1 to expand, 0.9 to get closer)
        :return: None.
        """
        min_x: float = float(sys.maxsize)
        min_y: float = float(sys.maxsize)
        max_x: float = float(-sys.maxsize)
        max_y: float = float(-sys.maxsize)

        check_selected_only: bool = len(self.diagram_scene.selectedItems()) > 0

        bus_movement_by_idtag: Dict[str, QPointF] = dict()
        # Capture internal manual routes before moving graphics can refresh their endpoints.
        parents: Dict[str, DiagramGroup] = {child_id: group for group in self.diagram.groups
                                            for child_id in group.child_group_ids}
        collapsed_owner: Dict[str, str] = dict()
        for group in self.diagram.groups:
            current: DiagramGroup | None = group
            owner: DiagramGroup | None = None
            visited: set[str] = set()
            while current is not None and current.idtag not in visited:
                visited.add(current.idtag)
                if current.collapsed:
                    owner = current
                else:
                    pass
                current = parents.get(current.idtag, None)
            if owner is not None:
                for bus_id in group.bus_ids:
                    collapsed_owner[bus_id] = owner.idtag
            else:
                pass
        internal_routes: Dict[BranchParent, List[Tuple[float, float]]] = dict()
        for points in self.diagram.data.values():
            for location in points.locations.values():
                branch = location.api_object
                if isinstance(branch, BranchParent) and branch.bus_from is not None and branch.bus_to is not None:
                    from_group: str | None = collapsed_owner.get(branch.bus_from.idtag, None)
                    to_group: str | None = collapsed_owner.get(branch.bus_to.idtag, None)
                    if (from_group is not None and from_group == to_group
                            and (not isinstance(branch, (VSC, LCC)) or not branch.is_3term()
                                 or collapsed_owner.get(branch.bus_dc_n.idtag, None) == from_group)):
                        route: List[Tuple[float, float]] = self.diagram.get_branch_route_points(branch)
                        if route:
                            internal_routes[branch] = route
                        else:
                            pass
                    else:
                        pass
                else:
                    pass

        for dev_tpe in (DeviceType.BusDevice,
                        DeviceType.BusBarDevice,
                        DeviceType.Transformer3WDevice,
                        DeviceType.TransformerNwDevice):

            node_graphic_objects_dict: Dict[str, GenericDiagramWidget] = self.graphics_manager.graphic_dict.get(
                dev_tpe,
                dict(),
            )

            for key, item in node_graphic_objects_dict.items():
                if item.api_object.device_type == DeviceType.FluidNodeDevice:
                    # The internal electrical bus of a fluid node can point to the same graphic item.
                    # Move that item once in the fluid-node pass below.
                    pass
                else:
                    old_x: float = float(item.pos().x())
                    old_y: float = float(item.pos().y())
                    x: float = old_x * factor
                    y: float = old_y * factor
                    item.setPos(QPointF(x, y))

                    if dev_tpe == DeviceType.BusDevice:
                        bus_movement_by_idtag[key] = QPointF(x - old_x, y - old_y)
                    else:
                        pass

                    if check_selected_only:
                        if item.isSelected():
                            max_x = max(max_x, x)
                            min_x = min(min_x, x)
                            max_y = max(max_y, y)
                            min_y = min(min_y, y)
                        else:
                            pass
                    else:
                        max_x = max(max_x, x)
                        min_x = min(min_x, x)
                        max_y = max(max_y, y)
                        min_y = min(min_y, y)

                    # apply changes to the diagram coordinates
                    self.diagram.update_xy(api_object=item._api_object, x=x, y=y)

        fluid_graphic_objects_dict: Dict[str, FluidNodeGraphicItem] = self.graphics_manager.graphic_dict.get(
            DeviceType.FluidNodeDevice,
            dict(),
        )

        for item in fluid_graphic_objects_dict.values():
            old_x: float = float(item.pos().x())
            old_y: float = float(item.pos().y())
            fluid_node: FluidNode = item.api_object

            if fluid_node.bus is not None:
                bus_movement: QPointF | None = bus_movement_by_idtag.get(fluid_node.bus.idtag, None)
            else:
                bus_movement = None

            x: float
            y: float
            if bus_movement is not None:
                # Fluid nodes linked to a visible bus follow that bus so their visual offset is preserved.
                x = old_x + bus_movement.x()
                y = old_y + bus_movement.y()
            else:
                x = old_x * factor
                y = old_y * factor

            item.setPos(QPointF(x, y))

            if check_selected_only:
                if item.isSelected():
                    max_x = max(max_x, x)
                    min_x = min(min_x, x)
                    max_y = max(max_y, y)
                    min_y = min(min_y, y)
                else:
                    pass
            else:
                max_x = max(max_x, x)
                min_x = min(min_x, x)
                max_y = max(max_y, y)
                min_y = min(min_y, y)

            # apply changes to the diagram coordinates
            self.diagram.update_xy(api_object=item._api_object, x=x, y=y)

        # Grouped overviews may not have graphics for their hidden member devices.
        for device_type in (DeviceType.BusDevice, DeviceType.BusBarDevice, DeviceType.Transformer3WDevice,
                            DeviceType.TransformerNwDevice, DeviceType.FluidNodeDevice):
            points = self.diagram.query_by_type(device_type)
            if points is not None:
                for location in points.locations.values():
                    if (isinstance(location, GraphicLocation) and location.api_object is not None
                            and self.graphics_manager.query(location.api_object) is None):
                        old_x = float(location.x)
                        old_y = float(location.y)
                        location.x *= factor
                        location.y *= factor
                        if device_type == DeviceType.BusDevice:
                            bus_movement_by_idtag[location.api_object.idtag] = QPointF(location.x - old_x,
                                                                                       location.y - old_y)
                        else:
                            pass
                    else:
                        pass
            else:
                pass

        # Manual injection routes use scene coordinates and must follow their bus.
        for points in self.diagram.data.values():
            for location in points.locations.values():
                injection = location.api_object
                if isinstance(location, GraphicLocation) and isinstance(injection, InjectionParent) and injection.bus is not None:
                    movement: QPointF | None = bus_movement_by_idtag.get(injection.bus.idtag, None)
                    if movement is not None:
                        if self.graphics_manager.query(injection) is None:
                            location.x += movement.x()
                            location.y += movement.y()
                        else:
                            pass
                        dock: Dict[str, Any] = self.diagram.get_dock(injection)
                        points_data: Any = dock.get('nexus_route_points', None)
                        if isinstance(points_data, list) and points_data:
                            dock['nexus_route_points'] = [(x + movement.x(), y + movement.y()) for x, y in points_data]
                            self.diagram.set_dock(injection, dock)
                        else:
                            pass
                    else:
                        pass
                else:
                    pass

        for branch, route in internal_routes.items():
            self.diagram.sync_branch_route_points(branch, [(x * factor, y * factor) for x, y in route])
            branch_graphic: LineGraphicTemplateItem | None = self._query_line_graphic(branch)
            if branch_graphic is not None:
                branch_graphic.load_route_points_from_diagram()
            else:
                pass

        # Scale group anchors and positions together so pending group moves remain intact.
        for group in self.diagram.groups:
            group.x *= factor
            group.y *= factor
            group.anchor_x *= factor
            group.anchor_y *= factor
            group_graphic: DiagramGroupGraphic | None = self._group_graphics.get(group.idtag, None)
            if group_graphic is not None:
                group_graphic.setPos(group.x, group.y)
                if group_graphic.isVisible() and (not check_selected_only or group_graphic.isSelected()):
                    max_x = max(max_x, group.x)
                    min_x = min(min_x, group.x)
                    max_y = max(max_y, group.y)
                    min_y = min(min_y, group.y)
                else:
                    pass
            else:
                pass

        # Virtual endpoints are diagram-owned, so they are not in the device graphics manager.
        for node in self.diagram.virtual_nodes:
            node.x *= factor
            node.y *= factor
            virtual: VirtualNodeGraphic | None = next((self._virtual_node_graphics[bus_id] for bus_id in node.bus_ids
                                                        if bus_id in self._virtual_node_graphics), None)
            if virtual is not None:
                virtual.setPos(node.x, node.y)
                if virtual.isVisible() and (not check_selected_only or virtual.isSelected()):
                    max_x = max(max_x, node.x)
                    min_x = min(min_x, node.x)
                    max_y = max(max_y, node.y)
                    min_y = min(min_y, node.y)
                else:
                    pass
            else:
                pass

        # set the limits of the view
        if min_x <= max_x and min_y <= max_y:
            self.set_limits(min_x, max_x, min_y, max_y)
        else:
            pass

    def expand_node_distances(self) -> None:
        """
        Expand the grid
        """
        self.apply_expansion_factor(self.expand_factor)

    def shrink_node_distances(self) -> None:
        """
        Shrink node distances
        """
        self.apply_expansion_factor(1.0 / self.expand_factor)

    def set_limits(self,
                   min_x: int,
                   max_x: Union[float, int],
                   min_y: Union[float, int],
                   max_y: int,
                   margin_factor: float = 0.1) -> None:
        """
        Set the picture limits
        :param min_x: Minimum x value of the buses location
        :param max_x: Maximum x value of the buses location
        :param min_y: Minimum y value of the buses location
        :param max_y: Maximum y value of the buses location
        :param margin_factor: factor of separation between the buses
        """
        dx = max_x - min_x
        dy = max_y - min_y
        mx = margin_factor * dx
        my = margin_factor * dy
        h = dy + 2 * my + 120
        w = dx + 2 * mx + 120
        self.diagram_scene.setSceneRect(QRectF(min_x - mx, min_y - my, w, h))

    def set_boundaries(self, min_x, min_y, width, height):
        """

        :param min_x:
        :param min_y:
        :param width:
        :param height:
        :return:
        """
        # Create the bounding rectangle
        boundaries = QRectF(min_x, min_y, width, height)

        # Fit the view
        self.editor_graphics_view.fitInView(boundaries, Qt.AspectRatioMode.KeepAspectRatio)

    def center_nodes(self, margin_factor: float = 0.1,
                     elements: Union[None, List[Union[Bus, FluidNode]]] = None) -> None:
        """
        Center the view in the nodes.

        :param margin_factor: Margin factor around bounding rectangle
        :param elements: List of API objects to center on, or None to center all
        """

        if elements is None:
            visible_bounds: QRectF | None = None
            for item in self.diagram_scene.items():
                if item.isVisible():
                    item_bounds: QRectF = item.sceneBoundingRect()
                    if visible_bounds is None:
                        visible_bounds = item_bounds
                    else:
                        visible_bounds = visible_bounds.united(item_bounds)
                else:
                    pass
            if visible_bounds is None or visible_bounds.isNull():
                return
            else:
                pass

            boundaries: QRectF = visible_bounds
            mx: float = boundaries.width() * margin_factor
            my: float = boundaries.height() * margin_factor
            boundaries.adjust(-mx, -my, mx, my)
            self.diagram_scene.setSceneRect(boundaries)
            self.editor_graphics_view.fitInView(boundaries, Qt.AspectRatioMode.KeepAspectRatio)
            self.editor_graphics_view.scale(1.0, 1.0)
            return
        else:
            pass

        min_x: float = sys.maxsize
        min_y: float = sys.maxsize
        max_x: float = -sys.maxsize
        max_y: float = -sys.maxsize
        found_any: bool = False

        elements_s: set = set(elements)
        for group in self.diagram.groups:
            if group.collapsed and any(
                    isinstance(element, Bus) and element.idtag in self.diagram.get_group_bus_ids(group)
                    for element in elements):
                group_graphic: DiagramGroupGraphic | None = self._group_graphics.get(group.idtag, None)
                if group_graphic is not None and group_graphic.isVisible():
                    group_bounds: QRectF = group_graphic.sceneBoundingRect()
                    min_x = min(min_x, group_bounds.left())
                    min_y = min(min_y, group_bounds.top())
                    max_x = max(max_x, group_bounds.right())
                    max_y = max(max_y, group_bounds.bottom())
                    found_any = True
                else:
                    pass
            else:
                pass
        for item in self.diagram_scene.items():
            if isinstance(item, (BusGraphicItem,
                                 FluidNodeGraphicItem,
                                 Transformer3WGraphicItem,
                                 TransformerNWGraphicItem)):

                if item.isVisible() and item.api_object in elements_s:
                    # Include attached equipment and account for item rotation.
                    item_bounds: QRectF = item.sceneBoundingRect().united(
                        item.mapRectToScene(item.childrenBoundingRect())
                    )
                    max_x = max(max_x, item_bounds.right())
                    min_x = min(min_x, item_bounds.left())
                    max_y = max(max_y, item_bounds.bottom())
                    min_y = min(min_y, item_bounds.top())
                    found_any = True
                else:
                    pass
            else:
                pass

        if not found_any:
            # Empty-scene stubs and scenes with no visible items have no
            # bounds to fit. Use the scene's current bounds as a safe fallback.
            visible_bounds: QRectF = self.diagram_scene.sceneRect()
            if visible_bounds.isNull() or visible_bounds.isEmpty():
                return
            mx: float = visible_bounds.width() * margin_factor
            my: float = visible_bounds.height() * margin_factor
            visible_bounds.adjust(-mx, -my, mx, my)
            self.diagram_scene.setSceneRect(visible_bounds)
            self.editor_graphics_view.fitInView(visible_bounds, Qt.AspectRatioMode.KeepAspectRatio)
            self.editor_graphics_view.scale(1.0, 1.0)
            return
        else:
            pass

        # set the limits of the view
        dx: float = max_x - min_x
        dy: float = max_y - min_y
        mx: float = margin_factor * dx
        my: float = margin_factor * dy

        h: float = dy + 2 * my
        w: float = dx + 2 * mx
        boundaries: QRectF = QRectF(min_x - mx, min_y - my, w, h)

        self.diagram_scene.setSceneRect(boundaries)
        self.editor_graphics_view.fitInView(boundaries, Qt.AspectRatioMode.KeepAspectRatio)
        self.editor_graphics_view.scale(1.0, 1.0)

    def graphical_search(self, search_text: str):
        """
        Search object in the diagram and center around it
        :param search_text: object name, object code or object idtag
        """
        # Initialize boundaries
        min_x = min_y = max_x = max_y = None

        # Hidden equipment is represented by its group's visible circle.
        hidden_groups: Dict[str, DiagramGroup] = dict()
        for group in self.diagram.groups:
            graphic: DiagramGroupGraphic | None = self._group_graphics.get(group.idtag, None)
            if group.collapsed and graphic is not None and graphic.isVisible():
                for bus_id in self.diagram.get_group_bus_ids(group):
                    hidden_groups[bus_id] = group
                for node in self._group_nodes.get(group.idtag, list()):
                    hidden_groups[node.api_object.idtag] = group
                for branch in self._group_branches.get(group.idtag, set()):
                    if branch.group_from is group and branch.group_to is group and branch.api_object is not None:
                        hidden_groups[branch.api_object.idtag] = group
                    else:
                        pass
            else:
                pass
        for _, bus, graphic in self.get_buses():
            group = hidden_groups.get(bus.idtag, None)
            if group is not None:
                for child in graphic.get_associated_shunt_graphics():
                    hidden_groups[child.api_object.idtag] = group
            else:
                pass

        for key, points_group in self.diagram.data.items():
            for idTag, location in points_group.locations.items():
                if location.api_object is not None:

                    # Check if searchText is in the name, code, or idtag of the api_object
                    if (search_text in location.api_object.name.lower() or
                            search_text in location.api_object.code.lower() or
                            search_text in str(location.api_object.idtag).lower()):

                        # Calculate boundaries
                        group_graphic: DiagramGroupGraphic | None = None
                        group = hidden_groups.get(location.api_object.idtag, None)
                        if group is not None:
                            group_graphic = self._group_graphics.get(group.idtag, None)
                        else:
                            pass
                        if group_graphic is not None:
                            bounds: QRectF = group_graphic.sceneBoundingRect()
                            left, right, top, bottom = bounds.left(), bounds.right(), bounds.top(), bounds.bottom()
                        else:
                            left, right = location.x, location.x + location.w
                            top, bottom = location.y, location.y + location.h

                        if min_x is None or left < min_x:
                            min_x = left
                        if min_y is None or top < min_y:
                            min_y = top
                        if max_x is None or right > max_x:
                            max_x = right
                        if max_y is None or bottom > max_y:
                            max_y = bottom

        # Group names have no circuit device, so include their visible circles directly.
        for group in self.diagram.groups:
            if group.collapsed and search_text in group.name.lower():
                group_graphic = self._group_graphics.get(group.idtag, None)
                if group_graphic is not None and not group_graphic.isVisible():
                    for visible_group in self.diagram.groups:
                        visible_graphic: DiagramGroupGraphic | None = self._group_graphics.get(visible_group.idtag,
                                                                                               None)
                        if (visible_graphic is not None and visible_graphic.isVisible()
                                and self.diagram.get_group_bus_ids(group).issubset(
                                    self.diagram.get_group_bus_ids(visible_group))):
                            group_graphic = visible_graphic
                        else:
                            pass
                else:
                    pass
                if group_graphic is not None:
                    bounds = group_graphic.sceneBoundingRect()
                    min_x = bounds.left() if min_x is None else min(min_x, bounds.left())
                    max_x = bounds.right() if max_x is None else max(max_x, bounds.right())
                    min_y = bounds.top() if min_y is None else min(min_y, bounds.top())
                    max_y = bounds.bottom() if max_y is None else max(max_y, bounds.bottom())
                else:
                    pass
            else:
                pass

        # After all matching elements have been processed

        if None not in (min_x, min_y, max_x, max_y):
            # Calculate width and height
            width = max_x - min_x
            height = max_y - min_y

            # Fit the view
            self.set_boundaries(min_x, min_y, width, height)

    def auto_layout(self, sel: str):
        """
        Automatic layout of the nodes
        """

        self.expand_groups_for_geometry_change()
        nx_graph, node_like_api_objects = self.diagram.build_graph()
        calculated_positions: Dict[int, np.ndarray] = calculate_schematic_layout(graph=nx_graph, sel=sel)

        # Each graph node index matches the position of the API object in node_like_api_objects.
        # This keeps the layout transfer explicit and avoids special-case remapping logic.
        node_idx: int
        elm: Bus | FluidNode | Transformer3W

        for node_idx, elm in enumerate(node_like_api_objects):
            loc: GraphicLocation | None = self.diagram.query_point(elm)
            graphic_object = self._query_generic_graphic(elm=elm)
            pos_vec: np.ndarray | None = calculated_positions.get(node_idx, None)

            if loc is not None and graphic_object is not None and pos_vec is not None:
                x_pos: float = float(pos_vec[0]) * 500.0
                y_pos: float = float(pos_vec[1]) * 500.0

                # The persisted schematic coordinates and the live graphics item
                # must be updated together so subsequent redraws stay consistent.
                loc.x = x_pos
                loc.y = y_pos
                graphic_object.set_position(x_pos, y_pos)
            else:
                pass

        self.center_nodes()

    def fill_xy_from_lat_lon(self,
                             destructive: bool = True,
                             factor: float = 0.01,
                             remove_offset: bool = True):
        """
        fill the x and y value from the latitude and longitude values
        :param destructive: if true, the values are overwritten regardless, otherwise only if x and y are 0
        :param factor: Explosion factor
        :param remove_offset: delete the sometimes huge offset coming from pyproj
        :return Logger object
        """

        self.expand_groups_for_geometry_change()

        # Project the coordinates for *every* bus in the circuit (not only the
        # ones present in this diagram) so that diagrams created afterwards
        # already use the projected x, y. The engine method also falls back to
        # the substation coordinates when a bus has no lat/lon of its own.
        logger = self.circuit.fill_xy_from_lat_lon(destructive=destructive,
                                                   factor=factor,
                                                   remove_offset=remove_offset)

        # move the graphics of the buses present in this diagram to the new positions
        for idx, bus, graphic_object in self.get_buses():
            if graphic_object is not None:
                graphic_object.set_position(bus.x, bus.y)

        return logger

    def rotate(self, angle_degrees):
        """
        Rotates a list of points around a given pivot by a specified angle.

        Parameters:
            angle_degrees (float): The rotation angle in degrees.

        Returns:
            list of tuples: The rotated points.
        """

        self.expand_groups_for_geometry_change()

        # get the buses info
        buses_info_list = self.get_buses()

        # gather the coordinates
        n = len(buses_info_list)
        X = np.zeros(n)
        Y = np.zeros(n)
        for i in range(n):
            idx, bus, graphic_object = buses_info_list[i]
            X[i] = graphic_object.pos().x()
            Y[i] = graphic_object.pos().y()

        # compute the center
        cx = np.mean(X)
        cy = np.mean(Y)

        # compute the sin and cos
        angle_rad = np.deg2rad(angle_degrees)
        cos_a = np.cos(angle_rad)
        sin_a = np.sin(angle_rad)
        for i in range(n):
            idx, bus, graphic_object = buses_info_list[i]

            # Translate the point to the origin relative to the pivot
            x_rel = X[i] - cx
            y_rel = Y[i] - cy

            # Rotate the point
            x_rot = x_rel * cos_a - y_rel * sin_a
            y_rot = x_rel * sin_a + y_rel * cos_a

            # Translate back to the original coordinate system
            x_new = x_rot + cx
            y_new = y_rot + cy
            graphic_object.set_position(x_new, y_new)

    def get_image(self, transparent: bool = False) -> QImage:
        """
        get the current picture
        :param transparent: Set a transparent background
        :return: QImage, width, height
        """
        w = self.editor_graphics_view.width()
        h = self.editor_graphics_view.height()

        if transparent:
            image = QImage(w, h, QImage.Format.Format_ARGB32_Premultiplied)
            image.fill(QColor(0, 0, 0, 0))  # transparent
        else:
            image = QImage(w, h, QImage.Format.Format_RGB32)
            image.fill(ACTIVE.get('background', QColor(0, 0, 0, 0)))

        painter = QPainter(image)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        self.editor_graphics_view.render(painter)
        painter.end()
        # image = self.editor_graphics_view.grab().toImage()

        return image

    def take_picture(self, filename: str):
        """
        Save the grid to a png file
        """
        name, extension = os.path.splitext(filename.lower())

        if extension == '.png':
            image = self.get_image(transparent=False)
            image.save(filename)

        elif extension == '.svg':
            w = self.editor_graphics_view.width()
            h = self.editor_graphics_view.height()
            svg_gen = QSvgGenerator()
            svg_gen.setFileName(filename)
            svg_gen.setSize(QSize(w, h))
            svg_gen.setViewBox(QRect(0, 0, w, h))
            svg_gen.setTitle("Electrical grid schematic")
            svg_gen.setDescription("An SVG drawing created by VeraGrid")

            painter = QPainter(svg_gen)
            self.editor_graphics_view.render(painter)
            painter.end()
        else:
            raise Exception('Extension ' + str(extension) + ' not supported :(')

    def add_api_bus(self,
                    bus: Bus,
                    injections_by_tpe: Dict[DeviceType, List[ALL_DEV_TYPES]],
                    explode_factor: float = 1.0,
                    x0: Union[float, None] = None,
                    y0: Union[float, None] = None) -> BusGraphicItem:
        """
        Add API bus to the diagram
        :param bus: Bus instance
        :param injections_by_tpe: dictionary with the device type as key and the list of devices at the bus as values
        :param explode_factor: explode factor
        :param x0: x position of the bus (optional)
        :param y0: y position of the bus (optional)
        """
        x = int(bus.x * explode_factor) if x0 is None else x0
        y = int(bus.y * explode_factor) if y0 is None else y0

        # add the graphic object to the diagram view
        graphic_object = self.create_bus_graphics(bus=bus, x=x, y=y, w=bus.w, h=bus.h, r=0.0)

        # create the bus children
        if len(injections_by_tpe) > 0:
            graphic_object.create_children_widgets(injections_by_tpe=injections_by_tpe)

        self.update_diagram_element(device=bus,
                                    x=x,
                                    y=y,
                                    w=bus.w,
                                    h=bus.h,
                                    r=graphic_object.r,
                                    draw_labels=graphic_object.draw_labels,
                                    graphic_object=graphic_object)

        self.resolve_virtual_node_for_bus(bus, graphic_object)

        return graphic_object

    def resolve_virtual_node_for_bus(self, bus: Bus, graphic: BusGraphicItem) -> None:
        """Reconnect existing branches when an external bus becomes a real diagram item.

        :param bus: Circuit bus now represented by the schematic.
        :param graphic: Newly created bus graphic.
        :return: None.
        """
        virtual: VirtualNodeGraphic | None = self._virtual_node_graphics.pop(bus.idtag, None)
        if virtual is not None:
            # A virtual group can host several buses, so move only this bus's branch endpoints.
            connections: list[LineGraphicTemplateItem] = list(virtual.terminal.hosting_connections)
            for connection in connections:
                branch: BRANCH_TYPES | None = connection.api_object
                if isinstance(branch, BranchParent):
                    if branch.bus_from is bus or branch.bus_to is bus:
                        if connection.get_terminal_from() is virtual.terminal:
                            connection.set_from_port(graphic.get_terminal())
                        else:
                            pass
                        if connection.get_terminal_to() is virtual.terminal:
                            connection.set_to_port(graphic.get_terminal())
                        else:
                            pass
                    else:
                        pass
                elif connection.get_terminal_from() is virtual.terminal:
                    # Three-terminal converter links have no branch API object of their own.
                    converter_graphic = connection.get_terminal_to_parent()
                    terminal = connection.get_terminal_to()
                    if isinstance(converter_graphic, VscGraphicItem3Term) and terminal is not None:
                        converter: VSC | LCC = converter_graphic.api_object
                        if ((terminal.terminal_type == TerminalType.AC and converter.bus_to is bus)
                                or (terminal.terminal_type == TerminalType.DC_P and converter.bus_from is bus)
                                or (terminal.terminal_type == TerminalType.DC_N and converter.bus_dc_n is bus)):
                            connection.set_from_port(graphic.get_terminal())
                        else:
                            pass
                    else:
                        pass
                else:
                    pass
            if bus.idtag in virtual.node.bus_ids:
                virtual.node.bus_ids.remove(bus.idtag)
            else:
                pass
            if not virtual.node.bus_ids:
                self.diagram.remove_virtual_node(virtual.node)
                self._remove_from_scene(virtual)
            else:
                pass
        else:
            pass

    def find_port(self,
                  port: OPTIONAL_PORT = None,
                  bus: Union[None, Bus] = None) -> OPTIONAL_PORT:
        """
        Try to find the connection graphics from the API connection
        :param port: Connection port (optional)
        :param bus: Api Bus (optional)
        :return: OPTIONAL_PORT
        """
        if port is None:

            if bus is not None:  # bus provided, no cn provided

                # Bus provided, search its graphics
                bus_graphic0 = self._query_bus_graphic(bus)

                if bus_graphic0 is None:
                    virtual: VirtualNodeGraphic | None = self._virtual_node_graphics.get(bus.idtag, None)
                    return virtual.terminal if virtual is not None else None

                else:
                    # the bus is found, return its default terminal
                    return bus_graphic0.get_terminal()

            else:
                # nothing was provided...
                return None
        else:
            return port

    def find_ports(self, branch: BRANCH_TYPES) -> Tuple[OPTIONAL_PORT, OPTIONAL_PORT]:
        """
        Find the preferred set of ports for drawing
        :param branch: some API branch
        :return: OPTIONAL_PORT, OPTIONAL_PORT
        """

        obj_from, obj_to, is_ok = branch.get_from_and_to_objects()

        from_port = self.find_port_for_attachment(owner_object=obj_from)
        to_port = self.find_port_for_attachment(owner_object=obj_to)

        return from_port, to_port

    def find_to_port(self, branch: BRANCH_TYPES) -> OPTIONAL_PORT:
        """
        Find the preferred set of ports for drawing
        :param branch: some API branch
        :return: OPTIONAL_PORT, OPTIONAL_PORT
        """

        obj_from, obj_to, is_ok = branch.get_from_and_to_objects()

        return self.find_port_for_attachment(owner_object=obj_to)

    def get_persisted_attachment(self, api_object: ALL_DEV_TYPES, endpoint: str) -> Dict[str, Any]:
        """
        Read attachment metadata without creating placeholder diagram locations as a side effect.
        """
        if api_object is None:
            return dict()
        else:
            pass

        location = self.diagram.query_point(api_object)
        if location is None:
            return dict()
        else:
            return self.diagram.get_attachment(api_object=api_object, endpoint=endpoint)

    def find_port_for_attachment(self, owner_object: ALL_DEV_TYPES | None) -> OPTIONAL_PORT:
        """
        Resolve the graphics terminal for one owner object.
        """
        if owner_object is None:
            return None

        owner_graphic = self._query_terminal_owner_graphic(owner_object)
        if owner_graphic is None:
            if isinstance(owner_object, Bus):
                virtual: VirtualNodeGraphic | None = self._virtual_node_graphics.get(owner_object.idtag, None)
                return virtual.terminal if virtual is not None else None
            else:
                return None

        return owner_graphic.get_terminal()

    def set_all_branch_drawing_styles(self, route_style: SchematicAutoRouteStyle) -> None:
        """
        Set one automatic drawing style on all registered schematic branch widgets.

        :param route_style: Requested automatic branch drawing style.
        :return: ``None``.
        """
        branch_device_type: DeviceType
        graphic_object: object

        for branch_device_type in SCHEMATIC_BRANCH_DEVICE_TYPES:
            for graphic_object in self.graphics_manager.get_device_type_list(device_type=branch_device_type):
                if isinstance(graphic_object, LineGraphicTemplateItem):
                    graphic_object.set_branch_auto_route_style(route_style=route_style)
                else:
                    pass

    def add_api_branch(self,
                       branch: BRANCH_TYPES,
                       new_graphic_func: type[_LINE_GRAPHIC_T],
                       from_port: OPTIONAL_PORT = None,
                       to_port: OPTIONAL_PORT = None,
                       draw_labels: bool = True,
                       logger: Logger | None = None) -> _LINE_GRAPHIC_T | None:
        """
        add API branch to the Scene
        :param branch: Branch instance
        :param new_graphic_func: New graphic object to use if needed
        :param from_port: Connection port from (optional)
        :param to_port: Connection port to (optional)
        :param draw_labels: Draw labels by default?
        :param logger: Logger
        """
        if logger is None:
            logger = Logger()

        # search for the api object, because it may be created already
        graphic_object = self._query_graphic_of_type(elm=branch, graphic_type=new_graphic_func)

        if graphic_object is None:

            if from_port is None and to_port is None:
                from_port, to_port = self.find_ports(branch=branch)
            elif from_port is not None and to_port is None:
                to_port = self.find_to_port(branch=branch)

            if from_port is not None and to_port is not None and (from_port != to_port):

                # Create new graphics object
                graphic_object = new_graphic_func(from_port,
                                                  to_port,
                                                  self,
                                                  5,
                                                  branch,
                                                  draw_labels)

                self.add_to_scene(graphic_object=graphic_object)

                if self.is_loading_diagram():
                    pass
                else:
                    graphic_object.redraw()
                self.update_diagram_element(device=branch, x=0, y=0, w=0, h=0, r=0,
                                            draw_labels=graphic_object.draw_labels,
                                            graphic_object=graphic_object)
                if self.diagram.groups and not self.is_loading_diagram():
                    self.refresh_diagram_groups()
                else:
                    pass
                return graphic_object
            else:
                # print("Branch's ports were not found in the diagram :(")
                logger.add_warning(msg="Branch's ports were not found in the diagram",
                                   device=branch.name)
                return None

        else:
            return graphic_object

    def add_api_line(self,
                     branch: Line,
                     from_port: OPTIONAL_PORT = None,
                     to_port: OPTIONAL_PORT = None,
                     draw_labels: bool = True,
                     logger: Logger | None = None) -> Union[LineGraphicItem, None]:
        """
        add API branch to the Scene
        :param branch: Branch instance
        :param from_port: Connection port from (optional)
        :param to_port: Connection port to (optional)
        :param draw_labels: Draw labels?
        :param logger: Logger
        :return: LineGraphicItem or None
        """

        return self.add_api_branch(branch=branch,
                                   new_graphic_func=LineGraphicItem,
                                   from_port=from_port,
                                   to_port=to_port,
                                   draw_labels=draw_labels,
                                   logger=logger)

    def add_api_dc_line(self,
                        branch: DcLine,
                        from_port: OPTIONAL_PORT = None,
                        to_port: OPTIONAL_PORT = None,
                        draw_labels: bool = True,
                        logger: Logger | None = None) -> Union[DcLineGraphicItem, None]:
        """
        add API branch to the Scene
        :param branch: Branch instance
        :param from_port: Connection port from (optional)
        :param to_port: Connection port to (optional)
        :param draw_labels: Draw labels?
        :param logger: Logger
        :return: DcLineGraphicItem or None
        """

        return self.add_api_branch(branch=branch,
                                   new_graphic_func=DcLineGraphicItem,
                                   from_port=from_port,
                                   to_port=to_port,
                                   draw_labels=draw_labels,
                                   logger=logger)

    def add_api_hvdc(self,
                     branch: HvdcLine,
                     from_port: OPTIONAL_PORT = None,
                     to_port: OPTIONAL_PORT = None,
                     draw_labels: bool = True,
                     logger: Logger | None = None) -> Union[HvdcGraphicItem, None]:
        """
        add API branch to the Scene
        :param branch: Branch instance
        :param from_port: Connection port from (optional)
        :param to_port: Connection port to (optional)
        :param draw_labels: Draw labels?
        :param logger: Logger
        :return: SeriesReactanceGraphicItem or None
        """

        return self.add_api_branch(branch=branch,
                                   new_graphic_func=HvdcGraphicItem,
                                   from_port=from_port,
                                   to_port=to_port,
                                   draw_labels=draw_labels,
                                   logger=logger)

    def add_api_vsc(self,
                    elm: VSC | LCC,
                    x: float | None = None,
                    y: float | None = None,
                    r: float = 0.0,
                    logger: Logger | None = None) -> Union[VscGraphicItem, VscGraphicItem3Term, None]:
        """
        add API VSC to the Scene
        :param elm: VSC instance
        :param x: Optional x position (if None, uses elm.x)
        :param y: Optional y position (if None, uses elm.y)
        :param r: Rotation in degrees
        :param logger: Logger
        :return: VscGraphicItem or None
        """
        if logger is None:
            logger = Logger()

        # search for the api object, because it may be created already
        graphic_object = self.graphics_manager.query(elm=elm)

        if graphic_object is None:
            if elm.is_3term():
                # Create new VSC graphics
                graphic_object = self.create_vsc_graphics_3term(elm=elm, x=x, y=y)

                # Register in graphics manager
                self.graphics_manager.add_device(elm=elm, graphic=graphic_object)

                # Add to scene
                self.add_to_scene(graphic_object=graphic_object)

                # Find ports for all three terminals
                port_ac = self.find_port(bus=elm.bus_to)
                port_dcp = self.find_port(bus=elm.bus_from)
                port_dcn = self.find_port(bus=elm.bus_dc_n)

                # Create connection lines (following the same pattern as interactive creation)
                if port_ac is not None:
                    # Create line from bus port to VSC AC terminal
                    conn_line_ac = LineGraphicTemplateItem(
                        from_port=port_ac,  # from bus port
                        to_port=graphic_object.terminal_ac,  # to VSC terminal
                        editor=self
                    )

                    # Set connection in VSC
                    if elm.bus_to is not None:
                        graphic_object.set_connection(TerminalType.AC, elm.bus_to, conn_line_ac)

                    # Add connection line to scene
                    self.add_to_scene(conn_line_ac)

                if port_dcp is not None:
                    # Create line from bus port to VSC DC+ terminal
                    conn_line_dcp = LineGraphicTemplateItem(
                        from_port=port_dcp,  # from bus port
                        to_port=graphic_object.terminal_dc_p,  # to VSC terminal
                        editor=self
                    )

                    # Set connection in VSC
                    if elm.bus_from is not None:
                        graphic_object.set_connection(TerminalType.DC_P, elm.bus_from, conn_line_dcp)

                    # Add connection line to scene
                    self.add_to_scene(conn_line_dcp)

                if port_dcn is not None:
                    # Create line from bus port to VSC DC- terminal
                    conn_line_dcn = LineGraphicTemplateItem(
                        from_port=port_dcn,  # from bus port
                        to_port=graphic_object.terminal_dc_n,  # to VSC terminal
                        editor=self
                    )

                    # Set connection in VSC
                    if elm.bus_dc_n is not None:
                        graphic_object.set_connection(TerminalType.DC_N, elm.bus_dc_n, conn_line_dcn)

                    # Add connection line to scene
                    self.add_to_scene(conn_line_dcn)

                graphic_object.set_rotation_angle(angle_degrees=r, persist=False)

                # Update diagram element
                self.update_diagram_element(device=elm,
                                            x=x,
                                            y=y,
                                            w=graphic_object.w,
                                            h=graphic_object.h,
                                            r=r,
                                            draw_labels=graphic_object.draw_labels,
                                            graphic_object=graphic_object)
                if self.diagram.groups and not self.is_loading_diagram():
                    self.refresh_diagram_groups()
                else:
                    pass
            else:
                # Find ports for the terminals
                from_port = self.find_port(bus=elm.bus_to)
                to_port = self.find_port(bus=elm.bus_from)

                graphic_object = self.add_api_branch(branch=elm,
                                                     new_graphic_func=VscGraphicItem,
                                                     from_port=from_port,
                                                     to_port=to_port,
                                                     draw_labels=True,
                                                     logger=logger)
        elif isinstance(graphic_object, VscGraphicItem3Term) and self.diagram.grouped_overview:
            # Expansion can make bus terminals available after the converter was drawn.
            port_ac = self.find_port(bus=elm.bus_to)
            port_dcp = self.find_port(bus=elm.bus_from)
            port_dcn = self.find_port(bus=elm.bus_dc_n)
            if graphic_object.conn_line_ac is None and port_ac is not None and graphic_object.terminal_ac is not None:
                self.create_vsc_terminal_connection(port_ac, graphic_object.terminal_ac)
            else:
                pass
            if graphic_object.conn_line_dc_p is None and port_dcp is not None and graphic_object.terminal_dc_p is not None:
                self.create_vsc_terminal_connection(port_dcp, graphic_object.terminal_dc_p)
            else:
                pass
            if graphic_object.conn_line_dc_n is None and port_dcn is not None and graphic_object.terminal_dc_n is not None:
                self.create_vsc_terminal_connection(port_dcn, graphic_object.terminal_dc_n)
            else:
                pass
        else:
            logger.add_info("VSC graphics already exist", device=elm.name)

        return graphic_object

    def add_api_upfc(self,
                     branch: UPFC,
                     from_port: OPTIONAL_PORT = None,
                     to_port: OPTIONAL_PORT = None,
                     draw_labels: bool = True,
                     logger: Logger | None = None) -> Union[UpfcGraphicItem, None]:
        """
        add API branch to the Scene
        :param branch: Branch instance
        :param from_port: Connection port from (optional)
        :param to_port: Connection port to (optional)
        :param draw_labels: Draw labels?
        :param logger: Logger
        :return: SeriesReactanceGraphicItem or None
        """

        return self.add_api_branch(branch=branch,
                                   new_graphic_func=UpfcGraphicItem,
                                   from_port=from_port,
                                   to_port=to_port,
                                   draw_labels=draw_labels,
                                   logger=logger)

    def add_api_tcsc(self,
                     branch: TCSC,
                     from_port: OPTIONAL_PORT = None,
                     to_port: OPTIONAL_PORT = None,
                     draw_labels: bool = True,
                     logger: Logger | None = None) -> Union[TcscGraphicItem, None]:
        """Add an API TCSC branch to the scene."""
        return self.add_api_branch(
            branch=branch,
            new_graphic_func=TcscGraphicItem,
            from_port=from_port,
            to_port=to_port,
            draw_labels=draw_labels,
            logger=logger,
        )

    def add_api_sssc(self,
                     branch: SSSC,
                     from_port: OPTIONAL_PORT = None,
                     to_port: OPTIONAL_PORT = None,
                     draw_labels: bool = True,
                     logger: Logger | None = None) -> Union[SsscGraphicItem, None]:
        """Add an API SSSC branch to the scene."""
        return self.add_api_branch(
            branch=branch,
            new_graphic_func=SsscGraphicItem,
            from_port=from_port,
            to_port=to_port,
            draw_labels=draw_labels,
            logger=logger,
        )

    def add_api_ipfc(self,
                     branch: IPFC,
                     from_port: OPTIONAL_PORT = None,
                     to_port: OPTIONAL_PORT = None,
                     draw_labels: bool = True,
                     logger: Logger | None = None) -> Union[IpfcGraphicItem, None]:
        """Add an API IPFC branch to the scene."""
        return self.add_api_branch(
            branch=branch,
            new_graphic_func=IpfcGraphicItem,
            from_port=from_port,
            to_port=to_port,
            draw_labels=draw_labels,
            logger=logger,
        )

    def add_api_series_reactance(self,
                                 branch: SeriesReactance,
                                 from_port: OPTIONAL_PORT = None,
                                 to_port: OPTIONAL_PORT = None,
                                 draw_labels: bool = True,
                                 logger: Logger | None = None) -> Union[SeriesReactanceGraphicItem, None]:
        """
        add API branch to the Scene
        :param branch: Branch instance
        :param from_port: Connection port from (optional)
        :param to_port: Connection port to (optional)
        :param draw_labels: Draw labels?
        :param logger: Logger
        :return: SeriesReactanceGraphicItem or None
        """

        return self.add_api_branch(branch=branch,
                                   new_graphic_func=SeriesReactanceGraphicItem,
                                   from_port=from_port,
                                   to_port=to_port,
                                   draw_labels=draw_labels,
                                   logger=logger)

    def add_api_transformer(self,
                            branch: Transformer2W,
                            from_port: OPTIONAL_PORT = None,
                            to_port: OPTIONAL_PORT = None,
                            draw_labels: bool = True,
                            logger: Logger | None = None) -> Union[TransformerGraphicItem, None]:
        """
        add API branch to the Scene
        :param branch: Branch instance
        :param from_port: Connection port from (optional)
        :param to_port: Connection port to (optional)
        :param draw_labels: Draw labels?
        :param logger: Logger
        :return: TransformerGraphicItem or None
        """

        return self.add_api_branch(branch=branch,
                                   new_graphic_func=TransformerGraphicItem,
                                   from_port=from_port,
                                   to_port=to_port,
                                   draw_labels=draw_labels,
                                   logger=logger)

    def add_api_winding(self,
                        branch: Winding,
                        from_port: OPTIONAL_PORT = None,
                        to_port: OPTIONAL_PORT = None,
                        draw_labels: bool = True,
                        logger: Logger | None = None) -> Union[WindingGraphicItem, None]:
        """
        add API branch to the Scene
        :param branch: Branch instance
        :param from_port: Connection port from (optional)
        :param to_port: Connection port to (optional)
        :param draw_labels: Draw labels?
        :param logger: Logger
        :return: WindingGraphicItem or None
        """

        terminal_bus = branch.bus_from
        terminal_port: OPTIONAL_PORT = self.find_port(bus=terminal_bus)

        if terminal_port is None:
            return None
        else:
            return self.add_api_branch(branch=branch,
                                       new_graphic_func=WindingGraphicItem,
                                       from_port=from_port,
                                       to_port=terminal_port,
                                       draw_labels=draw_labels,
                                       logger=logger)

    def add_api_switch(self,
                       branch: Switch,
                       from_port: OPTIONAL_PORT = None,
                       to_port: OPTIONAL_PORT = None,
                       draw_labels: bool = True,
                       logger: Logger | None = None) -> Union[SwitchGraphicItem, None]:
        """
        add API branch to the Scene
        :param branch: Branch instance
        :param from_port: Connection port from (optional)
        :param to_port: Connection port to (optional)
        :param draw_labels: Draw labels?
        :param logger: Logger
        """

        return self.add_api_branch(branch=branch,
                                   new_graphic_func=SwitchGraphicItem,
                                   from_port=from_port,
                                   to_port=to_port,
                                   draw_labels=draw_labels,
                                   logger=logger)

    def add_api_transformer_3w(self, elm: Transformer3W, set_voltage: bool = False):
        """
        add API branch to the Scene
        :param elm: Branch instance
        :param set_voltage:
        """

        tr3_graphic_object = self.create_transformer_3w_graphics(elm=elm, x=elm.x, y=elm.y)

        port1 = self.find_port(bus=elm.bus1)
        port2 = self.find_port(bus=elm.bus2)
        port3 = self.find_port(bus=elm.bus3)

        conn1 = WindingGraphicItem(from_port=tr3_graphic_object.terminals[0],
                                   to_port=port1,
                                   editor=self)
        tr3_graphic_object.set_connection(i=0, bus=elm.bus1, conn=conn1, set_voltage=set_voltage)

        conn2 = WindingGraphicItem(from_port=tr3_graphic_object.terminals[1],
                                   to_port=port2,
                                   editor=self)
        tr3_graphic_object.set_connection(i=1, bus=elm.bus2, conn=conn2, set_voltage=set_voltage)

        conn3 = WindingGraphicItem(from_port=tr3_graphic_object.terminals[2],
                                   to_port=port3,
                                   editor=self)
        tr3_graphic_object.set_connection(i=2, bus=elm.bus3, conn=conn3, set_voltage=set_voltage)

        self.update_diagram_element(device=elm,
                                    x=elm.x,
                                    y=elm.y,
                                    w=80,
                                    h=80,
                                    r=0,
                                    draw_labels=True,
                                    graphic_object=tr3_graphic_object)

        self.update_diagram_element(device=conn1._api_object, graphic_object=conn1)
        self.update_diagram_element(device=conn2._api_object, graphic_object=conn2)
        self.update_diagram_element(device=conn3._api_object, graphic_object=conn3)

        return tr3_graphic_object

    def add_api_transformer_nw(self, elm: TransformerNW, set_voltage: bool = False):
        """
        Add API TransformerNW to the Scene
        :param elm: TransformerNW instance
        :param set_voltage:
        """

        trn_graphic_object = self.create_transformer_nw_graphics(elm=elm, x=elm.x, y=elm.y)

        for i, winding in enumerate(elm.windings[:trn_graphic_object.n_windings]):
            terminal_bus = winding.bus_from
            port = self.find_port(bus=terminal_bus)
            if port is not None:
                conn = WindingGraphicItem(from_port=trn_graphic_object.terminals[i],
                                          to_port=port,
                                          editor=self)
                trn_graphic_object.set_connection(i=i, bus=terminal_bus, conn=conn, set_voltage=set_voltage)
                self.update_diagram_element(device=conn._api_object, graphic_object=conn)

        self.update_diagram_element(device=elm,
                                    x=elm.x,
                                    y=elm.y,
                                    w=80,
                                    h=80,
                                    r=0,
                                    draw_labels=True,
                                    graphic_object=trn_graphic_object)

        return trn_graphic_object

    def add_api_fluid_node(self, node: FluidNode,
                           injections_by_tpe: Dict[DeviceType, List[ALL_DEV_TYPES]]):
        """
        Add API bus to the diagram
        :param node: FluidNode instance
        :param injections_by_tpe
        """
        x = 0
        y = 0

        # add the graphic object to the diagram view
        graphic_object = self.create_fluid_node_graphics(node=node, x=x, y=y, w=80, h=40)

        # create the bus children
        graphic_object.create_children_widgets(injections_by_tpe=injections_by_tpe)

        # arrange the children
        graphic_object.arrange_children()

        self.update_diagram_element(device=node,
                                    x=x,
                                    y=y,
                                    w=graphic_object.w,
                                    h=graphic_object.h,
                                    r=0,
                                    draw_labels=graphic_object.draw_labels,
                                    graphic_object=graphic_object)

        return graphic_object

    def add_api_fluid_path(self, branch: FluidPath):
        """
        add API branch to the Scene
        :param branch: Branch instance
        """
        bus_f_graphics = self._query_fluid_node_graphic(branch.source)
        bus_t_graphics = self._query_fluid_node_graphic(branch.target)

        if bus_f_graphics and bus_t_graphics:

            graphic_object = FluidPathGraphicItem(from_port=bus_f_graphics.get_terminal(),
                                                  to_port=bus_t_graphics.get_terminal(),
                                                  editor=self,
                                                  api_object=branch)

            graphic_object.redraw()
            self.update_diagram_element(device=branch, x=0, y=0, w=0, h=0, r=0,
                                        draw_labels=graphic_object.draw_labels,
                                        graphic_object=graphic_object)
            return graphic_object
        else:
            print("Branch's fluid nodes were not found in the diagram :(")
            return None

    def report_blocked_line_conversion(self, line: Line) -> None:
        """Explain why a line cannot be converted.

        :param line: Line whose conversion was rejected.
        :return: None.
        """
        blockers: list[ALL_DEV_TYPES] = self.circuit.get_element_deletion_blockers(line)
        if blockers:
            warning_msg(self.tr('The line is still referenced by: {names}').format(
                names=', '.join(blocker.name for blocker in blockers)), self.tr('Element in use'))
        else:
            warning_msg(self.tr('The line is no longer in the circuit.'), self.tr('Cannot convert line'))

    def convert_line_to_hvdc(self, line: Line, line_graphic: LineGraphicItem):
        """
        Convert a line to HVDC, this is the GUI way to create HVDC objects
        :param line: Line instance
        :param line_graphic: LineGraphicItem
        :return: Nothing
        """
        hvdc = self.circuit.convert_line_to_hvdc(line)
        if hvdc is None:
            self.report_blocked_line_conversion(line)
            return
        else:
            pass
        self.diagram.copy_layout_state(source_api_object=line, target_api_object=hvdc)

        # add device to the schematic
        graphic_object = self.add_api_hvdc(branch=hvdc,
                                           from_port=line_graphic.get_terminal_from(),
                                           to_port=line_graphic.get_terminal_to(),
                                           draw_labels=line_graphic.draw_labels)
        self.add_to_scene(graphic_object)

        # update position
        graphic_object.update_ports()

        # delete_with_dialogue from the schematic
        self._remove_from_scene(line_graphic)

        self.update_diagram_element(device=hvdc, x=0, y=0, w=0, h=0, r=0,
                                    draw_labels=graphic_object.draw_labels,
                                    graphic_object=graphic_object)

    def convert_line_to_transformer(self, line: Line, line_graphic: LineGraphicItem):
        """
        Convert a line to Transformer
        :param line: Line instance
        :param line_graphic: LineGraphicItem
        :return: Nothing
        """
        transformer = self.circuit.convert_line_to_transformer(line)
        if transformer is None:
            self.report_blocked_line_conversion(line)
            return
        else:
            pass
        self.diagram.copy_layout_state(source_api_object=line, target_api_object=transformer)

        # add device to the schematic
        graphic_object = self.add_api_transformer(branch=transformer,
                                                  from_port=line_graphic.get_terminal_from(),
                                                  to_port=line_graphic.get_terminal_to(),
                                                  draw_labels=line_graphic.draw_labels)
        self.add_to_scene(graphic_object)

        # update position
        graphic_object.update_ports()

        # delete_with_dialogue from the schematic
        self._remove_from_scene(line_graphic)

        self.update_diagram_element(device=transformer, x=0, y=0, w=0, h=0, r=0,
                                    draw_labels=graphic_object.draw_labels,
                                    graphic_object=graphic_object)
        # self.delete_element_utility_function(device=line)

    def convert_line_to_vsc(self, line: Line, line_graphic: LineGraphicItem):
        """
        Convert a line to voltage source converter
        :param line: Line instance
        :param line_graphic: LineGraphicItem
        :return: Nothing
        """
        vsc = self.circuit.convert_line_to_vsc(line)
        if vsc is None:
            self.report_blocked_line_conversion(line)
            return
        else:
            pass
        self.diagram.copy_layout_state(source_api_object=line, target_api_object=vsc)

        # add device to the schematic
        graphic_object = self.add_api_vsc(elm=vsc,
                                          x=vsc.x,
                                          y=vsc.y)
        self.add_to_scene(graphic_object)

        # update position
        graphic_object.update_ports()

        # delete_with_dialogue from the schematic
        self._remove_from_scene(line_graphic)

        self.update_diagram_element(device=vsc, x=0, y=0, w=0, h=0, r=0,
                                    draw_labels=graphic_object.draw_labels,
                                    graphic_object=graphic_object)

    def convert_line_to_lcc(self, line: Line, line_graphic: LineGraphicItem) -> None:
        """Replace a line with an LCC and redraw its schematic connection.

        :param line: Existing AC/DC line.
        :param line_graphic: Line's schematic item.
        :return: None.
        """
        station: LCC | None = self.circuit.convert_line_to_lcc(line)
        if station is None:
            self.report_blocked_line_conversion(line)
        else:
            self.diagram.copy_layout_state(source_api_object=line, target_api_object=station)
            self.remove_element(device=line, graphic_object=line_graphic, delete_from_db=False)
            self.add_api_vsc(elm=station, x=station.x, y=station.y)

    def convert_converter_technology(self, converter: VSC | LCC, graphic: GenericDiagramWidget) -> None:
        """Replace a VSC with an LCC or an LCC with a VSC in the circuit and diagram.

        :param converter: Existing converter station.
        :param graphic: Existing schematic item.
        :return: None.
        """
        location: GraphicLocation | None = self.diagram.query_point(converter)
        x: float = location.x if location is not None else converter.x
        y: float = location.y if location is not None else converter.y
        rotation: float = location.r if location is not None else 0.0
        if isinstance(converter, LCC):
            replacement: VSC | LCC | None = self.circuit.convert_lcc_to_vsc(converter)
        else:
            replacement = self.circuit.convert_vsc_to_lcc(converter)
        if replacement is None:
            warning_msg(self.tr('The converter is no longer in the circuit or is referenced by other objects.'),
                        self.tr('Cannot convert converter'))
        else:
            self.diagram.copy_layout_state(source_api_object=converter, target_api_object=replacement,
                                           include_geometry=True)
            self.remove_element(device=converter, graphic_object=graphic, delete_from_db=False)
            self.add_api_vsc(elm=replacement, x=x, y=y, r=rotation)

    def convert_line_to_upfc(self, line: Line, line_graphic: LineGraphicItem):
        """
        Convert a line to UPFC
        :param line: Line instance
        :param line_graphic: LineGraphicItem
        :return: Nothing
        """
        upfc = self.circuit.convert_line_to_upfc(line)
        if upfc is None:
            self.report_blocked_line_conversion(line)
            return
        else:
            pass
        self.diagram.copy_layout_state(source_api_object=line, target_api_object=upfc)

        # add device to the schematic
        graphic_object = self.add_api_upfc(branch=upfc,
                                           from_port=line_graphic.get_terminal_from(),
                                           to_port=line_graphic.get_terminal_to(),
                                           draw_labels=line_graphic.draw_labels)
        self.add_to_scene(graphic_object)

        # update position
        graphic_object.update_ports()

        # delete_with_dialogue from the schematic
        self._remove_from_scene(line_graphic)

        self.update_diagram_element(device=upfc, x=0, y=0, w=0, h=0, r=0,
                                    draw_labels=graphic_object.draw_labels,
                                    graphic_object=graphic_object)

    def convert_line_to_tcsc(self, line: Line, line_graphic: LineGraphicItem) -> None:
        """Convert a line graphic and API object into a TCSC."""
        tcsc = self.circuit.convert_line_to_tcsc(line)
        if tcsc is None:
            self.report_blocked_line_conversion(line)
            return
        else:
            pass
        self.diagram.copy_layout_state(source_api_object=line, target_api_object=tcsc)
        graphic_object = self.add_api_tcsc(
            branch=tcsc,
            from_port=line_graphic.get_terminal_from(),
            to_port=line_graphic.get_terminal_to(),
            draw_labels=line_graphic.draw_labels,
        )
        self.add_to_scene(graphic_object)
        graphic_object.update_ports()
        self._remove_from_scene(line_graphic)
        self.update_diagram_element(
            device=tcsc, x=0, y=0, w=0, h=0, r=0,
            draw_labels=graphic_object.draw_labels,
            graphic_object=graphic_object,
        )

    def convert_line_to_sssc(self, line: Line, line_graphic: LineGraphicItem) -> None:
        """Convert a line graphic and API object into an SSSC."""
        sssc = self.circuit.convert_line_to_sssc(line)
        if sssc is None:
            self.report_blocked_line_conversion(line)
            return
        else:
            pass
        self.diagram.copy_layout_state(source_api_object=line, target_api_object=sssc)
        graphic_object = self.add_api_sssc(
            branch=sssc,
            from_port=line_graphic.get_terminal_from(),
            to_port=line_graphic.get_terminal_to(),
            draw_labels=line_graphic.draw_labels,
        )
        self.add_to_scene(graphic_object)
        graphic_object.update_ports()
        self._remove_from_scene(line_graphic)
        self.update_diagram_element(
            device=sssc, x=0, y=0, w=0, h=0, r=0,
            draw_labels=graphic_object.draw_labels,
            graphic_object=graphic_object,
        )

    def convert_line_to_ipfc(self, line: Line, line_graphic: LineGraphicItem) -> None:
        """Convert a line graphic and API object into an IPFC."""
        ipfc = self.circuit.convert_line_to_ipfc(line)
        if ipfc is None:
            self.report_blocked_line_conversion(line)
            return
        else:
            pass
        self.diagram.copy_layout_state(source_api_object=line, target_api_object=ipfc)
        graphic_object = self.add_api_ipfc(
            branch=ipfc,
            from_port=line_graphic.get_terminal_from(),
            to_port=line_graphic.get_terminal_to(),
            draw_labels=line_graphic.draw_labels,
        )
        self.add_to_scene(graphic_object)
        graphic_object.update_ports()
        self._remove_from_scene(line_graphic)
        self.update_diagram_element(
            device=ipfc, x=0, y=0, w=0, h=0, r=0,
            draw_labels=graphic_object.draw_labels,
            graphic_object=graphic_object,
        )

    def convert_line_to_series_reactance(self, line: Line, line_graphic: LineGraphicItem):
        """
        Convert a line to convert_line_to_series_reactance
        :param line: Line instance
        :param line_graphic: LineGraphicItem
        :return: Nothing
        """
        series_reactance = self.circuit.convert_line_to_series_reactance(line)
        if series_reactance is None:
            self.report_blocked_line_conversion(line)
            return
        else:
            pass
        self.diagram.copy_layout_state(source_api_object=line, target_api_object=series_reactance)

        # add device to the schematic
        graphic_object = self.add_api_series_reactance(branch=series_reactance,
                                                       from_port=line_graphic.get_terminal_from(),
                                                       to_port=line_graphic.get_terminal_to(),
                                                       draw_labels=line_graphic.draw_labels)
        self.add_to_scene(graphic_object)

        # update position
        graphic_object.update_ports()

        # delete_with_dialogue from the schematic
        self._remove_from_scene(line_graphic)

        self.update_diagram_element(device=series_reactance, x=0, y=0, w=0, h=0, r=0,
                                    draw_labels=graphic_object.draw_labels,
                                    graphic_object=graphic_object)

    def convert_line_to_switch(self, line: Line, line_graphic: LineGraphicItem):
        """
        Convert a line to convert_line_to_series_reactance
        :param line: Line instance
        :param line_graphic: LineGraphicItem
        :return: Nothing
        """
        switch = self.circuit.convert_line_to_switch(line)
        if switch is None:
            self.report_blocked_line_conversion(line)
            return
        else:
            pass
        self.diagram.copy_layout_state(source_api_object=line, target_api_object=switch)

        # add device to the schematic
        graphic_object = self.add_api_switch(branch=switch,
                                             from_port=line_graphic.get_terminal_from(),
                                             to_port=line_graphic.get_terminal_to(),
                                             draw_labels=line_graphic.draw_labels)
        self.add_to_scene(graphic_object)

        # update position
        graphic_object.update_ports()

        # delete_with_dialogue from the schematic
        self._remove_from_scene(line_graphic)

        self.update_diagram_element(device=switch, x=0, y=0, w=0, h=0, r=0,
                                    draw_labels=graphic_object.draw_labels,
                                    graphic_object=graphic_object)

    def convert_fluid_path_to_line(self, element: FluidPath, item_graphic: FluidPathGraphicItem):
        """
        Convert a fluid node to an electrical line
        :param element: FluidPath instance
        :param item_graphic: FluidPathGraphicItem
        :return: Nothing
        """

        fl_from = item_graphic.get_fluid_node_graphics_from()
        fl_from.create_bus_if_necessary()

        fl_to = item_graphic.get_fluid_node_graphics_to()
        fl_to.create_bus_if_necessary()

        line = self.circuit.convert_fluid_path_to_line(element)
        self.diagram.copy_layout_state(source_api_object=element, target_api_object=line)

        # add device to the schematic
        graphic_object = self.add_api_line(branch=line,
                                           from_port=fl_from.get_terminal(),
                                           to_port=fl_to.get_terminal(),
                                           draw_labels=True)
        self.add_to_scene(graphic_object)

        # update position
        fl_from.get_terminal().update()
        fl_to.get_terminal().update()

        # delete_with_dialogue from the schematic
        self._remove_from_scene(item_graphic)

        self.update_diagram_element(device=line, x=0, y=0, w=0, h=0, r=0,
                                    draw_labels=graphic_object.draw_labels,
                                    graphic_object=graphic_object)

    def convert_generator_to_battery(self, gen: Generator, graphic_object: GeneratorGraphicItem):
        """
        Convert a generator to a battery
        :param gen: Generator instance
        :param graphic_object: GeneratorGraphicItem
        :return: Nothing
        """
        battery = self.circuit.convert_generator_to_battery(gen)

        bus_graphic_object = self._query_bus_graphic(gen.bus)

        # add device to the schematic
        if bus_graphic_object is not None:

            # create the battery at the bus
            bus_graphic_object.add_battery(battery)

            # Remove the original generator because now it is a battery
            self.remove_element(device=graphic_object.api_object,
                                graphic_object=graphic_object,
                                delete_from_db=True)
        else:
            raise Exception("Bus graphics not found! this is likely a bug")

    def convert_hvdc_line_to_vsc_system(self, hvdc_line: HvdcLine):
        """
        Convert a HvdcLine to the corresponding VSC-DcLine-VSC system
        :param hvdc_line: HvdcLine
        """

        hvdc_graphics = self._query_hvdc_graphic(hvdc_line)

        (ac_bus_1, ac_bus_2,
         dc_bus_1, dc_bus_2,
         conv1, conv2, dc_line) = self.circuit.convert_hvdc_line_to_vsc_system(hvdc_line=hvdc_line)

        bus1_graphics = self.diagram.query_point(ac_bus_1)
        bus2_graphics = self.diagram.query_point(ac_bus_2)
        dc_graphics_1 = self.add_api_bus(bus=dc_bus_1,
                                         x0=int(bus1_graphics.x),
                                         y0=int(bus1_graphics.y),
                                         injections_by_tpe=dict())
        dc_graphics_2 = self.add_api_bus(bus=dc_bus_2,
                                         x0=int(bus2_graphics.x),
                                         y0=int(bus2_graphics.y),
                                         injections_by_tpe=dict())

        self.add_to_scene(dc_graphics_1)
        self.add_to_scene(dc_graphics_2)

        self.add_api_dc_line(dc_line, from_port=dc_graphics_1.terminal, to_port=dc_graphics_2.terminal)
        self.add_api_vsc(conv1, x=0, y=0)
        self.add_api_vsc(conv2, x=0, y=0)

        if hvdc_graphics is not None:
            self._remove_from_scene(hvdc_graphics)

    def add_object_to_the_schematic(
            self,
            elm: ALL_DEV_TYPES,
            injections_by_bus: Union[None, Dict[Bus, Dict[DeviceType, List[INJECTION_DEVICE_TYPES]]]] = None,
            injections_by_fluid_node: Union[None, Dict[FluidNode, Dict[DeviceType, List[FLUID_TYPES]]]] = None,
            injections_by_cn: Union[None, Dict[Bus, Dict[DeviceType, List[INJECTION_DEVICE_TYPES]]]] = None,
            logger: Logger | None = None):
        """

        :param elm:
        :param injections_by_bus:
        :param injections_by_fluid_node:
        :param injections_by_cn:
        :param logger:
        :return:
        """
        if logger is None:
            logger = Logger()

        if self.graphics_manager.query(elm=elm) is None:

            if isinstance(elm, Bus):

                if not elm.internal:  # 3w transformer buses are not represented
                    if injections_by_bus is None:
                        injections_by_bus = self.circuit.get_injection_devices_grouped_by_bus()

                    graphic_obj = self.add_api_bus(bus=elm,
                                                   injections_by_tpe=injections_by_bus.get(elm, dict()),
                                                   explode_factor=1.0)
                else:
                    graphic_obj = None

            elif isinstance(elm, FluidNode):

                if injections_by_fluid_node is None:
                    injections_by_fluid_node = self.circuit.get_injection_devices_grouped_by_fluid_node()

                graphic_obj = self.add_api_fluid_node(node=elm,
                                                      injections_by_tpe=injections_by_fluid_node.get(elm, dict()))

            elif isinstance(elm, Line):
                graphic_obj = self.add_api_line(elm)

            elif isinstance(elm, DcLine):
                graphic_obj = self.add_api_dc_line(elm)

            elif isinstance(elm, Transformer2W):
                graphic_obj = self.add_api_transformer(elm)

            elif isinstance(elm, Transformer3W):
                graphic_obj = self.add_api_transformer_3w(elm, set_voltage=False)

            elif isinstance(elm, TransformerNW):
                graphic_obj = self.add_api_transformer_nw(elm, set_voltage=False)

            elif isinstance(elm, HvdcLine):
                graphic_obj = self.add_api_hvdc(elm)

            elif isinstance(elm, SeriesReactance):
                graphic_obj = self.add_api_series_reactance(elm)

            elif isinstance(elm, Switch):
                graphic_obj = self.add_api_switch(elm)

            elif isinstance(elm, (VSC, LCC)):
                graphic_obj = self.add_api_vsc(elm=elm,
                                               x=elm.x,
                                               y=elm.y)

            elif isinstance(elm, UPFC):
                graphic_obj = self.add_api_upfc(elm)

            elif isinstance(elm, TCSC):
                graphic_obj = self.add_api_tcsc(elm)

            elif isinstance(elm, SSSC):
                graphic_obj = self.add_api_sssc(elm)

            elif isinstance(elm, IPFC):
                graphic_obj = self.add_api_ipfc(elm)

            elif isinstance(elm, FluidPath):
                graphic_obj = self.add_api_fluid_path(elm)

            else:
                graphic_obj = None

            self.add_to_scene(graphic_object=graphic_obj)

        else:
            logger.add_warning("Device already added", device_class=elm.device_type.value, device=elm.name)

    def add_elements_to_schematic(self,
                                  buses: List[Bus],
                                  lines: List[Line],
                                  dc_lines: List[DcLine],
                                  transformers2w: List[Transformer2W],
                                  transformers3w: List[Transformer3W],
                                  transformers_nw: List[TransformerNW],
                                  hvdc_lines: List[HvdcLine],
                                  vsc_devices: List[VSC | LCC],
                                  upfc_devices: List[UPFC],
                                  switches: List[Switch],
                                  fluid_nodes: List[FluidNode],
                                  fluid_paths: List[FluidPath],
                                  injections_by_bus: Dict[Bus, Dict[DeviceType, List[INJECTION_DEVICE_TYPES]]],
                                  injections_by_fluid_node: Dict[FluidNode, Dict[DeviceType, List[FLUID_TYPES]]],
                                  explode_factor=1.0,
                                  prog_func: Union[Callable, None] = None,
                                  text_func: Union[Callable, None] = None,
                                  tcsc_devices: List[TCSC] | None = None,
                                  sssc_devices: List[SSSC] | None = None,
                                  ipfc_devices: List[IPFC] | None = None):
        """
        Add a elements to the schematic scene
        :param buses: list of Bus objects
        :param lines: list of Line objects
        :param dc_lines: list of DcLine objects
        :param transformers2w: list of Transformer Objects
        :param transformers3w: list of Transformer3W Objects
        :param transformers_nw: list of TransformerNW Objects
        :param hvdc_lines: list of HvdcLine objects
        :param vsc_devices: list Vsc objects
        :param upfc_devices: List of UPFC devices
        :param switches: List of switches
        :param fluid_nodes: List of FluidNode devices
        :param fluid_paths: List of FluidPath devices
        :param injections_by_bus:
        :param injections_by_fluid_node:
        :param explode_factor: factor of "explosion": Separation of the nodes factor
        :param prog_func: progress report function
        :param text_func: Text report function
        """
        # --------------------------------------------------------------------------------------------------------------
        # first create the buses
        if text_func is not None:
            text_func('Creating schematic buses')

        nn = len(buses)
        for i, bus in enumerate(buses):

            if not bus.internal:  # 3w transformer buses are not represented

                if prog_func is not None:
                    prog_func((i + 1) / nn * 100.0)

                graphic_obj = self.add_api_bus(bus=bus,
                                               injections_by_tpe=injections_by_bus.get(bus, dict()),
                                               explode_factor=explode_factor)
                self.add_to_scene(graphic_obj)

        # --------------------------------------------------------------------------------------------------------------

        if text_func is not None:
            text_func('Creating schematic Fluid nodes devices')

        nn = len(fluid_nodes)
        for i, elm in enumerate(fluid_nodes):

            if prog_func is not None:
                prog_func((i + 1) / nn * 100.0)

            graphic_obj = self.add_api_fluid_node(node=elm,
                                                  injections_by_tpe=injections_by_fluid_node.get(elm, dict()))

            self.add_to_scene(graphic_obj)

        # --------------------------------------------------------------------------------------------------------------
        if text_func is not None:
            text_func('Creating schematic line devices')

        nn = len(lines)
        for i, branch in enumerate(lines):

            if prog_func is not None:
                prog_func((i + 1) / nn * 100.0)

            graphic_obj = self.add_api_line(branch)
            self.add_to_scene(graphic_obj)

        # --------------------------------------------------------------------------------------------------------------
        if text_func is not None:
            text_func('Creating schematic line devices')

        nn = len(dc_lines)
        for i, branch in enumerate(dc_lines):

            if prog_func is not None:
                prog_func((i + 1) / nn * 100.0)

            graphic_obj = self.add_api_dc_line(branch)
            self.add_to_scene(graphic_obj)

        # --------------------------------------------------------------------------------------------------------------
        if text_func is not None:
            text_func('Creating schematic transformer devices')

        nn = len(transformers2w)
        for i, branch in enumerate(transformers2w):

            if prog_func is not None:
                prog_func((i + 1) / nn * 100.0)

            graphic_obj = self.add_api_transformer(branch)
            self.add_to_scene(graphic_obj)

        # --------------------------------------------------------------------------------------------------------------
        if text_func is not None:
            text_func('Creating schematic transformer3w devices')

        nn = len(transformers3w)
        for i, elm in enumerate(transformers3w):

            if prog_func is not None:
                prog_func((i + 1) / nn * 100.0)

            graphic_obj = self.add_api_transformer_3w(elm, set_voltage=False)
            self.add_to_scene(graphic_obj)

        # --------------------------------------------------------------------------------------------------------------
        if text_func is not None:
            text_func('Creating schematic transformerNW devices')

        nn = len(transformers_nw)
        for i, elm in enumerate(transformers_nw):

            if prog_func is not None:
                prog_func((i + 1) / nn * 100.0)

            graphic_obj = self.add_api_transformer_nw(elm, set_voltage=False)
            self.add_to_scene(graphic_obj)

        # --------------------------------------------------------------------------------------------------------------
        if text_func is not None:
            text_func('Creating schematic HVDC devices')

        nn = len(hvdc_lines)
        for i, branch in enumerate(hvdc_lines):

            if prog_func is not None:
                prog_func((i + 1) / nn * 100.0)

            graphic_obj = self.add_api_hvdc(branch)
            self.add_to_scene(graphic_obj)

        # --------------------------------------------------------------------------------------------------------------
        if text_func is not None:
            text_func('Creating schematic VSC devices')

        nn = len(vsc_devices)
        for i, branch in enumerate(vsc_devices):

            if prog_func is not None:
                prog_func((i + 1) / nn * 100.0)

            graphic_obj = self.add_api_vsc(elm=branch,
                                           x=branch.x,
                                           y=branch.y)
            self.add_to_scene(graphic_obj)

        # --------------------------------------------------------------------------------------------------------------
        if text_func is not None:
            text_func('Creating schematic UPFC devices')

        nn = len(upfc_devices)
        for i, branch in enumerate(upfc_devices):

            if prog_func is not None:
                prog_func((i + 1) / nn * 100.0)

            graphic_obj = self.add_api_upfc(branch)
            self.add_to_scene(graphic_obj)

        # --------------------------------------------------------------------------------------------------------------
        if tcsc_devices is not None:
            if text_func is not None:
                text_func('Creating schematic TCSC devices')

            nn = len(tcsc_devices)
            for i, branch in enumerate(tcsc_devices):
                if prog_func is not None:
                    prog_func((i + 1) / nn * 100.0)
                else:
                    pass
                graphic_obj = self.add_api_tcsc(branch)
                self.add_to_scene(graphic_obj)
        else:
            pass

        # --------------------------------------------------------------------------------------------------------------
        if sssc_devices is not None:
            if text_func is not None:
                text_func('Creating schematic SSSC devices')

            nn = len(sssc_devices)
            for i, branch in enumerate(sssc_devices):
                if prog_func is not None:
                    prog_func((i + 1) / nn * 100.0)
                else:
                    pass
                graphic_obj = self.add_api_sssc(branch)
                self.add_to_scene(graphic_obj)
        else:
            pass

        # --------------------------------------------------------------------------------------------------------------
        if ipfc_devices is not None:
            if text_func is not None:
                text_func('Creating schematic IPFC devices')

            nn = len(ipfc_devices)
            for i, branch in enumerate(ipfc_devices):
                if prog_func is not None:
                    prog_func((i + 1) / nn * 100.0)
                else:
                    pass
                graphic_obj = self.add_api_ipfc(branch)
                self.add_to_scene(graphic_obj)
        else:
            pass

        # --------------------------------------------------------------------------------------------------------------
        if text_func is not None:
            text_func('Creating schematic switches')

        nn = len(switches)
        for i, branch in enumerate(switches):

            if prog_func is not None:
                prog_func((i + 1) / nn * 100.0)

            graphic_obj = self.add_api_switch(branch)
            self.add_to_scene(graphic_obj)

        # --------------------------------------------------------------------------------------------------------------
        if text_func is not None:
            text_func('Creating schematic Fluid paths devices')

        nn = len(fluid_paths)
        for i, elm in enumerate(fluid_paths):

            if prog_func is not None:
                prog_func((i + 1) / nn * 100.0)

            graphic_obj = self.add_api_fluid_path(elm)
            self.add_to_scene(graphic_obj)

    def align_schematic(self, buses: List[Bus] = ()):
        """
        Align the scene view to the content
        :param buses: list of buses to use for alignment
        """
        # figure limits
        min_x = sys.maxsize
        min_y = sys.maxsize
        max_x = -sys.maxsize
        max_y = -sys.maxsize

        if len(buses):
            lst = buses
        else:
            lst = self.circuit.get_buses()

        if len(lst):
            # first pass
            for bus in lst:

                graphic_object = self._query_bus_graphic(bus)

                if graphic_object:
                    graphic_object.arrange_children()
                    x = graphic_object.pos().x()
                    y = graphic_object.pos().y()

                    # compute the boundaries of the grid
                    max_x = max(max_x, x)
                    min_x = min(min_x, x)
                    max_y = max(max_y, y)
                    min_y = min(min_y, y)

            # second pass
            for bus in lst:
                location = self.diagram.query_point(bus)
                graphic_object = self._query_bus_graphic(bus)

                if graphic_object:
                    # get the item position
                    x = graphic_object.pos().x()
                    y = graphic_object.pos().y()
                    location.x = x - min_x
                    location.y = y - max_y
                    graphic_object.set_position(location.x, location.y)

            # set the figure limits
            self.set_limits(0, max_x - min_x, min_y - max_y, 0)

            #  center the view
            self.center_nodes()

    def clear(self) -> None:
        """
        Clear the schematic
        """
        self._overview_connections.clear()
        self._overview_connection_branches.clear()
        self._virtual_node_graphics.clear()
        super().clear()
        self.diagram_scene.clear()
        self._group_graphics.clear()
        self._group_branches.clear()
        self._group_nodes.clear()

    def recolour_mode(self) -> None:
        """
        Change the colour according to the system theme
        :return:
        """
        palette = self.palette()
        ACTIVE['color'] = QColor(palette.color(palette.ColorGroup.Active, palette.ColorRole.WindowText))
        ACTIVE['text'] = QColor(palette.color(palette.ColorGroup.Active, palette.ColorRole.Text))
        ACTIVE['background'] = QColor(palette.color(palette.ColorGroup.Active, palette.ColorRole.Window))

        for device_type, graphics_dict in self.graphics_manager.graphic_dict.items():
            for idtag, graphic_object in graphics_dict.items():
                if graphic_object is not None:
                    graphic_object.recolour_mode()
        for group_graphic in self._group_graphics.values():
            group_graphic.recolour_mode()
        for _, _, line, _ in self._overview_connections:
            if is_qt_object_available(line):
                line.setPen(QPen(QColor(ACTIVE['color']), 2.0))
            else:
                pass

    def set_big_bus_marker(self, buses: List[Bus], color: QColor):
        """
        Set a big marker at the selected buses
        :param buses: list of Bus objects
        :param color: colour to use
        """

        for bus in buses:

            graphic_obj = self._query_bus_graphic(bus)
            if graphic_obj is not None:
                graphic_obj.add_big_marker(color=color)
                graphic_obj.setSelected(True)

    def set_big_bus_marker_colours(self,
                                   buses: List[Bus],
                                   colors: Iterable[QColor],
                                   tool_tips: Union[None, List[str]] = None):
        """
        Set a big marker at the selected buses with the matching colours
        :param buses: list of Bus objects
        :param colors: list of colour to use
        :param tool_tips: list of tool tips (optional)
        """

        if tool_tips:
            for bus, color, tool_tip in zip(buses, colors, tool_tips):

                graphic_obj = self._query_bus_graphic(bus)

                if graphic_obj is not None:
                    graphic_obj.add_big_marker(color=color, tool_tip_text=tool_tip)
                    graphic_obj.setSelected(True)
        else:
            for bus, color in zip(buses, colors):

                graphic_obj = self._query_bus_graphic(bus)

                if graphic_obj is not None:
                    graphic_obj.add_big_marker(color=color)
                    graphic_obj.setSelected(True)

    def clear_big_bus_markers(self) -> None:
        """
        Set a big marker at the selected buses
        """

        graphic_objects_list = self.graphics_manager.get_device_type_list(DeviceType.BusDevice)

        for graphic_object in graphic_objects_list:
            graphic_object.delete_big_marker()

    def set_dark_mode(self) -> None:
        """
        Set the dark theme
        :return:
        """
        if not self.diagram.use_api_colors:
            self.recolour_mode()

    def set_light_mode(self) -> None:
        """
        Set the light theme
        :return:
        """
        if not self.diagram.use_api_colors:
            self.recolour_mode()

    def _sync_multiwinding_transformer_result_colours(self) -> None:
        """
        Propagate winding branch colours to the corresponding winding circles in
        multi-winding transformer graphics.
        """
        for transformer in self.circuit.transformers3w:
            graphic_object = self._query_transformer3w_graphic(transformer)
            if graphic_object is not None:
                for i, conn in enumerate(graphic_object.connection_lines):
                    if conn is None:
                        graphic_object.set_winding_color(i, graphic_object.color)
                    else:
                        graphic_object.set_winding_color(i, conn._route_item.pen().color())

        for transformer in self.circuit.transformers_nw:
            graphic_object = self._query_transformer_nw_graphic(transformer)
            if graphic_object is not None:
                for i, conn in enumerate(graphic_object.connection_lines):
                    if conn is None:
                        graphic_object.set_winding_color(i, graphic_object.color)
                    else:
                        graphic_object.set_winding_color(i, conn._route_item.pen().color())

    def _get_voltage_result_color(self,
                                  value: float,
                                  cmap: palettes.Colormaps | None,
                                  voltage_cmap: Callable) -> QColor:
        """

        :param value:
        :param cmap:
        :param voltage_cmap:
        :return:
        """
        a = 255
        if cmap == palettes.Colormaps.Green2Red:
            b, g, r = palettes.green_to_red_bgr(value)
        elif cmap == palettes.Colormaps.Heatmap:
            b, g, r = palettes.heatmap_palette_bgr(value)
        elif cmap == palettes.Colormaps.TSO:
            b, g, r = palettes.tso_substation_palette_bgr(value)
        else:
            r, g, b, a = voltage_cmap(value)
            r *= 255
            g *= 255
            b *= 255
            a *= 255
        return QColor(r, g, b, a)

    @staticmethod
    def _get_branch_result_color(value: float,
                                 cmap: palettes.Colormaps | None,
                                 loading_cmap: Callable,
                                 nominal_voltage: float) -> QColor:
        """

        :param value:
        :param cmap:
        :param loading_cmap:
        :param nominal_voltage:
        :return:
        """
        a = 255
        if cmap == palettes.Colormaps.Green2Red:
            b, g, r = palettes.green_to_red_bgr(value)
        elif cmap == palettes.Colormaps.Heatmap:
            b, g, r = palettes.heatmap_palette_bgr(value)
        elif cmap == palettes.Colormaps.TSO:
            b, g, r = palettes.tso_line_palette_bgr(nominal_voltage, value)
        else:
            r, g, b, a = loading_cmap(value)
            r *= 255
            g *= 255
            b *= 255
            a *= 255
        return QColor(r, g, b, a)

    def _colour_bus_results(self,
                            Sbus: CxVec,
                            bus_active: IntVec,
                            vabs: Vec,
                            vang: Vec,
                            vnorm: Vec,
                            types: IntVec | None,
                            bus_types: list[str],
                            voltage_cmap: Callable,
                            cmap: palettes.Colormaps | None,
                            use_flow_based_width: bool,
                            apply_result_coloring: bool = True) -> None:
        """

        :param Sbus:
        :param bus_active:
        :param vabs:
        :param vang:
        :param vnorm:
        :param types:
        :param bus_types:
        :param voltage_cmap:
        :param cmap:
        :param use_flow_based_width:
        :return:
        """
        nbus = self.circuit.get_bus_number()
        if nbus != len(vnorm):
            error_msg(self.tr("Bus results length differs from the number of Bus results. \n"
                              "Did you change the number of devices? If so, re-run the simulation."))
            return

        for i, bus in enumerate(self.circuit.buses):
            graphic_object = self._query_bus_graphic(bus)
            if graphic_object is not None:
                if bus_active[i]:
                    graphic_object.set_values(i=i,
                                              Vm=vabs[i],
                                              Va=vang[i],
                                              P=Sbus[i].real if Sbus is not None else None,
                                              Q=Sbus[i].imag if Sbus is not None else None,
                                              tpe=bus_types[int(types[i])] if types is not None else None)
                    if apply_result_coloring:
                        graphic_object.set_tile_color(self._get_voltage_result_color(vnorm[i], cmap, voltage_cmap))
                    else:
                        graphic_object.update_color()
                    if use_flow_based_width:
                        graphic_object.change_size(w=graphic_object.w)
                else:
                    graphic_object.set_tile_color(QColor(115, 115, 115, 255))
                    graphic_object.clear_label()

        self._colour_grouped_bus_results(Sbus=Sbus,
                                         bus_active=bus_active,
                                         vabs=vabs,
                                         vnorm=vnorm,
                                         voltage_cmap=voltage_cmap,
                                         cmap=cmap,
                                         apply_result_coloring=apply_result_coloring)

    def _colour_grouped_bus_results(self,
                                    Sbus: CxVec,
                                    bus_active: IntVec,
                                    vabs: Vec,
                                    vnorm: Vec,
                                    voltage_cmap: Callable,
                                    cmap: palettes.Colormaps | None,
                                    apply_result_coloring: bool = True) -> None:
        """
        Color visible collapsed group circles using the worst voltage magnitude of their active buses.

        :param Sbus: Complex nodal power vector in MVA.
        :param bus_active: Bus active flags.
        :param vabs: Bus voltage magnitudes in p.u.
        :param vnorm: Normalized voltage magnitudes for color mapping.
        :param voltage_cmap: Default voltage colormap function.
        :param cmap: Optional user colormap enum.
        :param apply_result_coloring: Whether to apply voltage result fill colors.
        :return: None.
        """
        if not self._group_graphics:
            return
        else:
            pass

        bus_idx_by_idtag: Dict[str, int] = {bus.idtag: i for i, bus in enumerate(self.circuit.buses)}
        for group_graphic in self._group_graphics.values():
            if not group_graphic.isVisible():
                continue
            else:
                pass
            group_bus_ids: list[str] = self.diagram.get_group_bus_ids(group_graphic.group)
            active_indices: list[int] = [
                bus_idx_by_idtag[bus_id]
                for bus_id in group_bus_ids
                if bus_id in bus_idx_by_idtag and bus_active[bus_idx_by_idtag[bus_id]]
            ]
            if active_indices:
                worst_idx: int = max(active_indices, key=lambda idx: abs(float(vabs[idx]) - 1.0))
                min_vm: float = min(float(vabs[idx]) for idx in active_indices)
                max_vm: float = max(float(vabs[idx]) for idx in active_indices)
                tooltip: str = (f"{group_graphic.group.name}\n"
                                f"Active buses: {len(active_indices)}/{len(group_bus_ids)}\n"
                                f"Vm: {min_vm:.4f} .. {max_vm:.4f} [p.u.]")
                if Sbus is not None:
                    total_s: complex = sum(complex(Sbus[idx]) for idx in active_indices)
                    tooltip += f"\nP total: {total_s.real:.4f} [MW]\nQ total: {total_s.imag:.4f} [MVAr]"
                else:
                    pass
                if apply_result_coloring:
                    fill: QColor = self._get_voltage_result_color(vnorm[worst_idx], cmap, voltage_cmap)
                    group_graphic.set_result_colour(fill=fill, tooltip=tooltip)
                else:
                    group_graphic.recolour_mode()
                    group_graphic.setToolTip(tooltip)
            else:
                group_graphic.set_result_colour(
                    fill=QColor(115, 115, 115, 255),
                    tooltip=f"{group_graphic.group.name}\nInactive",
                )

    def _colour_overview_connection_lines(self, branch_id: str, pen: QPen, tooltip: str) -> None:
        """
        Apply a result pen and tooltip to any grouped-overview boundary lines for ``branch_id``.

        :param branch_id: Branch idtag.
        :param pen: Result pen to apply.
        :param tooltip: Result tooltip text.
        :return: None.
        """
        overview_lines: list[QGraphicsLineItem] | None = self._overview_connection_branches.get(branch_id, None)
        if overview_lines is not None:
            for line in overview_lines:
                if is_qt_object_available(line):
                    line.setPen(pen)
                    line.setToolTip(tooltip)
                else:
                    pass
        else:
            pass

    def _colour_branch_results(self,
                               Sf: CxVec | None,
                               St: CxVec | None,
                               loadings: CxVec,
                               losses: CxVec | None,
                               br_active: IntVec,
                               hvdc_Pf: Vec | None,
                               loading_label: str,
                               use_flow_based_width: bool,
                               min_branch_width: int,
                               max_branch_width: int,
                               loading_cmap: Callable,
                               cmap: palettes.Colormaps | None,
                               ma: Vec | None,
                               tau: Vec | None,
                               is_three_phase: bool = False) -> float | None:
        """

        :param Sf:
        :param St:
        :param loadings:
        :param losses:
        :param br_active:
        :param hvdc_Pf:
        :param loading_label:
        :param use_flow_based_width:
        :param min_branch_width:
        :param max_branch_width:
        :param loading_cmap:
        :param cmap:
        :param ma:
        :param tau:
        :param is_three_phase:
        :return:
        """
        if Sf is None or len(Sf) == 0:
            return 1.0

        lnorm = np.abs(loadings)
        lnorm[lnorm == np.inf] = 0
        sf_abs = np.abs(Sf)
        max_flow = sf_abs.max()

        if hvdc_Pf is not None and len(hvdc_Pf) > 0:
            max_flow = max(max_flow, np.abs(hvdc_Pf).max())

        nbr = self.circuit.get_branch_number(add_vsc=False, add_hvdc=False, add_switch=True)
        if not ((nbr == len(Sf) and not is_three_phase) or (is_three_phase and 3 * nbr == len(Sf))):
            error_msg(self.tr("Branch results length differs from the number of branch results. \n"
                              "Did you change the number of devices? If so, re-run the simulation."))
            return None

        ph = np.array([0, 1, 2])
        for i, branch in enumerate(self.circuit.get_branches_iter(add_vsc=False, add_hvdc=False, add_switch=True)):
            graphic_object = self._query_line_graphic(branch)
            has_overview: bool = branch.idtag in self._overview_connection_branches
            if graphic_object is not None or has_overview:
                default_width: float = graphic_object.pen_width if graphic_object is not None else 2.0

                if br_active[i]:
                    if is_three_phase:
                        k_idx = 3 * i + ph
                        l_color_val = max(lnorm[k_idx])
                        tooltip = str(i) + ': ' + branch.name

                        for ph_idx, pname in enumerate(['a', 'b', 'c']):
                            k = 3 * i + ph_idx
                            tooltip += f'\n{loading_label} {pname}: {lnorm[k] * 100:10.4f} [%]'
                            tooltip += f'\nPf {pname}:\t{Sf[k]:10.4f} [MVA]'
                            if St is not None:
                                tooltip += f'\nPt {pname}:\t{St[k]:10.4f} [MVA]'
                            if losses is not None:
                                tooltip += f'\nLoss {pname}:\t{losses[k]:10.4f} [MVA]'
                            if branch.device_type == DeviceType.Transformer2WDevice:
                                if ma is not None:
                                    ma_idx = _get_branch_result_index(i, ph_idx, ma, is_three_phase=True)
                                    tooltip += f'\ntap module {pname}:\t{ma[ma_idx]:10.4f}'
                                if tau is not None:
                                    tau_idx = _get_branch_result_index(i, ph_idx, tau, is_three_phase=True)
                                    tooltip += f'\ntap angle {pname}:\t{tau[tau_idx]:10.4f} [rad]'
                            tooltip += "\n"
                        sf_norm = max(sf_abs[k_idx]) / max(max_flow, 1e-20)
                        arrow_sf = Sf[k_idx].sum()
                        arrow_st = St[k_idx].sum() if St is not None else None
                    else:
                        l_color_val = lnorm[i]
                        tooltip = str(i) + ': ' + branch.name
                        tooltip += '\n' + loading_label + ': ' + "{:10.4f}".format(lnorm[i] * 100) + ' [%]'
                        tooltip += '\nPower (from):\t' + "{:10.4f}".format(Sf[i]) + ' [MVA]'
                        if St is not None:
                            tooltip += '\nPower (to):\t' + "{:10.4f}".format(St[i]) + ' [MVA]'
                        if losses is not None:
                            tooltip += '\nLosses:\t\t' + "{:10.4f}".format(losses[i]) + ' [MVA]'
                        if branch.device_type == DeviceType.Transformer2WDevice:
                            if ma is not None:
                                tooltip += '\ntap module:\t' + "{:10.4f}".format(ma[i])
                            if tau is not None:
                                tooltip += '\ntap angle:\t' + "{:10.4f}".format(tau[i]) + ' rad'
                        sf_norm = sf_abs[i] / max(max_flow, 1e-20)
                        arrow_sf = Sf[i]
                        arrow_st = St[i] if St is not None else None

                    width = int(np.floor(min_branch_width + sf_norm * (max_branch_width - min_branch_width))) \
                        if use_flow_based_width else default_width
                    color = self._get_branch_result_color(l_color_val,
                                                          cmap,
                                                          loading_cmap,
                                                          branch.get_max_bus_nominal_voltage())
                    if graphic_object is not None:
                        graphic_object.setToolTipText(tooltip)
                        graphic_object.set_colour(color, width, Qt.PenStyle.SolidLine)
                        if isinstance(graphic_object, LineGraphicTemplateItem):
                            graphic_object.set_arrows_with_power(Sf=arrow_sf, St=arrow_st)
                    else:
                        pass
                    if has_overview:
                        self._colour_overview_connection_lines(
                            branch_id=branch.idtag,
                            pen=QPen(color, width, Qt.PenStyle.SolidLine),
                            tooltip=tooltip,
                        )
                    else:
                        pass
                else:
                    inactive_pen: QPen = QPen(QColor(115, 115, 115, 255), default_width, Qt.PenStyle.DashLine)
                    if graphic_object is not None:
                        graphic_object.set_pen(inactive_pen)
                        graphic_object.setToolTipText("")
                        if isinstance(graphic_object, LineGraphicTemplateItem):
                            graphic_object.set_arrows_with_power(Sf=None, St=None)
                    else:
                        pass
                    if has_overview:
                        self._colour_overview_connection_lines(
                            branch_id=branch.idtag,
                            pen=inactive_pen,
                            tooltip="",
                        )
                    else:
                        pass

        self._sync_multiwinding_transformer_result_colours()
        return max_flow

    def _colour_vsc_results(self,
                            vsc_Pf: Vec | None,
                            vsc_Pt: Vec | None,
                            vsc_Qt: Vec | None,
                            vsc_losses: Vec | None,
                            vsc_loading: Vec | None,
                            vsc_active: IntVec | None,
                            loading_label: str,
                            use_flow_based_width: bool,
                            min_branch_width: int,
                            max_branch_width: int,
                            loading_cmap: Callable,
                            cmap: palettes.Colormaps | None,
                            max_flow: float,
                            vsc_Pfn: Vec | None = None) -> None:
        """

        :param vsc_Pf:
        :param vsc_Pt:
        :param vsc_Qt:
        :param vsc_losses:
        :param vsc_loading:
        :param vsc_active:
        :param loading_label:
        :param use_flow_based_width:
        :param min_branch_width:
        :param max_branch_width:
        :param loading_cmap:
        :param cmap:
        :param max_flow:
        :param vsc_Pfn: DC negative-pole power, when available.
        :return:
        """
        if vsc_Pf is None:
            return

        vsc_sending_power_norm = np.abs(vsc_Pt if vsc_Qt is None else vsc_Pt + 1j * vsc_Qt) / (max_flow + 1e-20)
        if self.circuit.get_converter_number() != len(vsc_Pf):
            error_msg(self.tr("Converter results length differs from the number of converters. \n"
                              "Did you change the number of devices? If so, re-run the simulation."))
            return

        for i, elm in enumerate(chain(self.circuit.vsc_devices, self.circuit.lcc_devices)):
            graphic_object = self.graphics_manager.query(elm)
            if isinstance(graphic_object, VscGraphicItem3Term):
                color: QColor = self._get_branch_result_color(abs(vsc_loading[i]), cmap, loading_cmap,
                                                              elm.get_max_bus_nominal_voltage()) \
                    if vsc_active[i] else QColor(115, 115, 115, 255)
                style = Qt.PenStyle.SolidLine if vsc_active[i] else Qt.PenStyle.DashLine
                width: float = (int(np.floor(min_branch_width + vsc_sending_power_norm[i] *
                                             (max_branch_width - min_branch_width)))
                                if use_flow_based_width else graphic_object.pen_width)
                graphic_object.setPen(QPen(color, width, style))
                tooltip: str = (f"{elm.name}\nPower (from): {vsc_Pf[i]:.4f} MW\n"
                                f"Power (to): {vsc_Pt[i]:.4f} MW\n"
                                f"{loading_label}: {abs(vsc_loading[i]) * 100:.4f} %")
                if vsc_Qt is not None:
                    tooltip += f"\nReactive power (to): {vsc_Qt[i]:.4f} MVAr"
                else:
                    pass
                if vsc_losses is not None:
                    tooltip += f"\nLosses: {vsc_losses[i]:.4f} MW"
                else:
                    pass
                if vsc_Pfn is not None:
                    tooltip += f"\nPower (negative pole): {vsc_Pfn[i]:.4f} MW"
                else:
                    pass
                graphic_object.setToolTip(tooltip)
                for connection in graphic_object.get_associated_widgets():
                    connection.set_colour(color, width, style)
                    connection.setToolTipText(tooltip)
                    if not vsc_active[i]:
                        connection.set_arrows_with_power(None, None)
                    elif connection is graphic_object.conn_line_dc_p:
                        connection.set_arrows_with_power(complex(vsc_Pf[i], 0.0), None)
                    elif connection is graphic_object.conn_line_ac:
                        reactive_power: float = 0.0 if vsc_Qt is None else vsc_Qt[i]
                        connection.set_arrows_with_power(complex(vsc_Pt[i], reactive_power), None)
                    elif connection is graphic_object.conn_line_dc_n and vsc_Pfn is not None:
                        connection.set_arrows_with_power(complex(vsc_Pfn[i], 0.0), None)
                    else:
                        connection.set_arrows_with_power(None, None)
            elif isinstance(graphic_object, VscGraphicItem):

                if vsc_active[i]:
                    width = int(np.floor(min_branch_width + vsc_sending_power_norm[i] *
                                         (max_branch_width - min_branch_width))) \
                        if use_flow_based_width else graphic_object.pen_width
                    style = Qt.PenStyle.SolidLine if elm.active else Qt.PenStyle.DashLine
                    color = self._get_branch_result_color(abs(vsc_loading[i]),
                                                          cmap,
                                                          loading_cmap,
                                                          elm.get_max_bus_nominal_voltage()) \
                        if elm.active else QColor(115, 115, 115, 255)

                    tooltip = str(i) + ': ' + elm.name
                    tooltip += '\n' + loading_label + ': ' + "{:10.4f}".format(abs(vsc_loading[i]) * 100) + ' [%]'
                    tooltip += '\nPower (from):\t' + "{:10.4f}".format(vsc_Pf[i]) + ' [MW]'

                    if vsc_Qt is None:
                        if vsc_losses is not None:
                            tooltip += '\nPower (to):\t' + "{:10.4f}".format(vsc_Pt[i]) + ' [MW]'
                            tooltip += '\nLosses: \t\t' + "{:10.4f}".format(vsc_losses[i]) + ' [MW]'
                            graphic_object.set_arrows_with_power_vsc(Pf=vsc_Pf[i], Pt=vsc_Pt[i], Qt=0.0)
                        else:
                            graphic_object.set_arrows_with_power_vsc(Pf=vsc_Pf[i], Pt=-vsc_Pf[i], Qt=0.0)
                    else:
                        if vsc_losses is not None:
                            tooltip += '\nPower (to):\t' + "{:10.4f}".format(vsc_Pt[i]) + ' [MW]'
                            tooltip += '\nPower (to):\t' + "{:10.4f}".format(vsc_Qt[i]) + ' [Mvar]'
                            tooltip += '\nLosses: \t\t' + "{:10.4f}".format(vsc_losses[i]) + ' [MW]'
                            graphic_object.set_arrows_with_power_vsc(Pf=vsc_Pf[i], Pt=vsc_Pt[i], Qt=vsc_Qt[i])
                        else:
                            graphic_object.set_arrows_with_power_vsc(Pf=vsc_Pf[i], Pt=-vsc_Pf[i], Qt=vsc_Qt[i])

                    graphic_object.setToolTipText(tooltip)
                    graphic_object.set_colour(color, width, style)
                else:
                    graphic_object.set_pen(QPen(QColor(115, 115, 115, 255),
                                                graphic_object.pen_width,
                                                Qt.PenStyle.DashLine))

    def _colour_hvdc_results(self,
                             hvdc_Pf: Vec | None,
                             hvdc_Pt: Vec | None,
                             hvdc_losses: Vec | None,
                             hvdc_loading: Vec | None,
                             hvdc_active: IntVec | None,
                             loading_label: str,
                             use_flow_based_width: bool,
                             min_branch_width: int,
                             max_branch_width: int,
                             loading_cmap: Callable,
                             cmap: palettes.Colormaps | None,
                             max_flow: float) -> None:
        """

        :param hvdc_Pf:
        :param hvdc_Pt:
        :param hvdc_losses:
        :param hvdc_loading:
        :param hvdc_active:
        :param loading_label:
        :param use_flow_based_width:
        :param min_branch_width:
        :param max_branch_width:
        :param loading_cmap:
        :param cmap:
        :param max_flow:
        :return:
        """
        if hvdc_Pf is None or hvdc_loading is None:
            return

        hvdc_sending_power_norm = np.abs(hvdc_Pf) / (max_flow + 1e-20)
        if self.circuit.get_hvdc_number() != len(hvdc_Pf):
            error_msg(self.tr("HVDC results length differs from the number of HVDC results. \n"
                              "Did you change the number of devices? If so, re-run the simulation."))
            return

        for i, elm in enumerate(self.circuit.hvdc_lines):
            graphic_object = self._query_hvdc_graphic(elm)
            if graphic_object is not None:

                if hvdc_active[i]:
                    width = int(np.floor(min_branch_width + hvdc_sending_power_norm[i] *
                                         (max_branch_width - min_branch_width))) \
                        if use_flow_based_width else graphic_object.pen_width
                    style = Qt.PenStyle.SolidLine if elm.active else Qt.PenStyle.DashLine
                    color = self._get_branch_result_color(abs(hvdc_loading[i]),
                                                          cmap,
                                                          loading_cmap,
                                                          elm.get_max_bus_nominal_voltage()) \
                        if elm.active else QColor(115, 115, 115, 255)

                    tooltip = str(i) + ': ' + elm.name
                    tooltip += '\n' + loading_label + ': ' + "{:10.4f}".format(abs(hvdc_loading[i]) * 100) + ' [%]'
                    tooltip += '\nPower (from):\t' + "{:10.4f}".format(hvdc_Pf[i]) + ' [MW]'

                    if hvdc_losses is not None:
                        tooltip += '\nPower (to):\t' + "{:10.4f}".format(hvdc_Pt[i]) + ' [MW]'
                        tooltip += '\nLosses: \t\t' + "{:10.4f}".format(hvdc_losses[i]) + ' [MW]'
                        graphic_object.set_arrows_with_hvdc_power(Pf=hvdc_Pf[i], Pt=hvdc_Pt[i])
                    else:
                        graphic_object.set_arrows_with_hvdc_power(Pf=hvdc_Pf[i], Pt=-hvdc_Pf[i])

                    graphic_object.setToolTipText(tooltip)
                    graphic_object.set_colour(color, width, style)
                else:
                    graphic_object.set_pen(QPen(QColor(115, 115, 115, 255),
                                                graphic_object.pen_width,
                                                Qt.PenStyle.DashLine))

    def _colour_fluid_path_results(self, fluid_path_flow: Vec | None) -> None:
        """

        :param fluid_path_flow:
        :return:
        """
        if fluid_path_flow is None:
            return

        if self.circuit.get_fluid_paths_number() != len(fluid_path_flow):
            return

        for i, elm in enumerate(self.circuit.fluid_paths):
            graphic_object = self._query_fluid_path_graphic(elm)
            if graphic_object is not None:
                graphic_object.set_api_object_color()
                graphic_object.set_arrows_with_fluid_flow(flow=fluid_path_flow[i])

    def _colour_fluid_node_results(self,
                                   vabs: Vec,
                                   vang: Vec,
                                   Sbus: CxVec,
                                   types: IntVec | None,
                                   bus_types: list[str],
                                   fluid_node_p2x_flow: Vec | None,
                                   fluid_node_current_level: Vec | None,
                                   fluid_node_spillage: Vec | None,
                                   fluid_node_flow_in: Vec | None,
                                   fluid_node_flow_out: Vec | None) -> None:
        """

        :param vabs:
        :param vang:
        :param Sbus:
        :param types:
        :param bus_types:
        :param fluid_node_p2x_flow:
        :param fluid_node_current_level:
        :param fluid_node_spillage:
        :param fluid_node_flow_in:
        :param fluid_node_flow_out:
        :return:
        """
        if fluid_node_current_level is None:
            return

        if self.circuit.get_fluid_nodes_number() != len(fluid_node_current_level):
            return

        bus_index_dict: Dict[Bus, int] = self.circuit.get_bus_index_dict()
        for i, elm in enumerate(self.circuit.fluid_nodes):
            graphic_object = self._query_fluid_node_graphic(elm)
            if graphic_object is not None:
                bus_idx: int | None = None
                bus_vm: float | None = None
                bus_va: float | None = None
                bus_p: float | None = None
                bus_q: float | None = None
                bus_tpe: str | None = None

                if elm.bus is None:
                    pass
                else:
                    bus_idx = bus_index_dict.get(elm.bus, None)

                if bus_idx is None:
                    pass
                elif bus_idx < 0:
                    bus_idx = None
                elif bus_idx >= len(vabs) or bus_idx >= len(vang):
                    bus_idx = None
                else:
                    bus_vm = float(vabs[bus_idx])
                    bus_va = float(vang[bus_idx])

                    if Sbus is None:
                        pass
                    elif bus_idx >= len(Sbus):
                        pass
                    else:
                        bus_p = float(Sbus[bus_idx].real)
                        bus_q = float(Sbus[bus_idx].imag)

                    if types is None:
                        pass
                    elif bus_idx >= len(types):
                        pass
                    else:
                        bus_type_index: int = int(types[bus_idx])

                        if 0 <= bus_type_index < len(bus_types):
                            bus_tpe = bus_types[bus_type_index]
                        else:
                            pass

                graphic_object.set_api_object_color()
                graphic_object.set_fluid_values(
                    i=i,
                    Vm=bus_vm if bus_vm is not None else 0.0,
                    Va=bus_va if bus_va is not None else 0.0,
                    P=bus_p,
                    Q=bus_q,
                    tpe=bus_tpe,
                    fluid_node_p2x_flow=fluid_node_p2x_flow[i] if fluid_node_p2x_flow is not None else None,
                    fluid_node_current_level=fluid_node_current_level[
                        i] if fluid_node_current_level is not None else None,
                    fluid_node_spillage=fluid_node_spillage[i] if fluid_node_spillage is not None else None,
                    fluid_node_flow_in=fluid_node_flow_in[i] if fluid_node_flow_in is not None else None,
                    fluid_node_flow_out=fluid_node_flow_out[i] if fluid_node_flow_out is not None else None,
                )

    def _clear_all_injection_results(self) -> None:
        """
        Clear every injection result overlay.

        :return: ``None``.
        """
        device_type: DeviceType

        for device_type in (
                DeviceType.GeneratorDevice,
                DeviceType.BatteryDevice,
                DeviceType.StaticGeneratorDevice,
                DeviceType.ShuntDevice,
                DeviceType.ControllableShuntDevice,
                DeviceType.LoadDevice,
                DeviceType.ExternalGridDevice,
                DeviceType.CurrentInjectionDevice,
        ):
            for graphic_object in self._get_device_type_graphics(device_type, InjectionTemplateGraphicItem):
                graphic_object.clear_result_visuals()

    def _build_injection_name_lookup(self, names: np.ndarray | list[str] | None) -> dict[str, int]:
        """
        Build a name-to-index lookup for injection result arrays.

        :param names: Result name sequence.
        :return: Lookup from device name to result index.
        """
        lookup: dict[str, int] = dict()
        counts: dict[str, int] = dict()

        if names is None:
            pass
        else:
            for name in names:
                name_str: str = str(name).strip()

                if name_str:
                    counts[name_str] = counts.get(name_str, 0) + 1
                else:
                    pass

            for index, name in enumerate(names):
                name_str = str(name).strip()

                # Ambiguous or blank result names cannot identify a unique device.
                if name_str and counts.get(name_str, 0) == 1:
                    lookup[name_str] = index
                else:
                    pass

        return lookup

    def _colour_generator_results(self,
                                  gen_p: Vec | None,
                                  gen_q: Vec | None,
                                  generator_lookup: dict[str, int]) -> None:
        """
        Colour generator injection results.

        :param gen_p: Generator active powers.
        :param gen_q: Generator reactive powers.
        :param generator_lookup: Generator result-name lookup.
        :return: ``None``.
        """
        generator_devices: list[Generator] = self.circuit.get_generators()
        generator_index: int
        generator: Generator

        # Result name vectors can be reordered by the engine, so named matches take priority.
        for generator_index, generator in enumerate(generator_devices):
            graphic_object = self._query_injection_graphic(generator)

            if graphic_object is None:
                pass
            else:
                result_index: int = _get_injection_result_index(
                    device_name=generator.name,
                    fallback_index=generator_index,
                    lookup=generator_lookup,
                )
                p_value: float | None = _get_optional_result_value(values=gen_p, index=result_index)
                q_value: float | None = _get_optional_result_value(values=gen_q, index=result_index)

                _apply_single_phase_injection_result(graphic_object=graphic_object,
                                                     device_name=generator.name,
                                                     tooltip_title="Generator results",
                                                     p_value=p_value,
                                                     q_value=q_value)

    def _colour_battery_results(self,
                                battery_p: Vec | None,
                                battery_q: Vec | None,
                                battery_lookup: dict[str, int]) -> None:
        """
        Colour battery injection results.

        :param battery_p: Battery active powers.
        :param battery_q: Battery reactive powers.
        :param battery_lookup: Battery result-name lookup.
        :return: ``None``.
        """
        battery_devices: list[Battery] = self.circuit.get_batteries()
        battery_index: int
        battery: Battery

        for battery_index, battery in enumerate(battery_devices):
            graphic_object = self._query_injection_graphic(battery)

            if graphic_object is None:
                pass
            else:
                result_index: int = _get_injection_result_index(
                    device_name=battery.name,
                    fallback_index=battery_index,
                    lookup=battery_lookup,
                )
                p_value: float | None = _get_optional_result_value(values=battery_p, index=result_index)
                q_value: float | None = _get_optional_result_value(values=battery_q, index=result_index)

                _apply_single_phase_injection_result(graphic_object=graphic_object,
                                                     device_name=battery.name,
                                                     tooltip_title="Battery results",
                                                     p_value=p_value,
                                                     q_value=q_value)

    def _colour_shunt_like_results(self,
                                   shunt_q: Vec | None,
                                   shunt_lookup: dict[str, int]) -> None:
        """
        Colour shunt-like injection results.

        :param shunt_q: Shunt-like reactive powers.
        :param shunt_lookup: Shunt-like result-name lookup.
        :return: ``None``.
        """
        shunt_like_devices: list[INJECTION_DEVICE_TYPES] = self.circuit.get_shunt_like_devices()
        shunt_index: int
        shunt_like_device: INJECTION_DEVICE_TYPES

        for shunt_index, shunt_like_device in enumerate(shunt_like_devices):
            graphic_object = self._query_injection_graphic(shunt_like_device)

            if graphic_object is None:
                pass
            else:
                result_index: int = _get_injection_result_index(
                    device_name=shunt_like_device.name,
                    fallback_index=shunt_index,
                    lookup=shunt_lookup,
                )
                q_value: float | None = _get_optional_result_value(values=shunt_q, index=result_index)

                if isinstance(shunt_like_device, ControllableShunt):
                    tooltip_title: str = "Controllable shunt results"
                else:
                    tooltip_title = "Shunt results"

                _apply_single_phase_injection_result(graphic_object=graphic_object,
                                                     device_name=shunt_like_device.name,
                                                     tooltip_title=tooltip_title,
                                                     p_value=None,
                                                     q_value=q_value)

    def _colour_static_generator_results(self, t_idx: int | None) -> None:
        """
        Colour static-generator injection results.

        :param t_idx: Optional time index for profile-backed injections.
        :return: ``None``.
        """
        static_generator_devices: list[StaticGenerator] = self.circuit.get_static_generators()
        static_generator: StaticGenerator

        for static_generator in static_generator_devices:
            graphic_object = self._query_injection_graphic(static_generator)

            if graphic_object is None:
                pass
            else:
                p_value: float = float(static_generator.get_P_at(t_idx, scn_idx=self.gui.database_tab.get_time_series_scn_idx()))
                q_value: float = float(static_generator.get_Q_at(t_idx, scn_idx=self.gui.database_tab.get_time_series_scn_idx()))

                _apply_single_phase_injection_result(graphic_object=graphic_object,
                                                     device_name=static_generator.name,
                                                     tooltip_title="Static generator setpoint",
                                                     p_value=_hide_zero_result_value(p_value),
                                                     q_value=_hide_zero_result_value(q_value))

    def _colour_load_results(self, t_idx: int | None) -> None:
        """
        Colour load injection results.

        :param t_idx: Optional time index for profile-backed injections.
        :return: ``None``.
        """
        load_devices: list[Load] = self.circuit.get_loads()
        load_device: Load

        for load_device in load_devices:
            graphic_object = self._query_injection_graphic(load_device)

            if graphic_object is None:
                pass
            else:
                p_value: float = -float(load_device.get_P_at(t_idx, scn_idx=self.gui.database_tab.get_time_series_scn_idx()))
                q_value: float = -float(load_device.get_Q_at(t_idx, scn_idx=self.gui.database_tab.get_time_series_scn_idx()))

                # Fall back to equivalent current channels when the ZIP power channels are empty.
                if p_value == 0.0 and q_value == 0.0:
                    p_value = -float(load_device.get_Ir_at(t_idx, scn_idx=self.gui.database_tab.get_time_series_scn_idx()))
                    q_value = -float(load_device.get_Ii_at(t_idx, scn_idx=self.gui.database_tab.get_time_series_scn_idx()))
                else:
                    pass

                _apply_single_phase_injection_result(graphic_object=graphic_object,
                                                     device_name=load_device.name,
                                                     tooltip_title="Load equivalent injection",
                                                     p_value=_hide_zero_result_value(p_value),
                                                     q_value=_hide_zero_result_value(q_value))

    def _colour_external_grid_results(self, t_idx: int | None) -> None:
        """
        Colour external-grid injection results.

        :param t_idx: Optional time index for profile-backed injections.
        :return: ``None``.
        """
        external_grid_devices: list[ExternalGrid] = self.circuit.get_external_grids()
        external_grid: ExternalGrid

        for external_grid in external_grid_devices:
            graphic_object = self._query_injection_graphic(external_grid)

            if graphic_object is None:
                pass
            else:
                p_value: float = -float(external_grid.get_P_at(t_idx, scn_idx=self.gui.database_tab.get_time_series_scn_idx()))
                q_value: float = -float(external_grid.get_Q_at(t_idx, scn_idx=self.gui.database_tab.get_time_series_scn_idx()))

                _apply_single_phase_injection_result(graphic_object=graphic_object,
                                                     device_name=external_grid.name,
                                                     tooltip_title="External grid equivalent injection",
                                                     p_value=_hide_zero_result_value(p_value),
                                                     q_value=_hide_zero_result_value(q_value))

    def _colour_current_injection_results(self, t_idx: int | None) -> None:
        """
        Colour current-injection results.

        :param t_idx: Optional time index for profile-backed injections.
        :return: ``None``.
        """
        current_injection_devices: list[CurrentInjection] = self.circuit.get_current_injections()
        current_injection: CurrentInjection

        for current_injection in current_injection_devices:
            graphic_object = self._query_injection_graphic(current_injection)

            if graphic_object is None:
                pass
            else:
                p_value: float = -float(current_injection.get_Ir_at(t_idx, scn_idx=self.gui.database_tab.get_time_series_scn_idx()))
                q_value: float = -float(current_injection.get_Ii_at(t_idx, scn_idx=self.gui.database_tab.get_time_series_scn_idx()))

                _apply_single_phase_injection_result(graphic_object=graphic_object,
                                                     device_name=current_injection.name,
                                                     tooltip_title="Current injection equivalent power",
                                                     p_value=_hide_zero_result_value(p_value),
                                                     q_value=_hide_zero_result_value(q_value))

    def _apply_three_phase_injection_result(self,
                                            graphic_object: InjectionTemplateGraphicItem,
                                            device_name: str,
                                            tooltip_title: str,
                                            qa: float | None,
                                            qb: float | None,
                                            qc: float | None,
                                            include_total_p: bool = False,
                                            pa: float | None = None,
                                            pb: float | None = None,
                                            pc: float | None = None) -> None:
        """
        Apply a three-phase result badge to an injection graphic.

        :param graphic_object: Injection graphic item.
        :param device_name: Injection device name.
        :param tooltip_title: Tooltip title.
        :param qa: Phase-a reactive power.
        :param qb: Phase-b reactive power.
        :param qc: Phase-c reactive power.
        :param include_total_p: Include aggregated active power in the badge.
        :param pa: Phase-a active power.
        :param pb: Phase-b active power.
        :param pc: Phase-c active power.
        :return: ``None``.
        """
        if qa is None and qb is None and qc is None:
            pass
        else:
            color: QColor = _get_injection_result_color(graphic_object=graphic_object)
            total_q: float = float((0.0 if qa is None else qa) +
                                   (0.0 if qb is None else qb) +
                                   (0.0 if qc is None else qc))
            lines: list[str] = list()

            if include_total_p:
                total_p: float = float((0.0 if pa is None else pa) +
                                       (0.0 if pb is None else pb) +
                                       (0.0 if pc is None else pc))
                lines.append(f"PΣ {total_p:+.1f} MW")
            else:
                pass

            lines.append(f"QΣ {total_q:+.1f} MVAr")

            tooltip_lines: list[str] = [device_name, tooltip_title]

            if include_total_p:
                if pa is None:
                    pass
                else:
                    tooltip_lines.append(f"Pa {pa:+.1f} MW")

                if pb is None:
                    pass
                else:
                    tooltip_lines.append(f"Pb {pb:+.1f} MW")

                if pc is None:
                    pass
                else:
                    tooltip_lines.append(f"Pc {pc:+.1f} MW")
            else:
                pass

            if qa is None:
                pass
            else:
                tooltip_lines.append(f"Qa {qa:+.1f} MVAr")

            if qb is None:
                pass
            else:
                tooltip_lines.append(f"Qb {qb:+.1f} MVAr")

            if qc is None:
                pass
            else:
                tooltip_lines.append(f"Qc {qc:+.1f} MVAr")

            graphic_object.set_result_visuals(lines=lines,
                                              tooltip="\n".join(tooltip_lines),
                                              color=color)

    def _colour_generator_results_3ph(self,
                                      gen_q_a: Vec | None,
                                      gen_q_b: Vec | None,
                                      gen_q_c: Vec | None,
                                      generator_lookup: dict[str, int]) -> None:
        """
        Colour three-phase generator results.

        :param gen_q_a: Generator phase-a reactive powers.
        :param gen_q_b: Generator phase-b reactive powers.
        :param gen_q_c: Generator phase-c reactive powers.
        :param generator_lookup: Generator result-name lookup.
        :return: ``None``.
        """
        generator_devices: list[Generator] = self.circuit.get_generators()
        index: int
        generator: Generator

        for index, generator in enumerate(generator_devices):
            graphic_object = self._query_injection_graphic(generator)

            if graphic_object is None:
                pass
            else:
                result_index: int = _get_injection_result_index(
                    device_name=generator.name,
                    fallback_index=index,
                    lookup=generator_lookup,
                )
                qa: float | None = None
                qb: float | None = None
                qc: float | None = None

                if gen_q_a is not None and result_index < len(gen_q_a):
                    qa = float(gen_q_a[result_index])
                else:
                    pass

                if gen_q_b is not None and result_index < len(gen_q_b):
                    qb = float(gen_q_b[result_index])
                else:
                    pass

                if gen_q_c is not None and result_index < len(gen_q_c):
                    qc = float(gen_q_c[result_index])
                else:
                    pass

                self._apply_three_phase_injection_result(graphic_object=graphic_object,
                                                         device_name=generator.name,
                                                         tooltip_title="Generator 3ph results",
                                                         qa=qa,
                                                         qb=qb,
                                                         qc=qc)

    def _colour_battery_results_3ph(self,
                                    battery_q_a: Vec | None,
                                    battery_q_b: Vec | None,
                                    battery_q_c: Vec | None,
                                    battery_lookup: dict[str, int]) -> None:
        """
        Colour three-phase battery results.

        :param battery_q_a: Battery phase-a reactive powers.
        :param battery_q_b: Battery phase-b reactive powers.
        :param battery_q_c: Battery phase-c reactive powers.
        :param battery_lookup: Battery result-name lookup.
        :return: ``None``.
        """
        battery_devices: list[Battery] = self.circuit.get_batteries()
        index: int
        battery: Battery

        for index, battery in enumerate(battery_devices):
            graphic_object = self._query_injection_graphic(battery)

            if graphic_object is None:
                pass
            else:
                result_index: int = _get_injection_result_index(
                    device_name=battery.name,
                    fallback_index=index,
                    lookup=battery_lookup,
                )
                qa: float | None = None
                qb: float | None = None
                qc: float | None = None

                if battery_q_a is not None and result_index < len(battery_q_a):
                    qa = float(battery_q_a[result_index])
                else:
                    pass

                if battery_q_b is not None and result_index < len(battery_q_b):
                    qb = float(battery_q_b[result_index])
                else:
                    pass

                if battery_q_c is not None and result_index < len(battery_q_c):
                    qc = float(battery_q_c[result_index])
                else:
                    pass

                self._apply_three_phase_injection_result(graphic_object=graphic_object,
                                                         device_name=battery.name,
                                                         tooltip_title="Battery 3ph results",
                                                         qa=qa,
                                                         qb=qb,
                                                         qc=qc)

    def _colour_shunt_like_results_3ph(self,
                                       shunt_q_a: Vec | None,
                                       shunt_q_b: Vec | None,
                                       shunt_q_c: Vec | None,
                                       shunt_lookup: dict[str, int]) -> None:
        """
        Colour three-phase shunt-like results.

        :param shunt_q_a: Shunt-like phase-a reactive powers.
        :param shunt_q_b: Shunt-like phase-b reactive powers.
        :param shunt_q_c: Shunt-like phase-c reactive powers.
        :param shunt_lookup: Shunt-like result-name lookup.
        :return: ``None``.
        """
        shunt_like_devices: list[INJECTION_DEVICE_TYPES] = self.circuit.get_shunt_like_devices()
        index: int
        shunt_like_device: INJECTION_DEVICE_TYPES

        for index, shunt_like_device in enumerate(shunt_like_devices):
            graphic_object = self._query_injection_graphic(shunt_like_device)

            if graphic_object is None:
                pass
            else:
                result_index: int = _get_injection_result_index(
                    device_name=shunt_like_device.name,
                    fallback_index=index,
                    lookup=shunt_lookup,
                )
                qa: float | None = None
                qb: float | None = None
                qc: float | None = None

                if shunt_q_a is not None and result_index < len(shunt_q_a):
                    qa = float(shunt_q_a[result_index])
                else:
                    pass

                if shunt_q_b is not None and result_index < len(shunt_q_b):
                    qb = float(shunt_q_b[result_index])
                else:
                    pass

                if shunt_q_c is not None and result_index < len(shunt_q_c):
                    qc = float(shunt_q_c[result_index])
                else:
                    pass

                if isinstance(shunt_like_device, ControllableShunt):
                    tooltip_title: str = "Controllable shunt 3ph results"
                else:
                    tooltip_title = "Shunt 3ph results"

                self._apply_three_phase_injection_result(graphic_object=graphic_object,
                                                         device_name=shunt_like_device.name,
                                                         tooltip_title=tooltip_title,
                                                         qa=qa,
                                                         qb=qb,
                                                         qc=qc)

    def _colour_static_generator_results_3ph(self, t_idx: int | None) -> None:
        """
        Colour three-phase static-generator results.

        :param t_idx: Optional time index for profile-backed injections.
        :return: ``None``.
        """
        static_generator_devices: list[StaticGenerator] = self.circuit.get_static_generators()
        static_generator: StaticGenerator

        for static_generator in static_generator_devices:
            graphic_object = self._query_injection_graphic(static_generator)

            if graphic_object is None:
                pass
            else:
                pa: float = float(static_generator.get_Pa_at(t_idx, scn_idx=self.gui.database_tab.get_time_series_scn_idx()))
                pb: float = float(static_generator.get_Pb_at(t_idx, scn_idx=self.gui.database_tab.get_time_series_scn_idx()))
                pc: float = float(static_generator.get_Pc_at(t_idx, scn_idx=self.gui.database_tab.get_time_series_scn_idx()))
                qa: float = float(static_generator.get_Qa_at(t_idx, scn_idx=self.gui.database_tab.get_time_series_scn_idx()))
                qb: float = float(static_generator.get_Qb_at(t_idx, scn_idx=self.gui.database_tab.get_time_series_scn_idx()))
                qc: float = float(static_generator.get_Qc_at(t_idx, scn_idx=self.gui.database_tab.get_time_series_scn_idx()))
                total_p: float = pa + pb + pc
                total_q: float = qa + qb + qc

                if total_p == 0.0 and total_q == 0.0:
                    pass
                else:
                    self._apply_three_phase_injection_result(graphic_object=graphic_object,
                                                             device_name=static_generator.name,
                                                             tooltip_title="Static generator 3ph setpoint",
                                                             qa=qa,
                                                             qb=qb,
                                                             qc=qc,
                                                             include_total_p=True,
                                                             pa=pa,
                                                             pb=pb,
                                                             pc=pc)

    def _colour_load_results_3ph(self, t_idx: int | None) -> None:
        """
        Colour three-phase load results.

        :param t_idx: Optional time index for profile-backed injections.
        :return: ``None``.
        """
        load_devices: list[Load] = self.circuit.get_loads()
        load_device: Load

        for load_device in load_devices:
            graphic_object = self._query_injection_graphic(load_device)

            if graphic_object is None:
                pass
            else:
                pa: float = -float(load_device.get_Pa_at(t_idx, scn_idx=self.gui.database_tab.get_time_series_scn_idx()))
                pb: float = -float(load_device.get_Pb_at(t_idx, scn_idx=self.gui.database_tab.get_time_series_scn_idx()))
                pc: float = -float(load_device.get_Pc_at(t_idx, scn_idx=self.gui.database_tab.get_time_series_scn_idx()))
                qa: float = -float(load_device.get_Qa_at(t_idx, scn_idx=self.gui.database_tab.get_time_series_scn_idx()))
                qb: float = -float(load_device.get_Qb_at(t_idx, scn_idx=self.gui.database_tab.get_time_series_scn_idx()))
                qc: float = -float(load_device.get_Qc_at(t_idx, scn_idx=self.gui.database_tab.get_time_series_scn_idx()))
                total_p: float = pa + pb + pc
                total_q: float = qa + qb + qc

                # Fall back to equivalent current channels when the ZIP power channels are empty.
                if total_p == 0.0 and total_q == 0.0:
                    pa = -float(load_device.get_Ir1_at(t_idx, scn_idx=self.gui.database_tab.get_time_series_scn_idx()))
                    pb = -float(load_device.get_Ir2_at(t_idx, scn_idx=self.gui.database_tab.get_time_series_scn_idx()))
                    pc = -float(load_device.get_Ir3_at(t_idx, scn_idx=self.gui.database_tab.get_time_series_scn_idx()))
                    qa = -float(load_device.get_Ii1_at(t_idx, scn_idx=self.gui.database_tab.get_time_series_scn_idx()))
                    qb = -float(load_device.get_Ii2_at(t_idx, scn_idx=self.gui.database_tab.get_time_series_scn_idx()))
                    qc = -float(load_device.get_Ii3_at(t_idx, scn_idx=self.gui.database_tab.get_time_series_scn_idx()))
                    total_p = pa + pb + pc
                    total_q = qa + qb + qc
                else:
                    pass

                if total_p == 0.0 and total_q == 0.0:
                    pass
                else:
                    self._apply_three_phase_injection_result(graphic_object=graphic_object,
                                                             device_name=load_device.name,
                                                             tooltip_title="Load 3ph equivalent injection",
                                                             qa=qa,
                                                             qb=qb,
                                                             qc=qc,
                                                             include_total_p=True,
                                                             pa=pa,
                                                             pb=pb,
                                                             pc=pc)

    def _colour_external_grid_results_3ph(self, t_idx: int | None) -> None:
        """
        Colour three-phase external-grid results.

        :param t_idx: Optional time index for profile-backed injections.
        :return: ``None``.
        """
        external_grid_devices: list[ExternalGrid] = self.circuit.get_external_grids()
        external_grid: ExternalGrid

        for external_grid in external_grid_devices:
            graphic_object = self._query_injection_graphic(external_grid)

            if graphic_object is None:
                pass
            else:
                pa: float = -float(external_grid.get_Pa_at(t_idx, scn_idx=self.gui.database_tab.get_time_series_scn_idx()))
                pb: float = -float(external_grid.get_Pb_at(t_idx, scn_idx=self.gui.database_tab.get_time_series_scn_idx()))
                pc: float = -float(external_grid.get_Pc_at(t_idx, scn_idx=self.gui.database_tab.get_time_series_scn_idx()))
                qa: float = -float(external_grid.get_Qa_at(t_idx, scn_idx=self.gui.database_tab.get_time_series_scn_idx()))
                qb: float = -float(external_grid.get_Qb_at(t_idx, scn_idx=self.gui.database_tab.get_time_series_scn_idx()))
                qc: float = -float(external_grid.get_Qc_at(t_idx, scn_idx=self.gui.database_tab.get_time_series_scn_idx()))
                total_p: float = pa + pb + pc
                total_q: float = qa + qb + qc

                if total_p == 0.0 and total_q == 0.0:
                    pass
                else:
                    self._apply_three_phase_injection_result(graphic_object=graphic_object,
                                                             device_name=external_grid.name,
                                                             tooltip_title="External grid 3ph equivalent injection",
                                                             qa=qa,
                                                             qb=qb,
                                                             qc=qc,
                                                             include_total_p=True,
                                                             pa=pa,
                                                             pb=pb,
                                                             pc=pc)

    def _colour_current_injection_results_3ph(self, t_idx: int | None) -> None:
        """
        Colour three-phase current-injection results.

        :param t_idx: Optional time index for profile-backed injections.
        :return: ``None``.
        """
        current_injection_devices: list[CurrentInjection] = self.circuit.get_current_injections()
        current_injection: CurrentInjection

        for current_injection in current_injection_devices:
            graphic_object = self._query_injection_graphic(current_injection)

            if graphic_object is None:
                pass
            else:
                pa: float = -float(current_injection.get_Ir1_at(t_idx, scn_idx=self.gui.database_tab.get_time_series_scn_idx()))
                pb: float = -float(current_injection.get_Ir2_at(t_idx, scn_idx=self.gui.database_tab.get_time_series_scn_idx()))
                pc: float = -float(current_injection.get_Ir3_at(t_idx, scn_idx=self.gui.database_tab.get_time_series_scn_idx()))
                qa: float = -float(current_injection.get_Ii1_at(t_idx, scn_idx=self.gui.database_tab.get_time_series_scn_idx()))
                qb: float = -float(current_injection.get_Ii2_at(t_idx, scn_idx=self.gui.database_tab.get_time_series_scn_idx()))
                qc: float = -float(current_injection.get_Ii3_at(t_idx, scn_idx=self.gui.database_tab.get_time_series_scn_idx()))
                total_p: float = pa + pb + pc
                total_q: float = qa + qb + qc

                if total_p == 0.0 and total_q == 0.0:
                    pass
                else:
                    self._apply_three_phase_injection_result(graphic_object=graphic_object,
                                                             device_name=current_injection.name,
                                                             tooltip_title="Current injection 3ph equivalent power",
                                                             qa=qa,
                                                             qb=qb,
                                                             qc=qc,
                                                             include_total_p=True,
                                                             pa=pa,
                                                             pb=pb,
                                                             pc=pc)

    def _colour_injection_results(self,
                                  gen_p: Vec | None,
                                  gen_q: Vec | None,
                                  gen_names: np.ndarray | list[str] | None,
                                  battery_p: Vec | None,
                                  battery_q: Vec | None,
                                  battery_names: np.ndarray | list[str] | None,
                                  shunt_q: Vec | None,
                                  shunt_names: np.ndarray | list[str] | None,
                                  t_idx: int | None) -> None:
        """
        Apply snapshot injection result overlays using the existing coloring flow.

        :param gen_p: Generator active powers.
        :param gen_q: Generator reactive powers.
        :param gen_names: Generator result names.
        :param battery_p: Battery active powers.
        :param battery_q: Battery reactive powers.
        :param battery_names: Battery result names.
        :param shunt_q: Shunt-like reactive powers.
        :param shunt_names: Shunt-like result names.
        :param t_idx: Optional time index for profile-backed injections.
        :return: ``None``.
        """
        self._clear_all_injection_results()

        generator_lookup: dict[str, int] = self._build_injection_name_lookup(names=gen_names)
        battery_lookup: dict[str, int] = self._build_injection_name_lookup(names=battery_names)
        shunt_lookup: dict[str, int] = self._build_injection_name_lookup(names=shunt_names)
        has_explicit_results: bool = _has_single_phase_explicit_injection_results(
            gen_p=gen_p,
            gen_q=gen_q,
            battery_p=battery_p,
            battery_q=battery_q,
            shunt_q=shunt_q,
        )

        self._colour_generator_results(gen_p=gen_p,
                                       gen_q=gen_q,
                                       generator_lookup=generator_lookup)
        self._colour_battery_results(battery_p=battery_p,
                                     battery_q=battery_q,
                                     battery_lookup=battery_lookup)
        self._colour_shunt_like_results(shunt_q=shunt_q,
                                        shunt_lookup=shunt_lookup)

        # Only studies that export some explicit per-device injection channels
        # should fall back to the profile-backed injections that still lack
        # study-native result vectors.
        if has_explicit_results:
            self._colour_static_generator_results(t_idx=t_idx)
            self._colour_load_results(t_idx=t_idx)
            self._colour_external_grid_results(t_idx=t_idx)
            self._colour_current_injection_results(t_idx=t_idx)
        else:
            pass

    def _colour_injection_results_3ph(self,
                                      gen_q_a: Vec | None,
                                      gen_q_b: Vec | None,
                                      gen_q_c: Vec | None,
                                      gen_names: np.ndarray | list[str] | None,
                                      battery_q_a: Vec | None,
                                      battery_q_b: Vec | None,
                                      battery_q_c: Vec | None,
                                      battery_names: np.ndarray | list[str] | None,
                                      shunt_q_a: Vec | None,
                                      shunt_q_b: Vec | None,
                                      shunt_q_c: Vec | None,
                                      shunt_names: np.ndarray | list[str] | None,
                                      t_idx: int | None) -> None:
        """
        Apply three-phase injection result overlays.

        :param gen_q_a: Generator phase-a reactive powers.
        :param gen_q_b: Generator phase-b reactive powers.
        :param gen_q_c: Generator phase-c reactive powers.
        :param gen_names: Generator result names.
        :param battery_q_a: Battery phase-a reactive powers.
        :param battery_q_b: Battery phase-b reactive powers.
        :param battery_q_c: Battery phase-c reactive powers.
        :param battery_names: Battery result names.
        :param shunt_q_a: Shunt phase-a reactive powers.
        :param shunt_q_b: Shunt phase-b reactive powers.
        :param shunt_q_c: Shunt phase-c reactive powers.
        :param shunt_names: Shunt result names.
        :param t_idx: Optional time index for profile-backed injections.
        :return: ``None``.
        """
        self._clear_all_injection_results()

        generator_lookup: dict[str, int] = self._build_injection_name_lookup(names=gen_names)
        battery_lookup: dict[str, int] = self._build_injection_name_lookup(names=battery_names)
        shunt_lookup: dict[str, int] = self._build_injection_name_lookup(names=shunt_names)
        has_explicit_results: bool = _has_three_phase_explicit_injection_results(
            gen_q_a=gen_q_a,
            gen_q_b=gen_q_b,
            gen_q_c=gen_q_c,
            battery_q_a=battery_q_a,
            battery_q_b=battery_q_b,
            battery_q_c=battery_q_c,
            shunt_q_a=shunt_q_a,
            shunt_q_b=shunt_q_b,
            shunt_q_c=shunt_q_c,
        )

        self._colour_generator_results_3ph(gen_q_a=gen_q_a,
                                           gen_q_b=gen_q_b,
                                           gen_q_c=gen_q_c,
                                           generator_lookup=generator_lookup)
        self._colour_battery_results_3ph(battery_q_a=battery_q_a,
                                         battery_q_b=battery_q_b,
                                         battery_q_c=battery_q_c,
                                         battery_lookup=battery_lookup)
        self._colour_shunt_like_results_3ph(shunt_q_a=shunt_q_a,
                                            shunt_q_b=shunt_q_b,
                                            shunt_q_c=shunt_q_c,
                                            shunt_lookup=shunt_lookup)

        if has_explicit_results:
            self._colour_static_generator_results_3ph(t_idx=t_idx)
            self._colour_load_results_3ph(t_idx=t_idx)
            self._colour_external_grid_results_3ph(t_idx=t_idx)
            self._colour_current_injection_results_3ph(t_idx=t_idx)
        else:
            pass

    def colour_results(self,
                       Sbus: CxVec,
                       bus_active: IntVec,
                       Sf: CxVec,
                       St: CxVec,
                       voltages: CxVec,
                       loadings: CxVec,
                       types: IntVec = None,
                       losses: CxVec = None,
                       br_active: IntVec = None,
                       hvdc_Pf: Vec = None,
                       hvdc_Pt: Vec = None,
                       hvdc_losses: Vec = None,
                       hvdc_loading: Vec = None,
                       hvdc_active: IntVec = None,
                       loading_label: str = 'loading',
                       vsc_Pf: Vec = None,
                       vsc_Pt: Vec = None,
                       vsc_Qt: Vec = None,
                       vsc_losses: Vec = None,
                       vsc_loading: Vec = None,
                       vsc_active: IntVec = None,
                       ma: Vec = None,
                       tau: Vec = None,
                       gen_p: Vec = None,
                       gen_q: Vec = None,
                       gen_names: np.ndarray | list[str] | None = None,
                       battery_p: Vec = None,
                       battery_q: Vec = None,
                       battery_names: np.ndarray | list[str] | None = None,
                       shunt_q: Vec = None,
                       shunt_names: np.ndarray | list[str] | None = None,
                       fluid_node_p2x_flow: Vec = None,
                       fluid_node_current_level: Vec = None,
                       fluid_node_spillage: Vec = None,
                       fluid_node_flow_in: Vec = None,
                       fluid_node_flow_out: Vec = None,
                       fluid_path_flow: Vec = None,
                       fluid_injection_flow: Vec = None,
                       t_idx: int | None = None,
                       use_flow_based_width: bool = False,
                       min_branch_width: int = 5,
                       max_branch_width=5,
                       min_bus_width=20,
                       max_bus_width=20,
                       cmap: palettes.Colormaps = None,
                       is_three_phase: bool = False,
                       apply_bus_result_coloring: bool = True,
                       vsc_Pfn: Vec | None = None):
        """
        Color objects based on the results passed.
        """
        vmin = 0
        vmax = 1.2
        vrng = vmax - vmin
        vabs = np.abs(voltages)
        vang = np.angle(voltages, deg=True)
        vnorm = (vabs - vmin) / vrng
        voltage_cmap = viz.get_voltage_color_map()
        loading_cmap = viz.get_loading_color_map()
        bus_types = ['', 'PQ', 'PV', 'Slack', 'PQV', 'P']

        self._colour_bus_results(Sbus=Sbus,
                                 bus_active=bus_active,
                                 vabs=vabs,
                                 vang=vang,
                                 vnorm=vnorm,
                                 types=types,
                                 bus_types=bus_types,
                                 voltage_cmap=voltage_cmap,
                                 cmap=cmap,
                                 use_flow_based_width=use_flow_based_width,
                                 apply_result_coloring=apply_bus_result_coloring)

        self._colour_injection_results(gen_p=gen_p,
                                       gen_q=gen_q,
                                       gen_names=gen_names,
                                       battery_p=battery_p,
                                       battery_q=battery_q,
                                       battery_names=battery_names,
                                       shunt_q=shunt_q,
                                       shunt_names=shunt_names,
                                       t_idx=t_idx)

        max_flow = self._colour_branch_results(Sf=Sf,
                                               St=St,
                                               loadings=loadings,
                                               losses=losses,
                                               br_active=br_active,
                                               hvdc_Pf=hvdc_Pf,
                                               loading_label=loading_label,
                                               use_flow_based_width=use_flow_based_width,
                                               min_branch_width=min_branch_width,
                                               max_branch_width=max_branch_width,
                                               loading_cmap=loading_cmap,
                                               cmap=cmap,
                                               ma=ma,
                                               tau=tau,
                                               is_three_phase=is_three_phase)
        if max_flow is None:
            return

        self._colour_vsc_results(vsc_Pf=vsc_Pf,
                                 vsc_Pt=vsc_Pt,
                                 vsc_Qt=vsc_Qt,
                                 vsc_losses=vsc_losses,
                                 vsc_loading=vsc_loading,
                                 vsc_active=vsc_active,
                                 loading_label=loading_label,
                                 use_flow_based_width=use_flow_based_width,
                                 min_branch_width=min_branch_width,
                                 max_branch_width=max_branch_width,
                                 loading_cmap=loading_cmap,
                                 cmap=cmap,
                                 max_flow=max_flow,
                                 vsc_Pfn=vsc_Pfn)

        self._colour_hvdc_results(hvdc_Pf=hvdc_Pf,
                                  hvdc_Pt=hvdc_Pt,
                                  hvdc_losses=hvdc_losses,
                                  hvdc_loading=hvdc_loading,
                                  hvdc_active=hvdc_active,
                                  loading_label=loading_label,
                                  use_flow_based_width=use_flow_based_width,
                                  min_branch_width=min_branch_width,
                                  max_branch_width=max_branch_width,
                                  loading_cmap=loading_cmap,
                                  cmap=cmap,
                                  max_flow=max_flow)

        self._colour_fluid_path_results(fluid_path_flow=fluid_path_flow)
        self._colour_fluid_node_results(vabs=vabs,
                                        vang=vang,
                                        Sbus=Sbus,
                                        types=types,
                                        bus_types=bus_types,
                                        fluid_node_p2x_flow=fluid_node_p2x_flow,
                                        fluid_node_current_level=fluid_node_current_level,
                                        fluid_node_spillage=fluid_node_spillage,
                                        fluid_node_flow_in=fluid_node_flow_in,
                                        fluid_node_flow_out=fluid_node_flow_out)

    def _colour_bus_results_3ph(self,
                                VmA: Vec,
                                VmB: Vec,
                                VmC: Vec,
                                VaA: Vec,
                                VaB: Vec,
                                VaC: Vec,
                                bus_active: IntVec,
                                types: IntVec,
                                bus_types: list[str],
                                voltage_cmap: Callable,
                                cmap: palettes.Colormaps | None,
                                use_flow_based_width: bool) -> None:
        """

        :param VmA:
        :param VmB:
        :param VmC:
        :param VaA:
        :param VaB:
        :param VaC:
        :param bus_active:
        :param types:
        :param bus_types:
        :param voltage_cmap:
        :param cmap:
        :param use_flow_based_width:
        :return:
        """
        nbus = self.circuit.get_bus_number()
        if nbus != len(VmA):
            error_msg(self.tr("Bus results length differs from the number of Bus results. \n"
                              "Did you change the number of devices? If so, re-run the simulation."))
            return

        vmin = 0.0
        vmax = 1.2
        vrng = vmax - vmin

        for i, bus in enumerate(self.circuit.buses):
            graphic_object = self._query_bus_graphic(bus)
            if graphic_object is not None:
                if bus_active[i]:
                    graphic_object.set_values_3ph(i=i,
                                                  VmA=VmA[i], VmB=VmB[i], VmC=VmC[i],
                                                  VaA=VaA[i], VaB=VaB[i], VaC=VaC[i],
                                                  tpe=bus_types[int(types[i])])
                    vals_nz = [v for v in [VmA[i], VmB[i], VmC[i]] if v != 0.0]
                    if vals_nz:
                        worst_umax = max(vals_nz)
                        worst_umin = min(vals_nz)
                        worst_u = worst_umax if abs(worst_umax - 1.0) > abs(1.0 - worst_umin) else worst_umin
                    else:
                        worst_u = 0.0
                    graphic_object.set_tile_color(
                        self._get_voltage_result_color((worst_u - vmin) / vrng, cmap, voltage_cmap)
                    )
                    if use_flow_based_width:
                        graphic_object.change_size(w=graphic_object.w)
                else:
                    graphic_object.set_tile_color(QColor(115, 115, 115, 255))
                    graphic_object.clear_label()

    def _colour_vsc_results_3ph(self,
                                vsc_Pf: Vec | None,
                                vsc_PtA: Vec,
                                vsc_PtB: Vec,
                                vsc_PtC: Vec,
                                vsc_QtA: Vec,
                                vsc_QtB: Vec,
                                vsc_QtC: Vec,
                                vsc_losses: Vec,
                                vsc_loading: Vec,
                                vsc_active: IntVec,
                                loading_label: str,
                                use_flow_based_width: bool,
                                min_branch_width: int,
                                max_branch_width: int,
                                loading_cmap: Callable,
                                cmap: palettes.Colormaps | None,
                                max_flow: float) -> None:
        """

        :param vsc_Pf:
        :param vsc_PtA:
        :param vsc_PtB:
        :param vsc_PtC:
        :param vsc_QtA:
        :param vsc_QtB:
        :param vsc_QtC:
        :param vsc_losses:
        :param vsc_loading:
        :param vsc_active:
        :param loading_label:
        :param use_flow_based_width:
        :param min_branch_width:
        :param max_branch_width:
        :param loading_cmap:
        :param cmap:
        :param max_flow:
        :return:
        """
        if vsc_Pf is None:
            return

        if self.circuit.get_vsc_number() != len(vsc_Pf):
            error_msg(self.tr("VSC results length differs from the number of VSC results. \n"
                              "Did you change the number of devices? If so, re-run the simulation."))
            return

        vsc_sending_power_norm = np.abs(vsc_PtA + 1j * vsc_QtA) / (max_flow + 1e-20)
        for i, elm in enumerate(self.circuit.vsc_devices):
            graphic_object = self._query_vsc_graphic(elm)
            if graphic_object is not None:

                if vsc_active[i]:
                    width = int(np.floor(min_branch_width + vsc_sending_power_norm[i] *
                                         (max_branch_width - min_branch_width))) \
                        if use_flow_based_width else graphic_object.pen_width
                    style = Qt.PenStyle.SolidLine if elm.active else Qt.PenStyle.DashLine
                    color = self._get_branch_result_color(abs(vsc_loading[i]),
                                                          cmap,
                                                          loading_cmap,
                                                          elm.get_max_bus_nominal_voltage()) \
                        if elm.active else QColor(115, 115, 115, 255)
                    tooltip = str(i) + ': ' + elm.name
                    tooltip += '\n' + loading_label + ': ' + "{:10.4f}".format(abs(vsc_loading[i]) * 100) + ' [%]'
                    tooltip += '\nPower DC (from):\t' + "{:10.4f}".format(vsc_Pf[i]) + ' [MW]'
                    tooltip += '\nPower A (to):\t' + "{:10.4f}".format(vsc_PtA[i]) + ' [MW]'
                    tooltip += '\nPower B (to):\t' + "{:10.4f}".format(vsc_PtB[i]) + ' [MW]'
                    tooltip += '\nPower C (to):\t' + "{:10.4f}".format(vsc_PtC[i]) + ' [MW]'
                    tooltip += '\nPower A (to):\t' + "{:10.4f}".format(vsc_QtA[i]) + ' [Mvar]'
                    tooltip += '\nPower B (to):\t' + "{:10.4f}".format(vsc_QtB[i]) + ' [Mvar]'
                    tooltip += '\nPower C (to):\t' + "{:10.4f}".format(vsc_QtC[i]) + ' [Mvar]'
                    tooltip += '\nLosses: \t\t' + "{:10.4f}".format(vsc_losses[i]) + ' [MW]'
                    graphic_object.set_arrows_with_power(Sf=vsc_Pf[i] + 1j * 0.0,
                                                         St=vsc_PtA[i] + 1j * vsc_QtA[i])
                    graphic_object.setToolTipText(tooltip)
                    graphic_object.set_colour(color, width, style)
                else:
                    graphic_object.set_pen(QPen(QColor(115, 115, 115, 255),
                                                graphic_object.pen_width,
                                                Qt.PenStyle.DashLine))

    def _colour_hvdc_results_3ph(self,
                                 hvdc_PfA: Vec,
                                 hvdc_PtA: Vec,
                                 hvdc_losses: Vec,
                                 hvdc_loading: Vec,
                                 hvdc_active: IntVec,
                                 loading_label: str,
                                 use_flow_based_width: bool,
                                 min_branch_width: int,
                                 max_branch_width: int,
                                 loading_cmap: Callable,
                                 cmap: palettes.Colormaps | None,
                                 max_flow: float) -> None:
        """

        :param hvdc_PfA:
        :param hvdc_PtA:
        :param hvdc_losses:
        :param hvdc_loading:
        :param hvdc_active:
        :param loading_label:
        :param use_flow_based_width:
        :param min_branch_width:
        :param max_branch_width:
        :param loading_cmap:
        :param cmap:
        :param max_flow:
        :return:
        """
        if len(hvdc_PfA) == 0:
            return

        if self.circuit.get_hvdc_number() != len(hvdc_PfA):
            error_msg(self.tr("HVDC results length differs from the number of HVDC results. \n"
                              "Did you change the number of devices? If so, re-run the simulation."))
            return

        hvdc_sending_power_norm = np.abs(hvdc_PfA) / (max_flow + 1e-20)
        for i, elm in enumerate(self.circuit.hvdc_lines):
            graphic_object = self._query_hvdc_graphic(elm)
            if graphic_object is not None:

                if hvdc_active[i]:
                    width = int(np.floor(min_branch_width + hvdc_sending_power_norm[i] *
                                         (max_branch_width - min_branch_width))) \
                        if use_flow_based_width else graphic_object.pen_width
                    style = Qt.PenStyle.SolidLine if elm.active else Qt.PenStyle.DashLine
                    color = self._get_branch_result_color(abs(hvdc_loading[i]),
                                                          cmap,
                                                          loading_cmap,
                                                          elm.get_max_bus_nominal_voltage()) \
                        if elm.active else QColor(115, 115, 115, 255)
                    tooltip = str(i) + ': ' + elm.name
                    tooltip += '\n' + loading_label + ': ' + "{:10.4f}".format(abs(hvdc_loading[i]) * 100) + ' [%]'
                    tooltip += '\nPower (from):\t' + "{:10.4f}".format(hvdc_PfA[i]) + ' [MW]'
                    if hvdc_losses is not None:
                        tooltip += '\nPower (to):\t' + "{:10.4f}".format(hvdc_PtA[i]) + ' [MW]'
                        tooltip += '\nLosses: \t\t' + "{:10.4f}".format(hvdc_losses[i]) + ' [MW]'
                        graphic_object.set_arrows_with_hvdc_power(Pf=hvdc_PfA[i], Pt=hvdc_PtA[i])
                    else:
                        graphic_object.set_arrows_with_hvdc_power(Pf=hvdc_PfA[i], Pt=-hvdc_PfA[i])
                    graphic_object.setToolTipText(tooltip)
                    graphic_object.set_colour(color, width, style)
                else:
                    graphic_object.set_pen(QPen(QColor(115, 115, 115, 255),
                                                graphic_object.pen_width,
                                                Qt.PenStyle.DashLine))

    def colour_results_3ph(self,
                           SbusA: CxVec,
                           SbusB: CxVec,
                           SbusC: CxVec,
                           voltagesA: CxVec,
                           voltagesB: CxVec,
                           voltagesC: CxVec,
                           bus_active: IntVec,
                           types: IntVec,
                           SfA: CxVec,
                           SfB: CxVec,
                           SfC: CxVec,
                           StA: CxVec,
                           StB: CxVec,
                           StC: CxVec,
                           loadingsA: CxVec,
                           loadingsB: CxVec,
                           loadingsC: CxVec,
                           lossesA: CxVec,
                           lossesB: CxVec,
                           lossesC: CxVec,
                           br_active: IntVec,
                           hvdc_PfA: Vec,
                           hvdc_PfB: Vec,
                           hvdc_PfC: Vec,
                           hvdc_PtA: Vec,
                           hvdc_PtB: Vec,
                           hvdc_PtC: Vec,
                           hvdc_losses: Vec,
                           hvdc_loading: Vec,
                           hvdc_active: IntVec,
                           vsc_Pf: Vec,
                           vsc_PtA: Vec,
                           vsc_PtB: Vec,
                           vsc_PtC: Vec,
                           vsc_QtA: Vec,
                           vsc_QtB: Vec,
                           vsc_QtC: Vec,
                           vsc_losses: Vec,
                           vsc_loading: Vec,
                           vsc_active: IntVec,
                           loading_label: str = 'loading',
                           use_flow_based_width: bool = False,
                           min_branch_width: int = 5,
                           max_branch_width=5,
                           min_bus_width=20,
                           max_bus_width=20,
                           cmap: palettes.Colormaps = None,
                           ma: Vec | None = None,
                           tau: Vec | None = None,
                           t_idx: int | None = None,
                           gen_q_a: Vec | None = None,
                           gen_q_b: Vec | None = None,
                           gen_q_c: Vec | None = None,
                           gen_names: np.ndarray | list[str] | None = None,
                           battery_q_a: Vec | None = None,
                           battery_q_b: Vec | None = None,
                           battery_q_c: Vec | None = None,
                           battery_names: np.ndarray | list[str] | None = None,
                           shunt_q_a: Vec | None = None,
                           shunt_q_b: Vec | None = None,
                           shunt_q_c: Vec | None = None,
                           shunt_names: np.ndarray | list[str] | None = None):
        """
        Color objects based on the three-phase results passed.
        :param SbusA:
        :param SbusB:
        :param SbusC:
        :param voltagesA:
        :param voltagesB:
        :param voltagesC:
        :param bus_active:
        :param types:
        :param SfA:
        :param SfB:
        :param SfC:
        :param StA:
        :param StB:
        :param StC:
        :param loadingsA:
        :param loadingsB:
        :param loadingsC:
        :param lossesA:
        :param lossesB:
        :param lossesC:
        :param br_active:
        :param hvdc_PfA:
        :param hvdc_PfB:
        :param hvdc_PfC:
        :param hvdc_PtA:
        :param hvdc_PtB:
        :param hvdc_PtC:
        :param hvdc_losses:
        :param hvdc_loading:
        :param hvdc_active:
        :param vsc_Pf:
        :param vsc_PtA:
        :param vsc_PtB:
        :param vsc_PtC:
        :param vsc_QtA:
        :param vsc_QtB:
        :param vsc_QtC:
        :param vsc_losses:
        :param vsc_loading:
        :param vsc_active:
        :param loading_label:
        :param use_flow_based_width:
        :param min_branch_width:
        :param max_branch_width:
        :param min_bus_width:
        :param max_bus_width:
        :param cmap:
        :param ma:
        :param tau:
        :param t_idx:
        :param gen_q_a:
        :param gen_q_b:
        :param gen_q_c:
        :param gen_names:
        :param battery_q_a:
        :param battery_q_b:
        :param battery_q_c:
        :param battery_names:
        :param shunt_q_a:
        :param shunt_q_b:
        :param shunt_q_c:
        :param shunt_names:
        :return:
        """
        VmA = np.abs(voltagesA)
        VmB = np.abs(voltagesB)
        VmC = np.abs(voltagesC)
        VaA = np.angle(voltagesA, deg=True)
        VaB = np.angle(voltagesB, deg=True)
        VaC = np.angle(voltagesC, deg=True)
        voltage_cmap = viz.get_voltage_color_map()
        loading_cmap = viz.get_loading_color_map()
        bus_types = ['', 'PQ', 'PV', 'Slack', 'PQV', 'P']

        self._colour_bus_results_3ph(VmA=VmA,
                                     VmB=VmB,
                                     VmC=VmC,
                                     VaA=VaA,
                                     VaB=VaB,
                                     VaC=VaC,
                                     bus_active=bus_active,
                                     types=types,
                                     bus_types=bus_types,
                                     voltage_cmap=voltage_cmap,
                                     cmap=cmap,
                                     use_flow_based_width=use_flow_based_width)

        self._colour_injection_results_3ph(gen_q_a=gen_q_a,
                                           gen_q_b=gen_q_b,
                                           gen_q_c=gen_q_c,
                                           gen_names=gen_names,
                                           battery_q_a=battery_q_a,
                                           battery_q_b=battery_q_b,
                                           battery_q_c=battery_q_c,
                                           battery_names=battery_names,
                                           shunt_q_a=shunt_q_a,
                                           shunt_q_b=shunt_q_b,
                                           shunt_q_c=shunt_q_c,
                                           shunt_names=shunt_names,
                                           t_idx=t_idx)

        Sf = np.empty(0, dtype=complex)
        St = np.empty(0, dtype=complex)
        loadings = np.empty(0, dtype=complex)
        losses = np.empty(0, dtype=complex)
        if len(SfA) > 0:
            Sf = np.empty(3 * len(SfA), dtype=complex)
            St = np.empty(3 * len(StA), dtype=complex)
            loadings = np.empty(3 * len(loadingsA), dtype=complex)
            losses = np.empty(3 * len(lossesA), dtype=complex)
            Sf[0::3], Sf[1::3], Sf[2::3] = SfA, SfB, SfC
            St[0::3], St[1::3], St[2::3] = StA, StB, StC
            loadings[0::3], loadings[1::3], loadings[2::3] = loadingsA, loadingsB, loadingsC
            losses[0::3], losses[1::3], losses[2::3] = lossesA, lossesB, lossesC

        hvdc_pf = np.maximum(np.maximum(np.abs(hvdc_PfA), np.abs(hvdc_PfB)), np.abs(hvdc_PfC))
        max_flow = self._colour_branch_results(Sf=Sf,
                                               St=St,
                                               loadings=loadings,
                                               losses=losses,
                                               br_active=br_active,
                                               hvdc_Pf=hvdc_pf,
                                               loading_label=loading_label,
                                               use_flow_based_width=use_flow_based_width,
                                               min_branch_width=min_branch_width,
                                               max_branch_width=max_branch_width,
                                               loading_cmap=loading_cmap,
                                               cmap=cmap,
                                               ma=ma,
                                               tau=tau,
                                               is_three_phase=True)
        if max_flow is None:
            return

        self._colour_vsc_results_3ph(vsc_Pf=vsc_Pf,
                                     vsc_PtA=vsc_PtA,
                                     vsc_PtB=vsc_PtB,
                                     vsc_PtC=vsc_PtC,
                                     vsc_QtA=vsc_QtA,
                                     vsc_QtB=vsc_QtB,
                                     vsc_QtC=vsc_QtC,
                                     vsc_losses=vsc_losses,
                                     vsc_loading=vsc_loading,
                                     vsc_active=vsc_active,
                                     loading_label=loading_label,
                                     use_flow_based_width=use_flow_based_width,
                                     min_branch_width=min_branch_width,
                                     max_branch_width=max_branch_width,
                                     loading_cmap=loading_cmap,
                                     cmap=cmap,
                                     max_flow=max_flow)

        self._colour_hvdc_results_3ph(hvdc_PfA=hvdc_PfA,
                                      hvdc_PtA=hvdc_PtA,
                                      hvdc_losses=hvdc_losses,
                                      hvdc_loading=hvdc_loading,
                                      hvdc_active=hvdc_active,
                                      loading_label=loading_label,
                                      use_flow_based_width=use_flow_based_width,
                                      min_branch_width=min_branch_width,
                                      max_branch_width=max_branch_width,
                                      loading_cmap=loading_cmap,
                                      cmap=cmap,
                                      max_flow=max_flow)

    def colour_by_voltage(self, colour_buses: bool = True, colour_lines: bool = True) -> None:
        """Colour visible buses and electrical branches by ranked nominal voltage.

        Internal/hidden buses do not define levels. Winding connections therefore
        inherit the visible winding terminal voltage, not the artificial star bus.
        Branches between two visible voltage levels use the higher endpoint level.
        """
        items = [item for item in self.items() if item is not None]
        visible_buses = {}
        for item in items:
            if isinstance(item, BusGraphicItem) and item.isVisible():
                bus = item.api_object
                if bus is not None and bus.graphic_type != BusGraphicType.Internal:
                    voltage = float(bus.Vnom)
                    if np.isfinite(voltage) and voltage > 0:
                        visible_buses[bus.idtag] = voltage

        palette = ("#ff0000", "#0000ff", "#00ff00", "#ffff00")
        levels = sorted(set(visible_buses.values()), reverse=True)
        colours = {voltage: QColor(palette[min(index, 3)]) for index, voltage in enumerate(levels)}
        for item in items:
            device = item.api_object
            if device is not None and item.isVisible():
                if isinstance(item, BusGraphicItem) and colour_buses:
                    voltage = visible_buses.get(device.idtag)
                    if voltage is not None:
                        item.set_tile_color(colours[voltage])
                elif isinstance(item, LineGraphicTemplateItem) and colour_lines:
                    if isinstance(device, BranchParent):
                        endpoints = (device.bus_from, device.bus_to)
                    else:
                        endpoints = (None, None)
                    voltages = [visible_buses[bus.idtag] for bus in endpoints
                                if bus is not None and bus.idtag in visible_buses]
                    if voltages:
                        item.set_colour(colours[max(voltages)], w=item.width, style=item.style)
        if colour_lines:
            self._sync_multiwinding_transformer_result_colours()

    def recolour(self, use_api_color: bool):
        """

        :param use_api_color:
        :return:
        """

        self.diagram.use_api_colors = use_api_color
        self.sync_schematic_toggles()

        for graphical_obj in self.items():

            if graphical_obj.api_object is not None:

                if use_api_color:
                    if isinstance(graphical_obj, BusGraphicItem):
                        color = QColor(graphical_obj.api_object.color)
                        brush = QBrush(color)
                        graphical_obj.set_tile_color(brush)

                    elif isinstance(graphical_obj, (TransformerGraphicItem, LineGraphicItem)):
                        color = QColor(graphical_obj.api_object.color)
                        w = graphical_obj.pen_width

                        if graphical_obj.api_object.active:  # TODO: gather the property at the time step too
                            style = Qt.PenStyle.SolidLine
                        else:
                            style = Qt.PenStyle.DashLine

                        graphical_obj.set_colour(color, w=w, style=style)
                    else:
                        pass

                else:
                    graphical_obj.recolour_mode()

    def get_selected(self) -> List[GenericDiagramWidget | QGraphicsItem]:
        """
        Get selection
        :return: List of EditableDevice, QGraphicsItem
        """
        return [elm for elm in self.diagram_scene.selectedItems()]

    def _get_selection_api_objects(self) -> List[ALL_DEV_TYPES]:
        """
        Get a list of the API objects from the selection
        :return: List[EditableDevice]
        """
        return [e.api_object for e in self.get_selected() if isinstance(e, GenericDiagramWidget)]

    def create_schematic_from_selection(self) -> SchematicDiagram:
        """
        Get a SchematicDiagram of the current selection
        :return: SchematicDiagram
        """
        diagram = SchematicDiagram(name="Selection diagram")

        # first pass (only buses)
        bus_dict = dict()
        for item in self.get_selected():
            if isinstance(item, BusGraphicItem):
                # check that the bus is in the original diagram
                location = self.diagram.query_point(item.api_object)

                if location:
                    diagram.set_point(device=item.api_object, location=location.copy())
                    bus_dict[item.api_object.idtag] = item
                else:
                    raise Exception('Item was selected but was not registered!')

        # second pass (Branches, and include their not selected buses)
        for item in self.diagram_scene.selectedItems():
            if isinstance(item, BRANCH_GRAPHICS):

                location = self.diagram.query_point(item.api_object)

                if location:
                    diagram.set_point(device=item.api_object, location=location.copy())
                else:
                    # Fallback for partially registered graphics; preserve previous behavior.
                    rect = item.boundingRect()
                    diagram.set_point(device=item.api_object,
                                      location=GraphicLocation(x=rect.x(),
                                                               y=rect.y(),
                                                               h=rect.height(),
                                                               w=rect.width(),
                                                               r=item.rotation(),
                                                               api_object=item.api_object))

                # get the api buses from and to
                bus_from = item.api_object.bus_from
                bus_to = item.api_object.bus_to

                for bus in [bus_from, bus_to]:

                    # check that the bus is in the original diagram
                    location = self.diagram.query_point(bus)

                    if location and (bus.idtag not in bus_dict):
                        # if the bus was not added in the first
                        # pass and is in the original diagram, add it now
                        diagram.set_point(device=bus, location=location.copy())
                        graphic_object = self._query_bus_graphic(bus)
                        bus_dict[bus.idtag] = graphic_object

        # third pass: we must also add all those branches connecting the selected buses
        for lst in self.circuit.get_branch_lists(add_vsc=True, add_hvdc=True, add_switch=True):
            for api_object in lst:
                if ((api_object.bus_from is not None and api_object.bus_from.idtag in bus_dict)
                        or (api_object.bus_to is not None and api_object.bus_to.idtag in bus_dict)):
                    diagram.set_point(device=api_object,
                                      location=GraphicLocation(api_object=api_object))
                else:
                    pass
        diagram.ensure_virtual_nodes()
        return diagram

    def try_to_fix_buses_location(self, buses_selection: List[Tuple[int, Bus, BusGraphicItem]]):
        """
        Try to fix the location of the null-location buses
        :param buses_selection: list of tuples index, bus object, graphic_object
        :return: indices of the corrected buses
        """
        delta = 1e20
        locations_cache = dict()

        for _ in range(100):
            # while delta > 10:

            A = self.circuit.get_adjacent_matrix()

            for k, bus, graphic_object in buses_selection:

                idx = list(self.circuit.get_adjacent_buses(A, k))

                # delete the elements already in the selection
                for i in range(len(idx) - 1, 0, -1):
                    if k == idx[i]:
                        idx.pop(i)

                x_arr = list()
                y_arr = list()
                for i in idx:

                    # try to get the location from the cache
                    loc_i = locations_cache.get(self.circuit.get_bus_at(i), None)

                    if loc_i is None:
                        # search and store
                        loc_i = self.diagram.query_point(self.circuit.get_bus_at(i))
                        locations_cache[self.circuit.get_bus_at(i)] = loc_i

                    x_arr.append(loc_i.x)
                    y_arr.append(loc_i.y)

                x_m = float(np.mean(x_arr))
                y_m = float(np.mean(y_arr))

                delta_i = np.sqrt((graphic_object.x() - x_m) ** 2 + (graphic_object.y() - y_m) ** 2)

                if delta_i < delta:
                    delta = delta_i

                self.update_diagram_element(device=bus,
                                            x=x_m,
                                            y=y_m,
                                            w=graphic_object.w,
                                            h=graphic_object.h,
                                            r=0,
                                            draw_labels=graphic_object.draw_labels,
                                            graphic_object=graphic_object)
                graphic_object.set_position(x=x_m, y=y_m)

        return

    def get_boundaries(self):
        """
        Get the graphic representation boundaries
        :return: min_x, max_x, min_y, max_y
        """

        # shrink selection only
        min_x, max_x, min_y, max_y = self.diagram.get_boundaries()

        return min_x, max_x, min_y, max_y

    def plot_bus(self, i: int, api_object: Bus) -> None:
        """Open bus injection profiles and all available time-series results.

        :param i: Legacy result-column index retained for graphic callbacks.
        :param api_object: Bus represented by the selected schematic graphic.
        :return: None.
        """
        _ = i
        time_values: np.ndarray | None = self.circuit.get_time_array()
        dialog_title: str = self.tr("{device_name} profiles plot").format(device_name=api_object.name)
        plot_dialogue: PlotDialogue = PlotDialogue(title=dialog_title, parent=self.gui)
        plotted_units: list[str] = list()
        plotted_charts: list[GraphsWidget] = list()
        has_profiles: bool = False
        if time_values is not None and len(time_values) > 0:
            all_devices: Dict[Bus, Dict[DeviceType, List[INJECTION_DEVICE_TYPES]]]
            all_devices = self.circuit.get_injection_devices_grouped_by_bus()
            bus_devices: Dict[DeviceType, List[INJECTION_DEVICE_TYPES]] | None = all_devices.get(api_object, None)
            power_names: list[str] = list()
            power_values: list[np.ndarray] = list()
            if bus_devices is not None:
                device_group: list[object]
                for device_group in bus_devices.values():
                    device: object
                    for device in device_group:
                        profile_values: np.ndarray | None = None
                        if device.device_type == DeviceType.LoadDevice:
                            profile_values = -device.P_prof.toarray()
                        elif device.device_type == DeviceType.GeneratorDevice:
                            profile_values = device.P_prof.toarray()
                        elif device.device_type == DeviceType.ShuntDevice:
                            profile_values = -device.G_prof.toarray()
                        elif device.device_type == DeviceType.StaticGeneratorDevice:
                            profile_values = device.P_prof.toarray()
                        elif device.device_type == DeviceType.ExternalGridDevice:
                            profile_values = device.P_prof.toarray()
                        elif device.device_type == DeviceType.BatteryDevice:
                            profile_values = device.P_prof.toarray()
                        else:
                            pass
                        if profile_values is not None and len(profile_values) == len(time_values):
                            power_names.append(str(device.name))
                            power_values.append(np.asarray(profile_values, dtype=float))
                        else:
                            pass
            else:
                pass

            if len(power_names) > 0:
                plot_dialogue.register_time_series(
                    group=self.tr("Profile Inputs"),
                    unit="MW",
                    x_values=time_values,
                    series_names=power_names,
                    series_values=power_values,
                )
                if len(power_values) > 0:
                    has_profiles = True
                    plotted_units.append("MW")
                else:
                    pass
            else:
                pass
        else:
            pass

        has_results: bool = self._add_device_result_tabs(
            plot_dialogue=plot_dialogue,
            api_object=api_object,
            plotted_units=plotted_units,
            plotted_charts=plotted_charts,
        )
        if has_profiles or has_results:
            plot_dialogue.select_default_catalog_series()
            plot_dialogue.set_series_selector_visible(visible=True)
            self.gui.register_open_plot_dialog(plot_dialogue)
            plot_dialogue.show()
        else:
            plot_dialogue.reject()
            self.gui.show_error_toast(self.tr("There are no finite time-series values to plot."))

    def plot_fluid_node(self, i: int, api_object: FluidNode) -> None:
        """Open node profiles and all available time-series result curves.

        :param i: Legacy result-column index retained for graphic callbacks.
        :param api_object: Fluid node represented by the selected graphic.
        :return: None.
        """
        _ = i
        self.plot_device(api_object=api_object)

    def split_line_now(self, line_graphics: LineGraphicItem, position: float, extra_km: float):
        """

        :param line_graphics:
        :param position:
        :param extra_km:
        :return:
        """

        if 0.0 < position < 1.0:
            original_line = line_graphics.api_object
            mid_sub, mid_vl, mid_bus, br1, br2 = self.circuit.split_line(original_line=original_line,
                                                                         position=position,
                                                                         extra_km=extra_km)

            bus_f_graphics_data = self.diagram.query_point(original_line.bus_from)
            bus_t_graphics_data = self.diagram.query_point(original_line.bus_to)
            bus_f_graphic_obj = self._query_bus_graphic(original_line.bus_from)
            bus_t_graphic_obj = self._query_bus_graphic(original_line.bus_to)

            if bus_f_graphics_data is None:
                error_msg(self.tr("{bus_name} was not found in the diagram").format(bus_name=original_line.bus_from))
                return None
            if bus_t_graphics_data is None:
                error_msg(self.tr("{bus_name} was not found in the diagram").format(bus_name=original_line.bus_to))
                return None
            if bus_f_graphic_obj is None:
                error_msg(self.tr("{bus_name} was not found in the graphics manager").format(
                    bus_name=original_line.bus_from,
                ))
                return None
            if bus_t_graphic_obj is None:
                error_msg(self.tr("{bus_name} was not found in the graphics manager").format(
                    bus_name=original_line.bus_to,
                ))
                return None

            # C(x, y) = (x1 + t * (x2 - x1), y1 + t * (y2 - y1))
            middle_bus_x = int(bus_f_graphics_data.x + (bus_t_graphics_data.x - bus_f_graphics_data.x) * position)
            middle_bus_y = int(bus_f_graphics_data.y + (bus_t_graphics_data.y - bus_f_graphics_data.y) * position)

            # disable the original graphic
            line_graphics.set_enable(False)

            # add to the schematic the new 2 lines and the bus
            middle_bus_graphics = self.add_api_bus(bus=mid_bus,
                                                   injections_by_tpe=dict(),
                                                   x0=middle_bus_x,
                                                   y0=middle_bus_y)
            br1_graphics = self.add_api_line(branch=br1,
                                             from_port=bus_f_graphic_obj.get_terminal(),
                                             to_port=middle_bus_graphics.get_terminal())
            br2_graphics = self.add_api_line(branch=br2,
                                             from_port=middle_bus_graphics.get_terminal(),
                                             to_port=bus_t_graphic_obj.get_terminal())

            self.add_to_scene(middle_bus_graphics)
            self.add_to_scene(br1_graphics)
            self.add_to_scene(br2_graphics)

            # redraw
            bus_f_graphic_obj.arrange_children()
            bus_t_graphic_obj.arrange_children()
            middle_bus_graphics.arrange_children()
        else:
            error_msg(self.tr("Incorrect position"), self.tr('Line split'))

    def split_line(self, line_graphics: LineGraphicItem):
        """
        Split line
        :return:
        """
        dlg = InputNumberDialogue(min_value=1.0,
                                  max_value=99.0,
                                  is_int=False,
                                  title=self.tr("Split line"),
                                  text=self.tr("Enter the distance from the beginning of the \n"
                                               "line as a percentage of the total length"),
                                  suffix=self.tr(' %'),
                                  decimals=2,
                                  default_value=50.0)
        if exec_dialog_safely(dialog=dlg):

            if dlg.is_accepted:
                position = dlg.value / 100.0

                self.split_line_now(line_graphics=line_graphics,
                                    position=position,
                                    extra_km=0.0)

    def split_line_in_out(self, line_graphics: LineGraphicItem):
        """
        Split line and create extra substations so that an in/out is formed
        :param line_graphics: Original LineGraphicItem to split
        """
        title = "Split line with input/output"
        dlg = InputNumberDialogue(min_value=1.0,
                                  max_value=99.0,
                                  is_int=False,
                                  title=title,
                                  text=self.tr("Enter the distance from the beginning of the \n"
                                               "line as a percentage of the total length"),
                                  suffix=self.tr(' %'),
                                  decimals=2,
                                  default_value=50.0)
        if exec_dialog_safely(dialog=dlg):

            if dlg.is_accepted:

                position = dlg.value / 100.0

                if 0.0 < position < 1.0:

                    dlg2 = InputNumberDialogue(min_value=0.01,
                                               max_value=99999999.0,
                                               is_int=False,
                                               title=title,
                                               text=self.tr("Distance from the splitting point"),
                                               suffix=self.tr(' km'),
                                               decimals=2,
                                               default_value=1.0)

                    if exec_dialog_safely(dialog=dlg2):

                        if dlg2.is_accepted:

                            create_extra_nodes = yes_no_question(text=self.tr("Add extra buses?"), title=title)

                            if create_extra_nodes:

                                original_line = line_graphics.api_object

                                (mid_sub, mid_vl,
                                 B1, B2, B3,
                                 br1, br2, br3, br4) = self.circuit.split_line_int_out(original_line=original_line,
                                                                                       position=position,
                                                                                       km_io=dlg2.value)

                                bus_f_graphics_data = self.diagram.query_point(original_line.bus_from)
                                bus_t_graphics_data = self.diagram.query_point(original_line.bus_to)
                                bus_f_graphic_obj = self._query_bus_graphic(original_line.bus_from)
                                bus_t_graphic_obj = self._query_bus_graphic(original_line.bus_to)

                                if bus_f_graphics_data is None:
                                    error_msg(self.tr("{bus_name} was not found in the diagram").format(
                                        bus_name=original_line.bus_from,
                                    ))
                                    return None
                                if bus_t_graphics_data is None:
                                    error_msg(self.tr("{bus_name} was not found in the diagram").format(
                                        bus_name=original_line.bus_to,
                                    ))
                                    return None
                                if bus_f_graphic_obj is None:
                                    error_msg(self.tr("{bus_name} was not found in the graphics manager").format(
                                        bus_name=original_line.bus_from,
                                    ))
                                    return None
                                if bus_t_graphic_obj is None:
                                    error_msg(self.tr("{bus_name} was not found in the graphics manager").format(
                                        bus_name=original_line.bus_to,
                                    ))
                                    return None

                                # C(x, y) = (x1 + t * (x2 - x1), y1 + t * (y2 - y1))
                                mid_x = bus_f_graphics_data.x + (
                                        bus_t_graphics_data.x - bus_f_graphics_data.x) * position
                                mid_y = bus_f_graphics_data.y + (
                                        bus_t_graphics_data.y - bus_f_graphics_data.y) * position

                                # deactivate the original line
                                line_graphics.set_enable(False)

                                # add to the schematic the new 2 lines and the bus
                                B1_graphics = self.add_api_bus(bus=B1,
                                                               injections_by_tpe=dict(),
                                                               x0=mid_x,
                                                               y0=mid_y)

                                B2_graphics = self.add_api_bus(bus=B2,
                                                               injections_by_tpe=dict(),
                                                               x0=mid_x,
                                                               y0=mid_y)

                                B3_graphics = self.add_api_bus(bus=B3,
                                                               injections_by_tpe=dict(),
                                                               x0=mid_x,
                                                               y0=mid_y)

                                br1_graphics = self.add_api_line(branch=br1,
                                                                 from_port=bus_f_graphic_obj.get_terminal(),
                                                                 to_port=B1_graphics.get_terminal())

                                br2_graphics = self.add_api_line(branch=br2,
                                                                 from_port=B2_graphics.get_terminal(),
                                                                 to_port=bus_t_graphic_obj.get_terminal())

                                br3_graphics = self.add_api_line(branch=br3,
                                                                 from_port=B1_graphics.get_terminal(),
                                                                 to_port=B3_graphics.get_terminal())

                                br4_graphics = self.add_api_line(branch=br4,
                                                                 from_port=B3_graphics.get_terminal(),
                                                                 to_port=B2_graphics.get_terminal())

                                self.add_to_scene(B1_graphics)
                                self.add_to_scene(B2_graphics)
                                self.add_to_scene(B3_graphics)
                                self.add_to_scene(br1_graphics)
                                self.add_to_scene(br2_graphics)
                                self.add_to_scene(br3_graphics)
                                self.add_to_scene(br4_graphics)

                                # redraw
                                bus_f_graphic_obj.arrange_children()
                                bus_t_graphic_obj.arrange_children()
                                B1_graphics.arrange_children()
                                B2_graphics.arrange_children()
                                B3_graphics.arrange_children()
                            else:
                                self.split_line_now(line_graphics=line_graphics,
                                                    position=position,
                                                    extra_km=dlg2.value)
                        else:
                            pass
                else:
                    error_msg(self.tr("Incorrect position"), self.tr('Line split'))

    def change_bus(self, line_graphics: LineGraphicTemplateItem):
        """
        change the from or to bus of the nbranch with another selected bus
        :param line_graphics
        """

        idx_bus_list = self.get_selected_buses()

        if len(idx_bus_list) == 2:

            # detect the bus and its combinations
            if idx_bus_list[0][1] == line_graphics.api_object.bus_from:
                idx, old_bus, old_bus_graphic_item = idx_bus_list[0]
                idx, new_bus, new_bus_graphic_item = idx_bus_list[1]

            elif idx_bus_list[1][1] == line_graphics.api_object.bus_from:
                idx, new_bus, new_bus_graphic_item = idx_bus_list[0]
                idx, old_bus, old_bus_graphic_item = idx_bus_list[1]

            elif idx_bus_list[0][1] == line_graphics.api_object.bus_to:
                idx, old_bus, old_bus_graphic_item = idx_bus_list[0]
                idx, new_bus, new_bus_graphic_item = idx_bus_list[1]

            elif idx_bus_list[1][1] == line_graphics.api_object.bus_to:
                idx, new_bus, new_bus_graphic_item = idx_bus_list[0]
                idx, old_bus, old_bus_graphic_item = idx_bus_list[1]

            else:
                error_msg(text=self.tr("The 'from' or 'to' bus to change has not been selected!"),
                          title=self.tr('Change bus'))
                return

            ok = yes_no_question(text=self.tr(
                "Are you sure that you want to relocate the bus from {old_bus_name} to {new_bus_name}?"
            ).format(old_bus_name=old_bus.name, new_bus_name=new_bus.name),
                                 title=self.tr('Change bus'))

            if ok:
                new_bus_graphic_item.get_terminal().reassign_terminal(
                    graphic_obj=line_graphics,
                    another_terminal=old_bus_graphic_item.get_terminal()
                )

                line_graphics.api_object.reassign_bus(
                    old_bus=old_bus,
                    new_bus=new_bus
                )

                new_bus_graphic_item.get_terminal().update()

        else:
            warning_msg(self.tr("you must select the origin and destination buses!"),
                        title=self.tr('Change bus'))

    def set_generator_control_bus(self, generator_graphics: GeneratorGraphicItem):
        """
        change the from or to bus of the nbranch with another selected bus
        :param generator_graphics
        """

        idx_bus_list = self.get_selected_buses()

        if len(idx_bus_list) == 1:

            # detect the bus and its combinations
            idx, sel_bus, sel_bus_graphic_item = idx_bus_list[0]

            generator_graphics.api_object.control_bus = sel_bus

        else:
            error_msg(text=self.tr("You need to select exactly one bus to be set as the generator regulation bus"),
                      title=self.tr("Set regulation bus"))

    def set_branch_control_bus(self, line_graphics: LineGraphicTemplateItem):
        """
        change the from or to bus of the nbranch with another selected bus
        :param line_graphics
        """

        idx_bus_list = self.get_selected_buses()

        if len(idx_bus_list) == 2:

            # detect the bus and its combinations
            if idx_bus_list[0][1] == line_graphics.api_object.bus_from:
                idx, old_bus, old_bus_graphic_item = idx_bus_list[0]

    def set_vsc_control_dev(self, graphic: VscGraphicItem, control_idx: int):
        """
        Set the VSC control1_dev or control1_dev with the selected bus
        :param graphic: VscGraphicItem
        :param control_idx: 1 or 2 to set control1_dev or control1_dev
        """

        idx_bus_list = self.get_selected_buses()

        if len(idx_bus_list) == 1:

            # detect the bus and its combinations
            idx, sel_bus, sel_bus_graphic_item = idx_bus_list[0]

            if control_idx == 1:
                graphic.api_object.control1_dev = sel_bus
            elif control_idx == 2:
                graphic.api_object.control2_dev = sel_bus
            else:
                print("control_idx must be either 1 or 2")
        else:
            error_msg(self.tr(
                "You need to select exactly one bus to be set as the VSC control device {control_index}"
            ).format(control_index=control_idx),
                      self.tr("Set VSC control device 1"))

    def get_picture_width(self) -> int:
        return self.editor_graphics_view.width()

    def get_picture_height(self) -> int:
        return self.editor_graphics_view.height()

    def copy(self) -> "SchematicWidget":
        """
        Deep copy of this widget
        :return: SchematicWidget
        """
        d_copy: SchematicDiagram = self.diagram.copy(
            obj_dict=self.circuit.get_all_elements_dict_by_type(add_locations=True)
        )
        d_copy.name = self.diagram.name + '_copy'

        return SchematicWidget(
            gui=self.gui,
            diagram=d_copy,
            default_bus_voltage=self.default_bus_voltage,
            time_index=self.get_time_index(),
        )

    def consolidate_coordinates(self):
        """
        Consolidate the graphic elements' x, y coordinates into the API DB values
        """
        self.expand_groups_for_geometry_change()
        for i, bus, bus_graphics in self.get_buses():
            bus.x = bus_graphics.x()
            bus.y = bus_graphics.y()

    def reset_coordinates(self):
        """
        Reset coordinates to the stored ones in the DataBase
        """
        self.expand_groups_for_geometry_change()
        for i, bus, bus_graphics in self.get_buses():
            bus_graphics.set_position(bus.x, bus.y)

    def add_buses(self, buses: List[Bus] | Set[Bus]):
        """
        Draw all elements associated to a group of buses
        :param buses: List or Set of Buses
        """

        (buses,
         lines, dc_lines, transformers2w,
         transformers3w, transformers_nw, windings, hvdc_lines,
         vsc_converters, upfc_devices,
         series_reactances, switches,
         fluid_nodes, fluid_paths,
         tcsc_devices, sssc_devices, ipfc_devices) = get_devices_to_expand(circuit=self.circuit, buses_set=buses, max_level=1)

        # Draw schematic subset
        diagram = generate_schematic_diagram(buses=list(buses),
                                             lines=lines,
                                             dc_lines=dc_lines,
                                             transformers2w=transformers2w,
                                             transformers3w=transformers3w,
                                             transformers_nw=transformers_nw,
                                             windings=windings,
                                             hvdc_lines=hvdc_lines,
                                             vsc_devices=vsc_converters,
                                             upfc_devices=upfc_devices,
                                             tcsc_devices=tcsc_devices,
                                             sssc_devices=sssc_devices,
                                             ipfc_devices=ipfc_devices,
                                             series_reactances=series_reactances,
                                             switches=switches,
                                             fluid_nodes=list(fluid_nodes),
                                             fluid_paths=fluid_paths)

        self.draw_additional_diagram(diagram=diagram)

    def add_buses_deep(self, buses: List[Bus] | Set[Bus]):
        """
        Draw all elements associated to a group of buses with deeper expansion.
        Used for voltage level conversions where internal buses and switches
        may be multiple hops away.
        :param buses: List or Set of Buses
        """

        # Extract voltage levels from the input buses to restrict expansion
        # This prevents expanding into the external network when drawing voltage level conversions
        voltage_levels = {b.voltage_level for b in buses if b.voltage_level is not None}

        (buses,
         lines, dc_lines, transformers2w,
         transformers3w, transformers_nw, windings, hvdc_lines,
         vsc_converters, upfc_devices,
         series_reactances, switches,
         fluid_nodes, fluid_paths,
         tcsc_devices, sssc_devices, ipfc_devices) = get_devices_to_expand(circuit=self.circuit,
                                                           buses_set=buses,
                                                           max_level=5,
                                                           restrict_to_voltage_levels=voltage_levels)

        # Draw schematic subset
        diagram = generate_schematic_diagram(buses=list(buses),
                                             lines=lines,
                                             dc_lines=dc_lines,
                                             transformers2w=transformers2w,
                                             transformers3w=transformers3w,
                                             transformers_nw=transformers_nw,
                                             windings=windings,
                                             hvdc_lines=hvdc_lines,
                                             vsc_devices=vsc_converters,
                                             upfc_devices=upfc_devices,
                                             tcsc_devices=tcsc_devices,
                                             sssc_devices=sssc_devices,
                                             ipfc_devices=ipfc_devices,
                                             series_reactances=series_reactances,
                                             switches=switches,
                                             fluid_nodes=list(fluid_nodes),
                                             fluid_paths=fluid_paths)

        self.draw_additional_diagram(diagram=diagram)

    def change_injection_bus(self, injection_graphics: INJECTION_GRAPHICS):
        """

        :param injection_graphics:
        :return:
        """

        idx_bus_list = self.get_selected_buses()

        if len(idx_bus_list) == 2:

            # detect the bus and its combinations
            if idx_bus_list[0][1] == injection_graphics.api_object.bus:
                idx, old_bus, old_bus_graphic_item = idx_bus_list[0]
                idx, new_bus, new_bus_graphic_item = idx_bus_list[1]
            elif idx_bus_list[1][1] == injection_graphics.api_object.bus:
                idx, new_bus, new_bus_graphic_item = idx_bus_list[0]
                idx, old_bus, old_bus_graphic_item = idx_bus_list[1]
            else:
                error_msg(self.tr("The bus to change has not been selected!"), self.tr('Change bus'))
                return

            ok = yes_no_question(
                text=self.tr(
                    "Are you sure that you want to relocate the bus from {old_bus_name} to {new_bus_name}?"
                ).format(old_bus_name=old_bus.name, new_bus_name=new_bus.name),
                title=self.tr('Change bus'))

            if ok:
                # set the API object new bus
                injection_graphics.api_object.bus = new_bus

                # add the graphics for the new bus
                new_bus_graphic_item.add_object(api_obj=injection_graphics.api_object)
                new_bus_graphic_item.update()

                self._remove_from_scene(injection_graphics.nexus)
                self._remove_from_scene(injection_graphics)

        else:
            warning_msg(self.tr("you have to select the origin and destination buses!"),
                        title=self.tr('Change bus'))

    def reconnect_bus_graphics(self,
                               bus_graphics: BusGraphicItem,
                               new_buses: List[Bus]):
        """
        Reconnect the graphic elements connected in bus_graphics
        to whatever new graphics associated to new_buses
        :param bus_graphics: Old graphics bus
        :param new_buses: list of new API buses
        """
        # connected branches
        branch_graphics = bus_graphics.get_associated_branch_graphics()

        # Note: graphical shunts have been added already
        # the order of the buses matches the order of the branches because the
        # transformation function already works like that
        for branch_graphic, new_bus in zip(branch_graphics, new_buses):
            new_bus_graphic = self._query_bus_graphic(new_bus)
            if new_bus_graphic is not None:
                new_bus_graphic.terminal.reassign_terminal(
                    graphic_obj=branch_graphic,
                    another_terminal=bus_graphics.terminal
                )

                branch_graphic.api_object.reassign_bus(
                    old_bus=bus_graphics.api_object,
                    new_bus=new_bus_graphic.api_object
                )

                new_bus_graphic.get_terminal().update()
            else:
                pass

    def move_behind_converter(self, injection_graphics: INJECTION_GRAPHICS):
        """
        This function moved an injection device from an AC bus to another
        newly created DC bus that is connected to a new converter
        :param injection_graphics:
        :return:
        """

        ok = yes_no_question(
            text=self.tr("Are you sure that you want to relocate {device_name} behind a converter?").format(
                device_name=injection_graphics.api_object.name,
            ),
            title=self.tr('Move behind converter')
        )

        if ok:
            old_bus_graphic = self._query_bus_graphic(injection_graphics.api_object.bus)

            new_bus, converter = self.circuit.move_behind_converter(api_object=injection_graphics.api_object)

            if old_bus_graphic is None:
                x0 = injection_graphics.api_object.bus.x
                y0 = injection_graphics.api_object.bus.y + 180
            else:
                x0 = old_bus_graphic.x()
                y0 = old_bus_graphic.y() + 180

            new_bus_graphic_item = self.add_api_bus(
                bus=new_bus,
                injections_by_tpe={
                    injection_graphics.api_object.device_type: [injection_graphics.api_object]
                },
                x0=x0,
                y0=y0
            )
            self.add_to_scene(new_bus_graphic_item)

            new_bus_graphic_item.set_position(x=x0, y=y0)

            self.add_api_vsc(elm=converter)

            # add the graphics for the new bus
            # new_bus_graphic_item.add_object(api_obj=injection_graphics.api_object)

            self._remove_from_scene(injection_graphics.nexus)
            self._remove_from_scene(injection_graphics)

            new_bus_graphic_item.update()
            injection_graphics.update_nexus(injection_graphics.pos())

    def transform_busbar_to_connectivity_grid(self, bus_graphics: BusGraphicItem, x_offset=80):
        """
        Transform the bus into a grid of buses to be able to compute the bus currents
        :param bus_graphics: BusGraphicItem
        :param x_offset: x offset of the new connectivity buses
        """

        # convert a bus into many small buses connected by impedances
        new_buses, new_lines = transform_bus_to_connectivity_grid(grid=self.circuit,
                                                                  busbar=bus_graphics.api_object)

        # add the new buses
        self.add_buses(buses=new_buses)

        # correct the new buses position
        for i, bus in enumerate(new_buses):
            new_bus_graphic = self._query_bus_graphic(bus)
            if new_bus_graphic is not None:
                new_bus_graphic.setPos(bus_graphics.x() + (i * x_offset), bus_graphics.y() + 20)

        # connected branches
        self.reconnect_bus_graphics(bus_graphics=bus_graphics, new_buses=new_buses)

        # Finally delete the old bus
        self.delete_element_utility_function(device=bus_graphics.api_object)

    def convert_busbar_to_voltage_level(self, bus_graphics: BusGraphicItem):
        """

        :param bus_graphics:
        :return:
        """
        vl_wizard = VoltageLevelConversionWizard(
            bus=bus_graphics.api_object,
            grid=self.circuit
        )
        vl_wizard.setModal(True)
        exec_dialog_safely(dialog=vl_wizard)

        if vl_wizard.closed_ok:
            (new_buses,
             conn_buses,
             associated_branches,
             associated_injections,
             reconnection_list) = substation_wizards.transform_bus_into_voltage_level(
                grid=self.circuit,
                bus=bus_graphics.api_object,
                vl_type=vl_wizard.get_vl_type(),
                add_disconnectors=vl_wizard.add_breakers_checkbox.isChecked(),
                bar_by_segments=vl_wizard.bar_by_segments_checkbox.isChecked(),
                skip_injections_reconnection=True,
                enable_transfer_bus=vl_wizard.enable_transfer_bus_checkbox.isChecked(),
                reducible_branches=vl_wizard.reducible_branches_checkbox.isChecked(),
                bay_assignments=vl_wizard.get_bay_assignments(),
                x0=bus_graphics.x(),
                y0=bus_graphics.y()
            )

            # add the newly created buses to the diagram (with all their stuff that's not there already)
            # Use all buses (including internal ones) to ensure all switches are drawn
            self.add_buses_deep(buses=new_buses)

            # Force redraw of all new bus graphics to ensure connections are visible
            for new_bus in new_buses:
                bus_graphic = self._query_bus_graphic(new_bus)
                if bus_graphic is not None:
                    bus_graphic.update()
                    terminal = bus_graphic.get_terminal()
                    if terminal is not None:
                        terminal.update()

            # reconnect graphics
            # self.reconnect_bus_graphics(bus_graphics=bus_graphics, new_buses=conn_buses)
            # Note: graphical shunts have been added already
            # the order of the buses matches the order of the branches because the
            # transformation function already works like that
            for element, old_bus, new_bus in reconnection_list:
                new_bus_graphic = self._query_bus_graphic(new_bus)
                branch_graphic = self._query_line_graphic(element)

                # Skip if graphics not found
                if new_bus_graphic is None:
                    print(f"Warning: No graphic found for bus {new_bus.name}")
                elif branch_graphic is None:
                    print(f"Warning: No graphic found for element {element.name}")
                else:
                    # At this point the API branch has been reassigned already
                    terminal = new_bus_graphic.get_terminal()
                    if terminal is not None:
                        terminal.reassign_terminal(
                            graphic_obj=branch_graphic,
                            another_terminal=bus_graphics.terminal
                        )
                        branch_graphic.api_object.reassign_bus(old_bus=old_bus,
                                                               new_bus=new_bus_graphic.api_object)
                        branch_graphic.update_ports()
                        branch_graphic.redraw()
                        terminal.update()
                    else:
                        pass

            # Finally delete the old bus
            self.delete_element_utility_function(device=bus_graphics.api_object)

            # Update scene to ensure visual refresh of newly added elements
            # Invalidate the entire scene to force redraw of all items
            self.diagram_scene.invalidate()
            self.diagram_scene.update()
            self.editor_graphics_view.viewport().update()

            # select the new buses
            for new_bus in new_buses:
                new_bus_graphic = self._query_bus_graphic(new_bus)
                if new_bus_graphic is not None:
                    new_bus_graphic.setSelected(True)

        else:
            self.gui.show_warning_toast("No conversion made...")


def _add_devices_to_schematic_diagram(diagram: SchematicDiagram,
                                      cls: str,
                                      dev_lst: List[ALL_DEV_TYPES],
                                      text_func: Callable[[str], None] | None,
                                      prog_func: Callable[[float], None] | None) -> None:
    """
    Append devices of one category into a schematic diagram.

    :param diagram: Target schematic diagram.
    :param cls: Device category label for progress reporting.
    :param dev_lst: Devices to add.
    :param text_func: Optional status text callback.
    :param prog_func: Optional progress percentage callback.
    :return: None.
    """
    if text_func is not None:
        text_func(f'Adding {cls} devices to the diagram')

    nn: int = len(dev_lst)
    for i, elm in enumerate(dev_lst):
        if prog_func is not None:
            prog_func((i + 1) / nn * 100.0)
        diagram.set_point(device=elm, location=GraphicLocation(api_object=elm))


def generate_schematic_diagram(buses: List[Bus],
                               lines: List[Line],
                               dc_lines: List[DcLine],
                               transformers2w: List[Transformer2W],
                               transformers3w: List[Transformer3W],
                               transformers_nw: List[TransformerNW],
                               windings: List[Winding],
                               hvdc_lines: List[HvdcLine],
                               vsc_devices: List[VSC],
                               upfc_devices: List[UPFC],
                               series_reactances: List[SeriesReactance],
                               switches: List[Switch],
                               fluid_nodes: List[FluidNode],
                               fluid_paths: List[FluidPath],
                               explode_factor=1.0,
                               prog_func: Union[Callable, None] = None,
                               text_func: Union[Callable, None] = None,
                               name='Bus branch diagram',
                               tcsc_devices: List[TCSC] | None = None,
                               sssc_devices: List[SSSC] | None = None,
                               ipfc_devices: List[IPFC] | None = None) -> SchematicDiagram:
    """
    Generate diagram with the elements
    :param buses: list of Bus objects
    :param lines: list of Line objects
    :param dc_lines: list of DcLine objects
    :param transformers2w: list of Transformer Objects
    :param transformers3w: list of Transformer3W Objects
    :param transformers_nw: list of TransformerNW Objects
    :param windings: list of Winding objects
    :param hvdc_lines: list of HvdcLine objects
    :param vsc_devices: list Vsc objects
    :param upfc_devices: List of UPFC devices
    :param series_reactances: List of SeriesReactance
    :param switches: List of Switch
    :param fluid_nodes: List of FluidNode
    :param fluid_paths: List of FluidPath
    :param explode_factor: factor of "explosion": Separation of the nodes factor
    :param prog_func: progress report function
    :param text_func: Text report function
    :param name: name of the diagram
    """

    diagram = SchematicDiagram(name=name)

    add_to_schematic_diagram(diagram=diagram,
                             buses=buses,
                             lines=lines,
                             dc_lines=dc_lines,
                             transformers2w=transformers2w,
                             transformers3w=transformers3w,
                             transformers_nw=transformers_nw,
                             windings=windings,
                             hvdc_lines=hvdc_lines,
                             vsc_devices=vsc_devices,
                             upfc_devices=upfc_devices,
                             series_reactances=series_reactances,
                             switches=switches,
                             fluid_nodes=fluid_nodes,
                             fluid_paths=fluid_paths,
                             explode_factor=explode_factor,
                             prog_func=prog_func,
                             text_func=text_func,
                             tcsc_devices=tcsc_devices,
                             sssc_devices=sssc_devices,
                             ipfc_devices=ipfc_devices)

    return diagram


def add_to_schematic_diagram(diagram: SchematicDiagram,
                             buses: List[Bus],
                             lines: List[Line],
                             dc_lines: List[DcLine],
                             transformers2w: List[Transformer2W],
                             transformers3w: List[Transformer3W],
                             transformers_nw: List[TransformerNW],
                             windings: List[Winding],
                             hvdc_lines: List[HvdcLine],
                             vsc_devices: List[VSC],
                             upfc_devices: List[UPFC],
                             series_reactances: List[SeriesReactance],
                             switches: List[Switch],
                             fluid_nodes: List[FluidNode],
                             fluid_paths: List[FluidPath],
                             explode_factor=1.0,
                             prog_func: Union[Callable, None] = None,
                             text_func: Union[Callable, None] = None,
                             tcsc_devices: List[TCSC] | None = None,
                             sssc_devices: List[SSSC] | None = None,
                             ipfc_devices: List[IPFC] | None = None) -> SchematicDiagram:
    """
    Add a elements to the diagram
    :param diagram: SchematicDiagram
    :param buses: list of Bus objects
    :param lines: list of Line objects
    :param dc_lines: list of DcLine objects
    :param transformers2w: list of Transformer Objects
    :param transformers3w: list of Transformer3W Objects
    :param transformers_nw: list of TransformerNW Objects
    :param windings: list of Winding objects
    :param hvdc_lines: list of HvdcLine objects
    :param vsc_devices: list Vsc objects
    :param upfc_devices: List of UPFC devices
    :param series_reactances: List of SeriesReactance
    :param switches: List of Switch
    :param fluid_nodes: List of FluidNode
    :param fluid_paths: List of FluidPath
    :param explode_factor: factor of "explosion": Separation of the nodes factor
    :param prog_func: progress report function
    :param text_func: Text report function
    """

    # first create the buses
    if text_func is not None:
        text_func('Creating schematic buses')

    nn = len(buses)
    for i, bus in enumerate(buses):

        if prog_func is not None:
            prog_func((i + 1) / nn * 100.0)

        if not bus.internal:  # 3w transformer buses are not represented

            # correct possible nonsense
            if np.isnan(bus.y):
                bus.y = 0.0
            if np.isnan(bus.x):
                bus.x = 0.0

            x = int(bus.x * explode_factor)
            y = int(bus.y * explode_factor)
            diagram.set_point(device=bus, location=GraphicLocation(x=x, y=y, h=bus.h, w=bus.w, api_object=bus))

    # --------------------------------------------------------------------------------------------------------------

    _add_devices_to_schematic_diagram(diagram=diagram, cls="fluid_nodes", dev_lst=fluid_nodes, text_func=text_func,
                                      prog_func=prog_func)
    _add_devices_to_schematic_diagram(diagram=diagram, cls="transformers3w", dev_lst=transformers3w,
                                      text_func=text_func, prog_func=prog_func)
    _add_devices_to_schematic_diagram(diagram=diagram, cls="transformers_nw", dev_lst=transformers_nw,
                                      text_func=text_func, prog_func=prog_func)

    _add_devices_to_schematic_diagram(diagram=diagram, cls="lines", dev_lst=lines, text_func=text_func,
                                      prog_func=prog_func)
    _add_devices_to_schematic_diagram(diagram=diagram, cls="dc_lines", dev_lst=dc_lines, text_func=text_func,
                                      prog_func=prog_func)
    _add_devices_to_schematic_diagram(diagram=diagram, cls="transformers2w", dev_lst=transformers2w,
                                      text_func=text_func, prog_func=prog_func)
    _add_devices_to_schematic_diagram(diagram=diagram, cls="series_reactances", dev_lst=series_reactances,
                                      text_func=text_func, prog_func=prog_func)
    _add_devices_to_schematic_diagram(diagram=diagram, cls="switches", dev_lst=switches, text_func=text_func,
                                      prog_func=prog_func)
    _add_devices_to_schematic_diagram(diagram=diagram, cls="windings", dev_lst=windings, text_func=text_func,
                                      prog_func=prog_func)
    _add_devices_to_schematic_diagram(diagram=diagram, cls="hvdc_lines", dev_lst=hvdc_lines, text_func=text_func,
                                      prog_func=prog_func)

    _add_devices_to_schematic_diagram(diagram=diagram, cls="vsc_devices", dev_lst=vsc_devices,
                                      text_func=text_func, prog_func=prog_func)

    # Handle VSC devices specially to preserve their coordinates
    # if text_func is not None:
    #     text_func('Adding VSC devices to the diagram')
    #
    # nn = len(vsc_devices)
    # for i, elm in enumerate(vsc_devices):
    #     if prog_func is not None:
    #         prog_func((i + 1) / nn * 100.0)
    #
    #     # Preserve VSC coordinates like buses do
    #     x = int(elm.x * explode_factor) if not np.isnan(elm.x) else 0
    #     y = int(elm.y * explode_factor) if not np.isnan(elm.y) else 0
    #     diagram.set_point(device=elm, location=GraphicLocation(x=x, y=y))

    _add_devices_to_schematic_diagram(diagram=diagram, cls="upfc_devices", dev_lst=upfc_devices,
                                      text_func=text_func, prog_func=prog_func)
    if tcsc_devices is not None:
        _add_devices_to_schematic_diagram(diagram=diagram, cls="tcsc_devices", dev_lst=tcsc_devices,
                                          text_func=text_func, prog_func=prog_func)
    else:
        pass
    if sssc_devices is not None:
        _add_devices_to_schematic_diagram(diagram=diagram, cls="sssc_devices", dev_lst=sssc_devices,
                                          text_func=text_func, prog_func=prog_func)
    else:
        pass
    if ipfc_devices is not None:
        _add_devices_to_schematic_diagram(diagram=diagram, cls="ipfc_devices", dev_lst=ipfc_devices,
                                          text_func=text_func, prog_func=prog_func)
    else:
        pass
    _add_devices_to_schematic_diagram(diagram=diagram, cls="fluid_paths", dev_lst=fluid_paths,
                                      text_func=text_func, prog_func=prog_func)

    # --------------------------------------------------------------------------------------------------------------

    return diagram


def generate_grid_diagram(circuit: MultiCircuit,
                          name: str = "",
                          prog_func: Union[Callable, None] = None,
                          text_func: Union[Callable, None] = None) -> SchematicDiagram:
    """
    Shortcut to generate diagram from a MultiCircuit object
    :param circuit: MultiCircuit
    :param name: name of the diagram
    :param prog_func: progress callback
    :param text_func: text callback
    :return: SchematicDiagram
    """
    return generate_schematic_diagram(buses=circuit.get_buses(),
                                      lines=circuit.get_lines(),
                                      dc_lines=circuit.get_dc_lines(),
                                      transformers2w=circuit.get_transformers2w(),
                                      transformers3w=circuit.get_transformers3w(),
                                      transformers_nw=circuit.get_transformers_nw(),
                                      windings=circuit.get_windings(),
                                      hvdc_lines=circuit.get_hvdc(),
                                      vsc_devices=list(chain(circuit.get_vsc(), circuit.get_lcc())),
                                      upfc_devices=circuit.get_upfc(),
                                      tcsc_devices=circuit.get_tcsc(),
                                      sssc_devices=circuit.get_sssc(),
                                      ipfc_devices=circuit.get_ipfc(),
                                      series_reactances=circuit.get_series_reactances(),
                                      switches=circuit.get_switches(),
                                      fluid_nodes=circuit.get_fluid_nodes(),
                                      fluid_paths=circuit.get_fluid_paths(),
                                      explode_factor=1.0,
                                      prog_func=prog_func,
                                      text_func=text_func,
                                      name=name)


def get_devices_to_expand(circuit: MultiCircuit,
                          buses_set: List[Bus],
                          max_level: int = 1,
                          restrict_to_voltage_levels: Set | None = None) -> Tuple[List[Bus],
List[Line],
List[DcLine],
List[Transformer2W],
List[Transformer3W],
List[TransformerNW],
List[Winding],
List[HvdcLine],
List[VSC],
List[UPFC],
List[SeriesReactance],
List[Switch],
List[FluidNode],
List[FluidPath],
List[TCSC],
List[SSSC],
List[IPFC]]:
    """
    get lists of devices to expand given a root bus
    :param circuit: MultiCircuit
    :param buses_set: List of Bus
    :param max_level: max expansion level
    :param restrict_to_voltage_levels: If provided, only expand to buses within these voltage levels.
                                       This prevents expansion into the external network when drawing
                                       voltage level conversions.
    :return:
    """

    branch_idx = list()
    bus_idx = list()

    bus_dict = circuit.get_bus_index_dict()

    # get all Branches
    all_branches = circuit.get_branches(add_vsc=True, add_hvdc=True, add_switch=True)
    branch_dict = {b: i for i, b in enumerate(all_branches)}

    # Build index of branches by bus for O(1) lookup instead of scanning all branches
    # This changes the algorithm complexity from O(n*m) to O(n+m) where n=buses, m=branches
    # Hence drawing voltage level conversions should be much faster, thus fixing REE complaints
    branches_by_bus = defaultdict(list)
    has_winding = False
    for br in all_branches:
        if br.bus_from is not None:
            branches_by_bus[br.bus_from].append(br)
        else:
            pass

        if br.bus_to is not None:
            branches_by_bus[br.bus_to].append(br)
        else:
            pass

        if isinstance(br, (VSC, LCC)) and br.is_3term() and br.bus_dc_n not in (br.bus_from, br.bus_to):
            # The third converter terminal is a real electrical neighbour too.
            branches_by_bus[br.bus_dc_n].append(br)
        else:
            pass

        if isinstance(br, Winding):
            has_winding = True
        else:
            pass

    # create a pool of buses
    bus_pool: List[Tuple[Bus, int]] = list()  # store the bus objects and their level from the root

    for b in buses_set:
        if b is not None:
            bus_pool.append((b, 0))
        else:
            pass

    # create maps of the multi-winding transformers that own the windings
    windings2tr3 = dict()
    windings2tr_nw = dict()

    for tr3 in circuit.transformers3w:
        windings2tr3[tr3.winding1] = tr3
        windings2tr3[tr3.winding2] = tr3
        windings2tr3[tr3.winding3] = tr3
        tr3.bus0.graphic_type = BusGraphicType.Internal  # make sure these don't show up

    for tr_nw in circuit.transformers_nw:
        tr_nw.bus0.graphic_type = BusGraphicType.Internal
        for winding in tr_nw.windings:
            windings2tr_nw[winding] = tr_nw

    buses_set = set()
    fluid_nodes = set()
    selected_branches = set()
    visited = set()
    # If there are windings, we need an extra level to represent whole 3-winding transformers
    max_level_offset = 1 if has_winding else 0

    while len(bus_pool) > 0:

        # search the next bus
        bus, level = bus_pool.pop()

        bus_index = bus_dict.get(bus, None)
        if bus_index is not None:
            bus_idx.append(bus_index)

            # add searched bus
            if bus.graphic_type == BusGraphicType.BusBar or bus.graphic_type == BusGraphicType.Connectivity:
                buses_set.add(bus)
            else:
                pass

            if level < (max_level + max_level_offset):

                # Use the built index for O(1) lookup of branches connected to this bus
                for br in branches_by_bus.get(bus, []):

                    # Always add the branch if connected to current bus
                    selected_branches.add(br)

                    # A three-terminal converter can lead to two other buses.
                    if isinstance(br, (VSC, LCC)) and br.is_3term():
                        other_buses: list[Bus | None] = [br.bus_from, br.bus_to, br.bus_dc_n]
                    elif br.bus_from == bus:
                        other_buses = [br.bus_to]
                    elif br.bus_to == bus:
                        other_buses = [br.bus_from]
                    else:
                        other_buses = list()

                    for other_bus in other_buses:
                        if other_bus is not None and other_bus is not bus and other_bus not in visited:
                            # Respect any voltage-level restriction for each converter terminal.
                            should_expand = True
                            if restrict_to_voltage_levels is not None:
                                other_vl = other_bus.voltage_level
                                should_expand = other_vl in restrict_to_voltage_levels
                            else:
                                pass

                            if should_expand:
                                bus_pool.append((other_bus, level + 1))
                                visited.add(other_bus)
                            else:
                                pass
                        else:
                            pass

            else:
                pass
        else:
            pass

    # sort Branches
    lines: List[Line] = list()
    dc_lines: List[DcLine] = list()
    transformers2w: List[Transformer2W] = list()
    transformers3w_set: Set[Transformer3W] = set()
    transformers_nw_set: Set[TransformerNW] = set()
    windings: List[Winding] = list()
    hvdc_lines: List[HvdcLine] = list()
    vsc_converters: List[VSC] = list()
    upfc_devices: List[UPFC] = list()
    tcsc_devices: List[TCSC] = list()
    sssc_devices: List[SSSC] = list()
    ipfc_devices: List[IPFC] = list()
    series_reactances: List[SeriesReactance] = list()
    switches: List[Switch] = list()
    fluid_paths: List[FluidPath] = list()

    for obj in selected_branches:

        branch_idx.append(branch_dict[obj])

        if obj.device_type == DeviceType.LineDevice:
            lines.append(obj)

        elif obj.device_type == DeviceType.DCLineDevice:
            dc_lines.append(obj)

        elif obj.device_type == DeviceType.Transformer2WDevice:
            transformers2w.append(obj)

        elif obj.device_type == DeviceType.WindingDevice:
            windings.append(obj)

            # For each winding, add its owning multi-winding transformer container.
            tr3 = windings2tr3.get(obj, None)
            if tr3 is not None:
                transformers3w_set.add(tr3)
            tr_nw = windings2tr_nw.get(obj, None)
            if tr_nw is not None:
                transformers_nw_set.add(tr_nw)

        elif obj.device_type == DeviceType.HVDCLineDevice:
            hvdc_lines.append(obj)

        elif obj.device_type in (DeviceType.VscDevice, DeviceType.LccDevice):
            vsc_converters.append(obj)

        elif obj.device_type == DeviceType.UpfcDevice:
            upfc_devices.append(obj)

        elif obj.device_type == DeviceType.TcscDevice:
            tcsc_devices.append(obj)

        elif obj.device_type == DeviceType.SsscDevice:
            sssc_devices.append(obj)

        elif obj.device_type == DeviceType.IpfcDevice:
            ipfc_devices.append(obj)

        elif obj.device_type == DeviceType.SeriesReactanceDevice:
            series_reactances.append(obj)

        elif obj.device_type == DeviceType.SwitchDevice:
            switches.append(obj)

        else:
            raise Exception(f'Unrecognized branch type {obj.device_type.value}')

    # we need to add the tr3 buses, if any of the buses is selected
    buses_tr3 = set()
    for tr3 in transformers3w_set:
        # print(tr3)
        if tr3.bus1 in buses_set:
            buses_tr3.add(tr3.bus2)
            buses_tr3.add(tr3.bus3)
        elif tr3.bus2 in buses_set:
            buses_tr3.add(tr3.bus1)
            buses_tr3.add(tr3.bus3)
        elif tr3.bus3 in buses_set:
            buses_tr3.add(tr3.bus1)
            buses_tr3.add(tr3.bus2)

    for b in buses_tr3:
        buses_set.add(b)

    buses_tr_nw = set()
    for tr_nw in transformers_nw_set:
        if any(bus in buses_set for bus in tr_nw.buses if bus is not None):
            for bus in tr_nw.buses:
                if bus is not None:
                    buses_tr_nw.add(bus)

    for b in buses_tr_nw:
        buses_set.add(b)

    return (list(buses_set), lines, dc_lines, transformers2w,
            list(transformers3w_set),
            list(transformers_nw_set),
            windings, hvdc_lines, vsc_converters, upfc_devices, series_reactances, switches,
            list(fluid_nodes), fluid_paths,
            tcsc_devices, sssc_devices, ipfc_devices)


def make_vicinity_diagram(circuit: MultiCircuit,
                          root_bus: Bus,
                          max_level: int = 1,
                          prog_func: Union[Callable, None] = None,
                          text_func: Union[Callable, None] = None,
                          name: str = "") -> SchematicDiagram:
    """
    Create a vicinity diagram
    :param circuit: MultiCircuit
    :param root_bus: Bus
    :param max_level: max expansion level
    :param prog_func: progress function pointer
    :param text_func: Text progress function
    :param name: name of the diagram
    :return:
    """

    (buses,
     lines, dc_lines, transformers2w,
     transformers3w, transformers_nw, windings, hvdc_lines,
     vsc_converters, upfc_devices,
     series_reactances, switches,
     fluid_nodes, fluid_paths,
     tcsc_devices, sssc_devices, ipfc_devices) = get_devices_to_expand(circuit=circuit, buses_set=[root_bus], max_level=max_level)

    # Draw schematic subset
    diagram = generate_schematic_diagram(
        buses=list(buses),
        lines=lines,
        dc_lines=dc_lines,
        transformers2w=transformers2w,
        transformers3w=transformers3w,
        transformers_nw=transformers_nw,
        windings=windings,
        hvdc_lines=hvdc_lines,
        vsc_devices=vsc_converters,
        upfc_devices=upfc_devices,
        tcsc_devices=tcsc_devices,
        sssc_devices=sssc_devices,
        ipfc_devices=ipfc_devices,
        series_reactances=series_reactances,
        switches=switches,
        fluid_nodes=list(fluid_nodes),
        fluid_paths=fluid_paths,
        explode_factor=1.0,
        prog_func=prog_func,
        text_func=text_func,
        name=root_bus.name + 'vicinity' if len(name) == 0 else name
    )

    diagram.add_boundary_branches(circuit=circuit)
    if should_auto_layout_before_first_draw(diagram=diagram):
        apply_initial_auto_layout_to_diagram(diagram=diagram, layout_name='power_system_layout')
    else:
        pass
    diagram.ensure_virtual_nodes()
    return diagram


def make_diagram_from_buses(circuit: MultiCircuit,
                            buses: List[Bus] | Set[Bus],
                            name='Diagram from selection',
                            prog_func: Union[Callable, None] = None,
                            text_func: Union[Callable, None] = None) -> SchematicDiagram:
    """
    Create a vicinity diagram
    :param circuit: MultiCircuit
    :param buses: List of Bus
    :param name: name of the diagram
    :param prog_func:
    :param text_func:
    :return:
    """

    (buses,
     lines, dc_lines, transformers2w,
     transformers3w, transformers_nw, windings, hvdc_lines,
     vsc_converters, upfc_devices,
     series_reactances, switches,
     fluid_nodes, fluid_paths,
     tcsc_devices, sssc_devices, ipfc_devices) = get_devices_to_expand(circuit=circuit, buses_set=buses, max_level=1)

    # Draw schematic subset
    diagram = generate_schematic_diagram(buses=list(buses),
                                         lines=lines,
                                         dc_lines=dc_lines,
                                         transformers2w=transformers2w,
                                         transformers3w=transformers3w,
                                         transformers_nw=transformers_nw,
                                         windings=windings,
                                         hvdc_lines=hvdc_lines,
                                         vsc_devices=vsc_converters,
                                         upfc_devices=upfc_devices,
                                         tcsc_devices=tcsc_devices,
                                         sssc_devices=sssc_devices,
                                         ipfc_devices=ipfc_devices,
                                         series_reactances=series_reactances,
                                         switches=switches,
                                         fluid_nodes=list(fluid_nodes),
                                         fluid_paths=fluid_paths,
                                         explode_factor=1.0,
                                         prog_func=prog_func,
                                         text_func=text_func,
                                         name=name)

    diagram.add_boundary_branches(circuit=circuit)
    if should_auto_layout_before_first_draw(diagram=diagram):
        apply_initial_auto_layout_to_diagram(diagram=diagram, layout_name='power_system_layout')
    else:
        pass
    diagram.ensure_virtual_nodes()
    return diagram

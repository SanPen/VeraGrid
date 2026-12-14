# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from types import SimpleNamespace
import numpy as np
from PySide6 import QtWidgets
from PySide6.QtGui import QColor

import VeraGridEngine.api as gce
from VeraGrid.Gui.Diagrams.SchematicWidget.schematic_widget import SchematicWidget
from VeraGrid.Gui.Diagrams.generic_graphics import ACTIVE
from VeraGridEngine.Devices.Aggregation.area import Area
from VeraGridEngine.Devices.Branches.line import Line
from VeraGridEngine.Devices.Diagrams.diagram_group import DiagramGroup
from VeraGridEngine.Devices.Diagrams.graphic_location import GraphicLocation
from VeraGridEngine.Devices.Diagrams.grouped_schematic_graph import create_schematic_groups
from VeraGridEngine.Devices.Diagrams.schematic_diagram import SchematicDiagram
from VeraGridEngine.Devices.Injections.generator import Generator
from VeraGridEngine.Devices.Injections.load import Load
from VeraGridEngine.Devices.Substation.bus import Bus
from VeraGridEngine.Devices.multi_circuit import MultiCircuit
from VeraGridEngine.enumerations import DeviceType


def test_grouped_overview_colours_groups_and_boundary_lines(qt_app: QtWidgets.QApplication) -> None:
    """
    Verify simulation results color collapsed group circles and grouped-overview boundary lines.

    :param qt_app: Qt application fixture.
    :return: None.
    """
    grid: MultiCircuit = MultiCircuit()
    area: Area = Area(name="Region A")
    grid.add_area(area)

    b1: Bus = Bus(name="B1", Vnom=110.0, is_slack=True)
    b2: Bus = Bus(name="B2", Vnom=110.0, area=area)
    b3: Bus = Bus(name="B3", Vnom=110.0, area=area)
    grid.add_bus(b1)
    grid.add_bus(b2)
    grid.add_bus(b3)

    grid.add_generator(b1, Generator(name="G1", P=50.0, vset=1.0))
    grid.add_load(b3, Load(name="L3", P=40.0, Q=10.0))
    l12: Line = Line(bus_from=b1, bus_to=b2, name="L12", r=0.01, x=0.05, rate=50.0)
    l23: Line = Line(bus_from=b2, bus_to=b3, name="L23", r=0.01, x=0.05, rate=50.0)
    grid.add_line(l12)
    grid.add_line(l23)

    diagram: SchematicDiagram = SchematicDiagram(name="Grouped")
    diagram.grouped_overview = True
    diagram.set_point(b1, GraphicLocation(x=0.0, y=0.0, w=100.0, h=20.0, api_object=b1))
    diagram.set_point(b2, GraphicLocation(x=200.0, y=0.0, w=100.0, h=20.0, api_object=b2))
    diagram.set_point(b3, GraphicLocation(x=350.0, y=0.0, w=100.0, h=20.0, api_object=b3))
    diagram.set_point(l12, GraphicLocation(api_object=l12))
    diagram.set_point(l23, GraphicLocation(api_object=l23))

    groups: list[DiagramGroup] = create_schematic_groups(diagram, DeviceType.AreaDevice)
    assert len(groups) == 1
    groups[0].collapsed = True
    grid.diagrams.append(diagram)

    widget: SchematicWidget = SchematicWidget(
        gui=SimpleNamespace(circuit=grid, get_time_series_scn_idx=lambda: 0),
        diagram=diagram,
        default_bus_voltage=110.0,
    )
    try:
        pf_res = gce.power_flow(grid)
        assert pf_res.converged

        group_graphic = widget._group_graphics[groups[0].idtag]
        assert group_graphic.isVisible()
        assert l12.idtag in widget._overview_connection_branches

        overview_line = widget._overview_connection_branches[l12.idtag][0]
        initial_line_color: QColor = overview_line.pen().color()

        widget.colour_results(
            Sbus=pf_res.Sbus,
            bus_active=np.ones(len(grid.buses), dtype=int),
            Sf=pf_res.Sf,
            St=pf_res.St,
            voltages=pf_res.voltage,
            loadings=pf_res.loading,
            types=pf_res.bus_types,
            losses=pf_res.losses,
            br_active=np.ones(2, dtype=int),
        )

        # Group circle should reflect the voltage result color and tooltip
        assert group_graphic.brush().color() != QColor(ACTIVE["background"])
        assert "Vm:" in group_graphic.toolTip()

        # Overview boundary line for L12 should reflect branch loading color and tooltip
        assert overview_line.pen().color() != initial_line_color
        assert "loading:" in overview_line.toolTip()

        # Theme recolour resets overview line pen back to default
        widget.recolour_mode()
        assert overview_line.pen().color() == QColor(ACTIVE["color"])
    finally:
        widget.close()
        widget.deleteLater()
        qt_app.processEvents()

# SPDX-License-Identifier: MPL-2.0
"""Check the import dialogue's add-to-grid action."""

from PySide6 import QtWidgets

from VeraGrid.Gui.GridMerge.grid_merge import GridMergeDialogue
from VeraGridEngine.Devices.Branches.line import Line
from VeraGridEngine.Devices.Substation.bus import Bus
from VeraGridEngine.Devices.multi_circuit import MultiCircuit


def test_add_imported_grid_keeps_existing_devices(qt_app: QtWidgets.QApplication) -> None:
    """Add the imported circuit instead of adding the current circuit to itself.

    :param qt_app: Qt application for the dialogue.
    :return: None.
    """
    base: MultiCircuit = MultiCircuit()
    base.add_bus(Bus(name="Existing"))
    incoming: MultiCircuit = MultiCircuit()
    bus_from: Bus = Bus(name="Imported 1")
    bus_to: Bus = Bus(name="Imported 2")
    incoming.add_bus(bus_from)
    incoming.add_bus(bus_to)
    incoming.add_line(Line(bus_from=bus_from, bus_to=bus_to, name="Imported line"))

    dialog: GridMergeDialogue = GridMergeDialogue(grid=base, diff=incoming)
    dialog.ui.addButton.click()

    assert {bus.name for bus in base.buses} == {"Existing", "Imported 1", "Imported 2"}
    assert len(base.lines) == 1
    assert base.lines[0].bus_from in base.buses
    assert base.lines[0].bus_to in base.buses
    assert base.lines[0].bus_from.name == "Imported 1"
    assert base.lines[0].bus_to.name == "Imported 2"
    assert dialog.added_grid

# SPDX-License-Identifier: MPL-2.0
"""Check that importing coordinates preserves unmatched buses."""

from pathlib import Path

from openpyxl import Workbook
from PySide6 import QtCore, QtWidgets

from VeraGrid.Gui.FileDialogues.CoordinatesInput.coordinates_dialogue import CoordinatesInputGUI
from VeraGrid.Gui.FileDialogues.ProfilesInput.excel_dialog import ExcelDialog
from VeraGridEngine.Devices.Substation.bus import Bus
from VeraGridEngine.Devices.Substation.substation import Substation
from VeraGridEngine.Devices.multi_circuit import MultiCircuit


class SheetSelection(QtCore.QObject):
    """Select the first sheet in the real Excel picker."""

    def __init__(self, app: QtWidgets.QApplication) -> None:
        """Store the application that owns the modal picker.

        :param app: Qt application.
        :return: None.
        """
        QtCore.QObject.__init__(self)
        self.app: QtWidgets.QApplication = app

    @QtCore.Slot()
    def select(self) -> None:
        """Accept the first worksheet.

        :return: None.
        """
        dialog: QtWidgets.QWidget | None = self.app.activeModalWidget()
        if isinstance(dialog, ExcelDialog):
            dialog.ui.sheets_list.setCurrentRow(0)
            dialog.accepted_action()
        else:
            pass


def test_partial_coordinate_import_preserves_other_buses(qt_app: QtWidgets.QApplication, tmp_path: Path) -> None:
    """Apply the imported Y coordinate without changing an unmatched bus.

    :param qt_app: Qt application.
    :param tmp_path: Temporary directory for the input file.
    :return: None.
    """
    grid: MultiCircuit = MultiCircuit()
    matched: Bus = Bus(name='Matched')
    unmatched: Bus = Bus(name='Unmatched')
    matched.y = 5.0
    unmatched.y = 7.0
    grid.add_bus(matched)
    grid.add_bus(unmatched)
    source: Path = tmp_path / 'coordinates.csv'
    source.write_text('name,y\nMatched,12\n', encoding='utf-8')
    dialogue: CoordinatesInputGUI = CoordinatesInputGUI(grid=grid)
    dialogue.open_file_now(str(source))
    dialogue.do_it()
    assert dialogue.was_accepted
    assert matched.y == -12.0
    assert unmatched.y == 7.0


def test_unreadable_coordinates_clears_previous_selection(qt_app: QtWidgets.QApplication, tmp_path: Path) -> None:
    """Keep old coordinates intact after the user selects an unreadable file.

    :param qt_app: Qt application.
    :param tmp_path: Temporary directory for the input file.
    :return: None.
    """
    grid: MultiCircuit = MultiCircuit()
    bus: Bus = Bus(name='Bus')
    bus.y = 7.0
    grid.add_bus(bus)
    source: Path = tmp_path / 'coordinates.csv'
    source.write_text('name,y\nBus,12\n', encoding='utf-8')
    dialogue: CoordinatesInputGUI = CoordinatesInputGUI(grid=grid)
    dialogue.open_file_now(str(source))
    dialogue.open_file_now(str(tmp_path / 'missing.csv'))
    dialogue.do_it()
    assert dialogue.original_data_frame is None
    assert not dialogue.was_accepted
    assert bus.y == 7.0


def test_excel_coordinate_import_and_invalid_workbook(qt_app: QtWidgets.QApplication, tmp_path: Path) -> None:
    """Read an Excel sheet and reject an invalid workbook without changing the circuit.

    :param qt_app: Qt application.
    :param tmp_path: Temporary directory for the workbooks.
    :return: None.
    """
    grid: MultiCircuit = MultiCircuit()
    bus: Bus = Bus(name='Bus')
    bus.y = 7.0
    grid.add_bus(bus)
    source: Path = tmp_path / 'coordinates.xlsx'
    workbook: Workbook = Workbook()
    workbook.active.append(['name', 'y'])
    workbook.active.append(['Bus', 12])
    workbook.save(source)
    dialogue: CoordinatesInputGUI = CoordinatesInputGUI(grid=grid)
    selection: SheetSelection = SheetSelection(qt_app)
    QtCore.QTimer.singleShot(100, selection.select)
    dialogue.open_file_now(str(source))
    dialogue.do_it()
    assert dialogue.was_accepted
    assert bus.y == -12.0
    invalid: Path = tmp_path / 'invalid.xlsx'
    invalid.write_bytes(b'not an Excel workbook')
    second: CoordinatesInputGUI = CoordinatesInputGUI(grid=grid)
    second.open_file_now(str(invalid))
    assert second.original_data_frame is None
    assert not second.was_accepted
    assert bus.y == -12.0


def test_changed_matching_column_is_used_for_import(qt_app: QtWidgets.QApplication, tmp_path: Path) -> None:
    """Use the final matching column and leave the dialog open when it has no matches.

    :param qt_app: Qt application.
    :param tmp_path: Temporary directory for the input file.
    :return: None.
    """
    grid: MultiCircuit = MultiCircuit()
    bus: Bus = Bus(name='Bus')
    bus.y = 7.0
    grid.add_bus(bus)
    source: Path = tmp_path / 'coordinates.csv'
    source.write_text('name,other,y\nBus,Unknown,12\n', encoding='utf-8')
    dialogue: CoordinatesInputGUI = CoordinatesInputGUI(grid=grid)
    dialogue.open_file_now(str(source))
    dialogue.ui.nameComboBox.setCurrentIndex(1)
    dialogue.do_it()
    assert not dialogue.was_accepted
    assert bus.y == 7.0


def test_partial_substation_import_updates_only_associated_buses(
        qt_app: QtWidgets.QApplication, tmp_path: Path) -> None:
    """Propagate only coordinates actually imported for a substation.

    :param qt_app: Qt application.
    :param tmp_path: Temporary directory for the input file.
    :return: None.
    """
    grid: MultiCircuit = MultiCircuit()
    matched: Substation = Substation(name='Matched')
    unmatched: Substation = Substation(name='Unmatched')
    unmatched.latitude = 10.0
    grid.add_substation(matched)
    grid.add_substation(unmatched)
    first: Bus = Bus(name='First', substation=matched)
    second: Bus = Bus(name='Second', substation=unmatched)
    second.latitude = 20.0
    grid.add_bus(first)
    grid.add_bus(second)
    source: Path = tmp_path / 'substations.csv'
    source.write_text('name,latitude\nMatched,42\n', encoding='utf-8')
    dialogue: CoordinatesInputGUI = CoordinatesInputGUI(grid=grid)
    dialogue.ui.objectTypeComboBox.setCurrentIndex(1)
    dialogue.open_file_now(str(source))
    dialogue.ui.propagateBusesCheckBox.setChecked(True)
    dialogue.do_it()
    assert dialogue.was_accepted
    assert first.latitude == 42.0
    assert second.latitude == 20.0


def test_coordinate_columns_are_detected_for_each_new_file(
        qt_app: QtWidgets.QApplication, tmp_path: Path) -> None:
    """Detect name and code columns and discard selections from a previous file.

    :param qt_app: Qt application.
    :param tmp_path: Temporary directory for the input files.
    :return: None.
    """
    grid: MultiCircuit = MultiCircuit()
    bus: Bus = Bus(name='Bus', code='B1')
    bus.y = 7.0
    grid.add_bus(bus)
    first: Path = tmp_path / 'first.csv'
    first.write_text('name,y\nBus,12\n', encoding='utf-8')
    second: Path = tmp_path / 'second.csv'
    second.write_text('latitude,code,name\n42,B1,Bus\n', encoding='utf-8')
    dialogue: CoordinatesInputGUI = CoordinatesInputGUI(grid=grid)
    dialogue.open_file_now(str(first))
    dialogue.open_file_now(str(second))
    assert dialogue.ui.nameComboBox.currentIndex() == 2
    assert dialogue.ui.codeComboBox.currentIndex() == 1
    assert not dialogue.ui.yCheckBox.isChecked()
    dialogue.ui.codeRadioButton.setChecked(True)
    dialogue.do_it()
    assert dialogue.was_accepted
    assert bus.latitude == 42.0
    assert bus.y == 7.0


def test_invalid_coordinate_does_not_partially_update_grid(
        qt_app: QtWidgets.QApplication, tmp_path: Path) -> None:
    """Reject nonnumeric coordinate values before updating any bus.

    :param qt_app: Qt application.
    :param tmp_path: Temporary directory for the input file.
    :return: None.
    """
    grid: MultiCircuit = MultiCircuit()
    first: Bus = Bus(name='First')
    second: Bus = Bus(name='Second')
    first.y = 5.0
    second.y = 7.0
    grid.add_bus(first)
    grid.add_bus(second)
    source: Path = tmp_path / 'coordinates.csv'
    source.write_text('name,y\nFirst,12\nSecond,invalid\n', encoding='utf-8')
    dialogue: CoordinatesInputGUI = CoordinatesInputGUI(grid=grid)
    dialogue.open_file_now(str(source))
    dialogue.do_it()
    assert not dialogue.was_accepted
    assert first.y == 5.0
    assert second.y == 7.0


def test_coordinate_import_requires_a_selected_field(
        qt_app: QtWidgets.QApplication, tmp_path: Path) -> None:
    """Leave the dialog open when no coordinate column is enabled.

    :param qt_app: Qt application.
    :param tmp_path: Temporary directory for the input file.
    :return: None.
    """
    grid: MultiCircuit = MultiCircuit()
    grid.add_bus(Bus(name='Bus'))
    source: Path = tmp_path / 'coordinates.csv'
    source.write_text('name,other\nBus,12\n', encoding='utf-8')
    dialogue: CoordinatesInputGUI = CoordinatesInputGUI(grid=grid)
    dialogue.open_file_now(str(source))
    dialogue.do_it()
    assert not dialogue.was_accepted


def test_fractional_identifier_does_not_match_truncated_code(
        qt_app: QtWidgets.QApplication, tmp_path: Path) -> None:
    """Avoid assigning a fractional spreadsheet identifier to an integer code.

    :param qt_app: Qt application.
    :param tmp_path: Temporary directory for the input file.
    :return: None.
    """
    grid: MultiCircuit = MultiCircuit()
    bus: Bus = Bus(name='Bus', code='1')
    bus.y = 7.0
    grid.add_bus(bus)
    source: Path = tmp_path / 'coordinates.csv'
    source.write_text('code,y\n1.5,12\n', encoding='utf-8')
    dialogue: CoordinatesInputGUI = CoordinatesInputGUI(grid=grid)
    dialogue.open_file_now(str(source))
    dialogue.ui.codeRadioButton.setChecked(True)
    dialogue.do_it()
    assert not dialogue.was_accepted
    assert bus.y == 7.0

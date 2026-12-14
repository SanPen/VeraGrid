# SPDX-License-Identifier: MPL-2.0
"""Check that file dialogue forms load and reference available resources."""

from pathlib import Path
from unittest.mock import Mock
import xml.etree.ElementTree as ET

from PySide6 import QtCore, QtGui, QtWidgets, QtUiTools
import pytest

from VeraGrid.Gui.Icons import icons_rc
from VeraGrid.Gui.FileDialogues.import_shell import ImportShell
from VeraGrid.Gui.FileDialogues.export_shell import ExportShell
from VeraGridEngine.Devices.multi_circuit import MultiCircuit


@pytest.mark.parametrize("form", sorted((Path(__file__).resolve().parents[2] / "VeraGrid/Gui/FileDialogues").rglob("*.ui")), ids=str)
def test_form_loads_with_resources(form: Path) -> None:
    """Load each Designer form and verify its resource references.

    :param form: Designer form to check.
    :return: None.
    """
    app: QtWidgets.QApplication = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    document: ET.ElementTree = ET.parse(form)
    assert not document.getroot().findall(".//item/layout")
    for element in document.getroot().iter():
        if element.tag == "widget" and element.get("class") in ("QFrame", "Line"):
            name: str = element.get("name", "").lower()
            assert not ("header" in name and "line" in name)
        else:
            pass
        resource: str | None = element.get("resource")
        if resource:
            assert (form.parent / resource).exists()
        else:
            pass
        if element.tag in ("normaloff", "pixmap") and element.text and element.text.startswith(":/"):
            assert not QtGui.QPixmap(element.text).isNull(), (form, element.text)
        else:
            pass
    file: QtCore.QFile = QtCore.QFile(str(form))
    assert file.open(QtCore.QIODevice.OpenModeFlag.ReadOnly)
    widget: QtWidgets.QWidget | None = QtUiTools.QUiLoader().load(file)
    file.close()
    assert widget is not None
    widget.close()
    app.processEvents()


def test_shell_navigation_in_designer_forms() -> None:
    """Both shells expose their navigation entries in the Designer forms.

    :return: None.
    """
    for name in ("import", "export"):
        form: Path = Path(__file__).resolve().parents[2] / "VeraGrid/Gui/FileDialogues" / (name + "_shell_ui.ui")
        tree: ET.Element = ET.parse(form).getroot().find(".//widget[@name='%sTreeWidget']" % name)
        assert len(tree.findall("item")) == (4 if name == "import" else 3)
        assert sum(len(group.findall("item")) for group in tree.findall("item")) > 10


@pytest.mark.parametrize("frame_shape", (QtWidgets.QFrame.Shape.NoFrame, QtWidgets.QFrame.Shape.Box))
def test_shell_navigation_selects_pages(frame_shape: QtWidgets.QFrame.Shape) -> None:
    """Designer tree entries remain connected to their runtime pages.

    :param frame_shape: Stack frame used to exercise style-dependent offsets.
    :return: None.
    """
    app: QtWidgets.QApplication = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    controller: Mock = Mock()
    controller.circuit = MultiCircuit()
    controller.project_directory = ""
    import_shell: ImportShell = ImportShell(app=controller)
    export_shell: ExportShell = ExportShell(app=controller)
    for shell in (import_shell, export_shell):
        shell.resize(1000, 800)
        shell.show()
        app.processEvents()
        stack: QtWidgets.QStackedWidget = (shell.ui.importStackedWidget if isinstance(shell, ImportShell)
                                          else shell.ui.exportStackedWidget)
        stack.setFrameShape(frame_shape)
        for page in shell._page_entries:
            stack.setCurrentWidget(page)
            app.processEvents()
            header: QtWidgets.QFrame | None = page.findChild(QtWidgets.QFrame, "header_frame")
            if header is None:
                header = page.findChild(QtWidgets.QFrame, "headerFrame")
            else:
                pass
            if header is None:
                header = page.findChild(QtWidgets.QFrame, "exportHeaderFrame")
            else:
                pass
            assert header is not None
            labels: list[QtWidgets.QLabel] = header.findChildren(QtWidgets.QLabel)
            assert len(labels) == 2
            assert labels[0].mapTo(page, QtCore.QPoint()).toTuple() == (16, 16)
            assert labels[1].mapTo(page, QtCore.QPoint()).toTuple() == (46, 16)
            assert header.height() == 24
    for title, item in import_shell._title_to_item.items():
        import_shell.ui.importTreeWidget.setCurrentItem(item)
        assert import_shell.ui.importStackedWidget.currentIndex() == item.data(0, QtCore.Qt.ItemDataRole.UserRole), title
    for title, item in export_shell._title_to_item.items():
        export_shell.ui.exportTreeWidget.setCurrentItem(item)
        assert export_shell.ui.exportStackedWidget.currentIndex() == item.data(0, QtCore.Qt.ItemDataRole.UserRole), title
    for page in (export_shell.cgmes_dialogue, export_shell.psse_dialogue, export_shell.dgs_dialogue,
                 export_shell.matpower_dialogue, export_shell.ucte_dialogue):
        assert page.ui.exportTitleLabel.text()
        assert not page.ui.exportButton.icon().isNull()
    import_shell.close()
    export_shell.close()
    app.processEvents()

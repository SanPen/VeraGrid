# SPDX-License-Identifier: MPL-2.0
"""Check batch import dispatch and retry behavior for dynamic models."""

import pytest
import struct
from pathlib import Path
from zipfile import ZipFile
from PySide6 import QtCore, QtGui, QtWidgets

from VeraGrid.Gui.FileDialogues.FmuImportDialogue.fmu_import import FmuImportDialogue
from VeraGrid.Gui.FileDialogues.NativeDllImportDialogue.native_dll_import import NativeDllImportDialogue
from VeraGrid.Gui.FileDialogues.SymbolicBlocksImportDialogue.symbolic_blocks_import import SymbolicBlocksImportDialogue


class ImportController:
    """Record model imports and simulate one rejected file."""

    def __init__(self) -> None:
        """Initialize the simulated controller.

        :return: None.
        """
        self.project_directory: str = ""
        self.calls: list[str] = list()
        self.warnings: list[str] = list()
        self.reject: bool = True

    def show_warning_toast(self, message: str) -> None:
        """Record a warning shown to the user.

        :param message: Warning text.
        :return: None.
        """
        self.warnings.append(message)

    def import_symbolic_blocks(self, file_name: str) -> bool:
        """Import one symbolic model.

        :param file_name: Selected file.
        :return: Whether the import succeeded.
        """
        self.calls.append(file_name)
        return not (self.reject and file_name == "second.fmu")

    def import_oem_fmu_model(self, file_name: str) -> bool:
        """Import one FMU model.

        :param file_name: Selected file.
        :return: Whether the import succeeded.
        """
        self.calls.append(file_name)
        if file_name == "invalid.fmu":
            raise ValueError("Invalid archive")
        else:
            return not (self.reject and file_name == "second.fmu")

    def import_oem_manufacturer_native_model(self, file_name: str) -> bool:
        """Import one native model.

        :param file_name: Selected file.
        :return: Whether the import succeeded.
        """
        self.calls.append(file_name)
        return not (self.reject and file_name == "second.fmu")


@pytest.mark.parametrize("dialogue_class", [SymbolicBlocksImportDialogue, FmuImportDialogue, NativeDllImportDialogue])
def test_batch_import_keeps_unsuccessful_files_for_retry(
        qt_app: QtWidgets.QApplication, dialogue_class: type[QtWidgets.QDialog]) -> None:
    """Import every selection once and retry only the unsuccessful file.

    :param qt_app: Qt application.
    :param dialogue_class: Import page under test.
    :return: None.
    """
    controller: ImportController = ImportController()
    dialogue = dialogue_class(app=controller)
    dialogue.selected_files = ["first.fmu", "second.fmu", "third.fmu"]
    dialogue.ui.import_button.click()
    assert controller.calls == ["first.fmu", "second.fmu", "third.fmu"]
    assert dialogue.selected_files == ["second.fmu"]
    assert dialogue.files_model.stringList() == ["second.fmu"]
    assert dialogue.ui.path_edit.text() == "second.fmu"
    assert dialogue.result() != QtWidgets.QDialog.DialogCode.Accepted

    controller.reject = False
    dialogue.ui.import_button.click()
    assert controller.calls == ["first.fmu", "second.fmu", "third.fmu", "second.fmu"]
    assert dialogue.result() == QtWidgets.QDialog.DialogCode.Accepted


def test_fmu_companion_library_is_packaged(qt_app: QtWidgets.QApplication, tmp_path: Path) -> None:
    """Place the selected library in a separate FMU without changing the source.

    :param qt_app: Qt application.
    :param tmp_path: Temporary directory for the companion library.
    :return: None.
    """
    source: Path = Path(__file__).resolve().parents[1] / "data/fmi/artifacts/ExampleRmsMeDevice.fmu"
    entry: str = "binaries/win64/ExampleRmsMeDevice.dll"
    with ZipFile(source) as archive:
        original: bytes = archive.read(entry)
    companion: Path = tmp_path / "ExampleRmsMeDevice.dll"
    companion.write_bytes(original + str(tmp_path).encode("utf-8"))
    dialogue: FmuImportDialogue = FmuImportDialogue(app=ImportController())
    output: Path = Path(dialogue._prepare_fmu(str(source), [str(companion)]))
    try:
        with ZipFile(output) as archive:
            assert archive.read(entry) == companion.read_bytes()
        with ZipFile(source) as archive:
            assert archive.read(entry) == original
    finally:
        output.unlink()


def test_fmu_library_platform_comes_from_binary(qt_app: QtWidgets.QApplication, tmp_path: Path) -> None:
    """Use library architecture instead of the architecture of the current computer.

    :param qt_app: Qt application.
    :param tmp_path: Temporary directory for minimal library headers.
    :return: None.
    """
    dialogue: FmuImportDialogue = FmuImportDialogue(app=ImportController())
    linux: Path = tmp_path / "model.so"
    linux.write_bytes(b"\x7fELF\x02\x01" + bytes(12) + struct.pack("<H", 183))
    assert dialogue._library_platforms(linux, True) == ["aarch64-linux"]
    assert dialogue._library_platforms(linux, False) == ["linux64"]
    mac: Path = tmp_path / "model.dylib"
    mac.write_bytes(b"\xcf\xfa\xed\xfe" + struct.pack("<I", 0x0100000c))
    assert dialogue._library_platforms(mac, True) == ["aarch64-darwin"]
    assert dialogue._library_platforms(mac, False) == ["darwin64"]
    mac.write_bytes(b"\xca\xfe\xba\xbe" + struct.pack(">I", 2)
                    + struct.pack(">IIIII", 0x01000007, 0, 0, 0, 0)
                    + struct.pack(">IIIII", 0x0100000c, 0, 0, 0, 0))
    assert dialogue._library_platforms(mac, True) == ["x86_64-darwin", "aarch64-darwin"]
    assert dialogue._library_platforms(mac, False) == ["darwin64"]
    linux.write_bytes(b"not a library")
    with pytest.raises(ValueError):
        dialogue._library_platforms(linux, True)


def test_fmu_companion_matches_model_identifier(qt_app: QtWidgets.QApplication, tmp_path: Path) -> None:
    """Match an unchanged companion library after its FMU is renamed.

    :param qt_app: Qt application.
    :param tmp_path: Temporary directory for the renamed archive.
    :return: None.
    """
    source: Path = Path(__file__).resolve().parents[1] / "data/fmi/artifacts/ExampleRmsMeDevice.fmu"
    renamed: Path = tmp_path / "renamed.fmu"
    renamed.write_bytes(source.read_bytes())
    dialogue: FmuImportDialogue = FmuImportDialogue(app=ImportController())
    assert dialogue._library_matches(str(renamed), "ExampleRmsMeDevice.dll")
    assert dialogue._library_matches(str(renamed), "libExampleRmsMeDevice.so")
    assert not dialogue._library_matches(str(renamed), "other.dll")


def test_unmatched_library_stays_selected(qt_app: QtWidgets.QApplication) -> None:
    """Report the unmatched file without starting or discarding an import.

    :param qt_app: Qt application.
    :return: None.
    """
    controller: ImportController = ImportController()
    dialogue: FmuImportDialogue = FmuImportDialogue(app=controller)
    dialogue.selected_files = ["unmatched.dll"]
    dialogue.ui.import_button.click()
    assert dialogue.selected_files == ["unmatched.dll"]
    assert not controller.calls
    assert len(controller.warnings) == 1 and "unmatched.dll" in controller.warnings[0]


def test_invalid_fmu_does_not_stop_batch(qt_app: QtWidgets.QApplication) -> None:
    """Keep an invalid archive for retry while importing later selections.

    :param qt_app: Qt application.
    :return: None.
    """
    controller: ImportController = ImportController()
    dialogue: FmuImportDialogue = FmuImportDialogue(app=controller)
    dialogue.selected_files = ["invalid.fmu", "valid.fmu"]
    dialogue.ui.import_button.click()
    assert controller.calls == ["invalid.fmu", "valid.fmu"]
    assert dialogue.selected_files == ["invalid.fmu"]
    assert len(controller.warnings) == 1 and "invalid.fmu" in controller.warnings[0]


def test_fmu_companions_support_distinct_interface_identifiers(
        qt_app: QtWidgets.QApplication, tmp_path: Path) -> None:
    """Place libraries for two interfaces under their own model identifiers.

    :param qt_app: Qt application.
    :param tmp_path: Temporary directory for archive and libraries.
    :return: None.
    """
    data: Path = Path(__file__).resolve().parents[1] / "data/fmi/artifacts"
    source: Path = data / "ExampleRmsMeDevice.fmu"
    combined: Path = tmp_path / "combined.fmu"
    with ZipFile(source) as original, ZipFile(combined, "w") as archive:
        for info in original.infolist():
            content: bytes = original.read(info)
            if info.filename == "modelDescription.xml":
                content = content.replace(b"<DefaultExperiment", b'<CoSimulation modelIdentifier="FrequencyLoadPilot"/>\n  <DefaultExperiment')
            else:
                pass
            archive.writestr(info, content)
    libraries: list[str] = list()
    for name in ("ExampleRmsMeDevice", "FrequencyLoadPilot"):
        with ZipFile(data / (name + ".fmu")) as archive:
            binary: bytes = archive.read("binaries/win64/" + name + ".dll")
        library: Path = tmp_path / (name + ".dll")
        library.write_bytes(binary + str(tmp_path).encode("utf-8"))
        libraries.append(str(library))
    dialogue: FmuImportDialogue = FmuImportDialogue(app=ImportController())
    output: Path = Path(dialogue._prepare_fmu(str(combined), libraries))
    try:
        with ZipFile(output) as archive:
            for library_name in libraries:
                library = Path(library_name)
                assert archive.read("binaries/win64/" + library.name) == library.read_bytes()
    finally:
        output.unlink()


def test_fmu_cache_distinguishes_identically_sized_interface_libraries(
        qt_app: QtWidgets.QApplication, tmp_path: Path) -> None:
    """Keep different interface names distinct even when library bytes match.

    :param qt_app: Qt application.
    :param tmp_path: Temporary directory for archive and libraries.
    :return: None.
    """
    source: Path = tmp_path / 'model.fmu'
    xml: str = ('<fmiModelDescription fmiVersion="3.0" modelName="Model" '
                'instantiationToken="token"><ModelExchange modelIdentifier="Second"/>'
                '<CoSimulation modelIdentifier="First"/>'
                '<ModelVariables><Float64 name="time" valueReference="0" causality="independent" '
                'variability="continuous"/></ModelVariables><ModelStructure/></fmiModelDescription>')
    with ZipFile(source, 'w') as archive:
        archive.writestr('modelDescription.xml', xml)
    payload: bytes = b'\x7fELF\x02\x01' + bytes(12) + struct.pack('<H', 62) + str(tmp_path).encode()
    first: Path = tmp_path / 'First.so'
    second: Path = tmp_path / 'Second.so'
    first.write_bytes(payload)
    second.write_bytes(payload)
    dialogue: FmuImportDialogue = FmuImportDialogue(app=ImportController())
    first_output: Path = Path(dialogue._prepare_fmu(str(source), [str(first)]))
    second_output: Path = Path(dialogue._prepare_fmu(str(source), [str(second)]))
    try:
        assert first_output != second_output
        with ZipFile(first_output) as archive:
            assert archive.read('binaries/x86_64-linux/First.so') == payload
        with ZipFile(second_output) as archive:
            assert archive.read('binaries/x86_64-linux/Second.so') == payload
    finally:
        first_output.unlink()
        second_output.unlink()


def test_universal_macos_library_is_packaged_for_both_architectures(
        qt_app: QtWidgets.QApplication, tmp_path: Path) -> None:
    """Place a universal library in both FMI 3 macOS platform folders.

    :param qt_app: Qt application.
    :param tmp_path: Temporary directory for archive and library.
    :return: None.
    """
    source: Path = tmp_path / "NativeModel.fmu"
    xml: str = ('<fmiModelDescription fmiVersion="3.0" modelName="NativeModel" '
                'instantiationToken="native-token"><CoSimulation modelIdentifier="NativeModel"/>'
                '<ModelVariables><Float64 name="time" valueReference="0" causality="independent" '
                'variability="continuous"/></ModelVariables><ModelStructure/></fmiModelDescription>')
    with ZipFile(source, "w") as archive:
        archive.writestr("modelDescription.xml", xml)
    library: Path = tmp_path / "NativeModel.dylib"
    library.write_bytes(b"\xca\xfe\xba\xbe" + struct.pack(">I", 2)
                        + struct.pack(">IIIII", 0x01000007, 0, 0, 0, 0)
                        + struct.pack(">IIIII", 0x0100000c, 0, 0, 0, 0)
                        + str(tmp_path).encode("utf-8"))
    dialogue: FmuImportDialogue = FmuImportDialogue(app=ImportController())
    output: Path = Path(dialogue._prepare_fmu(str(source), [str(library)]))
    try:
        with ZipFile(output) as archive:
            assert archive.read("binaries/x86_64-darwin/NativeModel.dylib") == library.read_bytes()
            assert archive.read("binaries/aarch64-darwin/NativeModel.dylib") == library.read_bytes()
    finally:
        output.unlink()


def test_fmu_packages_multiple_linux_architectures(
        qt_app: QtWidgets.QApplication, tmp_path: Path) -> None:
    """Keep separately selected Linux variants in their own FMI 3 folders.

    :param qt_app: Qt application.
    :param tmp_path: Temporary directory for archive and libraries.
    :return: None.
    """
    source: Path = tmp_path / "NativeModel.fmu"
    xml: str = ('<fmiModelDescription fmiVersion="3.0" modelName="NativeModel" '
                'instantiationToken="native-token"><CoSimulation modelIdentifier="NativeModel"/>'
                '<ModelVariables><Float64 name="time" valueReference="0" causality="independent" '
                'variability="continuous"/></ModelVariables><ModelStructure/></fmiModelDescription>')
    with ZipFile(source, "w") as archive:
        archive.writestr("modelDescription.xml", xml)
    libraries: list[Path] = list()
    for folder, machine in (("x86", 62), ("arm", 183)):
        directory: Path = tmp_path / folder
        directory.mkdir()
        library: Path = directory / "NativeModel.so"
        library.write_bytes(b"\x7fELF\x02\x01" + bytes(12) + struct.pack("<H", machine)
                            + str(tmp_path).encode("utf-8"))
        libraries.append(library)
    dialogue: FmuImportDialogue = FmuImportDialogue(app=ImportController())
    output: Path = Path(dialogue._prepare_fmu(str(source), [str(path) for path in libraries]))
    try:
        with ZipFile(output) as archive:
            assert archive.read("binaries/x86_64-linux/NativeModel.so") == libraries[0].read_bytes()
            assert archive.read("binaries/aarch64-linux/NativeModel.so") == libraries[1].read_bytes()
    finally:
        output.unlink()


def reject_file_clear() -> None:
    """Reject the active file-clear confirmation.

    :return: None.
    """
    box: QtWidgets.QWidget | None = QtWidgets.QApplication.activeModalWidget()
    if isinstance(box, QtWidgets.QMessageBox):
        box.button(QtWidgets.QMessageBox.StandardButton.No).click()
    else:
        pass


def accept_file_clear() -> None:
    """Accept the active file-clear confirmation.

    :return: None.
    """
    box: QtWidgets.QWidget | None = QtWidgets.QApplication.activeModalWidget()
    if isinstance(box, QtWidgets.QMessageBox):
        box.button(QtWidgets.QMessageBox.StandardButton.Yes).click()
    else:
        pass


@pytest.mark.parametrize("dialogue_class,extensions", [
    (SymbolicBlocksImportDialogue, (".vgblock", ".veragrid")),
    (FmuImportDialogue, (".fmu", ".so", ".dll", ".dylib")),
    (NativeDllImportDialogue, (".dll", ".so")),
])
def test_model_file_list_drop_and_clear(qt_app: QtWidgets.QApplication, tmp_path: Path,
                                        dialogue_class: type[QtWidgets.QDialog],
                                        extensions: tuple[str, ...]) -> None:
    """Drop supported files, remove selected rows and confirm clearing all.

    :param qt_app: Qt application.
    :param tmp_path: Temporary files directory.
    :param dialogue_class: Import page under test.
    :param extensions: Supported extensions for this page.
    :return: None.
    """
    dialogue = dialogue_class(app=ImportController())
    paths: list[Path] = [tmp_path / ("model" + extension.upper()) for extension in extensions]
    unsupported: Path = tmp_path / "other.txt"
    for path in paths:
        path.touch()
    unsupported.touch()
    mime: QtCore.QMimeData = QtCore.QMimeData()
    mime.setUrls([QtCore.QUrl.fromLocalFile(str(path)) for path in paths + [unsupported, tmp_path]])
    enter: QtGui.QDragEnterEvent = QtGui.QDragEnterEvent(QtCore.QPoint(1, 1), QtCore.Qt.DropAction.CopyAction,
                                                        mime, QtCore.Qt.MouseButton.LeftButton,
                                                        QtCore.Qt.KeyboardModifier.NoModifier)
    qt_app.sendEvent(dialogue.ui.files_list_view.viewport(), enter)
    assert enter.isAccepted()
    drop: QtGui.QDropEvent = QtGui.QDropEvent(QtCore.QPointF(1, 1), QtCore.Qt.DropAction.CopyAction,
                                             mime, QtCore.Qt.MouseButton.LeftButton,
                                             QtCore.Qt.KeyboardModifier.NoModifier)
    qt_app.sendEvent(dialogue.ui.files_list_view.viewport(), drop)
    assert drop.isAccepted()
    assert dialogue.selected_files == [str(path) for path in paths]
    dialogue._add_files([str(paths[0])])
    assert dialogue.files_model.rowCount() == len(paths)
    dialogue.ui.files_list_view.selectionModel().select(
        dialogue.files_model.index(0, 0), QtCore.QItemSelectionModel.SelectionFlag.Select
    )
    dialogue.ui.clear_button.click()
    assert dialogue.selected_files == [str(path) for path in paths[1:]]
    assert dialogue.files_model.stringList() == dialogue.selected_files
    QtCore.QTimer.singleShot(0, reject_file_clear)
    dialogue.ui.clear_button.click()
    assert dialogue.selected_files == [str(path) for path in paths[1:]]
    QtCore.QTimer.singleShot(0, accept_file_clear)
    dialogue.ui.clear_button.click()
    assert not dialogue.selected_files
    assert dialogue.files_model.rowCount() == 0
    dialogue.close()

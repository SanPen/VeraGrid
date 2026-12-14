# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

import hashlib
import os
import shutil
import struct
import tempfile
from typing import TYPE_CHECKING
from pathlib import Path
from zipfile import BadZipFile, ZipFile, ZIP_DEFLATED
from PySide6 import QtWidgets
from VeraGrid.Gui.FileDialogues.file_selection_dialogue import FileSelectionDialogue
from VeraGrid.Gui.FileDialogues.FmuImportDialogue.fmu_import_gui import Ui_Form as Ui_FmuImportDialogue
from VeraGridEngine.enumerations import FmiVersion
from VeraGridEngine.IO.file_system import get_create_veragrid_folder
from VeraGridEngine.IO.fmu.model_description import read_fmu_model_description
from VeraGridEngine.IO.manufacturer_native.binary_validation import inspect_windows_pe_machine

if TYPE_CHECKING:
    from VeraGrid.Gui.Main.VeraGridMain import VeraGridMainGUI


class FmuImportDialogue(FileSelectionDialogue):
    """Present the FmuImportDialogue action."""

    def __init__(self, app: VeraGridMainGUI, parent: QtWidgets.QWidget | None = None) -> None:
        """Initialize the page.

        :param app: Main GUI controller.
        :param parent: Parent widget.
        :return: None.
        """
        QtWidgets.QDialog.__init__(self, parent)
        self.ui: Ui_FmuImportDialogue = Ui_FmuImportDialogue()
        self.ui.setupUi(self)
        self.setWindowTitle(self.tr("FMU Model Import"))
        self.ui.title_label.setText(self.tr("FMU Model Import"))
        self.ui.description_label.setText(self.tr(
            "Select FMU archives and optional matching libraries (.so, .dll, .dylib). "
            "Paired archives are stored in VeraGrid's data folder and referenced by the project."
        ))
        self.ui.merge_checkbox.hide()
        self.setModal(True)
        self._app: VeraGridMainGUI = app
        self.selected_files: list[str] = list()
        self._setup_file_list(self.ui.files_list_view, self.ui.path_edit, (".fmu", ".so", ".dll", ".dylib"))
        self.ui.browse_button.clicked.connect(self._select_file)
        self.ui.clear_button.clicked.connect(self._clear_files)
        self.ui.import_button.clicked.connect(self._on_import)

    def _select_file(self) -> None:
        """Select an FMU archive.

        :return: None.
        """
        filenames: list[str]
        selected_filter: str
        filenames, selected_filter = QtWidgets.QFileDialog.getOpenFileNames(
            self, self.tr("Select FMUs and libraries"), self._app.project_directory or "",
            self.tr("FMUs and libraries (*.fmu *.FMU *.so *.SO *.dll *.DLL *.dylib *.DYLIB)"),
        )
        self._add_files(filenames)

    def _on_import(self) -> None:
        """Configure and import the selected FMU.

        :return: None.
        """
        if self.selected_files:
            archives: list[str] = [name for name in self.selected_files if Path(name).suffix.casefold() == ".fmu"]
            libraries: list[str] = [name for name in self.selected_files if Path(name).suffix.casefold() in (".so", ".dll", ".dylib")]
            matches: dict[str, list[str]] = {archive: list() for archive in archives}
            try:
                for library in libraries:
                    candidates: list[str] = [archive for archive in archives if self._library_matches(archive, library)]
                    if len(candidates) != 1:
                        self._app.show_warning_toast(self.tr("{file} must match exactly one FMU name or model identifier.").format(
                            file=Path(library).name,
                        ))
                        return
                    else:
                        matches[candidates[0]].append(library)
            except (OSError, ValueError, BadZipFile) as error:
                self._app.show_warning_toast(self.tr("Could not inspect FMU: {error}").format(error=str(error)))
                return
            else:
                pass
            if not archives:
                self._app.show_warning_toast(self.tr("Select an FMU for each library."))
                return
            else:
                pass
            remaining: list[str] = list()
            for filename in archives:
                companions: list[str] = matches[filename]
                try:
                    import_path: str = self._prepare_fmu(filename, companions) if companions else filename
                    imported: bool = self._app.import_oem_fmu_model(import_path)
                except (OSError, ValueError, RuntimeError, BadZipFile) as error:
                    self._app.show_warning_toast(self.tr("Could not import {file}: {error}").format(
                        file=Path(filename).name, error=str(error),
                    ))
                    remaining.append(filename)
                    remaining.extend(companions)
                else:
                    if imported:
                        pass
                    else:
                        remaining.append(filename)
                        remaining.extend(companions)
            self.selected_files = remaining
            self._sync_file_list()
            if not remaining:
                self.accept()
            else:
                pass
        else:
            self._app.show_warning_toast(self.tr("Select an FMU file first."))

    def _library_matches(self, archive: str, library: str) -> bool:
        """Match a library to the archive name or its declared model identifier.

        :param archive: FMU archive path.
        :param library: Native library path.
        :return: Whether the names identify the same model.
        """
        library_name: str = Path(library).stem.casefold()
        archive_name: str = Path(archive).stem.casefold()
        if library_name in (archive_name, "lib" + archive_name):
            return True
        else:
            try:
                metadata = read_fmu_model_description(Path(archive))
            except (OSError, ValueError, BadZipFile):
                return False
            else:
                return any(library_name in (name.casefold(), "lib" + name.casefold())
                           for name in metadata.model_identifiers.values())

    def _prepare_fmu(self, filename: str, libraries: list[str]) -> str:
        """Make a persistent FMU containing its selected platform libraries.

        :param filename: Original FMU archive.
        :param libraries: Libraries matched to the archive by filename.
        :return: Path to the combined archive.
        """
        metadata = read_fmu_model_description(Path(filename))
        identifiers: set[str] = set(metadata.model_identifiers.values())
        for identifier in identifiers:
            if not identifier.isascii() or not identifier.isidentifier():
                raise ValueError(self.tr("The FMU model identifier is invalid."))
            else:
                pass
        digest = hashlib.sha256()
        digest.update(b"veragrid-fmu-platform-v4")
        for path in [filename, *sorted(libraries)]:
            digest.update(Path(path).name.casefold().encode("utf-8"))
            with open(path, "rb") as stream:
                chunk: bytes = stream.read(1024 * 1024)
                while chunk:
                    digest.update(chunk)
                    chunk = stream.read(1024 * 1024)
        cache: Path = Path(get_create_veragrid_folder()) / "fmu_imports"
        cache.mkdir(parents=True, exist_ok=True)
        destination: Path = cache / (digest.hexdigest() + ".fmu")
        entries: dict[str, str] = dict()
        is_fmi3: bool = metadata.fmi_version_family == FmiVersion.FMI_3_0
        for library in libraries:
            suffix: str = Path(library).suffix.casefold()
            library_name: str = Path(library).stem.casefold()
            matching_identifiers: list[str] = [identifier for identifier in identifiers
                                               if library_name in (identifier.casefold(), "lib" + identifier.casefold())]
            if len(matching_identifiers) == 1:
                identifier = matching_identifiers[0]
            elif len(identifiers) == 1:
                identifier = next(iter(identifiers))
            else:
                raise ValueError(self.tr("The library name must identify one FMU interface."))
            directories: list[str] = self._library_platforms(Path(library), is_fmi3)
            for directory in directories:
                entry: str = f"binaries/{directory}/{identifier}{suffix}"
                if entry in entries:
                    raise ValueError(self.tr("More than one library matches the same FMU platform."))
                else:
                    entries[entry] = library
        if not destination.exists():
            temporary: str = ""
            try:
                with tempfile.NamedTemporaryFile(dir=cache, suffix=".fmu", delete=False) as handle:
                    temporary = handle.name
                with ZipFile(filename, "r") as source, ZipFile(temporary, "w", compression=ZIP_DEFLATED) as target:
                    for info in source.infolist():
                        if info.filename not in entries:
                            with source.open(info) as reader, target.open(info, "w") as writer:
                                shutil.copyfileobj(reader, writer)
                        else:
                            pass
                    for entry, library in entries.items():
                        target.write(library, entry)
                os.replace(temporary, destination)
            finally:
                if temporary and os.path.exists(temporary):
                    os.unlink(temporary)
                else:
                    pass
        else:
            pass
        return str(destination)

    def _library_platforms(self, path: Path, is_fmi3: bool) -> list[str]:
        """Identify the FMI platform folders from the selected library.

        :param path: Native library file.
        :param is_fmi3: Whether the FMU uses FMI 3 platform names.
        :return: FMI platform folder names.
        """
        suffix: str = path.suffix.casefold()
        if suffix == ".dll":
            machine: int = inspect_windows_pe_machine(path.read_bytes())
            if machine == 0x8664:
                result: str = "x86_64-windows" if is_fmi3 else "win64"
            elif machine == 0x014c:
                result = "x86-windows" if is_fmi3 else "win32"
            else:
                raise ValueError(self.tr("Unsupported Windows library architecture."))
        elif suffix == ".so":
            with path.open("rb") as stream:
                header: bytes = stream.read(20)
            if len(header) < 20 or header[:4] != b"\x7fELF" or header[5] not in (1, 2):
                raise ValueError(self.tr("The selected Linux library is not a valid ELF file."))
            else:
                byte_order: str = "<" if header[5] == 1 else ">"
                machine = struct.unpack_from(byte_order + "H", header, 18)[0]
            if machine == 62 and header[4] == 2:
                result = "x86_64-linux" if is_fmi3 else "linux64"
            elif machine == 3 and header[4] == 1:
                result = "x86-linux" if is_fmi3 else "linux32"
            elif machine == 183 and header[4] == 2:
                result = "aarch64-linux" if is_fmi3 else "linux64"
            elif machine == 40 and header[4] == 1:
                result = "arm-linux" if is_fmi3 else "linux32"
            else:
                raise ValueError(self.tr("Unsupported Linux library architecture."))
        elif suffix == ".dylib":
            with path.open("rb") as stream:
                header = stream.read(8 + 32 * 32)
            if len(header) < 8:
                raise ValueError(self.tr("The selected macOS library has an invalid Mach-O header."))
            elif header[:4] in (b"\xca\xfe\xba\xbe", b"\xbe\xba\xfe\xca", b"\xca\xfe\xba\xbf", b"\xbf\xba\xfe\xca"):
                byte_order = ">" if header[:4] in (b"\xca\xfe\xba\xbe", b"\xca\xfe\xba\xbf") else "<"
                stride: int = 32 if header[:4] in (b"\xca\xfe\xba\xbf", b"\xbf\xba\xfe\xca") else 20
                count: int = struct.unpack_from(byte_order + "I", header, 4)[0]
                if count < 1 or count > 32 or len(header) < 8 + count * stride:
                    raise ValueError(self.tr("The universal macOS library has an invalid architecture table."))
                else:
                    directories: list[str] = list()
                    for index in range(count):
                        machine = struct.unpack_from(byte_order + "I", header, 8 + index * stride)[0]
                        if machine == 0x01000007:
                            result = "x86_64-darwin" if is_fmi3 else "darwin64"
                        elif machine == 0x0100000c:
                            result = "aarch64-darwin" if is_fmi3 else "darwin64"
                        else:
                            raise ValueError(self.tr("Unsupported macOS library architecture."))
                        if result not in directories:
                            directories.append(result)
                        else:
                            pass
                    return directories
            elif header[:4] not in (b"\xcf\xfa\xed\xfe", b"\xfe\xed\xfa\xcf"):
                raise ValueError(self.tr("The selected macOS library has an invalid Mach-O header."))
            else:
                byte_order = "<" if header[:4] == b"\xcf\xfa\xed\xfe" else ">"
                machine = struct.unpack_from(byte_order + "I", header, 4)[0]
            if machine == 0x01000007:
                result = "x86_64-darwin" if is_fmi3 else "darwin64"
            elif machine == 0x0100000c:
                result = "aarch64-darwin" if is_fmi3 else "darwin64"
            else:
                raise ValueError(self.tr("Unsupported macOS library architecture."))
        else:
            raise ValueError(self.tr("Unsupported library type."))
        return [result]

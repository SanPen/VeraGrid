# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0

from __future__ import annotations

from pathlib import Path
import zipfile

from PySide6 import QtCore, QtWidgets

from VeraGrid.Gui.dialog_lifecycle import exec_dialog_safely
from VeraGrid.Gui.general_dialogues import LogsDialogue
from VeraGrid.Gui.gui_functions import ComboDelegate
from VeraGrid.Gui.messages import error_msg, warning_msg, yes_no_question
from VeraGrid.Gui.SymbolicBlockTemplateEditor.symbolic_block_template_editor_ui import (
    Ui_SymbolicBlockTemplateEditor,
)
from VeraGridEngine.basic_structures import Logger
from VeraGridEngine.Devices.Dynamic.emt_template import EmtModelTemplate
from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.multi_circuit import MultiCircuit
from VeraGridEngine.enumerations import DeviceType, DynamicSimulationMode
from VeraGridEngine.IO.file_open import FileOpen
from VeraGridEngine.IO.veragrid.user_symbolic_block_io import (
    convert_symbolic_template_domain,
    get_symbolic_templates,
    import_symbolic_templates_from_circuit,
    open_user_symbolic_template_archive,
)


class SymbolicTemplateComboDelegate(ComboDelegate):
    """Edit typed symbolic-template values while displaying their labels.

    ``QTableWidgetItem`` shares its display and edit storage. Symbolic template
    enums therefore live in ``UserRole`` while the normal cell keeps a plain
    label in ``DisplayRole``.
    """

    __slots__ = tuple()

    def setEditorData(
            self,
            editor: QtWidgets.QComboBox,
            index: QtCore.QModelIndex,
    ) -> None:
        """Select the editor entry matching the typed value stored in the cell.

        :param editor: Temporary combo box used to edit the table cell.
        :param index: Model index whose typed value is being edited.
        :return: None.
        """
        editor.blockSignals(True)
        selected_value: DynamicSimulationMode | DeviceType | None = index.data(
            QtCore.Qt.ItemDataRole.UserRole,
        )
        if selected_value in self.objects:
            editor.setCurrentIndex(self.objects.index(selected_value))
        else:
            editor.setCurrentIndex(0)
        editor.blockSignals(False)

    def setModelData(
            self,
            editor: QtWidgets.QComboBox,
            model: QtCore.QAbstractItemModel,
            index: QtCore.QModelIndex,
    ) -> None:
        """Store both the selected enum and its normal visible label.

        :param editor: Temporary combo box containing the selected entry.
        :param model: Table model receiving the selected value.
        :param index: Model index being updated.
        :return: None.
        """
        selected_index: int = editor.currentIndex()
        if 0 <= selected_index < len(self.objects):
            selected_value: DynamicSimulationMode | DeviceType = self.objects[selected_index]
            selected_label: str = self.object_names[selected_index]
            commit_selection: bool = True
            current_value: DynamicSimulationMode | DeviceType | None = index.data(
                QtCore.Qt.ItemDataRole.UserRole,
            )
            if selected_value is current_value:
                pass
            elif isinstance(selected_value, DynamicSimulationMode):
                delegate_parent: QtCore.QObject | None = self.parent()
                if isinstance(delegate_parent, QtWidgets.QWidget):
                    editor_dialog: QtWidgets.QWidget = delegate_parent.window()
                    if isinstance(editor_dialog, SymbolicBlockTemplateEditorDialog):
                        commit_selection = editor_dialog._confirm_domain_change(
                            row=index.row(),
                            target_mode=selected_value,
                        )
                    else:
                        commit_selection = False
                else:
                    commit_selection = False
            else:
                pass

            if commit_selection:
                model.setData(
                    index,
                    selected_value,
                    QtCore.Qt.ItemDataRole.UserRole,
                )
                model.setData(
                    index,
                    selected_label,
                    QtCore.Qt.ItemDataRole.DisplayRole,
                )
            else:
                # Restore the editor immediately so losing focus cannot submit
                # the rejected target a second time or display stale content.
                self.setEditorData(editor=editor, index=index)
        else:
            pass


class SymbolicBlockTemplateEditorDialog(QtWidgets.QDialog):
    """Configure and import symbolic templates from VeraGrid archives.

    Both ``.vgblock`` and ``.veragrid`` sources are loaded into isolated
    circuits. Their template metadata is preserved and their symbolic graphs
    are copied into the target factory only after the user accepts the dialog.
    """

    __slots__ = (
        "ui",
        "_target_circuit",
        "_project_directory",
        "_source_circuit",
        "_source_templates",
        "_imported_templates",
        "_domain_delegate",
        "_device_type_delegate",
    )

    _DOMAIN_COLUMN: int = 0
    _NAME_COLUMN: int = 1
    _DEVICE_TYPE_COLUMN: int = 2
    _COMMENT_COLUMN: int = 3

    _SUPPORTED_DEVICE_TYPES: tuple[DeviceType, ...] = (
        DeviceType.BusDevice,
        DeviceType.LoadDevice,
        DeviceType.StaticGeneratorDevice,
        DeviceType.ControllableShuntDevice,
        DeviceType.CurrentInjectionDevice,
        DeviceType.GeneratorDevice,
        DeviceType.BatteryDevice,
        DeviceType.ShuntDevice,
        DeviceType.ExternalGridDevice,
        DeviceType.LineDevice,
        DeviceType.SwitchDevice,
        DeviceType.Transformer2WDevice,
        DeviceType.WindingDevice,
        DeviceType.Transformer3WDevice,
        DeviceType.HVDCLineDevice,
        DeviceType.VscDevice,
        DeviceType.UpfcDevice,
        DeviceType.SeriesReactanceDevice,
        DeviceType.DCLineDevice,
    )

    def __init__(
            self,
            circuit: MultiCircuit,
            project_directory: str | None = None,
            parent: QtWidgets.QWidget | None = None,
    ) -> None:
        """Create an empty symbolic-template import editor.

        :param circuit: Open circuit that will receive accepted templates.
        :param project_directory: Optional directory initially shown by Browse.
        :param parent: Parent Qt widget.
        :return: None.
        """
        super().__init__(parent)
        self.ui: Ui_SymbolicBlockTemplateEditor = Ui_SymbolicBlockTemplateEditor()
        self.ui.setupUi(self)
        self._target_circuit: MultiCircuit = circuit
        self._project_directory: str | None = project_directory
        self._source_circuit: MultiCircuit | None = None
        self._source_templates: list[RmsModelTemplate | EmtModelTemplate] = list()
        self._imported_templates: list[RmsModelTemplate | EmtModelTemplate] = list()
        domain_modes: list[DynamicSimulationMode] = list(
            (DynamicSimulationMode.RMS, DynamicSimulationMode.EMT),
        )
        domain_names: list[str] = list((self.tr("RMS"), self.tr("EMT")))
        self._domain_delegate: SymbolicTemplateComboDelegate = SymbolicTemplateComboDelegate(
            parent=self.ui.templatesTableWidget,
            objects=domain_modes,
            object_names=domain_names,
        )
        self._device_type_delegate: SymbolicTemplateComboDelegate | None = None

        # Delegates create combo boxes only while a cell is being edited. The
        # native table therefore paints every resting cell and its grid lines.
        self.ui.templatesTableWidget.horizontalHeader().setSectionResizeMode(
            QtWidgets.QHeaderView.ResizeMode.Stretch,
        )
        self.ui.templatesTableWidget.setItemDelegateForColumn(
            self._DOMAIN_COLUMN,
            self._domain_delegate,
        )
        self.ui.statusLabel.setVisible(False)
        import_button: QtWidgets.QPushButton | None = self.ui.buttonBox.button(
            QtWidgets.QDialogButtonBox.StandardButton.Ok,
        )
        if import_button is not None:
            import_button.setText(self.tr("Import"))
            import_button.setEnabled(False)
        else:
            pass

        self.ui.browsePushButton.clicked.connect(self._browse_source_file)
        self.ui.templatesTableWidget.itemChanged.connect(self._update_status_counts)
        self.ui.buttonBox.accepted.connect(self._accept_import)
        self.ui.buttonBox.rejected.connect(self.reject)

    def _confirm_domain_change(
            self,
            row: int,
            target_mode: DynamicSimulationMode,
    ) -> bool:
        """Confirm changing one template wrapper between RMS and EMT.

        :param row: Source-template row whose domain is being edited.
        :param target_mode: Requested target simulation domain.
        :return: ``True`` when the unchanged or explicitly confirmed domain may be stored.
        """
        if 0 <= row < len(self._source_templates):
            source_template: RmsModelTemplate | EmtModelTemplate = self._source_templates[row]
            source_mode: DynamicSimulationMode
            if isinstance(source_template, RmsModelTemplate):
                source_mode = DynamicSimulationMode.RMS
            else:
                source_mode = DynamicSimulationMode.EMT

            if target_mode is source_mode:
                confirmed: bool = True
            else:
                confirmed = yes_no_question(
                    text=self.tr(
                        "This action changes the template classification from "
                        "{source_domain} to {target_domain} without adapting its "
                        "mathematical model or network interface.\n\nRMS phasor "
                        "connections are not equivalent to EMT instantaneous three-phase "
                        "ABC connections. This conversion is intended only for "
                        "domain-independent blocks, such as controllers.\n\nContinue with "
                        "the conversion?"
                    ).format(
                        source_domain=str(source_mode),
                        target_domain=str(target_mode),
                    ),
                    title=self.tr("Are you sure you want to change the Template domain?"),
                    parent=self,
                )
        else:
            confirmed = False

        return confirmed

    def get_imported_templates(self) -> list[RmsModelTemplate | EmtModelTemplate]:
        """Return the templates added by the accepted import.

        :return: Imported target-circuit templates in source order.
        """
        return self._imported_templates

    def _browse_source_file(self) -> None:
        """Select and stage one symbolic source without changing the target.

        :return: None.
        """
        initial_directory: str
        if self._project_directory is None:
            initial_directory = ""
        else:
            initial_directory = self._project_directory

        file_name: str
        selected_filter: str
        file_name, selected_filter = QtWidgets.QFileDialog.getOpenFileName(
            self,
            self.tr("Import symbolic block templates"),
            initial_directory,
            self.tr("VeraGrid symbolic sources (*.vgblock *.veragrid)"),
        )
        del selected_filter
        if len(file_name) > 0:
            self.load_source_file(file_name)
        else:
            pass

    def load_source_file(self, file_name: str) -> None:
        """Stage a selected symbolic template source.

        :param file_name: Symbolic archive or VeraGrid project.
        :return: None.
        """
        file_suffix: str = Path(file_name).suffix.casefold()
        if file_suffix == ".vgblock":
            self._load_user_block_archive(file_name=file_name)
        elif file_suffix == ".veragrid":
            self._load_veragrid_project(file_name=file_name)
        else:
            error_msg(
                text=self.tr("Select a .vgblock or .veragrid file."),
                title=self.tr("Unsupported symbolic source"),
            )

    def _load_user_block_archive(self, file_name: str) -> None:
        """Open one self-describing block archive into a temporary circuit.

        :param file_name: Selected ``.vgblock`` path.
        :return: None.
        """
        # The engine opens and validates the archive. The returned archive
        # circuit is staged directly: its block graph is copied only once, into
        # the open circuit, when the user accepts the import.
        archive_circuit: MultiCircuit | None
        archive_logger: Logger
        archive_circuit, archive_logger = open_user_symbolic_template_archive(file_name=file_name)

        if archive_logger.error_count() > 0 or archive_logger.warning_count() > 0:
            logs_dialogue: LogsDialogue = LogsDialogue(
                name=self.tr("Symbolic block archive"),
                logger=archive_logger,
                parent=self,
            )
            exec_dialog_safely(dialog=logs_dialogue)
        else:
            pass

        if archive_circuit is not None:
            self._stage_source(
                file_name=file_name,
                source_type_text=self.tr("VeraGrid symbolic template archive"),
                source_circuit=archive_circuit,
                source_templates=get_symbolic_templates(circuit=archive_circuit),
            )
        else:
            self._clear_staged_source()

    def _load_veragrid_project(self, file_name: str) -> None:
        """Load a VeraGrid project as an isolated template source.

        :param file_name: Selected ``.veragrid`` project path.
        :return: None.
        """
        try:
            file_open: FileOpen = FileOpen(file_name=file_name)
            source_circuit: MultiCircuit | None = file_open.open()
        except (KeyError, OSError, RuntimeError, TypeError, ValueError, zipfile.BadZipFile) as error:
            error_msg(
                text=self.tr("The VeraGrid project could not be loaded: {message}").format(
                    message=str(error),
                ),
                title=self.tr("Symbolic template import"),
            )
            self._clear_staged_source()
            return

        if file_open.logger.error_count() > 0 or file_open.logger.warning_count() > 0:
            logs_dialogue: LogsDialogue = LogsDialogue(
                name=self.tr("VeraGrid symbolic templates"),
                logger=file_open.logger,
                parent=self,
            )
            exec_dialog_safely(dialog=logs_dialogue)
        else:
            pass

        source_templates: list[RmsModelTemplate | EmtModelTemplate]
        if source_circuit is not None and file_open.logger.error_count() == 0:
            source_templates = get_symbolic_templates(circuit=source_circuit)
        else:
            source_templates = list()

        if source_circuit is not None and len(source_templates) > 0:
            self._stage_source(
                file_name=file_name,
                source_type_text=self.tr("VeraGrid project templates"),
                source_circuit=source_circuit,
                source_templates=source_templates,
            )
        else:
            warning_msg(
                text=self.tr("The selected VeraGrid project contains no RMS or EMT templates."),
                title=self.tr("Symbolic template import"),
            )
            self._clear_staged_source()

    def _stage_source(
            self,
            file_name: str,
            source_type_text: str,
            source_circuit: MultiCircuit,
            source_templates: list[RmsModelTemplate | EmtModelTemplate],
    ) -> None:
        """Display one validated source through the common template table.

        :param file_name: Selected archive path shown to the user.
        :param source_type_text: Human-readable source format description.
        :param source_circuit: Isolated circuit owning the staged templates.
        :param source_templates: Templates to display and later import.
        :return: None.
        """
        self._source_circuit = source_circuit
        self._source_templates = source_templates
        self.ui.sourcePathLineEdit.setText(file_name)
        self.ui.sourceTypeValueLabel.setText(source_type_text)

        # The device delegate includes normal symbolic device families plus
        # uncommon values already present in legacy VeraGrid projects.
        device_types: list[DeviceType] = list((DeviceType.NoDevice,))
        supported_device_type: DeviceType
        for supported_device_type in self._SUPPORTED_DEVICE_TYPES:
            device_types.append(supported_device_type)
        template: RmsModelTemplate | EmtModelTemplate
        for template in source_templates:
            if template.tpe in device_types:
                pass
            else:
                device_types.append(template.tpe)
        device_type_names: list[str] = list()
        device_type: DeviceType
        for device_type in device_types:
            if device_type is DeviceType.NoDevice:
                device_type_names.append(self.tr("Non-device"))
            else:
                device_type_names.append(device_type.value)

        self.ui.templatesTableWidget.setItemDelegateForColumn(
            self._DEVICE_TYPE_COLUMN,
            QtWidgets.QStyledItemDelegate(self.ui.templatesTableWidget),
        )
        if self._device_type_delegate is not None:
            self._device_type_delegate.deleteLater()
        else:
            pass
        self._device_type_delegate = SymbolicTemplateComboDelegate(
            parent=self.ui.templatesTableWidget,
            objects=device_types,
            object_names=device_type_names,
        )
        self.ui.templatesTableWidget.setItemDelegateForColumn(
            self._DEVICE_TYPE_COLUMN,
            self._device_type_delegate,
        )

        # Enum values live in the items' user role. Delegates expose them as
        # temporary combo boxes while the normal table paints resting cells.
        previous_signals_blocked: bool = self.ui.templatesTableWidget.blockSignals(True)
        self.ui.templatesTableWidget.clearContents()
        self.ui.templatesTableWidget.setRowCount(0)
        self.ui.templatesTableWidget.setRowCount(len(source_templates))
        row: int
        for row, template in enumerate(source_templates):
            source_mode: DynamicSimulationMode
            if isinstance(template, RmsModelTemplate):
                source_mode = DynamicSimulationMode.RMS
            else:
                source_mode = DynamicSimulationMode.EMT
            domain_item: QtWidgets.QTableWidgetItem = QtWidgets.QTableWidgetItem(
                str(source_mode),
            )
            domain_item.setData(QtCore.Qt.ItemDataRole.UserRole, source_mode)
            self.ui.templatesTableWidget.setItem(
                row,
                self._DOMAIN_COLUMN,
                domain_item,
            )

            self.ui.templatesTableWidget.setItem(
                row,
                self._NAME_COLUMN,
                QtWidgets.QTableWidgetItem(template.name),
            )

            device_type_text: str
            if template.tpe is DeviceType.NoDevice:
                device_type_text = self.tr("Non-device")
            else:
                device_type_text = template.tpe.value
            device_type_item: QtWidgets.QTableWidgetItem = QtWidgets.QTableWidgetItem(
                device_type_text,
            )
            device_type_item.setData(QtCore.Qt.ItemDataRole.UserRole, template.tpe)
            device_type_item.setToolTip(
                self.tr(
                    "Non-device templates remain available from the dynamic library. "
                    "A device type also makes the template available to compatible "
                    "device template selectors.",
                ),
            )
            self.ui.templatesTableWidget.setItem(
                row,
                self._DEVICE_TYPE_COLUMN,
                device_type_item,
            )

            self.ui.templatesTableWidget.setItem(
                row,
                self._COMMENT_COLUMN,
                QtWidgets.QTableWidgetItem(template.comment),
            )

        self.ui.templatesTableWidget.blockSignals(previous_signals_blocked)
        self._update_status_counts()
        self.ui.statusLabel.setVisible(True)
        self._set_import_enabled(enabled=True)

    def _update_status_counts(
            self,
            _changed_item: QtWidgets.QTableWidgetItem | None = None,
    ) -> None:
        """Refresh RMS and EMT counts from the current row selections.

        :param _changed_item: Table item supplied by the Qt change signal.
        :return: None.
        """
        rms_template_count: int = 0
        emt_template_count: int = 0
        row: int
        for row in range(self.ui.templatesTableWidget.rowCount()):
            domain_item: QtWidgets.QTableWidgetItem | None = (
                self.ui.templatesTableWidget.item(row, self._DOMAIN_COLUMN)
            )
            if domain_item is not None:
                selected_mode: DynamicSimulationMode | None = domain_item.data(
                    QtCore.Qt.ItemDataRole.UserRole,
                )
                if selected_mode is DynamicSimulationMode.RMS:
                    rms_template_count += 1
                elif selected_mode is DynamicSimulationMode.EMT:
                    emt_template_count += 1
                else:
                    pass
            else:
                pass

        self.ui.statusLabel.setText(
            self.tr(
                "{rms_count} RMS templates and {emt_count} EMT templates "
                "will be imported."
            ).format(
                rms_count=rms_template_count,
                emt_count=emt_template_count,
            ),
        )

    def _clear_staged_source(self) -> None:
        """Discard a failed or obsolete preview without touching the target.

        :return: None.
        """
        self._source_circuit = None
        self._source_templates = list()
        self.ui.sourcePathLineEdit.clear()
        self.ui.sourceTypeValueLabel.setText(self.tr("No file selected"))
        previous_signals_blocked: bool = self.ui.templatesTableWidget.blockSignals(True)
        self.ui.templatesTableWidget.clearContents()
        self.ui.templatesTableWidget.setRowCount(0)
        self.ui.templatesTableWidget.blockSignals(previous_signals_blocked)
        self.ui.statusLabel.clear()
        self.ui.statusLabel.setVisible(False)
        self._set_import_enabled(enabled=False)

    def _collect_configured_templates(
            self,
    ) -> list[RmsModelTemplate | EmtModelTemplate] | None:
        """Build typed template wrappers from the editable table rows.

        The source blocks remain in their isolated circuit factory. Conversion
        changes only the wrapper domain; the final import later performs the
        single graph duplication into the open circuit.

        :return: Configured templates in row order, or ``None`` for invalid UI state.
        """
        configured_templates: list[RmsModelTemplate | EmtModelTemplate] = list()
        table_row_count: int = self.ui.templatesTableWidget.rowCount()
        if table_row_count == len(self._source_templates):
            pass
        else:
            warning_msg(
                text=self.tr("The symbolic template table is inconsistent with its source."),
                title=self.tr("Symbolic template import"),
            )
            return None

        row: int
        for row in range(table_row_count):
            source_template: RmsModelTemplate | EmtModelTemplate = self._source_templates[row]
            domain_item: QtWidgets.QTableWidgetItem | None = (
                self.ui.templatesTableWidget.item(row, self._DOMAIN_COLUMN)
            )
            device_type_item: QtWidgets.QTableWidgetItem | None = (
                self.ui.templatesTableWidget.item(row, self._DEVICE_TYPE_COLUMN)
            )
            name_item: QtWidgets.QTableWidgetItem | None = (
                self.ui.templatesTableWidget.item(row, self._NAME_COLUMN)
            )
            comment_item: QtWidgets.QTableWidgetItem | None = (
                self.ui.templatesTableWidget.item(row, self._COMMENT_COLUMN)
            )
            if (
                    domain_item is not None
                    and device_type_item is not None
                    and name_item is not None
                    and comment_item is not None
            ):
                selected_mode: DynamicSimulationMode | None = domain_item.data(
                    QtCore.Qt.ItemDataRole.UserRole,
                )
                selected_device_type: DeviceType | None = device_type_item.data(
                    QtCore.Qt.ItemDataRole.UserRole,
                )
                if (
                        isinstance(selected_mode, DynamicSimulationMode)
                        and isinstance(selected_device_type, DeviceType)
                ):
                    configured_name: str = name_item.text().strip()
                    if len(configured_name) > 0:
                        configured_template: RmsModelTemplate | EmtModelTemplate = (
                            convert_symbolic_template_domain(
                                template=source_template,
                                target_mode=selected_mode,
                            )
                        )
                        configured_template.name = configured_name
                        configured_template.tpe = selected_device_type
                        configured_template.comment = comment_item.text().strip()
                        configured_templates.append(configured_template)
                    else:
                        warning_msg(
                            text=self.tr("Every symbolic template requires a name."),
                            title=self.tr("Symbolic template import"),
                        )
                        return None
                else:
                    warning_msg(
                        text=self.tr("Select a valid domain and device type for every template."),
                        title=self.tr("Symbolic template import"),
                    )
                    return None
            else:
                warning_msg(
                    text=self.tr("The symbolic template table contains an invalid row."),
                    title=self.tr("Symbolic template import"),
                )
                return None

        return configured_templates

    def _set_import_enabled(self, enabled: bool) -> None:
        """Enable or disable the dialog import action.

        :param enabled: Whether the staged source may be committed.
        :return: None.
        """
        import_button: QtWidgets.QPushButton | None = self.ui.buttonBox.button(
            QtWidgets.QDialogButtonBox.StandardButton.Ok,
        )
        if import_button is not None:
            import_button.setEnabled(enabled)
        else:
            pass

    def _accept_import(self) -> None:
        """Commit the staged source to the target circuit after validation.

        :return: None.
        """
        if self._source_circuit is None or len(self._source_templates) == 0:
            warning_msg(
                text=self.tr("Select a symbolic source before importing."),
                title=self.tr("Symbolic template import"),
            )
            return
        else:
            pass

        configured_templates: list[RmsModelTemplate | EmtModelTemplate] | None = (
            self._collect_configured_templates()
        )
        if configured_templates is None:
            return
        else:
            pass

        # Both source formats are committed from their isolated staged circuit.
        # The configured typed wrappers carry the independent row selections.
        import_logger: Logger = Logger()
        imported_templates: list[RmsModelTemplate | EmtModelTemplate]
        try:
            imported_templates = import_symbolic_templates_from_circuit(
                source_circuit=self._source_circuit,
                target_circuit=self._target_circuit,
                source_templates=configured_templates,
            )
        except (KeyError, RuntimeError, TypeError, ValueError) as error:
            import_logger.add_error(
                msg="The source circuit symbolic templates could not be imported",
                value=str(error),
            )
            imported_templates = list()

        if import_logger.error_count() > 0 or import_logger.warning_count() > 0:
            logs_dialogue: LogsDialogue = LogsDialogue(
                name=self.tr("Symbolic template import"),
                logger=import_logger,
                parent=self,
            )
            exec_dialog_safely(dialog=logs_dialogue)
        else:
            pass

        if len(imported_templates) > 0 and import_logger.error_count() == 0:
            self._imported_templates = imported_templates
            self.accept()
        else:
            warning_msg(
                text=self.tr("No symbolic templates were imported."),
                title=self.tr("Symbolic template import"),
            )

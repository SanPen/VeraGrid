# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from PySide6 import QtWidgets

from VeraGrid.Gui.DynamicModelEditor.Editor.user_symbolic_template_export_dialog_ui import (
    Ui_UserSymbolicTemplateExportDialog,
)
from VeraGridEngine.Devices.Dynamic.template_classification import (
    classify_dynamic_template_block,
)
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.enumerations import DeviceType, DynamicTemplateCategory


class UserSymbolicTemplateExportDialog(QtWidgets.QDialog):
    """Collect metadata for one exported symbolic template.

    A component can only be exported as a non-device template. A block that
    declares a physical-device contract may additionally be assigned to one
    compatible network-device family.
    """

    __slots__ = (
        "ui",
        "_comment",
        "_device_type",
    )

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
            block: Block,
            preferred_device_type: DeviceType,
            parent: QtWidgets.QWidget | None = None,
    ) -> None:
        """Create the metadata editor for one packaged symbolic block.

        :param block: Packaged symbolic root whose device contract is classified.
        :param preferred_device_type: Current editor device family, used when compatible.
        :param parent: Parent widget owning the modal dialog.
        :return: None.
        """
        super().__init__(parent)
        self.ui: Ui_UserSymbolicTemplateExportDialog = Ui_UserSymbolicTemplateExportDialog()
        self.ui.setupUi(self)
        self._device_type: DeviceType = DeviceType.NoDevice
        self._comment: str = ""

        # The symbolic boundary decides whether physical device types are meaningful.
        self._populate_device_types(
            block=block,
            preferred_device_type=preferred_device_type,
        )
        export_button: QtWidgets.QPushButton | None = self.ui.buttonBox.button(
            QtWidgets.QDialogButtonBox.StandardButton.Ok,
        )
        if export_button is not None:
            export_button.setText(self.tr("Export"))
        else:
            pass

        self.ui.buttonBox.accepted.connect(self._accept_export)
        self.ui.buttonBox.rejected.connect(self.reject)

    def get_device_type(self) -> DeviceType:
        """Return the accepted template device classification.

        :return: Accepted device type, or ``NoDevice`` for a generic component.
        """
        return self._device_type

    def get_comment(self) -> str:
        """Return the accepted optional template description.

        :return: User-provided comment without surrounding whitespace.
        """
        return self._comment

    def _populate_device_types(
            self,
            block: Block,
            preferred_device_type: DeviceType,
    ) -> None:
        """Populate device choices permitted by the block's typed boundary.

        :param block: Packaged symbolic root to classify.
        :param preferred_device_type: Device family to select when available.
        :return: None.
        """
        category: DynamicTemplateCategory = classify_dynamic_template_block(block=block)
        self.ui.deviceTypeComboBox.addItem(self.tr("Non-device"), DeviceType.NoDevice)
        if category is DynamicTemplateCategory.DEVICE:
            device_type: DeviceType
            for device_type in self._SUPPORTED_DEVICE_TYPES:
                self.ui.deviceTypeComboBox.addItem(device_type.value, device_type)
        else:
            # Components have no network boundary, so exposing physical types
            # would create templates that a device editor cannot bind correctly.
            self.ui.deviceTypeComboBox.setToolTip(
                self.tr(
                    "This symbolic block has no physical-device boundary and will "
                    "remain available from the dynamic library.",
                ),
            )

        preferred_index: int = self.ui.deviceTypeComboBox.findData(preferred_device_type)
        if preferred_index >= 0:
            self.ui.deviceTypeComboBox.setCurrentIndex(preferred_index)
        else:
            self.ui.deviceTypeComboBox.setCurrentIndex(0)

    def _accept_export(self) -> None:
        """Capture widget values before the safe dialog lifecycle removes them.

        :return: None.
        """
        selected_data: DeviceType | None = self.ui.deviceTypeComboBox.currentData()
        if isinstance(selected_data, DeviceType):
            self._device_type = selected_data
        else:
            # The combo is populated exclusively with DeviceType values; this
            # fallback keeps the exported template valid if Qt returns no data.
            self._device_type = DeviceType.NoDevice
        self._comment = self.ui.commentPlainTextEdit.toPlainText().strip()
        self.accept()

# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'user_symbolic_template_export_dialog.ui'
##
## Created by: Qt User Interface Compiler version 6.11.0
##
## WARNING! All changes made in this file will be lost when recompiling UI file!
################################################################################

from PySide6.QtCore import QCoreApplication, QMetaObject, QRect, Qt
from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QLabel,
    QPlainTextEdit,
    QVBoxLayout,
)


class Ui_UserSymbolicTemplateExportDialog:
    """Build the widgets defined by the symbolic-template export UI file."""

    __slots__ = (
        "buttonBox",
        "commentLabel",
        "commentPlainTextEdit",
        "deviceTypeComboBox",
        "deviceTypeLabel",
        "formLayout",
        "verticalLayout",
    )

    def setupUi(self, dialog: QDialog) -> None:
        """Create and lay out the symbolic-template export widgets.

        :param dialog: Dialog receiving the generated widgets.
        :return: None.
        """
        if not dialog.objectName():
            dialog.setObjectName("UserSymbolicTemplateExportDialog")
        else:
            pass
        dialog.resize(520, 260)
        self.verticalLayout: QVBoxLayout = QVBoxLayout(dialog)
        self.verticalLayout.setObjectName("verticalLayout")
        self.formLayout: QFormLayout = QFormLayout()
        self.formLayout.setObjectName("formLayout")
        self.deviceTypeLabel: QLabel = QLabel(dialog)
        self.deviceTypeLabel.setObjectName("deviceTypeLabel")
        self.formLayout.setWidget(
            0,
            QFormLayout.ItemRole.LabelRole,
            self.deviceTypeLabel,
        )
        self.deviceTypeComboBox: QComboBox = QComboBox(dialog)
        self.deviceTypeComboBox.setObjectName("deviceTypeComboBox")
        self.formLayout.setWidget(
            0,
            QFormLayout.ItemRole.FieldRole,
            self.deviceTypeComboBox,
        )
        self.commentLabel: QLabel = QLabel(dialog)
        self.commentLabel.setObjectName("commentLabel")
        self.formLayout.setWidget(
            1,
            QFormLayout.ItemRole.LabelRole,
            self.commentLabel,
        )
        self.commentPlainTextEdit: QPlainTextEdit = QPlainTextEdit(dialog)
        self.commentPlainTextEdit.setObjectName("commentPlainTextEdit")
        self.formLayout.setWidget(
            1,
            QFormLayout.ItemRole.FieldRole,
            self.commentPlainTextEdit,
        )
        self.verticalLayout.addLayout(self.formLayout)
        self.buttonBox: QDialogButtonBox = QDialogButtonBox(dialog)
        self.buttonBox.setObjectName("buttonBox")
        self.buttonBox.setOrientation(Qt.Orientation.Horizontal)
        self.buttonBox.setStandardButtons(
            QDialogButtonBox.StandardButton.Cancel
            | QDialogButtonBox.StandardButton.Ok,
        )
        self.verticalLayout.addWidget(self.buttonBox)

        self.retranslateUi(dialog)
        QMetaObject.connectSlotsByName(dialog)

    def retranslateUi(self, dialog: QDialog) -> None:
        """Apply translatable text from the equivalent UI file.

        :param dialog: Dialog whose widgets receive translated text.
        :return: None.
        """
        dialog.setWindowTitle(
            QCoreApplication.translate(
                "UserSymbolicTemplateExportDialog",
                "Export Symbolic Template",
                None,
            ),
        )
        self.deviceTypeLabel.setText(
            QCoreApplication.translate(
                "UserSymbolicTemplateExportDialog",
                "Device type",
                None,
            ),
        )
        self.deviceTypeComboBox.setToolTip(
            QCoreApplication.translate(
                "UserSymbolicTemplateExportDialog",
                "Non-device templates remain available from the dynamic library. "
                "A device type also makes the template available to compatible "
                "device template selectors.",
                None,
            ),
        )
        self.commentLabel.setText(
            QCoreApplication.translate(
                "UserSymbolicTemplateExportDialog",
                "Comment",
                None,
            ),
        )
        self.commentPlainTextEdit.setPlaceholderText(
            QCoreApplication.translate(
                "UserSymbolicTemplateExportDialog",
                "Optional description of the symbolic template",
                None,
            ),
        )

# End of generated UI definition.

# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'symbolic_block_template_editor.ui'
##
## Created by: Qt User Interface Compiler version 6.11.0
##
## WARNING! All changes made in this file will be lost when recompiling UI file!
################################################################################

from PySide6.QtCore import QCoreApplication, QMetaObject, Qt
from PySide6.QtWidgets import (
    QAbstractItemView,
    QDialog,
    QDialogButtonBox,
    QGridLayout,
    QGroupBox,
    QLabel,
    QLineEdit,
    QPushButton,
    QSizePolicy,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
)


class Ui_SymbolicBlockTemplateEditor:
    """Build the widgets defined by the symbolic-template import UI file."""

    __slots__ = (
        "browsePushButton",
        "buttonBox",
        "fileLabel",
        "sourceGridLayout",
        "sourceGroupBox",
        "sourcePathLineEdit",
        "sourceTypeLabel",
        "sourceTypeValueLabel",
        "statusLabel",
        "templatesTableWidget",
        "verticalLayout",
    )

    def setupUi(self, dialog: QDialog) -> None:
        """Create and lay out the symbolic-template import widgets.

        :param dialog: Dialog receiving the generated widgets.
        :return: None.
        """
        if not dialog.objectName():
            dialog.setObjectName("SymbolicBlockTemplateEditor")
        else:
            pass
        dialog.resize(880, 520)
        self.verticalLayout: QVBoxLayout = QVBoxLayout(dialog)
        self.verticalLayout.setObjectName("verticalLayout")
        self.sourceGroupBox: QGroupBox = QGroupBox(dialog)
        self.sourceGroupBox.setObjectName("sourceGroupBox")
        source_group_size_policy: QSizePolicy = QSizePolicy(
            QSizePolicy.Policy.Preferred,
            QSizePolicy.Policy.Maximum,
        )
        source_group_size_policy.setHorizontalStretch(0)
        source_group_size_policy.setVerticalStretch(0)
        source_group_size_policy.setHeightForWidth(
            self.sourceGroupBox.sizePolicy().hasHeightForWidth(),
        )
        self.sourceGroupBox.setSizePolicy(source_group_size_policy)
        self.sourceGridLayout: QGridLayout = QGridLayout(self.sourceGroupBox)
        self.sourceGridLayout.setObjectName("sourceGridLayout")
        self.fileLabel: QLabel = QLabel(self.sourceGroupBox)
        self.fileLabel.setObjectName("fileLabel")
        self.sourceGridLayout.addWidget(self.fileLabel, 0, 0, 1, 1)
        self.sourcePathLineEdit: QLineEdit = QLineEdit(self.sourceGroupBox)
        self.sourcePathLineEdit.setObjectName("sourcePathLineEdit")
        self.sourcePathLineEdit.setReadOnly(True)
        self.sourceGridLayout.addWidget(self.sourcePathLineEdit, 0, 1, 1, 1)
        self.browsePushButton: QPushButton = QPushButton(self.sourceGroupBox)
        self.browsePushButton.setObjectName("browsePushButton")
        self.sourceGridLayout.addWidget(self.browsePushButton, 0, 2, 1, 1)
        self.sourceTypeLabel: QLabel = QLabel(self.sourceGroupBox)
        self.sourceTypeLabel.setObjectName("sourceTypeLabel")
        self.sourceGridLayout.addWidget(self.sourceTypeLabel, 1, 0, 1, 1)
        self.sourceTypeValueLabel: QLabel = QLabel(self.sourceGroupBox)
        self.sourceTypeValueLabel.setObjectName("sourceTypeValueLabel")
        self.sourceGridLayout.addWidget(self.sourceTypeValueLabel, 1, 1, 1, 1)
        self.verticalLayout.addWidget(self.sourceGroupBox)
        self.templatesTableWidget: QTableWidget = QTableWidget(dialog)
        if self.templatesTableWidget.columnCount() < 4:
            self.templatesTableWidget.setColumnCount(4)
        else:
            pass
        self.templatesTableWidget.setHorizontalHeaderItem(0, QTableWidgetItem())
        self.templatesTableWidget.setHorizontalHeaderItem(1, QTableWidgetItem())
        self.templatesTableWidget.setHorizontalHeaderItem(2, QTableWidgetItem())
        self.templatesTableWidget.setHorizontalHeaderItem(3, QTableWidgetItem())
        self.templatesTableWidget.setObjectName("templatesTableWidget")
        self.templatesTableWidget.setAlternatingRowColors(True)
        self.templatesTableWidget.setSelectionMode(
            QAbstractItemView.SelectionMode.SingleSelection,
        )
        self.templatesTableWidget.setEditTriggers(
            QAbstractItemView.EditTrigger.DoubleClicked
            | QAbstractItemView.EditTrigger.EditKeyPressed
            | QAbstractItemView.EditTrigger.SelectedClicked,
        )
        self.verticalLayout.addWidget(self.templatesTableWidget)
        self.statusLabel: QLabel = QLabel(dialog)
        self.statusLabel.setObjectName("statusLabel")
        self.statusLabel.setWordWrap(True)
        self.verticalLayout.addWidget(self.statusLabel)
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
                "SymbolicBlockTemplateEditor",
                "Symbolic Block Template Editor",
                None,
            ),
        )
        self.sourceGroupBox.setTitle(
            QCoreApplication.translate(
                "SymbolicBlockTemplateEditor",
                "Import source",
                None,
            ),
        )
        self.fileLabel.setText(
            QCoreApplication.translate("SymbolicBlockTemplateEditor", "File", None),
        )
        self.browsePushButton.setText(
            QCoreApplication.translate("SymbolicBlockTemplateEditor", "Browse...", None),
        )
        self.sourceTypeLabel.setText(
            QCoreApplication.translate("SymbolicBlockTemplateEditor", "Source type", None),
        )
        self.sourceTypeValueLabel.setText(
            QCoreApplication.translate(
                "SymbolicBlockTemplateEditor",
                "No file selected",
                None,
            ),
        )
        self.templatesTableWidget.horizontalHeaderItem(0).setText(
            QCoreApplication.translate("SymbolicBlockTemplateEditor", "Domain", None),
        )
        self.templatesTableWidget.horizontalHeaderItem(1).setText(
            QCoreApplication.translate("SymbolicBlockTemplateEditor", "Name", None),
        )
        self.templatesTableWidget.horizontalHeaderItem(2).setText(
            QCoreApplication.translate("SymbolicBlockTemplateEditor", "Device type", None),
        )
        self.templatesTableWidget.horizontalHeaderItem(3).setText(
            QCoreApplication.translate("SymbolicBlockTemplateEditor", "Comment", None),
        )
        self.statusLabel.setText("")

# End of generated UI definition.

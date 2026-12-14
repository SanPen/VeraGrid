# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'dgs_import_gui.ui'
##
## Created by: Qt User Interface Compiler version 6.11.0
##
## WARNING! All changes made in this file will be lost when recompiling UI file!
################################################################################

from PySide6.QtCore import (QCoreApplication, QDate, QDateTime, QLocale,
    QMetaObject, QObject, QPoint, QRect,
    QSize, QTime, QUrl, Qt)
from PySide6.QtGui import (QBrush, QColor, QConicalGradient, QCursor,
    QFont, QFontDatabase, QGradient, QIcon,
    QImage, QKeySequence, QLinearGradient, QPainter,
    QPalette, QPixmap, QRadialGradient, QTransform)
from PySide6.QtWidgets import (QApplication, QCheckBox, QComboBox, QDialog,
    QFormLayout, QFrame, QHBoxLayout, QLabel,
    QLineEdit, QPushButton, QSizePolicy, QSpacerItem,
    QVBoxLayout, QWidget)
from VeraGrid.Gui.Icons.icons_rc import *

class Ui_DgsImportDialog(object):
    def setupUi(self, DgsImportDialog):
        if not DgsImportDialog.objectName():
            DgsImportDialog.setObjectName(u"DgsImportDialog")
        DgsImportDialog.resize(380, 230)
        icon = QIcon()
        icon.addFile(u":/Icons/icons/pfdgs.png", QSize(), QIcon.Mode.Normal, QIcon.State.Off)
        DgsImportDialog.setWindowIcon(icon)
        self.verticalLayout = QVBoxLayout(DgsImportDialog)
        self.verticalLayout.setObjectName(u"verticalLayout")
        self.verticalLayout.setContentsMargins(16, 16, 16, 16)
        self.headerFrame = QFrame(DgsImportDialog)
        self.headerFrame.setObjectName(u"headerFrame")
        self.headerFrame.setFrameShape(QFrame.Shape.NoFrame)
        self.headerFrame.setMinimumSize(QSize(0, 24))
        self.headerFrame.setMaximumSize(QSize(16777215, 24))
        self.headerLayout = QHBoxLayout(self.headerFrame)
        self.headerLayout.setSpacing(6)
        self.headerLayout.setObjectName(u"headerLayout")
        self.headerLayout.setContentsMargins(0, 0, 0, 0)
        self.iconLabel = QLabel(self.headerFrame)
        self.iconLabel.setObjectName(u"iconLabel")
        self.iconLabel.setMaximumSize(QSize(24, 24))
        self.iconLabel.setPixmap(QPixmap(u":/Icons/icons/pfdgs.png"))
        self.iconLabel.setScaledContents(True)
        self.iconLabel.setMinimumSize(QSize(24, 24))

        self.headerLayout.addWidget(self.iconLabel)

        self.titleLabel = QLabel(self.headerFrame)
        self.titleLabel.setObjectName(u"titleLabel")
        self.titleLabel.setAlignment(Qt.AlignmentFlag.AlignLeading|Qt.AlignmentFlag.AlignLeft|Qt.AlignmentFlag.AlignVCenter)
        font = QFont()
        font.setPointSize(13)
        font.setBold(True)
        self.titleLabel.setFont(font)

        self.headerLayout.addWidget(self.titleLabel)


        self.verticalLayout.addWidget(self.headerFrame)

        self.selectionFrame = QFrame(DgsImportDialog)
        self.selectionFrame.setObjectName(u"selectionFrame")
        self.selectionFrame.setFrameShape(QFrame.Shape.NoFrame)
        self.selectionLayout = QHBoxLayout(self.selectionFrame)
        self.selectionLayout.setObjectName(u"selectionLayout")
        self.fileLineEdit = QLineEdit(self.selectionFrame)
        self.fileLineEdit.setObjectName(u"fileLineEdit")
        self.fileLineEdit.setReadOnly(True)

        self.selectionLayout.addWidget(self.fileLineEdit)

        self.selectFileButton = QPushButton(self.selectionFrame)
        self.selectFileButton.setObjectName(u"selectFileButton")
        icon1 = QIcon()
        icon1.addFile(u":/Icons/icons/magnifying_glass.png", QSize(), QIcon.Mode.Normal, QIcon.State.Off)
        self.selectFileButton.setIcon(icon1)

        self.selectionLayout.addWidget(self.selectFileButton)


        self.verticalLayout.addWidget(self.selectionFrame)

        self.frame = QFrame(DgsImportDialog)
        self.frame.setObjectName(u"frame")
        self.frame.setFrameShape(QFrame.Shape.NoFrame)
        self.formLayout = QFormLayout(self.frame)
        self.formLayout.setObjectName(u"formLayout")
        self.dgsUseVscForInjectionsCheckBox = QCheckBox(self.frame)
        self.dgsUseVscForInjectionsCheckBox.setObjectName(u"dgsUseVscForInjectionsCheckBox")

        self.formLayout.setWidget(0, QFormLayout.ItemRole.SpanningRole, self.dgsUseVscForInjectionsCheckBox)

        self.dgsUseDynamicInformationCheckBox = QCheckBox(self.frame)
        self.dgsUseDynamicInformationCheckBox.setObjectName(u"dgsUseDynamicInformationCheckBox")

        self.formLayout.setWidget(1, QFormLayout.ItemRole.SpanningRole, self.dgsUseDynamicInformationCheckBox)

        self.dgsDynamicSimulationModeLabel = QLabel(self.frame)
        self.dgsDynamicSimulationModeLabel.setObjectName(u"dgsDynamicSimulationModeLabel")

        self.formLayout.setWidget(2, QFormLayout.ItemRole.LabelRole, self.dgsDynamicSimulationModeLabel)

        self.dgsDynamicSimulationModeComboBox = QComboBox(self.frame)
        self.dgsDynamicSimulationModeComboBox.setObjectName(u"dgsDynamicSimulationModeComboBox")

        self.formLayout.setWidget(2, QFormLayout.ItemRole.FieldRole, self.dgsDynamicSimulationModeComboBox)


        self.verticalLayout.addWidget(self.frame)

        self.verticalSpacer = QSpacerItem(20, 40, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding)

        self.verticalLayout.addItem(self.verticalSpacer)

        self.buttonFrame = QFrame(DgsImportDialog)
        self.buttonFrame.setObjectName(u"buttonFrame")
        self.buttonFrame.setFrameShape(QFrame.Shape.NoFrame)
        self.buttonLayout = QHBoxLayout(self.buttonFrame)
        self.buttonLayout.setObjectName(u"buttonLayout")
        self.horizontalSpacer = QSpacerItem(40, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.buttonLayout.addItem(self.horizontalSpacer)

        self.importButton = QPushButton(self.buttonFrame)
        self.importButton.setObjectName(u"importButton")
        icon2 = QIcon()
        icon2.addFile(u":/Icons/icons/import.png", QSize(), QIcon.Mode.Normal, QIcon.State.Off)
        self.importButton.setIcon(icon2)

        self.buttonLayout.addWidget(self.importButton)


        self.verticalLayout.addWidget(self.buttonFrame)


        self.retranslateUi(DgsImportDialog)

        QMetaObject.connectSlotsByName(DgsImportDialog)
    # setupUi

    def retranslateUi(self, DgsImportDialog):
        DgsImportDialog.setWindowTitle(QCoreApplication.translate("DgsImportDialog", u"DGS import", None))
        self.titleLabel.setText(QCoreApplication.translate("DgsImportDialog", u"PowerFactory DGS Import", None))
        self.fileLineEdit.setPlaceholderText(QCoreApplication.translate("DgsImportDialog", u"Select a DGS file...", None))
        self.selectFileButton.setText(QCoreApplication.translate("DgsImportDialog", u"Select file...", None))
        self.dgsUseVscForInjectionsCheckBox.setText(QCoreApplication.translate("DgsImportDialog", u"Use VSC model for controllable injections", None))
        self.dgsUseDynamicInformationCheckBox.setText(QCoreApplication.translate("DgsImportDialog", u"Use dynamic information (when available)", None))
        self.dgsDynamicSimulationModeLabel.setText(QCoreApplication.translate("DgsImportDialog", u"Dynamic simulation mode", None))
        self.importButton.setText(QCoreApplication.translate("DgsImportDialog", u"Import", None))
    # retranslateUi

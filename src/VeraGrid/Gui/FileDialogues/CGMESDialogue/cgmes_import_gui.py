# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'cgmes_import_gui.ui'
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
from PySide6.QtWidgets import (QAbstractItemView, QApplication, QCheckBox, QComboBox,
    QDialog, QFrame, QGridLayout, QHBoxLayout,
    QLabel, QLineEdit, QListView, QPushButton,
    QSizePolicy, QSpacerItem, QVBoxLayout, QWidget)
from VeraGrid.Gui.Icons.icons_rc import *

class Ui_CgmesImportDialog(object):
    def setupUi(self, CgmesImportDialog):
        if not CgmesImportDialog.objectName():
            CgmesImportDialog.setObjectName(u"CgmesImportDialog")
        CgmesImportDialog.resize(653, 589)
        icon = QIcon()
        icon.addFile(u":/Icons/icons/cgmes.png", QSize(), QIcon.Mode.Normal, QIcon.State.Off)
        CgmesImportDialog.setWindowIcon(icon)
        self.verticalLayout = QVBoxLayout(CgmesImportDialog)
        self.verticalLayout.setObjectName(u"verticalLayout")
        self.verticalLayout.setContentsMargins(16, 16, 16, 16)
        self.headerFrame = QFrame(CgmesImportDialog)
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
        self.iconLabel.setMinimumSize(QSize(24, 24))
        self.iconLabel.setMaximumSize(QSize(24, 24))
        self.iconLabel.setPixmap(QPixmap(u":/Icons/icons/cgmes.png"))
        self.iconLabel.setScaledContents(True)

        self.headerLayout.addWidget(self.iconLabel)

        self.titleLabel = QLabel(self.headerFrame)
        self.titleLabel.setObjectName(u"titleLabel")
        font = QFont()
        font.setPointSize(13)
        font.setBold(True)
        self.titleLabel.setFont(font)
        self.titleLabel.setAlignment(Qt.AlignmentFlag.AlignLeading|Qt.AlignmentFlag.AlignLeft|Qt.AlignmentFlag.AlignVCenter)

        self.headerLayout.addWidget(self.titleLabel)


        self.verticalLayout.addWidget(self.headerFrame)

        self.selectionFrame = QFrame(CgmesImportDialog)
        self.selectionFrame.setObjectName(u"selectionFrame")
        self.selectionFrame.setFrameShape(QFrame.Shape.NoFrame)
        self.fileSelectionLayout = QHBoxLayout(self.selectionFrame)
        self.fileSelectionLayout.setObjectName(u"fileSelectionLayout")
        self.filesLineEdit = QLineEdit(self.selectionFrame)
        self.filesLineEdit.setObjectName(u"filesLineEdit")
        self.filesLineEdit.setReadOnly(True)

        self.fileSelectionLayout.addWidget(self.filesLineEdit)

        self.selectFilesButton = QPushButton(self.selectionFrame)
        self.selectFilesButton.setObjectName(u"selectFilesButton")
        icon1 = QIcon()
        icon1.addFile(u":/Icons/icons/magnifying_glass.png", QSize(), QIcon.Mode.Normal, QIcon.State.Off)
        self.selectFilesButton.setIcon(icon1)

        self.fileSelectionLayout.addWidget(self.selectFilesButton)

        self.clearFilesButton = QPushButton(self.selectionFrame)
        self.clearFilesButton.setObjectName(u"clearFilesButton")
        icon2 = QIcon()
        icon2.addFile(u":/Icons/icons/line_edit_clear_gray.png", QSize(), QIcon.Mode.Normal, QIcon.State.Off)
        self.clearFilesButton.setIcon(icon2)

        self.fileSelectionLayout.addWidget(self.clearFilesButton)


        self.verticalLayout.addWidget(self.selectionFrame)

        self.listView = QListView(CgmesImportDialog)
        self.listView.setObjectName(u"listView")
        self.listView.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.listView.setAcceptDrops(True)
        self.listView.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)

        self.verticalLayout.addWidget(self.listView)

        self.frame = QFrame(CgmesImportDialog)
        self.frame.setObjectName(u"frame")
        self.frame.setFrameShape(QFrame.Shape.NoFrame)
        self.gridLayout = QGridLayout(self.frame)
        self.gridLayout.setObjectName(u"gridLayout")
        self.recoveryLabel = QLabel(self.frame)
        self.recoveryLabel.setObjectName(u"recoveryLabel")

        self.gridLayout.addWidget(self.recoveryLabel, 0, 2, 1, 1)

        self.topologyLabel = QLabel(self.frame)
        self.topologyLabel.setObjectName(u"topologyLabel")

        self.gridLayout.addWidget(self.topologyLabel, 0, 1, 1, 1)

        self.versionLabel = QLabel(self.frame)
        self.versionLabel.setObjectName(u"versionLabel")

        self.gridLayout.addWidget(self.versionLabel, 0, 0, 1, 1)

        self.cgmesRecoveryComboBox = QComboBox(self.frame)
        self.cgmesRecoveryComboBox.setObjectName(u"cgmesRecoveryComboBox")

        self.gridLayout.addWidget(self.cgmesRecoveryComboBox, 1, 2, 1, 1)

        self.cgmesVersionComboBox = QComboBox(self.frame)
        self.cgmesVersionComboBox.setObjectName(u"cgmesVersionComboBox")

        self.gridLayout.addWidget(self.cgmesVersionComboBox, 1, 0, 1, 1)

        self.cgmesTopologyComboBox = QComboBox(self.frame)
        self.cgmesTopologyComboBox.setObjectName(u"cgmesTopologyComboBox")

        self.gridLayout.addWidget(self.cgmesTopologyComboBox, 1, 1, 1, 1)

        self.horizontalSpacer_2 = QSpacerItem(40, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.gridLayout.addItem(self.horizontalSpacer_2, 1, 3, 1, 1)

        self.cgmesMapAreasLikeRawCheckBox = QCheckBox(self.frame)
        self.cgmesMapAreasLikeRawCheckBox.setObjectName(u"cgmesMapAreasLikeRawCheckBox")

        self.gridLayout.addWidget(self.cgmesMapAreasLikeRawCheckBox, 4, 0, 1, 4)

        self.cgmesTryMapDcToHvdcCheckBox = QCheckBox(self.frame)
        self.cgmesTryMapDcToHvdcCheckBox.setObjectName(u"cgmesTryMapDcToHvdcCheckBox")

        self.gridLayout.addWidget(self.cgmesTryMapDcToHvdcCheckBox, 5, 0, 1, 4)

        self.cgmesCreateBusbarPerCnCheckBox = QCheckBox(self.frame)
        self.cgmesCreateBusbarPerCnCheckBox.setObjectName(u"cgmesCreateBusbarPerCnCheckBox")

        self.gridLayout.addWidget(self.cgmesCreateBusbarPerCnCheckBox, 6, 0, 1, 4)


        self.verticalLayout.addWidget(self.frame)

        self.verticalSpacer = QSpacerItem(20, 40, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding)

        self.verticalLayout.addItem(self.verticalSpacer)

        self.buttonFrame = QFrame(CgmesImportDialog)
        self.buttonFrame.setObjectName(u"buttonFrame")
        self.buttonFrame.setFrameShape(QFrame.Shape.NoFrame)
        self.buttonLayout = QHBoxLayout(self.buttonFrame)
        self.buttonLayout.setObjectName(u"buttonLayout")
        self.openCgmesDataButton = QPushButton(self.buttonFrame)
        self.openCgmesDataButton.setObjectName(u"openCgmesDataButton")
        self.openCgmesDataButton.setIcon(icon)

        self.buttonLayout.addWidget(self.openCgmesDataButton)

        self.horizontalSpacer = QSpacerItem(40, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.buttonLayout.addItem(self.horizontalSpacer)

        self.importButton = QPushButton(self.buttonFrame)
        self.importButton.setObjectName(u"importButton")
        icon3 = QIcon()
        icon3.addFile(u":/Icons/icons/import.png", QSize(), QIcon.Mode.Normal, QIcon.State.Off)
        self.importButton.setIcon(icon3)

        self.buttonLayout.addWidget(self.importButton)


        self.verticalLayout.addWidget(self.buttonFrame)


        self.retranslateUi(CgmesImportDialog)

        QMetaObject.connectSlotsByName(CgmesImportDialog)
    # setupUi

    def retranslateUi(self, CgmesImportDialog):
        CgmesImportDialog.setWindowTitle(QCoreApplication.translate("CgmesImportDialog", u"CGMES Import", None))
        self.titleLabel.setText(QCoreApplication.translate("CgmesImportDialog", u"CGMES Import", None))
        self.filesLineEdit.setPlaceholderText(QCoreApplication.translate("CgmesImportDialog", u"Select CGMES files...", None))
        self.selectFilesButton.setText(QCoreApplication.translate("CgmesImportDialog", u"Add files...", None))
        self.clearFilesButton.setText(QCoreApplication.translate("CgmesImportDialog", u"Clear", None))
        self.recoveryLabel.setText(QCoreApplication.translate("CgmesImportDialog", u"Recovery Mode", None))
        self.topologyLabel.setText(QCoreApplication.translate("CgmesImportDialog", u"Topology Mode", None))
        self.versionLabel.setText(QCoreApplication.translate("CgmesImportDialog", u"CGMES Version", None))
        self.cgmesMapAreasLikeRawCheckBox.setText(QCoreApplication.translate("CgmesImportDialog", u"Map areas like RAW (Region\u2192Area, SubRegion\u2192Zone)", None))
        self.cgmesTryMapDcToHvdcCheckBox.setText(QCoreApplication.translate("CgmesImportDialog", u"Try mapping DC network to HVDC line devices", None))
        self.cgmesCreateBusbarPerCnCheckBox.setText(QCoreApplication.translate("CgmesImportDialog", u"Create one busbar section per connectivity node", None))
        self.openCgmesDataButton.setText(QCoreApplication.translate("CgmesImportDialog", u"View", None))
        self.importButton.setText(QCoreApplication.translate("CgmesImportDialog", u"Import", None))
    # retranslateUi

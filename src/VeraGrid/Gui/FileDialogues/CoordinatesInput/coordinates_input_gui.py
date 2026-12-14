# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'coordinates_input_gui.ui'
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
    QFrame, QGridLayout, QHBoxLayout, QHeaderView,
    QLabel, QPushButton, QRadioButton, QSizePolicy,
    QSpacerItem, QSplitter, QTableView, QVBoxLayout,
    QWidget)
from VeraGrid.Gui.Icons.icons_rc import *

class Ui_Dialog(object):
    def setupUi(self, Dialog):
        if not Dialog.objectName():
            Dialog.setObjectName(u"Dialog")
        Dialog.resize(999, 491)
        icon = QIcon()
        icon.addFile(u":/Icons/icons/import_osm_power.png", QSize(), QIcon.Mode.Normal, QIcon.State.Off)
        Dialog.setWindowIcon(icon)
        self.verticalLayout = QVBoxLayout(Dialog)
        self.verticalLayout.setObjectName(u"verticalLayout")
        self.verticalLayout.setContentsMargins(16, 16, 16, 16)
        self.headerFrame = QFrame(Dialog)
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
        self.iconLabel.setPixmap(QPixmap(u":/Icons/icons/import_osm_power.png"))
        self.iconLabel.setScaledContents(True)
        self.iconLabel.setMinimumSize(QSize(24, 24))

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

        self.splitter = QSplitter(Dialog)
        self.splitter.setObjectName(u"splitter")
        sizePolicy = QSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        sizePolicy.setHorizontalStretch(0)
        sizePolicy.setVerticalStretch(0)
        sizePolicy.setHeightForWidth(self.splitter.sizePolicy().hasHeightForWidth())
        self.splitter.setSizePolicy(sizePolicy)
        self.splitter.setOrientation(Qt.Orientation.Horizontal)
        self.frame_4 = QFrame(self.splitter)
        self.frame_4.setObjectName(u"frame_4")
        self.frame_4.setFrameShape(QFrame.Shape.NoFrame)
        self.frame_4.setFrameShadow(QFrame.Shadow.Raised)
        self.verticalLayout_2 = QVBoxLayout(self.frame_4)
        self.verticalLayout_2.setObjectName(u"verticalLayout_2")
        self.verticalLayout_2.setContentsMargins(0, 0, 0, 0)
        self.frame_2 = QFrame(self.frame_4)
        self.frame_2.setObjectName(u"frame_2")
        self.frame_2.setFrameShape(QFrame.Shape.NoFrame)
        self.frame_2.setFrameShadow(QFrame.Shadow.Raised)
        self.gridLayout_2 = QGridLayout(self.frame_2)
        self.gridLayout_2.setObjectName(u"gridLayout_2")
        self.gridLayout_2.setVerticalSpacing(2)
        self.gridLayout_2.setContentsMargins(-1, 0, -1, 0)
        self.objectTypeComboBox = QComboBox(self.frame_2)
        self.objectTypeComboBox.addItem("")
        self.objectTypeComboBox.addItem("")
        self.objectTypeComboBox.addItem("")
        self.objectTypeComboBox.setObjectName(u"objectTypeComboBox")

        self.gridLayout_2.addWidget(self.objectTypeComboBox, 1, 1, 1, 2)

        self.label_4 = QLabel(self.frame_2)
        self.label_4.setObjectName(u"label_4")

        self.gridLayout_2.addWidget(self.label_4, 7, 0, 1, 1)

        self.xComboBox = QComboBox(self.frame_2)
        self.xComboBox.setObjectName(u"xComboBox")

        self.gridLayout_2.addWidget(self.xComboBox, 10, 1, 1, 2)

        self.codeRadioButton = QRadioButton(self.frame_2)
        self.codeRadioButton.setObjectName(u"codeRadioButton")

        self.gridLayout_2.addWidget(self.codeRadioButton, 6, 0, 1, 1)

        self.yComboBox = QComboBox(self.frame_2)
        self.yComboBox.setObjectName(u"yComboBox")

        self.gridLayout_2.addWidget(self.yComboBox, 12, 1, 1, 2)

        self.objectTypeLabel = QLabel(self.frame_2)
        self.objectTypeLabel.setObjectName(u"objectTypeLabel")

        self.gridLayout_2.addWidget(self.objectTypeLabel, 1, 0, 1, 1)

        self.nameRadioButton = QRadioButton(self.frame_2)
        self.nameRadioButton.setObjectName(u"nameRadioButton")
        self.nameRadioButton.setChecked(True)

        self.gridLayout_2.addWidget(self.nameRadioButton, 5, 0, 1, 1)

        self.codeComboBox = QComboBox(self.frame_2)
        self.codeComboBox.setObjectName(u"codeComboBox")

        self.gridLayout_2.addWidget(self.codeComboBox, 6, 1, 1, 2)

        self.latitudeComboBox = QComboBox(self.frame_2)
        self.latitudeComboBox.setObjectName(u"latitudeComboBox")

        self.gridLayout_2.addWidget(self.latitudeComboBox, 14, 1, 1, 2)

        self.longitudeCheckBox = QCheckBox(self.frame_2)
        self.longitudeCheckBox.setObjectName(u"longitudeCheckBox")

        self.gridLayout_2.addWidget(self.longitudeCheckBox, 15, 0, 2, 1)

        self.longitudeComboBox = QComboBox(self.frame_2)
        self.longitudeComboBox.setObjectName(u"longitudeComboBox")

        self.gridLayout_2.addWidget(self.longitudeComboBox, 16, 1, 1, 2)

        self.propagateBusesCheckBox = QCheckBox(self.frame_2)
        self.propagateBusesCheckBox.setObjectName(u"propagateBusesCheckBox")

        self.gridLayout_2.addWidget(self.propagateBusesCheckBox, 17, 0, 1, 3)

        self.label_2 = QLabel(self.frame_2)
        self.label_2.setObjectName(u"label_2")

        self.gridLayout_2.addWidget(self.label_2, 3, 0, 1, 1)

        self.label_3 = QLabel(self.frame_2)
        self.label_3.setObjectName(u"label_3")

        self.gridLayout_2.addWidget(self.label_3, 4, 0, 1, 3)

        self.nameComboBox = QComboBox(self.frame_2)
        self.nameComboBox.setObjectName(u"nameComboBox")

        self.gridLayout_2.addWidget(self.nameComboBox, 5, 1, 1, 2)

        self.yCheckBox = QCheckBox(self.frame_2)
        self.yCheckBox.setObjectName(u"yCheckBox")

        self.gridLayout_2.addWidget(self.yCheckBox, 11, 0, 2, 1)

        self.label_5 = QLabel(self.frame_2)
        self.label_5.setObjectName(u"label_5")

        self.gridLayout_2.addWidget(self.label_5, 8, 0, 1, 3)

        self.latitudeCheckBox = QCheckBox(self.frame_2)
        self.latitudeCheckBox.setObjectName(u"latitudeCheckBox")

        self.gridLayout_2.addWidget(self.latitudeCheckBox, 13, 0, 2, 1)

        self.xCheckBox = QCheckBox(self.frame_2)
        self.xCheckBox.setObjectName(u"xCheckBox")

        self.gridLayout_2.addWidget(self.xCheckBox, 9, 0, 2, 1)

        self.verticalSpacer = QSpacerItem(20, 40, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding)

        self.gridLayout_2.addItem(self.verticalSpacer, 18, 0, 1, 3)


        self.verticalLayout_2.addWidget(self.frame_2)

        self.splitter.addWidget(self.frame_4)
        self.frame_6 = QFrame(self.splitter)
        self.frame_6.setObjectName(u"frame_6")
        self.frame_6.setFrameShape(QFrame.Shape.NoFrame)
        self.frame_6.setFrameShadow(QFrame.Shadow.Raised)
        self.verticalLayout_3 = QVBoxLayout(self.frame_6)
        self.verticalLayout_3.setSpacing(2)
        self.verticalLayout_3.setObjectName(u"verticalLayout_3")
        self.verticalLayout_3.setContentsMargins(0, 0, 0, 0)
        self.assignation_table = QTableView(self.frame_6)
        self.assignation_table.setObjectName(u"assignation_table")

        self.verticalLayout_3.addWidget(self.assignation_table)

        self.splitter.addWidget(self.frame_6)

        self.verticalLayout.addWidget(self.splitter)

        self.buttonFrame = QFrame(Dialog)
        self.buttonFrame.setObjectName(u"buttonFrame")
        self.buttonFrame.setFrameShape(QFrame.Shape.NoFrame)
        self.buttonLayout = QHBoxLayout(self.buttonFrame)
        self.buttonLayout.setObjectName(u"buttonLayout")
        self.buttonLayout.setContentsMargins(0, -1, 0, -1)
        self.open_button = QPushButton(self.buttonFrame)
        self.open_button.setObjectName(u"open_button")
        icon1 = QIcon()
        icon1.addFile(u":/Icons/icons/magnifying_glass.png", QSize(), QIcon.Mode.Normal, QIcon.State.Off)
        self.open_button.setIcon(icon1)

        self.buttonLayout.addWidget(self.open_button)

        self.refreshButton = QPushButton(self.buttonFrame)
        self.refreshButton.setObjectName(u"refreshButton")
        icon2 = QIcon()
        icon2.addFile(u":/Icons/icons/transform.png", QSize(), QIcon.Mode.Normal, QIcon.State.Off)
        self.refreshButton.setIcon(icon2)

        self.buttonLayout.addWidget(self.refreshButton)

        self.horizontalSpacer = QSpacerItem(40, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.buttonLayout.addItem(self.horizontalSpacer)

        self.acceptButton = QPushButton(self.buttonFrame)
        self.acceptButton.setObjectName(u"acceptButton")
        icon3 = QIcon()
        icon3.addFile(u":/Icons/icons/import.png", QSize(), QIcon.Mode.Normal, QIcon.State.Off)
        self.acceptButton.setIcon(icon3)

        self.buttonLayout.addWidget(self.acceptButton)


        self.verticalLayout.addWidget(self.buttonFrame)


        self.retranslateUi(Dialog)

        QMetaObject.connectSlotsByName(Dialog)
    # setupUi

    def retranslateUi(self, Dialog):
        Dialog.setWindowTitle(QCoreApplication.translate("Dialog", u"Coordinates import dialogue", None))
        self.titleLabel.setText(QCoreApplication.translate("Dialog", u"Bus Coordinates Import", None))
        self.objectTypeComboBox.setItemText(0, QCoreApplication.translate("Dialog", u"Buses", None))
        self.objectTypeComboBox.setItemText(1, QCoreApplication.translate("Dialog", u"Substations", None))
        self.objectTypeComboBox.setItemText(2, QCoreApplication.translate("Dialog", u"Injections", None))

        self.label_4.setText("")
        self.codeRadioButton.setText(QCoreApplication.translate("Dialog", u"Code", None))
        self.objectTypeLabel.setText(QCoreApplication.translate("Dialog", u"Target", None))
        self.nameRadioButton.setText(QCoreApplication.translate("Dialog", u"Name", None))
        self.longitudeCheckBox.setText(QCoreApplication.translate("Dialog", u"Bus longitude", None))
        self.propagateBusesCheckBox.setText(QCoreApplication.translate("Dialog", u"Also update associated buses latitude and longitude", None))
        self.label_2.setText("")
        self.label_3.setText(QCoreApplication.translate("Dialog", u"Match method:", None))
        self.yCheckBox.setText(QCoreApplication.translate("Dialog", u"Bus y position", None))
        self.label_5.setText(QCoreApplication.translate("Dialog", u"Assigning magnitudes", None))
        self.latitudeCheckBox.setText(QCoreApplication.translate("Dialog", u"Bus latitude", None))
        self.xCheckBox.setText(QCoreApplication.translate("Dialog", u"Bus x position", None))
        self.open_button.setText(QCoreApplication.translate("Dialog", u"Load file", None))
        self.refreshButton.setText(QCoreApplication.translate("Dialog", u"Match", None))
        self.acceptButton.setText(QCoreApplication.translate("Dialog", u"Import", None))
    # retranslateUi

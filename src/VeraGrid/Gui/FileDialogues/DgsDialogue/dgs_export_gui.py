# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'dgs_export_gui.ui'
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
from PySide6.QtWidgets import (QApplication, QComboBox, QDialog, QFormLayout,
    QFrame, QHBoxLayout, QLabel, QPushButton,
    QSizePolicy, QSlider, QSpacerItem, QVBoxLayout,
    QWidget)
from VeraGrid.Gui.Icons.icons_rc import *

class Ui_DgsExportDialog(object):
    def setupUi(self, DgsExportDialog):
        if not DgsExportDialog.objectName():
            DgsExportDialog.setObjectName(u"DgsExportDialog")
        DgsExportDialog.resize(396, 230)
        self.verticalLayout_2 = QVBoxLayout(DgsExportDialog)
        self.verticalLayout_2.setObjectName(u"verticalLayout_2")
        self.verticalLayout_2.setContentsMargins(16, 16, 16, 16)
        self.exportHeaderFrame = QFrame(DgsExportDialog)
        self.exportHeaderFrame.setObjectName(u"exportHeaderFrame")
        self.exportHeaderFrame.setFrameShape(QFrame.Shape.NoFrame)
        self.exportHeaderFrame.setMinimumSize(QSize(0, 24))
        self.exportHeaderFrame.setMaximumSize(QSize(16777215, 24))
        self.exportHeaderLayout = QHBoxLayout(self.exportHeaderFrame)
        self.exportHeaderLayout.setSpacing(6)
        self.exportHeaderLayout.setObjectName(u"exportHeaderLayout")
        self.exportHeaderLayout.setContentsMargins(0, 0, 0, 0)
        self.exportIconLabel = QLabel(self.exportHeaderFrame)
        self.exportIconLabel.setObjectName(u"exportIconLabel")
        self.exportIconLabel.setMinimumSize(QSize(24, 24))
        self.exportIconLabel.setMaximumSize(QSize(24, 24))
        self.exportIconLabel.setPixmap(QPixmap(u":/Icons/icons/pfdgs.png"))
        self.exportIconLabel.setScaledContents(True)

        self.exportHeaderLayout.addWidget(self.exportIconLabel)

        self.exportTitleLabel = QLabel(self.exportHeaderFrame)
        self.exportTitleLabel.setObjectName(u"exportTitleLabel")
        font = QFont()
        font.setPointSize(13)
        font.setBold(True)
        self.exportTitleLabel.setFont(font)
        self.exportTitleLabel.setAlignment(Qt.AlignmentFlag.AlignLeading|Qt.AlignmentFlag.AlignLeft|Qt.AlignmentFlag.AlignVCenter)

        self.exportHeaderLayout.addWidget(self.exportTitleLabel)


        self.verticalLayout_2.addWidget(self.exportHeaderFrame)

        self.frame_77 = QFrame(DgsExportDialog)
        self.frame_77.setObjectName(u"frame_77")
        self.frame_77.setMinimumSize(QSize(300, 0))
        self.frame_77.setFrameShape(QFrame.Shape.NoFrame)
        self.frame_77.setFrameShadow(QFrame.Shadow.Raised)
        self.formLayout = QFormLayout(self.frame_77)
        self.formLayout.setObjectName(u"formLayout")
        self.label_export_mode = QLabel(self.frame_77)
        self.label_export_mode.setObjectName(u"label_export_mode")

        self.formLayout.setWidget(0, QFormLayout.ItemRole.LabelRole, self.label_export_mode)

        self.dgs_export_mode_comboBox = QComboBox(self.frame_77)
        self.dgs_export_mode_comboBox.setObjectName(u"dgs_export_mode_comboBox")

        self.formLayout.setWidget(0, QFormLayout.ItemRole.FieldRole, self.dgs_export_mode_comboBox)

        self.label_time_slot = QLabel(self.frame_77)
        self.label_time_slot.setObjectName(u"label_time_slot")

        self.formLayout.setWidget(1, QFormLayout.ItemRole.LabelRole, self.label_time_slot)

        self.time_slot_slider = QSlider(self.frame_77)
        self.time_slot_slider.setObjectName(u"time_slot_slider")
        self.time_slot_slider.setMinimum(-1)
        self.time_slot_slider.setMaximum(-1)
        self.time_slot_slider.setOrientation(Qt.Orientation.Horizontal)

        self.formLayout.setWidget(1, QFormLayout.ItemRole.FieldRole, self.time_slot_slider)

        self.time_slot_label = QLabel(self.frame_77)
        self.time_slot_label.setObjectName(u"time_slot_label")

        self.formLayout.setWidget(2, QFormLayout.ItemRole.FieldRole, self.time_slot_label)

        self.verticalSpacer = QSpacerItem(20, 40, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding)

        self.formLayout.setItem(3, QFormLayout.ItemRole.FieldRole, self.verticalSpacer)


        self.verticalLayout_2.addWidget(self.frame_77)

        self.exportButtonFrame = QFrame(DgsExportDialog)
        self.exportButtonFrame.setObjectName(u"exportButtonFrame")
        self.exportButtonFrame.setFrameShape(QFrame.Shape.NoFrame)
        self.exportButtonLayout = QHBoxLayout(self.exportButtonFrame)
        self.exportButtonLayout.setObjectName(u"exportButtonLayout")
        self.exportButtonLayout.setContentsMargins(0, 0, 0, 0)
        self.exportButtonSpacer = QSpacerItem(40, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.exportButtonLayout.addItem(self.exportButtonSpacer)

        self.exportButton = QPushButton(self.exportButtonFrame)
        self.exportButton.setObjectName(u"exportButton")
        icon = QIcon()
        icon.addFile(u":/Icons/icons/savec.png", QSize(), QIcon.Mode.Normal, QIcon.State.Off)
        self.exportButton.setIcon(icon)

        self.exportButtonLayout.addWidget(self.exportButton)


        self.verticalLayout_2.addWidget(self.exportButtonFrame)


        self.retranslateUi(DgsExportDialog)

        QMetaObject.connectSlotsByName(DgsExportDialog)
    # setupUi

    def retranslateUi(self, DgsExportDialog):
        DgsExportDialog.setWindowTitle(QCoreApplication.translate("DgsExportDialog", u"DGS export", None))
        self.exportTitleLabel.setText(QCoreApplication.translate("DgsExportDialog", u"PowerFactory (DGS) Export", None))
        self.label_export_mode.setText(QCoreApplication.translate("DgsExportDialog", u"Export mode", None))
        self.label_time_slot.setText(QCoreApplication.translate("DgsExportDialog", u"Time slot", None))
        self.time_slot_label.setText(QCoreApplication.translate("DgsExportDialog", u"Snapshot", None))
        self.exportButton.setText(QCoreApplication.translate("DgsExportDialog", u"Export", None))
    # retranslateUi

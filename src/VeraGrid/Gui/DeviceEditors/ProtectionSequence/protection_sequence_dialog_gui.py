# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'protection_sequence_dialog_gui.ui'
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
    QDialog, QDoubleSpinBox, QHBoxLayout, QLabel,
    QListWidget, QListWidgetItem, QPushButton, QSizePolicy,
    QSpacerItem, QVBoxLayout, QWidget)
from VeraGrid.Gui.Icons.icons_rc import *

class Ui_ProtectionSequenceForm(object):
    def setupUi(self, ProtectionSequenceForm):
        if not ProtectionSequenceForm.objectName():
            ProtectionSequenceForm.setObjectName(u"ProtectionSequenceForm")
        ProtectionSequenceForm.resize(520, 360)
        icon = QIcon()
        icon.addFile(u":/Icons/icons/protection_sequence.png", QSize(), QIcon.Mode.Normal, QIcon.State.Off)
        ProtectionSequenceForm.setWindowIcon(icon)
        self.verticalLayout = QVBoxLayout(ProtectionSequenceForm)
        self.verticalLayout.setObjectName(u"verticalLayout")
        self.fault_label = QLabel(ProtectionSequenceForm)
        self.fault_label.setObjectName(u"fault_label")
        self.fault_label.setWordWrap(True)

        self.verticalLayout.addWidget(self.fault_label)

        self.faults = QComboBox(ProtectionSequenceForm)
        self.faults.setObjectName(u"faults")

        self.verticalLayout.addWidget(self.faults)

        self.clearing = QHBoxLayout()
        self.clearing.setObjectName(u"clearing")
        self.temporary_fault = QCheckBox(ProtectionSequenceForm)
        self.temporary_fault.setObjectName(u"temporary_fault")

        self.clearing.addWidget(self.temporary_fault)

        self.clearing_time = QDoubleSpinBox(ProtectionSequenceForm)
        self.clearing_time.setObjectName(u"clearing_time")
        self.clearing_time.setDecimals(3)
        self.clearing_time.setMaximum(86400.000000000000000)
        self.clearing_time.setValue(1.000000000000000)
        self.clearing_time.setEnabled(False)

        self.clearing.addWidget(self.clearing_time)


        self.verticalLayout.addLayout(self.clearing)

        self.devices = QListWidget(ProtectionSequenceForm)
        self.devices.setObjectName(u"devices")
        self.devices.setSelectionMode(QAbstractItemView.SelectionMode.MultiSelection)

        self.verticalLayout.addWidget(self.devices)

        self.message = QLabel(ProtectionSequenceForm)
        self.message.setObjectName(u"message")
        self.message.setWordWrap(True)

        self.verticalLayout.addWidget(self.message)

        self.accept_layout = QHBoxLayout()
        self.accept_layout.setObjectName(u"accept_layout")
        self.accept_spacer = QSpacerItem(40, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.accept_layout.addItem(self.accept_spacer)

        self.acceptButton = QPushButton(ProtectionSequenceForm)
        self.acceptButton.setObjectName(u"acceptButton")
        icon1 = QIcon()
        icon1.addFile(u":/Icons/icons/accept.png", QSize(), QIcon.Mode.Normal, QIcon.State.Off)
        self.acceptButton.setIcon(icon1)

        self.accept_layout.addWidget(self.acceptButton)


        self.verticalLayout.addLayout(self.accept_layout)


        self.retranslateUi(ProtectionSequenceForm)

        QMetaObject.connectSlotsByName(ProtectionSequenceForm)
    # setupUi

    def retranslateUi(self, ProtectionSequenceForm):
        ProtectionSequenceForm.setWindowTitle(QCoreApplication.translate("ProtectionSequenceForm", u"Protection operation sequence", None))
        self.fault_label.setText(QCoreApplication.translate("ProtectionSequenceForm", u"Fault", None))
        self.temporary_fault.setText(QCoreApplication.translate("ProtectionSequenceForm", u"Fault disappears at", None))
        self.clearing_time.setSuffix(QCoreApplication.translate("ProtectionSequenceForm", u" s", None))
#if QT_CONFIG(tooltip)
        self.devices.setToolTip(QCoreApplication.translate("ProtectionSequenceForm", u"Select relays, reclosers, or fuses to simulate", None))
#endif // QT_CONFIG(tooltip)
        self.message.setText("")
#if QT_CONFIG(tooltip)
        self.acceptButton.setToolTip(QCoreApplication.translate("ProtectionSequenceForm", u"Run protection operation sequence", None))
#endif // QT_CONFIG(tooltip)
        self.acceptButton.setText("")
    # retranslateUi

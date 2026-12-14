# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'protection_coordination_dialog_gui.ui'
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
from PySide6.QtWidgets import (QApplication, QComboBox, QDialog, QDoubleSpinBox,
    QFormLayout, QHBoxLayout, QLabel, QListWidget,
    QListWidgetItem, QPushButton, QSizePolicy, QSpacerItem,
    QVBoxLayout, QWidget)
from VeraGrid.Gui.Icons.icons_rc import *

class Ui_ProtectionCoordinationForm(object):
    def setupUi(self, ProtectionCoordinationForm):
        if not ProtectionCoordinationForm.objectName():
            ProtectionCoordinationForm.setObjectName(u"ProtectionCoordinationForm")
        ProtectionCoordinationForm.resize(697, 553)
        icon = QIcon()
        icon.addFile(u":/Icons/icons/protection_coordination.png", QSize(), QIcon.Mode.Normal, QIcon.State.Off)
        ProtectionCoordinationForm.setWindowIcon(icon)
        self.verticalLayout = QVBoxLayout(ProtectionCoordinationForm)
        self.verticalLayout.setObjectName(u"verticalLayout")
        self.formLayout = QFormLayout()
        self.formLayout.setObjectName(u"formLayout")
        self.primary_label = QLabel(ProtectionCoordinationForm)
        self.primary_label.setObjectName(u"primary_label")
        self.primary_label.setWordWrap(True)

        self.formLayout.setWidget(0, QFormLayout.ItemRole.LabelRole, self.primary_label)

        self.primary = QComboBox(ProtectionCoordinationForm)
        self.primary.setObjectName(u"primary")

        self.formLayout.setWidget(0, QFormLayout.ItemRole.FieldRole, self.primary)

        self.backup_label = QLabel(ProtectionCoordinationForm)
        self.backup_label.setObjectName(u"backup_label")
        self.backup_label.setWordWrap(True)

        self.formLayout.setWidget(1, QFormLayout.ItemRole.LabelRole, self.backup_label)

        self.backup = QComboBox(ProtectionCoordinationForm)
        self.backup.setObjectName(u"backup")

        self.formLayout.setWidget(1, QFormLayout.ItemRole.FieldRole, self.backup)

        self.margin_label = QLabel(ProtectionCoordinationForm)
        self.margin_label.setObjectName(u"margin_label")
        self.margin_label.setWordWrap(True)

        self.formLayout.setWidget(2, QFormLayout.ItemRole.LabelRole, self.margin_label)

        self.margin = QDoubleSpinBox(ProtectionCoordinationForm)
        self.margin.setObjectName(u"margin")
        self.margin.setDecimals(3)
        self.margin.setMaximum(1000.000000000000000)
        self.margin.setValue(0.300000000000000)

        self.formLayout.setWidget(2, QFormLayout.ItemRole.FieldRole, self.margin)


        self.verticalLayout.addLayout(self.formLayout)

        self.pair_list = QListWidget(ProtectionCoordinationForm)
        self.pair_list.setObjectName(u"pair_list")

        self.verticalLayout.addWidget(self.pair_list)

        self.buttons = QHBoxLayout()
        self.buttons.setObjectName(u"buttons")
        self.add_button = QPushButton(ProtectionCoordinationForm)
        self.add_button.setObjectName(u"add_button")
        icon1 = QIcon()
        icon1.addFile(u":/Icons/icons/plus.png", QSize(), QIcon.Mode.Normal, QIcon.State.Off)
        self.add_button.setIcon(icon1)

        self.buttons.addWidget(self.add_button)

        self.update_button = QPushButton(ProtectionCoordinationForm)
        self.update_button.setObjectName(u"update_button")
        icon2 = QIcon()
        icon2.addFile(u":/Icons/icons/redo.png", QSize(), QIcon.Mode.Normal, QIcon.State.Off)
        self.update_button.setIcon(icon2)

        self.buttons.addWidget(self.update_button)

        self.remove_button = QPushButton(ProtectionCoordinationForm)
        self.remove_button.setObjectName(u"remove_button")
        icon3 = QIcon()
        icon3.addFile(u":/Icons/icons/delete3.png", QSize(), QIcon.Mode.Normal, QIcon.State.Off)
        self.remove_button.setIcon(icon3)

        self.buttons.addWidget(self.remove_button)

        self.message = QLabel(ProtectionCoordinationForm)
        self.message.setObjectName(u"message")
        self.message.setWordWrap(True)

        self.buttons.addWidget(self.message)

        self.horizontalSpacer_2 = QSpacerItem(40, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.buttons.addItem(self.horizontalSpacer_2)

        self.plot_button = QPushButton(ProtectionCoordinationForm)
        self.plot_button.setObjectName(u"plot_button")
        icon4 = QIcon()
        icon4.addFile(u":/Icons/icons/protection_current_curve.png", QSize(), QIcon.Mode.Normal, QIcon.State.Off)
        self.plot_button.setIcon(icon4)

        self.buttons.addWidget(self.plot_button)

        self.voltage_plot_button = QPushButton(ProtectionCoordinationForm)
        self.voltage_plot_button.setObjectName(u"voltage_plot_button")
        icon5 = QIcon()
        icon5.addFile(u":/Icons/icons/protection_voltage_curve.png", QSize(), QIcon.Mode.Normal, QIcon.State.Off)
        self.voltage_plot_button.setIcon(icon5)

        self.buttons.addWidget(self.voltage_plot_button)

        self.directional_plot_button = QPushButton(ProtectionCoordinationForm)
        self.directional_plot_button.setObjectName(u"directional_plot_button")
        icon6 = QIcon()
        icon6.addFile(u":/Icons/icons/protection_directional.png", QSize(), QIcon.Mode.Normal, QIcon.State.Off)
        self.directional_plot_button.setIcon(icon6)

        self.buttons.addWidget(self.directional_plot_button)

        self.distance_plot_button = QPushButton(ProtectionCoordinationForm)
        self.distance_plot_button.setObjectName(u"distance_plot_button")
        icon7 = QIcon()
        icon7.addFile(u":/Icons/icons/protection_distance.png", QSize(), QIcon.Mode.Normal, QIcon.State.Off)
        self.distance_plot_button.setIcon(icon7)

        self.buttons.addWidget(self.distance_plot_button)

        self.horizontalSpacer = QSpacerItem(40, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.buttons.addItem(self.horizontalSpacer)

        self.acceptButton = QPushButton(ProtectionCoordinationForm)
        self.acceptButton.setObjectName(u"acceptButton")
        icon8 = QIcon()
        icon8.addFile(u":/Icons/icons/accept.png", QSize(), QIcon.Mode.Normal, QIcon.State.Off)
        self.acceptButton.setIcon(icon8)

        self.buttons.addWidget(self.acceptButton)


        self.verticalLayout.addLayout(self.buttons)


        self.retranslateUi(ProtectionCoordinationForm)

        QMetaObject.connectSlotsByName(ProtectionCoordinationForm)
    # setupUi

    def retranslateUi(self, ProtectionCoordinationForm):
        ProtectionCoordinationForm.setWindowTitle(QCoreApplication.translate("ProtectionCoordinationForm", u"Protection coordination", None))
        self.primary_label.setText(QCoreApplication.translate("ProtectionCoordinationForm", u"Primary", None))
        self.backup_label.setText(QCoreApplication.translate("ProtectionCoordinationForm", u"Backup", None))
        self.margin_label.setText(QCoreApplication.translate("ProtectionCoordinationForm", u"Minimum margin", None))
        self.margin.setSuffix(QCoreApplication.translate("ProtectionCoordinationForm", u" s", None))
#if QT_CONFIG(tooltip)
        self.pair_list.setToolTip(QCoreApplication.translate("ProtectionCoordinationForm", u"<html><head/><body><p>Static grading assumes unchanged fault currents. </p><p>Fuse pairs at the same terminal are graded by phase; </p><p>other pairs use the most conservative clearing and operating times. </p><p>Use an operation sequence to study current changes after switching.</p></body></html>", None))
#endif // QT_CONFIG(tooltip)
#if QT_CONFIG(tooltip)
        self.add_button.setToolTip(QCoreApplication.translate("ProtectionCoordinationForm", u"Add pair", None))
#endif // QT_CONFIG(tooltip)
        self.add_button.setText("")
#if QT_CONFIG(tooltip)
        self.update_button.setToolTip(QCoreApplication.translate("ProtectionCoordinationForm", u"Update selected", None))
#endif // QT_CONFIG(tooltip)
        self.update_button.setText("")
#if QT_CONFIG(tooltip)
        self.remove_button.setToolTip(QCoreApplication.translate("ProtectionCoordinationForm", u"Remove selected", None))
#endif // QT_CONFIG(tooltip)
        self.remove_button.setText("")
        self.message.setText("")
#if QT_CONFIG(tooltip)
        self.plot_button.setToolTip(QCoreApplication.translate("ProtectionCoordinationForm", u"Plot current", None))
#endif // QT_CONFIG(tooltip)
        self.plot_button.setText("")
#if QT_CONFIG(tooltip)
        self.voltage_plot_button.setToolTip(QCoreApplication.translate("ProtectionCoordinationForm", u"Plot voltage", None))
#endif // QT_CONFIG(tooltip)
        self.voltage_plot_button.setText("")
#if QT_CONFIG(tooltip)
        self.directional_plot_button.setToolTip(QCoreApplication.translate("ProtectionCoordinationForm", u"Plot directional", None))
#endif // QT_CONFIG(tooltip)
        self.directional_plot_button.setText("")
#if QT_CONFIG(tooltip)
        self.distance_plot_button.setToolTip(QCoreApplication.translate("ProtectionCoordinationForm", u"Plot distance", None))
#endif // QT_CONFIG(tooltip)
        self.distance_plot_button.setText("")
#if QT_CONFIG(tooltip)
        self.acceptButton.setToolTip(QCoreApplication.translate("ProtectionCoordinationForm", u"Run protection coordination", None))
#endif // QT_CONFIG(tooltip)
        self.acceptButton.setText("")
    # retranslateUi

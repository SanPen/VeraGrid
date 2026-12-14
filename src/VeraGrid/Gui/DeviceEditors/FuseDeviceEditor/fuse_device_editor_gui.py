# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'fuse_device_editor_gui.ui'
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
from PySide6.QtWidgets import (QApplication, QComboBox, QHBoxLayout, QHeaderView,
    QLabel, QPushButton, QSizePolicy, QSpacerItem,
    QTabWidget, QTableWidget, QTableWidgetItem, QVBoxLayout,
    QWidget)
from VeraGrid.Gui.Icons.icons_rc import *

class Ui_FuseDeviceEditorForm(object):
    def setupUi(self, FuseDeviceEditorForm):
        if not FuseDeviceEditorForm.objectName():
            FuseDeviceEditorForm.setObjectName(u"FuseDeviceEditorForm")
        FuseDeviceEditorForm.resize(850, 600)
        self.verticalLayout = QVBoxLayout(FuseDeviceEditorForm)
        self.verticalLayout.setObjectName(u"verticalLayout")
        self.curve_tabs = QTabWidget(FuseDeviceEditorForm)
        self.curve_tabs.setObjectName(u"curve_tabs")
        self.curve_table = QTableWidget()
        self.curve_table.setObjectName(u"curve_table")
        self.curve_tabs.addTab(self.curve_table, "")
        self.clearing_table = QTableWidget()
        self.clearing_table.setObjectName(u"clearing_table")
        self.curve_tabs.addTab(self.clearing_table, "")

        self.verticalLayout.addWidget(self.curve_tabs)

        self.presets = QHBoxLayout()
        self.presets.setObjectName(u"presets")
        self.preset_selector = QComboBox(FuseDeviceEditorForm)
        self.preset_selector.setObjectName(u"preset_selector")

        self.presets.addWidget(self.preset_selector)

        self.preset_button = QPushButton(FuseDeviceEditorForm)
        self.preset_button.setObjectName(u"preset_button")
        icon = QIcon()
        icon.addFile(u":/Icons/icons/redo.png", QSize(), QIcon.Mode.Normal, QIcon.State.Off)
        self.preset_button.setIcon(icon)

        self.presets.addWidget(self.preset_button)

        self.horizontalSpacer_2 = QSpacerItem(40, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.presets.addItem(self.horizontalSpacer_2)


        self.verticalLayout.addLayout(self.presets)

        self.curve_error = QLabel(FuseDeviceEditorForm)
        self.curve_error.setObjectName(u"curve_error")
        self.curve_error.setWordWrap(True)

        self.verticalLayout.addWidget(self.curve_error)

        self.controls = QHBoxLayout()
        self.controls.setObjectName(u"controls")
        self.add_button = QPushButton(FuseDeviceEditorForm)
        self.add_button.setObjectName(u"add_button")
        icon1 = QIcon()
        icon1.addFile(u":/Icons/icons/plus.png", QSize(), QIcon.Mode.Normal, QIcon.State.Off)
        self.add_button.setIcon(icon1)

        self.controls.addWidget(self.add_button)

        self.remove_button = QPushButton(FuseDeviceEditorForm)
        self.remove_button.setObjectName(u"remove_button")
        icon2 = QIcon()
        icon2.addFile(u":/Icons/icons/delete3.png", QSize(), QIcon.Mode.Normal, QIcon.State.Off)
        self.remove_button.setIcon(icon2)

        self.controls.addWidget(self.remove_button)

        self.horizontalSpacer = QSpacerItem(40, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.controls.addItem(self.horizontalSpacer)

        self.apply_button = QPushButton(FuseDeviceEditorForm)
        self.apply_button.setObjectName(u"apply_button")
        icon3 = QIcon()
        icon3.addFile(u":/Icons/icons/accept.png", QSize(), QIcon.Mode.Normal, QIcon.State.Off)
        self.apply_button.setIcon(icon3)

        self.controls.addWidget(self.apply_button)


        self.verticalLayout.addLayout(self.controls)


        self.retranslateUi(FuseDeviceEditorForm)

        self.curve_tabs.setCurrentIndex(0)


        QMetaObject.connectSlotsByName(FuseDeviceEditorForm)
    # setupUi

    def retranslateUi(self, FuseDeviceEditorForm):
        FuseDeviceEditorForm.setWindowTitle(QCoreApplication.translate("FuseDeviceEditorForm", u"Protection curves", None))
#if QT_CONFIG(tooltip)
        self.curve_tabs.setToolTip(QCoreApplication.translate("FuseDeviceEditorForm", u"<html><head/><body><p>Enter increasing rated-current multiples and positive operating times in seconds. </p><p>Enter minimum melting and optional total clearing curves. </p><p>The total clearing curve must cover the melting curve and cannot be faster. </p><p>After melting, the sequence uses the difference between the curves at that current as the clearing interval. </p><p>Presets are editable reference curves.</p></body></html>", None))
#endif // QT_CONFIG(tooltip)
        self.curve_tabs.setTabText(self.curve_tabs.indexOf(self.curve_table), QCoreApplication.translate("FuseDeviceEditorForm", u"Minimum melting", None))
        self.curve_tabs.setTabText(self.curve_tabs.indexOf(self.clearing_table), QCoreApplication.translate("FuseDeviceEditorForm", u"Total clearing", None))
#if QT_CONFIG(tooltip)
        self.preset_button.setToolTip(QCoreApplication.translate("FuseDeviceEditorForm", u"Replace selected curve with preset", None))
#endif // QT_CONFIG(tooltip)
        self.preset_button.setText("")
        self.curve_error.setText("")
#if QT_CONFIG(tooltip)
        self.add_button.setToolTip(QCoreApplication.translate("FuseDeviceEditorForm", u"Add point", None))
#endif // QT_CONFIG(tooltip)
        self.add_button.setText("")
#if QT_CONFIG(tooltip)
        self.remove_button.setToolTip(QCoreApplication.translate("FuseDeviceEditorForm", u"Remove selected", None))
#endif // QT_CONFIG(tooltip)
        self.remove_button.setText("")
#if QT_CONFIG(tooltip)
        self.apply_button.setToolTip(QCoreApplication.translate("FuseDeviceEditorForm", u"Apply curves", None))
#endif // QT_CONFIG(tooltip)
        self.apply_button.setText("")
    # retranslateUi

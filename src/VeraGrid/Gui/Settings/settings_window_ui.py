# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'settings_window_ui.ui'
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
from PySide6.QtWidgets import (QApplication, QFrame, QHBoxLayout, QHeaderView,
    QScrollArea, QSizePolicy, QSplitter, QStackedWidget,
    QTreeWidget, QTreeWidgetItem, QVBoxLayout, QWidget)
from VeraGrid.Gui.Icons.icons_rc import *

class Ui_SettingsWindow(object):
    def setupUi(self, SettingsWindow):
        if not SettingsWindow.objectName():
            SettingsWindow.setObjectName(u"SettingsWindow")
        SettingsWindow.resize(960, 640)
        icon = QIcon()
        icon.addFile(u":/Icons/icons/settings.png", QSize(), QIcon.Mode.Normal, QIcon.State.Off)
        SettingsWindow.setWindowIcon(icon)
        self.horizontalLayout = QHBoxLayout(SettingsWindow)
        self.horizontalLayout.setObjectName(u"horizontalLayout")
        self.settingsSplitter = QSplitter(SettingsWindow)
        self.settingsSplitter.setObjectName(u"settingsSplitter")
        self.settingsSplitter.setOrientation(Qt.Orientation.Horizontal)
        self.settingsTreeWidget = QTreeWidget(self.settingsSplitter)
        __qtreewidgetitem = QTreeWidgetItem()
        __qtreewidgetitem.setText(0, u"Settings")
        self.settingsTreeWidget.setHeaderItem(__qtreewidgetitem)
        self.settingsTreeWidget.setObjectName(u"settingsTreeWidget")
        self.settingsTreeWidget.setMinimumSize(QSize(180, 0))
        self.settingsTreeWidget.setIconSize(QSize(20, 20))
        self.settingsTreeWidget.setHeaderHidden(True)
        self.settingsSplitter.addWidget(self.settingsTreeWidget)
        self.settingsScrollArea = QScrollArea(self.settingsSplitter)
        self.settingsScrollArea.setObjectName(u"settingsScrollArea")
        self.settingsScrollArea.setFrameShape(QFrame.Shape.NoFrame)
        self.settingsScrollArea.setWidgetResizable(True)
        self.settingsScrollAreaWidgetContents = QWidget()
        self.settingsScrollAreaWidgetContents.setObjectName(u"settingsScrollAreaWidgetContents")
        self.settingsScrollLayout = QVBoxLayout(self.settingsScrollAreaWidgetContents)
        self.settingsScrollLayout.setObjectName(u"settingsScrollLayout")
        self.settingsScrollLayout.setContentsMargins(0, 0, 0, 0)
        self.settingsStackedWidget = QStackedWidget(self.settingsScrollAreaWidgetContents)
        self.settingsStackedWidget.setObjectName(u"settingsStackedWidget")

        self.settingsScrollLayout.addWidget(self.settingsStackedWidget)

        self.settingsScrollArea.setWidget(self.settingsScrollAreaWidgetContents)
        self.settingsSplitter.addWidget(self.settingsScrollArea)

        self.horizontalLayout.addWidget(self.settingsSplitter)


        self.retranslateUi(SettingsWindow)

        QMetaObject.connectSlotsByName(SettingsWindow)
    # setupUi

    def retranslateUi(self, SettingsWindow):
        SettingsWindow.setWindowTitle(QCoreApplication.translate("SettingsWindow", u"Settings", None))
    # retranslateUi


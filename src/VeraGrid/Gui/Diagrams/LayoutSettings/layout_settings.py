# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'layout_settings.ui'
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
from PySide6.QtWidgets import (QApplication, QComboBox, QDialog, QHBoxLayout,
    QLabel, QPushButton, QSizePolicy, QVBoxLayout,
    QWidget)

class Ui_LayoutSettingsWindow(object):
    def setupUi(self, LayoutSettingsWindow):
        if not LayoutSettingsWindow.objectName():
            LayoutSettingsWindow.setObjectName(u"LayoutSettingsWindow")
        self.verticalLayout = QVBoxLayout(LayoutSettingsWindow)
        self.verticalLayout.setObjectName(u"verticalLayout")
        self.layout_algorithm_label = QLabel(LayoutSettingsWindow)
        self.layout_algorithm_label.setObjectName(u"layout_algorithm_label")

        self.verticalLayout.addWidget(self.layout_algorithm_label)

        self.layout_algorithm_comboBox = QComboBox(LayoutSettingsWindow)
        self.layout_algorithm_comboBox.setObjectName(u"layout_algorithm_comboBox")

        self.verticalLayout.addWidget(self.layout_algorithm_comboBox)

        self.buttons_layout = QHBoxLayout()
        self.buttons_layout.setObjectName(u"buttons_layout")
        self.apply_pushButton = QPushButton(LayoutSettingsWindow)
        self.apply_pushButton.setObjectName(u"apply_pushButton")

        self.buttons_layout.addWidget(self.apply_pushButton)

        self.close_pushButton = QPushButton(LayoutSettingsWindow)
        self.close_pushButton.setObjectName(u"close_pushButton")

        self.buttons_layout.addWidget(self.close_pushButton)


        self.verticalLayout.addLayout(self.buttons_layout)


        self.retranslateUi(LayoutSettingsWindow)

        QMetaObject.connectSlotsByName(LayoutSettingsWindow)
    # setupUi

    def retranslateUi(self, LayoutSettingsWindow):
        LayoutSettingsWindow.setWindowTitle(QCoreApplication.translate("LayoutSettingsWindow", u"Automatic layout", None))
        self.layout_algorithm_label.setText(QCoreApplication.translate("LayoutSettingsWindow", u"Layout algorithm", None))
        self.apply_pushButton.setText(QCoreApplication.translate("LayoutSettingsWindow", u"Apply", None))
        self.close_pushButton.setText(QCoreApplication.translate("LayoutSettingsWindow", u"Close", None))
    # retranslateUi


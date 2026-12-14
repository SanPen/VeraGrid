# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'picture_settings.ui'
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
from PySide6.QtWidgets import (QApplication, QDialog, QLabel, QPushButton,
    QSizePolicy, QSpinBox, QVBoxLayout, QWidget)

class Ui_PictureSettingsWindow(object):
    def setupUi(self, PictureSettingsWindow):
        if not PictureSettingsWindow.objectName():
            PictureSettingsWindow.setObjectName(u"PictureSettingsWindow")
        self.verticalLayout = QVBoxLayout(PictureSettingsWindow)
        self.verticalLayout.setObjectName(u"verticalLayout")
        self.resolutionLabel = QLabel(PictureSettingsWindow)
        self.resolutionLabel.setObjectName(u"resolutionLabel")

        self.verticalLayout.addWidget(self.resolutionLabel)

        self.resolution_factor_spinBox = QSpinBox(PictureSettingsWindow)
        self.resolution_factor_spinBox.setObjectName(u"resolution_factor_spinBox")
        self.resolution_factor_spinBox.setMinimum(1)
        self.resolution_factor_spinBox.setMaximum(100)
        self.resolution_factor_spinBox.setValue(10)

        self.verticalLayout.addWidget(self.resolution_factor_spinBox)

        self.colour_results_pushButton = QPushButton(PictureSettingsWindow)
        self.colour_results_pushButton.setObjectName(u"colour_results_pushButton")

        self.verticalLayout.addWidget(self.colour_results_pushButton)

        self.take_picture_pushButton = QPushButton(PictureSettingsWindow)
        self.take_picture_pushButton.setObjectName(u"take_picture_pushButton")

        self.verticalLayout.addWidget(self.take_picture_pushButton)


        self.retranslateUi(PictureSettingsWindow)

        QMetaObject.connectSlotsByName(PictureSettingsWindow)
    # setupUi

    def retranslateUi(self, PictureSettingsWindow):
        PictureSettingsWindow.setWindowTitle(QCoreApplication.translate("PictureSettingsWindow", u"Take picture", None))
        self.resolutionLabel.setText(QCoreApplication.translate("PictureSettingsWindow", u"Export resolution", None))
        self.colour_results_pushButton.setText(QCoreApplication.translate("PictureSettingsWindow", u"Colour results", None))
        self.take_picture_pushButton.setText(QCoreApplication.translate("PictureSettingsWindow", u"Take picture", None))
    # retranslateUi


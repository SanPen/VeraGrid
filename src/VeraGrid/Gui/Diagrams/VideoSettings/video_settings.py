# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'video_settings.ui'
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

class Ui_VideoSettingsWindow(object):
    def setupUi(self, VideoSettingsWindow):
        if not VideoSettingsWindow.objectName():
            VideoSettingsWindow.setObjectName(u"VideoSettingsWindow")
        self.verticalLayout = QVBoxLayout(VideoSettingsWindow)
        self.verticalLayout.setObjectName(u"verticalLayout")
        self.fpsLabel = QLabel(VideoSettingsWindow)
        self.fpsLabel.setObjectName(u"fpsLabel")

        self.verticalLayout.addWidget(self.fpsLabel)

        self.fps_spinBox = QSpinBox(VideoSettingsWindow)
        self.fps_spinBox.setObjectName(u"fps_spinBox")
        self.fps_spinBox.setMinimum(1)
        self.fps_spinBox.setMaximum(9999)
        self.fps_spinBox.setValue(30)

        self.verticalLayout.addWidget(self.fps_spinBox)

        self.record_video_pushButton = QPushButton(VideoSettingsWindow)
        self.record_video_pushButton.setObjectName(u"record_video_pushButton")

        self.verticalLayout.addWidget(self.record_video_pushButton)


        self.retranslateUi(VideoSettingsWindow)

        QMetaObject.connectSlotsByName(VideoSettingsWindow)
    # setupUi

    def retranslateUi(self, VideoSettingsWindow):
        VideoSettingsWindow.setWindowTitle(QCoreApplication.translate("VideoSettingsWindow", u"Record video", None))
        self.fpsLabel.setText(QCoreApplication.translate("VideoSettingsWindow", u"Video FPS", None))
        self.record_video_pushButton.setText(QCoreApplication.translate("VideoSettingsWindow", u"Record video", None))
    # retranslateUi


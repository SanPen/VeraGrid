# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'rms_small_signal_settings_ui.ui'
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
from PySide6.QtWidgets import (QApplication, QDoubleSpinBox, QFrame, QGridLayout,
    QHBoxLayout, QLabel, QSizePolicy, QSpacerItem,
    QSpinBox, QWidget)
from VeraGrid.Gui.Icons.icons_rc import *

class Ui_RmsSmallSignalSettingsWidget(object):
    def setupUi(self, RmsSmallSignalSettingsWidget):
        if not RmsSmallSignalSettingsWidget.objectName():
            RmsSmallSignalSettingsWidget.setObjectName(u"RmsSmallSignalSettingsWidget")
        RmsSmallSignalSettingsWidget.setStyleSheet(u"QComboBox, QAbstractSpinBox { min-height: 1.5em; max-height: 1.5em; padding-top: 3px; padding-bottom: 3px; }")
        self.outerGrid_RmsSmallSignalSettingsWidget = QGridLayout(RmsSmallSignalSettingsWidget)
        self.outerGrid_RmsSmallSignalSettingsWidget.setObjectName(u"outerGrid_RmsSmallSignalSettingsWidget")
        self.outerGrid_RmsSmallSignalSettingsWidget.setContentsMargins(9, 9, 9, 9)
        self.headerFrame_RmsSmallSignalSettingsWidget = QFrame(RmsSmallSignalSettingsWidget)
        self.headerFrame_RmsSmallSignalSettingsWidget.setObjectName(u"headerFrame_RmsSmallSignalSettingsWidget")
        self.headerFrame_RmsSmallSignalSettingsWidget.setFrameShape(QFrame.Shape.NoFrame)
        self.headerFrame_RmsSmallSignalSettingsWidget.setFrameShadow(QFrame.Shadow.Raised)
        self.headerLayout_RmsSmallSignalSettingsWidget = QHBoxLayout(self.headerFrame_RmsSmallSignalSettingsWidget)
        self.headerLayout_RmsSmallSignalSettingsWidget.setObjectName(u"headerLayout_RmsSmallSignalSettingsWidget")
        self.headerLayout_RmsSmallSignalSettingsWidget.setContentsMargins(0, 0, 0, 0)
        self.headerIcon_RmsSmallSignalSettingsWidget = QLabel(self.headerFrame_RmsSmallSignalSettingsWidget)
        self.headerIcon_RmsSmallSignalSettingsWidget.setObjectName(u"headerIcon_RmsSmallSignalSettingsWidget")
        self.headerIcon_RmsSmallSignalSettingsWidget.setMinimumSize(QSize(24, 24))
        self.headerIcon_RmsSmallSignalSettingsWidget.setMaximumSize(QSize(24, 24))
        self.headerIcon_RmsSmallSignalSettingsWidget.setPixmap(QPixmap(u":/Icons/icons/ss_icon.png"))
        self.headerIcon_RmsSmallSignalSettingsWidget.setScaledContents(False)

        self.headerLayout_RmsSmallSignalSettingsWidget.addWidget(self.headerIcon_RmsSmallSignalSettingsWidget)

        self.headerTitle_RmsSmallSignalSettingsWidget = QLabel(self.headerFrame_RmsSmallSignalSettingsWidget)
        self.headerTitle_RmsSmallSignalSettingsWidget.setObjectName(u"headerTitle_RmsSmallSignalSettingsWidget")
        palette = QPalette()
        brush = QBrush(QColor(85, 87, 83, 255))
        brush.setStyle(Qt.BrushStyle.SolidPattern)
        palette.setBrush(QPalette.ColorGroup.Active, QPalette.ColorRole.WindowText, brush)
        palette.setBrush(QPalette.ColorGroup.Inactive, QPalette.ColorRole.WindowText, brush)
        brush1 = QBrush(QColor(190, 190, 190, 255))
        brush1.setStyle(Qt.BrushStyle.SolidPattern)
        palette.setBrush(QPalette.ColorGroup.Disabled, QPalette.ColorRole.WindowText, brush1)
        self.headerTitle_RmsSmallSignalSettingsWidget.setPalette(palette)
        font = QFont()
        font.setPointSize(16)
        self.headerTitle_RmsSmallSignalSettingsWidget.setFont(font)

        self.headerLayout_RmsSmallSignalSettingsWidget.addWidget(self.headerTitle_RmsSmallSignalSettingsWidget)


        self.outerGrid_RmsSmallSignalSettingsWidget.addWidget(self.headerFrame_RmsSmallSignalSettingsWidget, 0, 0, 1, 1)

        self.headerLine_RmsSmallSignalSettingsWidget = QFrame(RmsSmallSignalSettingsWidget)
        self.headerLine_RmsSmallSignalSettingsWidget.setObjectName(u"headerLine_RmsSmallSignalSettingsWidget")
        palette1 = QPalette()
        brush2 = QBrush(QColor(186, 189, 182, 255))
        brush2.setStyle(Qt.BrushStyle.SolidPattern)
        palette1.setBrush(QPalette.ColorGroup.Active, QPalette.ColorRole.WindowText, brush2)
        palette1.setBrush(QPalette.ColorGroup.Inactive, QPalette.ColorRole.WindowText, brush2)
        palette1.setBrush(QPalette.ColorGroup.Disabled, QPalette.ColorRole.WindowText, brush1)
        self.headerLine_RmsSmallSignalSettingsWidget.setPalette(palette1)
        self.headerLine_RmsSmallSignalSettingsWidget.setFrameShadow(QFrame.Shadow.Plain)
        self.headerLine_RmsSmallSignalSettingsWidget.setLineWidth(4)
        self.headerLine_RmsSmallSignalSettingsWidget.setFrameShape(QFrame.Shape.HLine)

        self.outerGrid_RmsSmallSignalSettingsWidget.addWidget(self.headerLine_RmsSmallSignalSettingsWidget, 1, 0, 1, 1)

        self.bodyFrame_RmsSmallSignalSettingsWidget = QFrame(RmsSmallSignalSettingsWidget)
        self.bodyFrame_RmsSmallSignalSettingsWidget.setObjectName(u"bodyFrame_RmsSmallSignalSettingsWidget")
        self.bodyFrame_RmsSmallSignalSettingsWidget.setFrameShape(QFrame.Shape.NoFrame)
        self.bodyFrame_RmsSmallSignalSettingsWidget.setFrameShadow(QFrame.Shadow.Raised)
        self.bodyGrid_RmsSmallSignalSettingsWidget = QGridLayout(self.bodyFrame_RmsSmallSignalSettingsWidget)
        self.bodyGrid_RmsSmallSignalSettingsWidget.setObjectName(u"bodyGrid_RmsSmallSignalSettingsWidget")
        self.bodyGrid_RmsSmallSignalSettingsWidget.setContentsMargins(0, 0, 0, 0)
        self.rms_ss_assessment_time_spinBox = QDoubleSpinBox(self.bodyFrame_RmsSmallSignalSettingsWidget)
        self.rms_ss_assessment_time_spinBox.setObjectName(u"rms_ss_assessment_time_spinBox")
        self.rms_ss_assessment_time_spinBox.setMinimumSize(QSize(250, 0))
        self.rms_ss_assessment_time_spinBox.setMaximumSize(QSize(250, 16777215))
        self.rms_ss_assessment_time_spinBox.setDecimals(4)
        self.rms_ss_assessment_time_spinBox.setMinimum(0.000000000000000)
        self.rms_ss_assessment_time_spinBox.setMaximum(1000.000000000000000)
        self.rms_ss_assessment_time_spinBox.setSingleStep(0.010000000000000)
        self.rms_ss_assessment_time_spinBox.setValue(5.000000000000000)

        self.bodyGrid_RmsSmallSignalSettingsWidget.addWidget(self.rms_ss_assessment_time_spinBox, 0, 1, 1, 1)

        self.label_54 = QLabel(self.bodyFrame_RmsSmallSignalSettingsWidget)
        self.label_54.setObjectName(u"label_54")

        self.bodyGrid_RmsSmallSignalSettingsWidget.addWidget(self.label_54, 1, 0, 1, 1)

        self.label_416 = QLabel(self.bodyFrame_RmsSmallSignalSettingsWidget)
        self.label_416.setObjectName(u"label_416")

        self.bodyGrid_RmsSmallSignalSettingsWidget.addWidget(self.label_416, 0, 0, 1, 1)

        self.rms_small_signal_modes_number_spinBox = QSpinBox(self.bodyFrame_RmsSmallSignalSettingsWidget)
        self.rms_small_signal_modes_number_spinBox.setObjectName(u"rms_small_signal_modes_number_spinBox")
        self.rms_small_signal_modes_number_spinBox.setMinimumSize(QSize(250, 0))
        self.rms_small_signal_modes_number_spinBox.setMaximumSize(QSize(250, 16777215))

        self.bodyGrid_RmsSmallSignalSettingsWidget.addWidget(self.rms_small_signal_modes_number_spinBox, 1, 1, 1, 1)


        self.outerGrid_RmsSmallSignalSettingsWidget.addWidget(self.bodyFrame_RmsSmallSignalSettingsWidget, 2, 0, 1, 1)

        self.hspacer_RmsSmallSignalSettingsWidget = QSpacerItem(40, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.outerGrid_RmsSmallSignalSettingsWidget.addItem(self.hspacer_RmsSmallSignalSettingsWidget, 2, 1, 1, 1)

        self.vspacer_RmsSmallSignalSettingsWidget = QSpacerItem(20, 40, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding)

        self.outerGrid_RmsSmallSignalSettingsWidget.addItem(self.vspacer_RmsSmallSignalSettingsWidget, 3, 0, 1, 1)


        self.retranslateUi(RmsSmallSignalSettingsWidget)

        QMetaObject.connectSlotsByName(RmsSmallSignalSettingsWidget)
    # setupUi

    def retranslateUi(self, RmsSmallSignalSettingsWidget):
        self.headerIcon_RmsSmallSignalSettingsWidget.setText("")
        self.headerTitle_RmsSmallSignalSettingsWidget.setText(QCoreApplication.translate("RmsSmallSignalSettingsWidget", u"RMS Small-Signal", None))
#if QT_CONFIG(tooltip)
        self.rms_ss_assessment_time_spinBox.setToolTip(QCoreApplication.translate("RmsSmallSignalSettingsWidget", u"<html><head/><body><p>Time simulated before the analysis so the system settles into steady state.</p></body></html>", None))
#endif // QT_CONFIG(tooltip)
        self.rms_ss_assessment_time_spinBox.setSuffix(QCoreApplication.translate("RmsSmallSignalSettingsWidget", u"s", None))
        self.label_54.setText(QCoreApplication.translate("RmsSmallSignalSettingsWidget", u"Modes", None))
        self.label_416.setText(QCoreApplication.translate("RmsSmallSignalSettingsWidget", u"Assessment time", None))
#if QT_CONFIG(tooltip)
        self.rms_small_signal_modes_number_spinBox.setToolTip(QCoreApplication.translate("RmsSmallSignalSettingsWidget", u"<html><head/><body><p>Number of modes.<br/>If zero, all modes are included and the calculation is done using dense matrices.<br/>If a number of modes greater than zero is given the calculation is sparse.</p></body></html>", None))
#endif // QT_CONFIG(tooltip)
        pass
    # retranslateUi


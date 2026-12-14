# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'emt_small_signal_settings_ui.ui'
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
from PySide6.QtWidgets import (QApplication, QComboBox, QDoubleSpinBox, QFrame,
    QGridLayout, QHBoxLayout, QLabel, QSizePolicy,
    QSpacerItem, QWidget)
from VeraGrid.Gui.Icons.icons_rc import *

class Ui_EmtSmallSignalSettingsWidget(object):
    def setupUi(self, EmtSmallSignalSettingsWidget):
        if not EmtSmallSignalSettingsWidget.objectName():
            EmtSmallSignalSettingsWidget.setObjectName(u"EmtSmallSignalSettingsWidget")
        self.outerGrid_EmtSmallSignalSettingsWidget = QGridLayout(EmtSmallSignalSettingsWidget)
        self.outerGrid_EmtSmallSignalSettingsWidget.setObjectName(u"outerGrid_EmtSmallSignalSettingsWidget")
        self.outerGrid_EmtSmallSignalSettingsWidget.setContentsMargins(9, 9, 9, 9)
        self.headerFrame_EmtSmallSignalSettingsWidget = QFrame(EmtSmallSignalSettingsWidget)
        self.headerFrame_EmtSmallSignalSettingsWidget.setObjectName(u"headerFrame_EmtSmallSignalSettingsWidget")
        self.headerFrame_EmtSmallSignalSettingsWidget.setFrameShape(QFrame.Shape.NoFrame)
        self.headerFrame_EmtSmallSignalSettingsWidget.setFrameShadow(QFrame.Shadow.Raised)
        self.headerLayout_EmtSmallSignalSettingsWidget = QHBoxLayout(self.headerFrame_EmtSmallSignalSettingsWidget)
        self.headerLayout_EmtSmallSignalSettingsWidget.setObjectName(u"headerLayout_EmtSmallSignalSettingsWidget")
        self.headerLayout_EmtSmallSignalSettingsWidget.setContentsMargins(0, 0, 0, 0)
        self.headerIcon_EmtSmallSignalSettingsWidget = QLabel(self.headerFrame_EmtSmallSignalSettingsWidget)
        self.headerIcon_EmtSmallSignalSettingsWidget.setObjectName(u"headerIcon_EmtSmallSignalSettingsWidget")
        self.headerIcon_EmtSmallSignalSettingsWidget.setMinimumSize(QSize(24, 24))
        self.headerIcon_EmtSmallSignalSettingsWidget.setMaximumSize(QSize(24, 24))
        self.headerIcon_EmtSmallSignalSettingsWidget.setPixmap(QPixmap(u":/Icons/icons/ss_emt_icon.png"))
        self.headerIcon_EmtSmallSignalSettingsWidget.setScaledContents(False)

        self.headerLayout_EmtSmallSignalSettingsWidget.addWidget(self.headerIcon_EmtSmallSignalSettingsWidget)

        self.headerTitle_EmtSmallSignalSettingsWidget = QLabel(self.headerFrame_EmtSmallSignalSettingsWidget)
        self.headerTitle_EmtSmallSignalSettingsWidget.setObjectName(u"headerTitle_EmtSmallSignalSettingsWidget")
        palette = QPalette()
        brush = QBrush(QColor(85, 87, 83, 255))
        brush.setStyle(Qt.BrushStyle.SolidPattern)
        palette.setBrush(QPalette.ColorGroup.Active, QPalette.ColorRole.WindowText, brush)
        palette.setBrush(QPalette.ColorGroup.Inactive, QPalette.ColorRole.WindowText, brush)
        brush1 = QBrush(QColor(190, 190, 190, 255))
        brush1.setStyle(Qt.BrushStyle.SolidPattern)
        palette.setBrush(QPalette.ColorGroup.Disabled, QPalette.ColorRole.WindowText, brush1)
        self.headerTitle_EmtSmallSignalSettingsWidget.setPalette(palette)
        font = QFont()
        font.setPointSize(16)
        self.headerTitle_EmtSmallSignalSettingsWidget.setFont(font)

        self.headerLayout_EmtSmallSignalSettingsWidget.addWidget(self.headerTitle_EmtSmallSignalSettingsWidget)


        self.outerGrid_EmtSmallSignalSettingsWidget.addWidget(self.headerFrame_EmtSmallSignalSettingsWidget, 0, 0, 1, 1)

        self.headerLine_EmtSmallSignalSettingsWidget = QFrame(EmtSmallSignalSettingsWidget)
        self.headerLine_EmtSmallSignalSettingsWidget.setObjectName(u"headerLine_EmtSmallSignalSettingsWidget")
        palette1 = QPalette()
        brush2 = QBrush(QColor(186, 189, 182, 255))
        brush2.setStyle(Qt.BrushStyle.SolidPattern)
        palette1.setBrush(QPalette.ColorGroup.Active, QPalette.ColorRole.WindowText, brush2)
        palette1.setBrush(QPalette.ColorGroup.Inactive, QPalette.ColorRole.WindowText, brush2)
        palette1.setBrush(QPalette.ColorGroup.Disabled, QPalette.ColorRole.WindowText, brush1)
        self.headerLine_EmtSmallSignalSettingsWidget.setPalette(palette1)
        self.headerLine_EmtSmallSignalSettingsWidget.setFrameShadow(QFrame.Shadow.Plain)
        self.headerLine_EmtSmallSignalSettingsWidget.setLineWidth(4)
        self.headerLine_EmtSmallSignalSettingsWidget.setFrameShape(QFrame.Shape.HLine)

        self.outerGrid_EmtSmallSignalSettingsWidget.addWidget(self.headerLine_EmtSmallSignalSettingsWidget, 1, 0, 1, 1)

        self.bodyFrame_EmtSmallSignalSettingsWidget = QFrame(EmtSmallSignalSettingsWidget)
        self.bodyFrame_EmtSmallSignalSettingsWidget.setObjectName(u"bodyFrame_EmtSmallSignalSettingsWidget")
        self.bodyFrame_EmtSmallSignalSettingsWidget.setFrameShape(QFrame.Shape.NoFrame)
        self.bodyFrame_EmtSmallSignalSettingsWidget.setFrameShadow(QFrame.Shadow.Raised)
        self.bodyGrid_EmtSmallSignalSettingsWidget = QGridLayout(self.bodyFrame_EmtSmallSignalSettingsWidget)
        self.bodyGrid_EmtSmallSignalSettingsWidget.setObjectName(u"bodyGrid_EmtSmallSignalSettingsWidget")
        self.bodyGrid_EmtSmallSignalSettingsWidget.setContentsMargins(0, 0, 0, 0)
        self.emt_sss_build_type_comboBox = QComboBox(self.bodyFrame_EmtSmallSignalSettingsWidget)
        self.emt_sss_build_type_comboBox.addItem("")
        self.emt_sss_build_type_comboBox.addItem("")
        self.emt_sss_build_type_comboBox.setObjectName(u"emt_sss_build_type_comboBox")
        self.emt_sss_build_type_comboBox.setMinimumSize(QSize(200, 0))

        self.bodyGrid_EmtSmallSignalSettingsWidget.addWidget(self.emt_sss_build_type_comboBox, 3, 1, 1, 1)

        self.emt_ss_assessment_time_spinBox = QDoubleSpinBox(self.bodyFrame_EmtSmallSignalSettingsWidget)
        self.emt_ss_assessment_time_spinBox.setObjectName(u"emt_ss_assessment_time_spinBox")
        self.emt_ss_assessment_time_spinBox.setDecimals(4)
        self.emt_ss_assessment_time_spinBox.setMinimum(0.000000000000000)
        self.emt_ss_assessment_time_spinBox.setMaximum(1000.000000000000000)
        self.emt_ss_assessment_time_spinBox.setSingleStep(0.010000000000000)
        self.emt_ss_assessment_time_spinBox.setValue(0.000000000000000)

        self.bodyGrid_EmtSmallSignalSettingsWidget.addWidget(self.emt_ss_assessment_time_spinBox, 0, 1, 1, 1)

        self.label_37 = QLabel(self.bodyFrame_EmtSmallSignalSettingsWidget)
        self.label_37.setObjectName(u"label_37")

        self.bodyGrid_EmtSmallSignalSettingsWidget.addWidget(self.label_37, 3, 0, 1, 1)

        self.emt_small_signal_modes_number_spinBox = QDoubleSpinBox(self.bodyFrame_EmtSmallSignalSettingsWidget)
        self.emt_small_signal_modes_number_spinBox.setObjectName(u"emt_small_signal_modes_number_spinBox")
        self.emt_small_signal_modes_number_spinBox.setDecimals(0)

        self.bodyGrid_EmtSmallSignalSettingsWidget.addWidget(self.emt_small_signal_modes_number_spinBox, 2, 1, 1, 1)

        self.label_60 = QLabel(self.bodyFrame_EmtSmallSignalSettingsWidget)
        self.label_60.setObjectName(u"label_60")

        self.bodyGrid_EmtSmallSignalSettingsWidget.addWidget(self.label_60, 1, 0, 1, 1)

        self.label_437 = QLabel(self.bodyFrame_EmtSmallSignalSettingsWidget)
        self.label_437.setObjectName(u"label_437")

        self.bodyGrid_EmtSmallSignalSettingsWidget.addWidget(self.label_437, 0, 0, 1, 1)

        self.label_56 = QLabel(self.bodyFrame_EmtSmallSignalSettingsWidget)
        self.label_56.setObjectName(u"label_56")

        self.bodyGrid_EmtSmallSignalSettingsWidget.addWidget(self.label_56, 2, 0, 1, 1)

        self.emt_sss_target_period_spinBox = QDoubleSpinBox(self.bodyFrame_EmtSmallSignalSettingsWidget)
        self.emt_sss_target_period_spinBox.setObjectName(u"emt_sss_target_period_spinBox")
        self.emt_sss_target_period_spinBox.setDecimals(4)
        self.emt_sss_target_period_spinBox.setSingleStep(0.010000000000000)

        self.bodyGrid_EmtSmallSignalSettingsWidget.addWidget(self.emt_sss_target_period_spinBox, 1, 1, 1, 1)


        self.outerGrid_EmtSmallSignalSettingsWidget.addWidget(self.bodyFrame_EmtSmallSignalSettingsWidget, 2, 0, 1, 1)

        self.hspacer_EmtSmallSignalSettingsWidget = QSpacerItem(40, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.outerGrid_EmtSmallSignalSettingsWidget.addItem(self.hspacer_EmtSmallSignalSettingsWidget, 2, 1, 1, 1)

        self.vspacer_EmtSmallSignalSettingsWidget = QSpacerItem(20, 40, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding)

        self.outerGrid_EmtSmallSignalSettingsWidget.addItem(self.vspacer_EmtSmallSignalSettingsWidget, 3, 0, 1, 1)


        self.retranslateUi(EmtSmallSignalSettingsWidget)

        QMetaObject.connectSlotsByName(EmtSmallSignalSettingsWidget)
    # setupUi

    def retranslateUi(self, EmtSmallSignalSettingsWidget):
        self.headerIcon_EmtSmallSignalSettingsWidget.setText("")
        self.headerTitle_EmtSmallSignalSettingsWidget.setText(QCoreApplication.translate("EmtSmallSignalSettingsWidget", u"EMT Small-Signal", None))
        self.emt_sss_build_type_comboBox.setItemText(0, QCoreApplication.translate("EmtSmallSignalSettingsWidget", u"Arnoldi", None))
        self.emt_sss_build_type_comboBox.setItemText(1, QCoreApplication.translate("EmtSmallSignalSettingsWidget", u"Hybrid Arnoldi", None))

#if QT_CONFIG(tooltip)
        self.emt_sss_build_type_comboBox.setToolTip(QCoreApplication.translate("EmtSmallSignalSettingsWidget", u"<html><head/><body><p>Subspace build type. </p></body></html>", None))
#endif // QT_CONFIG(tooltip)
        self.emt_sss_build_type_comboBox.setCurrentText(QCoreApplication.translate("EmtSmallSignalSettingsWidget", u"Arnoldi", None))
#if QT_CONFIG(tooltip)
        self.emt_ss_assessment_time_spinBox.setToolTip(QCoreApplication.translate("EmtSmallSignalSettingsWidget", u"<html><head/><body><p>Initial time for the simulation. </p><p>In practice this is used to slow down troublesome solutions.</p></body></html>", None))
#endif // QT_CONFIG(tooltip)
        self.emt_ss_assessment_time_spinBox.setSuffix(QCoreApplication.translate("EmtSmallSignalSettingsWidget", u" s", None))
        self.label_37.setText(QCoreApplication.translate("EmtSmallSignalSettingsWidget", u"Build type", None))
#if QT_CONFIG(tooltip)
        self.emt_small_signal_modes_number_spinBox.setToolTip(QCoreApplication.translate("EmtSmallSignalSettingsWidget", u"<html><head/><body><p>Number of modes.<br/>If zero, all modes are included and the calculation is done using dense matrices.<br/>If a number of modes greater than zero is given the calculation is sparse.</p></body></html>", None))
#endif // QT_CONFIG(tooltip)
        self.label_60.setText(QCoreApplication.translate("EmtSmallSignalSettingsWidget", u"Target period", None))
        self.label_437.setText(QCoreApplication.translate("EmtSmallSignalSettingsWidget", u"Assessment time", None))
        self.label_56.setText(QCoreApplication.translate("EmtSmallSignalSettingsWidget", u"Modes", None))
#if QT_CONFIG(tooltip)
        self.emt_sss_target_period_spinBox.setToolTip(QCoreApplication.translate("EmtSmallSignalSettingsWidget", u"<html><head/><body><p>Period of the periodic orbit. </p></body></html>", None))
#endif // QT_CONFIG(tooltip)
        self.emt_sss_target_period_spinBox.setSuffix(QCoreApplication.translate("EmtSmallSignalSettingsWidget", u" s", None))
        pass
    # retranslateUi


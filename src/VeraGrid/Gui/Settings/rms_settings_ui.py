# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'rms_settings_ui.ui'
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
    QSpacerItem, QSpinBox, QWidget)
from VeraGrid.Gui.Icons.icons_rc import *

class Ui_RmsSettingsWidget(object):
    def setupUi(self, RmsSettingsWidget):
        if not RmsSettingsWidget.objectName():
            RmsSettingsWidget.setObjectName(u"RmsSettingsWidget")
        self.gridLayout_33 = QGridLayout(RmsSettingsWidget)
        self.gridLayout_33.setObjectName(u"gridLayout_33")
        self.gridLayout_33.setContentsMargins(9, 9, 9, 9)
        self.line_62 = QFrame(RmsSettingsWidget)
        self.line_62.setObjectName(u"line_62")
        palette = QPalette()
        brush = QBrush(QColor(186, 189, 182, 255))
        brush.setStyle(Qt.BrushStyle.SolidPattern)
        palette.setBrush(QPalette.ColorGroup.Active, QPalette.ColorRole.WindowText, brush)
        palette.setBrush(QPalette.ColorGroup.Inactive, QPalette.ColorRole.WindowText, brush)
        brush1 = QBrush(QColor(190, 190, 190, 255))
        brush1.setStyle(Qt.BrushStyle.SolidPattern)
        palette.setBrush(QPalette.ColorGroup.Disabled, QPalette.ColorRole.WindowText, brush1)
        self.line_62.setPalette(palette)
        self.line_62.setFrameShadow(QFrame.Shadow.Plain)
        self.line_62.setLineWidth(4)
        self.line_62.setFrameShape(QFrame.Shape.HLine)

        self.gridLayout_33.addWidget(self.line_62, 1, 0, 1, 3)

        self.frame_111 = QFrame(RmsSettingsWidget)
        self.frame_111.setObjectName(u"frame_111")
        self.frame_111.setFrameShape(QFrame.Shape.NoFrame)
        self.frame_111.setFrameShadow(QFrame.Shadow.Raised)
        self.horizontalLayout_52 = QHBoxLayout(self.frame_111)
        self.horizontalLayout_52.setObjectName(u"horizontalLayout_52")
        self.horizontalLayout_52.setContentsMargins(0, 0, 0, 0)
        self.label_408 = QLabel(self.frame_111)
        self.label_408.setObjectName(u"label_408")
        palette1 = QPalette()
        brush2 = QBrush(QColor(85, 87, 83, 255))
        brush2.setStyle(Qt.BrushStyle.SolidPattern)
        palette1.setBrush(QPalette.ColorGroup.Active, QPalette.ColorRole.WindowText, brush2)
        palette1.setBrush(QPalette.ColorGroup.Inactive, QPalette.ColorRole.WindowText, brush2)
        palette1.setBrush(QPalette.ColorGroup.Disabled, QPalette.ColorRole.WindowText, brush1)
        self.label_408.setPalette(palette1)
        font = QFont()
        font.setPointSize(16)
        self.label_408.setFont(font)
        self.label_408.setAlignment(Qt.AlignmentFlag.AlignBottom|Qt.AlignmentFlag.AlignLeading|Qt.AlignmentFlag.AlignLeft)

        self.horizontalLayout_52.addWidget(self.label_408)


        self.gridLayout_33.addWidget(self.frame_111, 0, 1, 1, 2)

        self.label_414 = QLabel(RmsSettingsWidget)
        self.label_414.setObjectName(u"label_414")
        self.label_414.setMinimumSize(QSize(24, 24))
        self.label_414.setMaximumSize(QSize(24, 24))
        self.label_414.setPixmap(QPixmap(u":/Icons/icons/dyn.png"))
        self.label_414.setScaledContents(False)

        self.gridLayout_33.addWidget(self.label_414, 0, 0, 1, 1)

        self.frame_113 = QFrame(RmsSettingsWidget)
        self.frame_113.setObjectName(u"frame_113")
        self.frame_113.setFrameShape(QFrame.Shape.NoFrame)
        self.frame_113.setFrameShadow(QFrame.Shadow.Raised)
        self.gridLayout_32 = QGridLayout(self.frame_113)
        self.gridLayout_32.setObjectName(u"gridLayout_32")
        self.gridLayout_32.setContentsMargins(0, 0, 0, 0)
        self.rms_integration_method_comboBox = QComboBox(self.frame_113)
        self.rms_integration_method_comboBox.addItem("")
        self.rms_integration_method_comboBox.addItem("")
        self.rms_integration_method_comboBox.addItem("")
        self.rms_integration_method_comboBox.addItem("")
        self.rms_integration_method_comboBox.addItem("")
        self.rms_integration_method_comboBox.setObjectName(u"rms_integration_method_comboBox")
        self.rms_integration_method_comboBox.setMinimumSize(QSize(200, 0))
        self.rms_integration_method_comboBox.setEditable(False)

        self.gridLayout_32.addWidget(self.rms_integration_method_comboBox, 0, 3, 1, 1)

        self.label_413 = QLabel(self.frame_113)
        self.label_413.setObjectName(u"label_413")

        self.gridLayout_32.addWidget(self.label_413, 1, 0, 1, 3)

        self.label_411 = QLabel(self.frame_113)
        self.label_411.setObjectName(u"label_411")

        self.gridLayout_32.addWidget(self.label_411, 0, 0, 1, 3)

        self.rms_problem_comboBox = QComboBox(self.frame_113)
        self.rms_problem_comboBox.addItem("")
        self.rms_problem_comboBox.addItem("")
        self.rms_problem_comboBox.setObjectName(u"rms_problem_comboBox")

        self.gridLayout_32.addWidget(self.rms_problem_comboBox, 2, 3, 1, 1)

        self.rms_sim_time_spinBox = QDoubleSpinBox(self.frame_113)
        self.rms_sim_time_spinBox.setObjectName(u"rms_sim_time_spinBox")
        self.rms_sim_time_spinBox.setDecimals(4)
        self.rms_sim_time_spinBox.setMinimum(0.000000000000000)
        self.rms_sim_time_spinBox.setMaximum(1000.000000000000000)
        self.rms_sim_time_spinBox.setSingleStep(0.010000000000000)
        self.rms_sim_time_spinBox.setValue(1.000000000000000)

        self.gridLayout_32.addWidget(self.rms_sim_time_spinBox, 4, 3, 1, 1)

        self.tolerance_rms_spinBox = QSpinBox(self.frame_113)
        self.tolerance_rms_spinBox.setObjectName(u"tolerance_rms_spinBox")
        self.tolerance_rms_spinBox.setMinimum(1)
        self.tolerance_rms_spinBox.setMaximum(15)
        self.tolerance_rms_spinBox.setValue(4)

        self.gridLayout_32.addWidget(self.tolerance_rms_spinBox, 3, 3, 1, 1)

        self.rms_h_spinBox = QDoubleSpinBox(self.frame_113)
        self.rms_h_spinBox.setObjectName(u"rms_h_spinBox")
        self.rms_h_spinBox.setDecimals(6)
        self.rms_h_spinBox.setMinimum(0.000000000000000)
        self.rms_h_spinBox.setMaximum(1000.000000000000000)
        self.rms_h_spinBox.setSingleStep(0.001000000000000)
        self.rms_h_spinBox.setValue(0.001000000000000)

        self.gridLayout_32.addWidget(self.rms_h_spinBox, 5, 3, 1, 1)

        self.rms_initialization_method_comboBox = QComboBox(self.frame_113)
        self.rms_initialization_method_comboBox.setObjectName(u"rms_initialization_method_comboBox")

        self.gridLayout_32.addWidget(self.rms_initialization_method_comboBox, 1, 3, 1, 1)

        self.label_412 = QLabel(self.frame_113)
        self.label_412.setObjectName(u"label_412")

        self.gridLayout_32.addWidget(self.label_412, 4, 0, 1, 3)

        self.label_409 = QLabel(self.frame_113)
        self.label_409.setObjectName(u"label_409")

        self.gridLayout_32.addWidget(self.label_409, 3, 0, 1, 3)

        self.label_405 = QLabel(self.frame_113)
        self.label_405.setObjectName(u"label_405")

        self.gridLayout_32.addWidget(self.label_405, 5, 0, 1, 3)

        self.label_439 = QLabel(self.frame_113)
        self.label_439.setObjectName(u"label_439")

        self.gridLayout_32.addWidget(self.label_439, 2, 0, 1, 2)


        self.gridLayout_33.addWidget(self.frame_113, 2, 0, 2, 3)

        self.hspacer_RmsSettingsWidget = QSpacerItem(40, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.gridLayout_33.addItem(self.hspacer_RmsSettingsWidget, 0, 3, 1, 1)

        self.vspacer_RmsSettingsWidget = QSpacerItem(20, 40, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding)

        self.gridLayout_33.addItem(self.vspacer_RmsSettingsWidget, 4, 0, 1, 1)


        self.retranslateUi(RmsSettingsWidget)

        QMetaObject.connectSlotsByName(RmsSettingsWidget)
    # setupUi

    def retranslateUi(self, RmsSettingsWidget):
        self.label_408.setText(QCoreApplication.translate("RmsSettingsWidget", u"RMS", None))
        self.label_414.setText("")
        self.rms_integration_method_comboBox.setItemText(0, QCoreApplication.translate("RmsSettingsWidget", u"implicit euler", None))
        self.rms_integration_method_comboBox.setItemText(1, QCoreApplication.translate("RmsSettingsWidget", u"trapezoid", None))
        self.rms_integration_method_comboBox.setItemText(2, QCoreApplication.translate("RmsSettingsWidget", u"bdf2", None))
        self.rms_integration_method_comboBox.setItemText(3, QCoreApplication.translate("RmsSettingsWidget", u"euler", None))
        self.rms_integration_method_comboBox.setItemText(4, QCoreApplication.translate("RmsSettingsWidget", u"adaptive bdf1-5", None))

        self.label_413.setText(QCoreApplication.translate("RmsSettingsWidget", u"Initialization", None))
        self.label_411.setText(QCoreApplication.translate("RmsSettingsWidget", u"Integration", None))
        self.rms_problem_comboBox.setItemText(0, QCoreApplication.translate("RmsSettingsWidget", u"standard", None))
        self.rms_problem_comboBox.setItemText(1, QCoreApplication.translate("RmsSettingsWidget", u"vectorized", None))

#if QT_CONFIG(tooltip)
        self.rms_sim_time_spinBox.setToolTip(QCoreApplication.translate("RmsSettingsWidget", u"<html><head/><body><p>Initial time for the simulation. </p><p>In practice this is used to slow down troublesome solutions.</p></body></html>", None))
#endif // QT_CONFIG(tooltip)
        self.rms_sim_time_spinBox.setSuffix(QCoreApplication.translate("RmsSettingsWidget", u" s", None))
#if QT_CONFIG(tooltip)
        self.tolerance_rms_spinBox.setToolTip(QCoreApplication.translate("RmsSettingsWidget", u"<html><head/><body><p>Error tolerance of the method</p></body></html>", None))
#endif // QT_CONFIG(tooltip)
        self.tolerance_rms_spinBox.setPrefix(QCoreApplication.translate("RmsSettingsWidget", u"1e-", None))
#if QT_CONFIG(tooltip)
        self.rms_h_spinBox.setToolTip(QCoreApplication.translate("RmsSettingsWidget", u"<html><head/><body><p>Initial time for the simulation. </p><p>In practice this is used to slow down troublesome solutions.</p></body></html>", None))
#endif // QT_CONFIG(tooltip)
        self.rms_h_spinBox.setSuffix(QCoreApplication.translate("RmsSettingsWidget", u" s", None))
        self.label_412.setText(QCoreApplication.translate("RmsSettingsWidget", u"Simulation time", None))
        self.label_409.setText(QCoreApplication.translate("RmsSettingsWidget", u"Tolerance", None))
        self.label_405.setText(QCoreApplication.translate("RmsSettingsWidget", u"Time step", None))
        self.label_439.setText(QCoreApplication.translate("RmsSettingsWidget", u"Problem", None))
        pass
    # retranslateUi


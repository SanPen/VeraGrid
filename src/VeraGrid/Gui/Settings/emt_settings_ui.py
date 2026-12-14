# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'emt_settings_ui.ui'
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

class Ui_EmtSettingsWidget(object):
    def setupUi(self, EmtSettingsWidget):
        if not EmtSettingsWidget.objectName():
            EmtSettingsWidget.setObjectName(u"EmtSettingsWidget")
        self.gridLayout_41 = QGridLayout(EmtSettingsWidget)
        self.gridLayout_41.setObjectName(u"gridLayout_41")
        self.gridLayout_41.setContentsMargins(9, 9, 9, 9)
        self.line_67 = QFrame(EmtSettingsWidget)
        self.line_67.setObjectName(u"line_67")
        palette = QPalette()
        brush = QBrush(QColor(186, 189, 182, 255))
        brush.setStyle(Qt.BrushStyle.SolidPattern)
        palette.setBrush(QPalette.ColorGroup.Active, QPalette.ColorRole.WindowText, brush)
        palette.setBrush(QPalette.ColorGroup.Inactive, QPalette.ColorRole.WindowText, brush)
        brush1 = QBrush(QColor(190, 190, 190, 255))
        brush1.setStyle(Qt.BrushStyle.SolidPattern)
        palette.setBrush(QPalette.ColorGroup.Disabled, QPalette.ColorRole.WindowText, brush1)
        self.line_67.setPalette(palette)
        self.line_67.setFrameShadow(QFrame.Shadow.Plain)
        self.line_67.setLineWidth(4)
        self.line_67.setFrameShape(QFrame.Shape.HLine)

        self.gridLayout_41.addWidget(self.line_67, 1, 0, 1, 3)

        self.frame_115 = QFrame(EmtSettingsWidget)
        self.frame_115.setObjectName(u"frame_115")
        self.frame_115.setFrameShape(QFrame.Shape.NoFrame)
        self.frame_115.setFrameShadow(QFrame.Shadow.Raised)
        self.horizontalLayout_54 = QHBoxLayout(self.frame_115)
        self.horizontalLayout_54.setObjectName(u"horizontalLayout_54")
        self.horizontalLayout_54.setContentsMargins(0, 0, 0, 0)
        self.label_427 = QLabel(self.frame_115)
        self.label_427.setObjectName(u"label_427")
        palette1 = QPalette()
        brush2 = QBrush(QColor(85, 87, 83, 255))
        brush2.setStyle(Qt.BrushStyle.SolidPattern)
        palette1.setBrush(QPalette.ColorGroup.Active, QPalette.ColorRole.WindowText, brush2)
        palette1.setBrush(QPalette.ColorGroup.Inactive, QPalette.ColorRole.WindowText, brush2)
        palette1.setBrush(QPalette.ColorGroup.Disabled, QPalette.ColorRole.WindowText, brush1)
        self.label_427.setPalette(palette1)
        font = QFont()
        font.setPointSize(16)
        self.label_427.setFont(font)
        self.label_427.setAlignment(Qt.AlignmentFlag.AlignBottom|Qt.AlignmentFlag.AlignLeading|Qt.AlignmentFlag.AlignLeft)

        self.horizontalLayout_54.addWidget(self.label_427)


        self.gridLayout_41.addWidget(self.frame_115, 0, 1, 1, 2)

        self.label_428 = QLabel(EmtSettingsWidget)
        self.label_428.setObjectName(u"label_428")
        self.label_428.setMinimumSize(QSize(24, 24))
        self.label_428.setMaximumSize(QSize(24, 24))
        self.label_428.setPixmap(QPixmap(u":/Icons/icons/dyn_emt.png"))
        self.label_428.setScaledContents(False)

        self.gridLayout_41.addWidget(self.label_428, 0, 0, 1, 1)

        self.frame_116 = QFrame(EmtSettingsWidget)
        self.frame_116.setObjectName(u"frame_116")
        self.frame_116.setFrameShape(QFrame.Shape.NoFrame)
        self.frame_116.setFrameShadow(QFrame.Shadow.Raised)
        self.label_49 = QLabel(self.frame_116)
        self.label_49.setObjectName(u"label_49")
        self.label_49.setGeometry(QRect(9, 189, 16, 16))
        self.gridLayout_5 = QGridLayout(self.frame_116)
        self.gridLayout_5.setObjectName(u"gridLayout_5")
        self.gridLayout_5.setContentsMargins(0, 0, 0, 0)
        self.emt_sim_time_spinBox = QDoubleSpinBox(self.frame_116)
        self.emt_sim_time_spinBox.setObjectName(u"emt_sim_time_spinBox")
        self.emt_sim_time_spinBox.setDecimals(4)
        self.emt_sim_time_spinBox.setMinimum(0.000000000000000)
        self.emt_sim_time_spinBox.setMaximum(1000.000000000000000)
        self.emt_sim_time_spinBox.setSingleStep(0.010000000000000)
        self.emt_sim_time_spinBox.setValue(0.010000000000000)

        self.gridLayout_5.addWidget(self.emt_sim_time_spinBox, 5, 3, 1, 1)

        self.tolerance_emt_spinBox = QSpinBox(self.frame_116)
        self.tolerance_emt_spinBox.setObjectName(u"tolerance_emt_spinBox")
        self.tolerance_emt_spinBox.setMinimum(1)
        self.tolerance_emt_spinBox.setMaximum(15)
        self.tolerance_emt_spinBox.setValue(4)

        self.gridLayout_5.addWidget(self.tolerance_emt_spinBox, 4, 3, 1, 1)

        self.label_440 = QLabel(self.frame_116)
        self.label_440.setObjectName(u"label_440")

        self.gridLayout_5.addWidget(self.label_440, 2, 0, 1, 2)

        self.label_434 = QLabel(self.frame_116)
        self.label_434.setObjectName(u"label_434")

        self.gridLayout_5.addWidget(self.label_434, 4, 0, 1, 2)

        self.emt_integration_method_comboBox = QComboBox(self.frame_116)
        self.emt_integration_method_comboBox.addItem("")
        self.emt_integration_method_comboBox.addItem("")
        self.emt_integration_method_comboBox.addItem("")
        self.emt_integration_method_comboBox.setObjectName(u"emt_integration_method_comboBox")
        self.emt_integration_method_comboBox.setMinimumSize(QSize(200, 0))
        self.emt_integration_method_comboBox.setEditable(False)

        self.gridLayout_5.addWidget(self.emt_integration_method_comboBox, 0, 3, 1, 1)

        self.emt_initialization_method_comboBox = QComboBox(self.frame_116)
        self.emt_initialization_method_comboBox.setObjectName(u"emt_initialization_method_comboBox")

        self.gridLayout_5.addWidget(self.emt_initialization_method_comboBox, 1, 3, 1, 1)

        self.label_438 = QLabel(self.frame_116)
        self.label_438.setObjectName(u"label_438")

        self.gridLayout_5.addWidget(self.label_438, 3, 0, 1, 1)

        self.label_432 = QLabel(self.frame_116)
        self.label_432.setObjectName(u"label_432")

        self.gridLayout_5.addWidget(self.label_432, 0, 0, 1, 2)

        self.label_435 = QLabel(self.frame_116)
        self.label_435.setObjectName(u"label_435")

        self.gridLayout_5.addWidget(self.label_435, 5, 0, 1, 3)

        self.label_436 = QLabel(self.frame_116)
        self.label_436.setObjectName(u"label_436")

        self.gridLayout_5.addWidget(self.label_436, 6, 0, 1, 2)

        self.emt_problem_comboBox = QComboBox(self.frame_116)
        self.emt_problem_comboBox.addItem("")
        self.emt_problem_comboBox.addItem("")
        self.emt_problem_comboBox.setObjectName(u"emt_problem_comboBox")

        self.gridLayout_5.addWidget(self.emt_problem_comboBox, 2, 3, 1, 1)

        self.emt_h_spinBox = QDoubleSpinBox(self.frame_116)
        self.emt_h_spinBox.setObjectName(u"emt_h_spinBox")
        self.emt_h_spinBox.setDecimals(8)
        self.emt_h_spinBox.setMinimum(0.000000000000000)
        self.emt_h_spinBox.setMaximum(1000.000000000000000)
        self.emt_h_spinBox.setSingleStep(0.001000000000000)
        self.emt_h_spinBox.setValue(0.000001000000000)

        self.gridLayout_5.addWidget(self.emt_h_spinBox, 6, 3, 1, 1)

        self.label_433 = QLabel(self.frame_116)
        self.label_433.setObjectName(u"label_433")

        self.gridLayout_5.addWidget(self.label_433, 1, 0, 1, 2)

        self.emt_solver_type_comboBox = QComboBox(self.frame_116)
        self.emt_solver_type_comboBox.setObjectName(u"emt_solver_type_comboBox")

        self.gridLayout_5.addWidget(self.emt_solver_type_comboBox, 3, 3, 1, 1)


        self.gridLayout_41.addWidget(self.frame_116, 2, 0, 2, 3)

        self.hspacer_EmtSettingsWidget = QSpacerItem(40, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.gridLayout_41.addItem(self.hspacer_EmtSettingsWidget, 0, 3, 1, 1)

        self.vspacer_EmtSettingsWidget = QSpacerItem(20, 40, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding)

        self.gridLayout_41.addItem(self.vspacer_EmtSettingsWidget, 4, 0, 1, 1)


        self.retranslateUi(EmtSettingsWidget)

        QMetaObject.connectSlotsByName(EmtSettingsWidget)
    # setupUi

    def retranslateUi(self, EmtSettingsWidget):
        self.label_427.setText(QCoreApplication.translate("EmtSettingsWidget", u"EMT", None))
        self.label_428.setText("")
        self.label_49.setText("")
#if QT_CONFIG(tooltip)
        self.emt_sim_time_spinBox.setToolTip(QCoreApplication.translate("EmtSettingsWidget", u"<html><head/><body><p>Initial time for the simulation. </p><p>In practice this is used to slow down troublesome solutions.</p></body></html>", None))
#endif // QT_CONFIG(tooltip)
        self.emt_sim_time_spinBox.setSuffix(QCoreApplication.translate("EmtSettingsWidget", u" s", None))
#if QT_CONFIG(tooltip)
        self.tolerance_emt_spinBox.setToolTip(QCoreApplication.translate("EmtSettingsWidget", u"<html><head/><body><p>Error tolerance of the method</p></body></html>", None))
#endif // QT_CONFIG(tooltip)
        self.tolerance_emt_spinBox.setPrefix(QCoreApplication.translate("EmtSettingsWidget", u"1e-", None))
        self.label_440.setText(QCoreApplication.translate("EmtSettingsWidget", u"Problem", None))
        self.label_434.setText(QCoreApplication.translate("EmtSettingsWidget", u"Tolerance", None))
        self.emt_integration_method_comboBox.setItemText(0, QCoreApplication.translate("EmtSettingsWidget", u"trapezoid", None))
        self.emt_integration_method_comboBox.setItemText(1, QCoreApplication.translate("EmtSettingsWidget", u"implicit euler", None))
        self.emt_integration_method_comboBox.setItemText(2, QCoreApplication.translate("EmtSettingsWidget", u"bdf2", None))

        self.emt_integration_method_comboBox.setCurrentText(QCoreApplication.translate("EmtSettingsWidget", u"trapezoid", None))
        self.label_438.setText(QCoreApplication.translate("EmtSettingsWidget", u"Solver", None))
        self.label_432.setText(QCoreApplication.translate("EmtSettingsWidget", u"Integration", None))
        self.label_435.setText(QCoreApplication.translate("EmtSettingsWidget", u"Simulation time", None))
        self.label_436.setText(QCoreApplication.translate("EmtSettingsWidget", u"Time step", None))
        self.emt_problem_comboBox.setItemText(0, QCoreApplication.translate("EmtSettingsWidget", u"standard", None))
        self.emt_problem_comboBox.setItemText(1, QCoreApplication.translate("EmtSettingsWidget", u"vectorized", None))

#if QT_CONFIG(tooltip)
        self.emt_h_spinBox.setToolTip(QCoreApplication.translate("EmtSettingsWidget", u"<html><head/><body><p>Initial time for the simulation. </p><p>In practice this is used to slow down troublesome solutions.</p></body></html>", None))
#endif // QT_CONFIG(tooltip)
        self.emt_h_spinBox.setSuffix(QCoreApplication.translate("EmtSettingsWidget", u" s", None))
        self.label_433.setText(QCoreApplication.translate("EmtSettingsWidget", u"Initialization", None))
        pass
    # retranslateUi


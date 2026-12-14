# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'opf_nonlinear_settings_ui.ui'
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
from PySide6.QtWidgets import (QApplication, QCheckBox, QComboBox, QDoubleSpinBox,
    QFrame, QGridLayout, QHBoxLayout, QLabel,
    QSizePolicy, QSpacerItem, QSpinBox, QWidget)
from VeraGrid.Gui.Icons.icons_rc import *

class Ui_OpfNonlinearSettingsWidget(object):
    def setupUi(self, OpfNonlinearSettingsWidget):
        if not OpfNonlinearSettingsWidget.objectName():
            OpfNonlinearSettingsWidget.setObjectName(u"OpfNonlinearSettingsWidget")
        self.outerGrid_OpfNonlinearSettingsWidget = QGridLayout(OpfNonlinearSettingsWidget)
        self.outerGrid_OpfNonlinearSettingsWidget.setObjectName(u"outerGrid_OpfNonlinearSettingsWidget")
        self.outerGrid_OpfNonlinearSettingsWidget.setContentsMargins(9, 9, 9, 9)
        self.headerFrame_OpfNonlinearSettingsWidget = QFrame(OpfNonlinearSettingsWidget)
        self.headerFrame_OpfNonlinearSettingsWidget.setObjectName(u"headerFrame_OpfNonlinearSettingsWidget")
        self.headerFrame_OpfNonlinearSettingsWidget.setFrameShape(QFrame.Shape.NoFrame)
        self.headerFrame_OpfNonlinearSettingsWidget.setFrameShadow(QFrame.Shadow.Raised)
        self.headerLayout_OpfNonlinearSettingsWidget = QHBoxLayout(self.headerFrame_OpfNonlinearSettingsWidget)
        self.headerLayout_OpfNonlinearSettingsWidget.setObjectName(u"headerLayout_OpfNonlinearSettingsWidget")
        self.headerLayout_OpfNonlinearSettingsWidget.setContentsMargins(0, 0, 0, 0)
        self.headerIcon_OpfNonlinearSettingsWidget = QLabel(self.headerFrame_OpfNonlinearSettingsWidget)
        self.headerIcon_OpfNonlinearSettingsWidget.setObjectName(u"headerIcon_OpfNonlinearSettingsWidget")
        self.headerIcon_OpfNonlinearSettingsWidget.setMinimumSize(QSize(24, 24))
        self.headerIcon_OpfNonlinearSettingsWidget.setMaximumSize(QSize(24, 24))
        self.headerIcon_OpfNonlinearSettingsWidget.setPixmap(QPixmap(u":/Icons/icons/dcopf.png"))
        self.headerIcon_OpfNonlinearSettingsWidget.setScaledContents(False)

        self.headerLayout_OpfNonlinearSettingsWidget.addWidget(self.headerIcon_OpfNonlinearSettingsWidget)

        self.headerTitle_OpfNonlinearSettingsWidget = QLabel(self.headerFrame_OpfNonlinearSettingsWidget)
        self.headerTitle_OpfNonlinearSettingsWidget.setObjectName(u"headerTitle_OpfNonlinearSettingsWidget")
        palette = QPalette()
        brush = QBrush(QColor(85, 87, 83, 255))
        brush.setStyle(Qt.BrushStyle.SolidPattern)
        palette.setBrush(QPalette.ColorGroup.Active, QPalette.ColorRole.WindowText, brush)
        palette.setBrush(QPalette.ColorGroup.Inactive, QPalette.ColorRole.WindowText, brush)
        brush1 = QBrush(QColor(190, 190, 190, 255))
        brush1.setStyle(Qt.BrushStyle.SolidPattern)
        palette.setBrush(QPalette.ColorGroup.Disabled, QPalette.ColorRole.WindowText, brush1)
        self.headerTitle_OpfNonlinearSettingsWidget.setPalette(palette)
        font = QFont()
        font.setPointSize(16)
        self.headerTitle_OpfNonlinearSettingsWidget.setFont(font)

        self.headerLayout_OpfNonlinearSettingsWidget.addWidget(self.headerTitle_OpfNonlinearSettingsWidget)


        self.outerGrid_OpfNonlinearSettingsWidget.addWidget(self.headerFrame_OpfNonlinearSettingsWidget, 0, 0, 1, 1)

        self.headerLine_OpfNonlinearSettingsWidget = QFrame(OpfNonlinearSettingsWidget)
        self.headerLine_OpfNonlinearSettingsWidget.setObjectName(u"headerLine_OpfNonlinearSettingsWidget")
        palette1 = QPalette()
        brush2 = QBrush(QColor(186, 189, 182, 255))
        brush2.setStyle(Qt.BrushStyle.SolidPattern)
        palette1.setBrush(QPalette.ColorGroup.Active, QPalette.ColorRole.WindowText, brush2)
        palette1.setBrush(QPalette.ColorGroup.Inactive, QPalette.ColorRole.WindowText, brush2)
        palette1.setBrush(QPalette.ColorGroup.Disabled, QPalette.ColorRole.WindowText, brush1)
        self.headerLine_OpfNonlinearSettingsWidget.setPalette(palette1)
        self.headerLine_OpfNonlinearSettingsWidget.setFrameShadow(QFrame.Shadow.Plain)
        self.headerLine_OpfNonlinearSettingsWidget.setLineWidth(4)
        self.headerLine_OpfNonlinearSettingsWidget.setFrameShape(QFrame.Shape.HLine)

        self.outerGrid_OpfNonlinearSettingsWidget.addWidget(self.headerLine_OpfNonlinearSettingsWidget, 1, 0, 1, 1)

        self.bodyFrame_OpfNonlinearSettingsWidget = QFrame(OpfNonlinearSettingsWidget)
        self.bodyFrame_OpfNonlinearSettingsWidget.setObjectName(u"bodyFrame_OpfNonlinearSettingsWidget")
        self.bodyFrame_OpfNonlinearSettingsWidget.setFrameShape(QFrame.Shape.NoFrame)
        self.bodyFrame_OpfNonlinearSettingsWidget.setFrameShadow(QFrame.Shadow.Raised)
        self.vlayout_OpfNonlinearSettingsWidget = QGridLayout(self.bodyFrame_OpfNonlinearSettingsWidget)
        self.vlayout_OpfNonlinearSettingsWidget.setObjectName(u"vlayout_OpfNonlinearSettingsWidget")
        self.vlayout_OpfNonlinearSettingsWidget.setContentsMargins(0, 0, 0, 0)
        self.groupBox_3 = QFrame(self.bodyFrame_OpfNonlinearSettingsWidget)
        self.groupBox_3.setObjectName(u"groupBox_3")
        font1 = QFont()
        font1.setPointSize(12)
        font1.setBold(False)
        self.groupBox_3.setFont(font1)
        self.groupBox_3.setFrameShape(QFrame.Shape.NoFrame)
        self.groupBox_3.setFrameShadow(QFrame.Shadow.Raised)
        self.gridLayout_27 = QGridLayout(self.groupBox_3)
        self.gridLayout_27.setObjectName(u"gridLayout_27")
        self.gridLayout_27.setContentsMargins(0, 0, 0, 0)
        self.verticalSpacer_21 = QSpacerItem(20, 40, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding)

        self.gridLayout_27.addItem(self.verticalSpacer_21, 8, 0, 1, 1)

        self.label_129 = QLabel(self.groupBox_3)
        self.label_129.setObjectName(u"label_129")
        font2 = QFont()
        font2.setPointSize(10)
        font2.setBold(False)
        self.label_129.setFont(font2)

        self.gridLayout_27.addWidget(self.label_129, 2, 0, 1, 1)

        self.ips_initialize_with_pf_checkBox = QCheckBox(self.groupBox_3)
        self.ips_initialize_with_pf_checkBox.setObjectName(u"ips_initialize_with_pf_checkBox")
        self.ips_initialize_with_pf_checkBox.setFont(font2)

        self.gridLayout_27.addWidget(self.ips_initialize_with_pf_checkBox, 6, 0, 1, 2)

        self.ips_method_comboBox = QComboBox(self.groupBox_3)
        self.ips_method_comboBox.setObjectName(u"ips_method_comboBox")
        self.ips_method_comboBox.setFont(font2)

        self.gridLayout_27.addWidget(self.ips_method_comboBox, 0, 1, 1, 1)

        self.ips_iterations_spinBox = QSpinBox(self.groupBox_3)
        self.ips_iterations_spinBox.setObjectName(u"ips_iterations_spinBox")
        self.ips_iterations_spinBox.setFont(font2)
        self.ips_iterations_spinBox.setMinimum(1)
        self.ips_iterations_spinBox.setMaximum(9999999)
        self.ips_iterations_spinBox.setValue(100)

        self.gridLayout_27.addWidget(self.ips_iterations_spinBox, 2, 1, 1, 1)

        self.label_130 = QLabel(self.groupBox_3)
        self.label_130.setObjectName(u"label_130")

        self.gridLayout_27.addWidget(self.label_130, 5, 0, 1, 1)

        self.label_126 = QLabel(self.groupBox_3)
        self.label_126.setObjectName(u"label_126")
        self.label_126.setFont(font2)

        self.gridLayout_27.addWidget(self.label_126, 1, 0, 1, 1)

        self.ips_tolerance_spinBox = QSpinBox(self.groupBox_3)
        self.ips_tolerance_spinBox.setObjectName(u"ips_tolerance_spinBox")
        self.ips_tolerance_spinBox.setFont(font2)
        self.ips_tolerance_spinBox.setMinimum(1)
        self.ips_tolerance_spinBox.setMaximum(15)
        self.ips_tolerance_spinBox.setValue(4)

        self.gridLayout_27.addWidget(self.ips_tolerance_spinBox, 1, 1, 1, 1)

        self.label_125 = QLabel(self.groupBox_3)
        self.label_125.setObjectName(u"label_125")
        self.label_125.setFont(font2)

        self.gridLayout_27.addWidget(self.label_125, 0, 0, 1, 1)

        self.ips_trust_radius_doubleSpinBox = QDoubleSpinBox(self.groupBox_3)
        self.ips_trust_radius_doubleSpinBox.setObjectName(u"ips_trust_radius_doubleSpinBox")
        self.ips_trust_radius_doubleSpinBox.setFont(font2)
        self.ips_trust_radius_doubleSpinBox.setDecimals(4)
        self.ips_trust_radius_doubleSpinBox.setSingleStep(0.100000000000000)
        self.ips_trust_radius_doubleSpinBox.setValue(1.000000000000000)

        self.gridLayout_27.addWidget(self.ips_trust_radius_doubleSpinBox, 3, 1, 1, 1)

        self.label_127 = QLabel(self.groupBox_3)
        self.label_127.setObjectName(u"label_127")
        self.label_127.setFont(font2)

        self.gridLayout_27.addWidget(self.label_127, 3, 0, 1, 1)

        self.ips_control_Qlimits_checkBox = QCheckBox(self.groupBox_3)
        self.ips_control_Qlimits_checkBox.setObjectName(u"ips_control_Qlimits_checkBox")
        self.ips_control_Qlimits_checkBox.setFont(font2)

        self.gridLayout_27.addWidget(self.ips_control_Qlimits_checkBox, 7, 0, 1, 2)


        self.vlayout_OpfNonlinearSettingsWidget.addWidget(self.groupBox_3, 0, 0, 1, 1)


        self.outerGrid_OpfNonlinearSettingsWidget.addWidget(self.bodyFrame_OpfNonlinearSettingsWidget, 2, 0, 1, 1)

        self.hspacer_OpfNonlinearSettingsWidget = QSpacerItem(40, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.outerGrid_OpfNonlinearSettingsWidget.addItem(self.hspacer_OpfNonlinearSettingsWidget, 2, 1, 1, 1)

        self.vspacer_OpfNonlinearSettingsWidget = QSpacerItem(20, 40, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding)

        self.outerGrid_OpfNonlinearSettingsWidget.addItem(self.vspacer_OpfNonlinearSettingsWidget, 3, 0, 1, 1)


        self.retranslateUi(OpfNonlinearSettingsWidget)

        QMetaObject.connectSlotsByName(OpfNonlinearSettingsWidget)
    # setupUi

    def retranslateUi(self, OpfNonlinearSettingsWidget):
        self.headerIcon_OpfNonlinearSettingsWidget.setText("")
        self.headerTitle_OpfNonlinearSettingsWidget.setText(QCoreApplication.translate("OpfNonlinearSettingsWidget", u"OPF Nonlinear", None))
#if QT_CONFIG(tooltip)
        self.label_129.setToolTip(QCoreApplication.translate("OpfNonlinearSettingsWidget", u"Interior point solver maximum number of iterations", None))
#endif // QT_CONFIG(tooltip)
        self.label_129.setText(QCoreApplication.translate("OpfNonlinearSettingsWidget", u"Iterations", None))
#if QT_CONFIG(tooltip)
        self.ips_initialize_with_pf_checkBox.setToolTip(QCoreApplication.translate("OpfNonlinearSettingsWidget", u"Initialize the interior point OPF with the power flow solution", None))
#endif // QT_CONFIG(tooltip)
        self.ips_initialize_with_pf_checkBox.setText(QCoreApplication.translate("OpfNonlinearSettingsWidget", u"Initialize with power flow", None))
#if QT_CONFIG(tooltip)
        self.ips_iterations_spinBox.setToolTip(QCoreApplication.translate("OpfNonlinearSettingsWidget", u"Number of iterations of the method", None))
#endif // QT_CONFIG(tooltip)
        self.label_130.setText("")
#if QT_CONFIG(tooltip)
        self.label_126.setToolTip(QCoreApplication.translate("OpfNonlinearSettingsWidget", u"Interior point solver tolerance", None))
#endif // QT_CONFIG(tooltip)
        self.label_126.setText(QCoreApplication.translate("OpfNonlinearSettingsWidget", u"Tolerance", None))
#if QT_CONFIG(tooltip)
        self.ips_tolerance_spinBox.setToolTip(QCoreApplication.translate("OpfNonlinearSettingsWidget", u"<html><head/><body><p>Error tolerance of the method</p></body></html>", None))
#endif // QT_CONFIG(tooltip)
        self.ips_tolerance_spinBox.setPrefix(QCoreApplication.translate("OpfNonlinearSettingsWidget", u"1e-", None))
#if QT_CONFIG(tooltip)
        self.label_125.setToolTip(QCoreApplication.translate("OpfNonlinearSettingsWidget", u"Interior point solver method", None))
#endif // QT_CONFIG(tooltip)
        self.label_125.setText(QCoreApplication.translate("OpfNonlinearSettingsWidget", u"IPS method", None))
#if QT_CONFIG(tooltip)
        self.ips_trust_radius_doubleSpinBox.setToolTip(QCoreApplication.translate("OpfNonlinearSettingsWidget", u"<html><head/><body><p>Factor that multiplies each increment solution. </p><p>In practice this is used to slow down troublesome solutions.</p></body></html>", None))
#endif // QT_CONFIG(tooltip)
#if QT_CONFIG(tooltip)
        self.label_127.setToolTip(QCoreApplication.translate("OpfNonlinearSettingsWidget", u"Interior point trust radius", None))
#endif // QT_CONFIG(tooltip)
        self.label_127.setText(QCoreApplication.translate("OpfNonlinearSettingsWidget", u"Trust radius", None))
#if QT_CONFIG(tooltip)
        self.ips_control_Qlimits_checkBox.setToolTip(QCoreApplication.translate("OpfNonlinearSettingsWidget", u"General switch for reactive power limits control in the nonlinear optimal power flow", None))
#endif // QT_CONFIG(tooltip)
        self.ips_control_Qlimits_checkBox.setText(QCoreApplication.translate("OpfNonlinearSettingsWidget", u"Control Q limits", None))
        pass
    # retranslateUi


# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'power_flow_settings_ui.ui'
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
    QFrame, QGridLayout, QLabel, QPushButton,
    QSizePolicy, QSpacerItem, QSpinBox, QWidget)
from VeraGrid.Gui.Icons.icons_rc import *

class Ui_PowerFlowSettingsWidget(object):
    def setupUi(self, PowerFlowSettingsWidget):
        if not PowerFlowSettingsWidget.objectName():
            PowerFlowSettingsWidget.setObjectName(u"PowerFlowSettingsWidget")
        self.gridLayout_PowerFlowSettingsWidget = QGridLayout(PowerFlowSettingsWidget)
        self.gridLayout_PowerFlowSettingsWidget.setObjectName(u"gridLayout_PowerFlowSettingsWidget")
        self.gridLayout_PowerFlowSettingsWidget.setContentsMargins(9, 9, 9, 9)
        self.label_63 = QLabel(PowerFlowSettingsWidget)
        self.label_63.setObjectName(u"label_63")
        self.label_63.setMinimumSize(QSize(24, 24))
        self.label_63.setMaximumSize(QSize(24, 24))
        self.label_63.setPixmap(QPixmap(u":/Icons/icons/pf.png"))
        self.label_63.setScaledContents(False)

        self.gridLayout_PowerFlowSettingsWidget.addWidget(self.label_63, 0, 0, 1, 1)

        self.label_17 = QLabel(PowerFlowSettingsWidget)
        self.label_17.setObjectName(u"label_17")
        palette = QPalette()
        brush = QBrush(QColor(85, 87, 83, 255))
        brush.setStyle(Qt.BrushStyle.SolidPattern)
        palette.setBrush(QPalette.ColorGroup.Active, QPalette.ColorRole.WindowText, brush)
        palette.setBrush(QPalette.ColorGroup.Inactive, QPalette.ColorRole.WindowText, brush)
        brush1 = QBrush(QColor(190, 190, 190, 255))
        brush1.setStyle(Qt.BrushStyle.SolidPattern)
        palette.setBrush(QPalette.ColorGroup.Disabled, QPalette.ColorRole.WindowText, brush1)
        self.label_17.setPalette(palette)
        font = QFont()
        font.setPointSize(16)
        self.label_17.setFont(font)
        self.label_17.setAlignment(Qt.AlignmentFlag.AlignBottom|Qt.AlignmentFlag.AlignLeading|Qt.AlignmentFlag.AlignLeft)

        self.gridLayout_PowerFlowSettingsWidget.addWidget(self.label_17, 0, 1, 1, 1)

        self.line_14 = QFrame(PowerFlowSettingsWidget)
        self.line_14.setObjectName(u"line_14")
        palette1 = QPalette()
        brush2 = QBrush(QColor(186, 189, 182, 255))
        brush2.setStyle(Qt.BrushStyle.SolidPattern)
        palette1.setBrush(QPalette.ColorGroup.Active, QPalette.ColorRole.WindowText, brush2)
        palette1.setBrush(QPalette.ColorGroup.Inactive, QPalette.ColorRole.WindowText, brush2)
        palette1.setBrush(QPalette.ColorGroup.Disabled, QPalette.ColorRole.WindowText, brush1)
        self.line_14.setPalette(palette1)
        self.line_14.setFrameShadow(QFrame.Shadow.Plain)
        self.line_14.setLineWidth(4)
        self.line_14.setFrameShape(QFrame.Shape.HLine)

        self.gridLayout_PowerFlowSettingsWidget.addWidget(self.line_14, 1, 0, 1, 3)

        self.frame_19 = QFrame(PowerFlowSettingsWidget)
        self.frame_19.setObjectName(u"frame_19")
        self.frame_19.setFrameShape(QFrame.Shape.NoFrame)
        self.frame_19.setFrameShadow(QFrame.Shadow.Raised)
        self.gridLayout_22 = QGridLayout(self.frame_19)
        self.gridLayout_22.setObjectName(u"gridLayout_22")
        self.gridLayout_22.setContentsMargins(0, 0, 0, 0)
        self.max_iterations_spinBox = QSpinBox(self.frame_19)
        self.max_iterations_spinBox.setObjectName(u"max_iterations_spinBox")
        self.max_iterations_spinBox.setMinimum(1)
        self.max_iterations_spinBox.setMaximum(1000)
        self.max_iterations_spinBox.setValue(40)

        self.gridLayout_22.addWidget(self.max_iterations_spinBox, 11, 1, 1, 2)

        self.find_automatic_precission_Button = QPushButton(self.frame_19)
        self.find_automatic_precission_Button.setObjectName(u"find_automatic_precission_Button")
        self.find_automatic_precission_Button.setMaximumSize(QSize(30, 16777215))
        icon = QIcon()
        icon.addFile(u":/Icons/icons/calculator.png", QSize(), QIcon.Mode.Normal, QIcon.State.Off)
        self.find_automatic_precission_Button.setIcon(icon)
        self.find_automatic_precission_Button.setFlat(True)

        self.gridLayout_22.addWidget(self.find_automatic_precission_Button, 8, 2, 1, 1)

        self.verticalSpacer_10 = QSpacerItem(20, 40, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding)

        self.gridLayout_22.addItem(self.verticalSpacer_10, 14, 0, 1, 1)

        self.label_6 = QLabel(self.frame_19)
        self.label_6.setObjectName(u"label_6")

        self.gridLayout_22.addWidget(self.label_6, 11, 0, 1, 1)

        self.frame_47 = QFrame(self.frame_19)
        self.frame_47.setObjectName(u"frame_47")
        self.frame_47.setFrameShape(QFrame.Shape.NoFrame)
        self.frame_47.setFrameShadow(QFrame.Shadow.Raised)
        self.gridLayout_38 = QGridLayout(self.frame_47)
        self.gridLayout_38.setObjectName(u"gridLayout_38")
        self.gridLayout_38.setContentsMargins(0, 0, 0, 0)
        self.control_remote_voltage_checkBox = QCheckBox(self.frame_47)
        self.control_remote_voltage_checkBox.setObjectName(u"control_remote_voltage_checkBox")

        self.gridLayout_38.addWidget(self.control_remote_voltage_checkBox, 4, 1, 1, 1)

        self.helm_retry_checkBox = QCheckBox(self.frame_47)
        self.helm_retry_checkBox.setObjectName(u"helm_retry_checkBox")
        self.helm_retry_checkBox.setChecked(True)

        self.gridLayout_38.addWidget(self.helm_retry_checkBox, 0, 1, 1, 1)

        self.control_tap_modules_checkBox = QCheckBox(self.frame_47)
        self.control_tap_modules_checkBox.setObjectName(u"control_tap_modules_checkBox")

        self.gridLayout_38.addWidget(self.control_tap_modules_checkBox, 3, 1, 1, 1)

        self.apply_impedance_tolerances_checkBox = QCheckBox(self.frame_47)
        self.apply_impedance_tolerances_checkBox.setObjectName(u"apply_impedance_tolerances_checkBox")

        self.gridLayout_38.addWidget(self.apply_impedance_tolerances_checkBox, 6, 1, 1, 1)

        self.distributed_slack_checkBox = QCheckBox(self.frame_47)
        self.distributed_slack_checkBox.setObjectName(u"distributed_slack_checkBox")

        self.gridLayout_38.addWidget(self.distributed_slack_checkBox, 2, 1, 1, 1)

        self.initialize_pf_angles_checkBox = QCheckBox(self.frame_47)
        self.initialize_pf_angles_checkBox.setObjectName(u"initialize_pf_angles_checkBox")

        self.gridLayout_38.addWidget(self.initialize_pf_angles_checkBox, 5, 1, 1, 1)

        self.ignore_single_node_islands_checkBox = QCheckBox(self.frame_47)
        self.ignore_single_node_islands_checkBox.setObjectName(u"ignore_single_node_islands_checkBox")
        self.ignore_single_node_islands_checkBox.setChecked(True)

        self.gridLayout_38.addWidget(self.ignore_single_node_islands_checkBox, 0, 0, 1, 1)

        self.use_voltage_guess_checkBox = QCheckBox(self.frame_47)
        self.use_voltage_guess_checkBox.setObjectName(u"use_voltage_guess_checkBox")

        self.gridLayout_38.addWidget(self.use_voltage_guess_checkBox, 1, 0, 1, 1)

        self.addPowerFlowReportCheckBox = QCheckBox(self.frame_47)
        self.addPowerFlowReportCheckBox.setObjectName(u"addPowerFlowReportCheckBox")

        self.gridLayout_38.addWidget(self.addPowerFlowReportCheckBox, 1, 1, 1, 1)

        self.control_q_checkBox = QCheckBox(self.frame_47)
        self.control_q_checkBox.setObjectName(u"control_q_checkBox")

        self.gridLayout_38.addWidget(self.control_q_checkBox, 2, 0, 1, 1)

        self.control_tap_phase_checkBox = QCheckBox(self.frame_47)
        self.control_tap_phase_checkBox.setObjectName(u"control_tap_phase_checkBox")

        self.gridLayout_38.addWidget(self.control_tap_phase_checkBox, 3, 0, 1, 1)

        self.orthogonalize_pf_controls_checkBox = QCheckBox(self.frame_47)
        self.orthogonalize_pf_controls_checkBox.setObjectName(u"orthogonalize_pf_controls_checkBox")

        self.gridLayout_38.addWidget(self.orthogonalize_pf_controls_checkBox, 4, 0, 1, 1)

        self.temperature_correction_checkBox = QCheckBox(self.frame_47)
        self.temperature_correction_checkBox.setObjectName(u"temperature_correction_checkBox")

        self.gridLayout_38.addWidget(self.temperature_correction_checkBox, 5, 0, 1, 1)


        self.gridLayout_22.addWidget(self.frame_47, 13, 0, 1, 3)

        self.muSpinBox = QDoubleSpinBox(self.frame_19)
        self.muSpinBox.setObjectName(u"muSpinBox")
        self.muSpinBox.setDecimals(4)
        self.muSpinBox.setMinimum(0.000100000000000)
        self.muSpinBox.setMaximum(1.000000000000000)
        self.muSpinBox.setSingleStep(0.100000000000000)
        self.muSpinBox.setValue(1.000000000000000)

        self.gridLayout_22.addWidget(self.muSpinBox, 10, 1, 1, 2)

        self.verbositySpinBox = QSpinBox(self.frame_19)
        self.verbositySpinBox.setObjectName(u"verbositySpinBox")
        self.verbositySpinBox.setMaximum(2)

        self.gridLayout_22.addWidget(self.verbositySpinBox, 12, 1, 1, 2)

        self.label_2 = QLabel(self.frame_19)
        self.label_2.setObjectName(u"label_2")

        self.gridLayout_22.addWidget(self.label_2, 0, 0, 1, 1)

        self.label_11 = QLabel(self.frame_19)
        self.label_11.setObjectName(u"label_11")

        self.gridLayout_22.addWidget(self.label_11, 10, 0, 1, 1)

        self.tolerance_spinBox = QSpinBox(self.frame_19)
        self.tolerance_spinBox.setObjectName(u"tolerance_spinBox")
        self.tolerance_spinBox.setMinimum(1)
        self.tolerance_spinBox.setMaximum(15)
        self.tolerance_spinBox.setValue(4)

        self.gridLayout_22.addWidget(self.tolerance_spinBox, 8, 1, 1, 1)

        self.solver_comboBox = QComboBox(self.frame_19)
        self.solver_comboBox.setObjectName(u"solver_comboBox")
        self.solver_comboBox.setMinimumSize(QSize(200, 0))

        self.gridLayout_22.addWidget(self.solver_comboBox, 0, 1, 1, 2)

        self.label_23 = QLabel(self.frame_19)
        self.label_23.setObjectName(u"label_23")

        self.gridLayout_22.addWidget(self.label_23, 12, 0, 1, 1)

        self.label_5 = QLabel(self.frame_19)
        self.label_5.setObjectName(u"label_5")

        self.gridLayout_22.addWidget(self.label_5, 8, 0, 1, 1)

        self.label_16 = QLabel(self.frame_19)
        self.label_16.setObjectName(u"label_16")

        self.gridLayout_22.addWidget(self.label_16, 9, 0, 1, 1)

        self.controls_start_tolerance_spinBox = QSpinBox(self.frame_19)
        self.controls_start_tolerance_spinBox.setObjectName(u"controls_start_tolerance_spinBox")
        self.controls_start_tolerance_spinBox.setMinimum(1)
        self.controls_start_tolerance_spinBox.setMaximum(15)
        self.controls_start_tolerance_spinBox.setValue(2)

        self.gridLayout_22.addWidget(self.controls_start_tolerance_spinBox, 9, 1, 1, 2)


        self.gridLayout_PowerFlowSettingsWidget.addWidget(self.frame_19, 2, 0, 1, 3)

        self.vspacer_PowerFlowSettingsWidget = QSpacerItem(20, 40, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding)

        self.gridLayout_PowerFlowSettingsWidget.addItem(self.vspacer_PowerFlowSettingsWidget, 3, 0, 1, 1)

        self.hspacer_PowerFlowSettingsWidget = QSpacerItem(40, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.gridLayout_PowerFlowSettingsWidget.addItem(self.hspacer_PowerFlowSettingsWidget, 0, 3, 1, 1)


        self.retranslateUi(PowerFlowSettingsWidget)

        QMetaObject.connectSlotsByName(PowerFlowSettingsWidget)
    # setupUi

    def retranslateUi(self, PowerFlowSettingsWidget):
        self.label_63.setText("")
        self.label_17.setText(QCoreApplication.translate("PowerFlowSettingsWidget", u"Power flow", None))
#if QT_CONFIG(tooltip)
        self.max_iterations_spinBox.setToolTip(QCoreApplication.translate("PowerFlowSettingsWidget", u"<html><head/><body><p>Maximum numberof iterations to use.</p><p><br/></p><p>Tipical values: </p><p>Newton Raphson: 5</p><p>Levenberg-Marquards: 20</p><p>Fast decoupled: 10</p><p>Others: 20</p></body></html>", None))
#endif // QT_CONFIG(tooltip)
        self.max_iterations_spinBox.setSuffix(QCoreApplication.translate("PowerFlowSettingsWidget", u" iterations", None))
#if QT_CONFIG(tooltip)
        self.find_automatic_precission_Button.setToolTip(QCoreApplication.translate("PowerFlowSettingsWidget", u"Find the tolerance that best represents the load values for power flow", None))
#endif // QT_CONFIG(tooltip)
        self.find_automatic_precission_Button.setText("")
        self.label_6.setText(QCoreApplication.translate("PowerFlowSettingsWidget", u"Max. iterations", None))
#if QT_CONFIG(tooltip)
        self.control_remote_voltage_checkBox.setToolTip(QCoreApplication.translate("PowerFlowSettingsWidget", u"General switch for generators remote voltage control", None))
#endif // QT_CONFIG(tooltip)
        self.control_remote_voltage_checkBox.setText(QCoreApplication.translate("PowerFlowSettingsWidget", u"Control remote voltage", None))
#if QT_CONFIG(tooltip)
        self.helm_retry_checkBox.setToolTip(QCoreApplication.translate("PowerFlowSettingsWidget", u"<html><head/><body><p>If the selected method does not converge, try a list of methods that may help</p></body></html>", None))
#endif // QT_CONFIG(tooltip)
        self.helm_retry_checkBox.setText(QCoreApplication.translate("PowerFlowSettingsWidget", u"Retry with other methods", None))
#if QT_CONFIG(tooltip)
        self.control_tap_modules_checkBox.setToolTip(QCoreApplication.translate("PowerFlowSettingsWidget", u"General switch for branches tap module control", None))
#endif // QT_CONFIG(tooltip)
        self.control_tap_modules_checkBox.setText(QCoreApplication.translate("PowerFlowSettingsWidget", u"Control tap module", None))
        self.apply_impedance_tolerances_checkBox.setText(QCoreApplication.translate("PowerFlowSettingsWidget", u"Apply impedance tolerances", None))
#if QT_CONFIG(tooltip)
        self.distributed_slack_checkBox.setToolTip(QCoreApplication.translate("PowerFlowSettingsWidget", u"<html><head/><body><p>If active, the slack power is distributed among the generators according to their installed power &quot;Snom&quot;</p></body></html>", None))
#endif // QT_CONFIG(tooltip)
        self.distributed_slack_checkBox.setText(QCoreApplication.translate("PowerFlowSettingsWidget", u"Distributed slack", None))
#if QT_CONFIG(tooltip)
        self.initialize_pf_angles_checkBox.setToolTip(QCoreApplication.translate("PowerFlowSettingsWidget", u"If checked, the power flow solution is initialized with a linear (so called DC) power flow first", None))
#endif // QT_CONFIG(tooltip)
        self.initialize_pf_angles_checkBox.setText(QCoreApplication.translate("PowerFlowSettingsWidget", u"Initialize angles", None))
#if QT_CONFIG(tooltip)
        self.ignore_single_node_islands_checkBox.setToolTip(QCoreApplication.translate("PowerFlowSettingsWidget", u"If active, the islands of a single node are ignored.", None))
#endif // QT_CONFIG(tooltip)
        self.ignore_single_node_islands_checkBox.setText(QCoreApplication.translate("PowerFlowSettingsWidget", u"Ignore single node islands", None))
#if QT_CONFIG(tooltip)
        self.use_voltage_guess_checkBox.setToolTip(QCoreApplication.translate("PowerFlowSettingsWidget", u"<html><head/><body><p>If active, the Vm0 and Va0 properties of the bus objects are used to initialize the power flow simulation.</p><p>If you need this it is a sign of grid ill conditioning by something else like incorrect impedances of too much loading, specially reactive power that cannot be transported.</p></body></html>", None))
#endif // QT_CONFIG(tooltip)
        self.use_voltage_guess_checkBox.setText(QCoreApplication.translate("PowerFlowSettingsWidget", u"Use voltage guess", None))
#if QT_CONFIG(tooltip)
        self.addPowerFlowReportCheckBox.setToolTip(QCoreApplication.translate("PowerFlowSettingsWidget", u"Add a results report in the logs", None))
#endif // QT_CONFIG(tooltip)
        self.addPowerFlowReportCheckBox.setText(QCoreApplication.translate("PowerFlowSettingsWidget", u"Add report", None))
#if QT_CONFIG(tooltip)
        self.control_q_checkBox.setToolTip(QCoreApplication.translate("PowerFlowSettingsWidget", u"General switch for reactive power limits control", None))
#endif // QT_CONFIG(tooltip)
        self.control_q_checkBox.setText(QCoreApplication.translate("PowerFlowSettingsWidget", u"Control Q limits", None))
#if QT_CONFIG(tooltip)
        self.control_tap_phase_checkBox.setToolTip(QCoreApplication.translate("PowerFlowSettingsWidget", u"General switch for branches tap phase control", None))
#endif // QT_CONFIG(tooltip)
        self.control_tap_phase_checkBox.setText(QCoreApplication.translate("PowerFlowSettingsWidget", u"Control tap phase", None))
#if QT_CONFIG(tooltip)
        self.orthogonalize_pf_controls_checkBox.setToolTip(QCoreApplication.translate("PowerFlowSettingsWidget", u"If checked, the controls are adjusted to their closest tap", None))
#endif // QT_CONFIG(tooltip)
        self.orthogonalize_pf_controls_checkBox.setText(QCoreApplication.translate("PowerFlowSettingsWidget", u"Orthogonalize controls", None))
#if QT_CONFIG(tooltip)
        self.temperature_correction_checkBox.setToolTip(QCoreApplication.translate("PowerFlowSettingsWidget", u"Correct the branches resistance using the temperature", None))
#endif // QT_CONFIG(tooltip)
        self.temperature_correction_checkBox.setText(QCoreApplication.translate("PowerFlowSettingsWidget", u"Apply temperature correction", None))
#if QT_CONFIG(tooltip)
        self.muSpinBox.setToolTip(QCoreApplication.translate("PowerFlowSettingsWidget", u"<html><head/><body><p>Factor that multiplies each increment solution. </p><p>In practice this is used to slow down troublesome solutions.</p></body></html>", None))
#endif // QT_CONFIG(tooltip)
        self.muSpinBox.setSuffix(QCoreApplication.translate("PowerFlowSettingsWidget", u" p.u.", None))
#if QT_CONFIG(tooltip)
        self.verbositySpinBox.setToolTip(QCoreApplication.translate("PowerFlowSettingsWidget", u"Level of console information. 0: None, 1: some information, 2: all the information", None))
#endif // QT_CONFIG(tooltip)
        self.label_2.setText(QCoreApplication.translate("PowerFlowSettingsWidget", u"Solver", None))
        self.label_11.setText(QCoreApplication.translate("PowerFlowSettingsWidget", u"Trust radius", None))
#if QT_CONFIG(tooltip)
        self.tolerance_spinBox.setToolTip(QCoreApplication.translate("PowerFlowSettingsWidget", u"<html><head/><body><p>Error tolerance of the method</p></body></html>", None))
#endif // QT_CONFIG(tooltip)
        self.tolerance_spinBox.setSuffix(QCoreApplication.translate("PowerFlowSettingsWidget", u" p.u.", None))
        self.tolerance_spinBox.setPrefix(QCoreApplication.translate("PowerFlowSettingsWidget", u"1e-", None))
        self.label_23.setText(QCoreApplication.translate("PowerFlowSettingsWidget", u"Verbosity", None))
        self.label_5.setText(QCoreApplication.translate("PowerFlowSettingsWidget", u"Tolerance", None))
        self.label_16.setText(QCoreApplication.translate("PowerFlowSettingsWidget", u"Controls apply after", None))
#if QT_CONFIG(tooltip)
        self.controls_start_tolerance_spinBox.setToolTip(QCoreApplication.translate("PowerFlowSettingsWidget", u"<html><head/><body><p>VeraGrid does not have an &quot;outer loop&quot;<br/>Instead, in iterative numerical methods (Newton-Raphson, Levenberg-Marquardt, Powell Dog Leg) the controls apply after a certain error threshold has been reached.</p></body></html>", None))
#endif // QT_CONFIG(tooltip)
        self.controls_start_tolerance_spinBox.setSuffix(QCoreApplication.translate("PowerFlowSettingsWidget", u" p.u.", None))
        self.controls_start_tolerance_spinBox.setPrefix(QCoreApplication.translate("PowerFlowSettingsWidget", u"1e-", None))
        pass
    # retranslateUi


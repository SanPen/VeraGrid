# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'contingencies_settings_ui.ui'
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
    QListView, QSizePolicy, QSpacerItem, QSpinBox,
    QWidget)
from VeraGrid.Gui.Icons.icons_rc import *

class Ui_ContingenciesSettingsWidget(object):
    def setupUi(self, ContingenciesSettingsWidget):
        if not ContingenciesSettingsWidget.objectName():
            ContingenciesSettingsWidget.setObjectName(u"ContingenciesSettingsWidget")
        ContingenciesSettingsWidget.resize(454, 565)
        self.horizontalLayout_42 = QHBoxLayout(ContingenciesSettingsWidget)
        self.horizontalLayout_42.setObjectName(u"horizontalLayout_42")
        self.horizontalLayout_42.setContentsMargins(9, 9, 9, 9)
        self.frame_76 = QFrame(ContingenciesSettingsWidget)
        self.frame_76.setObjectName(u"frame_76")
        self.frame_76.setFrameShape(QFrame.Shape.NoFrame)
        self.frame_76.setFrameShadow(QFrame.Shadow.Raised)
        self.gridLayout_28 = QGridLayout(self.frame_76)
        self.gridLayout_28.setObjectName(u"gridLayout_28")
        self.gridLayout_28.setContentsMargins(0, 0, 0, 0)
        self.frame_4 = QFrame(self.frame_76)
        self.frame_4.setObjectName(u"frame_4")
        self.frame_4.setFrameShape(QFrame.Shape.NoFrame)
        self.frame_4.setFrameShadow(QFrame.Shadow.Raised)
        self.gridLayout_19 = QGridLayout(self.frame_4)
        self.gridLayout_19.setObjectName(u"gridLayout_19")
        self.gridLayout_19.setContentsMargins(0, 0, 0, 0)

        self.gridLayout_28.addWidget(self.frame_4, 4, 0, 1, 2)

        self.line_25 = QFrame(self.frame_76)
        self.line_25.setObjectName(u"line_25")
        palette = QPalette()
        brush = QBrush(QColor(186, 189, 182, 255))
        brush.setStyle(Qt.BrushStyle.SolidPattern)
        palette.setBrush(QPalette.ColorGroup.Active, QPalette.ColorRole.WindowText, brush)
        palette.setBrush(QPalette.ColorGroup.Inactive, QPalette.ColorRole.WindowText, brush)
        brush1 = QBrush(QColor(190, 190, 190, 255))
        brush1.setStyle(Qt.BrushStyle.SolidPattern)
        palette.setBrush(QPalette.ColorGroup.Disabled, QPalette.ColorRole.WindowText, brush1)
        self.line_25.setPalette(palette)
        self.line_25.setFrameShadow(QFrame.Shadow.Plain)
        self.line_25.setLineWidth(4)
        self.line_25.setFrameShape(QFrame.Shape.HLine)

        self.gridLayout_28.addWidget(self.line_25, 2, 0, 1, 4)

        self.horizontalSpacer_28 = QSpacerItem(828, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.gridLayout_28.addItem(self.horizontalSpacer_28, 3, 3, 1, 1)

        self.frame_78 = QFrame(self.frame_76)
        self.frame_78.setObjectName(u"frame_78")
        self.frame_78.setFrameShape(QFrame.Shape.NoFrame)
        self.frame_78.setFrameShadow(QFrame.Shadow.Raised)
        self.horizontalLayout_41 = QHBoxLayout(self.frame_78)
        self.horizontalLayout_41.setObjectName(u"horizontalLayout_41")
        self.horizontalLayout_41.setContentsMargins(0, 0, 0, 0)
        self.label_109 = QLabel(self.frame_78)
        self.label_109.setObjectName(u"label_109")
        self.label_109.setMinimumSize(QSize(24, 24))
        self.label_109.setMaximumSize(QSize(24, 24))
        self.label_109.setPixmap(QPixmap(u":/Icons/icons/otdf.png"))
        self.label_109.setScaledContents(False)

        self.horizontalLayout_41.addWidget(self.label_109)

        self.label_117 = QLabel(self.frame_78)
        self.label_117.setObjectName(u"label_117")
        palette1 = QPalette()
        brush2 = QBrush(QColor(85, 87, 83, 255))
        brush2.setStyle(Qt.BrushStyle.SolidPattern)
        palette1.setBrush(QPalette.ColorGroup.Active, QPalette.ColorRole.WindowText, brush2)
        palette1.setBrush(QPalette.ColorGroup.Inactive, QPalette.ColorRole.WindowText, brush2)
        palette1.setBrush(QPalette.ColorGroup.Disabled, QPalette.ColorRole.WindowText, brush1)
        self.label_117.setPalette(palette1)
        font = QFont()
        font.setPointSize(16)
        self.label_117.setFont(font)
        self.label_117.setAlignment(Qt.AlignmentFlag.AlignBottom|Qt.AlignmentFlag.AlignLeading|Qt.AlignmentFlag.AlignLeft)

        self.horizontalLayout_41.addWidget(self.label_117)


        self.gridLayout_28.addWidget(self.frame_78, 0, 0, 1, 2)

        self.frame_13 = QFrame(self.frame_76)
        self.frame_13.setObjectName(u"frame_13")
        self.frame_13.setFrameShape(QFrame.Shape.NoFrame)
        self.frame_13.setFrameShadow(QFrame.Shadow.Raised)
        self.gridLayout_25 = QGridLayout(self.frame_13)
        self.gridLayout_25.setObjectName(u"gridLayout_25")
        self.gridLayout_25.setContentsMargins(0, 0, 0, 0)
        self.label_27 = QLabel(self.frame_13)
        self.label_27.setObjectName(u"label_27")

        self.gridLayout_25.addWidget(self.label_27, 4, 0, 1, 1)

        self.label_123 = QLabel(self.frame_13)
        self.label_123.setObjectName(u"label_123")

        self.gridLayout_25.addWidget(self.label_123, 9, 0, 1, 1)

        self.srap_revert_to_nominal_rating_checkBox = QCheckBox(self.frame_13)
        self.srap_revert_to_nominal_rating_checkBox.setObjectName(u"srap_revert_to_nominal_rating_checkBox")

        self.gridLayout_25.addWidget(self.srap_revert_to_nominal_rating_checkBox, 10, 0, 1, 2)

        self.contingencySolverComboBox = QComboBox(self.frame_13)
        self.contingencySolverComboBox.setObjectName(u"contingencySolverComboBox")

        self.gridLayout_25.addWidget(self.contingencySolverComboBox, 2, 1, 1, 1)

        self.contingencyEngineComboBox = QComboBox(self.frame_13)
        self.contingencyEngineComboBox.setObjectName(u"contingencyEngineComboBox")

        self.gridLayout_25.addWidget(self.contingencyEngineComboBox, 0, 1, 1, 1)

        self.contingencyBaseSolverLabel = QLabel(self.frame_13)
        self.contingencyBaseSolverLabel.setObjectName(u"contingencyBaseSolverLabel")

        self.gridLayout_25.addWidget(self.contingencyBaseSolverLabel, 1, 0, 1, 1)

        self.label_52 = QLabel(self.frame_13)
        self.label_52.setObjectName(u"label_52")

        self.gridLayout_25.addWidget(self.label_52, 3, 0, 1, 1)

        self.verticalSpacer_19 = QSpacerItem(20, 40, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding)

        self.gridLayout_25.addItem(self.verticalSpacer_19, 18, 0, 1, 1)

        self.contingencyBaseSolverComboBox = QComboBox(self.frame_13)
        self.contingencyBaseSolverComboBox.setObjectName(u"contingencyBaseSolverComboBox")

        self.gridLayout_25.addWidget(self.contingencyBaseSolverComboBox, 1, 1, 1, 1)

        self.contingencySolverLabel = QLabel(self.frame_13)
        self.contingencySolverLabel.setObjectName(u"contingencySolverLabel")

        self.gridLayout_25.addWidget(self.contingencySolverLabel, 2, 0, 1, 1)

        self.label_119 = QLabel(self.frame_13)
        self.label_119.setObjectName(u"label_119")

        self.gridLayout_25.addWidget(self.label_119, 0, 0, 1, 1)

        self.contingency_detailed_massive_report_checkBox = QCheckBox(self.frame_13)
        self.contingency_detailed_massive_report_checkBox.setObjectName(u"contingency_detailed_massive_report_checkBox")

        self.gridLayout_25.addWidget(self.contingency_detailed_massive_report_checkBox, 11, 0, 1, 2)

        self.label_53 = QLabel(self.frame_13)
        self.label_53.setObjectName(u"label_53")

        self.gridLayout_25.addWidget(self.label_53, 7, 0, 1, 1)

        self.label_1322 = QLabel(self.frame_13)
        self.label_1322.setObjectName(u"label_1322")

        self.gridLayout_25.addWidget(self.label_1322, 8, 0, 1, 1)

        self.srap_top_n_SpinBox = QSpinBox(self.frame_13)
        self.srap_top_n_SpinBox.setObjectName(u"srap_top_n_SpinBox")
        self.srap_top_n_SpinBox.setMinimum(1)
        self.srap_top_n_SpinBox.setMaximum(9999999)
        self.srap_top_n_SpinBox.setValue(10)

        self.gridLayout_25.addWidget(self.srap_top_n_SpinBox, 8, 1, 1, 1)

        self.label = QLabel(self.frame_13)
        self.label.setObjectName(u"label")

        self.gridLayout_25.addWidget(self.label, 16, 0, 1, 1)

        self.contingency_filter_by_comboBox = QComboBox(self.frame_13)
        self.contingency_filter_by_comboBox.setObjectName(u"contingency_filter_by_comboBox")

        self.gridLayout_25.addWidget(self.contingency_filter_by_comboBox, 16, 1, 1, 1)

        self.contingency_distributed_slack_checkBox = QCheckBox(self.frame_13)
        self.contingency_distributed_slack_checkBox.setObjectName(u"contingency_distributed_slack_checkBox")

        self.gridLayout_25.addWidget(self.contingency_distributed_slack_checkBox, 15, 0, 1, 2)

        self.srap_limit_doubleSpinBox = QDoubleSpinBox(self.frame_13)
        self.srap_limit_doubleSpinBox.setObjectName(u"srap_limit_doubleSpinBox")
        self.srap_limit_doubleSpinBox.setDecimals(1)
        self.srap_limit_doubleSpinBox.setMaximum(9999999.000000000000000)
        self.srap_limit_doubleSpinBox.setValue(1400.000000000000000)

        self.gridLayout_25.addWidget(self.srap_limit_doubleSpinBox, 7, 1, 1, 1)

        self.contingency_deadband_SpinBox = QDoubleSpinBox(self.frame_13)
        self.contingency_deadband_SpinBox.setObjectName(u"contingency_deadband_SpinBox")
        self.contingency_deadband_SpinBox.setDecimals(2)
        self.contingency_deadband_SpinBox.setValue(0.050000000000000)

        self.gridLayout_25.addWidget(self.contingency_deadband_SpinBox, 4, 1, 1, 1)

        self.srap_deadband_doubleSpinBox = QDoubleSpinBox(self.frame_13)
        self.srap_deadband_doubleSpinBox.setObjectName(u"srap_deadband_doubleSpinBox")
        self.srap_deadband_doubleSpinBox.setDecimals(1)
        self.srap_deadband_doubleSpinBox.setMaximum(999999999.000000000000000)
        self.srap_deadband_doubleSpinBox.setValue(10.000000000000000)

        self.gridLayout_25.addWidget(self.srap_deadband_doubleSpinBox, 9, 1, 1, 1)

        self.use_srap_checkBox = QCheckBox(self.frame_13)
        self.use_srap_checkBox.setObjectName(u"use_srap_checkBox")

        self.gridLayout_25.addWidget(self.use_srap_checkBox, 5, 0, 1, 2)

        self.contingency_group_filter_listView = QListView(self.frame_13)
        self.contingency_group_filter_listView.setObjectName(u"contingency_group_filter_listView")
        self.contingency_group_filter_listView.setMinimumSize(QSize(0, 0))

        self.gridLayout_25.addWidget(self.contingency_group_filter_listView, 17, 0, 1, 2)


        self.gridLayout_28.addWidget(self.frame_13, 3, 0, 1, 2)


        self.horizontalLayout_42.addWidget(self.frame_76)


        self.retranslateUi(ContingenciesSettingsWidget)

        QMetaObject.connectSlotsByName(ContingenciesSettingsWidget)
    # setupUi

    def retranslateUi(self, ContingenciesSettingsWidget):
#if QT_CONFIG(tooltip)
        ContingenciesSettingsWidget.setToolTip(QCoreApplication.translate("ContingenciesSettingsWidget", u"Contingencies settings", None))
#endif // QT_CONFIG(tooltip)
        self.label_109.setText("")
        self.label_117.setText(QCoreApplication.translate("ContingenciesSettingsWidget", u"Contingencies", None))
#if QT_CONFIG(tooltip)
        self.label_27.setToolTip(QCoreApplication.translate("ContingenciesSettingsWidget", u"<html><head/><body><p>Amount of contingency loading with respect to the base situation loading that triggers the report of the contingency. This is specially useful when we want to avoig reporting contingencies that are not significant with respect to the base situation.</p></body></html>", None))
#endif // QT_CONFIG(tooltip)
        self.label_27.setText(QCoreApplication.translate("ContingenciesSettingsWidget", u"Contingency dead band", None))
#if QT_CONFIG(tooltip)
        self.label_123.setToolTip(QCoreApplication.translate("ContingenciesSettingsWidget", u"<html><head/><body><p>Dead band over the SRAP rating.</p><p>If greater than zero, the SRAP is investigated for values over the branch protections rating until the specified value.</p></body></html>", None))
#endif // QT_CONFIG(tooltip)
        self.label_123.setText(QCoreApplication.translate("ContingenciesSettingsWidget", u"SRAP dead band", None))
#if QT_CONFIG(tooltip)
        self.srap_revert_to_nominal_rating_checkBox.setToolTip(QCoreApplication.translate("ContingenciesSettingsWidget", u"<html><head/><body><p>If checked the SRAP objective solution is the branch nominal rate. Otherwise, the objective rating is the contingency rating.</p></body></html>", None))
#endif // QT_CONFIG(tooltip)
        self.srap_revert_to_nominal_rating_checkBox.setText(QCoreApplication.translate("ContingenciesSettingsWidget", u"Revert to nominal rating", None))
        self.contingencyBaseSolverLabel.setText(QCoreApplication.translate("ContingenciesSettingsWidget", u"Base power flow", None))
        self.label_52.setText("")
        self.contingencySolverLabel.setText(QCoreApplication.translate("ContingenciesSettingsWidget", u"Contingency power flow", None))
        self.label_119.setText(QCoreApplication.translate("ContingenciesSettingsWidget", u"Contingency engine", None))
#if QT_CONFIG(tooltip)
        self.contingency_detailed_massive_report_checkBox.setToolTip(QCoreApplication.translate("ContingenciesSettingsWidget", u"<html><head/><body><p>If checked, a massive posibly intractable report is generated.</p></body></html>", None))
#endif // QT_CONFIG(tooltip)
        self.contingency_detailed_massive_report_checkBox.setText(QCoreApplication.translate("ContingenciesSettingsWidget", u"Detailed report", None))
        self.label_53.setText(QCoreApplication.translate("ContingenciesSettingsWidget", u"SRAP limit", None))
#if QT_CONFIG(tooltip)
        self.label_1322.setToolTip(QCoreApplication.translate("ContingenciesSettingsWidget", u"Maximum number of generation nodes to participate in the SRAP", None))
#endif // QT_CONFIG(tooltip)
        self.label_1322.setText(QCoreApplication.translate("ContingenciesSettingsWidget", u"SRAP top N", None))
        self.label.setText(QCoreApplication.translate("ContingenciesSettingsWidget", u"Filter contingencies by", None))
        self.contingency_distributed_slack_checkBox.setText(QCoreApplication.translate("ContingenciesSettingsWidget", u"Distributed slack", None))
#if QT_CONFIG(tooltip)
        self.srap_limit_doubleSpinBox.setToolTip(QCoreApplication.translate("ContingenciesSettingsWidget", u"Maximum overload power that is solvable using the SRAP technique.", None))
#endif // QT_CONFIG(tooltip)
        self.srap_limit_doubleSpinBox.setSuffix(QCoreApplication.translate("ContingenciesSettingsWidget", u" MW", None))
        self.contingency_deadband_SpinBox.setSuffix(QCoreApplication.translate("ContingenciesSettingsWidget", u" %", None))
        self.srap_deadband_doubleSpinBox.setSuffix(QCoreApplication.translate("ContingenciesSettingsWidget", u" %", None))
#if QT_CONFIG(tooltip)
        self.use_srap_checkBox.setToolTip(QCoreApplication.translate("ContingenciesSettingsWidget", u"<html><head/><body><p>Activate SRAP (Sistema de reducci\u00f3n autom\u00e1tica de potencia)</p><p>It is a mechanism that helps avoiding considering a contingency if it would be eventually resolved by nearby generation shifting.</p></body></html>", None))
#endif // QT_CONFIG(tooltip)
        self.use_srap_checkBox.setText(QCoreApplication.translate("ContingenciesSettingsWidget", u"Use SRAP", None))
#if QT_CONFIG(tooltip)
        self.contingency_group_filter_listView.setToolTip(QCoreApplication.translate("ContingenciesSettingsWidget", u"<html><head/><body><p><span style=\" font-weight:700;\">Filter contingencies</span></p><p>This option allows you to only consider the contingencies that fall in ceratain groupings such as Area, Zone or Country. The filtering is performed based on the information stored in the Buses.</p><p>This is highly discouraged. We trully advise you to not to filter the contingencies and select All Contingencies. Use this feature at your own risk.</p></body></html>", None))
#endif // QT_CONFIG(tooltip)
    # retranslateUi


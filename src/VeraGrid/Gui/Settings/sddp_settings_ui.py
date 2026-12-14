# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'sddp_settings_ui.ui'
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

class Ui_SddpSettingsWidget(object):
    def setupUi(self, SddpSettingsWidget):
        if not SddpSettingsWidget.objectName():
            SddpSettingsWidget.setObjectName(u"SddpSettingsWidget")
        self.outerGrid_SddpSettingsWidget = QGridLayout(SddpSettingsWidget)
        self.outerGrid_SddpSettingsWidget.setObjectName(u"outerGrid_SddpSettingsWidget")
        self.outerGrid_SddpSettingsWidget.setContentsMargins(9, 9, 9, 9)
        self.headerFrame_SddpSettingsWidget = QFrame(SddpSettingsWidget)
        self.headerFrame_SddpSettingsWidget.setObjectName(u"headerFrame_SddpSettingsWidget")
        self.headerFrame_SddpSettingsWidget.setFrameShape(QFrame.Shape.NoFrame)
        self.headerFrame_SddpSettingsWidget.setFrameShadow(QFrame.Shadow.Raised)
        self.headerLayout_SddpSettingsWidget = QHBoxLayout(self.headerFrame_SddpSettingsWidget)
        self.headerLayout_SddpSettingsWidget.setObjectName(u"headerLayout_SddpSettingsWidget")
        self.headerLayout_SddpSettingsWidget.setContentsMargins(0, 0, 0, 0)
        self.headerIcon_SddpSettingsWidget = QLabel(self.headerFrame_SddpSettingsWidget)
        self.headerIcon_SddpSettingsWidget.setObjectName(u"headerIcon_SddpSettingsWidget")
        self.headerIcon_SddpSettingsWidget.setMinimumSize(QSize(24, 24))
        self.headerIcon_SddpSettingsWidget.setMaximumSize(QSize(24, 24))
        self.headerIcon_SddpSettingsWidget.setPixmap(QPixmap(u":/Icons/icons/sddp.png"))
        self.headerIcon_SddpSettingsWidget.setScaledContents(False)

        self.headerLayout_SddpSettingsWidget.addWidget(self.headerIcon_SddpSettingsWidget)

        self.headerTitle_SddpSettingsWidget = QLabel(self.headerFrame_SddpSettingsWidget)
        self.headerTitle_SddpSettingsWidget.setObjectName(u"headerTitle_SddpSettingsWidget")
        palette = QPalette()
        brush = QBrush(QColor(85, 87, 83, 255))
        brush.setStyle(Qt.BrushStyle.SolidPattern)
        palette.setBrush(QPalette.ColorGroup.Active, QPalette.ColorRole.WindowText, brush)
        palette.setBrush(QPalette.ColorGroup.Inactive, QPalette.ColorRole.WindowText, brush)
        brush1 = QBrush(QColor(190, 190, 190, 255))
        brush1.setStyle(Qt.BrushStyle.SolidPattern)
        palette.setBrush(QPalette.ColorGroup.Disabled, QPalette.ColorRole.WindowText, brush1)
        self.headerTitle_SddpSettingsWidget.setPalette(palette)
        font = QFont()
        font.setPointSize(16)
        self.headerTitle_SddpSettingsWidget.setFont(font)

        self.headerLayout_SddpSettingsWidget.addWidget(self.headerTitle_SddpSettingsWidget)


        self.outerGrid_SddpSettingsWidget.addWidget(self.headerFrame_SddpSettingsWidget, 0, 0, 1, 1)

        self.headerLine_SddpSettingsWidget = QFrame(SddpSettingsWidget)
        self.headerLine_SddpSettingsWidget.setObjectName(u"headerLine_SddpSettingsWidget")
        palette1 = QPalette()
        brush2 = QBrush(QColor(186, 189, 182, 255))
        brush2.setStyle(Qt.BrushStyle.SolidPattern)
        palette1.setBrush(QPalette.ColorGroup.Active, QPalette.ColorRole.WindowText, brush2)
        palette1.setBrush(QPalette.ColorGroup.Inactive, QPalette.ColorRole.WindowText, brush2)
        palette1.setBrush(QPalette.ColorGroup.Disabled, QPalette.ColorRole.WindowText, brush1)
        self.headerLine_SddpSettingsWidget.setPalette(palette1)
        self.headerLine_SddpSettingsWidget.setFrameShadow(QFrame.Shadow.Plain)
        self.headerLine_SddpSettingsWidget.setLineWidth(4)
        self.headerLine_SddpSettingsWidget.setFrameShape(QFrame.Shape.HLine)

        self.outerGrid_SddpSettingsWidget.addWidget(self.headerLine_SddpSettingsWidget, 1, 0, 1, 1)

        self.bodyFrame_SddpSettingsWidget_0 = QFrame(SddpSettingsWidget)
        self.bodyFrame_SddpSettingsWidget_0.setObjectName(u"bodyFrame_SddpSettingsWidget_0")
        self.bodyFrame_SddpSettingsWidget_0.setFrameShape(QFrame.Shape.NoFrame)
        self.bodyFrame_SddpSettingsWidget_0.setFrameShadow(QFrame.Shadow.Raised)
        self.vlayout_SddpStageSettingsWidget = QGridLayout(self.bodyFrame_SddpSettingsWidget_0)
        self.vlayout_SddpStageSettingsWidget.setObjectName(u"vlayout_SddpStageSettingsWidget")
        self.vlayout_SddpStageSettingsWidget.setContentsMargins(0, 0, 0, 0)
        self.groupBox_sddp_stage = QFrame(self.bodyFrame_SddpSettingsWidget_0)
        self.groupBox_sddp_stage.setObjectName(u"groupBox_sddp_stage")
        font1 = QFont()
        font1.setPointSize(12)
        font1.setBold(False)
        self.groupBox_sddp_stage.setFont(font1)
        self.groupBox_sddp_stage.setFrameShape(QFrame.Shape.NoFrame)
        self.groupBox_sddp_stage.setFrameShadow(QFrame.Shadow.Raised)
        self.gridLayout_sddp_stage = QGridLayout(self.groupBox_sddp_stage)
        self.gridLayout_sddp_stage.setObjectName(u"gridLayout_sddp_stage")
        self.gridLayout_sddp_stage.setContentsMargins(0, 0, 0, 0)
        self.label_sddp_tolerance = QLabel(self.groupBox_sddp_stage)
        self.label_sddp_tolerance.setObjectName(u"label_sddp_tolerance")
        font2 = QFont()
        font2.setPointSize(10)
        font2.setBold(False)
        self.label_sddp_tolerance.setFont(font2)

        self.gridLayout_sddp_stage.addWidget(self.label_sddp_tolerance, 8, 0, 1, 1)

        self.sddp_tolerance_spinBox = QSpinBox(self.groupBox_sddp_stage)
        self.sddp_tolerance_spinBox.setObjectName(u"sddp_tolerance_spinBox")
        self.sddp_tolerance_spinBox.setFont(font2)
        self.sddp_tolerance_spinBox.setMinimum(1)
        self.sddp_tolerance_spinBox.setMaximum(15)
        self.sddp_tolerance_spinBox.setValue(3)

        self.gridLayout_sddp_stage.addWidget(self.sddp_tolerance_spinBox, 8, 1, 1, 1)

        self.label_sddp_stage_length = QLabel(self.groupBox_sddp_stage)
        self.label_sddp_stage_length.setObjectName(u"label_sddp_stage_length")
        self.label_sddp_stage_length.setFont(font2)

        self.gridLayout_sddp_stage.addWidget(self.label_sddp_stage_length, 1, 0, 1, 1)

        self.verticalSpacer_sddp_stage = QSpacerItem(20, 40, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding)

        self.gridLayout_sddp_stage.addItem(self.verticalSpacer_sddp_stage, 11, 0, 1, 1)

        self.sddp_max_iterations_spinBox = QSpinBox(self.groupBox_sddp_stage)
        self.sddp_max_iterations_spinBox.setObjectName(u"sddp_max_iterations_spinBox")
        self.sddp_max_iterations_spinBox.setFont(font2)
        self.sddp_max_iterations_spinBox.setMinimum(1)
        self.sddp_max_iterations_spinBox.setMaximum(10000)
        self.sddp_max_iterations_spinBox.setValue(20)

        self.gridLayout_sddp_stage.addWidget(self.sddp_max_iterations_spinBox, 6, 1, 1, 1)

        self.label_sddp_time_grouping = QLabel(self.groupBox_sddp_stage)
        self.label_sddp_time_grouping.setObjectName(u"label_sddp_time_grouping")
        self.label_sddp_time_grouping.setFont(font2)

        self.gridLayout_sddp_stage.addWidget(self.label_sddp_time_grouping, 0, 0, 1, 1)

        self.sddp_dispatch_mode_comboBox = QComboBox(self.groupBox_sddp_stage)
        self.sddp_dispatch_mode_comboBox.setObjectName(u"sddp_dispatch_mode_comboBox")
        self.sddp_dispatch_mode_comboBox.setFont(font2)

        self.gridLayout_sddp_stage.addWidget(self.sddp_dispatch_mode_comboBox, 3, 1, 1, 1)

        self.sddp_stage_length_spinBox = QSpinBox(self.groupBox_sddp_stage)
        self.sddp_stage_length_spinBox.setObjectName(u"sddp_stage_length_spinBox")
        self.sddp_stage_length_spinBox.setFont(font2)
        self.sddp_stage_length_spinBox.setMinimum(0)
        self.sddp_stage_length_spinBox.setMaximum(100000)
        self.sddp_stage_length_spinBox.setValue(0)

        self.gridLayout_sddp_stage.addWidget(self.sddp_stage_length_spinBox, 1, 1, 1, 1)

        self.label_sddp_max_iter = QLabel(self.groupBox_sddp_stage)
        self.label_sddp_max_iter.setObjectName(u"label_sddp_max_iter")
        self.label_sddp_max_iter.setFont(font2)

        self.gridLayout_sddp_stage.addWidget(self.label_sddp_max_iter, 6, 0, 1, 1)

        self.label_sddp_discount = QLabel(self.groupBox_sddp_stage)
        self.label_sddp_discount.setObjectName(u"label_sddp_discount")
        self.label_sddp_discount.setFont(font2)

        self.gridLayout_sddp_stage.addWidget(self.label_sddp_discount, 9, 0, 1, 1)

        self.sddp_forward_samples_spinBox = QSpinBox(self.groupBox_sddp_stage)
        self.sddp_forward_samples_spinBox.setObjectName(u"sddp_forward_samples_spinBox")
        self.sddp_forward_samples_spinBox.setFont(font2)
        self.sddp_forward_samples_spinBox.setMinimum(1)
        self.sddp_forward_samples_spinBox.setMaximum(10000)
        self.sddp_forward_samples_spinBox.setValue(5)

        self.gridLayout_sddp_stage.addWidget(self.sddp_forward_samples_spinBox, 7, 1, 1, 1)

        self.sddp_time_grouping_comboBox = QComboBox(self.groupBox_sddp_stage)
        self.sddp_time_grouping_comboBox.setObjectName(u"sddp_time_grouping_comboBox")
        self.sddp_time_grouping_comboBox.setFont(font2)

        self.gridLayout_sddp_stage.addWidget(self.sddp_time_grouping_comboBox, 0, 1, 1, 1)

        self.label_sddp_zonal_grouping = QLabel(self.groupBox_sddp_stage)
        self.label_sddp_zonal_grouping.setObjectName(u"label_sddp_zonal_grouping")
        self.label_sddp_zonal_grouping.setFont(font2)

        self.gridLayout_sddp_stage.addWidget(self.label_sddp_zonal_grouping, 2, 0, 1, 1)

        self.label_sddp_dispatch_mode = QLabel(self.groupBox_sddp_stage)
        self.label_sddp_dispatch_mode.setObjectName(u"label_sddp_dispatch_mode")
        self.label_sddp_dispatch_mode.setFont(font2)

        self.gridLayout_sddp_stage.addWidget(self.label_sddp_dispatch_mode, 3, 0, 1, 1)

        self.label_sddp_samples = QLabel(self.groupBox_sddp_stage)
        self.label_sddp_samples.setObjectName(u"label_sddp_samples")
        self.label_sddp_samples.setFont(font2)

        self.gridLayout_sddp_stage.addWidget(self.label_sddp_samples, 7, 0, 1, 1)

        self.sddp_zonal_grouping_comboBox = QComboBox(self.groupBox_sddp_stage)
        self.sddp_zonal_grouping_comboBox.setObjectName(u"sddp_zonal_grouping_comboBox")
        self.sddp_zonal_grouping_comboBox.setFont(font2)

        self.gridLayout_sddp_stage.addWidget(self.sddp_zonal_grouping_comboBox, 2, 1, 1, 1)

        self.sddp_use_cuts_in_opf_checkBox = QCheckBox(self.groupBox_sddp_stage)
        self.sddp_use_cuts_in_opf_checkBox.setObjectName(u"sddp_use_cuts_in_opf_checkBox")
        self.sddp_use_cuts_in_opf_checkBox.setFont(font2)

        self.gridLayout_sddp_stage.addWidget(self.sddp_use_cuts_in_opf_checkBox, 4, 0, 1, 2)

        self.sddp_discount_factor_doubleSpinBox = QDoubleSpinBox(self.groupBox_sddp_stage)
        self.sddp_discount_factor_doubleSpinBox.setObjectName(u"sddp_discount_factor_doubleSpinBox")
        self.sddp_discount_factor_doubleSpinBox.setFont(font2)
        self.sddp_discount_factor_doubleSpinBox.setDecimals(4)
        self.sddp_discount_factor_doubleSpinBox.setMinimum(0.010000000000000)
        self.sddp_discount_factor_doubleSpinBox.setMaximum(1.000000000000000)
        self.sddp_discount_factor_doubleSpinBox.setSingleStep(0.010000000000000)
        self.sddp_discount_factor_doubleSpinBox.setValue(1.000000000000000)

        self.gridLayout_sddp_stage.addWidget(self.sddp_discount_factor_doubleSpinBox, 9, 1, 1, 1)

        self.label_sddp_random_seed = QLabel(self.groupBox_sddp_stage)
        self.label_sddp_random_seed.setObjectName(u"label_sddp_random_seed")
        self.label_sddp_random_seed.setFont(font2)

        self.gridLayout_sddp_stage.addWidget(self.label_sddp_random_seed, 10, 0, 1, 1)

        self.sddp_random_seed_spinBox = QSpinBox(self.groupBox_sddp_stage)
        self.sddp_random_seed_spinBox.setObjectName(u"sddp_random_seed_spinBox")
        self.sddp_random_seed_spinBox.setFont(font2)
        self.sddp_random_seed_spinBox.setMinimum(0)
        self.sddp_random_seed_spinBox.setMaximum(9999999)
        self.sddp_random_seed_spinBox.setValue(42)

        self.gridLayout_sddp_stage.addWidget(self.sddp_random_seed_spinBox, 10, 1, 1, 1)


        self.vlayout_SddpStageSettingsWidget.addWidget(self.groupBox_sddp_stage, 0, 0, 1, 1)


        self.outerGrid_SddpSettingsWidget.addWidget(self.bodyFrame_SddpSettingsWidget_0, 2, 0, 1, 1)

        self.bodyFrame_SddpSettingsWidget_1 = QFrame(SddpSettingsWidget)
        self.bodyFrame_SddpSettingsWidget_1.setObjectName(u"bodyFrame_SddpSettingsWidget_1")
        self.bodyFrame_SddpSettingsWidget_1.setFrameShape(QFrame.Shape.NoFrame)
        self.bodyFrame_SddpSettingsWidget_1.setFrameShadow(QFrame.Shadow.Raised)
        self.vlayout_SddpRiskSettingsWidget = QGridLayout(self.bodyFrame_SddpSettingsWidget_1)
        self.vlayout_SddpRiskSettingsWidget.setObjectName(u"vlayout_SddpRiskSettingsWidget")
        self.vlayout_SddpRiskSettingsWidget.setContentsMargins(0, 0, 0, 0)
        self.groupBox_sddp_risk = QFrame(self.bodyFrame_SddpSettingsWidget_1)
        self.groupBox_sddp_risk.setObjectName(u"groupBox_sddp_risk")
        self.groupBox_sddp_risk.setFont(font1)
        self.groupBox_sddp_risk.setFrameShape(QFrame.Shape.NoFrame)
        self.groupBox_sddp_risk.setFrameShadow(QFrame.Shadow.Raised)
        self.gridLayout_sddp_risk = QGridLayout(self.groupBox_sddp_risk)
        self.gridLayout_sddp_risk.setObjectName(u"gridLayout_sddp_risk")
        self.gridLayout_sddp_risk.setContentsMargins(0, 0, 0, 0)
        self.label_sddp_risk_lambda = QLabel(self.groupBox_sddp_risk)
        self.label_sddp_risk_lambda.setObjectName(u"label_sddp_risk_lambda")
        self.label_sddp_risk_lambda.setFont(font2)

        self.gridLayout_sddp_risk.addWidget(self.label_sddp_risk_lambda, 0, 0, 1, 1)

        self.sddp_risk_lambda_doubleSpinBox = QDoubleSpinBox(self.groupBox_sddp_risk)
        self.sddp_risk_lambda_doubleSpinBox.setObjectName(u"sddp_risk_lambda_doubleSpinBox")
        self.sddp_risk_lambda_doubleSpinBox.setFont(font2)
        self.sddp_risk_lambda_doubleSpinBox.setDecimals(2)
        self.sddp_risk_lambda_doubleSpinBox.setMinimum(0.000000000000000)
        self.sddp_risk_lambda_doubleSpinBox.setMaximum(1.000000000000000)
        self.sddp_risk_lambda_doubleSpinBox.setSingleStep(0.050000000000000)
        self.sddp_risk_lambda_doubleSpinBox.setValue(0.000000000000000)

        self.gridLayout_sddp_risk.addWidget(self.sddp_risk_lambda_doubleSpinBox, 0, 1, 1, 1)

        self.label_sddp_cvar_alpha = QLabel(self.groupBox_sddp_risk)
        self.label_sddp_cvar_alpha.setObjectName(u"label_sddp_cvar_alpha")
        self.label_sddp_cvar_alpha.setFont(font2)

        self.gridLayout_sddp_risk.addWidget(self.label_sddp_cvar_alpha, 1, 0, 1, 1)

        self.sddp_cvar_alpha_doubleSpinBox = QDoubleSpinBox(self.groupBox_sddp_risk)
        self.sddp_cvar_alpha_doubleSpinBox.setObjectName(u"sddp_cvar_alpha_doubleSpinBox")
        self.sddp_cvar_alpha_doubleSpinBox.setFont(font2)
        self.sddp_cvar_alpha_doubleSpinBox.setDecimals(2)
        self.sddp_cvar_alpha_doubleSpinBox.setMinimum(0.010000000000000)
        self.sddp_cvar_alpha_doubleSpinBox.setMaximum(1.000000000000000)
        self.sddp_cvar_alpha_doubleSpinBox.setSingleStep(0.050000000000000)
        self.sddp_cvar_alpha_doubleSpinBox.setValue(0.150000000000000)

        self.gridLayout_sddp_risk.addWidget(self.sddp_cvar_alpha_doubleSpinBox, 1, 1, 1, 1)

        self.label_sddp_terminal_water = QLabel(self.groupBox_sddp_risk)
        self.label_sddp_terminal_water.setObjectName(u"label_sddp_terminal_water")
        self.label_sddp_terminal_water.setFont(font2)

        self.gridLayout_sddp_risk.addWidget(self.label_sddp_terminal_water, 2, 0, 1, 1)

        self.sddp_terminal_water_value_doubleSpinBox = QDoubleSpinBox(self.groupBox_sddp_risk)
        self.sddp_terminal_water_value_doubleSpinBox.setObjectName(u"sddp_terminal_water_value_doubleSpinBox")
        self.sddp_terminal_water_value_doubleSpinBox.setFont(font2)
        self.sddp_terminal_water_value_doubleSpinBox.setDecimals(6)
        self.sddp_terminal_water_value_doubleSpinBox.setMinimum(0.000000000000000)
        self.sddp_terminal_water_value_doubleSpinBox.setMaximum(1000000.000000000000000)
        self.sddp_terminal_water_value_doubleSpinBox.setSingleStep(0.001000000000000)
        self.sddp_terminal_water_value_doubleSpinBox.setValue(0.000000000000000)

        self.gridLayout_sddp_risk.addWidget(self.sddp_terminal_water_value_doubleSpinBox, 2, 1, 1, 1)

        self.label_sddp_terminal_battery = QLabel(self.groupBox_sddp_risk)
        self.label_sddp_terminal_battery.setObjectName(u"label_sddp_terminal_battery")
        self.label_sddp_terminal_battery.setFont(font2)

        self.gridLayout_sddp_risk.addWidget(self.label_sddp_terminal_battery, 3, 0, 1, 1)

        self.sddp_terminal_battery_value_doubleSpinBox = QDoubleSpinBox(self.groupBox_sddp_risk)
        self.sddp_terminal_battery_value_doubleSpinBox.setObjectName(u"sddp_terminal_battery_value_doubleSpinBox")
        self.sddp_terminal_battery_value_doubleSpinBox.setFont(font2)
        self.sddp_terminal_battery_value_doubleSpinBox.setDecimals(2)
        self.sddp_terminal_battery_value_doubleSpinBox.setMinimum(0.000000000000000)
        self.sddp_terminal_battery_value_doubleSpinBox.setMaximum(1000000.000000000000000)
        self.sddp_terminal_battery_value_doubleSpinBox.setSingleStep(1.000000000000000)
        self.sddp_terminal_battery_value_doubleSpinBox.setValue(0.000000000000000)

        self.gridLayout_sddp_risk.addWidget(self.sddp_terminal_battery_value_doubleSpinBox, 3, 1, 1, 1)

        self.label_sddp_max_cuts = QLabel(self.groupBox_sddp_risk)
        self.label_sddp_max_cuts.setObjectName(u"label_sddp_max_cuts")
        self.label_sddp_max_cuts.setFont(font2)

        self.gridLayout_sddp_risk.addWidget(self.label_sddp_max_cuts, 4, 0, 1, 1)

        self.sddp_max_cuts_per_stage_spinBox = QSpinBox(self.groupBox_sddp_risk)
        self.sddp_max_cuts_per_stage_spinBox.setObjectName(u"sddp_max_cuts_per_stage_spinBox")
        self.sddp_max_cuts_per_stage_spinBox.setFont(font2)
        self.sddp_max_cuts_per_stage_spinBox.setMinimum(0)
        self.sddp_max_cuts_per_stage_spinBox.setMaximum(10000)
        self.sddp_max_cuts_per_stage_spinBox.setValue(0)

        self.gridLayout_sddp_risk.addWidget(self.sddp_max_cuts_per_stage_spinBox, 4, 1, 1, 1)

        self.sddp_cyclic_horizon_checkBox = QCheckBox(self.groupBox_sddp_risk)
        self.sddp_cyclic_horizon_checkBox.setObjectName(u"sddp_cyclic_horizon_checkBox")
        self.sddp_cyclic_horizon_checkBox.setFont(font2)

        self.gridLayout_sddp_risk.addWidget(self.sddp_cyclic_horizon_checkBox, 5, 0, 1, 2)

        self.sddp_prune_cuts_checkBox = QCheckBox(self.groupBox_sddp_risk)
        self.sddp_prune_cuts_checkBox.setObjectName(u"sddp_prune_cuts_checkBox")
        self.sddp_prune_cuts_checkBox.setFont(font2)

        self.gridLayout_sddp_risk.addWidget(self.sddp_prune_cuts_checkBox, 6, 0, 1, 2)

        self.verticalSpacer_sddp_risk = QSpacerItem(20, 40, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding)

        self.gridLayout_sddp_risk.addItem(self.verticalSpacer_sddp_risk, 7, 0, 1, 1)


        self.vlayout_SddpRiskSettingsWidget.addWidget(self.groupBox_sddp_risk, 0, 0, 1, 1)


        self.outerGrid_SddpSettingsWidget.addWidget(self.bodyFrame_SddpSettingsWidget_1, 3, 0, 1, 1)

        self.hspacer_SddpSettingsWidget = QSpacerItem(40, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.outerGrid_SddpSettingsWidget.addItem(self.hspacer_SddpSettingsWidget, 2, 1, 1, 1)

        self.vspacer_SddpSettingsWidget = QSpacerItem(20, 40, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding)

        self.outerGrid_SddpSettingsWidget.addItem(self.vspacer_SddpSettingsWidget, 4, 0, 1, 1)


        self.retranslateUi(SddpSettingsWidget)

        QMetaObject.connectSlotsByName(SddpSettingsWidget)
    # setupUi

    def retranslateUi(self, SddpSettingsWidget):
        self.headerIcon_SddpSettingsWidget.setText("")
        self.headerTitle_SddpSettingsWidget.setText(QCoreApplication.translate("SddpSettingsWidget", u"SDDP", None))
        self.label_sddp_tolerance.setText(QCoreApplication.translate("SddpSettingsWidget", u"Convergence tol.", None))
#if QT_CONFIG(tooltip)
        self.sddp_tolerance_spinBox.setToolTip(QCoreApplication.translate("SddpSettingsWidget", u"Relative convergence tolerance on lower bound stabilization", None))
#endif // QT_CONFIG(tooltip)
        self.sddp_tolerance_spinBox.setPrefix(QCoreApplication.translate("SddpSettingsWidget", u"1e-", None))
        self.label_sddp_stage_length.setText(QCoreApplication.translate("SddpSettingsWidget", u"Stage length (0=Auto)", None))
#if QT_CONFIG(tooltip)
        self.sddp_max_iterations_spinBox.setToolTip(QCoreApplication.translate("SddpSettingsWidget", u"Maximum number of forward-backward SDDP iterations", None))
#endif // QT_CONFIG(tooltip)
        self.label_sddp_time_grouping.setText(QCoreApplication.translate("SddpSettingsWidget", u"Time grouping", None))
#if QT_CONFIG(tooltip)
        self.sddp_dispatch_mode_comboBox.setToolTip(QCoreApplication.translate("SddpSettingsWidget", u"Select how the generation dispatch should behave inside each SDDP stage", None))
#endif // QT_CONFIG(tooltip)
#if QT_CONFIG(tooltip)
        self.sddp_stage_length_spinBox.setToolTip(QCoreApplication.translate("SddpSettingsWidget", u"Fixed number of time steps per stage (0 uses Time grouping above)", None))
#endif // QT_CONFIG(tooltip)
        self.sddp_stage_length_spinBox.setSuffix(QCoreApplication.translate("SddpSettingsWidget", u" steps", None))
        self.label_sddp_max_iter.setText(QCoreApplication.translate("SddpSettingsWidget", u"Max iterations", None))
        self.label_sddp_discount.setText(QCoreApplication.translate("SddpSettingsWidget", u"Discount factor (\u03b3)", None))
#if QT_CONFIG(tooltip)
        self.sddp_forward_samples_spinBox.setToolTip(QCoreApplication.translate("SddpSettingsWidget", u"Number of Monte Carlo scenario paths sampled per forward pass", None))
#endif // QT_CONFIG(tooltip)
#if QT_CONFIG(tooltip)
        self.sddp_time_grouping_comboBox.setToolTip(QCoreApplication.translate("SddpSettingsWidget", u"Calendar stage grouping (Daily, Weekly, Monthly, Hourly, or NoGrouping)", None))
#endif // QT_CONFIG(tooltip)
        self.label_sddp_zonal_grouping.setText(QCoreApplication.translate("SddpSettingsWidget", u"Zone grouping", None))
        self.label_sddp_dispatch_mode.setText(QCoreApplication.translate("SddpSettingsWidget", u"Dispatch mode", None))
        self.label_sddp_samples.setText(QCoreApplication.translate("SddpSettingsWidget", u"Forward samples", None))
#if QT_CONFIG(tooltip)
        self.sddp_zonal_grouping_comboBox.setToolTip(QCoreApplication.translate("SddpSettingsWidget", u"Network nodal/zonal representation for stage subproblems", None))
#endif // QT_CONFIG(tooltip)
#if QT_CONFIG(tooltip)
        self.sddp_use_cuts_in_opf_checkBox.setToolTip(QCoreApplication.translate("SddpSettingsWidget", u"Inject learned SDDP Benders cuts into the terminal step of OPF Time Series runs", None))
#endif // QT_CONFIG(tooltip)
        self.sddp_use_cuts_in_opf_checkBox.setText(QCoreApplication.translate("SddpSettingsWidget", u"Use SDDP cuts in OPF TS", None))
#if QT_CONFIG(tooltip)
        self.sddp_discount_factor_doubleSpinBox.setToolTip(QCoreApplication.translate("SddpSettingsWidget", u"Per-stage discount factor \u03b3 in (0, 1]", None))
#endif // QT_CONFIG(tooltip)
        self.label_sddp_random_seed.setText(QCoreApplication.translate("SddpSettingsWidget", u"Random seed", None))
#if QT_CONFIG(tooltip)
        self.sddp_random_seed_spinBox.setToolTip(QCoreApplication.translate("SddpSettingsWidget", u"Random number generator seed for reproducible Monte Carlo sampling", None))
#endif // QT_CONFIG(tooltip)
        self.label_sddp_risk_lambda.setText(QCoreApplication.translate("SddpSettingsWidget", u"Risk aversion (\u03bb)", None))
#if QT_CONFIG(tooltip)
        self.sddp_risk_lambda_doubleSpinBox.setToolTip(QCoreApplication.translate("SddpSettingsWidget", u"Weight \u03bb in [0, 1] blending Risk-Neutral expectation (0) and CVaR_\u03b1 (1)", None))
#endif // QT_CONFIG(tooltip)
        self.label_sddp_cvar_alpha.setText(QCoreApplication.translate("SddpSettingsWidget", u"CVaR quantile (\u03b1)", None))
#if QT_CONFIG(tooltip)
        self.sddp_cvar_alpha_doubleSpinBox.setToolTip(QCoreApplication.translate("SddpSettingsWidget", u"Tail probability quantile \u03b1 in (0, 1] for Conditional Value-at-Risk", None))
#endif // QT_CONFIG(tooltip)
        self.label_sddp_terminal_water.setText(QCoreApplication.translate("SddpSettingsWidget", u"Terminal water value", None))
#if QT_CONFIG(tooltip)
        self.sddp_terminal_water_value_doubleSpinBox.setToolTip(QCoreApplication.translate("SddpSettingsWidget", u"Marginal terminal water value slope appended after the final stage", None))
#endif // QT_CONFIG(tooltip)
        self.sddp_terminal_water_value_doubleSpinBox.setSuffix(QCoreApplication.translate("SddpSettingsWidget", u" LP/m3", None))
        self.label_sddp_terminal_battery.setText(QCoreApplication.translate("SddpSettingsWidget", u"Terminal battery value", None))
#if QT_CONFIG(tooltip)
        self.sddp_terminal_battery_value_doubleSpinBox.setToolTip(QCoreApplication.translate("SddpSettingsWidget", u"Marginal terminal battery energy value slope appended after the final stage", None))
#endif // QT_CONFIG(tooltip)
        self.sddp_terminal_battery_value_doubleSpinBox.setSuffix(QCoreApplication.translate("SddpSettingsWidget", u" curr/MWh", None))
        self.label_sddp_max_cuts.setText(QCoreApplication.translate("SddpSettingsWidget", u"Max cuts/stage (0=All)", None))
#if QT_CONFIG(tooltip)
        self.sddp_max_cuts_per_stage_spinBox.setToolTip(QCoreApplication.translate("SddpSettingsWidget", u"Maximum number of Benders cuts retained per stage after pruning (0 keeps all non-dominated cuts)", None))
#endif // QT_CONFIG(tooltip)
#if QT_CONFIG(tooltip)
        self.sddp_cyclic_horizon_checkBox.setToolTip(QCoreApplication.translate("SddpSettingsWidget", u"Wrap Stage-0 storage subgradients around to the final stage to prevent end-of-horizon storage depletion", None))
#endif // QT_CONFIG(tooltip)
        self.sddp_cyclic_horizon_checkBox.setText(QCoreApplication.translate("SddpSettingsWidget", u"Cyclic horizon", None))
#if QT_CONFIG(tooltip)
        self.sddp_prune_cuts_checkBox.setToolTip(QCoreApplication.translate("SddpSettingsWidget", u"Periodically prune dominated Benders cuts across visited trial states", None))
#endif // QT_CONFIG(tooltip)
        self.sddp_prune_cuts_checkBox.setText(QCoreApplication.translate("SddpSettingsWidget", u"Prune dominated cuts", None))
        pass
    # retranslateUi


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
from PySide6.QtWidgets import (QApplication, QCheckBox, QComboBox, QDoubleSpinBox,
    QFrame, QGridLayout, QHBoxLayout, QLabel,
    QSizePolicy, QSpacerItem, QSpinBox, QToolButton,
    QWidget)
from VeraGrid.Gui.Icons.icons_rc import *

class Ui_EmtSmallSignalSettingsWidget(object):
    def setupUi(self, EmtSmallSignalSettingsWidget):
        if not EmtSmallSignalSettingsWidget.objectName():
            EmtSmallSignalSettingsWidget.setObjectName(u"EmtSmallSignalSettingsWidget")
        EmtSmallSignalSettingsWidget.setStyleSheet(u"QComboBox, QAbstractSpinBox { min-height: 1.5em; max-height: 1.5em; padding-top: 3px; padding-bottom: 3px; }")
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
        self.emt_sss_build_type_comboBox.setMinimumSize(QSize(250, 0))
        self.emt_sss_build_type_comboBox.setMaximumSize(QSize(250, 16777215))

        self.bodyGrid_EmtSmallSignalSettingsWidget.addWidget(self.emt_sss_build_type_comboBox, 3, 1, 1, 1)

        self.emt_ss_assessment_time_spinBox = QDoubleSpinBox(self.bodyFrame_EmtSmallSignalSettingsWidget)
        self.emt_ss_assessment_time_spinBox.setObjectName(u"emt_ss_assessment_time_spinBox")
        self.emt_ss_assessment_time_spinBox.setMinimumSize(QSize(250, 0))
        self.emt_ss_assessment_time_spinBox.setMaximumSize(QSize(250, 16777215))
        self.emt_ss_assessment_time_spinBox.setDecimals(4)
        self.emt_ss_assessment_time_spinBox.setMinimum(0.000000000000000)
        self.emt_ss_assessment_time_spinBox.setMaximum(1000.000000000000000)
        self.emt_ss_assessment_time_spinBox.setSingleStep(0.010000000000000)
        self.emt_ss_assessment_time_spinBox.setValue(0.100000000000000)

        self.bodyGrid_EmtSmallSignalSettingsWidget.addWidget(self.emt_ss_assessment_time_spinBox, 0, 1, 1, 1)

        self.label_37 = QLabel(self.bodyFrame_EmtSmallSignalSettingsWidget)
        self.label_37.setObjectName(u"label_37")

        self.bodyGrid_EmtSmallSignalSettingsWidget.addWidget(self.label_37, 3, 0, 1, 1)

        self.emt_small_signal_modes_number_spinBox = QDoubleSpinBox(self.bodyFrame_EmtSmallSignalSettingsWidget)
        self.emt_small_signal_modes_number_spinBox.setObjectName(u"emt_small_signal_modes_number_spinBox")
        self.emt_small_signal_modes_number_spinBox.setMinimumSize(QSize(250, 0))
        self.emt_small_signal_modes_number_spinBox.setMaximumSize(QSize(250, 16777215))
        self.emt_small_signal_modes_number_spinBox.setDecimals(0)
        self.emt_small_signal_modes_number_spinBox.setMinimum(1.000000000000000)
        self.emt_small_signal_modes_number_spinBox.setMaximum(10000.000000000000000)
        self.emt_small_signal_modes_number_spinBox.setValue(6.000000000000000)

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
        self.emt_sss_target_period_spinBox.setMinimumSize(QSize(250, 0))
        self.emt_sss_target_period_spinBox.setMaximumSize(QSize(250, 16777215))
        self.emt_sss_target_period_spinBox.setDecimals(4)
        self.emt_sss_target_period_spinBox.setSingleStep(0.010000000000000)
        self.emt_sss_target_period_spinBox.setValue(0.020000000000000)

        self.bodyGrid_EmtSmallSignalSettingsWidget.addWidget(self.emt_sss_target_period_spinBox, 1, 1, 1, 1)

        self.emt_sss_target_frequency_checkBox = QCheckBox(self.bodyFrame_EmtSmallSignalSettingsWidget)
        self.emt_sss_target_frequency_checkBox.setObjectName(u"emt_sss_target_frequency_checkBox")

        self.bodyGrid_EmtSmallSignalSettingsWidget.addWidget(self.emt_sss_target_frequency_checkBox, 4, 0, 1, 1)

        self.emt_sss_target_frequency_spinBox = QDoubleSpinBox(self.bodyFrame_EmtSmallSignalSettingsWidget)
        self.emt_sss_target_frequency_spinBox.setObjectName(u"emt_sss_target_frequency_spinBox")
        self.emt_sss_target_frequency_spinBox.setMinimumSize(QSize(250, 0))
        self.emt_sss_target_frequency_spinBox.setMaximumSize(QSize(250, 16777215))
        self.emt_sss_target_frequency_spinBox.setEnabled(False)
        self.emt_sss_target_frequency_spinBox.setDecimals(3)
        self.emt_sss_target_frequency_spinBox.setMinimum(0.001000000000000)
        self.emt_sss_target_frequency_spinBox.setMaximum(100000.000000000000000)
        self.emt_sss_target_frequency_spinBox.setValue(50.000000000000000)

        self.bodyGrid_EmtSmallSignalSettingsWidget.addWidget(self.emt_sss_target_frequency_spinBox, 4, 1, 1, 1)


        self.outerGrid_EmtSmallSignalSettingsWidget.addWidget(self.bodyFrame_EmtSmallSignalSettingsWidget, 2, 0, 1, 1, Qt.AlignmentFlag.AlignTop)

        self.emt_sss_advanced_toolButton = QToolButton(EmtSmallSignalSettingsWidget)
        self.emt_sss_advanced_toolButton.setObjectName(u"emt_sss_advanced_toolButton")
        self.emt_sss_advanced_toolButton.setCheckable(True)
        self.emt_sss_advanced_toolButton.setChecked(False)
        self.emt_sss_advanced_toolButton.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        self.emt_sss_advanced_toolButton.setAutoRaise(True)
        self.emt_sss_advanced_toolButton.setArrowType(Qt.ArrowType.RightArrow)

        self.outerGrid_EmtSmallSignalSettingsWidget.addWidget(self.emt_sss_advanced_toolButton, 0, 1, 1, 1, Qt.AlignmentFlag.AlignLeft|Qt.AlignmentFlag.AlignBottom)

        self.emt_sss_advanced_frame = QFrame(EmtSmallSignalSettingsWidget)
        self.emt_sss_advanced_frame.setObjectName(u"emt_sss_advanced_frame")
        self.emt_sss_advanced_frame.setFrameShape(QFrame.Shape.NoFrame)
        self.emt_sss_advanced_layout = QGridLayout(self.emt_sss_advanced_frame)
        self.emt_sss_advanced_layout.setObjectName(u"emt_sss_advanced_layout")
        self.emt_sss_advanced_layout.setContentsMargins(12, 0, 0, 0)
        self.emt_sss_arnoldi_title_label = QLabel(self.emt_sss_advanced_frame)
        self.emt_sss_arnoldi_title_label.setObjectName(u"emt_sss_arnoldi_title_label")
        font1 = QFont()
        font1.setBold(True)
        self.emt_sss_arnoldi_title_label.setFont(font1)

        self.emt_sss_advanced_layout.addWidget(self.emt_sss_arnoldi_title_label, 0, 0, 1, 2)

        self.emt_sss_arnoldi_line = QFrame(self.emt_sss_advanced_frame)
        self.emt_sss_arnoldi_line.setObjectName(u"emt_sss_arnoldi_line")
        self.emt_sss_arnoldi_line.setFrameShape(QFrame.Shape.HLine)
        self.emt_sss_arnoldi_line.setFrameShadow(QFrame.Shadow.Sunken)

        self.emt_sss_advanced_layout.addWidget(self.emt_sss_arnoldi_line, 1, 0, 1, 2)

        self.emt_sss_max_krylov_dim_label = QLabel(self.emt_sss_advanced_frame)
        self.emt_sss_max_krylov_dim_label.setObjectName(u"emt_sss_max_krylov_dim_label")

        self.emt_sss_advanced_layout.addWidget(self.emt_sss_max_krylov_dim_label, 2, 0, 1, 1)

        self.emt_sss_max_krylov_dim_spinBox = QSpinBox(self.emt_sss_advanced_frame)
        self.emt_sss_max_krylov_dim_spinBox.setObjectName(u"emt_sss_max_krylov_dim_spinBox")
        self.emt_sss_max_krylov_dim_spinBox.setMinimumSize(QSize(250, 0))
        self.emt_sss_max_krylov_dim_spinBox.setMaximumSize(QSize(250, 16777215))
        self.emt_sss_max_krylov_dim_spinBox.setMinimum(1)
        self.emt_sss_max_krylov_dim_spinBox.setMaximum(10000)
        self.emt_sss_max_krylov_dim_spinBox.setValue(30)

        self.emt_sss_advanced_layout.addWidget(self.emt_sss_max_krylov_dim_spinBox, 2, 1, 1, 1)

        self.emt_sss_max_krylov_dim_cap_label = QLabel(self.emt_sss_advanced_frame)
        self.emt_sss_max_krylov_dim_cap_label.setObjectName(u"emt_sss_max_krylov_dim_cap_label")

        self.emt_sss_advanced_layout.addWidget(self.emt_sss_max_krylov_dim_cap_label, 3, 0, 1, 1)

        self.emt_sss_max_krylov_dim_cap_spinBox = QSpinBox(self.emt_sss_advanced_frame)
        self.emt_sss_max_krylov_dim_cap_spinBox.setObjectName(u"emt_sss_max_krylov_dim_cap_spinBox")
        self.emt_sss_max_krylov_dim_cap_spinBox.setMinimumSize(QSize(250, 0))
        self.emt_sss_max_krylov_dim_cap_spinBox.setMaximumSize(QSize(250, 16777215))
        self.emt_sss_max_krylov_dim_cap_spinBox.setMinimum(0)
        self.emt_sss_max_krylov_dim_cap_spinBox.setMaximum(100000)
        self.emt_sss_max_krylov_dim_cap_spinBox.setValue(0)

        self.emt_sss_advanced_layout.addWidget(self.emt_sss_max_krylov_dim_cap_spinBox, 3, 1, 1, 1)

        self.emt_sss_min_block_size_label = QLabel(self.emt_sss_advanced_frame)
        self.emt_sss_min_block_size_label.setObjectName(u"emt_sss_min_block_size_label")

        self.emt_sss_advanced_layout.addWidget(self.emt_sss_min_block_size_label, 4, 0, 1, 1)

        self.emt_sss_min_block_size_spinBox = QSpinBox(self.emt_sss_advanced_frame)
        self.emt_sss_min_block_size_spinBox.setObjectName(u"emt_sss_min_block_size_spinBox")
        self.emt_sss_min_block_size_spinBox.setMinimumSize(QSize(250, 0))
        self.emt_sss_min_block_size_spinBox.setMaximumSize(QSize(250, 16777215))
        self.emt_sss_min_block_size_spinBox.setMinimum(0)
        self.emt_sss_min_block_size_spinBox.setMaximum(1000)
        self.emt_sss_min_block_size_spinBox.setValue(0)

        self.emt_sss_advanced_layout.addWidget(self.emt_sss_min_block_size_spinBox, 4, 1, 1, 1)

        self.emt_sss_max_block_size_label = QLabel(self.emt_sss_advanced_frame)
        self.emt_sss_max_block_size_label.setObjectName(u"emt_sss_max_block_size_label")

        self.emt_sss_advanced_layout.addWidget(self.emt_sss_max_block_size_label, 5, 0, 1, 1)

        self.emt_sss_max_block_size_spinBox = QSpinBox(self.emt_sss_advanced_frame)
        self.emt_sss_max_block_size_spinBox.setObjectName(u"emt_sss_max_block_size_spinBox")
        self.emt_sss_max_block_size_spinBox.setMinimumSize(QSize(250, 0))
        self.emt_sss_max_block_size_spinBox.setMaximumSize(QSize(250, 16777215))
        self.emt_sss_max_block_size_spinBox.setMinimum(0)
        self.emt_sss_max_block_size_spinBox.setMaximum(1000)
        self.emt_sss_max_block_size_spinBox.setValue(0)

        self.emt_sss_advanced_layout.addWidget(self.emt_sss_max_block_size_spinBox, 5, 1, 1, 1)

        self.emt_sss_max_restarts_label = QLabel(self.emt_sss_advanced_frame)
        self.emt_sss_max_restarts_label.setObjectName(u"emt_sss_max_restarts_label")

        self.emt_sss_advanced_layout.addWidget(self.emt_sss_max_restarts_label, 6, 0, 1, 1)

        self.emt_sss_max_restarts_spinBox = QSpinBox(self.emt_sss_advanced_frame)
        self.emt_sss_max_restarts_spinBox.setObjectName(u"emt_sss_max_restarts_spinBox")
        self.emt_sss_max_restarts_spinBox.setMinimumSize(QSize(250, 0))
        self.emt_sss_max_restarts_spinBox.setMaximumSize(QSize(250, 16777215))
        self.emt_sss_max_restarts_spinBox.setMinimum(0)
        self.emt_sss_max_restarts_spinBox.setMaximum(1000)
        self.emt_sss_max_restarts_spinBox.setValue(4)

        self.emt_sss_advanced_layout.addWidget(self.emt_sss_max_restarts_spinBox, 6, 1, 1, 1)

        self.emt_sss_restart_tol_label = QLabel(self.emt_sss_advanced_frame)
        self.emt_sss_restart_tol_label.setObjectName(u"emt_sss_restart_tol_label")

        self.emt_sss_advanced_layout.addWidget(self.emt_sss_restart_tol_label, 7, 0, 1, 1)

        self.emt_sss_restart_tol_spinBox = QSpinBox(self.emt_sss_advanced_frame)
        self.emt_sss_restart_tol_spinBox.setObjectName(u"emt_sss_restart_tol_spinBox")
        self.emt_sss_restart_tol_spinBox.setMinimumSize(QSize(250, 0))
        self.emt_sss_restart_tol_spinBox.setMaximumSize(QSize(250, 16777215))
        self.emt_sss_restart_tol_spinBox.setMinimum(1)
        self.emt_sss_restart_tol_spinBox.setMaximum(15)
        self.emt_sss_restart_tol_spinBox.setValue(6)

        self.emt_sss_advanced_layout.addWidget(self.emt_sss_restart_tol_spinBox, 7, 1, 1, 1)

        self.emt_sss_adaptive_restart_checkBox = QCheckBox(self.emt_sss_advanced_frame)
        self.emt_sss_adaptive_restart_checkBox.setObjectName(u"emt_sss_adaptive_restart_checkBox")
        self.emt_sss_adaptive_restart_checkBox.setChecked(True)

        self.emt_sss_advanced_layout.addWidget(self.emt_sss_adaptive_restart_checkBox, 8, 0, 1, 2)

        self.emt_sss_use_refined_ritz_checkBox = QCheckBox(self.emt_sss_advanced_frame)
        self.emt_sss_use_refined_ritz_checkBox.setObjectName(u"emt_sss_use_refined_ritz_checkBox")
        self.emt_sss_use_refined_ritz_checkBox.setChecked(True)

        self.emt_sss_advanced_layout.addWidget(self.emt_sss_use_refined_ritz_checkBox, 9, 0, 1, 2)

        self.emt_sss_stagnation_improve_ratio_label = QLabel(self.emt_sss_advanced_frame)
        self.emt_sss_stagnation_improve_ratio_label.setObjectName(u"emt_sss_stagnation_improve_ratio_label")

        self.emt_sss_advanced_layout.addWidget(self.emt_sss_stagnation_improve_ratio_label, 10, 0, 1, 1)

        self.emt_sss_stagnation_improve_ratio_spinBox = QDoubleSpinBox(self.emt_sss_advanced_frame)
        self.emt_sss_stagnation_improve_ratio_spinBox.setObjectName(u"emt_sss_stagnation_improve_ratio_spinBox")
        self.emt_sss_stagnation_improve_ratio_spinBox.setMinimumSize(QSize(250, 0))
        self.emt_sss_stagnation_improve_ratio_spinBox.setMaximumSize(QSize(250, 16777215))
        self.emt_sss_stagnation_improve_ratio_spinBox.setDecimals(2)
        self.emt_sss_stagnation_improve_ratio_spinBox.setMinimum(0.000000000000000)
        self.emt_sss_stagnation_improve_ratio_spinBox.setMaximum(1.000000000000000)
        self.emt_sss_stagnation_improve_ratio_spinBox.setSingleStep(0.050000000000000)
        self.emt_sss_stagnation_improve_ratio_spinBox.setValue(0.900000000000000)

        self.emt_sss_advanced_layout.addWidget(self.emt_sss_stagnation_improve_ratio_spinBox, 10, 1, 1, 1)

        self.emt_sss_stagnation_patience_label = QLabel(self.emt_sss_advanced_frame)
        self.emt_sss_stagnation_patience_label.setObjectName(u"emt_sss_stagnation_patience_label")

        self.emt_sss_advanced_layout.addWidget(self.emt_sss_stagnation_patience_label, 11, 0, 1, 1)

        self.emt_sss_stagnation_patience_spinBox = QSpinBox(self.emt_sss_advanced_frame)
        self.emt_sss_stagnation_patience_spinBox.setObjectName(u"emt_sss_stagnation_patience_spinBox")
        self.emt_sss_stagnation_patience_spinBox.setMinimumSize(QSize(250, 0))
        self.emt_sss_stagnation_patience_spinBox.setMaximumSize(QSize(250, 16777215))
        self.emt_sss_stagnation_patience_spinBox.setMinimum(1)
        self.emt_sss_stagnation_patience_spinBox.setMaximum(100)
        self.emt_sss_stagnation_patience_spinBox.setValue(2)

        self.emt_sss_advanced_layout.addWidget(self.emt_sss_stagnation_patience_spinBox, 11, 1, 1, 1)


        self.outerGrid_EmtSmallSignalSettingsWidget.addWidget(self.emt_sss_advanced_frame, 2, 1, 1, 1, Qt.AlignmentFlag.AlignTop)

        self.hspacer_EmtSmallSignalSettingsWidget = QSpacerItem(40, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.outerGrid_EmtSmallSignalSettingsWidget.addItem(self.hspacer_EmtSmallSignalSettingsWidget, 2, 2, 1, 1)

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
        self.emt_ss_assessment_time_spinBox.setToolTip(QCoreApplication.translate("EmtSmallSignalSettingsWidget", u"<html><head/><body><p>Time simulated before the analysis so the system settles into steady state.</p></body></html>", None))
#endif // QT_CONFIG(tooltip)
        self.emt_ss_assessment_time_spinBox.setSuffix(QCoreApplication.translate("EmtSmallSignalSettingsWidget", u" s", None))
        self.label_37.setText(QCoreApplication.translate("EmtSmallSignalSettingsWidget", u"Build type", None))
#if QT_CONFIG(tooltip)
        self.emt_small_signal_modes_number_spinBox.setToolTip(QCoreApplication.translate("EmtSmallSignalSettingsWidget", u"<html><head/><body><p>Number of Floquet multipliers to compute.</p></body></html>", None))
#endif // QT_CONFIG(tooltip)
        self.label_60.setText(QCoreApplication.translate("EmtSmallSignalSettingsWidget", u"Target period", None))
        self.label_437.setText(QCoreApplication.translate("EmtSmallSignalSettingsWidget", u"Assessment time", None))
        self.label_56.setText(QCoreApplication.translate("EmtSmallSignalSettingsWidget", u"Modes", None))
#if QT_CONFIG(tooltip)
        self.emt_sss_target_period_spinBox.setToolTip(QCoreApplication.translate("EmtSmallSignalSettingsWidget", u"<html><head/><body><p>Period of the periodic orbit. </p></body></html>", None))
#endif // QT_CONFIG(tooltip)
        self.emt_sss_target_period_spinBox.setSuffix(QCoreApplication.translate("EmtSmallSignalSettingsWidget", u" s", None))
#if QT_CONFIG(tooltip)
        self.emt_sss_target_frequency_checkBox.setToolTip(QCoreApplication.translate("EmtSmallSignalSettingsWidget", u"<html><head/><body><p>Focus the analysis on one oscillation frequency.</p></body></html>", None))
#endif // QT_CONFIG(tooltip)
        self.emt_sss_target_frequency_checkBox.setText(QCoreApplication.translate("EmtSmallSignalSettingsWidget", u"Target frequency", None))
#if QT_CONFIG(tooltip)
        self.emt_sss_target_frequency_spinBox.setToolTip(QCoreApplication.translate("EmtSmallSignalSettingsWidget", u"<html><head/><body><p>Oscillation frequency to target.</p></body></html>", None))
#endif // QT_CONFIG(tooltip)
        self.emt_sss_target_frequency_spinBox.setSuffix(QCoreApplication.translate("EmtSmallSignalSettingsWidget", u" Hz", None))
        self.emt_sss_advanced_toolButton.setText(QCoreApplication.translate("EmtSmallSignalSettingsWidget", u"Advanced settings", None))
        self.emt_sss_arnoldi_title_label.setText(QCoreApplication.translate("EmtSmallSignalSettingsWidget", u"Arnoldi", None))
        self.emt_sss_max_krylov_dim_label.setText(QCoreApplication.translate("EmtSmallSignalSettingsWidget", u"Krylov dimension", None))
#if QT_CONFIG(tooltip)
        self.emt_sss_max_krylov_dim_spinBox.setToolTip(QCoreApplication.translate("EmtSmallSignalSettingsWidget", u"<html><head/><body><p>Krylov subspace dimension of each restart cycle.</p></body></html>", None))
#endif // QT_CONFIG(tooltip)
        self.emt_sss_max_krylov_dim_cap_label.setText(QCoreApplication.translate("EmtSmallSignalSettingsWidget", u"Max. Krylov dimension", None))
#if QT_CONFIG(tooltip)
        self.emt_sss_max_krylov_dim_cap_spinBox.setToolTip(QCoreApplication.translate("EmtSmallSignalSettingsWidget", u"<html><head/><body><p>Upper cap of the adaptive Krylov dimension.</p></body></html>", None))
#endif // QT_CONFIG(tooltip)
        self.emt_sss_max_krylov_dim_cap_spinBox.setSpecialValueText(QCoreApplication.translate("EmtSmallSignalSettingsWidget", u"auto", None))
        self.emt_sss_min_block_size_label.setText(QCoreApplication.translate("EmtSmallSignalSettingsWidget", u"Min. block size", None))
#if QT_CONFIG(tooltip)
        self.emt_sss_min_block_size_spinBox.setToolTip(QCoreApplication.translate("EmtSmallSignalSettingsWidget", u"<html><head/><body><p>Smallest block of the restarted block Arnoldi.</p></body></html>", None))
#endif // QT_CONFIG(tooltip)
        self.emt_sss_min_block_size_spinBox.setSpecialValueText(QCoreApplication.translate("EmtSmallSignalSettingsWidget", u"auto", None))
        self.emt_sss_max_block_size_label.setText(QCoreApplication.translate("EmtSmallSignalSettingsWidget", u"Max. block size", None))
#if QT_CONFIG(tooltip)
        self.emt_sss_max_block_size_spinBox.setToolTip(QCoreApplication.translate("EmtSmallSignalSettingsWidget", u"<html><head/><body><p>Largest block of the restarted block Arnoldi.</p></body></html>", None))
#endif // QT_CONFIG(tooltip)
        self.emt_sss_max_block_size_spinBox.setSpecialValueText(QCoreApplication.translate("EmtSmallSignalSettingsWidget", u"auto", None))
        self.emt_sss_max_restarts_label.setText(QCoreApplication.translate("EmtSmallSignalSettingsWidget", u"Max. restarts", None))
#if QT_CONFIG(tooltip)
        self.emt_sss_max_restarts_spinBox.setToolTip(QCoreApplication.translate("EmtSmallSignalSettingsWidget", u"<html><head/><body><p>Maximum restart cycles.</p></body></html>", None))
#endif // QT_CONFIG(tooltip)
        self.emt_sss_restart_tol_label.setText(QCoreApplication.translate("EmtSmallSignalSettingsWidget", u"Restart tolerance", None))
#if QT_CONFIG(tooltip)
        self.emt_sss_restart_tol_spinBox.setToolTip(QCoreApplication.translate("EmtSmallSignalSettingsWidget", u"<html><head/><body><p>Relative residual tolerance of a converged Ritz pair.</p></body></html>", None))
#endif // QT_CONFIG(tooltip)
        self.emt_sss_restart_tol_spinBox.setPrefix(QCoreApplication.translate("EmtSmallSignalSettingsWidget", u"1e-", None))
#if QT_CONFIG(tooltip)
        self.emt_sss_adaptive_restart_checkBox.setToolTip(QCoreApplication.translate("EmtSmallSignalSettingsWidget", u"<html><head/><body><p>Adapt the block size and depth when the residual stagnates.</p></body></html>", None))
#endif // QT_CONFIG(tooltip)
        self.emt_sss_adaptive_restart_checkBox.setText(QCoreApplication.translate("EmtSmallSignalSettingsWidget", u"Adaptive restart", None))
#if QT_CONFIG(tooltip)
        self.emt_sss_use_refined_ritz_checkBox.setToolTip(QCoreApplication.translate("EmtSmallSignalSettingsWidget", u"<html><head/><body><p>Seed the restarts with refined Ritz vectors.</p></body></html>", None))
#endif // QT_CONFIG(tooltip)
        self.emt_sss_use_refined_ritz_checkBox.setText(QCoreApplication.translate("EmtSmallSignalSettingsWidget", u"Refined Ritz vectors", None))
        self.emt_sss_stagnation_improve_ratio_label.setText(QCoreApplication.translate("EmtSmallSignalSettingsWidget", u"Stagnation improvement ratio", None))
#if QT_CONFIG(tooltip)
        self.emt_sss_stagnation_improve_ratio_spinBox.setToolTip(QCoreApplication.translate("EmtSmallSignalSettingsWidget", u"<html><head/><body><p>Residual improvement below which the restart adapts.</p></body></html>", None))
#endif // QT_CONFIG(tooltip)
        self.emt_sss_stagnation_patience_label.setText(QCoreApplication.translate("EmtSmallSignalSettingsWidget", u"Stagnation patience", None))
#if QT_CONFIG(tooltip)
        self.emt_sss_stagnation_patience_spinBox.setToolTip(QCoreApplication.translate("EmtSmallSignalSettingsWidget", u"<html><head/><body><p>Cycles observed before declaring stagnation.</p></body></html>", None))
#endif // QT_CONFIG(tooltip)
        pass
    # retranslateUi


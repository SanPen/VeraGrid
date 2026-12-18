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
from PySide6.QtWidgets import (QApplication, QCheckBox, QComboBox, QDoubleSpinBox,
    QFrame, QGridLayout, QHBoxLayout, QLabel,
    QSizePolicy, QSpacerItem, QSpinBox, QToolButton,
    QWidget)
from VeraGrid.Gui.Icons.icons_rc import *

class Ui_RmsSettingsWidget(object):
    def setupUi(self, RmsSettingsWidget):
        if not RmsSettingsWidget.objectName():
            RmsSettingsWidget.setObjectName(u"RmsSettingsWidget")
        RmsSettingsWidget.setStyleSheet(u"QComboBox, QAbstractSpinBox { min-height: 1.5em; max-height: 1.5em; padding-top: 3px; padding-bottom: 3px; }")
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
        self.rms_integration_method_comboBox.setMinimumSize(QSize(250, 0))
        self.rms_integration_method_comboBox.setMaximumSize(QSize(250, 16777215))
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
        self.rms_problem_comboBox.setMinimumSize(QSize(250, 0))
        self.rms_problem_comboBox.setMaximumSize(QSize(250, 16777215))

        self.gridLayout_32.addWidget(self.rms_problem_comboBox, 2, 3, 1, 1)

        self.rms_sim_time_spinBox = QDoubleSpinBox(self.frame_113)
        self.rms_sim_time_spinBox.setObjectName(u"rms_sim_time_spinBox")
        self.rms_sim_time_spinBox.setMinimumSize(QSize(250, 0))
        self.rms_sim_time_spinBox.setMaximumSize(QSize(250, 16777215))
        self.rms_sim_time_spinBox.setDecimals(4)
        self.rms_sim_time_spinBox.setMinimum(0.000000000000000)
        self.rms_sim_time_spinBox.setMaximum(1000.000000000000000)
        self.rms_sim_time_spinBox.setSingleStep(0.010000000000000)
        self.rms_sim_time_spinBox.setValue(5.000000000000000)

        self.gridLayout_32.addWidget(self.rms_sim_time_spinBox, 4, 3, 1, 1)

        self.tolerance_rms_spinBox = QSpinBox(self.frame_113)
        self.tolerance_rms_spinBox.setObjectName(u"tolerance_rms_spinBox")
        self.tolerance_rms_spinBox.setMinimumSize(QSize(250, 0))
        self.tolerance_rms_spinBox.setMaximumSize(QSize(250, 16777215))
        self.tolerance_rms_spinBox.setMinimum(1)
        self.tolerance_rms_spinBox.setMaximum(15)
        self.tolerance_rms_spinBox.setValue(6)

        self.gridLayout_32.addWidget(self.tolerance_rms_spinBox, 3, 3, 1, 1)

        self.rms_h_spinBox = QDoubleSpinBox(self.frame_113)
        self.rms_h_spinBox.setObjectName(u"rms_h_spinBox")
        self.rms_h_spinBox.setMinimumSize(QSize(250, 0))
        self.rms_h_spinBox.setMaximumSize(QSize(250, 16777215))
        self.rms_h_spinBox.setDecimals(6)
        self.rms_h_spinBox.setMinimum(0.000000000000000)
        self.rms_h_spinBox.setMaximum(1000.000000000000000)
        self.rms_h_spinBox.setSingleStep(0.001000000000000)
        self.rms_h_spinBox.setValue(0.001000000000000)

        self.gridLayout_32.addWidget(self.rms_h_spinBox, 5, 3, 1, 1)

        self.rms_initialization_method_comboBox = QComboBox(self.frame_113)
        self.rms_initialization_method_comboBox.addItem("")
        self.rms_initialization_method_comboBox.addItem("")
        self.rms_initialization_method_comboBox.addItem("")
        self.rms_initialization_method_comboBox.addItem("")
        self.rms_initialization_method_comboBox.setObjectName(u"rms_initialization_method_comboBox")
        self.rms_initialization_method_comboBox.setMinimumSize(QSize(250, 0))
        self.rms_initialization_method_comboBox.setMaximumSize(QSize(250, 16777215))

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


        self.gridLayout_33.addWidget(self.frame_113, 2, 0, 2, 3, Qt.AlignmentFlag.AlignTop)

        self.rms_advanced_toolButton = QToolButton(RmsSettingsWidget)
        self.rms_advanced_toolButton.setObjectName(u"rms_advanced_toolButton")
        self.rms_advanced_toolButton.setCheckable(True)
        self.rms_advanced_toolButton.setChecked(False)
        self.rms_advanced_toolButton.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        self.rms_advanced_toolButton.setAutoRaise(True)
        self.rms_advanced_toolButton.setArrowType(Qt.ArrowType.RightArrow)

        self.gridLayout_33.addWidget(self.rms_advanced_toolButton, 0, 3, 1, 1, Qt.AlignmentFlag.AlignLeft|Qt.AlignmentFlag.AlignBottom)

        self.rms_advanced_frame = QFrame(RmsSettingsWidget)
        self.rms_advanced_frame.setObjectName(u"rms_advanced_frame")
        self.rms_advanced_frame.setFrameShape(QFrame.Shape.NoFrame)
        self.rms_advanced_layout = QGridLayout(self.rms_advanced_frame)
        self.rms_advanced_layout.setObjectName(u"rms_advanced_layout")
        self.rms_advanced_layout.setContentsMargins(12, 0, 0, 0)
        self.rms_newton_title_label = QLabel(self.rms_advanced_frame)
        self.rms_newton_title_label.setObjectName(u"rms_newton_title_label")
        font1 = QFont()
        font1.setBold(True)
        self.rms_newton_title_label.setFont(font1)

        self.rms_advanced_layout.addWidget(self.rms_newton_title_label, 0, 0, 1, 2)

        self.rms_newton_line = QFrame(self.rms_advanced_frame)
        self.rms_newton_line.setObjectName(u"rms_newton_line")
        self.rms_newton_line.setFrameShape(QFrame.Shape.HLine)
        self.rms_newton_line.setFrameShadow(QFrame.Shadow.Sunken)

        self.rms_advanced_layout.addWidget(self.rms_newton_line, 1, 0, 1, 2)

        self.rms_max_iter_label = QLabel(self.rms_advanced_frame)
        self.rms_max_iter_label.setObjectName(u"rms_max_iter_label")

        self.rms_advanced_layout.addWidget(self.rms_max_iter_label, 2, 0, 1, 1)

        self.rms_max_iter_spinBox = QSpinBox(self.rms_advanced_frame)
        self.rms_max_iter_spinBox.setObjectName(u"rms_max_iter_spinBox")
        self.rms_max_iter_spinBox.setMinimumSize(QSize(250, 0))
        self.rms_max_iter_spinBox.setMaximumSize(QSize(250, 16777215))
        self.rms_max_iter_spinBox.setMinimum(1)
        self.rms_max_iter_spinBox.setMaximum(100000)
        self.rms_max_iter_spinBox.setValue(1000)

        self.rms_advanced_layout.addWidget(self.rms_max_iter_spinBox, 2, 1, 1, 1)

        self.rms_limit_newton_correction_checkBox = QCheckBox(self.rms_advanced_frame)
        self.rms_limit_newton_correction_checkBox.setObjectName(u"rms_limit_newton_correction_checkBox")
        self.rms_limit_newton_correction_checkBox.setChecked(True)

        self.rms_advanced_layout.addWidget(self.rms_limit_newton_correction_checkBox, 3, 0, 1, 2)

        self.rms_sparse_solver_label = QLabel(self.rms_advanced_frame)
        self.rms_sparse_solver_label.setObjectName(u"rms_sparse_solver_label")

        self.rms_advanced_layout.addWidget(self.rms_sparse_solver_label, 4, 0, 1, 1)

        self.rms_sparse_solver_comboBox = QComboBox(self.rms_advanced_frame)
        self.rms_sparse_solver_comboBox.setObjectName(u"rms_sparse_solver_comboBox")
        self.rms_sparse_solver_comboBox.setMinimumSize(QSize(250, 0))
        self.rms_sparse_solver_comboBox.setMaximumSize(QSize(250, 16777215))

        self.rms_advanced_layout.addWidget(self.rms_sparse_solver_comboBox, 4, 1, 1, 1)

        self.rms_initialization_spacer = QSpacerItem(0, 10, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Fixed)

        self.rms_advanced_layout.addItem(self.rms_initialization_spacer, 5, 0, 1, 2)

        self.rms_initialization_title_label = QLabel(self.rms_advanced_frame)
        self.rms_initialization_title_label.setObjectName(u"rms_initialization_title_label")
        self.rms_initialization_title_label.setFont(font1)

        self.rms_advanced_layout.addWidget(self.rms_initialization_title_label, 6, 0, 1, 2)

        self.rms_initialization_line = QFrame(self.rms_advanced_frame)
        self.rms_initialization_line.setObjectName(u"rms_initialization_line")
        self.rms_initialization_line.setFrameShape(QFrame.Shape.HLine)
        self.rms_initialization_line.setFrameShadow(QFrame.Shadow.Sunken)

        self.rms_advanced_layout.addWidget(self.rms_initialization_line, 7, 0, 1, 2)

        self.rms_init_fix_pf_bus_voltages_checkBox = QCheckBox(self.rms_advanced_frame)
        self.rms_init_fix_pf_bus_voltages_checkBox.setObjectName(u"rms_init_fix_pf_bus_voltages_checkBox")
        self.rms_init_fix_pf_bus_voltages_checkBox.setChecked(False)

        self.rms_advanced_layout.addWidget(self.rms_init_fix_pf_bus_voltages_checkBox, 8, 0, 1, 2)

        self.rms_events_spacer = QSpacerItem(0, 10, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Fixed)

        self.rms_advanced_layout.addItem(self.rms_events_spacer, 9, 0, 1, 2)

        self.rms_events_title_label = QLabel(self.rms_advanced_frame)
        self.rms_events_title_label.setObjectName(u"rms_events_title_label")
        self.rms_events_title_label.setFont(font1)

        self.rms_advanced_layout.addWidget(self.rms_events_title_label, 10, 0, 1, 2)

        self.rms_events_line = QFrame(self.rms_advanced_frame)
        self.rms_events_line.setObjectName(u"rms_events_line")
        self.rms_events_line.setFrameShape(QFrame.Shape.HLine)
        self.rms_events_line.setFrameShadow(QFrame.Shadow.Sunken)

        self.rms_advanced_layout.addWidget(self.rms_events_line, 11, 0, 1, 2)

        self.rms_locate_logic_events_checkBox = QCheckBox(self.rms_advanced_frame)
        self.rms_locate_logic_events_checkBox.setObjectName(u"rms_locate_logic_events_checkBox")
        self.rms_locate_logic_events_checkBox.setChecked(True)

        self.rms_advanced_layout.addWidget(self.rms_locate_logic_events_checkBox, 12, 0, 1, 2)

        self.rms_logic_event_time_tolerance_label = QLabel(self.rms_advanced_frame)
        self.rms_logic_event_time_tolerance_label.setObjectName(u"rms_logic_event_time_tolerance_label")

        self.rms_advanced_layout.addWidget(self.rms_logic_event_time_tolerance_label, 13, 0, 1, 1)

        self.rms_logic_event_time_tolerance_spinBox = QSpinBox(self.rms_advanced_frame)
        self.rms_logic_event_time_tolerance_spinBox.setObjectName(u"rms_logic_event_time_tolerance_spinBox")
        self.rms_logic_event_time_tolerance_spinBox.setMinimumSize(QSize(250, 0))
        self.rms_logic_event_time_tolerance_spinBox.setMaximumSize(QSize(250, 16777215))
        self.rms_logic_event_time_tolerance_spinBox.setMinimum(1)
        self.rms_logic_event_time_tolerance_spinBox.setMaximum(15)
        self.rms_logic_event_time_tolerance_spinBox.setValue(6)

        self.rms_advanced_layout.addWidget(self.rms_logic_event_time_tolerance_spinBox, 13, 1, 1, 1)

        self.rms_exclude_ac_deenergised_buses_checkBox = QCheckBox(self.rms_advanced_frame)
        self.rms_exclude_ac_deenergised_buses_checkBox.setObjectName(u"rms_exclude_ac_deenergised_buses_checkBox")
        self.rms_exclude_ac_deenergised_buses_checkBox.setChecked(False)

        self.rms_advanced_layout.addWidget(self.rms_exclude_ac_deenergised_buses_checkBox, 14, 0, 1, 2)

        self.rms_bdf_spacer = QSpacerItem(0, 10, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Fixed)

        self.rms_advanced_layout.addItem(self.rms_bdf_spacer, 15, 0, 1, 2)

        self.rms_bdf_title_label = QLabel(self.rms_advanced_frame)
        self.rms_bdf_title_label.setObjectName(u"rms_bdf_title_label")
        self.rms_bdf_title_label.setFont(font1)

        self.rms_advanced_layout.addWidget(self.rms_bdf_title_label, 16, 0, 1, 2)

        self.rms_bdf_line = QFrame(self.rms_advanced_frame)
        self.rms_bdf_line.setObjectName(u"rms_bdf_line")
        self.rms_bdf_line.setFrameShape(QFrame.Shape.HLine)
        self.rms_bdf_line.setFrameShadow(QFrame.Shadow.Sunken)

        self.rms_advanced_layout.addWidget(self.rms_bdf_line, 17, 0, 1, 2)

        self.rms_bdf_absolute_tolerance_label = QLabel(self.rms_advanced_frame)
        self.rms_bdf_absolute_tolerance_label.setObjectName(u"rms_bdf_absolute_tolerance_label")

        self.rms_advanced_layout.addWidget(self.rms_bdf_absolute_tolerance_label, 18, 0, 1, 1)

        self.rms_bdf_absolute_tolerance_spinBox = QSpinBox(self.rms_advanced_frame)
        self.rms_bdf_absolute_tolerance_spinBox.setObjectName(u"rms_bdf_absolute_tolerance_spinBox")
        self.rms_bdf_absolute_tolerance_spinBox.setMinimumSize(QSize(250, 0))
        self.rms_bdf_absolute_tolerance_spinBox.setMaximumSize(QSize(250, 16777215))
        self.rms_bdf_absolute_tolerance_spinBox.setMinimum(1)
        self.rms_bdf_absolute_tolerance_spinBox.setMaximum(15)
        self.rms_bdf_absolute_tolerance_spinBox.setValue(6)

        self.rms_advanced_layout.addWidget(self.rms_bdf_absolute_tolerance_spinBox, 18, 1, 1, 1)

        self.rms_bdf_relative_tolerance_label = QLabel(self.rms_advanced_frame)
        self.rms_bdf_relative_tolerance_label.setObjectName(u"rms_bdf_relative_tolerance_label")

        self.rms_advanced_layout.addWidget(self.rms_bdf_relative_tolerance_label, 19, 0, 1, 1)

        self.rms_bdf_relative_tolerance_spinBox = QSpinBox(self.rms_advanced_frame)
        self.rms_bdf_relative_tolerance_spinBox.setObjectName(u"rms_bdf_relative_tolerance_spinBox")
        self.rms_bdf_relative_tolerance_spinBox.setMinimumSize(QSize(250, 0))
        self.rms_bdf_relative_tolerance_spinBox.setMaximumSize(QSize(250, 16777215))
        self.rms_bdf_relative_tolerance_spinBox.setMinimum(1)
        self.rms_bdf_relative_tolerance_spinBox.setMaximum(15)
        self.rms_bdf_relative_tolerance_spinBox.setValue(3)

        self.rms_advanced_layout.addWidget(self.rms_bdf_relative_tolerance_spinBox, 19, 1, 1, 1)

        self.rms_bdf_max_step_label = QLabel(self.rms_advanced_frame)
        self.rms_bdf_max_step_label.setObjectName(u"rms_bdf_max_step_label")

        self.rms_advanced_layout.addWidget(self.rms_bdf_max_step_label, 20, 0, 1, 1)

        self.rms_bdf_max_step_spinBox = QDoubleSpinBox(self.rms_advanced_frame)
        self.rms_bdf_max_step_spinBox.setObjectName(u"rms_bdf_max_step_spinBox")
        self.rms_bdf_max_step_spinBox.setMinimumSize(QSize(250, 0))
        self.rms_bdf_max_step_spinBox.setMaximumSize(QSize(250, 16777215))
        self.rms_bdf_max_step_spinBox.setDecimals(6)
        self.rms_bdf_max_step_spinBox.setMinimum(0.000001000000000)
        self.rms_bdf_max_step_spinBox.setMaximum(1000.000000000000000)
        self.rms_bdf_max_step_spinBox.setSingleStep(0.001000000000000)
        self.rms_bdf_max_step_spinBox.setValue(0.010000000000000)

        self.rms_advanced_layout.addWidget(self.rms_bdf_max_step_spinBox, 20, 1, 1, 1)

        self.rms_bdf_initial_step_label = QLabel(self.rms_advanced_frame)
        self.rms_bdf_initial_step_label.setObjectName(u"rms_bdf_initial_step_label")

        self.rms_advanced_layout.addWidget(self.rms_bdf_initial_step_label, 21, 0, 1, 1)

        self.rms_bdf_initial_step_spinBox = QDoubleSpinBox(self.rms_advanced_frame)
        self.rms_bdf_initial_step_spinBox.setObjectName(u"rms_bdf_initial_step_spinBox")
        self.rms_bdf_initial_step_spinBox.setMinimumSize(QSize(250, 0))
        self.rms_bdf_initial_step_spinBox.setMaximumSize(QSize(250, 16777215))
        self.rms_bdf_initial_step_spinBox.setDecimals(6)
        self.rms_bdf_initial_step_spinBox.setMinimum(0.000000000000000)
        self.rms_bdf_initial_step_spinBox.setMaximum(1000.000000000000000)
        self.rms_bdf_initial_step_spinBox.setSingleStep(0.001000000000000)
        self.rms_bdf_initial_step_spinBox.setValue(0.000000000000000)

        self.rms_advanced_layout.addWidget(self.rms_bdf_initial_step_spinBox, 21, 1, 1, 1)

        self.rms_bdf_min_step_label = QLabel(self.rms_advanced_frame)
        self.rms_bdf_min_step_label.setObjectName(u"rms_bdf_min_step_label")

        self.rms_advanced_layout.addWidget(self.rms_bdf_min_step_label, 22, 0, 1, 1)

        self.rms_bdf_min_step_spinBox = QDoubleSpinBox(self.rms_advanced_frame)
        self.rms_bdf_min_step_spinBox.setObjectName(u"rms_bdf_min_step_spinBox")
        self.rms_bdf_min_step_spinBox.setMinimumSize(QSize(250, 0))
        self.rms_bdf_min_step_spinBox.setMaximumSize(QSize(250, 16777215))
        self.rms_bdf_min_step_spinBox.setDecimals(8)
        self.rms_bdf_min_step_spinBox.setMinimum(0.000000000000000)
        self.rms_bdf_min_step_spinBox.setMaximum(1000.000000000000000)
        self.rms_bdf_min_step_spinBox.setSingleStep(0.000001000000000)
        self.rms_bdf_min_step_spinBox.setValue(0.000000000000000)

        self.rms_advanced_layout.addWidget(self.rms_bdf_min_step_spinBox, 22, 1, 1, 1)

        self.rms_bdf_max_order_label = QLabel(self.rms_advanced_frame)
        self.rms_bdf_max_order_label.setObjectName(u"rms_bdf_max_order_label")

        self.rms_advanced_layout.addWidget(self.rms_bdf_max_order_label, 23, 0, 1, 1)

        self.rms_bdf_max_order_spinBox = QSpinBox(self.rms_advanced_frame)
        self.rms_bdf_max_order_spinBox.setObjectName(u"rms_bdf_max_order_spinBox")
        self.rms_bdf_max_order_spinBox.setMinimumSize(QSize(250, 0))
        self.rms_bdf_max_order_spinBox.setMaximumSize(QSize(250, 16777215))
        self.rms_bdf_max_order_spinBox.setMinimum(1)
        self.rms_bdf_max_order_spinBox.setMaximum(5)
        self.rms_bdf_max_order_spinBox.setValue(5)

        self.rms_advanced_layout.addWidget(self.rms_bdf_max_order_spinBox, 23, 1, 1, 1)

        self.rms_bdf_max_steps_label = QLabel(self.rms_advanced_frame)
        self.rms_bdf_max_steps_label.setObjectName(u"rms_bdf_max_steps_label")

        self.rms_advanced_layout.addWidget(self.rms_bdf_max_steps_label, 24, 0, 1, 1)

        self.rms_bdf_max_steps_spinBox = QSpinBox(self.rms_advanced_frame)
        self.rms_bdf_max_steps_spinBox.setObjectName(u"rms_bdf_max_steps_spinBox")
        self.rms_bdf_max_steps_spinBox.setMinimumSize(QSize(250, 0))
        self.rms_bdf_max_steps_spinBox.setMaximumSize(QSize(250, 16777215))
        self.rms_bdf_max_steps_spinBox.setMinimum(1)
        self.rms_bdf_max_steps_spinBox.setMaximum(100000000)
        self.rms_bdf_max_steps_spinBox.setValue(100000)

        self.rms_advanced_layout.addWidget(self.rms_bdf_max_steps_spinBox, 24, 1, 1, 1)

        self.rms_bdf_max_failures_label = QLabel(self.rms_advanced_frame)
        self.rms_bdf_max_failures_label.setObjectName(u"rms_bdf_max_failures_label")

        self.rms_advanced_layout.addWidget(self.rms_bdf_max_failures_label, 25, 0, 1, 1)

        self.rms_bdf_max_failures_spinBox = QSpinBox(self.rms_advanced_frame)
        self.rms_bdf_max_failures_spinBox.setObjectName(u"rms_bdf_max_failures_spinBox")
        self.rms_bdf_max_failures_spinBox.setMinimumSize(QSize(250, 0))
        self.rms_bdf_max_failures_spinBox.setMaximumSize(QSize(250, 16777215))
        self.rms_bdf_max_failures_spinBox.setMinimum(1)
        self.rms_bdf_max_failures_spinBox.setMaximum(1000)
        self.rms_bdf_max_failures_spinBox.setValue(10)

        self.rms_advanced_layout.addWidget(self.rms_bdf_max_failures_spinBox, 25, 1, 1, 1)

        self.rms_bdf_suppress_algebraic_checkBox = QCheckBox(self.rms_advanced_frame)
        self.rms_bdf_suppress_algebraic_checkBox.setObjectName(u"rms_bdf_suppress_algebraic_checkBox")
        self.rms_bdf_suppress_algebraic_checkBox.setChecked(False)

        self.rms_advanced_layout.addWidget(self.rms_bdf_suppress_algebraic_checkBox, 26, 0, 1, 2)

        self.rms_bdf_linear_solver_label = QLabel(self.rms_advanced_frame)
        self.rms_bdf_linear_solver_label.setObjectName(u"rms_bdf_linear_solver_label")

        self.rms_advanced_layout.addWidget(self.rms_bdf_linear_solver_label, 27, 0, 1, 1)

        self.rms_bdf_linear_solver_comboBox = QComboBox(self.rms_advanced_frame)
        self.rms_bdf_linear_solver_comboBox.setObjectName(u"rms_bdf_linear_solver_comboBox")
        self.rms_bdf_linear_solver_comboBox.setMinimumSize(QSize(250, 0))
        self.rms_bdf_linear_solver_comboBox.setMaximumSize(QSize(250, 16777215))

        self.rms_advanced_layout.addWidget(self.rms_bdf_linear_solver_comboBox, 27, 1, 1, 1)

        self.rms_fmi_spacer = QSpacerItem(0, 10, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Fixed)

        self.rms_advanced_layout.addItem(self.rms_fmi_spacer, 28, 0, 1, 2)

        self.rms_fmi_title_label = QLabel(self.rms_advanced_frame)
        self.rms_fmi_title_label.setObjectName(u"rms_fmi_title_label")
        self.rms_fmi_title_label.setFont(font1)

        self.rms_advanced_layout.addWidget(self.rms_fmi_title_label, 29, 0, 1, 2)

        self.rms_fmi_line = QFrame(self.rms_advanced_frame)
        self.rms_fmi_line.setObjectName(u"rms_fmi_line")
        self.rms_fmi_line.setFrameShape(QFrame.Shape.HLine)
        self.rms_fmi_line.setFrameShadow(QFrame.Shadow.Sunken)

        self.rms_advanced_layout.addWidget(self.rms_fmi_line, 30, 0, 1, 2)

        self.rms_fmi_state_event_time_tolerance_label = QLabel(self.rms_advanced_frame)
        self.rms_fmi_state_event_time_tolerance_label.setObjectName(u"rms_fmi_state_event_time_tolerance_label")

        self.rms_advanced_layout.addWidget(self.rms_fmi_state_event_time_tolerance_label, 31, 0, 1, 1)

        self.rms_fmi_state_event_time_tolerance_spinBox = QSpinBox(self.rms_advanced_frame)
        self.rms_fmi_state_event_time_tolerance_spinBox.setObjectName(u"rms_fmi_state_event_time_tolerance_spinBox")
        self.rms_fmi_state_event_time_tolerance_spinBox.setMinimumSize(QSize(250, 0))
        self.rms_fmi_state_event_time_tolerance_spinBox.setMaximumSize(QSize(250, 16777215))
        self.rms_fmi_state_event_time_tolerance_spinBox.setMinimum(1)
        self.rms_fmi_state_event_time_tolerance_spinBox.setMaximum(15)
        self.rms_fmi_state_event_time_tolerance_spinBox.setValue(9)

        self.rms_advanced_layout.addWidget(self.rms_fmi_state_event_time_tolerance_spinBox, 31, 1, 1, 1)

        self.rms_fmi_state_event_max_iterations_label = QLabel(self.rms_advanced_frame)
        self.rms_fmi_state_event_max_iterations_label.setObjectName(u"rms_fmi_state_event_max_iterations_label")

        self.rms_advanced_layout.addWidget(self.rms_fmi_state_event_max_iterations_label, 32, 0, 1, 1)

        self.rms_fmi_state_event_max_iterations_spinBox = QSpinBox(self.rms_advanced_frame)
        self.rms_fmi_state_event_max_iterations_spinBox.setObjectName(u"rms_fmi_state_event_max_iterations_spinBox")
        self.rms_fmi_state_event_max_iterations_spinBox.setMinimumSize(QSize(250, 0))
        self.rms_fmi_state_event_max_iterations_spinBox.setMaximumSize(QSize(250, 16777215))
        self.rms_fmi_state_event_max_iterations_spinBox.setMinimum(1)
        self.rms_fmi_state_event_max_iterations_spinBox.setMaximum(10000)
        self.rms_fmi_state_event_max_iterations_spinBox.setValue(32)

        self.rms_advanced_layout.addWidget(self.rms_fmi_state_event_max_iterations_spinBox, 32, 1, 1, 1)

        self.rms_fmi_me_newton_absolute_tolerance_label = QLabel(self.rms_advanced_frame)
        self.rms_fmi_me_newton_absolute_tolerance_label.setObjectName(u"rms_fmi_me_newton_absolute_tolerance_label")

        self.rms_advanced_layout.addWidget(self.rms_fmi_me_newton_absolute_tolerance_label, 33, 0, 1, 1)

        self.rms_fmi_me_newton_absolute_tolerance_spinBox = QSpinBox(self.rms_advanced_frame)
        self.rms_fmi_me_newton_absolute_tolerance_spinBox.setObjectName(u"rms_fmi_me_newton_absolute_tolerance_spinBox")
        self.rms_fmi_me_newton_absolute_tolerance_spinBox.setMinimumSize(QSize(250, 0))
        self.rms_fmi_me_newton_absolute_tolerance_spinBox.setMaximumSize(QSize(250, 16777215))
        self.rms_fmi_me_newton_absolute_tolerance_spinBox.setMinimum(1)
        self.rms_fmi_me_newton_absolute_tolerance_spinBox.setMaximum(15)
        self.rms_fmi_me_newton_absolute_tolerance_spinBox.setValue(8)

        self.rms_advanced_layout.addWidget(self.rms_fmi_me_newton_absolute_tolerance_spinBox, 33, 1, 1, 1)

        self.rms_fmi_me_newton_relative_tolerance_label = QLabel(self.rms_advanced_frame)
        self.rms_fmi_me_newton_relative_tolerance_label.setObjectName(u"rms_fmi_me_newton_relative_tolerance_label")

        self.rms_advanced_layout.addWidget(self.rms_fmi_me_newton_relative_tolerance_label, 34, 0, 1, 1)

        self.rms_fmi_me_newton_relative_tolerance_spinBox = QSpinBox(self.rms_advanced_frame)
        self.rms_fmi_me_newton_relative_tolerance_spinBox.setObjectName(u"rms_fmi_me_newton_relative_tolerance_spinBox")
        self.rms_fmi_me_newton_relative_tolerance_spinBox.setMinimumSize(QSize(250, 0))
        self.rms_fmi_me_newton_relative_tolerance_spinBox.setMaximumSize(QSize(250, 16777215))
        self.rms_fmi_me_newton_relative_tolerance_spinBox.setMinimum(1)
        self.rms_fmi_me_newton_relative_tolerance_spinBox.setMaximum(15)
        self.rms_fmi_me_newton_relative_tolerance_spinBox.setValue(8)

        self.rms_advanced_layout.addWidget(self.rms_fmi_me_newton_relative_tolerance_spinBox, 34, 1, 1, 1)

        self.rms_fmi_me_newton_max_iterations_label = QLabel(self.rms_advanced_frame)
        self.rms_fmi_me_newton_max_iterations_label.setObjectName(u"rms_fmi_me_newton_max_iterations_label")

        self.rms_advanced_layout.addWidget(self.rms_fmi_me_newton_max_iterations_label, 35, 0, 1, 1)

        self.rms_fmi_me_newton_max_iterations_spinBox = QSpinBox(self.rms_advanced_frame)
        self.rms_fmi_me_newton_max_iterations_spinBox.setObjectName(u"rms_fmi_me_newton_max_iterations_spinBox")
        self.rms_fmi_me_newton_max_iterations_spinBox.setMinimumSize(QSize(250, 0))
        self.rms_fmi_me_newton_max_iterations_spinBox.setMaximumSize(QSize(250, 16777215))
        self.rms_fmi_me_newton_max_iterations_spinBox.setMinimum(1)
        self.rms_fmi_me_newton_max_iterations_spinBox.setMaximum(100)
        self.rms_fmi_me_newton_max_iterations_spinBox.setValue(20)

        self.rms_advanced_layout.addWidget(self.rms_fmi_me_newton_max_iterations_spinBox, 35, 1, 1, 1)

        self.rms_fmi_me_max_continuous_states_label = QLabel(self.rms_advanced_frame)
        self.rms_fmi_me_max_continuous_states_label.setObjectName(u"rms_fmi_me_max_continuous_states_label")

        self.rms_advanced_layout.addWidget(self.rms_fmi_me_max_continuous_states_label, 36, 0, 1, 1)

        self.rms_fmi_me_max_continuous_states_spinBox = QSpinBox(self.rms_advanced_frame)
        self.rms_fmi_me_max_continuous_states_spinBox.setObjectName(u"rms_fmi_me_max_continuous_states_spinBox")
        self.rms_fmi_me_max_continuous_states_spinBox.setMinimumSize(QSize(250, 0))
        self.rms_fmi_me_max_continuous_states_spinBox.setMaximumSize(QSize(250, 16777215))
        self.rms_fmi_me_max_continuous_states_spinBox.setMinimum(1)
        self.rms_fmi_me_max_continuous_states_spinBox.setMaximum(128)
        self.rms_fmi_me_max_continuous_states_spinBox.setValue(128)

        self.rms_advanced_layout.addWidget(self.rms_fmi_me_max_continuous_states_spinBox, 36, 1, 1, 1)

        self.rms_fmi_me_max_runtime_evaluations_per_step_label = QLabel(self.rms_advanced_frame)
        self.rms_fmi_me_max_runtime_evaluations_per_step_label.setObjectName(u"rms_fmi_me_max_runtime_evaluations_per_step_label")

        self.rms_advanced_layout.addWidget(self.rms_fmi_me_max_runtime_evaluations_per_step_label, 37, 0, 1, 1)

        self.rms_fmi_me_max_runtime_evaluations_per_step_spinBox = QSpinBox(self.rms_advanced_frame)
        self.rms_fmi_me_max_runtime_evaluations_per_step_spinBox.setObjectName(u"rms_fmi_me_max_runtime_evaluations_per_step_spinBox")
        self.rms_fmi_me_max_runtime_evaluations_per_step_spinBox.setMinimumSize(QSize(250, 0))
        self.rms_fmi_me_max_runtime_evaluations_per_step_spinBox.setMaximumSize(QSize(250, 16777215))
        self.rms_fmi_me_max_runtime_evaluations_per_step_spinBox.setMinimum(1)
        self.rms_fmi_me_max_runtime_evaluations_per_step_spinBox.setMaximum(10000000)
        self.rms_fmi_me_max_runtime_evaluations_per_step_spinBox.setValue(100000)

        self.rms_advanced_layout.addWidget(self.rms_fmi_me_max_runtime_evaluations_per_step_spinBox, 37, 1, 1, 1)


        self.gridLayout_33.addWidget(self.rms_advanced_frame, 2, 3, 2, 1, Qt.AlignmentFlag.AlignTop)

        self.hspacer_RmsSettingsWidget = QSpacerItem(40, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.gridLayout_33.addItem(self.hspacer_RmsSettingsWidget, 0, 4, 1, 1)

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
        self.rms_integration_method_comboBox.setItemText(2, QCoreApplication.translate("RmsSettingsWidget", u"midpoint", None))
        self.rms_integration_method_comboBox.setItemText(3, QCoreApplication.translate("RmsSettingsWidget", u"adaptive bdf1-2", None))
        self.rms_integration_method_comboBox.setItemText(4, QCoreApplication.translate("RmsSettingsWidget", u"adaptive bdf1-5", None))

        self.label_413.setText(QCoreApplication.translate("RmsSettingsWidget", u"Initialization", None))
        self.label_411.setText(QCoreApplication.translate("RmsSettingsWidget", u"Integration", None))
        self.rms_problem_comboBox.setItemText(0, QCoreApplication.translate("RmsSettingsWidget", u"standard", None))
        self.rms_problem_comboBox.setItemText(1, QCoreApplication.translate("RmsSettingsWidget", u"vectorized", None))

#if QT_CONFIG(tooltip)
        self.rms_sim_time_spinBox.setToolTip(QCoreApplication.translate("RmsSettingsWidget", u"<html><head/><body><p>Total simulated time.</p></body></html>", None))
#endif // QT_CONFIG(tooltip)
        self.rms_sim_time_spinBox.setSuffix(QCoreApplication.translate("RmsSettingsWidget", u" s", None))
#if QT_CONFIG(tooltip)
        self.tolerance_rms_spinBox.setToolTip(QCoreApplication.translate("RmsSettingsWidget", u"<html><head/><body><p>Error tolerance of the method</p></body></html>", None))
#endif // QT_CONFIG(tooltip)
        self.tolerance_rms_spinBox.setPrefix(QCoreApplication.translate("RmsSettingsWidget", u"1e-", None))
#if QT_CONFIG(tooltip)
        self.rms_h_spinBox.setToolTip(QCoreApplication.translate("RmsSettingsWidget", u"<html><head/><body><p>Integration time step.</p></body></html>", None))
#endif // QT_CONFIG(tooltip)
        self.rms_h_spinBox.setSuffix(QCoreApplication.translate("RmsSettingsWidget", u" s", None))
        self.rms_initialization_method_comboBox.setItemText(0, QCoreApplication.translate("RmsSettingsWidget", u"explicit", None))
        self.rms_initialization_method_comboBox.setItemText(1, QCoreApplication.translate("RmsSettingsWidget", u"pseudo-transient", None))
        self.rms_initialization_method_comboBox.setItemText(2, QCoreApplication.translate("RmsSettingsWidget", u"consistent newton", None))
        self.rms_initialization_method_comboBox.setItemText(3, QCoreApplication.translate("RmsSettingsWidget", u"auto", None))

        self.label_412.setText(QCoreApplication.translate("RmsSettingsWidget", u"Simulation time", None))
        self.label_409.setText(QCoreApplication.translate("RmsSettingsWidget", u"Tolerance", None))
        self.label_405.setText(QCoreApplication.translate("RmsSettingsWidget", u"Time step", None))
        self.label_439.setText(QCoreApplication.translate("RmsSettingsWidget", u"Problem", None))
        self.rms_advanced_toolButton.setText(QCoreApplication.translate("RmsSettingsWidget", u"Advanced settings", None))
        self.rms_newton_title_label.setText(QCoreApplication.translate("RmsSettingsWidget", u"Newton", None))
        self.rms_max_iter_label.setText(QCoreApplication.translate("RmsSettingsWidget", u"Max. iterations", None))
#if QT_CONFIG(tooltip)
        self.rms_max_iter_spinBox.setToolTip(QCoreApplication.translate("RmsSettingsWidget", u"<html><head/><body><p>Maximum Newton iterations per time step.</p></body></html>", None))
#endif // QT_CONFIG(tooltip)
#if QT_CONFIG(tooltip)
        self.rms_limit_newton_correction_checkBox.setToolTip(QCoreApplication.translate("RmsSettingsWidget", u"<html><head/><body><p>Scale each Newton correction so no entry exceeds 1 p.u.</p></body></html>", None))
#endif // QT_CONFIG(tooltip)
        self.rms_limit_newton_correction_checkBox.setText(QCoreApplication.translate("RmsSettingsWidget", u"Limit Newton correction", None))
        self.rms_sparse_solver_label.setText(QCoreApplication.translate("RmsSettingsWidget", u"Sparse solver", None))
#if QT_CONFIG(tooltip)
        self.rms_sparse_solver_comboBox.setToolTip(QCoreApplication.translate("RmsSettingsWidget", u"<html><head/><body><p>Sparse LU used by the Newton corrections. An unavailable solver falls back to SuperLU.</p></body></html>", None))
#endif // QT_CONFIG(tooltip)
        self.rms_initialization_title_label.setText(QCoreApplication.translate("RmsSettingsWidget", u"Initialization", None))
#if QT_CONFIG(tooltip)
        self.rms_init_fix_pf_bus_voltages_checkBox.setToolTip(QCoreApplication.translate("RmsSettingsWidget", u"<html><head/><body><p>Keep the bus voltages at their power-flow values during consistent initialization.</p></body></html>", None))
#endif // QT_CONFIG(tooltip)
        self.rms_init_fix_pf_bus_voltages_checkBox.setText(QCoreApplication.translate("RmsSettingsWidget", u"Fix power-flow bus voltages", None))
        self.rms_events_title_label.setText(QCoreApplication.translate("RmsSettingsWidget", u"Events", None))
#if QT_CONFIG(tooltip)
        self.rms_locate_logic_events_checkBox.setToolTip(QCoreApplication.translate("RmsSettingsWidget", u"<html><head/><body><p>Place a step boundary where a threshold comparison changes.</p></body></html>", None))
#endif // QT_CONFIG(tooltip)
        self.rms_locate_logic_events_checkBox.setText(QCoreApplication.translate("RmsSettingsWidget", u"Locate logic events", None))
        self.rms_logic_event_time_tolerance_label.setText(QCoreApplication.translate("RmsSettingsWidget", u"Logic event time tolerance", None))
#if QT_CONFIG(tooltip)
        self.rms_logic_event_time_tolerance_spinBox.setToolTip(QCoreApplication.translate("RmsSettingsWidget", u"<html><head/><body><p>Time between a located comparison change and its step boundary.</p></body></html>", None))
#endif // QT_CONFIG(tooltip)
        self.rms_logic_event_time_tolerance_spinBox.setPrefix(QCoreApplication.translate("RmsSettingsWidget", u"1e-", None))
        self.rms_logic_event_time_tolerance_spinBox.setSuffix(QCoreApplication.translate("RmsSettingsWidget", u" s", None))
#if QT_CONFIG(tooltip)
        self.rms_exclude_ac_deenergised_buses_checkBox.setToolTip(QCoreApplication.translate("RmsSettingsWidget", u"<html><head/><body><p>For event-free power-balance startup, omit the injections of de-energised buses.</p></body></html>", None))
#endif // QT_CONFIG(tooltip)
        self.rms_exclude_ac_deenergised_buses_checkBox.setText(QCoreApplication.translate("RmsSettingsWidget", u"Exclude de-energised AC buses", None))
        self.rms_bdf_title_label.setText(QCoreApplication.translate("RmsSettingsWidget", u"Adaptive BDF", None))
        self.rms_bdf_absolute_tolerance_label.setText(QCoreApplication.translate("RmsSettingsWidget", u"Absolute tolerance", None))
#if QT_CONFIG(tooltip)
        self.rms_bdf_absolute_tolerance_spinBox.setToolTip(QCoreApplication.translate("RmsSettingsWidget", u"<html><head/><body><p>Absolute scale of the adaptive BDF step error.</p></body></html>", None))
#endif // QT_CONFIG(tooltip)
        self.rms_bdf_absolute_tolerance_spinBox.setPrefix(QCoreApplication.translate("RmsSettingsWidget", u"1e-", None))
        self.rms_bdf_relative_tolerance_label.setText(QCoreApplication.translate("RmsSettingsWidget", u"Relative tolerance", None))
#if QT_CONFIG(tooltip)
        self.rms_bdf_relative_tolerance_spinBox.setToolTip(QCoreApplication.translate("RmsSettingsWidget", u"<html><head/><body><p>Relative scale of the adaptive BDF step error.</p></body></html>", None))
#endif // QT_CONFIG(tooltip)
        self.rms_bdf_relative_tolerance_spinBox.setPrefix(QCoreApplication.translate("RmsSettingsWidget", u"1e-", None))
        self.rms_bdf_max_step_label.setText(QCoreApplication.translate("RmsSettingsWidget", u"Max. step", None))
#if QT_CONFIG(tooltip)
        self.rms_bdf_max_step_spinBox.setToolTip(QCoreApplication.translate("RmsSettingsWidget", u"<html><head/><body><p>Maximum internal step, also capped by the time step.</p></body></html>", None))
#endif // QT_CONFIG(tooltip)
        self.rms_bdf_max_step_spinBox.setSuffix(QCoreApplication.translate("RmsSettingsWidget", u" s", None))
        self.rms_bdf_initial_step_label.setText(QCoreApplication.translate("RmsSettingsWidget", u"Initial step", None))
#if QT_CONFIG(tooltip)
        self.rms_bdf_initial_step_spinBox.setToolTip(QCoreApplication.translate("RmsSettingsWidget", u"<html><head/><body><p>First internal step. Zero selects automatic startup.</p></body></html>", None))
#endif // QT_CONFIG(tooltip)
        self.rms_bdf_initial_step_spinBox.setSuffix(QCoreApplication.translate("RmsSettingsWidget", u" s", None))
        self.rms_bdf_min_step_label.setText(QCoreApplication.translate("RmsSettingsWidget", u"Min. step", None))
#if QT_CONFIG(tooltip)
        self.rms_bdf_min_step_spinBox.setToolTip(QCoreApplication.translate("RmsSettingsWidget", u"<html><head/><body><p>Smallest permitted internal step.</p></body></html>", None))
#endif // QT_CONFIG(tooltip)
        self.rms_bdf_min_step_spinBox.setSuffix(QCoreApplication.translate("RmsSettingsWidget", u" s", None))
        self.rms_bdf_max_order_label.setText(QCoreApplication.translate("RmsSettingsWidget", u"Max. order", None))
#if QT_CONFIG(tooltip)
        self.rms_bdf_max_order_spinBox.setToolTip(QCoreApplication.translate("RmsSettingsWidget", u"<html><head/><body><p>Highest BDF order.</p></body></html>", None))
#endif // QT_CONFIG(tooltip)
        self.rms_bdf_max_steps_label.setText(QCoreApplication.translate("RmsSettingsWidget", u"Max. steps", None))
#if QT_CONFIG(tooltip)
        self.rms_bdf_max_steps_spinBox.setToolTip(QCoreApplication.translate("RmsSettingsWidget", u"<html><head/><body><p>Total accepted-step work limit.</p></body></html>", None))
#endif // QT_CONFIG(tooltip)
        self.rms_bdf_max_failures_label.setText(QCoreApplication.translate("RmsSettingsWidget", u"Max. consecutive failures", None))
#if QT_CONFIG(tooltip)
        self.rms_bdf_max_failures_spinBox.setToolTip(QCoreApplication.translate("RmsSettingsWidget", u"<html><head/><body><p>Consecutive failures of each kind before stopping.</p></body></html>", None))
#endif // QT_CONFIG(tooltip)
#if QT_CONFIG(tooltip)
        self.rms_bdf_suppress_algebraic_checkBox.setToolTip(QCoreApplication.translate("RmsSettingsWidget", u"<html><head/><body><p>Exclude the algebraic variables from the step error norm.</p></body></html>", None))
#endif // QT_CONFIG(tooltip)
        self.rms_bdf_suppress_algebraic_checkBox.setText(QCoreApplication.translate("RmsSettingsWidget", u"Exclude algebraic variables from the error", None))
        self.rms_bdf_linear_solver_label.setText(QCoreApplication.translate("RmsSettingsWidget", u"Linear solver", None))
#if QT_CONFIG(tooltip)
        self.rms_bdf_linear_solver_comboBox.setToolTip(QCoreApplication.translate("RmsSettingsWidget", u"<html><head/><body><p>Linear solver of the adaptive BDF Newton iterations.</p></body></html>", None))
#endif // QT_CONFIG(tooltip)
        self.rms_fmi_title_label.setText(QCoreApplication.translate("RmsSettingsWidget", u"FMI", None))
        self.rms_fmi_state_event_time_tolerance_label.setText(QCoreApplication.translate("RmsSettingsWidget", u"Event time tolerance", None))
#if QT_CONFIG(tooltip)
        self.rms_fmi_state_event_time_tolerance_spinBox.setToolTip(QCoreApplication.translate("RmsSettingsWidget", u"<html><head/><body><p>FMI model-exchange state-event time tolerance.</p></body></html>", None))
#endif // QT_CONFIG(tooltip)
        self.rms_fmi_state_event_time_tolerance_spinBox.setPrefix(QCoreApplication.translate("RmsSettingsWidget", u"1e-", None))
        self.rms_fmi_state_event_time_tolerance_spinBox.setSuffix(QCoreApplication.translate("RmsSettingsWidget", u" s", None))
        self.rms_fmi_state_event_max_iterations_label.setText(QCoreApplication.translate("RmsSettingsWidget", u"Max. event iterations", None))
#if QT_CONFIG(tooltip)
        self.rms_fmi_state_event_max_iterations_spinBox.setToolTip(QCoreApplication.translate("RmsSettingsWidget", u"<html><head/><body><p>Maximum FMI state-event bisections.</p></body></html>", None))
#endif // QT_CONFIG(tooltip)
        self.rms_fmi_me_newton_absolute_tolerance_label.setText(QCoreApplication.translate("RmsSettingsWidget", u"Newton absolute tolerance", None))
#if QT_CONFIG(tooltip)
        self.rms_fmi_me_newton_absolute_tolerance_spinBox.setToolTip(QCoreApplication.translate("RmsSettingsWidget", u"<html><head/><body><p>Absolute scale of the FMI model-exchange Newton residual.</p></body></html>", None))
#endif // QT_CONFIG(tooltip)
        self.rms_fmi_me_newton_absolute_tolerance_spinBox.setPrefix(QCoreApplication.translate("RmsSettingsWidget", u"1e-", None))
        self.rms_fmi_me_newton_relative_tolerance_label.setText(QCoreApplication.translate("RmsSettingsWidget", u"Newton relative tolerance", None))
#if QT_CONFIG(tooltip)
        self.rms_fmi_me_newton_relative_tolerance_spinBox.setToolTip(QCoreApplication.translate("RmsSettingsWidget", u"<html><head/><body><p>Relative scale of the FMI model-exchange Newton residual.</p></body></html>", None))
#endif // QT_CONFIG(tooltip)
        self.rms_fmi_me_newton_relative_tolerance_spinBox.setPrefix(QCoreApplication.translate("RmsSettingsWidget", u"1e-", None))
        self.rms_fmi_me_newton_max_iterations_label.setText(QCoreApplication.translate("RmsSettingsWidget", u"Newton max. iterations", None))
#if QT_CONFIG(tooltip)
        self.rms_fmi_me_newton_max_iterations_spinBox.setToolTip(QCoreApplication.translate("RmsSettingsWidget", u"<html><head/><body><p>Maximum FMI model-exchange Newton updates per step.</p></body></html>", None))
#endif // QT_CONFIG(tooltip)
        self.rms_fmi_me_max_continuous_states_label.setText(QCoreApplication.translate("RmsSettingsWidget", u"Max. continuous states", None))
#if QT_CONFIG(tooltip)
        self.rms_fmi_me_max_continuous_states_spinBox.setToolTip(QCoreApplication.translate("RmsSettingsWidget", u"<html><head/><body><p>Maximum FMI model-exchange state dimension.</p></body></html>", None))
#endif // QT_CONFIG(tooltip)
        self.rms_fmi_me_max_runtime_evaluations_per_step_label.setText(QCoreApplication.translate("RmsSettingsWidget", u"Max. evaluations per step", None))
#if QT_CONFIG(tooltip)
        self.rms_fmi_me_max_runtime_evaluations_per_step_spinBox.setToolTip(QCoreApplication.translate("RmsSettingsWidget", u"<html><head/><body><p>Runtime call limit for one FMI model-exchange step.</p></body></html>", None))
#endif // QT_CONFIG(tooltip)
        pass
    # retranslateUi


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
from PySide6.QtWidgets import (QApplication, QCheckBox, QComboBox, QDoubleSpinBox,
    QFrame, QGridLayout, QHBoxLayout, QLabel,
    QSizePolicy, QSpacerItem, QSpinBox, QToolButton,
    QWidget)
from VeraGrid.Gui.Icons.icons_rc import *

class Ui_EmtSettingsWidget(object):
    def setupUi(self, EmtSettingsWidget):
        if not EmtSettingsWidget.objectName():
            EmtSettingsWidget.setObjectName(u"EmtSettingsWidget")
        EmtSettingsWidget.setStyleSheet(u"QComboBox, QAbstractSpinBox { min-height: 1.5em; max-height: 1.5em; padding-top: 3px; padding-bottom: 3px; }")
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
        self.emt_sim_time_spinBox.setMinimumSize(QSize(250, 0))
        self.emt_sim_time_spinBox.setMaximumSize(QSize(250, 16777215))
        self.emt_sim_time_spinBox.setDecimals(4)
        self.emt_sim_time_spinBox.setMinimum(0.000000000000000)
        self.emt_sim_time_spinBox.setMaximum(1000.000000000000000)
        self.emt_sim_time_spinBox.setSingleStep(0.010000000000000)
        self.emt_sim_time_spinBox.setValue(0.020000000000000)

        self.gridLayout_5.addWidget(self.emt_sim_time_spinBox, 4, 3, 1, 1)

        self.tolerance_emt_spinBox = QSpinBox(self.frame_116)
        self.tolerance_emt_spinBox.setObjectName(u"tolerance_emt_spinBox")
        self.tolerance_emt_spinBox.setMinimumSize(QSize(250, 0))
        self.tolerance_emt_spinBox.setMaximumSize(QSize(250, 16777215))
        self.tolerance_emt_spinBox.setMinimum(1)
        self.tolerance_emt_spinBox.setMaximum(15)
        self.tolerance_emt_spinBox.setValue(6)

        self.gridLayout_5.addWidget(self.tolerance_emt_spinBox, 3, 3, 1, 1)

        self.label_440 = QLabel(self.frame_116)
        self.label_440.setObjectName(u"label_440")

        self.gridLayout_5.addWidget(self.label_440, 2, 0, 1, 2)

        self.label_434 = QLabel(self.frame_116)
        self.label_434.setObjectName(u"label_434")

        self.gridLayout_5.addWidget(self.label_434, 3, 0, 1, 2)

        self.emt_integration_method_comboBox = QComboBox(self.frame_116)
        self.emt_integration_method_comboBox.addItem("")
        self.emt_integration_method_comboBox.addItem("")
        self.emt_integration_method_comboBox.addItem("")
        self.emt_integration_method_comboBox.setObjectName(u"emt_integration_method_comboBox")
        self.emt_integration_method_comboBox.setMinimumSize(QSize(250, 0))
        self.emt_integration_method_comboBox.setMaximumSize(QSize(250, 16777215))
        self.emt_integration_method_comboBox.setEditable(False)

        self.gridLayout_5.addWidget(self.emt_integration_method_comboBox, 0, 3, 1, 1)

        self.emt_initialization_method_comboBox = QComboBox(self.frame_116)
        self.emt_initialization_method_comboBox.addItem("")
        self.emt_initialization_method_comboBox.addItem("")
        self.emt_initialization_method_comboBox.addItem("")
        self.emt_initialization_method_comboBox.addItem("")
        self.emt_initialization_method_comboBox.setObjectName(u"emt_initialization_method_comboBox")
        self.emt_initialization_method_comboBox.setMinimumSize(QSize(250, 0))
        self.emt_initialization_method_comboBox.setMaximumSize(QSize(250, 16777215))

        self.gridLayout_5.addWidget(self.emt_initialization_method_comboBox, 1, 3, 1, 1)

        self.label_432 = QLabel(self.frame_116)
        self.label_432.setObjectName(u"label_432")

        self.gridLayout_5.addWidget(self.label_432, 0, 0, 1, 2)

        self.label_435 = QLabel(self.frame_116)
        self.label_435.setObjectName(u"label_435")

        self.gridLayout_5.addWidget(self.label_435, 4, 0, 1, 3)

        self.label_436 = QLabel(self.frame_116)
        self.label_436.setObjectName(u"label_436")

        self.gridLayout_5.addWidget(self.label_436, 5, 0, 1, 2)

        self.emt_problem_comboBox = QComboBox(self.frame_116)
        self.emt_problem_comboBox.addItem("")
        self.emt_problem_comboBox.setObjectName(u"emt_problem_comboBox")
        self.emt_problem_comboBox.setMinimumSize(QSize(250, 0))
        self.emt_problem_comboBox.setMaximumSize(QSize(250, 16777215))

        self.gridLayout_5.addWidget(self.emt_problem_comboBox, 2, 3, 1, 1)

        self.emt_h_spinBox = QDoubleSpinBox(self.frame_116)
        self.emt_h_spinBox.setObjectName(u"emt_h_spinBox")
        self.emt_h_spinBox.setMinimumSize(QSize(250, 0))
        self.emt_h_spinBox.setMaximumSize(QSize(250, 16777215))
        self.emt_h_spinBox.setDecimals(8)
        self.emt_h_spinBox.setMinimum(0.000000000000000)
        self.emt_h_spinBox.setMaximum(1000.000000000000000)
        self.emt_h_spinBox.setSingleStep(0.001000000000000)
        self.emt_h_spinBox.setValue(0.000005000000000)

        self.gridLayout_5.addWidget(self.emt_h_spinBox, 5, 3, 1, 1)

        self.label_433 = QLabel(self.frame_116)
        self.label_433.setObjectName(u"label_433")

        self.gridLayout_5.addWidget(self.label_433, 1, 0, 1, 2)


        self.gridLayout_41.addWidget(self.frame_116, 2, 0, 2, 3, Qt.AlignmentFlag.AlignTop)

        self.emt_advanced_toolButton = QToolButton(EmtSettingsWidget)
        self.emt_advanced_toolButton.setObjectName(u"emt_advanced_toolButton")
        self.emt_advanced_toolButton.setCheckable(True)
        self.emt_advanced_toolButton.setChecked(False)
        self.emt_advanced_toolButton.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        self.emt_advanced_toolButton.setAutoRaise(True)
        self.emt_advanced_toolButton.setArrowType(Qt.ArrowType.RightArrow)

        self.gridLayout_41.addWidget(self.emt_advanced_toolButton, 0, 3, 1, 1, Qt.AlignmentFlag.AlignLeft|Qt.AlignmentFlag.AlignBottom)

        self.emt_advanced_frame = QFrame(EmtSettingsWidget)
        self.emt_advanced_frame.setObjectName(u"emt_advanced_frame")
        self.emt_advanced_frame.setFrameShape(QFrame.Shape.NoFrame)
        self.emt_advanced_layout = QGridLayout(self.emt_advanced_frame)
        self.emt_advanced_layout.setObjectName(u"emt_advanced_layout")
        self.emt_advanced_layout.setContentsMargins(12, 0, 0, 0)
        self.emt_solver_title_label = QLabel(self.emt_advanced_frame)
        self.emt_solver_title_label.setObjectName(u"emt_solver_title_label")
        font1 = QFont()
        font1.setBold(True)
        self.emt_solver_title_label.setFont(font1)

        self.emt_advanced_layout.addWidget(self.emt_solver_title_label, 0, 0, 1, 2)

        self.emt_solver_line = QFrame(self.emt_advanced_frame)
        self.emt_solver_line.setObjectName(u"emt_solver_line")
        self.emt_solver_line.setFrameShape(QFrame.Shape.HLine)
        self.emt_solver_line.setFrameShadow(QFrame.Shadow.Sunken)

        self.emt_advanced_layout.addWidget(self.emt_solver_line, 1, 0, 1, 2)

        self.emt_solver_type_label = QLabel(self.emt_advanced_frame)
        self.emt_solver_type_label.setObjectName(u"emt_solver_type_label")

        self.emt_advanced_layout.addWidget(self.emt_solver_type_label, 2, 0, 1, 1)

        self.emt_solver_type_comboBox = QComboBox(self.emt_advanced_frame)
        self.emt_solver_type_comboBox.addItem("")
        self.emt_solver_type_comboBox.addItem("")
        self.emt_solver_type_comboBox.addItem("")
        self.emt_solver_type_comboBox.addItem("")
        self.emt_solver_type_comboBox.setObjectName(u"emt_solver_type_comboBox")
        self.emt_solver_type_comboBox.setMinimumSize(QSize(250, 0))
        self.emt_solver_type_comboBox.setMaximumSize(QSize(250, 16777215))

        self.emt_advanced_layout.addWidget(self.emt_solver_type_comboBox, 2, 1, 1, 1)

        self.emt_sparse_solver_label = QLabel(self.emt_advanced_frame)
        self.emt_sparse_solver_label.setObjectName(u"emt_sparse_solver_label")

        self.emt_advanced_layout.addWidget(self.emt_sparse_solver_label, 3, 0, 1, 1)

        self.emt_sparse_solver_comboBox = QComboBox(self.emt_advanced_frame)
        self.emt_sparse_solver_comboBox.setObjectName(u"emt_sparse_solver_comboBox")
        self.emt_sparse_solver_comboBox.setMinimumSize(QSize(250, 0))
        self.emt_sparse_solver_comboBox.setMaximumSize(QSize(250, 16777215))

        self.emt_advanced_layout.addWidget(self.emt_sparse_solver_comboBox, 3, 1, 1, 1)

        self.emt_compiled_warmup_policy_label = QLabel(self.emt_advanced_frame)
        self.emt_compiled_warmup_policy_label.setObjectName(u"emt_compiled_warmup_policy_label")

        self.emt_advanced_layout.addWidget(self.emt_compiled_warmup_policy_label, 4, 0, 1, 1)

        self.emt_compiled_warmup_policy_comboBox = QComboBox(self.emt_advanced_frame)
        self.emt_compiled_warmup_policy_comboBox.setObjectName(u"emt_compiled_warmup_policy_comboBox")
        self.emt_compiled_warmup_policy_comboBox.setMinimumSize(QSize(250, 0))
        self.emt_compiled_warmup_policy_comboBox.setMaximumSize(QSize(250, 16777215))

        self.emt_advanced_layout.addWidget(self.emt_compiled_warmup_policy_comboBox, 4, 1, 1, 1)

        self.emt_initialization_spacer = QSpacerItem(0, 10, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Fixed)

        self.emt_advanced_layout.addItem(self.emt_initialization_spacer, 5, 0, 1, 2)

        self.emt_initialization_title_label = QLabel(self.emt_advanced_frame)
        self.emt_initialization_title_label.setObjectName(u"emt_initialization_title_label")
        self.emt_initialization_title_label.setFont(font1)

        self.emt_advanced_layout.addWidget(self.emt_initialization_title_label, 6, 0, 1, 2)

        self.emt_initialization_line = QFrame(self.emt_advanced_frame)
        self.emt_initialization_line.setObjectName(u"emt_initialization_line")
        self.emt_initialization_line.setFrameShape(QFrame.Shape.HLine)
        self.emt_initialization_line.setFrameShadow(QFrame.Shadow.Sunken)

        self.emt_advanced_layout.addWidget(self.emt_initialization_line, 7, 0, 1, 2)

        self.emt_init_newton_tol_label = QLabel(self.emt_advanced_frame)
        self.emt_init_newton_tol_label.setObjectName(u"emt_init_newton_tol_label")

        self.emt_advanced_layout.addWidget(self.emt_init_newton_tol_label, 8, 0, 1, 1)

        self.emt_init_newton_tol_spinBox = QSpinBox(self.emt_advanced_frame)
        self.emt_init_newton_tol_spinBox.setObjectName(u"emt_init_newton_tol_spinBox")
        self.emt_init_newton_tol_spinBox.setMinimumSize(QSize(250, 0))
        self.emt_init_newton_tol_spinBox.setMaximumSize(QSize(250, 16777215))
        self.emt_init_newton_tol_spinBox.setMinimum(1)
        self.emt_init_newton_tol_spinBox.setMaximum(15)
        self.emt_init_newton_tol_spinBox.setValue(8)

        self.emt_advanced_layout.addWidget(self.emt_init_newton_tol_spinBox, 8, 1, 1, 1)

        self.emt_init_newton_max_iter_label = QLabel(self.emt_advanced_frame)
        self.emt_init_newton_max_iter_label.setObjectName(u"emt_init_newton_max_iter_label")

        self.emt_advanced_layout.addWidget(self.emt_init_newton_max_iter_label, 9, 0, 1, 1)

        self.emt_init_newton_max_iter_spinBox = QSpinBox(self.emt_advanced_frame)
        self.emt_init_newton_max_iter_spinBox.setObjectName(u"emt_init_newton_max_iter_spinBox")
        self.emt_init_newton_max_iter_spinBox.setMinimumSize(QSize(250, 0))
        self.emt_init_newton_max_iter_spinBox.setMaximumSize(QSize(250, 16777215))
        self.emt_init_newton_max_iter_spinBox.setMinimum(1)
        self.emt_init_newton_max_iter_spinBox.setMaximum(1000)
        self.emt_init_newton_max_iter_spinBox.setValue(20)

        self.emt_advanced_layout.addWidget(self.emt_init_newton_max_iter_spinBox, 9, 1, 1, 1)

        self.emt_init_newton_backtracking_checkBox = QCheckBox(self.emt_advanced_frame)
        self.emt_init_newton_backtracking_checkBox.setObjectName(u"emt_init_newton_backtracking_checkBox")
        self.emt_init_newton_backtracking_checkBox.setChecked(True)

        self.emt_advanced_layout.addWidget(self.emt_init_newton_backtracking_checkBox, 10, 0, 1, 2)

        self.emt_init_ptc_dtau0_label = QLabel(self.emt_advanced_frame)
        self.emt_init_ptc_dtau0_label.setObjectName(u"emt_init_ptc_dtau0_label")

        self.emt_advanced_layout.addWidget(self.emt_init_ptc_dtau0_label, 11, 0, 1, 1)

        self.emt_init_ptc_dtau0_spinBox = QDoubleSpinBox(self.emt_advanced_frame)
        self.emt_init_ptc_dtau0_spinBox.setObjectName(u"emt_init_ptc_dtau0_spinBox")
        self.emt_init_ptc_dtau0_spinBox.setMinimumSize(QSize(250, 0))
        self.emt_init_ptc_dtau0_spinBox.setMaximumSize(QSize(250, 16777215))
        self.emt_init_ptc_dtau0_spinBox.setDecimals(6)
        self.emt_init_ptc_dtau0_spinBox.setMinimum(0.000001000000000)
        self.emt_init_ptc_dtau0_spinBox.setMaximum(1000000.000000000000000)
        self.emt_init_ptc_dtau0_spinBox.setSingleStep(0.100000000000000)
        self.emt_init_ptc_dtau0_spinBox.setValue(1.000000000000000)

        self.emt_advanced_layout.addWidget(self.emt_init_ptc_dtau0_spinBox, 11, 1, 1, 1)

        self.emt_init_ptc_dtau_min_label = QLabel(self.emt_advanced_frame)
        self.emt_init_ptc_dtau_min_label.setObjectName(u"emt_init_ptc_dtau_min_label")

        self.emt_advanced_layout.addWidget(self.emt_init_ptc_dtau_min_label, 12, 0, 1, 1)

        self.emt_init_ptc_dtau_min_spinBox = QSpinBox(self.emt_advanced_frame)
        self.emt_init_ptc_dtau_min_spinBox.setObjectName(u"emt_init_ptc_dtau_min_spinBox")
        self.emt_init_ptc_dtau_min_spinBox.setMinimumSize(QSize(250, 0))
        self.emt_init_ptc_dtau_min_spinBox.setMaximumSize(QSize(250, 16777215))
        self.emt_init_ptc_dtau_min_spinBox.setMinimum(1)
        self.emt_init_ptc_dtau_min_spinBox.setMaximum(15)
        self.emt_init_ptc_dtau_min_spinBox.setValue(6)

        self.emt_advanced_layout.addWidget(self.emt_init_ptc_dtau_min_spinBox, 12, 1, 1, 1)

        self.emt_init_ptc_dtau_max_label = QLabel(self.emt_advanced_frame)
        self.emt_init_ptc_dtau_max_label.setObjectName(u"emt_init_ptc_dtau_max_label")

        self.emt_advanced_layout.addWidget(self.emt_init_ptc_dtau_max_label, 13, 0, 1, 1)

        self.emt_init_ptc_dtau_max_spinBox = QDoubleSpinBox(self.emt_advanced_frame)
        self.emt_init_ptc_dtau_max_spinBox.setObjectName(u"emt_init_ptc_dtau_max_spinBox")
        self.emt_init_ptc_dtau_max_spinBox.setMinimumSize(QSize(250, 0))
        self.emt_init_ptc_dtau_max_spinBox.setMaximumSize(QSize(250, 16777215))
        self.emt_init_ptc_dtau_max_spinBox.setDecimals(6)
        self.emt_init_ptc_dtau_max_spinBox.setMinimum(0.000001000000000)
        self.emt_init_ptc_dtau_max_spinBox.setMaximum(1000000.000000000000000)
        self.emt_init_ptc_dtau_max_spinBox.setSingleStep(1.000000000000000)
        self.emt_init_ptc_dtau_max_spinBox.setValue(10.000000000000000)

        self.emt_advanced_layout.addWidget(self.emt_init_ptc_dtau_max_spinBox, 13, 1, 1, 1)

        self.emt_init_ptc_max_iter_label = QLabel(self.emt_advanced_frame)
        self.emt_init_ptc_max_iter_label.setObjectName(u"emt_init_ptc_max_iter_label")

        self.emt_advanced_layout.addWidget(self.emt_init_ptc_max_iter_label, 14, 0, 1, 1)

        self.emt_init_ptc_max_iter_spinBox = QSpinBox(self.emt_advanced_frame)
        self.emt_init_ptc_max_iter_spinBox.setObjectName(u"emt_init_ptc_max_iter_spinBox")
        self.emt_init_ptc_max_iter_spinBox.setMinimumSize(QSize(250, 0))
        self.emt_init_ptc_max_iter_spinBox.setMaximumSize(QSize(250, 16777215))
        self.emt_init_ptc_max_iter_spinBox.setMinimum(1)
        self.emt_init_ptc_max_iter_spinBox.setMaximum(100000)
        self.emt_init_ptc_max_iter_spinBox.setValue(60)

        self.emt_advanced_layout.addWidget(self.emt_init_ptc_max_iter_spinBox, 14, 1, 1, 1)

        self.emt_init_ptc_backward_euler_residual_checkBox = QCheckBox(self.emt_advanced_frame)
        self.emt_init_ptc_backward_euler_residual_checkBox.setObjectName(u"emt_init_ptc_backward_euler_residual_checkBox")
        self.emt_init_ptc_backward_euler_residual_checkBox.setChecked(False)

        self.emt_advanced_layout.addWidget(self.emt_init_ptc_backward_euler_residual_checkBox, 15, 0, 1, 2)

        self.emt_init_allow_state_equilibrium_checkBox = QCheckBox(self.emt_advanced_frame)
        self.emt_init_allow_state_equilibrium_checkBox.setObjectName(u"emt_init_allow_state_equilibrium_checkBox")
        self.emt_init_allow_state_equilibrium_checkBox.setChecked(True)

        self.emt_advanced_layout.addWidget(self.emt_init_allow_state_equilibrium_checkBox, 16, 0, 1, 2)

        self.emt_init_fix_pf_bus_voltages_checkBox = QCheckBox(self.emt_advanced_frame)
        self.emt_init_fix_pf_bus_voltages_checkBox.setObjectName(u"emt_init_fix_pf_bus_voltages_checkBox")
        self.emt_init_fix_pf_bus_voltages_checkBox.setChecked(False)

        self.emt_advanced_layout.addWidget(self.emt_init_fix_pf_bus_voltages_checkBox, 17, 0, 1, 2)

        self.emt_init_fix_seeded_states_checkBox = QCheckBox(self.emt_advanced_frame)
        self.emt_init_fix_seeded_states_checkBox.setObjectName(u"emt_init_fix_seeded_states_checkBox")
        self.emt_init_fix_seeded_states_checkBox.setChecked(True)

        self.emt_advanced_layout.addWidget(self.emt_init_fix_seeded_states_checkBox, 18, 0, 1, 2)

        self.emt_newton_spacer = QSpacerItem(0, 10, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Fixed)

        self.emt_advanced_layout.addItem(self.emt_newton_spacer, 19, 0, 1, 2)

        self.emt_newton_title_label = QLabel(self.emt_advanced_frame)
        self.emt_newton_title_label.setObjectName(u"emt_newton_title_label")
        self.emt_newton_title_label.setFont(font1)

        self.emt_advanced_layout.addWidget(self.emt_newton_title_label, 20, 0, 1, 2)

        self.emt_newton_line = QFrame(self.emt_advanced_frame)
        self.emt_newton_line.setObjectName(u"emt_newton_line")
        self.emt_newton_line.setFrameShape(QFrame.Shape.HLine)
        self.emt_newton_line.setFrameShadow(QFrame.Shadow.Sunken)

        self.emt_advanced_layout.addWidget(self.emt_newton_line, 21, 0, 1, 2)

        self.emt_newton_enable_backtracking_checkBox = QCheckBox(self.emt_advanced_frame)
        self.emt_newton_enable_backtracking_checkBox.setObjectName(u"emt_newton_enable_backtracking_checkBox")
        self.emt_newton_enable_backtracking_checkBox.setChecked(False)

        self.emt_advanced_layout.addWidget(self.emt_newton_enable_backtracking_checkBox, 22, 0, 1, 2)

        self.emt_newton_backtracking_beta_label = QLabel(self.emt_advanced_frame)
        self.emt_newton_backtracking_beta_label.setObjectName(u"emt_newton_backtracking_beta_label")

        self.emt_advanced_layout.addWidget(self.emt_newton_backtracking_beta_label, 23, 0, 1, 1)

        self.emt_newton_backtracking_beta_spinBox = QDoubleSpinBox(self.emt_advanced_frame)
        self.emt_newton_backtracking_beta_spinBox.setObjectName(u"emt_newton_backtracking_beta_spinBox")
        self.emt_newton_backtracking_beta_spinBox.setMinimumSize(QSize(250, 0))
        self.emt_newton_backtracking_beta_spinBox.setMaximumSize(QSize(250, 16777215))
        self.emt_newton_backtracking_beta_spinBox.setDecimals(2)
        self.emt_newton_backtracking_beta_spinBox.setMinimum(0.010000000000000)
        self.emt_newton_backtracking_beta_spinBox.setMaximum(0.990000000000000)
        self.emt_newton_backtracking_beta_spinBox.setSingleStep(0.050000000000000)
        self.emt_newton_backtracking_beta_spinBox.setValue(0.500000000000000)

        self.emt_advanced_layout.addWidget(self.emt_newton_backtracking_beta_spinBox, 23, 1, 1, 1)

        self.emt_newton_backtracking_min_alpha_label = QLabel(self.emt_advanced_frame)
        self.emt_newton_backtracking_min_alpha_label.setObjectName(u"emt_newton_backtracking_min_alpha_label")

        self.emt_advanced_layout.addWidget(self.emt_newton_backtracking_min_alpha_label, 24, 0, 1, 1)

        self.emt_newton_backtracking_min_alpha_spinBox = QSpinBox(self.emt_advanced_frame)
        self.emt_newton_backtracking_min_alpha_spinBox.setObjectName(u"emt_newton_backtracking_min_alpha_spinBox")
        self.emt_newton_backtracking_min_alpha_spinBox.setMinimumSize(QSize(250, 0))
        self.emt_newton_backtracking_min_alpha_spinBox.setMaximumSize(QSize(250, 16777215))
        self.emt_newton_backtracking_min_alpha_spinBox.setMinimum(1)
        self.emt_newton_backtracking_min_alpha_spinBox.setMaximum(15)
        self.emt_newton_backtracking_min_alpha_spinBox.setValue(4)

        self.emt_advanced_layout.addWidget(self.emt_newton_backtracking_min_alpha_spinBox, 24, 1, 1, 1)

        self.emt_newton_backtracking_max_iter_label = QLabel(self.emt_advanced_frame)
        self.emt_newton_backtracking_max_iter_label.setObjectName(u"emt_newton_backtracking_max_iter_label")

        self.emt_advanced_layout.addWidget(self.emt_newton_backtracking_max_iter_label, 25, 0, 1, 1)

        self.emt_newton_backtracking_max_iter_spinBox = QSpinBox(self.emt_advanced_frame)
        self.emt_newton_backtracking_max_iter_spinBox.setObjectName(u"emt_newton_backtracking_max_iter_spinBox")
        self.emt_newton_backtracking_max_iter_spinBox.setMinimumSize(QSize(250, 0))
        self.emt_newton_backtracking_max_iter_spinBox.setMaximumSize(QSize(250, 16777215))
        self.emt_newton_backtracking_max_iter_spinBox.setMinimum(1)
        self.emt_newton_backtracking_max_iter_spinBox.setMaximum(100)
        self.emt_newton_backtracking_max_iter_spinBox.setValue(6)

        self.emt_advanced_layout.addWidget(self.emt_newton_backtracking_max_iter_spinBox, 25, 1, 1, 1)

        self.emt_newton_enable_fallback_checkBox = QCheckBox(self.emt_advanced_frame)
        self.emt_newton_enable_fallback_checkBox.setObjectName(u"emt_newton_enable_fallback_checkBox")
        self.emt_newton_enable_fallback_checkBox.setChecked(False)

        self.emt_advanced_layout.addWidget(self.emt_newton_enable_fallback_checkBox, 26, 0, 1, 2)

        self.emt_fmi_spacer = QSpacerItem(0, 10, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Fixed)

        self.emt_advanced_layout.addItem(self.emt_fmi_spacer, 27, 0, 1, 2)

        self.emt_fmi_title_label = QLabel(self.emt_advanced_frame)
        self.emt_fmi_title_label.setObjectName(u"emt_fmi_title_label")
        self.emt_fmi_title_label.setFont(font1)

        self.emt_advanced_layout.addWidget(self.emt_fmi_title_label, 28, 0, 1, 2)

        self.emt_fmi_line = QFrame(self.emt_advanced_frame)
        self.emt_fmi_line.setObjectName(u"emt_fmi_line")
        self.emt_fmi_line.setFrameShape(QFrame.Shape.HLine)
        self.emt_fmi_line.setFrameShadow(QFrame.Shadow.Sunken)

        self.emt_advanced_layout.addWidget(self.emt_fmi_line, 29, 0, 1, 2)

        self.emt_fmi_state_event_time_tolerance_label = QLabel(self.emt_advanced_frame)
        self.emt_fmi_state_event_time_tolerance_label.setObjectName(u"emt_fmi_state_event_time_tolerance_label")

        self.emt_advanced_layout.addWidget(self.emt_fmi_state_event_time_tolerance_label, 30, 0, 1, 1)

        self.emt_fmi_state_event_time_tolerance_spinBox = QSpinBox(self.emt_advanced_frame)
        self.emt_fmi_state_event_time_tolerance_spinBox.setObjectName(u"emt_fmi_state_event_time_tolerance_spinBox")
        self.emt_fmi_state_event_time_tolerance_spinBox.setMinimumSize(QSize(250, 0))
        self.emt_fmi_state_event_time_tolerance_spinBox.setMaximumSize(QSize(250, 16777215))
        self.emt_fmi_state_event_time_tolerance_spinBox.setMinimum(1)
        self.emt_fmi_state_event_time_tolerance_spinBox.setMaximum(15)
        self.emt_fmi_state_event_time_tolerance_spinBox.setValue(9)

        self.emt_advanced_layout.addWidget(self.emt_fmi_state_event_time_tolerance_spinBox, 30, 1, 1, 1)

        self.emt_fmi_state_event_max_iterations_label = QLabel(self.emt_advanced_frame)
        self.emt_fmi_state_event_max_iterations_label.setObjectName(u"emt_fmi_state_event_max_iterations_label")

        self.emt_advanced_layout.addWidget(self.emt_fmi_state_event_max_iterations_label, 31, 0, 1, 1)

        self.emt_fmi_state_event_max_iterations_spinBox = QSpinBox(self.emt_advanced_frame)
        self.emt_fmi_state_event_max_iterations_spinBox.setObjectName(u"emt_fmi_state_event_max_iterations_spinBox")
        self.emt_fmi_state_event_max_iterations_spinBox.setMinimumSize(QSize(250, 0))
        self.emt_fmi_state_event_max_iterations_spinBox.setMaximumSize(QSize(250, 16777215))
        self.emt_fmi_state_event_max_iterations_spinBox.setMinimum(1)
        self.emt_fmi_state_event_max_iterations_spinBox.setMaximum(10000)
        self.emt_fmi_state_event_max_iterations_spinBox.setValue(32)

        self.emt_advanced_layout.addWidget(self.emt_fmi_state_event_max_iterations_spinBox, 31, 1, 1, 1)

        self.emt_fmi_me_newton_absolute_tolerance_label = QLabel(self.emt_advanced_frame)
        self.emt_fmi_me_newton_absolute_tolerance_label.setObjectName(u"emt_fmi_me_newton_absolute_tolerance_label")

        self.emt_advanced_layout.addWidget(self.emt_fmi_me_newton_absolute_tolerance_label, 32, 0, 1, 1)

        self.emt_fmi_me_newton_absolute_tolerance_spinBox = QSpinBox(self.emt_advanced_frame)
        self.emt_fmi_me_newton_absolute_tolerance_spinBox.setObjectName(u"emt_fmi_me_newton_absolute_tolerance_spinBox")
        self.emt_fmi_me_newton_absolute_tolerance_spinBox.setMinimumSize(QSize(250, 0))
        self.emt_fmi_me_newton_absolute_tolerance_spinBox.setMaximumSize(QSize(250, 16777215))
        self.emt_fmi_me_newton_absolute_tolerance_spinBox.setMinimum(1)
        self.emt_fmi_me_newton_absolute_tolerance_spinBox.setMaximum(15)
        self.emt_fmi_me_newton_absolute_tolerance_spinBox.setValue(8)

        self.emt_advanced_layout.addWidget(self.emt_fmi_me_newton_absolute_tolerance_spinBox, 32, 1, 1, 1)

        self.emt_fmi_me_newton_relative_tolerance_label = QLabel(self.emt_advanced_frame)
        self.emt_fmi_me_newton_relative_tolerance_label.setObjectName(u"emt_fmi_me_newton_relative_tolerance_label")

        self.emt_advanced_layout.addWidget(self.emt_fmi_me_newton_relative_tolerance_label, 33, 0, 1, 1)

        self.emt_fmi_me_newton_relative_tolerance_spinBox = QSpinBox(self.emt_advanced_frame)
        self.emt_fmi_me_newton_relative_tolerance_spinBox.setObjectName(u"emt_fmi_me_newton_relative_tolerance_spinBox")
        self.emt_fmi_me_newton_relative_tolerance_spinBox.setMinimumSize(QSize(250, 0))
        self.emt_fmi_me_newton_relative_tolerance_spinBox.setMaximumSize(QSize(250, 16777215))
        self.emt_fmi_me_newton_relative_tolerance_spinBox.setMinimum(1)
        self.emt_fmi_me_newton_relative_tolerance_spinBox.setMaximum(15)
        self.emt_fmi_me_newton_relative_tolerance_spinBox.setValue(8)

        self.emt_advanced_layout.addWidget(self.emt_fmi_me_newton_relative_tolerance_spinBox, 33, 1, 1, 1)

        self.emt_fmi_me_newton_max_iterations_label = QLabel(self.emt_advanced_frame)
        self.emt_fmi_me_newton_max_iterations_label.setObjectName(u"emt_fmi_me_newton_max_iterations_label")

        self.emt_advanced_layout.addWidget(self.emt_fmi_me_newton_max_iterations_label, 34, 0, 1, 1)

        self.emt_fmi_me_newton_max_iterations_spinBox = QSpinBox(self.emt_advanced_frame)
        self.emt_fmi_me_newton_max_iterations_spinBox.setObjectName(u"emt_fmi_me_newton_max_iterations_spinBox")
        self.emt_fmi_me_newton_max_iterations_spinBox.setMinimumSize(QSize(250, 0))
        self.emt_fmi_me_newton_max_iterations_spinBox.setMaximumSize(QSize(250, 16777215))
        self.emt_fmi_me_newton_max_iterations_spinBox.setMinimum(1)
        self.emt_fmi_me_newton_max_iterations_spinBox.setMaximum(100)
        self.emt_fmi_me_newton_max_iterations_spinBox.setValue(20)

        self.emt_advanced_layout.addWidget(self.emt_fmi_me_newton_max_iterations_spinBox, 34, 1, 1, 1)

        self.emt_fmi_me_max_continuous_states_label = QLabel(self.emt_advanced_frame)
        self.emt_fmi_me_max_continuous_states_label.setObjectName(u"emt_fmi_me_max_continuous_states_label")

        self.emt_advanced_layout.addWidget(self.emt_fmi_me_max_continuous_states_label, 35, 0, 1, 1)

        self.emt_fmi_me_max_continuous_states_spinBox = QSpinBox(self.emt_advanced_frame)
        self.emt_fmi_me_max_continuous_states_spinBox.setObjectName(u"emt_fmi_me_max_continuous_states_spinBox")
        self.emt_fmi_me_max_continuous_states_spinBox.setMinimumSize(QSize(250, 0))
        self.emt_fmi_me_max_continuous_states_spinBox.setMaximumSize(QSize(250, 16777215))
        self.emt_fmi_me_max_continuous_states_spinBox.setMinimum(1)
        self.emt_fmi_me_max_continuous_states_spinBox.setMaximum(128)
        self.emt_fmi_me_max_continuous_states_spinBox.setValue(128)

        self.emt_advanced_layout.addWidget(self.emt_fmi_me_max_continuous_states_spinBox, 35, 1, 1, 1)

        self.emt_fmi_me_max_runtime_evaluations_per_step_label = QLabel(self.emt_advanced_frame)
        self.emt_fmi_me_max_runtime_evaluations_per_step_label.setObjectName(u"emt_fmi_me_max_runtime_evaluations_per_step_label")

        self.emt_advanced_layout.addWidget(self.emt_fmi_me_max_runtime_evaluations_per_step_label, 36, 0, 1, 1)

        self.emt_fmi_me_max_runtime_evaluations_per_step_spinBox = QSpinBox(self.emt_advanced_frame)
        self.emt_fmi_me_max_runtime_evaluations_per_step_spinBox.setObjectName(u"emt_fmi_me_max_runtime_evaluations_per_step_spinBox")
        self.emt_fmi_me_max_runtime_evaluations_per_step_spinBox.setMinimumSize(QSize(250, 0))
        self.emt_fmi_me_max_runtime_evaluations_per_step_spinBox.setMaximumSize(QSize(250, 16777215))
        self.emt_fmi_me_max_runtime_evaluations_per_step_spinBox.setMinimum(1)
        self.emt_fmi_me_max_runtime_evaluations_per_step_spinBox.setMaximum(10000000)
        self.emt_fmi_me_max_runtime_evaluations_per_step_spinBox.setValue(100000)

        self.emt_advanced_layout.addWidget(self.emt_fmi_me_max_runtime_evaluations_per_step_spinBox, 36, 1, 1, 1)


        self.gridLayout_41.addWidget(self.emt_advanced_frame, 2, 3, 2, 1, Qt.AlignmentFlag.AlignTop)

        self.hspacer_EmtSettingsWidget = QSpacerItem(40, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.gridLayout_41.addItem(self.hspacer_EmtSettingsWidget, 0, 4, 1, 1)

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
        self.emt_sim_time_spinBox.setToolTip(QCoreApplication.translate("EmtSettingsWidget", u"<html><head/><body><p>Total simulated time.</p></body></html>", None))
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
        self.emt_initialization_method_comboBox.setItemText(0, QCoreApplication.translate("EmtSettingsWidget", u"explicit", None))
        self.emt_initialization_method_comboBox.setItemText(1, QCoreApplication.translate("EmtSettingsWidget", u"consistent newton", None))
        self.emt_initialization_method_comboBox.setItemText(2, QCoreApplication.translate("EmtSettingsWidget", u"pseudo-transient", None))
        self.emt_initialization_method_comboBox.setItemText(3, QCoreApplication.translate("EmtSettingsWidget", u"auto", None))

        self.label_432.setText(QCoreApplication.translate("EmtSettingsWidget", u"Integration", None))
        self.label_435.setText(QCoreApplication.translate("EmtSettingsWidget", u"Simulation time", None))
        self.label_436.setText(QCoreApplication.translate("EmtSettingsWidget", u"Time step", None))
        self.emt_problem_comboBox.setItemText(0, QCoreApplication.translate("EmtSettingsWidget", u"standard", None))

#if QT_CONFIG(tooltip)
        self.emt_h_spinBox.setToolTip(QCoreApplication.translate("EmtSettingsWidget", u"<html><head/><body><p>Integration time step.</p></body></html>", None))
#endif // QT_CONFIG(tooltip)
        self.emt_h_spinBox.setSuffix(QCoreApplication.translate("EmtSettingsWidget", u" s", None))
        self.label_433.setText(QCoreApplication.translate("EmtSettingsWidget", u"Initialization", None))
        self.emt_advanced_toolButton.setText(QCoreApplication.translate("EmtSettingsWidget", u"Advanced settings", None))
        self.emt_solver_title_label.setText(QCoreApplication.translate("EmtSettingsWidget", u"Solver", None))
        self.emt_solver_type_label.setText(QCoreApplication.translate("EmtSettingsWidget", u"Jacobian backend", None))
        self.emt_solver_type_comboBox.setItemText(0, QCoreApplication.translate("EmtSettingsWidget", u"symbolic", None))
        self.emt_solver_type_comboBox.setItemText(1, QCoreApplication.translate("EmtSettingsWidget", u"structural AD", None))
        self.emt_solver_type_comboBox.setItemText(2, QCoreApplication.translate("EmtSettingsWidget", u"structural compiled", None))
        self.emt_solver_type_comboBox.setItemText(3, QCoreApplication.translate("EmtSettingsWidget", u"automatic AD", None))

        self.emt_sparse_solver_label.setText(QCoreApplication.translate("EmtSettingsWidget", u"Sparse solver", None))
#if QT_CONFIG(tooltip)
        self.emt_sparse_solver_comboBox.setToolTip(QCoreApplication.translate("EmtSettingsWidget", u"<html><head/><body><p>Sparse LU used by the Newton corrections. An unavailable solver falls back to SuperLU.</p></body></html>", None))
#endif // QT_CONFIG(tooltip)
        self.emt_compiled_warmup_policy_label.setText(QCoreApplication.translate("EmtSettingsWidget", u"Compiled warm-up", None))
#if QT_CONFIG(tooltip)
        self.emt_compiled_warmup_policy_comboBox.setToolTip(QCoreApplication.translate("EmtSettingsWidget", u"<html><head/><body><p>Kernel warm-up policy. Only used by the structural compiled backend.</p></body></html>", None))
#endif // QT_CONFIG(tooltip)
        self.emt_initialization_title_label.setText(QCoreApplication.translate("EmtSettingsWidget", u"Initialization", None))
        self.emt_init_newton_tol_label.setText(QCoreApplication.translate("EmtSettingsWidget", u"Newton tolerance", None))
#if QT_CONFIG(tooltip)
        self.emt_init_newton_tol_spinBox.setToolTip(QCoreApplication.translate("EmtSettingsWidget", u"<html><head/><body><p>Residual tolerance of the initialization Newton and PTC solvers.</p></body></html>", None))
#endif // QT_CONFIG(tooltip)
        self.emt_init_newton_tol_spinBox.setPrefix(QCoreApplication.translate("EmtSettingsWidget", u"1e-", None))
        self.emt_init_newton_max_iter_label.setText(QCoreApplication.translate("EmtSettingsWidget", u"Newton max. iterations", None))
#if QT_CONFIG(tooltip)
        self.emt_init_newton_max_iter_spinBox.setToolTip(QCoreApplication.translate("EmtSettingsWidget", u"<html><head/><body><p>Maximum initialization Newton iterations.</p></body></html>", None))
#endif // QT_CONFIG(tooltip)
#if QT_CONFIG(tooltip)
        self.emt_init_newton_backtracking_checkBox.setToolTip(QCoreApplication.translate("EmtSettingsWidget", u"<html><head/><body><p>Use backtracking in the initialization Newton solver.</p></body></html>", None))
#endif // QT_CONFIG(tooltip)
        self.emt_init_newton_backtracking_checkBox.setText(QCoreApplication.translate("EmtSettingsWidget", u"Newton backtracking", None))
        self.emt_init_ptc_dtau0_label.setText(QCoreApplication.translate("EmtSettingsWidget", u"PTC initial pseudo-time step", None))
#if QT_CONFIG(tooltip)
        self.emt_init_ptc_dtau0_spinBox.setToolTip(QCoreApplication.translate("EmtSettingsWidget", u"<html><head/><body><p>Initial pseudo-transient continuation step.</p></body></html>", None))
#endif // QT_CONFIG(tooltip)
        self.emt_init_ptc_dtau_min_label.setText(QCoreApplication.translate("EmtSettingsWidget", u"PTC min. pseudo-time step", None))
#if QT_CONFIG(tooltip)
        self.emt_init_ptc_dtau_min_spinBox.setToolTip(QCoreApplication.translate("EmtSettingsWidget", u"<html><head/><body><p>Smallest pseudo-transient continuation step.</p></body></html>", None))
#endif // QT_CONFIG(tooltip)
        self.emt_init_ptc_dtau_min_spinBox.setPrefix(QCoreApplication.translate("EmtSettingsWidget", u"1e-", None))
        self.emt_init_ptc_dtau_max_label.setText(QCoreApplication.translate("EmtSettingsWidget", u"PTC max. pseudo-time step", None))
#if QT_CONFIG(tooltip)
        self.emt_init_ptc_dtau_max_spinBox.setToolTip(QCoreApplication.translate("EmtSettingsWidget", u"<html><head/><body><p>Largest pseudo-transient continuation step.</p></body></html>", None))
#endif // QT_CONFIG(tooltip)
        self.emt_init_ptc_max_iter_label.setText(QCoreApplication.translate("EmtSettingsWidget", u"PTC max. iterations", None))
#if QT_CONFIG(tooltip)
        self.emt_init_ptc_max_iter_spinBox.setToolTip(QCoreApplication.translate("EmtSettingsWidget", u"<html><head/><body><p>Maximum pseudo-transient continuation iterations.</p></body></html>", None))
#endif // QT_CONFIG(tooltip)
#if QT_CONFIG(tooltip)
        self.emt_init_ptc_backward_euler_residual_checkBox.setToolTip(QCoreApplication.translate("EmtSettingsWidget", u"<html><head/><body><p>Use the backward Euler residual in the pseudo-transient continuation.</p></body></html>", None))
#endif // QT_CONFIG(tooltip)
        self.emt_init_ptc_backward_euler_residual_checkBox.setText(QCoreApplication.translate("EmtSettingsWidget", u"PTC backward Euler residual", None))
#if QT_CONFIG(tooltip)
        self.emt_init_allow_state_equilibrium_checkBox.setToolTip(QCoreApplication.translate("EmtSettingsWidget", u"<html><head/><body><p>Use equilibrium equations for states without an initialization equation.</p></body></html>", None))
#endif // QT_CONFIG(tooltip)
        self.emt_init_allow_state_equilibrium_checkBox.setText(QCoreApplication.translate("EmtSettingsWidget", u"Allow state equilibrium", None))
#if QT_CONFIG(tooltip)
        self.emt_init_fix_pf_bus_voltages_checkBox.setToolTip(QCoreApplication.translate("EmtSettingsWidget", u"<html><head/><body><p>Keep the bus voltages at their power-flow values during initialization.</p></body></html>", None))
#endif // QT_CONFIG(tooltip)
        self.emt_init_fix_pf_bus_voltages_checkBox.setText(QCoreApplication.translate("EmtSettingsWidget", u"Fix power-flow bus voltages", None))
#if QT_CONFIG(tooltip)
        self.emt_init_fix_seeded_states_checkBox.setToolTip(QCoreApplication.translate("EmtSettingsWidget", u"<html><head/><body><p>Keep seeded differential states fixed in the global initializer.</p></body></html>", None))
#endif // QT_CONFIG(tooltip)
        self.emt_init_fix_seeded_states_checkBox.setText(QCoreApplication.translate("EmtSettingsWidget", u"Fix seeded states", None))
        self.emt_newton_title_label.setText(QCoreApplication.translate("EmtSettingsWidget", u"Newton robustness", None))
#if QT_CONFIG(tooltip)
        self.emt_newton_enable_backtracking_checkBox.setToolTip(QCoreApplication.translate("EmtSettingsWidget", u"<html><head/><body><p>Use backtracking line search in the time-step Newton solver.</p></body></html>", None))
#endif // QT_CONFIG(tooltip)
        self.emt_newton_enable_backtracking_checkBox.setText(QCoreApplication.translate("EmtSettingsWidget", u"Backtracking", None))
        self.emt_newton_backtracking_beta_label.setText(QCoreApplication.translate("EmtSettingsWidget", u"Backtracking factor", None))
#if QT_CONFIG(tooltip)
        self.emt_newton_backtracking_beta_spinBox.setToolTip(QCoreApplication.translate("EmtSettingsWidget", u"<html><head/><body><p>Step reduction factor of each backtracking iteration.</p></body></html>", None))
#endif // QT_CONFIG(tooltip)
        self.emt_newton_backtracking_min_alpha_label.setText(QCoreApplication.translate("EmtSettingsWidget", u"Backtracking min. step", None))
#if QT_CONFIG(tooltip)
        self.emt_newton_backtracking_min_alpha_spinBox.setToolTip(QCoreApplication.translate("EmtSettingsWidget", u"<html><head/><body><p>Smallest backtracking step fraction.</p></body></html>", None))
#endif // QT_CONFIG(tooltip)
        self.emt_newton_backtracking_min_alpha_spinBox.setPrefix(QCoreApplication.translate("EmtSettingsWidget", u"1e-", None))
        self.emt_newton_backtracking_max_iter_label.setText(QCoreApplication.translate("EmtSettingsWidget", u"Backtracking max. iterations", None))
#if QT_CONFIG(tooltip)
        self.emt_newton_backtracking_max_iter_spinBox.setToolTip(QCoreApplication.translate("EmtSettingsWidget", u"<html><head/><body><p>Maximum backtracking iterations per Newton step.</p></body></html>", None))
#endif // QT_CONFIG(tooltip)
#if QT_CONFIG(tooltip)
        self.emt_newton_enable_fallback_checkBox.setToolTip(QCoreApplication.translate("EmtSettingsWidget", u"<html><head/><body><p>Retry a failed Newton step with the fallback solver.</p></body></html>", None))
#endif // QT_CONFIG(tooltip)
        self.emt_newton_enable_fallback_checkBox.setText(QCoreApplication.translate("EmtSettingsWidget", u"Fallback solver", None))
        self.emt_fmi_title_label.setText(QCoreApplication.translate("EmtSettingsWidget", u"FMI", None))
        self.emt_fmi_state_event_time_tolerance_label.setText(QCoreApplication.translate("EmtSettingsWidget", u"Event time tolerance", None))
#if QT_CONFIG(tooltip)
        self.emt_fmi_state_event_time_tolerance_spinBox.setToolTip(QCoreApplication.translate("EmtSettingsWidget", u"<html><head/><body><p>FMI model-exchange state-event time tolerance.</p></body></html>", None))
#endif // QT_CONFIG(tooltip)
        self.emt_fmi_state_event_time_tolerance_spinBox.setPrefix(QCoreApplication.translate("EmtSettingsWidget", u"1e-", None))
        self.emt_fmi_state_event_time_tolerance_spinBox.setSuffix(QCoreApplication.translate("EmtSettingsWidget", u" s", None))
        self.emt_fmi_state_event_max_iterations_label.setText(QCoreApplication.translate("EmtSettingsWidget", u"Max. event iterations", None))
#if QT_CONFIG(tooltip)
        self.emt_fmi_state_event_max_iterations_spinBox.setToolTip(QCoreApplication.translate("EmtSettingsWidget", u"<html><head/><body><p>Maximum FMI state-event bisections.</p></body></html>", None))
#endif // QT_CONFIG(tooltip)
        self.emt_fmi_me_newton_absolute_tolerance_label.setText(QCoreApplication.translate("EmtSettingsWidget", u"Newton absolute tolerance", None))
#if QT_CONFIG(tooltip)
        self.emt_fmi_me_newton_absolute_tolerance_spinBox.setToolTip(QCoreApplication.translate("EmtSettingsWidget", u"<html><head/><body><p>Absolute scale of the FMI model-exchange Newton residual.</p></body></html>", None))
#endif // QT_CONFIG(tooltip)
        self.emt_fmi_me_newton_absolute_tolerance_spinBox.setPrefix(QCoreApplication.translate("EmtSettingsWidget", u"1e-", None))
        self.emt_fmi_me_newton_relative_tolerance_label.setText(QCoreApplication.translate("EmtSettingsWidget", u"Newton relative tolerance", None))
#if QT_CONFIG(tooltip)
        self.emt_fmi_me_newton_relative_tolerance_spinBox.setToolTip(QCoreApplication.translate("EmtSettingsWidget", u"<html><head/><body><p>Relative scale of the FMI model-exchange Newton residual.</p></body></html>", None))
#endif // QT_CONFIG(tooltip)
        self.emt_fmi_me_newton_relative_tolerance_spinBox.setPrefix(QCoreApplication.translate("EmtSettingsWidget", u"1e-", None))
        self.emt_fmi_me_newton_max_iterations_label.setText(QCoreApplication.translate("EmtSettingsWidget", u"Newton max. iterations", None))
#if QT_CONFIG(tooltip)
        self.emt_fmi_me_newton_max_iterations_spinBox.setToolTip(QCoreApplication.translate("EmtSettingsWidget", u"<html><head/><body><p>Maximum FMI model-exchange Newton updates per step.</p></body></html>", None))
#endif // QT_CONFIG(tooltip)
        self.emt_fmi_me_max_continuous_states_label.setText(QCoreApplication.translate("EmtSettingsWidget", u"Max. continuous states", None))
#if QT_CONFIG(tooltip)
        self.emt_fmi_me_max_continuous_states_spinBox.setToolTip(QCoreApplication.translate("EmtSettingsWidget", u"<html><head/><body><p>Maximum FMI model-exchange state dimension.</p></body></html>", None))
#endif // QT_CONFIG(tooltip)
        self.emt_fmi_me_max_runtime_evaluations_per_step_label.setText(QCoreApplication.translate("EmtSettingsWidget", u"Max. evaluations per step", None))
#if QT_CONFIG(tooltip)
        self.emt_fmi_me_max_runtime_evaluations_per_step_spinBox.setToolTip(QCoreApplication.translate("EmtSettingsWidget", u"<html><head/><body><p>Runtime call limit for one FMI model-exchange step.</p></body></html>", None))
#endif // QT_CONFIG(tooltip)
        pass
    # retranslateUi


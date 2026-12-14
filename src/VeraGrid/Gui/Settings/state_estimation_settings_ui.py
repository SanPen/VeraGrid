# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'state_estimation_settings_ui.ui'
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
from PySide6.QtWidgets import (QApplication, QCheckBox, QComboBox, QFrame,
    QGridLayout, QHBoxLayout, QLabel, QSizePolicy,
    QSpacerItem, QSpinBox, QWidget)
from VeraGrid.Gui.Icons.icons_rc import *

class Ui_StateEstimationSettingsWidget(object):
    def setupUi(self, StateEstimationSettingsWidget):
        if not StateEstimationSettingsWidget.objectName():
            StateEstimationSettingsWidget.setObjectName(u"StateEstimationSettingsWidget")
        self.horizontalLayout_24 = QHBoxLayout(StateEstimationSettingsWidget)
        self.horizontalLayout_24.setObjectName(u"horizontalLayout_24")
        self.horizontalLayout_24.setContentsMargins(9, 9, 9, 9)
        self.frame_45 = QFrame(StateEstimationSettingsWidget)
        self.frame_45.setObjectName(u"frame_45")
        self.frame_45.setFrameShape(QFrame.Shape.NoFrame)
        self.frame_45.setFrameShadow(QFrame.Shadow.Raised)
        self.gridLayout_37 = QGridLayout(self.frame_45)
        self.gridLayout_37.setObjectName(u"gridLayout_37")
        self.gridLayout_37.setContentsMargins(0, 0, 0, 0)
        self.label_162 = QLabel(self.frame_45)
        self.label_162.setObjectName(u"label_162")

        self.gridLayout_37.addWidget(self.label_162, 4, 0, 1, 1)

        self.se_solver_comboBox = QComboBox(self.frame_45)
        self.se_solver_comboBox.setObjectName(u"se_solver_comboBox")

        self.gridLayout_37.addWidget(self.se_solver_comboBox, 2, 1, 1, 2)

        self.se_observability_analysis_checkBox = QCheckBox(self.frame_45)
        self.se_observability_analysis_checkBox.setObjectName(u"se_observability_analysis_checkBox")

        self.gridLayout_37.addWidget(self.se_observability_analysis_checkBox, 7, 0, 1, 3)

        self.line_18 = QFrame(self.frame_45)
        self.line_18.setObjectName(u"line_18")
        palette = QPalette()
        brush = QBrush(QColor(186, 189, 182, 255))
        brush.setStyle(Qt.BrushStyle.SolidPattern)
        palette.setBrush(QPalette.ColorGroup.Active, QPalette.ColorRole.WindowText, brush)
        palette.setBrush(QPalette.ColorGroup.Inactive, QPalette.ColorRole.WindowText, brush)
        brush1 = QBrush(QColor(190, 190, 190, 255))
        brush1.setStyle(Qt.BrushStyle.SolidPattern)
        palette.setBrush(QPalette.ColorGroup.Disabled, QPalette.ColorRole.WindowText, brush1)
        self.line_18.setPalette(palette)
        self.line_18.setFrameShadow(QFrame.Shadow.Plain)
        self.line_18.setLineWidth(4)
        self.line_18.setFrameShape(QFrame.Shape.HLine)

        self.gridLayout_37.addWidget(self.line_18, 1, 0, 1, 3)

        self.se_max_iterations_spinBox = QSpinBox(self.frame_45)
        self.se_max_iterations_spinBox.setObjectName(u"se_max_iterations_spinBox")
        self.se_max_iterations_spinBox.setMinimum(1)
        self.se_max_iterations_spinBox.setMaximum(300)
        self.se_max_iterations_spinBox.setValue(20)

        self.gridLayout_37.addWidget(self.se_max_iterations_spinBox, 4, 1, 1, 2)

        self.se_fixed_slack_checkBox = QCheckBox(self.frame_45)
        self.se_fixed_slack_checkBox.setObjectName(u"se_fixed_slack_checkBox")

        self.gridLayout_37.addWidget(self.se_fixed_slack_checkBox, 6, 0, 1, 3)

        self.label_10 = QLabel(self.frame_45)
        self.label_10.setObjectName(u"label_10")

        self.gridLayout_37.addWidget(self.label_10, 2, 0, 1, 1)

        self.frame_46 = QFrame(self.frame_45)
        self.frame_46.setObjectName(u"frame_46")
        self.frame_46.setFrameShape(QFrame.Shape.NoFrame)
        self.frame_46.setFrameShadow(QFrame.Shadow.Raised)
        self.horizontalLayout_17 = QHBoxLayout(self.frame_46)
        self.horizontalLayout_17.setObjectName(u"horizontalLayout_17")
        self.horizontalLayout_17.setContentsMargins(0, 0, 0, 0)
        self.label_165 = QLabel(self.frame_46)
        self.label_165.setObjectName(u"label_165")
        self.label_165.setMinimumSize(QSize(24, 24))
        self.label_165.setMaximumSize(QSize(24, 24))
        self.label_165.setPixmap(QPixmap(u":/Icons/icons/SE.png"))
        self.label_165.setScaledContents(False)

        self.horizontalLayout_17.addWidget(self.label_165)

        self.label_166 = QLabel(self.frame_46)
        self.label_166.setObjectName(u"label_166")
        palette1 = QPalette()
        brush2 = QBrush(QColor(85, 87, 83, 255))
        brush2.setStyle(Qt.BrushStyle.SolidPattern)
        palette1.setBrush(QPalette.ColorGroup.Active, QPalette.ColorRole.WindowText, brush2)
        palette1.setBrush(QPalette.ColorGroup.Inactive, QPalette.ColorRole.WindowText, brush2)
        palette1.setBrush(QPalette.ColorGroup.Disabled, QPalette.ColorRole.WindowText, brush1)
        self.label_166.setPalette(palette1)
        font = QFont()
        font.setPointSize(16)
        self.label_166.setFont(font)
        self.label_166.setAlignment(Qt.AlignmentFlag.AlignBottom|Qt.AlignmentFlag.AlignLeading|Qt.AlignmentFlag.AlignLeft)

        self.horizontalLayout_17.addWidget(self.label_166)


        self.gridLayout_37.addWidget(self.frame_46, 0, 0, 1, 3)

        self.label_163 = QLabel(self.frame_45)
        self.label_163.setObjectName(u"label_163")

        self.gridLayout_37.addWidget(self.label_163, 3, 0, 1, 1)

        self.verticalSpacer_9 = QSpacerItem(20, 40, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding)

        self.gridLayout_37.addItem(self.verticalSpacer_9, 10, 0, 1, 3)

        self.se_tolerance_spinBox = QSpinBox(self.frame_45)
        self.se_tolerance_spinBox.setObjectName(u"se_tolerance_spinBox")
        self.se_tolerance_spinBox.setMinimum(1)
        self.se_tolerance_spinBox.setMaximum(15)
        self.se_tolerance_spinBox.setValue(4)

        self.gridLayout_37.addWidget(self.se_tolerance_spinBox, 3, 1, 1, 2)

        self.se_prefer_correct_checkBox = QCheckBox(self.frame_45)
        self.se_prefer_correct_checkBox.setObjectName(u"se_prefer_correct_checkBox")

        self.gridLayout_37.addWidget(self.se_prefer_correct_checkBox, 5, 0, 1, 3)

        self.se_add_pseudo_measurements_checkBox = QCheckBox(self.frame_45)
        self.se_add_pseudo_measurements_checkBox.setObjectName(u"se_add_pseudo_measurements_checkBox")

        self.gridLayout_37.addWidget(self.se_add_pseudo_measurements_checkBox, 8, 0, 1, 3)

        self.se_measurements_profiling_checkBox = QCheckBox(self.frame_45)
        self.se_measurements_profiling_checkBox.setObjectName(u"se_measurements_profiling_checkBox")

        self.gridLayout_37.addWidget(self.se_measurements_profiling_checkBox, 9, 0, 1, 3)


        self.horizontalLayout_24.addWidget(self.frame_45)

        self.horizontalSpacer_14 = QSpacerItem(743, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.horizontalLayout_24.addItem(self.horizontalSpacer_14)


        self.retranslateUi(StateEstimationSettingsWidget)

        QMetaObject.connectSlotsByName(StateEstimationSettingsWidget)
    # setupUi

    def retranslateUi(self, StateEstimationSettingsWidget):
        self.label_162.setText(QCoreApplication.translate("StateEstimationSettingsWidget", u"Max. Iterations", None))
        self.se_observability_analysis_checkBox.setText(QCoreApplication.translate("StateEstimationSettingsWidget", u"Observability analysis", None))
        self.se_fixed_slack_checkBox.setText(QCoreApplication.translate("StateEstimationSettingsWidget", u"Fixed slack", None))
        self.label_10.setText(QCoreApplication.translate("StateEstimationSettingsWidget", u"Solver", None))
        self.label_165.setText("")
        self.label_166.setText(QCoreApplication.translate("StateEstimationSettingsWidget", u"State estimation", None))
        self.label_163.setText(QCoreApplication.translate("StateEstimationSettingsWidget", u"Tolerance", None))
#if QT_CONFIG(tooltip)
        self.se_tolerance_spinBox.setToolTip(QCoreApplication.translate("StateEstimationSettingsWidget", u"<html><head/><body><p>Error tolerance of the method</p></body></html>", None))
#endif // QT_CONFIG(tooltip)
        self.se_tolerance_spinBox.setPrefix(QCoreApplication.translate("StateEstimationSettingsWidget", u"1e-", None))
        self.se_prefer_correct_checkBox.setText(QCoreApplication.translate("StateEstimationSettingsWidget", u"Prefer correct", None))
        self.se_add_pseudo_measurements_checkBox.setText(QCoreApplication.translate("StateEstimationSettingsWidget", u"Add pseudo measurements", None))
        self.se_measurements_profiling_checkBox.setText(QCoreApplication.translate("StateEstimationSettingsWidget", u"Measurements profiling", None))
        pass
    # retranslateUi


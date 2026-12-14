# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'linear_settings_ui.ui'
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
from PySide6.QtWidgets import (QApplication, QCheckBox, QDoubleSpinBox, QFrame,
    QGridLayout, QHBoxLayout, QLabel, QSizePolicy,
    QSpacerItem, QWidget)
from VeraGrid.Gui.Icons.icons_rc import *

class Ui_LinearSettingsWidget(object):
    def setupUi(self, LinearSettingsWidget):
        if not LinearSettingsWidget.objectName():
            LinearSettingsWidget.setObjectName(u"LinearSettingsWidget")
        self.outerGrid_LinearSettingsWidget = QGridLayout(LinearSettingsWidget)
        self.outerGrid_LinearSettingsWidget.setObjectName(u"outerGrid_LinearSettingsWidget")
        self.outerGrid_LinearSettingsWidget.setContentsMargins(9, 9, 9, 9)
        self.headerFrame_LinearSettingsWidget = QFrame(LinearSettingsWidget)
        self.headerFrame_LinearSettingsWidget.setObjectName(u"headerFrame_LinearSettingsWidget")
        self.headerFrame_LinearSettingsWidget.setFrameShape(QFrame.Shape.NoFrame)
        self.headerFrame_LinearSettingsWidget.setFrameShadow(QFrame.Shadow.Raised)
        self.headerLayout_LinearSettingsWidget = QHBoxLayout(self.headerFrame_LinearSettingsWidget)
        self.headerLayout_LinearSettingsWidget.setObjectName(u"headerLayout_LinearSettingsWidget")
        self.headerLayout_LinearSettingsWidget.setContentsMargins(0, 0, 0, 0)
        self.headerIcon_LinearSettingsWidget = QLabel(self.headerFrame_LinearSettingsWidget)
        self.headerIcon_LinearSettingsWidget.setObjectName(u"headerIcon_LinearSettingsWidget")
        self.headerIcon_LinearSettingsWidget.setMinimumSize(QSize(24, 24))
        self.headerIcon_LinearSettingsWidget.setMaximumSize(QSize(24, 24))
        self.headerIcon_LinearSettingsWidget.setPixmap(QPixmap(u":/Icons/icons/ptdf.png"))
        self.headerIcon_LinearSettingsWidget.setScaledContents(False)

        self.headerLayout_LinearSettingsWidget.addWidget(self.headerIcon_LinearSettingsWidget)

        self.headerTitle_LinearSettingsWidget = QLabel(self.headerFrame_LinearSettingsWidget)
        self.headerTitle_LinearSettingsWidget.setObjectName(u"headerTitle_LinearSettingsWidget")
        palette = QPalette()
        brush = QBrush(QColor(85, 87, 83, 255))
        brush.setStyle(Qt.BrushStyle.SolidPattern)
        palette.setBrush(QPalette.ColorGroup.Active, QPalette.ColorRole.WindowText, brush)
        palette.setBrush(QPalette.ColorGroup.Inactive, QPalette.ColorRole.WindowText, brush)
        brush1 = QBrush(QColor(190, 190, 190, 255))
        brush1.setStyle(Qt.BrushStyle.SolidPattern)
        palette.setBrush(QPalette.ColorGroup.Disabled, QPalette.ColorRole.WindowText, brush1)
        self.headerTitle_LinearSettingsWidget.setPalette(palette)
        font = QFont()
        font.setPointSize(16)
        self.headerTitle_LinearSettingsWidget.setFont(font)

        self.headerLayout_LinearSettingsWidget.addWidget(self.headerTitle_LinearSettingsWidget)


        self.outerGrid_LinearSettingsWidget.addWidget(self.headerFrame_LinearSettingsWidget, 0, 0, 1, 1)

        self.headerLine_LinearSettingsWidget = QFrame(LinearSettingsWidget)
        self.headerLine_LinearSettingsWidget.setObjectName(u"headerLine_LinearSettingsWidget")
        palette1 = QPalette()
        brush2 = QBrush(QColor(186, 189, 182, 255))
        brush2.setStyle(Qt.BrushStyle.SolidPattern)
        palette1.setBrush(QPalette.ColorGroup.Active, QPalette.ColorRole.WindowText, brush2)
        palette1.setBrush(QPalette.ColorGroup.Inactive, QPalette.ColorRole.WindowText, brush2)
        palette1.setBrush(QPalette.ColorGroup.Disabled, QPalette.ColorRole.WindowText, brush1)
        self.headerLine_LinearSettingsWidget.setPalette(palette1)
        self.headerLine_LinearSettingsWidget.setFrameShadow(QFrame.Shadow.Plain)
        self.headerLine_LinearSettingsWidget.setLineWidth(4)
        self.headerLine_LinearSettingsWidget.setFrameShape(QFrame.Shape.HLine)

        self.outerGrid_LinearSettingsWidget.addWidget(self.headerLine_LinearSettingsWidget, 1, 0, 1, 1)

        self.bodyFrame_LinearSettingsWidget = QFrame(LinearSettingsWidget)
        self.bodyFrame_LinearSettingsWidget.setObjectName(u"bodyFrame_LinearSettingsWidget")
        self.bodyFrame_LinearSettingsWidget.setFrameShape(QFrame.Shape.NoFrame)
        self.bodyFrame_LinearSettingsWidget.setFrameShadow(QFrame.Shadow.Raised)
        self.gridLayout_LinearSettingsWidget = QGridLayout(self.bodyFrame_LinearSettingsWidget)
        self.gridLayout_LinearSettingsWidget.setObjectName(u"gridLayout_LinearSettingsWidget")
        self.gridLayout_LinearSettingsWidget.setContentsMargins(0, 0, 0, 0)
        self.label_124 = QLabel(self.bodyFrame_LinearSettingsWidget)
        self.label_124.setObjectName(u"label_124")

        self.gridLayout_LinearSettingsWidget.addWidget(self.label_124, 5, 0, 1, 1)

        self.ptdf_correct_nonsense_values_checkBox = QCheckBox(self.bodyFrame_LinearSettingsWidget)
        self.ptdf_correct_nonsense_values_checkBox.setObjectName(u"ptdf_correct_nonsense_values_checkBox")
        self.ptdf_correct_nonsense_values_checkBox.setChecked(False)

        self.gridLayout_LinearSettingsWidget.addWidget(self.ptdf_correct_nonsense_values_checkBox, 3, 0, 1, 4)

        self.ptdf_threshold_doubleSpinBox = QDoubleSpinBox(self.bodyFrame_LinearSettingsWidget)
        self.ptdf_threshold_doubleSpinBox.setObjectName(u"ptdf_threshold_doubleSpinBox")
        self.ptdf_threshold_doubleSpinBox.setDecimals(6)
        self.ptdf_threshold_doubleSpinBox.setMaximum(1.000000000000000)
        self.ptdf_threshold_doubleSpinBox.setSingleStep(0.001000000000000)
        self.ptdf_threshold_doubleSpinBox.setValue(0.010000000000000)

        self.gridLayout_LinearSettingsWidget.addWidget(self.ptdf_threshold_doubleSpinBox, 6, 3, 1, 1)

        self.frame_42 = QFrame(self.bodyFrame_LinearSettingsWidget)
        self.frame_42.setObjectName(u"frame_42")
        self.frame_42.setFrameShape(QFrame.Shape.NoFrame)
        self.frame_42.setFrameShadow(QFrame.Shadow.Raised)
        self.horizontalLayout_14 = QHBoxLayout(self.frame_42)
        self.horizontalLayout_14.setObjectName(u"horizontalLayout_14")
        self.horizontalLayout_14.setContentsMargins(0, 0, 0, 0)

        self.gridLayout_LinearSettingsWidget.addWidget(self.frame_42, 0, 0, 1, 4)

        self.ptdf_distributed_slack_checkBox = QCheckBox(self.bodyFrame_LinearSettingsWidget)
        self.ptdf_distributed_slack_checkBox.setObjectName(u"ptdf_distributed_slack_checkBox")
        self.ptdf_distributed_slack_checkBox.setChecked(False)

        self.gridLayout_LinearSettingsWidget.addWidget(self.ptdf_distributed_slack_checkBox, 2, 0, 1, 4)

        self.lodf_threshold_doubleSpinBox = QDoubleSpinBox(self.bodyFrame_LinearSettingsWidget)
        self.lodf_threshold_doubleSpinBox.setObjectName(u"lodf_threshold_doubleSpinBox")
        self.lodf_threshold_doubleSpinBox.setDecimals(6)
        self.lodf_threshold_doubleSpinBox.setMaximum(1.000000000000000)
        self.lodf_threshold_doubleSpinBox.setSingleStep(0.001000000000000)
        self.lodf_threshold_doubleSpinBox.setValue(0.050000000000000)

        self.gridLayout_LinearSettingsWidget.addWidget(self.lodf_threshold_doubleSpinBox, 7, 3, 1, 1)

        self.ptdf_use_jacobian_checkBox = QCheckBox(self.bodyFrame_LinearSettingsWidget)
        self.ptdf_use_jacobian_checkBox.setObjectName(u"ptdf_use_jacobian_checkBox")
        self.ptdf_use_jacobian_checkBox.setChecked(False)

        self.gridLayout_LinearSettingsWidget.addWidget(self.ptdf_use_jacobian_checkBox, 4, 0, 1, 4)

        self.label_116 = QLabel(self.bodyFrame_LinearSettingsWidget)
        self.label_116.setObjectName(u"label_116")

        self.gridLayout_LinearSettingsWidget.addWidget(self.label_116, 6, 0, 1, 3)

        self.label_122 = QLabel(self.bodyFrame_LinearSettingsWidget)
        self.label_122.setObjectName(u"label_122")

        self.gridLayout_LinearSettingsWidget.addWidget(self.label_122, 7, 0, 1, 3)


        self.outerGrid_LinearSettingsWidget.addWidget(self.bodyFrame_LinearSettingsWidget, 2, 0, 1, 1)

        self.hspacer_LinearSettingsWidget = QSpacerItem(40, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.outerGrid_LinearSettingsWidget.addItem(self.hspacer_LinearSettingsWidget, 2, 1, 1, 1)

        self.vspacer_LinearSettingsWidget = QSpacerItem(20, 40, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding)

        self.outerGrid_LinearSettingsWidget.addItem(self.vspacer_LinearSettingsWidget, 3, 0, 1, 1)


        self.retranslateUi(LinearSettingsWidget)

        QMetaObject.connectSlotsByName(LinearSettingsWidget)
    # setupUi

    def retranslateUi(self, LinearSettingsWidget):
        self.headerIcon_LinearSettingsWidget.setText("")
        self.headerTitle_LinearSettingsWidget.setText(QCoreApplication.translate("LinearSettingsWidget", u"Linear / PTDF", None))
        self.label_124.setText("")
#if QT_CONFIG(tooltip)
        self.ptdf_correct_nonsense_values_checkBox.setToolTip(QCoreApplication.translate("LinearSettingsWidget", u"<html><head/><body><p>Theoretically PTDF and LODF values should be in the range (-1, 1)<br/>However, this is not true in general for any grid due to the existence of antennas.<br/>With this option the values are truncated to the range (-1, 1)</p></body></html>", None))
#endif // QT_CONFIG(tooltip)
        self.ptdf_correct_nonsense_values_checkBox.setText(QCoreApplication.translate("LinearSettingsWidget", u"Correct nonsense values", None))
#if QT_CONFIG(tooltip)
        self.ptdf_threshold_doubleSpinBox.setToolTip(QCoreApplication.translate("LinearSettingsWidget", u"Threshold under which sensitivities are ignored when the PTDF is converted to sparse", None))
#endif // QT_CONFIG(tooltip)
#if QT_CONFIG(tooltip)
        self.ptdf_distributed_slack_checkBox.setToolTip(QCoreApplication.translate("LinearSettingsWidget", u"<html><head/><body><p>With this option, the PTDF is computed such that the slack effects are distributed</p></body></html>", None))
#endif // QT_CONFIG(tooltip)
        self.ptdf_distributed_slack_checkBox.setText(QCoreApplication.translate("LinearSettingsWidget", u"Distributed slack", None))
#if QT_CONFIG(tooltip)
        self.lodf_threshold_doubleSpinBox.setToolTip(QCoreApplication.translate("LinearSettingsWidget", u"Threshold under which sensitivities are ignored when the LODF is converted to sparse", None))
#endif // QT_CONFIG(tooltip)
#if QT_CONFIG(tooltip)
        self.ptdf_use_jacobian_checkBox.setToolTip(QCoreApplication.translate("LinearSettingsWidget", u"<html><head/><body><p>If checked, the PTDF will be computed using the Jacobian matricex instead of the Susceptance matrices, hence taking into account the initial voltage</p></body></html>", None))
#endif // QT_CONFIG(tooltip)
        self.ptdf_use_jacobian_checkBox.setText(QCoreApplication.translate("LinearSettingsWidget", u"Use Jacobian based PTDF", None))
        self.label_116.setText(QCoreApplication.translate("LinearSettingsWidget", u"PTDF threshold", None))
        self.label_122.setText(QCoreApplication.translate("LinearSettingsWidget", u"LODF threshold", None))
        pass
    # retranslateUi


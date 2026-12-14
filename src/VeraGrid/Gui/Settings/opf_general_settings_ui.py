# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'opf_general_settings_ui.ui'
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

class Ui_OpfGeneralSettingsWidget(object):
    def setupUi(self, OpfGeneralSettingsWidget):
        if not OpfGeneralSettingsWidget.objectName():
            OpfGeneralSettingsWidget.setObjectName(u"OpfGeneralSettingsWidget")
        self.outerGrid_OpfGeneralSettingsWidget = QGridLayout(OpfGeneralSettingsWidget)
        self.outerGrid_OpfGeneralSettingsWidget.setObjectName(u"outerGrid_OpfGeneralSettingsWidget")
        self.outerGrid_OpfGeneralSettingsWidget.setContentsMargins(9, 9, 9, 9)
        self.headerFrame_OpfGeneralSettingsWidget = QFrame(OpfGeneralSettingsWidget)
        self.headerFrame_OpfGeneralSettingsWidget.setObjectName(u"headerFrame_OpfGeneralSettingsWidget")
        self.headerFrame_OpfGeneralSettingsWidget.setFrameShape(QFrame.Shape.NoFrame)
        self.headerFrame_OpfGeneralSettingsWidget.setFrameShadow(QFrame.Shadow.Raised)
        self.headerLayout_OpfGeneralSettingsWidget = QHBoxLayout(self.headerFrame_OpfGeneralSettingsWidget)
        self.headerLayout_OpfGeneralSettingsWidget.setObjectName(u"headerLayout_OpfGeneralSettingsWidget")
        self.headerLayout_OpfGeneralSettingsWidget.setContentsMargins(0, 0, 0, 0)
        self.headerIcon_OpfGeneralSettingsWidget = QLabel(self.headerFrame_OpfGeneralSettingsWidget)
        self.headerIcon_OpfGeneralSettingsWidget.setObjectName(u"headerIcon_OpfGeneralSettingsWidget")
        self.headerIcon_OpfGeneralSettingsWidget.setMinimumSize(QSize(24, 24))
        self.headerIcon_OpfGeneralSettingsWidget.setMaximumSize(QSize(24, 24))
        self.headerIcon_OpfGeneralSettingsWidget.setPixmap(QPixmap(u":/Icons/icons/dcopf.png"))
        self.headerIcon_OpfGeneralSettingsWidget.setScaledContents(False)

        self.headerLayout_OpfGeneralSettingsWidget.addWidget(self.headerIcon_OpfGeneralSettingsWidget)

        self.headerTitle_OpfGeneralSettingsWidget = QLabel(self.headerFrame_OpfGeneralSettingsWidget)
        self.headerTitle_OpfGeneralSettingsWidget.setObjectName(u"headerTitle_OpfGeneralSettingsWidget")
        palette = QPalette()
        brush = QBrush(QColor(85, 87, 83, 255))
        brush.setStyle(Qt.BrushStyle.SolidPattern)
        palette.setBrush(QPalette.ColorGroup.Active, QPalette.ColorRole.WindowText, brush)
        palette.setBrush(QPalette.ColorGroup.Inactive, QPalette.ColorRole.WindowText, brush)
        brush1 = QBrush(QColor(190, 190, 190, 255))
        brush1.setStyle(Qt.BrushStyle.SolidPattern)
        palette.setBrush(QPalette.ColorGroup.Disabled, QPalette.ColorRole.WindowText, brush1)
        self.headerTitle_OpfGeneralSettingsWidget.setPalette(palette)
        font = QFont()
        font.setPointSize(16)
        self.headerTitle_OpfGeneralSettingsWidget.setFont(font)

        self.headerLayout_OpfGeneralSettingsWidget.addWidget(self.headerTitle_OpfGeneralSettingsWidget)


        self.outerGrid_OpfGeneralSettingsWidget.addWidget(self.headerFrame_OpfGeneralSettingsWidget, 0, 0, 1, 1)

        self.headerLine_OpfGeneralSettingsWidget = QFrame(OpfGeneralSettingsWidget)
        self.headerLine_OpfGeneralSettingsWidget.setObjectName(u"headerLine_OpfGeneralSettingsWidget")
        palette1 = QPalette()
        brush2 = QBrush(QColor(186, 189, 182, 255))
        brush2.setStyle(Qt.BrushStyle.SolidPattern)
        palette1.setBrush(QPalette.ColorGroup.Active, QPalette.ColorRole.WindowText, brush2)
        palette1.setBrush(QPalette.ColorGroup.Inactive, QPalette.ColorRole.WindowText, brush2)
        palette1.setBrush(QPalette.ColorGroup.Disabled, QPalette.ColorRole.WindowText, brush1)
        self.headerLine_OpfGeneralSettingsWidget.setPalette(palette1)
        self.headerLine_OpfGeneralSettingsWidget.setFrameShadow(QFrame.Shadow.Plain)
        self.headerLine_OpfGeneralSettingsWidget.setLineWidth(4)
        self.headerLine_OpfGeneralSettingsWidget.setFrameShape(QFrame.Shape.HLine)

        self.outerGrid_OpfGeneralSettingsWidget.addWidget(self.headerLine_OpfGeneralSettingsWidget, 1, 0, 1, 1)

        self.bodyFrame_OpfGeneralSettingsWidget = QFrame(OpfGeneralSettingsWidget)
        self.bodyFrame_OpfGeneralSettingsWidget.setObjectName(u"bodyFrame_OpfGeneralSettingsWidget")
        self.bodyFrame_OpfGeneralSettingsWidget.setFrameShape(QFrame.Shape.NoFrame)
        self.bodyFrame_OpfGeneralSettingsWidget.setFrameShadow(QFrame.Shadow.Raised)
        self.vlayout_OpfGeneralSettingsWidget = QGridLayout(self.bodyFrame_OpfGeneralSettingsWidget)
        self.vlayout_OpfGeneralSettingsWidget.setObjectName(u"vlayout_OpfGeneralSettingsWidget")
        self.vlayout_OpfGeneralSettingsWidget.setContentsMargins(0, 0, 0, 0)
        self.groupBox_2 = QFrame(self.bodyFrame_OpfGeneralSettingsWidget)
        self.groupBox_2.setObjectName(u"groupBox_2")
        font1 = QFont()
        font1.setPointSize(12)
        font1.setBold(False)
        self.groupBox_2.setFont(font1)
        self.groupBox_2.setFrameShape(QFrame.Shape.NoFrame)
        self.groupBox_2.setFrameShadow(QFrame.Shadow.Raised)
        self.gridLayout_26 = QGridLayout(self.groupBox_2)
        self.gridLayout_26.setObjectName(u"gridLayout_26")
        self.gridLayout_26.setContentsMargins(0, 0, 0, 0)
        self.ips_verbose_spinBox = QSpinBox(self.groupBox_2)
        self.ips_verbose_spinBox.setObjectName(u"ips_verbose_spinBox")
        font2 = QFont()
        font2.setPointSize(10)
        font2.setBold(False)
        self.ips_verbose_spinBox.setFont(font2)

        self.gridLayout_26.addWidget(self.ips_verbose_spinBox, 1, 1, 1, 1)

        self.skipOpfGenerationLimitsCheckBox = QCheckBox(self.groupBox_2)
        self.skipOpfGenerationLimitsCheckBox.setObjectName(u"skipOpfGenerationLimitsCheckBox")
        self.skipOpfGenerationLimitsCheckBox.setFont(font2)

        self.gridLayout_26.addWidget(self.skipOpfGenerationLimitsCheckBox, 3, 0, 1, 2)

        self.label_128 = QLabel(self.groupBox_2)
        self.label_128.setObjectName(u"label_128")
        self.label_128.setFont(font2)

        self.gridLayout_26.addWidget(self.label_128, 1, 0, 1, 1)

        self.label_133 = QLabel(self.groupBox_2)
        self.label_133.setObjectName(u"label_133")

        self.gridLayout_26.addWidget(self.label_133, 2, 0, 1, 1)

        self.lpf_solver_comboBox = QComboBox(self.groupBox_2)
        self.lpf_solver_comboBox.setObjectName(u"lpf_solver_comboBox")
        self.lpf_solver_comboBox.setFont(font2)

        self.gridLayout_26.addWidget(self.lpf_solver_comboBox, 0, 1, 1, 1)

        self.label_42 = QLabel(self.groupBox_2)
        self.label_42.setObjectName(u"label_42")
        self.label_42.setFont(font2)

        self.gridLayout_26.addWidget(self.label_42, 0, 0, 1, 1)

        self.addOptimalPowerFlowReportCheckBox = QCheckBox(self.groupBox_2)
        self.addOptimalPowerFlowReportCheckBox.setObjectName(u"addOptimalPowerFlowReportCheckBox")
        self.addOptimalPowerFlowReportCheckBox.setFont(font2)

        self.gridLayout_26.addWidget(self.addOptimalPowerFlowReportCheckBox, 5, 0, 1, 2)

        self.verticalSpacer_5 = QSpacerItem(20, 40, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding)

        self.gridLayout_26.addItem(self.verticalSpacer_5, 6, 0, 1, 1)


        self.vlayout_OpfGeneralSettingsWidget.addWidget(self.groupBox_2, 0, 0, 1, 1)


        self.outerGrid_OpfGeneralSettingsWidget.addWidget(self.bodyFrame_OpfGeneralSettingsWidget, 2, 0, 1, 1)

        self.hspacer_OpfGeneralSettingsWidget = QSpacerItem(40, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.outerGrid_OpfGeneralSettingsWidget.addItem(self.hspacer_OpfGeneralSettingsWidget, 2, 1, 1, 1)

        self.vspacer_OpfGeneralSettingsWidget = QSpacerItem(20, 40, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding)

        self.outerGrid_OpfGeneralSettingsWidget.addItem(self.vspacer_OpfGeneralSettingsWidget, 3, 0, 1, 1)


        self.retranslateUi(OpfGeneralSettingsWidget)

        QMetaObject.connectSlotsByName(OpfGeneralSettingsWidget)
    # setupUi

    def retranslateUi(self, OpfGeneralSettingsWidget):
        self.headerIcon_OpfGeneralSettingsWidget.setText("")
        self.headerTitle_OpfGeneralSettingsWidget.setText(QCoreApplication.translate("OpfGeneralSettingsWidget", u"OPF General", None))
#if QT_CONFIG(tooltip)
        self.ips_verbose_spinBox.setToolTip(QCoreApplication.translate("OpfGeneralSettingsWidget", u"Verbosity level", None))
#endif // QT_CONFIG(tooltip)
        self.skipOpfGenerationLimitsCheckBox.setText(QCoreApplication.translate("OpfGeneralSettingsWidget", u"Skip generation limits", None))
        self.label_128.setText(QCoreApplication.translate("OpfGeneralSettingsWidget", u"Verbose", None))
        self.label_133.setText("")
#if QT_CONFIG(tooltip)
        self.lpf_solver_comboBox.setToolTip(QCoreApplication.translate("OpfGeneralSettingsWidget", u"Choose the optimal power flow method", None))
#endif // QT_CONFIG(tooltip)
        self.label_42.setText(QCoreApplication.translate("OpfGeneralSettingsWidget", u"Method", None))
#if QT_CONFIG(tooltip)
        self.addOptimalPowerFlowReportCheckBox.setToolTip(QCoreApplication.translate("OpfGeneralSettingsWidget", u"Add a results report in the logs", None))
#endif // QT_CONFIG(tooltip)
        self.addOptimalPowerFlowReportCheckBox.setText(QCoreApplication.translate("OpfGeneralSettingsWidget", u"Add report", None))
        pass
    # retranslateUi


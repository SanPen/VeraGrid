# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'stochastic_settings_ui.ui'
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
from PySide6.QtWidgets import (QApplication, QComboBox, QFrame, QGridLayout,
    QLabel, QSizePolicy, QSpacerItem, QSpinBox,
    QWidget)
from VeraGrid.Gui.Icons.icons_rc import *

class Ui_StochasticSettingsWidget(object):
    def setupUi(self, StochasticSettingsWidget):
        if not StochasticSettingsWidget.objectName():
            StochasticSettingsWidget.setObjectName(u"StochasticSettingsWidget")
        self.gridLayout_StochasticSettingsWidget = QGridLayout(StochasticSettingsWidget)
        self.gridLayout_StochasticSettingsWidget.setObjectName(u"gridLayout_StochasticSettingsWidget")
        self.gridLayout_StochasticSettingsWidget.setContentsMargins(9, 9, 9, 9)
        self.label_75 = QLabel(StochasticSettingsWidget)
        self.label_75.setObjectName(u"label_75")
        self.label_75.setMinimumSize(QSize(24, 24))
        self.label_75.setMaximumSize(QSize(24, 24))
        self.label_75.setPixmap(QPixmap(u":/Icons/icons/stochastic_power_flow.png"))
        self.label_75.setScaledContents(False)

        self.gridLayout_StochasticSettingsWidget.addWidget(self.label_75, 0, 0, 1, 1)

        self.max_iterations_stochastic_spinBox = QSpinBox(StochasticSettingsWidget)
        self.max_iterations_stochastic_spinBox.setObjectName(u"max_iterations_stochastic_spinBox")
        self.max_iterations_stochastic_spinBox.setMinimum(10)
        self.max_iterations_stochastic_spinBox.setMaximum(99999999)
        self.max_iterations_stochastic_spinBox.setValue(1000)

        self.gridLayout_StochasticSettingsWidget.addWidget(self.max_iterations_stochastic_spinBox, 6, 2, 1, 1)

        self.line_4 = QFrame(StochasticSettingsWidget)
        self.line_4.setObjectName(u"line_4")
        palette = QPalette()
        brush = QBrush(QColor(186, 189, 182, 255))
        brush.setStyle(Qt.BrushStyle.SolidPattern)
        palette.setBrush(QPalette.ColorGroup.Active, QPalette.ColorRole.WindowText, brush)
        palette.setBrush(QPalette.ColorGroup.Inactive, QPalette.ColorRole.WindowText, brush)
        brush1 = QBrush(QColor(190, 190, 190, 255))
        brush1.setStyle(Qt.BrushStyle.SolidPattern)
        palette.setBrush(QPalette.ColorGroup.Disabled, QPalette.ColorRole.WindowText, brush1)
        self.line_4.setPalette(palette)
        self.line_4.setFrameShadow(QFrame.Shadow.Plain)
        self.line_4.setLineWidth(4)
        self.line_4.setFrameShape(QFrame.Shape.HLine)

        self.gridLayout_StochasticSettingsWidget.addWidget(self.line_4, 1, 0, 1, 3)

        self.label_138 = QLabel(StochasticSettingsWidget)
        self.label_138.setObjectName(u"label_138")

        self.gridLayout_StochasticSettingsWidget.addWidget(self.label_138, 7, 0, 1, 3)

        self.label_47 = QLabel(StochasticSettingsWidget)
        self.label_47.setObjectName(u"label_47")
        palette1 = QPalette()
        brush2 = QBrush(QColor(85, 87, 83, 255))
        brush2.setStyle(Qt.BrushStyle.SolidPattern)
        palette1.setBrush(QPalette.ColorGroup.Active, QPalette.ColorRole.WindowText, brush2)
        palette1.setBrush(QPalette.ColorGroup.Inactive, QPalette.ColorRole.WindowText, brush2)
        palette1.setBrush(QPalette.ColorGroup.Disabled, QPalette.ColorRole.WindowText, brush1)
        self.label_47.setPalette(palette1)
        font = QFont()
        font.setPointSize(16)
        self.label_47.setFont(font)
        self.label_47.setAlignment(Qt.AlignmentFlag.AlignBottom|Qt.AlignmentFlag.AlignLeading|Qt.AlignmentFlag.AlignLeft)

        self.gridLayout_StochasticSettingsWidget.addWidget(self.label_47, 0, 1, 1, 2)

        self.label_12 = QLabel(StochasticSettingsWidget)
        self.label_12.setObjectName(u"label_12")

        self.gridLayout_StochasticSettingsWidget.addWidget(self.label_12, 5, 0, 1, 2)

        self.label_13 = QLabel(StochasticSettingsWidget)
        self.label_13.setObjectName(u"label_13")

        self.gridLayout_StochasticSettingsWidget.addWidget(self.label_13, 6, 0, 1, 2)

        self.stochastic_pf_method_comboBox = QComboBox(StochasticSettingsWidget)
        self.stochastic_pf_method_comboBox.setObjectName(u"stochastic_pf_method_comboBox")

        self.gridLayout_StochasticSettingsWidget.addWidget(self.stochastic_pf_method_comboBox, 3, 2, 1, 1)

        self.tolerance_stochastic_spinBox = QSpinBox(StochasticSettingsWidget)
        self.tolerance_stochastic_spinBox.setObjectName(u"tolerance_stochastic_spinBox")
        self.tolerance_stochastic_spinBox.setMinimum(1)
        self.tolerance_stochastic_spinBox.setMaximum(20)
        self.tolerance_stochastic_spinBox.setValue(4)

        self.gridLayout_StochasticSettingsWidget.addWidget(self.tolerance_stochastic_spinBox, 5, 2, 1, 1)

        self.label_55 = QLabel(StochasticSettingsWidget)
        self.label_55.setObjectName(u"label_55")

        self.gridLayout_StochasticSettingsWidget.addWidget(self.label_55, 3, 0, 1, 2)

        self.vspacer_StochasticSettingsWidget = QSpacerItem(20, 40, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding)

        self.gridLayout_StochasticSettingsWidget.addItem(self.vspacer_StochasticSettingsWidget, 8, 0, 1, 1)

        self.hspacer_StochasticSettingsWidget = QSpacerItem(40, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.gridLayout_StochasticSettingsWidget.addItem(self.hspacer_StochasticSettingsWidget, 0, 3, 1, 1)


        self.retranslateUi(StochasticSettingsWidget)

        QMetaObject.connectSlotsByName(StochasticSettingsWidget)
    # setupUi

    def retranslateUi(self, StochasticSettingsWidget):
        self.label_75.setText("")
#if QT_CONFIG(tooltip)
        self.max_iterations_stochastic_spinBox.setToolTip(QCoreApplication.translate("StochasticSettingsWidget", u"Maximum number of samples", None))
#endif // QT_CONFIG(tooltip)
        self.label_138.setText("")
        self.label_47.setText(QCoreApplication.translate("StochasticSettingsWidget", u"Stochastic power flow", None))
        self.label_12.setText(QCoreApplication.translate("StochasticSettingsWidget", u"Voltage variance", None))
        self.label_13.setText(QCoreApplication.translate("StochasticSettingsWidget", u"Samples", None))
#if QT_CONFIG(tooltip)
        self.stochastic_pf_method_comboBox.setToolTip(QCoreApplication.translate("StochasticSettingsWidget", u"Stochastic power flow method", None))
#endif // QT_CONFIG(tooltip)
#if QT_CONFIG(tooltip)
        self.tolerance_stochastic_spinBox.setToolTip(QCoreApplication.translate("StochasticSettingsWidget", u"Monte Carlo variance until stop", None))
#endif // QT_CONFIG(tooltip)
        self.tolerance_stochastic_spinBox.setPrefix(QCoreApplication.translate("StochasticSettingsWidget", u"1e-", None))
        self.label_55.setText(QCoreApplication.translate("StochasticSettingsWidget", u"Method", None))
        pass
    # retranslateUi


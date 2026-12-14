# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'investments_settings_ui.ui'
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

class Ui_InvestmentsSettingsWidget(object):
    def setupUi(self, InvestmentsSettingsWidget):
        if not InvestmentsSettingsWidget.objectName():
            InvestmentsSettingsWidget.setObjectName(u"InvestmentsSettingsWidget")
        InvestmentsSettingsWidget.resize(491, 283)
        self.gridLayout_InvestmentsSettingsWidget = QGridLayout(InvestmentsSettingsWidget)
        self.gridLayout_InvestmentsSettingsWidget.setObjectName(u"gridLayout_InvestmentsSettingsWidget")
        self.gridLayout_InvestmentsSettingsWidget.setContentsMargins(9, 9, 9, 9)
        self.label_3 = QLabel(InvestmentsSettingsWidget)
        self.label_3.setObjectName(u"label_3")

        self.gridLayout_InvestmentsSettingsWidget.addWidget(self.label_3, 3, 0, 1, 2)

        self.investment_evaluation_objfunc_ComboBox = QComboBox(InvestmentsSettingsWidget)
        self.investment_evaluation_objfunc_ComboBox.setObjectName(u"investment_evaluation_objfunc_ComboBox")

        self.gridLayout_InvestmentsSettingsWidget.addWidget(self.investment_evaluation_objfunc_ComboBox, 5, 2, 1, 1)

        self.investment_evaluation_method_ComboBox = QComboBox(InvestmentsSettingsWidget)
        self.investment_evaluation_method_ComboBox.setObjectName(u"investment_evaluation_method_ComboBox")

        self.gridLayout_InvestmentsSettingsWidget.addWidget(self.investment_evaluation_method_ComboBox, 3, 2, 1, 1)

        self.firmCapacityShareSpinBox = QSpinBox(InvestmentsSettingsWidget)
        self.firmCapacityShareSpinBox.setObjectName(u"firmCapacityShareSpinBox")
        self.firmCapacityShareSpinBox.setMinimum(0)
        self.firmCapacityShareSpinBox.setMaximum(100)
        self.firmCapacityShareSpinBox.setValue(20)

        self.gridLayout_InvestmentsSettingsWidget.addWidget(self.firmCapacityShareSpinBox, 6, 2, 1, 1)

        self.label_159 = QLabel(InvestmentsSettingsWidget)
        self.label_159.setObjectName(u"label_159")

        self.gridLayout_InvestmentsSettingsWidget.addWidget(self.label_159, 6, 0, 1, 2)

        self.max_investments_evluation_number_spinBox = QSpinBox(InvestmentsSettingsWidget)
        self.max_investments_evluation_number_spinBox.setObjectName(u"max_investments_evluation_number_spinBox")
        self.max_investments_evluation_number_spinBox.setMinimum(1)
        self.max_investments_evluation_number_spinBox.setMaximum(999999999)
        self.max_investments_evluation_number_spinBox.setValue(4)

        self.gridLayout_InvestmentsSettingsWidget.addWidget(self.max_investments_evluation_number_spinBox, 2, 2, 1, 1)

        self.line_30 = QFrame(InvestmentsSettingsWidget)
        self.line_30.setObjectName(u"line_30")
        palette = QPalette()
        brush = QBrush(QColor(186, 189, 182, 255))
        brush.setStyle(Qt.BrushStyle.SolidPattern)
        palette.setBrush(QPalette.ColorGroup.Active, QPalette.ColorRole.WindowText, brush)
        palette.setBrush(QPalette.ColorGroup.Inactive, QPalette.ColorRole.WindowText, brush)
        brush1 = QBrush(QColor(190, 190, 190, 255))
        brush1.setStyle(Qt.BrushStyle.SolidPattern)
        palette.setBrush(QPalette.ColorGroup.Disabled, QPalette.ColorRole.WindowText, brush1)
        self.line_30.setPalette(palette)
        self.line_30.setFrameShadow(QFrame.Shadow.Plain)
        self.line_30.setLineWidth(4)
        self.line_30.setFrameShape(QFrame.Shape.HLine)

        self.gridLayout_InvestmentsSettingsWidget.addWidget(self.line_30, 1, 0, 1, 3)

        self.vspacer_InvestmentsSettingsWidget = QSpacerItem(20, 40, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding)

        self.gridLayout_InvestmentsSettingsWidget.addItem(self.vspacer_InvestmentsSettingsWidget, 7, 0, 1, 1)

        self.label_51 = QLabel(InvestmentsSettingsWidget)
        self.label_51.setObjectName(u"label_51")

        self.gridLayout_InvestmentsSettingsWidget.addWidget(self.label_51, 2, 0, 1, 2)

        self.label_153 = QLabel(InvestmentsSettingsWidget)
        self.label_153.setObjectName(u"label_153")

        self.gridLayout_InvestmentsSettingsWidget.addWidget(self.label_153, 5, 0, 1, 2)

        self.hspacer_InvestmentsSettingsWidget = QSpacerItem(40, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.gridLayout_InvestmentsSettingsWidget.addItem(self.hspacer_InvestmentsSettingsWidget, 2, 3, 1, 1)

        self.label_121 = QLabel(InvestmentsSettingsWidget)
        self.label_121.setObjectName(u"label_121")
        palette1 = QPalette()
        brush2 = QBrush(QColor(85, 87, 83, 255))
        brush2.setStyle(Qt.BrushStyle.SolidPattern)
        palette1.setBrush(QPalette.ColorGroup.Active, QPalette.ColorRole.WindowText, brush2)
        palette1.setBrush(QPalette.ColorGroup.Inactive, QPalette.ColorRole.WindowText, brush2)
        palette1.setBrush(QPalette.ColorGroup.Disabled, QPalette.ColorRole.WindowText, brush1)
        self.label_121.setPalette(palette1)
        font = QFont()
        font.setPointSize(16)
        self.label_121.setFont(font)
        self.label_121.setAlignment(Qt.AlignmentFlag.AlignBottom|Qt.AlignmentFlag.AlignLeading|Qt.AlignmentFlag.AlignLeft)

        self.gridLayout_InvestmentsSettingsWidget.addWidget(self.label_121, 0, 1, 1, 2)

        self.label_120 = QLabel(InvestmentsSettingsWidget)
        self.label_120.setObjectName(u"label_120")
        self.label_120.setMinimumSize(QSize(24, 24))
        self.label_120.setMaximumSize(QSize(24, 24))
        self.label_120.setPixmap(QPixmap(u":/Icons/icons/expansion_planning.png"))
        self.label_120.setScaledContents(False)

        self.gridLayout_InvestmentsSettingsWidget.addWidget(self.label_120, 0, 0, 1, 1)


        self.retranslateUi(InvestmentsSettingsWidget)

        QMetaObject.connectSlotsByName(InvestmentsSettingsWidget)
    # setupUi

    def retranslateUi(self, InvestmentsSettingsWidget):
        self.label_3.setText(QCoreApplication.translate("InvestmentsSettingsWidget", u"Method", None))
#if QT_CONFIG(tooltip)
        self.investment_evaluation_method_ComboBox.setToolTip(QCoreApplication.translate("InvestmentsSettingsWidget", u"Select the investment evaluation method", None))
#endif // QT_CONFIG(tooltip)
#if QT_CONFIG(tooltip)
        self.firmCapacityShareSpinBox.setToolTip(QCoreApplication.translate("InvestmentsSettingsWidget", u"In adequecy and simple dispatch indicated the minimum share of total firm capacity of the system to be in desirable, less is penalized", None))
#endif // QT_CONFIG(tooltip)
        self.firmCapacityShareSpinBox.setSuffix(QCoreApplication.translate("InvestmentsSettingsWidget", u" %", None))
        self.label_159.setText(QCoreApplication.translate("InvestmentsSettingsWidget", u"Minimum form capacity", None))
#if QT_CONFIG(tooltip)
        self.max_investments_evluation_number_spinBox.setToolTip(QCoreApplication.translate("InvestmentsSettingsWidget", u"Number of maximum evaluations for the optimization methods", None))
#endif // QT_CONFIG(tooltip)
        self.max_investments_evluation_number_spinBox.setSuffix(QCoreApplication.translate("InvestmentsSettingsWidget", u" x number of investments", None))
        self.label_51.setText(QCoreApplication.translate("InvestmentsSettingsWidget", u"Maximum evaluations", None))
        self.label_153.setText(QCoreApplication.translate("InvestmentsSettingsWidget", u"Objective function", None))
        self.label_121.setText(QCoreApplication.translate("InvestmentsSettingsWidget", u"Investment evaluation", None))
        self.label_120.setText("")
        pass
    # retranslateUi


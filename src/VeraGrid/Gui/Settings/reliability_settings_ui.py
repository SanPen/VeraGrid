# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'reliability_settings_ui.ui'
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

class Ui_ReliabilitySettingsWidget(object):
    def setupUi(self, ReliabilitySettingsWidget):
        if not ReliabilitySettingsWidget.objectName():
            ReliabilitySettingsWidget.setObjectName(u"ReliabilitySettingsWidget")
        self.gridLayout_ReliabilitySettingsWidget = QGridLayout(ReliabilitySettingsWidget)
        self.gridLayout_ReliabilitySettingsWidget.setObjectName(u"gridLayout_ReliabilitySettingsWidget")
        self.gridLayout_ReliabilitySettingsWidget.setContentsMargins(9, 9, 9, 9)
        self.reliability_method_comboBox = QComboBox(ReliabilitySettingsWidget)
        self.reliability_method_comboBox.setObjectName(u"reliability_method_comboBox")

        self.gridLayout_ReliabilitySettingsWidget.addWidget(self.reliability_method_comboBox, 2, 2, 1, 1)

        self.label_100 = QLabel(ReliabilitySettingsWidget)
        self.label_100.setObjectName(u"label_100")
        palette = QPalette()
        brush = QBrush(QColor(85, 87, 83, 255))
        brush.setStyle(Qt.BrushStyle.SolidPattern)
        palette.setBrush(QPalette.ColorGroup.Active, QPalette.ColorRole.WindowText, brush)
        palette.setBrush(QPalette.ColorGroup.Inactive, QPalette.ColorRole.WindowText, brush)
        brush1 = QBrush(QColor(190, 190, 190, 255))
        brush1.setStyle(Qt.BrushStyle.SolidPattern)
        palette.setBrush(QPalette.ColorGroup.Disabled, QPalette.ColorRole.WindowText, brush1)
        self.label_100.setPalette(palette)
        font = QFont()
        font.setPointSize(16)
        self.label_100.setFont(font)
        self.label_100.setAlignment(Qt.AlignmentFlag.AlignBottom|Qt.AlignmentFlag.AlignLeading|Qt.AlignmentFlag.AlignLeft)

        self.gridLayout_ReliabilitySettingsWidget.addWidget(self.label_100, 0, 1, 1, 2)

        self.label_157 = QLabel(ReliabilitySettingsWidget)
        self.label_157.setObjectName(u"label_157")

        self.gridLayout_ReliabilitySettingsWidget.addWidget(self.label_157, 3, 0, 1, 2)

        self.line_6 = QFrame(ReliabilitySettingsWidget)
        self.line_6.setObjectName(u"line_6")
        palette1 = QPalette()
        brush2 = QBrush(QColor(186, 189, 182, 255))
        brush2.setStyle(Qt.BrushStyle.SolidPattern)
        palette1.setBrush(QPalette.ColorGroup.Active, QPalette.ColorRole.WindowText, brush2)
        palette1.setBrush(QPalette.ColorGroup.Inactive, QPalette.ColorRole.WindowText, brush2)
        palette1.setBrush(QPalette.ColorGroup.Disabled, QPalette.ColorRole.WindowText, brush1)
        self.line_6.setPalette(palette1)
        self.line_6.setFrameShadow(QFrame.Shadow.Plain)
        self.line_6.setLineWidth(4)
        self.line_6.setFrameShape(QFrame.Shape.HLine)

        self.gridLayout_ReliabilitySettingsWidget.addWidget(self.line_6, 1, 0, 1, 3)

        self.label_99 = QLabel(ReliabilitySettingsWidget)
        self.label_99.setObjectName(u"label_99")
        self.label_99.setMinimumSize(QSize(24, 24))
        self.label_99.setMaximumSize(QSize(24, 24))
        self.label_99.setPixmap(QPixmap(u":/Icons/icons/reliability.png"))
        self.label_99.setScaledContents(False)

        self.gridLayout_ReliabilitySettingsWidget.addWidget(self.label_99, 0, 0, 1, 1)

        self.max_iterations_reliability_spinBox = QSpinBox(ReliabilitySettingsWidget)
        self.max_iterations_reliability_spinBox.setObjectName(u"max_iterations_reliability_spinBox")
        self.max_iterations_reliability_spinBox.setMinimum(10)
        self.max_iterations_reliability_spinBox.setMaximum(99999999)
        self.max_iterations_reliability_spinBox.setValue(1000)

        self.gridLayout_ReliabilitySettingsWidget.addWidget(self.max_iterations_reliability_spinBox, 3, 2, 1, 1)

        self.label_158 = QLabel(ReliabilitySettingsWidget)
        self.label_158.setObjectName(u"label_158")

        self.gridLayout_ReliabilitySettingsWidget.addWidget(self.label_158, 2, 0, 1, 2)

        self.vspacer_ReliabilitySettingsWidget = QSpacerItem(20, 40, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding)

        self.gridLayout_ReliabilitySettingsWidget.addItem(self.vspacer_ReliabilitySettingsWidget, 4, 0, 1, 1)

        self.hspacer_ReliabilitySettingsWidget = QSpacerItem(40, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.gridLayout_ReliabilitySettingsWidget.addItem(self.hspacer_ReliabilitySettingsWidget, 0, 3, 1, 1)


        self.retranslateUi(ReliabilitySettingsWidget)

        QMetaObject.connectSlotsByName(ReliabilitySettingsWidget)
    # setupUi

    def retranslateUi(self, ReliabilitySettingsWidget):
#if QT_CONFIG(tooltip)
        self.reliability_method_comboBox.setToolTip(QCoreApplication.translate("ReliabilitySettingsWidget", u"Reliability evaluation method", None))
#endif // QT_CONFIG(tooltip)
        self.label_100.setText(QCoreApplication.translate("ReliabilitySettingsWidget", u"Reliability", None))
        self.label_157.setText(QCoreApplication.translate("ReliabilitySettingsWidget", u"Samples", None))
        self.label_99.setText("")
#if QT_CONFIG(tooltip)
        self.max_iterations_reliability_spinBox.setToolTip(QCoreApplication.translate("ReliabilitySettingsWidget", u"Maximum number of Monte Carlo samples", None))
#endif // QT_CONFIG(tooltip)
        self.label_158.setText(QCoreApplication.translate("ReliabilitySettingsWidget", u"Method", None))
        pass
    # retranslateUi


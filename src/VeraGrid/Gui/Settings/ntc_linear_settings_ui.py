# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'ntc_linear_settings_ui.ui'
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

class Ui_NtcLinearSettingsWidget(object):
    def setupUi(self, NtcLinearSettingsWidget):
        if not NtcLinearSettingsWidget.objectName():
            NtcLinearSettingsWidget.setObjectName(u"NtcLinearSettingsWidget")
        self.outerGrid_NtcLinearSettingsWidget = QGridLayout(NtcLinearSettingsWidget)
        self.outerGrid_NtcLinearSettingsWidget.setObjectName(u"outerGrid_NtcLinearSettingsWidget")
        self.outerGrid_NtcLinearSettingsWidget.setContentsMargins(9, 9, 9, 9)
        self.headerFrame_NtcLinearSettingsWidget = QFrame(NtcLinearSettingsWidget)
        self.headerFrame_NtcLinearSettingsWidget.setObjectName(u"headerFrame_NtcLinearSettingsWidget")
        self.headerFrame_NtcLinearSettingsWidget.setFrameShape(QFrame.Shape.NoFrame)
        self.headerFrame_NtcLinearSettingsWidget.setFrameShadow(QFrame.Shadow.Raised)
        self.headerLayout_NtcLinearSettingsWidget = QHBoxLayout(self.headerFrame_NtcLinearSettingsWidget)
        self.headerLayout_NtcLinearSettingsWidget.setObjectName(u"headerLayout_NtcLinearSettingsWidget")
        self.headerLayout_NtcLinearSettingsWidget.setContentsMargins(0, 0, 0, 0)
        self.headerIcon_NtcLinearSettingsWidget = QLabel(self.headerFrame_NtcLinearSettingsWidget)
        self.headerIcon_NtcLinearSettingsWidget.setObjectName(u"headerIcon_NtcLinearSettingsWidget")
        self.headerIcon_NtcLinearSettingsWidget.setMinimumSize(QSize(24, 24))
        self.headerIcon_NtcLinearSettingsWidget.setMaximumSize(QSize(24, 24))
        self.headerIcon_NtcLinearSettingsWidget.setPixmap(QPixmap(u":/Icons/icons/atc.png"))
        self.headerIcon_NtcLinearSettingsWidget.setScaledContents(False)

        self.headerLayout_NtcLinearSettingsWidget.addWidget(self.headerIcon_NtcLinearSettingsWidget)

        self.headerTitle_NtcLinearSettingsWidget = QLabel(self.headerFrame_NtcLinearSettingsWidget)
        self.headerTitle_NtcLinearSettingsWidget.setObjectName(u"headerTitle_NtcLinearSettingsWidget")
        palette = QPalette()
        brush = QBrush(QColor(85, 87, 83, 255))
        brush.setStyle(Qt.BrushStyle.SolidPattern)
        palette.setBrush(QPalette.ColorGroup.Active, QPalette.ColorRole.WindowText, brush)
        palette.setBrush(QPalette.ColorGroup.Inactive, QPalette.ColorRole.WindowText, brush)
        brush1 = QBrush(QColor(190, 190, 190, 255))
        brush1.setStyle(Qt.BrushStyle.SolidPattern)
        palette.setBrush(QPalette.ColorGroup.Disabled, QPalette.ColorRole.WindowText, brush1)
        self.headerTitle_NtcLinearSettingsWidget.setPalette(palette)
        font = QFont()
        font.setPointSize(16)
        self.headerTitle_NtcLinearSettingsWidget.setFont(font)

        self.headerLayout_NtcLinearSettingsWidget.addWidget(self.headerTitle_NtcLinearSettingsWidget)


        self.outerGrid_NtcLinearSettingsWidget.addWidget(self.headerFrame_NtcLinearSettingsWidget, 0, 0, 1, 1)

        self.headerLine_NtcLinearSettingsWidget = QFrame(NtcLinearSettingsWidget)
        self.headerLine_NtcLinearSettingsWidget.setObjectName(u"headerLine_NtcLinearSettingsWidget")
        palette1 = QPalette()
        brush2 = QBrush(QColor(186, 189, 182, 255))
        brush2.setStyle(Qt.BrushStyle.SolidPattern)
        palette1.setBrush(QPalette.ColorGroup.Active, QPalette.ColorRole.WindowText, brush2)
        palette1.setBrush(QPalette.ColorGroup.Inactive, QPalette.ColorRole.WindowText, brush2)
        palette1.setBrush(QPalette.ColorGroup.Disabled, QPalette.ColorRole.WindowText, brush1)
        self.headerLine_NtcLinearSettingsWidget.setPalette(palette1)
        self.headerLine_NtcLinearSettingsWidget.setFrameShadow(QFrame.Shadow.Plain)
        self.headerLine_NtcLinearSettingsWidget.setLineWidth(4)
        self.headerLine_NtcLinearSettingsWidget.setFrameShape(QFrame.Shape.HLine)

        self.outerGrid_NtcLinearSettingsWidget.addWidget(self.headerLine_NtcLinearSettingsWidget, 1, 0, 1, 1)

        self.bodyFrame_NtcLinearSettingsWidget = QFrame(NtcLinearSettingsWidget)
        self.bodyFrame_NtcLinearSettingsWidget.setObjectName(u"bodyFrame_NtcLinearSettingsWidget")
        self.bodyFrame_NtcLinearSettingsWidget.setFrameShape(QFrame.Shape.NoFrame)
        self.bodyFrame_NtcLinearSettingsWidget.setFrameShadow(QFrame.Shadow.Raised)
        self.vlayout_NtcLinearSettingsWidget = QGridLayout(self.bodyFrame_NtcLinearSettingsWidget)
        self.vlayout_NtcLinearSettingsWidget.setObjectName(u"vlayout_NtcLinearSettingsWidget")
        self.vlayout_NtcLinearSettingsWidget.setContentsMargins(0, 0, 0, 0)
        self.groupBox_6 = QFrame(self.bodyFrame_NtcLinearSettingsWidget)
        self.groupBox_6.setObjectName(u"groupBox_6")
        font1 = QFont()
        font1.setPointSize(12)
        self.groupBox_6.setFont(font1)
        self.groupBox_6.setFrameShape(QFrame.Shape.NoFrame)
        self.groupBox_6.setFrameShadow(QFrame.Shadow.Raised)
        self.gridLayout_29 = QGridLayout(self.groupBox_6)
        self.gridLayout_29.setObjectName(u"gridLayout_29")
        self.gridLayout_29.setContentsMargins(0, 0, 0, 0)
        self.label_62 = QLabel(self.groupBox_6)
        self.label_62.setObjectName(u"label_62")
        font2 = QFont()
        font2.setPointSize(10)
        self.label_62.setFont(font2)

        self.gridLayout_29.addWidget(self.label_62, 0, 0, 1, 1)

        self.n1ConsiderationCheckBox = QCheckBox(self.groupBox_6)
        self.n1ConsiderationCheckBox.setObjectName(u"n1ConsiderationCheckBox")
        self.n1ConsiderationCheckBox.setFont(font2)
        self.n1ConsiderationCheckBox.setChecked(True)

        self.gridLayout_29.addWidget(self.n1ConsiderationCheckBox, 2, 0, 1, 2)

        self.verticalSpacer_24 = QSpacerItem(20, 393, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding)

        self.gridLayout_29.addItem(self.verticalSpacer_24, 4, 0, 1, 1)

        self.atcThresholdSpinBox = QDoubleSpinBox(self.groupBox_6)
        self.atcThresholdSpinBox.setObjectName(u"atcThresholdSpinBox")
        self.atcThresholdSpinBox.setFont(font2)
        self.atcThresholdSpinBox.setDecimals(4)
        self.atcThresholdSpinBox.setMaximum(1.000000000000000)
        self.atcThresholdSpinBox.setSingleStep(0.010000000000000)
        self.atcThresholdSpinBox.setValue(0.050000000000000)

        self.gridLayout_29.addWidget(self.atcThresholdSpinBox, 0, 1, 1, 1)

        self.usePfValuesForAtcCheckBox = QCheckBox(self.groupBox_6)
        self.usePfValuesForAtcCheckBox.setObjectName(u"usePfValuesForAtcCheckBox")
        self.usePfValuesForAtcCheckBox.setFont(font2)

        self.gridLayout_29.addWidget(self.usePfValuesForAtcCheckBox, 3, 0, 1, 1)


        self.vlayout_NtcLinearSettingsWidget.addWidget(self.groupBox_6, 0, 0, 1, 1)


        self.outerGrid_NtcLinearSettingsWidget.addWidget(self.bodyFrame_NtcLinearSettingsWidget, 2, 0, 1, 1)

        self.hspacer_NtcLinearSettingsWidget = QSpacerItem(40, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.outerGrid_NtcLinearSettingsWidget.addItem(self.hspacer_NtcLinearSettingsWidget, 2, 1, 1, 1)

        self.vspacer_NtcLinearSettingsWidget = QSpacerItem(20, 40, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding)

        self.outerGrid_NtcLinearSettingsWidget.addItem(self.vspacer_NtcLinearSettingsWidget, 3, 0, 1, 1)


        self.retranslateUi(NtcLinearSettingsWidget)

        QMetaObject.connectSlotsByName(NtcLinearSettingsWidget)
    # setupUi

    def retranslateUi(self, NtcLinearSettingsWidget):
        self.headerIcon_NtcLinearSettingsWidget.setText("")
        self.headerTitle_NtcLinearSettingsWidget.setText(QCoreApplication.translate("NtcLinearSettingsWidget", u"Linear NTC", None))
        self.label_62.setText(QCoreApplication.translate("NtcLinearSettingsWidget", u"Transfer sensitivity threshold", None))
        self.n1ConsiderationCheckBox.setText(QCoreApplication.translate("NtcLinearSettingsWidget", u"n-1 sensibility consideration", None))
#if QT_CONFIG(tooltip)
        self.atcThresholdSpinBox.setToolTip(QCoreApplication.translate("NtcLinearSettingsWidget", u"Threshold used to discard insensitive branches", None))
#endif // QT_CONFIG(tooltip)
#if QT_CONFIG(tooltip)
        self.usePfValuesForAtcCheckBox.setToolTip(QCoreApplication.translate("NtcLinearSettingsWidget", u"Use existing power flow values for the contingency initialization in the net transfer capacity and contingency simulations", None))
#endif // QT_CONFIG(tooltip)
        self.usePfValuesForAtcCheckBox.setText(QCoreApplication.translate("NtcLinearSettingsWidget", u"Use power flow values for initialization", None))
        pass
    # retranslateUi


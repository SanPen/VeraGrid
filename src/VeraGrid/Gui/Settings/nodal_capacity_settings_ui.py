# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'nodal_capacity_settings_ui.ui'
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
from PySide6.QtWidgets import (QApplication, QComboBox, QDoubleSpinBox, QFrame,
    QGridLayout, QLabel, QSizePolicy, QSpacerItem,
    QWidget)
from VeraGrid.Gui.Icons.icons_rc import *

class Ui_NodalCapacitySettingsWidget(object):
    def setupUi(self, NodalCapacitySettingsWidget):
        if not NodalCapacitySettingsWidget.objectName():
            NodalCapacitySettingsWidget.setObjectName(u"NodalCapacitySettingsWidget")
        self.gridLayout_16 = QGridLayout(NodalCapacitySettingsWidget)
        self.gridLayout_16.setObjectName(u"gridLayout_16")
        self.gridLayout_16.setContentsMargins(9, 9, 9, 9)
        self.groupBox_7 = QFrame(NodalCapacitySettingsWidget)
        self.groupBox_7.setObjectName(u"groupBox_7")
        font = QFont()
        font.setPointSize(12)
        self.groupBox_7.setFont(font)
        self.groupBox_7.setFrameShape(QFrame.Shape.NoFrame)
        self.groupBox_7.setFrameShadow(QFrame.Shadow.Raised)
        self.gridLayout_12 = QGridLayout(self.groupBox_7)
        self.gridLayout_12.setObjectName(u"gridLayout_12")
        self.gridLayout_12.setContentsMargins(0, 0, 0, 0)
        self.label_143 = QLabel(self.groupBox_7)
        self.label_143.setObjectName(u"label_143")
        font1 = QFont()
        font1.setPointSize(10)
        self.label_143.setFont(font1)

        self.gridLayout_12.addWidget(self.label_143, 3, 0, 1, 1)

        self.nodal_capacity_sense_SpinBox = QDoubleSpinBox(self.groupBox_7)
        self.nodal_capacity_sense_SpinBox.setObjectName(u"nodal_capacity_sense_SpinBox")
        self.nodal_capacity_sense_SpinBox.setFont(font1)
        self.nodal_capacity_sense_SpinBox.setMinimum(-1.000000000000000)
        self.nodal_capacity_sense_SpinBox.setMaximum(1.000000000000000)
        self.nodal_capacity_sense_SpinBox.setValue(1.000000000000000)

        self.gridLayout_12.addWidget(self.nodal_capacity_sense_SpinBox, 3, 1, 1, 1)

        self.label_142 = QLabel(self.groupBox_7)
        self.label_142.setObjectName(u"label_142")
        self.label_142.setFont(font1)

        self.gridLayout_12.addWidget(self.label_142, 0, 0, 1, 1)

        self.nodal_capacity_method_comboBox = QComboBox(self.groupBox_7)
        self.nodal_capacity_method_comboBox.setObjectName(u"nodal_capacity_method_comboBox")
        self.nodal_capacity_method_comboBox.setFont(font1)

        self.gridLayout_12.addWidget(self.nodal_capacity_method_comboBox, 0, 1, 1, 1)

        self.verticalSpacer_6 = QSpacerItem(20, 40, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding)

        self.gridLayout_12.addItem(self.verticalSpacer_6, 4, 0, 1, 1)

        self.label_144 = QLabel(self.groupBox_7)
        self.label_144.setObjectName(u"label_144")

        self.gridLayout_12.addWidget(self.label_144, 2, 0, 1, 1)


        self.gridLayout_16.addWidget(self.groupBox_7, 2, 0, 1, 2)

        self.label_141 = QLabel(NodalCapacitySettingsWidget)
        self.label_141.setObjectName(u"label_141")
        self.label_141.setMinimumSize(QSize(24, 24))
        self.label_141.setMaximumSize(QSize(24, 24))
        self.label_141.setPixmap(QPixmap(u":/Icons/icons/nodal_capacity.png"))
        self.label_141.setScaledContents(False)

        self.gridLayout_16.addWidget(self.label_141, 0, 0, 1, 1)

        self.line_32 = QFrame(NodalCapacitySettingsWidget)
        self.line_32.setObjectName(u"line_32")
        palette = QPalette()
        brush = QBrush(QColor(186, 189, 182, 255))
        brush.setStyle(Qt.BrushStyle.SolidPattern)
        palette.setBrush(QPalette.ColorGroup.Active, QPalette.ColorRole.WindowText, brush)
        palette.setBrush(QPalette.ColorGroup.Inactive, QPalette.ColorRole.WindowText, brush)
        brush1 = QBrush(QColor(190, 190, 190, 255))
        brush1.setStyle(Qt.BrushStyle.SolidPattern)
        palette.setBrush(QPalette.ColorGroup.Disabled, QPalette.ColorRole.WindowText, brush1)
        self.line_32.setPalette(palette)
        self.line_32.setFrameShadow(QFrame.Shadow.Plain)
        self.line_32.setLineWidth(4)
        self.line_32.setFrameShape(QFrame.Shape.HLine)

        self.gridLayout_16.addWidget(self.line_32, 1, 0, 1, 3)

        self.label_140 = QLabel(NodalCapacitySettingsWidget)
        self.label_140.setObjectName(u"label_140")
        palette1 = QPalette()
        brush2 = QBrush(QColor(85, 87, 83, 255))
        brush2.setStyle(Qt.BrushStyle.SolidPattern)
        palette1.setBrush(QPalette.ColorGroup.Active, QPalette.ColorRole.WindowText, brush2)
        palette1.setBrush(QPalette.ColorGroup.Inactive, QPalette.ColorRole.WindowText, brush2)
        palette1.setBrush(QPalette.ColorGroup.Disabled, QPalette.ColorRole.WindowText, brush1)
        self.label_140.setPalette(palette1)
        font2 = QFont()
        font2.setPointSize(16)
        self.label_140.setFont(font2)

        self.gridLayout_16.addWidget(self.label_140, 0, 1, 1, 1)

        self.horizontalSpacer_4 = QSpacerItem(630, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.gridLayout_16.addItem(self.horizontalSpacer_4, 2, 2, 1, 1)

        self.vspacer_NodalCapacitySettingsWidget = QSpacerItem(20, 40, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding)

        self.gridLayout_16.addItem(self.vspacer_NodalCapacitySettingsWidget, 3, 0, 1, 1)


        self.retranslateUi(NodalCapacitySettingsWidget)

        QMetaObject.connectSlotsByName(NodalCapacitySettingsWidget)
    # setupUi

    def retranslateUi(self, NodalCapacitySettingsWidget):
#if QT_CONFIG(tooltip)
        NodalCapacitySettingsWidget.setToolTip(QCoreApplication.translate("NodalCapacitySettingsWidget", u"Nodal capacity hosting options", None))
#endif // QT_CONFIG(tooltip)
#if QT_CONFIG(tooltip)
        self.label_143.setToolTip(QCoreApplication.translate("NodalCapacitySettingsWidget", u"If the sense is positive, the algorithm will assess the maximum generation capacity in the selected nodes. If it is negative it will asses the maximum loading capacity in the selected nodes.", None))
#endif // QT_CONFIG(tooltip)
#if QT_CONFIG(statustip)
        self.label_143.setStatusTip("")
#endif // QT_CONFIG(statustip)
        self.label_143.setText(QCoreApplication.translate("NodalCapacitySettingsWidget", u"Sense", None))
#if QT_CONFIG(tooltip)
        self.nodal_capacity_sense_SpinBox.setToolTip(QCoreApplication.translate("NodalCapacitySettingsWidget", u"If the sense is positive, the algorithm will assess the maximum generation capacity in the selected nodes. If it is negative it will asses the maximum loading capacity in the selected nodes.", None))
#endif // QT_CONFIG(tooltip)
        self.label_142.setText(QCoreApplication.translate("NodalCapacitySettingsWidget", u"Method", None))
#if QT_CONFIG(tooltip)
        self.nodal_capacity_method_comboBox.setToolTip(QCoreApplication.translate("NodalCapacitySettingsWidget", u"Optimization method to use", None))
#endif // QT_CONFIG(tooltip)
#if QT_CONFIG(statustip)
        self.nodal_capacity_method_comboBox.setStatusTip("")
#endif // QT_CONFIG(statustip)
        self.label_144.setText("")
        self.label_141.setText("")
#if QT_CONFIG(tooltip)
        self.label_140.setToolTip(QCoreApplication.translate("NodalCapacitySettingsWidget", u"Select the solver in the OPF tab and the areas in the areas tab", None))
#endif // QT_CONFIG(tooltip)
        self.label_140.setText(QCoreApplication.translate("NodalCapacitySettingsWidget", u"Nodal hosting capacity", None))
    # retranslateUi


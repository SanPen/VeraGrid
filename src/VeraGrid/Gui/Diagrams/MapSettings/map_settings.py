# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'map_settings.ui'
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
from PySide6.QtWidgets import (QApplication, QCheckBox, QDialog,
    QDoubleSpinBox, QHBoxLayout, QLabel, QPushButton,
    QSizePolicy, QVBoxLayout, QWidget)
from VeraGrid.Gui.Icons.icons_rc import *

class Ui_MapSettingsWindow(object):
    def setupUi(self, MapSettingsWindow):
        if not MapSettingsWindow.objectName():
            MapSettingsWindow.setObjectName(u"MapSettingsWindow")
        self.verticalLayout = QVBoxLayout(MapSettingsWindow)
        self.verticalLayout.setObjectName(u"verticalLayout")
        self.redraw_pushButton = QPushButton(MapSettingsWindow)
        self.redraw_pushButton.setObjectName(u"redraw_pushButton")

        self.verticalLayout.addWidget(self.redraw_pushButton)

        self.nodeLabel = QLabel(MapSettingsWindow)
        self.nodeLabel.setObjectName(u"nodeLabel")

        self.verticalLayout.addWidget(self.nodeLabel)

        self.nodeLayout = QHBoxLayout()
        self.nodeLayout.setObjectName(u"nodeLayout")
        self.max_node_size_spinBox = QDoubleSpinBox(MapSettingsWindow)
        self.max_node_size_spinBox.setObjectName(u"max_node_size_spinBox")
        self.max_node_size_spinBox.setMaximum(9999.000000000000000)
        self.max_node_size_spinBox.setValue(40.000000000000000)

        self.nodeLayout.addWidget(self.max_node_size_spinBox)

        self.min_node_size_spinBox = QDoubleSpinBox(MapSettingsWindow)
        self.min_node_size_spinBox.setObjectName(u"min_node_size_spinBox")
        self.min_node_size_spinBox.setMaximum(9999.000000000000000)
        self.min_node_size_spinBox.setValue(1.000000000000000)

        self.nodeLayout.addWidget(self.min_node_size_spinBox)


        self.verticalLayout.addLayout(self.nodeLayout)

        self.branchLabel = QLabel(MapSettingsWindow)
        self.branchLabel.setObjectName(u"branchLabel")

        self.verticalLayout.addWidget(self.branchLabel)

        self.branchLayout = QHBoxLayout()
        self.branchLayout.setObjectName(u"branchLayout")
        self.max_branch_size_spinBox = QDoubleSpinBox(MapSettingsWindow)
        self.max_branch_size_spinBox.setObjectName(u"max_branch_size_spinBox")
        self.max_branch_size_spinBox.setMaximum(9999.000000000000000)
        self.max_branch_size_spinBox.setValue(20.000000000000000)

        self.branchLayout.addWidget(self.max_branch_size_spinBox)

        self.min_branch_size_spinBox = QDoubleSpinBox(MapSettingsWindow)
        self.min_branch_size_spinBox.setObjectName(u"min_branch_size_spinBox")
        self.min_branch_size_spinBox.setMaximum(9999.000000000000000)
        self.min_branch_size_spinBox.setValue(1.000000000000000)

        self.branchLayout.addWidget(self.min_branch_size_spinBox)


        self.verticalLayout.addLayout(self.branchLayout)

        self.arrow_size_size_spinBox = QDoubleSpinBox(MapSettingsWindow)
        self.arrow_size_size_spinBox.setObjectName(u"arrow_size_size_spinBox")
        self.arrow_size_size_spinBox.setMaximum(9999.000000000000000)
        self.arrow_size_size_spinBox.setValue(1.000000000000000)

        self.verticalLayout.addWidget(self.arrow_size_size_spinBox)

        self.branch_width_based_on_flow_checkBox = QCheckBox(MapSettingsWindow)
        self.branch_width_based_on_flow_checkBox.setObjectName(u"branch_width_based_on_flow_checkBox")

        self.verticalLayout.addWidget(self.branch_width_based_on_flow_checkBox)


        self.retranslateUi(MapSettingsWindow)

        QMetaObject.connectSlotsByName(MapSettingsWindow)
    # setupUi

    def retranslateUi(self, MapSettingsWindow):
        MapSettingsWindow.setWindowTitle(QCoreApplication.translate("MapSettingsWindow", u"Map settings", None))
        self.redraw_pushButton.setText(QCoreApplication.translate("MapSettingsWindow", u"Redraw", None))
        self.nodeLabel.setText(QCoreApplication.translate("MapSettingsWindow", u"Node size", None))
        self.branchLabel.setText(QCoreApplication.translate("MapSettingsWindow", u"Branch size", None))
        self.branch_width_based_on_flow_checkBox.setText(QCoreApplication.translate("MapSettingsWindow", u"Width based on flow", None))
    # retranslateUi


# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'node_grouping_settings_ui.ui'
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
from PySide6.QtWidgets import (QApplication, QDoubleSpinBox, QFrame, QGridLayout,
    QLabel, QSizePolicy, QSpacerItem, QSpinBox,
    QWidget)
from VeraGrid.Gui.Icons.icons_rc import *

class Ui_NodeGroupingSettingsWidget(object):
    def setupUi(self, NodeGroupingSettingsWidget):
        if not NodeGroupingSettingsWidget.objectName():
            NodeGroupingSettingsWidget.setObjectName(u"NodeGroupingSettingsWidget")
        NodeGroupingSettingsWidget.resize(295, 218)
        self.gridLayout_NodeGroupingSettingsWidget = QGridLayout(NodeGroupingSettingsWidget)
        self.gridLayout_NodeGroupingSettingsWidget.setObjectName(u"gridLayout_NodeGroupingSettingsWidget")
        self.gridLayout_NodeGroupingSettingsWidget.setContentsMargins(9, 9, 9, 9)
        self.node_distances_elements_spinBox = QSpinBox(NodeGroupingSettingsWidget)
        self.node_distances_elements_spinBox.setObjectName(u"node_distances_elements_spinBox")
        self.node_distances_elements_spinBox.setMinimum(1)
        self.node_distances_elements_spinBox.setMaximum(99999)
        self.node_distances_elements_spinBox.setValue(2)

        self.gridLayout_NodeGroupingSettingsWidget.addWidget(self.node_distances_elements_spinBox, 4, 2, 1, 1)

        self.node_distances_sigma_doubleSpinBox = QDoubleSpinBox(NodeGroupingSettingsWidget)
        self.node_distances_sigma_doubleSpinBox.setObjectName(u"node_distances_sigma_doubleSpinBox")
        self.node_distances_sigma_doubleSpinBox.setDecimals(6)
        self.node_distances_sigma_doubleSpinBox.setSingleStep(0.010000000000000)
        self.node_distances_sigma_doubleSpinBox.setValue(0.750000000000000)

        self.gridLayout_NodeGroupingSettingsWidget.addWidget(self.node_distances_sigma_doubleSpinBox, 3, 2, 1, 1)

        self.label_38 = QLabel(NodeGroupingSettingsWidget)
        self.label_38.setObjectName(u"label_38")

        self.gridLayout_NodeGroupingSettingsWidget.addWidget(self.label_38, 3, 0, 1, 2)

        self.label_44 = QLabel(NodeGroupingSettingsWidget)
        self.label_44.setObjectName(u"label_44")

        self.gridLayout_NodeGroupingSettingsWidget.addWidget(self.label_44, 5, 0, 1, 2)

        self.label_89 = QLabel(NodeGroupingSettingsWidget)
        self.label_89.setObjectName(u"label_89")
        palette = QPalette()
        brush = QBrush(QColor(85, 87, 83, 255))
        brush.setStyle(Qt.BrushStyle.SolidPattern)
        palette.setBrush(QPalette.ColorGroup.Active, QPalette.ColorRole.WindowText, brush)
        palette.setBrush(QPalette.ColorGroup.Inactive, QPalette.ColorRole.WindowText, brush)
        brush1 = QBrush(QColor(190, 190, 190, 255))
        brush1.setStyle(Qt.BrushStyle.SolidPattern)
        palette.setBrush(QPalette.ColorGroup.Disabled, QPalette.ColorRole.WindowText, brush1)
        self.label_89.setPalette(palette)
        font = QFont()
        font.setPointSize(16)
        self.label_89.setFont(font)
        self.label_89.setAlignment(Qt.AlignmentFlag.AlignBottom|Qt.AlignmentFlag.AlignLeading|Qt.AlignmentFlag.AlignLeft)

        self.gridLayout_NodeGroupingSettingsWidget.addWidget(self.label_89, 0, 1, 1, 2)

        self.label_88 = QLabel(NodeGroupingSettingsWidget)
        self.label_88.setObjectName(u"label_88")
        self.label_88.setMinimumSize(QSize(24, 24))
        self.label_88.setMaximumSize(QSize(24, 24))
        self.label_88.setPixmap(QPixmap(u":/Icons/icons/color_grid.png"))
        self.label_88.setScaledContents(False)

        self.gridLayout_NodeGroupingSettingsWidget.addWidget(self.label_88, 0, 0, 1, 1)

        self.hspacer_NodeGroupingSettingsWidget = QSpacerItem(40, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.gridLayout_NodeGroupingSettingsWidget.addItem(self.hspacer_NodeGroupingSettingsWidget, 1, 3, 1, 1)

        self.line_24 = QFrame(NodeGroupingSettingsWidget)
        self.line_24.setObjectName(u"line_24")
        palette1 = QPalette()
        brush2 = QBrush(QColor(186, 189, 182, 255))
        brush2.setStyle(Qt.BrushStyle.SolidPattern)
        palette1.setBrush(QPalette.ColorGroup.Active, QPalette.ColorRole.WindowText, brush2)
        palette1.setBrush(QPalette.ColorGroup.Inactive, QPalette.ColorRole.WindowText, brush2)
        palette1.setBrush(QPalette.ColorGroup.Disabled, QPalette.ColorRole.WindowText, brush1)
        self.line_24.setPalette(palette1)
        self.line_24.setFrameShadow(QFrame.Shadow.Plain)
        self.line_24.setLineWidth(4)
        self.line_24.setFrameShape(QFrame.Shape.HLine)

        self.gridLayout_NodeGroupingSettingsWidget.addWidget(self.line_24, 1, 0, 1, 3)

        self.vspacer_NodeGroupingSettingsWidget = QSpacerItem(20, 40, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding)

        self.gridLayout_NodeGroupingSettingsWidget.addItem(self.vspacer_NodeGroupingSettingsWidget, 6, 0, 1, 1)

        self.label_61 = QLabel(NodeGroupingSettingsWidget)
        self.label_61.setObjectName(u"label_61")

        self.gridLayout_NodeGroupingSettingsWidget.addWidget(self.label_61, 4, 0, 1, 2)


        self.retranslateUi(NodeGroupingSettingsWidget)

        QMetaObject.connectSlotsByName(NodeGroupingSettingsWidget)
    # setupUi

    def retranslateUi(self, NodeGroupingSettingsWidget):
#if QT_CONFIG(tooltip)
        self.node_distances_elements_spinBox.setToolTip(QCoreApplication.translate("NodeGroupingSettingsWidget", u"Minimum size of the group", None))
#endif // QT_CONFIG(tooltip)
#if QT_CONFIG(statustip)
        self.node_distances_elements_spinBox.setStatusTip("")
#endif // QT_CONFIG(statustip)
        self.node_distances_elements_spinBox.setSuffix(QCoreApplication.translate("NodeGroupingSettingsWidget", u" elements", None))
#if QT_CONFIG(tooltip)
        self.node_distances_sigma_doubleSpinBox.setToolTip(QCoreApplication.translate("NodeGroupingSettingsWidget", u"M\u00e1ximum standard deviation to determine the groups", None))
#endif // QT_CONFIG(tooltip)
        self.node_distances_sigma_doubleSpinBox.setSuffix(QCoreApplication.translate("NodeGroupingSettingsWidget", u" \u03c3", None))
        self.label_38.setText(QCoreApplication.translate("NodeGroupingSettingsWidget", u"Nodal distances", None))
        self.label_44.setText("")
        self.label_89.setText(QCoreApplication.translate("NodeGroupingSettingsWidget", u"Node grouping", None))
        self.label_88.setText("")
        self.label_61.setText(QCoreApplication.translate("NodeGroupingSettingsWidget", u"Min. group size", None))
        pass
    # retranslateUi


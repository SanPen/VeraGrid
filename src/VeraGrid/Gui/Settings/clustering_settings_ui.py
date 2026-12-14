# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'clustering_settings_ui.ui'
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
from PySide6.QtWidgets import (QApplication, QFrame, QGridLayout, QHBoxLayout,
    QLabel, QSizePolicy, QSpacerItem, QSpinBox,
    QWidget)
from VeraGrid.Gui.Icons.icons_rc import *

class Ui_ClusteringSettingsWidget(object):
    def setupUi(self, ClusteringSettingsWidget):
        if not ClusteringSettingsWidget.objectName():
            ClusteringSettingsWidget.setObjectName(u"ClusteringSettingsWidget")
        self.gridLayout_ClusteringSettingsWidget = QGridLayout(ClusteringSettingsWidget)
        self.gridLayout_ClusteringSettingsWidget.setObjectName(u"gridLayout_ClusteringSettingsWidget")
        self.gridLayout_ClusteringSettingsWidget.setContentsMargins(9, 9, 9, 9)
        self.line_29 = QFrame(ClusteringSettingsWidget)
        self.line_29.setObjectName(u"line_29")
        palette = QPalette()
        brush = QBrush(QColor(186, 189, 182, 255))
        brush.setStyle(Qt.BrushStyle.SolidPattern)
        palette.setBrush(QPalette.ColorGroup.Active, QPalette.ColorRole.WindowText, brush)
        palette.setBrush(QPalette.ColorGroup.Inactive, QPalette.ColorRole.WindowText, brush)
        brush1 = QBrush(QColor(190, 190, 190, 255))
        brush1.setStyle(Qt.BrushStyle.SolidPattern)
        palette.setBrush(QPalette.ColorGroup.Disabled, QPalette.ColorRole.WindowText, brush1)
        self.line_29.setPalette(palette)
        self.line_29.setFrameShadow(QFrame.Shadow.Plain)
        self.line_29.setLineWidth(4)
        self.line_29.setFrameShape(QFrame.Shape.HLine)

        self.gridLayout_ClusteringSettingsWidget.addWidget(self.line_29, 1, 0, 1, 3)

        self.frame_59 = QFrame(ClusteringSettingsWidget)
        self.frame_59.setObjectName(u"frame_59")
        self.frame_59.setFrameShape(QFrame.Shape.NoFrame)
        self.frame_59.setFrameShadow(QFrame.Shadow.Raised)
        self.horizontalLayout_32 = QHBoxLayout(self.frame_59)
        self.horizontalLayout_32.setObjectName(u"horizontalLayout_32")
        self.horizontalLayout_32.setContentsMargins(0, 0, 0, 0)
        self.label_93 = QLabel(self.frame_59)
        self.label_93.setObjectName(u"label_93")
        palette1 = QPalette()
        brush2 = QBrush(QColor(85, 87, 83, 255))
        brush2.setStyle(Qt.BrushStyle.SolidPattern)
        palette1.setBrush(QPalette.ColorGroup.Active, QPalette.ColorRole.WindowText, brush2)
        palette1.setBrush(QPalette.ColorGroup.Inactive, QPalette.ColorRole.WindowText, brush2)
        palette1.setBrush(QPalette.ColorGroup.Disabled, QPalette.ColorRole.WindowText, brush1)
        self.label_93.setPalette(palette1)
        font = QFont()
        font.setPointSize(16)
        self.label_93.setFont(font)
        self.label_93.setAlignment(Qt.AlignmentFlag.AlignBottom|Qt.AlignmentFlag.AlignLeading|Qt.AlignmentFlag.AlignLeft)

        self.horizontalLayout_32.addWidget(self.label_93)


        self.gridLayout_ClusteringSettingsWidget.addWidget(self.frame_59, 0, 1, 1, 1)

        self.cluster_number_spinBox = QSpinBox(ClusteringSettingsWidget)
        self.cluster_number_spinBox.setObjectName(u"cluster_number_spinBox")
        self.cluster_number_spinBox.setMinimum(1)
        self.cluster_number_spinBox.setMaximum(999999)
        self.cluster_number_spinBox.setValue(200)

        self.gridLayout_ClusteringSettingsWidget.addWidget(self.cluster_number_spinBox, 2, 2, 1, 1)

        self.label_33 = QLabel(ClusteringSettingsWidget)
        self.label_33.setObjectName(u"label_33")

        self.gridLayout_ClusteringSettingsWidget.addWidget(self.label_33, 2, 0, 1, 2)

        self.label_94 = QLabel(ClusteringSettingsWidget)
        self.label_94.setObjectName(u"label_94")
        self.label_94.setMinimumSize(QSize(24, 24))
        self.label_94.setMaximumSize(QSize(24, 24))
        self.label_94.setPixmap(QPixmap(u":/Icons/icons/clustering.png"))
        self.label_94.setScaledContents(False)

        self.gridLayout_ClusteringSettingsWidget.addWidget(self.label_94, 0, 0, 1, 1)

        self.vspacer_ClusteringSettingsWidget = QSpacerItem(20, 40, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding)

        self.gridLayout_ClusteringSettingsWidget.addItem(self.vspacer_ClusteringSettingsWidget, 3, 0, 1, 1)

        self.hspacer_ClusteringSettingsWidget = QSpacerItem(40, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.gridLayout_ClusteringSettingsWidget.addItem(self.hspacer_ClusteringSettingsWidget, 0, 3, 1, 1)


        self.retranslateUi(ClusteringSettingsWidget)

        QMetaObject.connectSlotsByName(ClusteringSettingsWidget)
    # setupUi

    def retranslateUi(self, ClusteringSettingsWidget):
        self.label_93.setText(QCoreApplication.translate("ClusteringSettingsWidget", u"Clustering", None))
#if QT_CONFIG(tooltip)
        self.cluster_number_spinBox.setToolTip(QCoreApplication.translate("ClusteringSettingsWidget", u"<html><head/><body><p>Number of clusters, this affects all the simulations that deal with clustering</p></body></html>", None))
#endif // QT_CONFIG(tooltip)
        self.cluster_number_spinBox.setSuffix(QCoreApplication.translate("ClusteringSettingsWidget", u" Clusters", None))
        self.label_33.setText(QCoreApplication.translate("ClusteringSettingsWidget", u"Number of clusters", None))
        self.label_94.setText("")
        pass
    # retranslateUi


# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'transfer_settings_ui.ui'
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
    QHBoxLayout, QLabel, QListView, QSizePolicy,
    QSplitter, QWidget)
from VeraGrid.Gui.Icons.icons_rc import *

class Ui_TransferSettingsWidget(object):
    def setupUi(self, TransferSettingsWidget):
        if not TransferSettingsWidget.objectName():
            TransferSettingsWidget.setObjectName(u"TransferSettingsWidget")
        self.horizontalLayout_12 = QHBoxLayout(TransferSettingsWidget)
        self.horizontalLayout_12.setObjectName(u"horizontalLayout_12")
        self.horizontalLayout_12.setContentsMargins(9, 9, 9, 9)
        self.frame_40 = QFrame(TransferSettingsWidget)
        self.frame_40.setObjectName(u"frame_40")
        self.frame_40.setFrameShape(QFrame.Shape.NoFrame)
        self.frame_40.setFrameShadow(QFrame.Shadow.Raised)
        self.gridLayout_4 = QGridLayout(self.frame_40)
        self.gridLayout_4.setObjectName(u"gridLayout_4")
        self.gridLayout_4.setContentsMargins(0, 0, 0, 0)
        self.line_26 = QFrame(self.frame_40)
        self.line_26.setObjectName(u"line_26")
        palette = QPalette()
        brush = QBrush(QColor(186, 189, 182, 255))
        brush.setStyle(Qt.BrushStyle.SolidPattern)
        palette.setBrush(QPalette.ColorGroup.Active, QPalette.ColorRole.WindowText, brush)
        palette.setBrush(QPalette.ColorGroup.Inactive, QPalette.ColorRole.WindowText, brush)
        brush1 = QBrush(QColor(190, 190, 190, 255))
        brush1.setStyle(Qt.BrushStyle.SolidPattern)
        palette.setBrush(QPalette.ColorGroup.Disabled, QPalette.ColorRole.WindowText, brush1)
        self.line_26.setPalette(palette)
        self.line_26.setFrameShadow(QFrame.Shadow.Plain)
        self.line_26.setLineWidth(4)
        self.line_26.setFrameShape(QFrame.Shape.HLine)

        self.gridLayout_4.addWidget(self.line_26, 1, 0, 1, 2)

        self.label_95 = QLabel(self.frame_40)
        self.label_95.setObjectName(u"label_95")
        palette1 = QPalette()
        brush2 = QBrush(QColor(85, 87, 83, 255))
        brush2.setStyle(Qt.BrushStyle.SolidPattern)
        palette1.setBrush(QPalette.ColorGroup.Active, QPalette.ColorRole.WindowText, brush2)
        palette1.setBrush(QPalette.ColorGroup.Inactive, QPalette.ColorRole.WindowText, brush2)
        palette1.setBrush(QPalette.ColorGroup.Disabled, QPalette.ColorRole.WindowText, brush1)
        self.label_95.setPalette(palette1)
        font = QFont()
        font.setPointSize(16)
        self.label_95.setFont(font)

        self.gridLayout_4.addWidget(self.label_95, 0, 1, 1, 1)

        self.label_92 = QLabel(self.frame_40)
        self.label_92.setObjectName(u"label_92")
        self.label_92.setMinimumSize(QSize(24, 24))
        self.label_92.setMaximumSize(QSize(24, 24))
        self.label_92.setPixmap(QPixmap(u":/Icons/icons/area_transfer.png"))
        self.label_92.setScaledContents(False)

        self.gridLayout_4.addWidget(self.label_92, 0, 0, 1, 1)

        self.splitter_2 = QSplitter(self.frame_40)
        self.splitter_2.setObjectName(u"splitter_2")
        self.splitter_2.setOrientation(Qt.Orientation.Horizontal)
        self.frame_34 = QFrame(self.splitter_2)
        self.frame_34.setObjectName(u"frame_34")
        self.frame_34.setFrameShape(QFrame.Shape.NoFrame)
        self.frame_34.setFrameShadow(QFrame.Shadow.Raised)
        self.gridLayout_9 = QGridLayout(self.frame_34)
        self.gridLayout_9.setObjectName(u"gridLayout_9")
        self.gridLayout_9.setContentsMargins(0, 0, 0, 0)
        self.label_41 = QLabel(self.frame_34)
        self.label_41.setObjectName(u"label_41")

        self.gridLayout_9.addWidget(self.label_41, 0, 0, 1, 1)

        self.fromComboBox = QComboBox(self.frame_34)
        self.fromComboBox.setObjectName(u"fromComboBox")

        self.gridLayout_9.addWidget(self.fromComboBox, 0, 1, 1, 1)

        self.fromListView = QListView(self.frame_34)
        self.fromListView.setObjectName(u"fromListView")

        self.gridLayout_9.addWidget(self.fromListView, 1, 0, 1, 2)

        self.splitter_2.addWidget(self.frame_34)
        self.frame_35 = QFrame(self.splitter_2)
        self.frame_35.setObjectName(u"frame_35")
        self.frame_35.setFrameShape(QFrame.Shape.NoFrame)
        self.frame_35.setFrameShadow(QFrame.Shadow.Raised)
        self.gridLayout_30 = QGridLayout(self.frame_35)
        self.gridLayout_30.setObjectName(u"gridLayout_30")
        self.gridLayout_30.setContentsMargins(0, 0, 0, 0)
        self.label_21 = QLabel(self.frame_35)
        self.label_21.setObjectName(u"label_21")

        self.gridLayout_30.addWidget(self.label_21, 0, 0, 1, 1)

        self.toComboBox = QComboBox(self.frame_35)
        self.toComboBox.setObjectName(u"toComboBox")

        self.gridLayout_30.addWidget(self.toComboBox, 0, 1, 1, 1)

        self.toListView = QListView(self.frame_35)
        self.toListView.setObjectName(u"toListView")

        self.gridLayout_30.addWidget(self.toListView, 1, 0, 1, 2)

        self.splitter_2.addWidget(self.frame_35)

        self.gridLayout_4.addWidget(self.splitter_2, 2, 0, 1, 2)


        self.horizontalLayout_12.addWidget(self.frame_40)


        self.retranslateUi(TransferSettingsWidget)

        QMetaObject.connectSlotsByName(TransferSettingsWidget)
    # setupUi

    def retranslateUi(self, TransferSettingsWidget):
#if QT_CONFIG(tooltip)
        TransferSettingsWidget.setToolTip(QCoreApplication.translate("TransferSettingsWidget", u"Area transfer settings", None))
#endif // QT_CONFIG(tooltip)
        self.label_95.setText(QCoreApplication.translate("TransferSettingsWidget", u"Transfer configuration", None))
        self.label_92.setText("")
        self.label_41.setText(QCoreApplication.translate("TransferSettingsWidget", u"From", None))
        self.label_21.setText(QCoreApplication.translate("TransferSettingsWidget", u"To", None))
    # retranslateUi


# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'grid_reduction_settings_ui.ui'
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
from PySide6.QtWidgets import (QApplication, QCheckBox, QFrame, QGridLayout,
    QHBoxLayout, QLabel, QListView, QSizePolicy,
    QSpacerItem, QSpinBox, QWidget)
from VeraGrid.Gui.Icons.icons_rc import *

class Ui_GridReductionSettingsWidget(object):
    def setupUi(self, GridReductionSettingsWidget):
        if not GridReductionSettingsWidget.objectName():
            GridReductionSettingsWidget.setObjectName(u"GridReductionSettingsWidget")
        self.verticalLayout_21 = QGridLayout(GridReductionSettingsWidget)
        self.verticalLayout_21.setObjectName(u"verticalLayout_21")
        self.verticalLayout_21.setContentsMargins(9, 9, 9, 9)
        self.frame_48 = QFrame(GridReductionSettingsWidget)
        self.frame_48.setObjectName(u"frame_48")
        self.frame_48.setFrameShape(QFrame.Shape.NoFrame)
        self.frame_48.setFrameShadow(QFrame.Shadow.Raised)
        self.horizontalLayout_20 = QHBoxLayout(self.frame_48)
        self.horizontalLayout_20.setObjectName(u"horizontalLayout_20")
        self.horizontalLayout_20.setContentsMargins(0, 0, 0, 0)
        self.label_80 = QLabel(self.frame_48)
        self.label_80.setObjectName(u"label_80")
        self.label_80.setMinimumSize(QSize(24, 24))
        self.label_80.setMaximumSize(QSize(24, 24))
        self.label_80.setPixmap(QPixmap(u":/Icons/icons/grid_reduction.png"))
        self.label_80.setScaledContents(False)

        self.horizontalLayout_20.addWidget(self.label_80)

        self.label_81 = QLabel(self.frame_48)
        self.label_81.setObjectName(u"label_81")
        palette = QPalette()
        brush = QBrush(QColor(85, 87, 83, 255))
        brush.setStyle(Qt.BrushStyle.SolidPattern)
        palette.setBrush(QPalette.ColorGroup.Active, QPalette.ColorRole.WindowText, brush)
        palette.setBrush(QPalette.ColorGroup.Inactive, QPalette.ColorRole.WindowText, brush)
        brush1 = QBrush(QColor(190, 190, 190, 255))
        brush1.setStyle(Qt.BrushStyle.SolidPattern)
        palette.setBrush(QPalette.ColorGroup.Disabled, QPalette.ColorRole.WindowText, brush1)
        self.label_81.setPalette(palette)
        font = QFont()
        font.setPointSize(16)
        self.label_81.setFont(font)
        self.label_81.setAlignment(Qt.AlignmentFlag.AlignBottom|Qt.AlignmentFlag.AlignLeading|Qt.AlignmentFlag.AlignLeft)

        self.horizontalLayout_20.addWidget(self.label_81)


        self.verticalLayout_21.addWidget(self.frame_48, 0, 0, 1, 1)

        self.line_20 = QFrame(GridReductionSettingsWidget)
        self.line_20.setObjectName(u"line_20")
        palette1 = QPalette()
        brush2 = QBrush(QColor(186, 189, 182, 255))
        brush2.setStyle(Qt.BrushStyle.SolidPattern)
        palette1.setBrush(QPalette.ColorGroup.Active, QPalette.ColorRole.WindowText, brush2)
        palette1.setBrush(QPalette.ColorGroup.Inactive, QPalette.ColorRole.WindowText, brush2)
        palette1.setBrush(QPalette.ColorGroup.Disabled, QPalette.ColorRole.WindowText, brush1)
        self.line_20.setPalette(palette1)
        self.line_20.setFrameShadow(QFrame.Shadow.Plain)
        self.line_20.setLineWidth(4)
        self.line_20.setFrameShape(QFrame.Shape.HLine)

        self.verticalLayout_21.addWidget(self.line_20, 1, 0, 1, 1)

        self.label_59 = QLabel(GridReductionSettingsWidget)
        self.label_59.setObjectName(u"label_59")

        self.verticalLayout_21.addWidget(self.label_59, 2, 0, 1, 1)

        self.removeByTypeListView = QListView(GridReductionSettingsWidget)
        self.removeByTypeListView.setObjectName(u"removeByTypeListView")

        self.verticalLayout_21.addWidget(self.removeByTypeListView, 3, 0, 1, 1)

        self.rxThresholdCheckBox = QCheckBox(GridReductionSettingsWidget)
        self.rxThresholdCheckBox.setObjectName(u"rxThresholdCheckBox")
        self.rxThresholdCheckBox.setChecked(True)

        self.verticalLayout_21.addWidget(self.rxThresholdCheckBox, 4, 0, 1, 1)

        self.rxThresholdSpinBox = QSpinBox(GridReductionSettingsWidget)
        self.rxThresholdSpinBox.setObjectName(u"rxThresholdSpinBox")
        self.rxThresholdSpinBox.setValue(5)

        self.verticalLayout_21.addWidget(self.rxThresholdSpinBox, 5, 0, 1, 1)

        self.hspacer_GridReductionSettingsWidget = QSpacerItem(40, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.verticalLayout_21.addItem(self.hspacer_GridReductionSettingsWidget, 0, 1, 1, 1)

        self.vspacer_GridReductionSettingsWidget = QSpacerItem(20, 40, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding)

        self.verticalLayout_21.addItem(self.vspacer_GridReductionSettingsWidget, 6, 0, 1, 1)


        self.retranslateUi(GridReductionSettingsWidget)

        QMetaObject.connectSlotsByName(GridReductionSettingsWidget)
    # setupUi

    def retranslateUi(self, GridReductionSettingsWidget):
        self.label_80.setText("")
        self.label_81.setText(QCoreApplication.translate("GridReductionSettingsWidget", u"Grid reduction", None))
        self.label_59.setText(QCoreApplication.translate("GridReductionSettingsWidget", u"Select branch types to reduce", None))
        self.rxThresholdCheckBox.setText(QCoreApplication.translate("GridReductionSettingsWidget", u"Filter by r+x under threshold", None))
#if QT_CONFIG(tooltip)
        self.rxThresholdSpinBox.setToolTip(QCoreApplication.translate("GridReductionSettingsWidget", u"<html><head/><body><p>Exponent of the threshold to use.</p><p>threshold = 1x10^-factor</p><p>i.e.</p><p>factor=3</p><p>threshold = 1e-3</p></body></html>", None))
#endif // QT_CONFIG(tooltip)
        self.rxThresholdSpinBox.setPrefix(QCoreApplication.translate("GridReductionSettingsWidget", u"1e-", None))
        pass
    # retranslateUi


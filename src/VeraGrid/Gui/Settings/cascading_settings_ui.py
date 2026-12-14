# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'cascading_settings_ui.ui'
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
from PySide6.QtWidgets import (QApplication, QFrame, QGridLayout, QLabel,
    QSizePolicy, QSpacerItem, QSpinBox, QWidget)
from VeraGrid.Gui.Icons.icons_rc import *

class Ui_CascadingSettingsWidget(object):
    def setupUi(self, CascadingSettingsWidget):
        if not CascadingSettingsWidget.objectName():
            CascadingSettingsWidget.setObjectName(u"CascadingSettingsWidget")
        self.gridLayout_CascadingSettingsWidget = QGridLayout(CascadingSettingsWidget)
        self.gridLayout_CascadingSettingsWidget.setObjectName(u"gridLayout_CascadingSettingsWidget")
        self.gridLayout_CascadingSettingsWidget.setContentsMargins(9, 9, 9, 9)
        self.cascading_islands_spinBox = QSpinBox(CascadingSettingsWidget)
        self.cascading_islands_spinBox.setObjectName(u"cascading_islands_spinBox")
        self.cascading_islands_spinBox.setMinimum(1)
        self.cascading_islands_spinBox.setMaximum(999999)
        self.cascading_islands_spinBox.setValue(2)

        self.gridLayout_CascadingSettingsWidget.addWidget(self.cascading_islands_spinBox, 2, 2, 1, 1)

        self.label_79 = QLabel(CascadingSettingsWidget)
        self.label_79.setObjectName(u"label_79")
        palette = QPalette()
        brush = QBrush(QColor(85, 87, 83, 255))
        brush.setStyle(Qt.BrushStyle.SolidPattern)
        palette.setBrush(QPalette.ColorGroup.Active, QPalette.ColorRole.WindowText, brush)
        palette.setBrush(QPalette.ColorGroup.Inactive, QPalette.ColorRole.WindowText, brush)
        brush1 = QBrush(QColor(190, 190, 190, 255))
        brush1.setStyle(Qt.BrushStyle.SolidPattern)
        palette.setBrush(QPalette.ColorGroup.Disabled, QPalette.ColorRole.WindowText, brush1)
        self.label_79.setPalette(palette)
        font = QFont()
        font.setPointSize(16)
        self.label_79.setFont(font)
        self.label_79.setAlignment(Qt.AlignmentFlag.AlignBottom|Qt.AlignmentFlag.AlignLeading|Qt.AlignmentFlag.AlignLeft)

        self.gridLayout_CascadingSettingsWidget.addWidget(self.label_79, 0, 1, 1, 2)

        self.label_28 = QLabel(CascadingSettingsWidget)
        self.label_28.setObjectName(u"label_28")

        self.gridLayout_CascadingSettingsWidget.addWidget(self.label_28, 2, 0, 1, 2)

        self.line_10 = QFrame(CascadingSettingsWidget)
        self.line_10.setObjectName(u"line_10")
        palette1 = QPalette()
        brush2 = QBrush(QColor(186, 189, 182, 255))
        brush2.setStyle(Qt.BrushStyle.SolidPattern)
        palette1.setBrush(QPalette.ColorGroup.Active, QPalette.ColorRole.WindowText, brush2)
        palette1.setBrush(QPalette.ColorGroup.Inactive, QPalette.ColorRole.WindowText, brush2)
        palette1.setBrush(QPalette.ColorGroup.Disabled, QPalette.ColorRole.WindowText, brush1)
        self.line_10.setPalette(palette1)
        self.line_10.setFrameShadow(QFrame.Shadow.Plain)
        self.line_10.setLineWidth(4)
        self.line_10.setFrameShape(QFrame.Shape.HLine)

        self.gridLayout_CascadingSettingsWidget.addWidget(self.line_10, 1, 0, 1, 3)

        self.label_78 = QLabel(CascadingSettingsWidget)
        self.label_78.setObjectName(u"label_78")
        self.label_78.setMinimumSize(QSize(24, 24))
        self.label_78.setMaximumSize(QSize(24, 24))
        self.label_78.setPixmap(QPixmap(u":/Icons/icons/blackout.png"))
        self.label_78.setScaledContents(False)

        self.gridLayout_CascadingSettingsWidget.addWidget(self.label_78, 0, 0, 1, 1)

        self.label_156 = QLabel(CascadingSettingsWidget)
        self.label_156.setObjectName(u"label_156")

        self.gridLayout_CascadingSettingsWidget.addWidget(self.label_156, 3, 0, 1, 3)

        self.vspacer_CascadingSettingsWidget = QSpacerItem(20, 40, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding)

        self.gridLayout_CascadingSettingsWidget.addItem(self.vspacer_CascadingSettingsWidget, 4, 0, 1, 1)

        self.hspacer_CascadingSettingsWidget = QSpacerItem(40, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.gridLayout_CascadingSettingsWidget.addItem(self.hspacer_CascadingSettingsWidget, 0, 3, 1, 1)


        self.retranslateUi(CascadingSettingsWidget)

        QMetaObject.connectSlotsByName(CascadingSettingsWidget)
    # setupUi

    def retranslateUi(self, CascadingSettingsWidget):
#if QT_CONFIG(tooltip)
        self.cascading_islands_spinBox.setToolTip(QCoreApplication.translate("CascadingSettingsWidget", u"Number of islands produced until the analysis stops", None))
#endif // QT_CONFIG(tooltip)
        self.label_79.setText(QCoreApplication.translate("CascadingSettingsWidget", u"Cascading", None))
        self.label_28.setText(QCoreApplication.translate("CascadingSettingsWidget", u"Aditional islands until stop", None))
        self.label_78.setText("")
        self.label_156.setText("")
        pass
    # retranslateUi


# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'protection_distance_dialog_gui.ui'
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
from PySide6.QtWidgets import (QApplication, QComboBox, QDialog, QSizePolicy,
    QTabWidget, QVBoxLayout, QWidget)
from VeraGrid.Gui.Icons.icons_rc import *

class Ui_ProtectionDistanceForm(object):
    def setupUi(self, ProtectionDistanceForm):
        if not ProtectionDistanceForm.objectName():
            ProtectionDistanceForm.setObjectName(u"ProtectionDistanceForm")
        ProtectionDistanceForm.resize(850, 600)
        icon = QIcon()
        icon.addFile(u":/Icons/icons/protection_distance.png", QSize(), QIcon.Mode.Normal, QIcon.State.Off)
        ProtectionDistanceForm.setWindowIcon(icon)
        self.verticalLayout = QVBoxLayout(ProtectionDistanceForm)
        self.verticalLayout.setObjectName(u"verticalLayout")
        self.fault_filter = QComboBox(ProtectionDistanceForm)
        self.fault_filter.setObjectName(u"fault_filter")

        self.verticalLayout.addWidget(self.fault_filter)

        self.content_layout = QVBoxLayout()
        self.content_layout.setObjectName(u"content_layout")
        self.chart_tabs = QTabWidget(ProtectionDistanceForm)
        self.chart_tabs.setObjectName(u"chart_tabs")

        self.content_layout.addWidget(self.chart_tabs)


        self.verticalLayout.addLayout(self.content_layout)


        self.retranslateUi(ProtectionDistanceForm)

        QMetaObject.connectSlotsByName(ProtectionDistanceForm)
    # setupUi

    def retranslateUi(self, ProtectionDistanceForm):
        ProtectionDistanceForm.setWindowTitle(QCoreApplication.translate("ProtectionDistanceForm", u"Distance protection characteristics", None))
#if QT_CONFIG(tooltip)
        self.fault_filter.setToolTip(QCoreApplication.translate("ProtectionDistanceForm", u"Ground loops include zero-sequence compensation. Points are shown in primary ohms at each relay terminal; reverse direction reverses the measured current. Markers show trip time before breaker delay. Reversed zones appear on the opposite side of the zone 1 reference.", None))
#endif // QT_CONFIG(tooltip)
    # retranslateUi

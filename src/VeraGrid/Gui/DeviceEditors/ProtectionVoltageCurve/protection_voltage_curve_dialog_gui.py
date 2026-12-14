# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'protection_voltage_curve_dialog_gui.ui'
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
    QVBoxLayout, QWidget)
from VeraGrid.Gui.Icons.icons_rc import *

class Ui_ProtectionVoltageCurveForm(object):
    def setupUi(self, ProtectionVoltageCurveForm):
        if not ProtectionVoltageCurveForm.objectName():
            ProtectionVoltageCurveForm.setObjectName(u"ProtectionVoltageCurveForm")
        ProtectionVoltageCurveForm.resize(850, 600)
        icon = QIcon()
        icon.addFile(u":/Icons/icons/protection_voltage_curve.png", QSize(), QIcon.Mode.Normal, QIcon.State.Off)
        ProtectionVoltageCurveForm.setWindowIcon(icon)
        self.verticalLayout = QVBoxLayout(ProtectionVoltageCurveForm)
        self.verticalLayout.setObjectName(u"verticalLayout")
        self.fault_filter = QComboBox(ProtectionVoltageCurveForm)
        self.fault_filter.setObjectName(u"fault_filter")

        self.verticalLayout.addWidget(self.fault_filter)

        self.content_layout = QVBoxLayout()
        self.content_layout.setObjectName(u"content_layout")

        self.verticalLayout.addLayout(self.content_layout)


        self.retranslateUi(ProtectionVoltageCurveForm)

        QMetaObject.connectSlotsByName(ProtectionVoltageCurveForm)
    # setupUi

    def retranslateUi(self, ProtectionVoltageCurveForm):
        ProtectionVoltageCurveForm.setWindowTitle(QCoreApplication.translate("ProtectionVoltageCurveForm", u"Protection voltage-time curves", None))
#if QT_CONFIG(tooltip)
        self.fault_filter.setToolTip(QCoreApplication.translate("ProtectionVoltageCurveForm", u"Undervoltage uses the lowest phase voltage; overvoltage uses the highest. The 47 tab uses negative-sequence voltage. Primary curves include breaker time. Each device is shown on its own voltage base.", None))
#endif // QT_CONFIG(tooltip)
    # retranslateUi

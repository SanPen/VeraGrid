# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'protection_curve_dialog_gui.ui'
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

class Ui_ProtectionCurveForm(object):
    def setupUi(self, ProtectionCurveForm):
        if not ProtectionCurveForm.objectName():
            ProtectionCurveForm.setObjectName(u"ProtectionCurveForm")
        ProtectionCurveForm.resize(850, 600)
        icon = QIcon()
        icon.addFile(u":/Icons/icons/protection_current_curve.png", QSize(), QIcon.Mode.Normal, QIcon.State.Off)
        ProtectionCurveForm.setWindowIcon(icon)
        self.verticalLayout = QVBoxLayout(ProtectionCurveForm)
        self.verticalLayout.setObjectName(u"verticalLayout")
        self.fault_filter = QComboBox(ProtectionCurveForm)
        self.fault_filter.setObjectName(u"fault_filter")

        self.verticalLayout.addWidget(self.fault_filter)

        self.content_layout = QVBoxLayout()
        self.content_layout.setObjectName(u"content_layout")

        self.verticalLayout.addLayout(self.content_layout)


        self.retranslateUi(ProtectionCurveForm)

        QMetaObject.connectSlotsByName(ProtectionCurveForm)
    # setupUi

    def retranslateUi(self, ProtectionCurveForm):
        ProtectionCurveForm.setWindowTitle(QCoreApplication.translate("ProtectionCurveForm", u"Protection time-current curves", None))
#if QT_CONFIG(tooltip)
        self.fault_filter.setToolTip(QCoreApplication.translate("ProtectionCurveForm", u"Currents are referred using nominal voltages. Phase, ground, and negative-sequence curves use their own measured current; markers show operating stages for solved faults, using the first recloser shot. Use Plot voltage for voltage elements.", None))
#endif // QT_CONFIG(tooltip)
    # retranslateUi

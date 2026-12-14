# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'protection_directional_dialog_gui.ui'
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

class Ui_ProtectionDirectionalForm(object):
    def setupUi(self, ProtectionDirectionalForm):
        if not ProtectionDirectionalForm.objectName():
            ProtectionDirectionalForm.setObjectName(u"ProtectionDirectionalForm")
        ProtectionDirectionalForm.resize(850, 600)
        icon = QIcon()
        icon.addFile(u":/Icons/icons/protection_directional.png", QSize(), QIcon.Mode.Normal, QIcon.State.Off)
        ProtectionDirectionalForm.setWindowIcon(icon)
        self.verticalLayout = QVBoxLayout(ProtectionDirectionalForm)
        self.verticalLayout.setObjectName(u"verticalLayout")
        self.fault_filter = QComboBox(ProtectionDirectionalForm)
        self.fault_filter.setObjectName(u"fault_filter")

        self.verticalLayout.addWidget(self.fault_filter)

        self.content_layout = QVBoxLayout()
        self.content_layout.setObjectName(u"content_layout")
        self.chart_tabs = QTabWidget(ProtectionDirectionalForm)
        self.chart_tabs.setObjectName(u"chart_tabs")

        self.content_layout.addWidget(self.chart_tabs)


        self.verticalLayout.addLayout(self.content_layout)


        self.retranslateUi(ProtectionDirectionalForm)

        QMetaObject.connectSlotsByName(ProtectionDirectionalForm)
    # setupUi

    def retranslateUi(self, ProtectionDirectionalForm):
        ProtectionDirectionalForm.setWindowTitle(QCoreApplication.translate("ProtectionDirectionalForm", u"Directional overcurrent characteristics", None))
#if QT_CONFIG(tooltip)
        self.fault_filter.setToolTip(QCoreApplication.translate("ProtectionDirectionalForm", u"Currents are rotated to each phase-voltage reference. The low line is the pickup boundary; the high line and circle separate timing regions. Pickup is left of a vertical low line or below a tilted low line. Markers show the first recloser shot. Forward positive-sequence power can block operation; a collapsed phase voltage cannot polarize it.", None))
#endif // QT_CONFIG(tooltip)
    # retranslateUi

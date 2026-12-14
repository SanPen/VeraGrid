# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'harmonic_spectrum_editor_ui.ui'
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
from PySide6.QtWidgets import (QApplication, QDialog, QHBoxLayout, QHeaderView,
    QPushButton, QSizePolicy, QSpacerItem, QTableWidget,
    QTableWidgetItem, QVBoxLayout, QWidget)

from VeraGrid.Gui.PlotDialogue.qt_chart_widget import GraphsWidget
from VeraGrid.Gui.Icons.icons_rc import *

class Ui_HarmonicSpectrumEditorDialog(object):
    def setupUi(self, HarmonicSpectrumEditorDialog):
        if not HarmonicSpectrumEditorDialog.objectName():
            HarmonicSpectrumEditorDialog.setObjectName(u"HarmonicSpectrumEditorDialog")
        HarmonicSpectrumEditorDialog.resize(512, 417)
        self.verticalLayout = QVBoxLayout(HarmonicSpectrumEditorDialog)
        self.verticalLayout.setObjectName(u"verticalLayout")
        self.table = QTableWidget(HarmonicSpectrumEditorDialog)
        if (self.table.columnCount() < 3):
            self.table.setColumnCount(3)
        __qtablewidgetitem = QTableWidgetItem()
        self.table.setHorizontalHeaderItem(0, __qtablewidgetitem)
        __qtablewidgetitem1 = QTableWidgetItem()
        self.table.setHorizontalHeaderItem(1, __qtablewidgetitem1)
        __qtablewidgetitem2 = QTableWidgetItem()
        self.table.setHorizontalHeaderItem(2, __qtablewidgetitem2)
        self.table.setObjectName(u"table")

        self.verticalLayout.addWidget(self.table)

        self.spectrumPlot = GraphsWidget(HarmonicSpectrumEditorDialog)
        self.spectrumPlot.setObjectName(u"spectrumPlot")

        self.verticalLayout.addWidget(self.spectrumPlot)

        self.dialogButtonsLayout = QHBoxLayout()
        self.dialogButtonsLayout.setObjectName(u"dialogButtonsLayout")
        self.addButton = QPushButton(HarmonicSpectrumEditorDialog)
        self.addButton.setObjectName(u"addButton")
        icon = QIcon()
        icon.addFile(u":/Icons/icons/plus.png", QSize(), QIcon.Mode.Normal, QIcon.State.Off)
        self.addButton.setIcon(icon)

        self.dialogButtonsLayout.addWidget(self.addButton)

        self.removeButton = QPushButton(HarmonicSpectrumEditorDialog)
        self.removeButton.setObjectName(u"removeButton")
        icon1 = QIcon()
        icon1.addFile(u":/Icons/icons/minus.png", QSize(), QIcon.Mode.Normal, QIcon.State.Off)
        self.removeButton.setIcon(icon1)

        self.dialogButtonsLayout.addWidget(self.removeButton)

        self.dialogButtonsSpacer = QSpacerItem(40, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.dialogButtonsLayout.addItem(self.dialogButtonsSpacer)

        self.acceptButton = QPushButton(HarmonicSpectrumEditorDialog)
        self.acceptButton.setObjectName(u"acceptButton")
        icon2 = QIcon()
        icon2.addFile(u":/Icons/icons/accept.png", QSize(), QIcon.Mode.Normal, QIcon.State.Off)
        self.acceptButton.setIcon(icon2)

        self.dialogButtonsLayout.addWidget(self.acceptButton)


        self.verticalLayout.addLayout(self.dialogButtonsLayout)


        self.retranslateUi(HarmonicSpectrumEditorDialog)

        self.acceptButton.setDefault(True)


        QMetaObject.connectSlotsByName(HarmonicSpectrumEditorDialog)
    # setupUi

    def retranslateUi(self, HarmonicSpectrumEditorDialog):
        HarmonicSpectrumEditorDialog.setWindowTitle(QCoreApplication.translate("HarmonicSpectrumEditorDialog", u"Harmonic spectrum", None))
        ___qtablewidgetitem = self.table.horizontalHeaderItem(0)
        ___qtablewidgetitem.setText(QCoreApplication.translate("HarmonicSpectrumEditorDialog", u"Order", None))
        ___qtablewidgetitem1 = self.table.horizontalHeaderItem(1)
        ___qtablewidgetitem1.setText(QCoreApplication.translate("HarmonicSpectrumEditorDialog", u"Magnitude (pu)", None))
        ___qtablewidgetitem2 = self.table.horizontalHeaderItem(2)
        ___qtablewidgetitem2.setText(QCoreApplication.translate("HarmonicSpectrumEditorDialog", u"Angle (degrees)", None))
#if QT_CONFIG(tooltip)
        self.addButton.setToolTip(QCoreApplication.translate("HarmonicSpectrumEditorDialog", u"Add row", None))
#endif // QT_CONFIG(tooltip)
        self.addButton.setText("")
#if QT_CONFIG(tooltip)
        self.removeButton.setToolTip(QCoreApplication.translate("HarmonicSpectrumEditorDialog", u"Remove selected rows", None))
#endif // QT_CONFIG(tooltip)
        self.removeButton.setText("")
        self.acceptButton.setText(QCoreApplication.translate("HarmonicSpectrumEditorDialog", u"OK", None))
    # retranslateUi

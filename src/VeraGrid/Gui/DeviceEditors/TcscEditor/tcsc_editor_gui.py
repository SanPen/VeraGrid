# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'tcsc_editor_gui.ui'
##
## Created by: Qt User Interface Compiler version 6.9.0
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
from PySide6.QtWidgets import (QApplication, QComboBox, QDoubleSpinBox, QFormLayout,
    QGroupBox, QHBoxLayout, QLabel, QPushButton,
    QSizePolicy, QSpacerItem, QVBoxLayout, QWidget)

class Ui_TcscEditorWidget(object):
    def setupUi(self, TcscEditorWidget):
        if not TcscEditorWidget.objectName():
            TcscEditorWidget.setObjectName(u"TcscEditorWidget")
        TcscEditorWidget.resize(420, 320)
        self.verticalLayout = QVBoxLayout(TcscEditorWidget)
        self.verticalLayout.setObjectName(u"verticalLayout")
        self.controlGroupBox = QGroupBox(TcscEditorWidget)
        self.controlGroupBox.setObjectName(u"controlGroupBox")
        self.formLayout = QFormLayout(self.controlGroupBox)
        self.formLayout.setObjectName(u"formLayout")
        self.controlModeLabel = QLabel(self.controlGroupBox)
        self.controlModeLabel.setObjectName(u"controlModeLabel")

        self.formLayout.setWidget(0, QFormLayout.ItemRole.LabelRole, self.controlModeLabel)

        self.controlModeComboBox = QComboBox(self.controlGroupBox)
        self.controlModeComboBox.setObjectName(u"controlModeComboBox")

        self.formLayout.setWidget(0, QFormLayout.ItemRole.FieldRole, self.controlModeComboBox)

        self.pfsetLabel = QLabel(self.controlGroupBox)
        self.pfsetLabel.setObjectName(u"pfsetLabel")

        self.formLayout.setWidget(1, QFormLayout.ItemRole.LabelRole, self.pfsetLabel)

        self.pfsetSpinBox = QDoubleSpinBox(self.controlGroupBox)
        self.pfsetSpinBox.setObjectName(u"pfsetSpinBox")
        self.pfsetSpinBox.setDecimals(3)
        self.pfsetSpinBox.setMinimum(-99999.000000000000000)
        self.pfsetSpinBox.setMaximum(99999.000000000000000)

        self.formLayout.setWidget(1, QFormLayout.ItemRole.FieldRole, self.pfsetSpinBox)

        self.rLabel = QLabel(self.controlGroupBox)
        self.rLabel.setObjectName(u"rLabel")

        self.formLayout.setWidget(2, QFormLayout.ItemRole.LabelRole, self.rLabel)

        self.rSpinBox = QDoubleSpinBox(self.controlGroupBox)
        self.rSpinBox.setObjectName(u"rSpinBox")
        self.rSpinBox.setDecimals(5)
        self.rSpinBox.setMinimum(0.000000000000000)
        self.rSpinBox.setMaximum(10.000000000000000)
        self.rSpinBox.setSingleStep(0.001000000000000)

        self.formLayout.setWidget(2, QFormLayout.ItemRole.FieldRole, self.rSpinBox)

        self.xLabel = QLabel(self.controlGroupBox)
        self.xLabel.setObjectName(u"xLabel")

        self.formLayout.setWidget(3, QFormLayout.ItemRole.LabelRole, self.xLabel)

        self.xSpinBox = QDoubleSpinBox(self.controlGroupBox)
        self.xSpinBox.setObjectName(u"xSpinBox")
        self.xSpinBox.setDecimals(5)
        self.xSpinBox.setMinimum(-10.000000000000000)
        self.xSpinBox.setMaximum(10.000000000000000)
        self.xSpinBox.setSingleStep(0.010000000000000)

        self.formLayout.setWidget(3, QFormLayout.ItemRole.FieldRole, self.xSpinBox)

        self.xminLabel = QLabel(self.controlGroupBox)
        self.xminLabel.setObjectName(u"xminLabel")

        self.formLayout.setWidget(4, QFormLayout.ItemRole.LabelRole, self.xminLabel)

        self.xminSpinBox = QDoubleSpinBox(self.controlGroupBox)
        self.xminSpinBox.setObjectName(u"xminSpinBox")
        self.xminSpinBox.setDecimals(5)
        self.xminSpinBox.setMinimum(-10.000000000000000)
        self.xminSpinBox.setMaximum(10.000000000000000)
        self.xminSpinBox.setSingleStep(0.010000000000000)

        self.formLayout.setWidget(4, QFormLayout.ItemRole.FieldRole, self.xminSpinBox)

        self.xmaxLabel = QLabel(self.controlGroupBox)
        self.xmaxLabel.setObjectName(u"xmaxLabel")

        self.formLayout.setWidget(5, QFormLayout.ItemRole.LabelRole, self.xmaxLabel)

        self.xmaxSpinBox = QDoubleSpinBox(self.controlGroupBox)
        self.xmaxSpinBox.setObjectName(u"xmaxSpinBox")
        self.xmaxSpinBox.setDecimals(5)
        self.xmaxSpinBox.setMinimum(-10.000000000000000)
        self.xmaxSpinBox.setMaximum(10.000000000000000)
        self.xmaxSpinBox.setSingleStep(0.010000000000000)

        self.formLayout.setWidget(5, QFormLayout.ItemRole.FieldRole, self.xmaxSpinBox)


        self.verticalLayout.addWidget(self.controlGroupBox)

        self.verticalSpacer = QSpacerItem(20, 20, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding)

        self.verticalLayout.addItem(self.verticalSpacer)

        self.buttonLayout = QHBoxLayout()
        self.buttonLayout.setObjectName(u"buttonLayout")
        self.horizontalSpacer = QSpacerItem(40, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.buttonLayout.addItem(self.horizontalSpacer)

        self.acceptButton = QPushButton(TcscEditorWidget)
        self.acceptButton.setObjectName(u"acceptButton")

        self.buttonLayout.addWidget(self.acceptButton)


        self.verticalLayout.addLayout(self.buttonLayout)


        self.retranslateUi(TcscEditorWidget)

        QMetaObject.connectSlotsByName(TcscEditorWidget)
    # setupUi

    def retranslateUi(self, TcscEditorWidget):
        TcscEditorWidget.setWindowTitle(QCoreApplication.translate("TcscEditorWidget", u"TCSC Control", None))
        self.controlGroupBox.setTitle(QCoreApplication.translate("TcscEditorWidget", u"TCSC Parameters & Limits", None))
        self.controlModeLabel.setText(QCoreApplication.translate("TcscEditorWidget", u"Control mode", None))
        self.pfsetLabel.setText(QCoreApplication.translate("TcscEditorWidget", u"Pfset (MW)", None))
        self.rLabel.setText(QCoreApplication.translate("TcscEditorWidget", u"R (p.u.)", None))
        self.xLabel.setText(QCoreApplication.translate("TcscEditorWidget", u"X (p.u.)", None))
        self.xminLabel.setText(QCoreApplication.translate("TcscEditorWidget", u"X_min (p.u.)", None))
        self.xmaxLabel.setText(QCoreApplication.translate("TcscEditorWidget", u"X_max (p.u.)", None))
        self.acceptButton.setText(QCoreApplication.translate("TcscEditorWidget", u"Apply", None))
    # retranslateUi


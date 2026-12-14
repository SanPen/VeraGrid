# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'ipfc_editor_gui.ui'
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
from PySide6.QtWidgets import (QApplication, QCheckBox, QDoubleSpinBox, QFormLayout,
    QGroupBox, QHBoxLayout, QLabel, QPushButton,
    QSizePolicy, QSpacerItem, QVBoxLayout, QWidget)

class Ui_IpfcEditorWidget(object):
    def setupUi(self, IpfcEditorWidget):
        if not IpfcEditorWidget.objectName():
            IpfcEditorWidget.setObjectName(u"IpfcEditorWidget")
        IpfcEditorWidget.resize(420, 320)
        self.verticalLayout = QVBoxLayout(IpfcEditorWidget)
        self.verticalLayout.setObjectName(u"verticalLayout")
        self.controlGroupBox = QGroupBox(IpfcEditorWidget)
        self.controlGroupBox.setObjectName(u"controlGroupBox")
        self.formLayout = QFormLayout(self.controlGroupBox)
        self.formLayout.setObjectName(u"formLayout")
        self.isMasterLabel = QLabel(self.controlGroupBox)
        self.isMasterLabel.setObjectName(u"isMasterLabel")

        self.formLayout.setWidget(0, QFormLayout.ItemRole.LabelRole, self.isMasterLabel)

        self.isMasterCheckBox = QCheckBox(self.controlGroupBox)
        self.isMasterCheckBox.setObjectName(u"isMasterCheckBox")

        self.formLayout.setWidget(0, QFormLayout.ItemRole.FieldRole, self.isMasterCheckBox)

        self.pfsetLabel = QLabel(self.controlGroupBox)
        self.pfsetLabel.setObjectName(u"pfsetLabel")

        self.formLayout.setWidget(1, QFormLayout.ItemRole.LabelRole, self.pfsetLabel)

        self.pfsetSpinBox = QDoubleSpinBox(self.controlGroupBox)
        self.pfsetSpinBox.setObjectName(u"pfsetSpinBox")
        self.pfsetSpinBox.setDecimals(3)
        self.pfsetSpinBox.setMinimum(-99999.000000000000000)
        self.pfsetSpinBox.setMaximum(99999.000000000000000)

        self.formLayout.setWidget(1, QFormLayout.ItemRole.FieldRole, self.pfsetSpinBox)

        self.qfsetLabel = QLabel(self.controlGroupBox)
        self.qfsetLabel.setObjectName(u"qfsetLabel")

        self.formLayout.setWidget(2, QFormLayout.ItemRole.LabelRole, self.qfsetLabel)

        self.qfsetSpinBox = QDoubleSpinBox(self.controlGroupBox)
        self.qfsetSpinBox.setObjectName(u"qfsetSpinBox")
        self.qfsetSpinBox.setDecimals(3)
        self.qfsetSpinBox.setMinimum(-99999.000000000000000)
        self.qfsetSpinBox.setMaximum(99999.000000000000000)

        self.formLayout.setWidget(2, QFormLayout.ItemRole.FieldRole, self.qfsetSpinBox)

        self.vcrMaxLabel = QLabel(self.controlGroupBox)
        self.vcrMaxLabel.setObjectName(u"vcrMaxLabel")

        self.formLayout.setWidget(3, QFormLayout.ItemRole.LabelRole, self.vcrMaxLabel)

        self.vcrMaxSpinBox = QDoubleSpinBox(self.controlGroupBox)
        self.vcrMaxSpinBox.setObjectName(u"vcrMaxSpinBox")
        self.vcrMaxSpinBox.setDecimals(4)
        self.vcrMaxSpinBox.setMinimum(0.000000000000000)
        self.vcrMaxSpinBox.setMaximum(99999.000000000000000)
        self.vcrMaxSpinBox.setSingleStep(0.050000000000000)

        self.formLayout.setWidget(3, QFormLayout.ItemRole.FieldRole, self.vcrMaxSpinBox)

        self.rLabel = QLabel(self.controlGroupBox)
        self.rLabel.setObjectName(u"rLabel")

        self.formLayout.setWidget(4, QFormLayout.ItemRole.LabelRole, self.rLabel)

        self.rSpinBox = QDoubleSpinBox(self.controlGroupBox)
        self.rSpinBox.setObjectName(u"rSpinBox")
        self.rSpinBox.setDecimals(5)
        self.rSpinBox.setMinimum(0.000000000000000)
        self.rSpinBox.setMaximum(10.000000000000000)
        self.rSpinBox.setSingleStep(0.001000000000000)

        self.formLayout.setWidget(4, QFormLayout.ItemRole.FieldRole, self.rSpinBox)

        self.xLabel = QLabel(self.controlGroupBox)
        self.xLabel.setObjectName(u"xLabel")

        self.formLayout.setWidget(5, QFormLayout.ItemRole.LabelRole, self.xLabel)

        self.xSpinBox = QDoubleSpinBox(self.controlGroupBox)
        self.xSpinBox.setObjectName(u"xSpinBox")
        self.xSpinBox.setDecimals(5)
        self.xSpinBox.setMinimum(-10.000000000000000)
        self.xSpinBox.setMaximum(10.000000000000000)
        self.xSpinBox.setSingleStep(0.010000000000000)

        self.formLayout.setWidget(5, QFormLayout.ItemRole.FieldRole, self.xSpinBox)


        self.verticalLayout.addWidget(self.controlGroupBox)

        self.verticalSpacer = QSpacerItem(20, 20, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding)

        self.verticalLayout.addItem(self.verticalSpacer)

        self.buttonLayout = QHBoxLayout()
        self.buttonLayout.setObjectName(u"buttonLayout")
        self.horizontalSpacer = QSpacerItem(40, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.buttonLayout.addItem(self.horizontalSpacer)

        self.acceptButton = QPushButton(IpfcEditorWidget)
        self.acceptButton.setObjectName(u"acceptButton")

        self.buttonLayout.addWidget(self.acceptButton)


        self.verticalLayout.addLayout(self.buttonLayout)


        self.retranslateUi(IpfcEditorWidget)

        QMetaObject.connectSlotsByName(IpfcEditorWidget)
    # setupUi

    def retranslateUi(self, IpfcEditorWidget):
        IpfcEditorWidget.setWindowTitle(QCoreApplication.translate("IpfcEditorWidget", u"IPFC Control", None))
        self.controlGroupBox.setTitle(QCoreApplication.translate("IpfcEditorWidget", u"IPFC Parameters & Limits", None))
        self.isMasterLabel.setText(QCoreApplication.translate("IpfcEditorWidget", u"Converter role", None))
        self.isMasterCheckBox.setText(QCoreApplication.translate("IpfcEditorWidget", u"Master converter", None))
        self.pfsetLabel.setText(QCoreApplication.translate("IpfcEditorWidget", u"Pfset (MW)", None))
        self.qfsetLabel.setText(QCoreApplication.translate("IpfcEditorWidget", u"Qfset (MVAr)", None))
        self.vcrMaxLabel.setText(QCoreApplication.translate("IpfcEditorWidget", u"Vcr_max (p.u.)", None))
        self.rLabel.setText(QCoreApplication.translate("IpfcEditorWidget", u"R (p.u.)", None))
        self.xLabel.setText(QCoreApplication.translate("IpfcEditorWidget", u"X (p.u.)", None))
        self.acceptButton.setText(QCoreApplication.translate("IpfcEditorWidget", u"Apply", None))
    # retranslateUi


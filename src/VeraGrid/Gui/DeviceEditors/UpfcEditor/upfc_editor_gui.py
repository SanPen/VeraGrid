# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'upfc_editor_gui.ui'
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

class Ui_UpfcEditorWidget(object):
    def setupUi(self, UpfcEditorWidget):
        if not UpfcEditorWidget.objectName():
            UpfcEditorWidget.setObjectName(u"UpfcEditorWidget")
        UpfcEditorWidget.resize(440, 400)
        self.verticalLayout = QVBoxLayout(UpfcEditorWidget)
        self.verticalLayout.setObjectName(u"verticalLayout")
        self.controlGroupBox = QGroupBox(UpfcEditorWidget)
        self.controlGroupBox.setObjectName(u"controlGroupBox")
        self.formLayout = QFormLayout(self.controlGroupBox)
        self.formLayout.setObjectName(u"formLayout")
        self.controlModeLabel = QLabel(self.controlGroupBox)
        self.controlModeLabel.setObjectName(u"controlModeLabel")

        self.formLayout.setWidget(0, QFormLayout.ItemRole.LabelRole, self.controlModeLabel)

        self.controlModeComboBox = QComboBox(self.controlGroupBox)
        self.controlModeComboBox.setObjectName(u"controlModeComboBox")

        self.formLayout.setWidget(0, QFormLayout.ItemRole.FieldRole, self.controlModeComboBox)

        self.vshLabel = QLabel(self.controlGroupBox)
        self.vshLabel.setObjectName(u"vshLabel")

        self.formLayout.setWidget(1, QFormLayout.ItemRole.LabelRole, self.vshLabel)

        self.vshSpinBox = QDoubleSpinBox(self.controlGroupBox)
        self.vshSpinBox.setObjectName(u"vshSpinBox")
        self.vshSpinBox.setDecimals(4)
        self.vshSpinBox.setMinimum(0.000000000000000)
        self.vshSpinBox.setMaximum(2.000000000000000)
        self.vshSpinBox.setSingleStep(0.010000000000000)

        self.formLayout.setWidget(1, QFormLayout.ItemRole.FieldRole, self.vshSpinBox)

        self.pfsetLabel = QLabel(self.controlGroupBox)
        self.pfsetLabel.setObjectName(u"pfsetLabel")

        self.formLayout.setWidget(2, QFormLayout.ItemRole.LabelRole, self.pfsetLabel)

        self.pfsetSpinBox = QDoubleSpinBox(self.controlGroupBox)
        self.pfsetSpinBox.setObjectName(u"pfsetSpinBox")
        self.pfsetSpinBox.setDecimals(3)
        self.pfsetSpinBox.setMinimum(-99999.000000000000000)
        self.pfsetSpinBox.setMaximum(99999.000000000000000)

        self.formLayout.setWidget(2, QFormLayout.ItemRole.FieldRole, self.pfsetSpinBox)

        self.qfsetLabel = QLabel(self.controlGroupBox)
        self.qfsetLabel.setObjectName(u"qfsetLabel")

        self.formLayout.setWidget(3, QFormLayout.ItemRole.LabelRole, self.qfsetLabel)

        self.qfsetSpinBox = QDoubleSpinBox(self.controlGroupBox)
        self.qfsetSpinBox.setObjectName(u"qfsetSpinBox")
        self.qfsetSpinBox.setDecimals(3)
        self.qfsetSpinBox.setMinimum(-99999.000000000000000)
        self.qfsetSpinBox.setMaximum(99999.000000000000000)

        self.formLayout.setWidget(3, QFormLayout.ItemRole.FieldRole, self.qfsetSpinBox)

        self.qshMinLabel = QLabel(self.controlGroupBox)
        self.qshMinLabel.setObjectName(u"qshMinLabel")

        self.formLayout.setWidget(4, QFormLayout.ItemRole.LabelRole, self.qshMinLabel)

        self.qshMinSpinBox = QDoubleSpinBox(self.controlGroupBox)
        self.qshMinSpinBox.setObjectName(u"qshMinSpinBox")
        self.qshMinSpinBox.setDecimals(3)
        self.qshMinSpinBox.setMinimum(-99999.000000000000000)
        self.qshMinSpinBox.setMaximum(99999.000000000000000)

        self.formLayout.setWidget(4, QFormLayout.ItemRole.FieldRole, self.qshMinSpinBox)

        self.qshMaxLabel = QLabel(self.controlGroupBox)
        self.qshMaxLabel.setObjectName(u"qshMaxLabel")

        self.formLayout.setWidget(5, QFormLayout.ItemRole.LabelRole, self.qshMaxLabel)

        self.qshMaxSpinBox = QDoubleSpinBox(self.controlGroupBox)
        self.qshMaxSpinBox.setObjectName(u"qshMaxSpinBox")
        self.qshMaxSpinBox.setDecimals(3)
        self.qshMaxSpinBox.setMinimum(-99999.000000000000000)
        self.qshMaxSpinBox.setMaximum(99999.000000000000000)

        self.formLayout.setWidget(5, QFormLayout.ItemRole.FieldRole, self.qshMaxSpinBox)

        self.vcrMaxLabel = QLabel(self.controlGroupBox)
        self.vcrMaxLabel.setObjectName(u"vcrMaxLabel")

        self.formLayout.setWidget(6, QFormLayout.ItemRole.LabelRole, self.vcrMaxLabel)

        self.vcrMaxSpinBox = QDoubleSpinBox(self.controlGroupBox)
        self.vcrMaxSpinBox.setObjectName(u"vcrMaxSpinBox")
        self.vcrMaxSpinBox.setDecimals(4)
        self.vcrMaxSpinBox.setMinimum(0.000000000000000)
        self.vcrMaxSpinBox.setMaximum(99999.000000000000000)
        self.vcrMaxSpinBox.setSingleStep(0.050000000000000)

        self.formLayout.setWidget(6, QFormLayout.ItemRole.FieldRole, self.vcrMaxSpinBox)

        self.vcrMagLabel = QLabel(self.controlGroupBox)
        self.vcrMagLabel.setObjectName(u"vcrMagLabel")

        self.formLayout.setWidget(7, QFormLayout.ItemRole.LabelRole, self.vcrMagLabel)

        self.vcrMagSpinBox = QDoubleSpinBox(self.controlGroupBox)
        self.vcrMagSpinBox.setObjectName(u"vcrMagSpinBox")
        self.vcrMagSpinBox.setDecimals(4)
        self.vcrMagSpinBox.setMinimum(0.000000000000000)
        self.vcrMagSpinBox.setMaximum(2.000000000000000)
        self.vcrMagSpinBox.setSingleStep(0.010000000000000)

        self.formLayout.setWidget(7, QFormLayout.ItemRole.FieldRole, self.vcrMagSpinBox)

        self.vcrAngleLabel = QLabel(self.controlGroupBox)
        self.vcrAngleLabel.setObjectName(u"vcrAngleLabel")

        self.formLayout.setWidget(8, QFormLayout.ItemRole.LabelRole, self.vcrAngleLabel)

        self.vcrAngleSpinBox = QDoubleSpinBox(self.controlGroupBox)
        self.vcrAngleSpinBox.setObjectName(u"vcrAngleSpinBox")
        self.vcrAngleSpinBox.setDecimals(2)
        self.vcrAngleSpinBox.setMinimum(-180.000000000000000)
        self.vcrAngleSpinBox.setMaximum(180.000000000000000)

        self.formLayout.setWidget(8, QFormLayout.ItemRole.FieldRole, self.vcrAngleSpinBox)


        self.verticalLayout.addWidget(self.controlGroupBox)

        self.verticalSpacer = QSpacerItem(20, 20, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding)

        self.verticalLayout.addItem(self.verticalSpacer)

        self.buttonLayout = QHBoxLayout()
        self.buttonLayout.setObjectName(u"buttonLayout")
        self.horizontalSpacer = QSpacerItem(40, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.buttonLayout.addItem(self.horizontalSpacer)

        self.acceptButton = QPushButton(UpfcEditorWidget)
        self.acceptButton.setObjectName(u"acceptButton")

        self.buttonLayout.addWidget(self.acceptButton)


        self.verticalLayout.addLayout(self.buttonLayout)


        self.retranslateUi(UpfcEditorWidget)

        QMetaObject.connectSlotsByName(UpfcEditorWidget)
    # setupUi

    def retranslateUi(self, UpfcEditorWidget):
        UpfcEditorWidget.setWindowTitle(QCoreApplication.translate("UpfcEditorWidget", u"UPFC Control", None))
        self.controlGroupBox.setTitle(QCoreApplication.translate("UpfcEditorWidget", u"UPFC Control & Limits", None))
        self.controlModeLabel.setText(QCoreApplication.translate("UpfcEditorWidget", u"Control mode", None))
        self.vshLabel.setText(QCoreApplication.translate("UpfcEditorWidget", u"Vsh (p.u.)", None))
        self.pfsetLabel.setText(QCoreApplication.translate("UpfcEditorWidget", u"Pfset (MW)", None))
        self.qfsetLabel.setText(QCoreApplication.translate("UpfcEditorWidget", u"Qfset (MVAr)", None))
        self.qshMinLabel.setText(QCoreApplication.translate("UpfcEditorWidget", u"Qsh_min (MVAr)", None))
        self.qshMaxLabel.setText(QCoreApplication.translate("UpfcEditorWidget", u"Qsh_max (MVAr)", None))
        self.vcrMaxLabel.setText(QCoreApplication.translate("UpfcEditorWidget", u"Vcr_max (p.u.)", None))
        self.vcrMagLabel.setText(QCoreApplication.translate("UpfcEditorWidget", u"Vcr_mag (p.u.)", None))
        self.vcrAngleLabel.setText(QCoreApplication.translate("UpfcEditorWidget", u"Vcr_angle (deg)", None))
        self.acceptButton.setText(QCoreApplication.translate("UpfcEditorWidget", u"Apply", None))
    # retranslateUi


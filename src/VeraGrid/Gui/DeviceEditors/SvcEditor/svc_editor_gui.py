# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'svc_editor_gui.ui'
##
## Created by: Qt User Interface Compiler version 6.11.2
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

class Ui_SvcEditorWidget(object):
    def setupUi(self, SvcEditorWidget):
        if not SvcEditorWidget.objectName():
            SvcEditorWidget.setObjectName(u"SvcEditorWidget")
        SvcEditorWidget.resize(420, 300)
        self.verticalLayout = QVBoxLayout(SvcEditorWidget)
        self.verticalLayout.setObjectName(u"verticalLayout")
        self.controlGroupBox = QGroupBox(SvcEditorWidget)
        self.controlGroupBox.setObjectName(u"controlGroupBox")
        self.formLayout = QFormLayout(self.controlGroupBox)
        self.formLayout.setObjectName(u"formLayout")
        self.isControlledLabel = QLabel(self.controlGroupBox)
        self.isControlledLabel.setObjectName(u"isControlledLabel")

        self.formLayout.setWidget(0, QFormLayout.ItemRole.LabelRole, self.isControlledLabel)

        self.isControlledCheckBox = QCheckBox(self.controlGroupBox)
        self.isControlledCheckBox.setObjectName(u"isControlledCheckBox")

        self.formLayout.setWidget(0, QFormLayout.ItemRole.FieldRole, self.isControlledCheckBox)

        self.vsetLabel = QLabel(self.controlGroupBox)
        self.vsetLabel.setObjectName(u"vsetLabel")

        self.formLayout.setWidget(1, QFormLayout.ItemRole.LabelRole, self.vsetLabel)

        self.vsetSpinBox = QDoubleSpinBox(self.controlGroupBox)
        self.vsetSpinBox.setObjectName(u"vsetSpinBox")
        self.vsetSpinBox.setDecimals(4)
        self.vsetSpinBox.setMinimum(0.000000000000000)
        self.vsetSpinBox.setMaximum(2.000000000000000)
        self.vsetSpinBox.setSingleStep(0.010000000000000)

        self.formLayout.setWidget(1, QFormLayout.ItemRole.FieldRole, self.vsetSpinBox)

        self.bsetLabel = QLabel(self.controlGroupBox)
        self.bsetLabel.setObjectName(u"bsetLabel")

        self.formLayout.setWidget(2, QFormLayout.ItemRole.LabelRole, self.bsetLabel)

        self.bsetSpinBox = QDoubleSpinBox(self.controlGroupBox)
        self.bsetSpinBox.setObjectName(u"bsetSpinBox")
        self.bsetSpinBox.setDecimals(3)
        self.bsetSpinBox.setMinimum(-99999.000000000000000)
        self.bsetSpinBox.setMaximum(99999.000000000000000)

        self.formLayout.setWidget(2, QFormLayout.ItemRole.FieldRole, self.bsetSpinBox)

        self.bminLabel = QLabel(self.controlGroupBox)
        self.bminLabel.setObjectName(u"bminLabel")

        self.formLayout.setWidget(3, QFormLayout.ItemRole.LabelRole, self.bminLabel)

        self.bminSpinBox = QDoubleSpinBox(self.controlGroupBox)
        self.bminSpinBox.setObjectName(u"bminSpinBox")
        self.bminSpinBox.setDecimals(3)
        self.bminSpinBox.setMinimum(-99999.000000000000000)
        self.bminSpinBox.setMaximum(99999.000000000000000)

        self.formLayout.setWidget(3, QFormLayout.ItemRole.FieldRole, self.bminSpinBox)

        self.bmaxLabel = QLabel(self.controlGroupBox)
        self.bmaxLabel.setObjectName(u"bmaxLabel")

        self.formLayout.setWidget(4, QFormLayout.ItemRole.LabelRole, self.bmaxLabel)

        self.bmaxSpinBox = QDoubleSpinBox(self.controlGroupBox)
        self.bmaxSpinBox.setObjectName(u"bmaxSpinBox")
        self.bmaxSpinBox.setDecimals(3)
        self.bmaxSpinBox.setMinimum(-99999.000000000000000)
        self.bmaxSpinBox.setMaximum(99999.000000000000000)

        self.formLayout.setWidget(4, QFormLayout.ItemRole.FieldRole, self.bmaxSpinBox)


        self.verticalLayout.addWidget(self.controlGroupBox)

        self.verticalSpacer = QSpacerItem(20, 20, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding)

        self.verticalLayout.addItem(self.verticalSpacer)

        self.buttonLayout = QHBoxLayout()
        self.buttonLayout.setObjectName(u"buttonLayout")
        self.horizontalSpacer = QSpacerItem(40, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.buttonLayout.addItem(self.horizontalSpacer)

        self.acceptButton = QPushButton(SvcEditorWidget)
        self.acceptButton.setObjectName(u"acceptButton")

        self.buttonLayout.addWidget(self.acceptButton)


        self.verticalLayout.addLayout(self.buttonLayout)


        self.retranslateUi(SvcEditorWidget)

        QMetaObject.connectSlotsByName(SvcEditorWidget)
    # setupUi

    def retranslateUi(self, SvcEditorWidget):
        SvcEditorWidget.setWindowTitle(QCoreApplication.translate("SvcEditorWidget", u"SVC Control", None))
        self.controlGroupBox.setTitle(QCoreApplication.translate("SvcEditorWidget", u"SVC Control & Susceptance Limits", None))
        self.isControlledLabel.setText(QCoreApplication.translate("SvcEditorWidget", u"Voltage control", None))
        self.isControlledCheckBox.setText(QCoreApplication.translate("SvcEditorWidget", u"Regulate Vset", None))
        self.vsetLabel.setText(QCoreApplication.translate("SvcEditorWidget", u"Vset (p.u.)", None))
        self.bsetLabel.setText(QCoreApplication.translate("SvcEditorWidget", u"Bset (MVAr @ 1 p.u.)", None))
        self.bminLabel.setText(QCoreApplication.translate("SvcEditorWidget", u"Bmin (MVAr @ 1 p.u.)", None))
        self.bmaxLabel.setText(QCoreApplication.translate("SvcEditorWidget", u"Bmax (MVAr @ 1 p.u.)", None))
        self.acceptButton.setText(QCoreApplication.translate("SvcEditorWidget", u"Apply", None))
    # retranslateUi


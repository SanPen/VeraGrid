# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'statcom_editor_gui.ui'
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

class Ui_StatcomEditorWidget(object):
    def setupUi(self, StatcomEditorWidget):
        if not StatcomEditorWidget.objectName():
            StatcomEditorWidget.setObjectName(u"StatcomEditorWidget")
        StatcomEditorWidget.resize(420, 320)
        self.verticalLayout = QVBoxLayout(StatcomEditorWidget)
        self.verticalLayout.setObjectName(u"verticalLayout")
        self.controlGroupBox = QGroupBox(StatcomEditorWidget)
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

        self.qsetLabel = QLabel(self.controlGroupBox)
        self.qsetLabel.setObjectName(u"qsetLabel")

        self.formLayout.setWidget(2, QFormLayout.ItemRole.LabelRole, self.qsetLabel)

        self.qsetSpinBox = QDoubleSpinBox(self.controlGroupBox)
        self.qsetSpinBox.setObjectName(u"qsetSpinBox")
        self.qsetSpinBox.setDecimals(3)
        self.qsetSpinBox.setMinimum(-99999.000000000000000)
        self.qsetSpinBox.setMaximum(99999.000000000000000)

        self.formLayout.setWidget(2, QFormLayout.ItemRole.FieldRole, self.qsetSpinBox)

        self.qminLabel = QLabel(self.controlGroupBox)
        self.qminLabel.setObjectName(u"qminLabel")

        self.formLayout.setWidget(3, QFormLayout.ItemRole.LabelRole, self.qminLabel)

        self.qminSpinBox = QDoubleSpinBox(self.controlGroupBox)
        self.qminSpinBox.setObjectName(u"qminSpinBox")
        self.qminSpinBox.setDecimals(3)
        self.qminSpinBox.setMinimum(-99999.000000000000000)
        self.qminSpinBox.setMaximum(99999.000000000000000)

        self.formLayout.setWidget(3, QFormLayout.ItemRole.FieldRole, self.qminSpinBox)

        self.qmaxLabel = QLabel(self.controlGroupBox)
        self.qmaxLabel.setObjectName(u"qmaxLabel")

        self.formLayout.setWidget(4, QFormLayout.ItemRole.LabelRole, self.qmaxLabel)

        self.qmaxSpinBox = QDoubleSpinBox(self.controlGroupBox)
        self.qmaxSpinBox.setObjectName(u"qmaxSpinBox")
        self.qmaxSpinBox.setDecimals(3)
        self.qmaxSpinBox.setMinimum(-99999.000000000000000)
        self.qmaxSpinBox.setMaximum(99999.000000000000000)

        self.formLayout.setWidget(4, QFormLayout.ItemRole.FieldRole, self.qmaxSpinBox)

        self.snomLabel = QLabel(self.controlGroupBox)
        self.snomLabel.setObjectName(u"snomLabel")

        self.formLayout.setWidget(5, QFormLayout.ItemRole.LabelRole, self.snomLabel)

        self.snomSpinBox = QDoubleSpinBox(self.controlGroupBox)
        self.snomSpinBox.setObjectName(u"snomSpinBox")
        self.snomSpinBox.setDecimals(3)
        self.snomSpinBox.setMinimum(0.000000000000000)
        self.snomSpinBox.setMaximum(99999.000000000000000)

        self.formLayout.setWidget(5, QFormLayout.ItemRole.FieldRole, self.snomSpinBox)


        self.verticalLayout.addWidget(self.controlGroupBox)

        self.verticalSpacer = QSpacerItem(20, 20, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding)

        self.verticalLayout.addItem(self.verticalSpacer)

        self.buttonLayout = QHBoxLayout()
        self.buttonLayout.setObjectName(u"buttonLayout")
        self.horizontalSpacer = QSpacerItem(40, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.buttonLayout.addItem(self.horizontalSpacer)

        self.acceptButton = QPushButton(StatcomEditorWidget)
        self.acceptButton.setObjectName(u"acceptButton")

        self.buttonLayout.addWidget(self.acceptButton)


        self.verticalLayout.addLayout(self.buttonLayout)


        self.retranslateUi(StatcomEditorWidget)

        QMetaObject.connectSlotsByName(StatcomEditorWidget)
    # setupUi

    def retranslateUi(self, StatcomEditorWidget):
        StatcomEditorWidget.setWindowTitle(QCoreApplication.translate("StatcomEditorWidget", u"STATCOM Control", None))
        self.controlGroupBox.setTitle(QCoreApplication.translate("StatcomEditorWidget", u"STATCOM Control & Ratings", None))
        self.isControlledLabel.setText(QCoreApplication.translate("StatcomEditorWidget", u"Voltage control", None))
        self.isControlledCheckBox.setText(QCoreApplication.translate("StatcomEditorWidget", u"Regulate Vset", None))
        self.vsetLabel.setText(QCoreApplication.translate("StatcomEditorWidget", u"Vset (p.u.)", None))
        self.qsetLabel.setText(QCoreApplication.translate("StatcomEditorWidget", u"Qset (MVAr)", None))
        self.qminLabel.setText(QCoreApplication.translate("StatcomEditorWidget", u"Qmin (MVAr)", None))
        self.qmaxLabel.setText(QCoreApplication.translate("StatcomEditorWidget", u"Qmax (MVAr)", None))
        self.snomLabel.setText(QCoreApplication.translate("StatcomEditorWidget", u"Snom (MVA)", None))
        self.acceptButton.setText(QCoreApplication.translate("StatcomEditorWidget", u"Apply", None))
    # retranslateUi


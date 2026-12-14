# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'synchronous_compensator_editor_gui.ui'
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

class Ui_SynchronousCompensatorEditorWidget(object):
    def setupUi(self, SynchronousCompensatorEditorWidget):
        if not SynchronousCompensatorEditorWidget.objectName():
            SynchronousCompensatorEditorWidget.setObjectName(u"SynchronousCompensatorEditorWidget")
        SynchronousCompensatorEditorWidget.resize(440, 460)
        self.verticalLayout = QVBoxLayout(SynchronousCompensatorEditorWidget)
        self.verticalLayout.setObjectName(u"verticalLayout")
        self.controlGroupBox = QGroupBox(SynchronousCompensatorEditorWidget)
        self.controlGroupBox.setObjectName(u"controlGroupBox")
        self.controlFormLayout = QFormLayout(self.controlGroupBox)
        self.controlFormLayout.setObjectName(u"controlFormLayout")
        self.isControlledLabel = QLabel(self.controlGroupBox)
        self.isControlledLabel.setObjectName(u"isControlledLabel")

        self.controlFormLayout.setWidget(0, QFormLayout.ItemRole.LabelRole, self.isControlledLabel)

        self.isControlledCheckBox = QCheckBox(self.controlGroupBox)
        self.isControlledCheckBox.setObjectName(u"isControlledCheckBox")

        self.controlFormLayout.setWidget(0, QFormLayout.ItemRole.FieldRole, self.isControlledCheckBox)

        self.vsetLabel = QLabel(self.controlGroupBox)
        self.vsetLabel.setObjectName(u"vsetLabel")

        self.controlFormLayout.setWidget(1, QFormLayout.ItemRole.LabelRole, self.vsetLabel)

        self.vsetSpinBox = QDoubleSpinBox(self.controlGroupBox)
        self.vsetSpinBox.setObjectName(u"vsetSpinBox")
        self.vsetSpinBox.setDecimals(4)
        self.vsetSpinBox.setMinimum(0.000000000000000)
        self.vsetSpinBox.setMaximum(2.000000000000000)
        self.vsetSpinBox.setSingleStep(0.010000000000000)

        self.controlFormLayout.setWidget(1, QFormLayout.ItemRole.FieldRole, self.vsetSpinBox)

        self.qsetLabel = QLabel(self.controlGroupBox)
        self.qsetLabel.setObjectName(u"qsetLabel")

        self.controlFormLayout.setWidget(2, QFormLayout.ItemRole.LabelRole, self.qsetLabel)

        self.qsetSpinBox = QDoubleSpinBox(self.controlGroupBox)
        self.qsetSpinBox.setObjectName(u"qsetSpinBox")
        self.qsetSpinBox.setDecimals(3)
        self.qsetSpinBox.setMinimum(-99999.000000000000000)
        self.qsetSpinBox.setMaximum(99999.000000000000000)

        self.controlFormLayout.setWidget(2, QFormLayout.ItemRole.FieldRole, self.qsetSpinBox)

        self.qminLabel = QLabel(self.controlGroupBox)
        self.qminLabel.setObjectName(u"qminLabel")

        self.controlFormLayout.setWidget(3, QFormLayout.ItemRole.LabelRole, self.qminLabel)

        self.qminSpinBox = QDoubleSpinBox(self.controlGroupBox)
        self.qminSpinBox.setObjectName(u"qminSpinBox")
        self.qminSpinBox.setDecimals(3)
        self.qminSpinBox.setMinimum(-99999.000000000000000)
        self.qminSpinBox.setMaximum(99999.000000000000000)

        self.controlFormLayout.setWidget(3, QFormLayout.ItemRole.FieldRole, self.qminSpinBox)

        self.qmaxLabel = QLabel(self.controlGroupBox)
        self.qmaxLabel.setObjectName(u"qmaxLabel")

        self.controlFormLayout.setWidget(4, QFormLayout.ItemRole.LabelRole, self.qmaxLabel)

        self.qmaxSpinBox = QDoubleSpinBox(self.controlGroupBox)
        self.qmaxSpinBox.setObjectName(u"qmaxSpinBox")
        self.qmaxSpinBox.setDecimals(3)
        self.qmaxSpinBox.setMinimum(-99999.000000000000000)
        self.qmaxSpinBox.setMaximum(99999.000000000000000)

        self.controlFormLayout.setWidget(4, QFormLayout.ItemRole.FieldRole, self.qmaxSpinBox)

        self.snomLabel = QLabel(self.controlGroupBox)
        self.snomLabel.setObjectName(u"snomLabel")

        self.controlFormLayout.setWidget(5, QFormLayout.ItemRole.LabelRole, self.snomLabel)

        self.snomSpinBox = QDoubleSpinBox(self.controlGroupBox)
        self.snomSpinBox.setObjectName(u"snomSpinBox")
        self.snomSpinBox.setDecimals(3)
        self.snomSpinBox.setMinimum(0.000000000000000)
        self.snomSpinBox.setMaximum(99999.000000000000000)

        self.controlFormLayout.setWidget(5, QFormLayout.ItemRole.FieldRole, self.snomSpinBox)

        self.hLabel = QLabel(self.controlGroupBox)
        self.hLabel.setObjectName(u"hLabel")

        self.controlFormLayout.setWidget(6, QFormLayout.ItemRole.LabelRole, self.hLabel)

        self.hSpinBox = QDoubleSpinBox(self.controlGroupBox)
        self.hSpinBox.setObjectName(u"hSpinBox")
        self.hSpinBox.setDecimals(3)
        self.hSpinBox.setMinimum(0.000000000000000)
        self.hSpinBox.setMaximum(1000.000000000000000)

        self.controlFormLayout.setWidget(6, QFormLayout.ItemRole.FieldRole, self.hSpinBox)


        self.verticalLayout.addWidget(self.controlGroupBox)

        self.seqGroupBox = QGroupBox(SynchronousCompensatorEditorWidget)
        self.seqGroupBox.setObjectName(u"seqGroupBox")
        self.seqFormLayout = QFormLayout(self.seqGroupBox)
        self.seqFormLayout.setObjectName(u"seqFormLayout")
        self.r1Label = QLabel(self.seqGroupBox)
        self.r1Label.setObjectName(u"r1Label")

        self.seqFormLayout.setWidget(0, QFormLayout.ItemRole.LabelRole, self.r1Label)

        self.r1SpinBox = QDoubleSpinBox(self.seqGroupBox)
        self.r1SpinBox.setObjectName(u"r1SpinBox")
        self.r1SpinBox.setDecimals(5)
        self.r1SpinBox.setMaximum(100.000000000000000)

        self.seqFormLayout.setWidget(0, QFormLayout.ItemRole.FieldRole, self.r1SpinBox)

        self.x1Label = QLabel(self.seqGroupBox)
        self.x1Label.setObjectName(u"x1Label")

        self.seqFormLayout.setWidget(1, QFormLayout.ItemRole.LabelRole, self.x1Label)

        self.x1SpinBox = QDoubleSpinBox(self.seqGroupBox)
        self.x1SpinBox.setObjectName(u"x1SpinBox")
        self.x1SpinBox.setDecimals(5)
        self.x1SpinBox.setMaximum(100.000000000000000)

        self.seqFormLayout.setWidget(1, QFormLayout.ItemRole.FieldRole, self.x1SpinBox)

        self.r0Label = QLabel(self.seqGroupBox)
        self.r0Label.setObjectName(u"r0Label")

        self.seqFormLayout.setWidget(2, QFormLayout.ItemRole.LabelRole, self.r0Label)

        self.r0SpinBox = QDoubleSpinBox(self.seqGroupBox)
        self.r0SpinBox.setObjectName(u"r0SpinBox")
        self.r0SpinBox.setDecimals(5)
        self.r0SpinBox.setMaximum(100.000000000000000)

        self.seqFormLayout.setWidget(2, QFormLayout.ItemRole.FieldRole, self.r0SpinBox)

        self.x0Label = QLabel(self.seqGroupBox)
        self.x0Label.setObjectName(u"x0Label")

        self.seqFormLayout.setWidget(3, QFormLayout.ItemRole.LabelRole, self.x0Label)

        self.x0SpinBox = QDoubleSpinBox(self.seqGroupBox)
        self.x0SpinBox.setObjectName(u"x0SpinBox")
        self.x0SpinBox.setDecimals(5)
        self.x0SpinBox.setMaximum(100.000000000000000)

        self.seqFormLayout.setWidget(3, QFormLayout.ItemRole.FieldRole, self.x0SpinBox)

        self.r2Label = QLabel(self.seqGroupBox)
        self.r2Label.setObjectName(u"r2Label")

        self.seqFormLayout.setWidget(4, QFormLayout.ItemRole.LabelRole, self.r2Label)

        self.r2SpinBox = QDoubleSpinBox(self.seqGroupBox)
        self.r2SpinBox.setObjectName(u"r2SpinBox")
        self.r2SpinBox.setDecimals(5)
        self.r2SpinBox.setMaximum(100.000000000000000)

        self.seqFormLayout.setWidget(4, QFormLayout.ItemRole.FieldRole, self.r2SpinBox)

        self.x2Label = QLabel(self.seqGroupBox)
        self.x2Label.setObjectName(u"x2Label")

        self.seqFormLayout.setWidget(5, QFormLayout.ItemRole.LabelRole, self.x2Label)

        self.x2SpinBox = QDoubleSpinBox(self.seqGroupBox)
        self.x2SpinBox.setObjectName(u"x2SpinBox")
        self.x2SpinBox.setDecimals(5)
        self.x2SpinBox.setMaximum(100.000000000000000)

        self.seqFormLayout.setWidget(5, QFormLayout.ItemRole.FieldRole, self.x2SpinBox)


        self.verticalLayout.addWidget(self.seqGroupBox)

        self.verticalSpacer = QSpacerItem(20, 20, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding)

        self.verticalLayout.addItem(self.verticalSpacer)

        self.buttonLayout = QHBoxLayout()
        self.buttonLayout.setObjectName(u"buttonLayout")
        self.horizontalSpacer = QSpacerItem(40, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.buttonLayout.addItem(self.horizontalSpacer)

        self.acceptButton = QPushButton(SynchronousCompensatorEditorWidget)
        self.acceptButton.setObjectName(u"acceptButton")

        self.buttonLayout.addWidget(self.acceptButton)


        self.verticalLayout.addLayout(self.buttonLayout)


        self.retranslateUi(SynchronousCompensatorEditorWidget)

        QMetaObject.connectSlotsByName(SynchronousCompensatorEditorWidget)
    # setupUi

    def retranslateUi(self, SynchronousCompensatorEditorWidget):
        SynchronousCompensatorEditorWidget.setWindowTitle(QCoreApplication.translate("SynchronousCompensatorEditorWidget", u"Synchronous Compensator", None))
        self.controlGroupBox.setTitle(QCoreApplication.translate("SynchronousCompensatorEditorWidget", u"Control & Ratings", None))
        self.isControlledLabel.setText(QCoreApplication.translate("SynchronousCompensatorEditorWidget", u"Voltage control", None))
        self.isControlledCheckBox.setText(QCoreApplication.translate("SynchronousCompensatorEditorWidget", u"Regulate Vset", None))
        self.vsetLabel.setText(QCoreApplication.translate("SynchronousCompensatorEditorWidget", u"Vset (p.u.)", None))
        self.qsetLabel.setText(QCoreApplication.translate("SynchronousCompensatorEditorWidget", u"Qset (MVAr)", None))
        self.qminLabel.setText(QCoreApplication.translate("SynchronousCompensatorEditorWidget", u"Qmin (MVAr)", None))
        self.qmaxLabel.setText(QCoreApplication.translate("SynchronousCompensatorEditorWidget", u"Qmax (MVAr)", None))
        self.snomLabel.setText(QCoreApplication.translate("SynchronousCompensatorEditorWidget", u"Snom (MVA)", None))
        self.hLabel.setText(QCoreApplication.translate("SynchronousCompensatorEditorWidget", u"Inertia H (s)", None))
        self.seqGroupBox.setTitle(QCoreApplication.translate("SynchronousCompensatorEditorWidget", u"Sequence Impedances (p.u. on Snom)", None))
        self.r1Label.setText(QCoreApplication.translate("SynchronousCompensatorEditorWidget", u"R1", None))
        self.x1Label.setText(QCoreApplication.translate("SynchronousCompensatorEditorWidget", u"X1", None))
        self.r0Label.setText(QCoreApplication.translate("SynchronousCompensatorEditorWidget", u"R0", None))
        self.x0Label.setText(QCoreApplication.translate("SynchronousCompensatorEditorWidget", u"X0", None))
        self.r2Label.setText(QCoreApplication.translate("SynchronousCompensatorEditorWidget", u"R2", None))
        self.x2Label.setText(QCoreApplication.translate("SynchronousCompensatorEditorWidget", u"X2", None))
        self.acceptButton.setText(QCoreApplication.translate("SynchronousCompensatorEditorWidget", u"Apply", None))
    # retranslateUi


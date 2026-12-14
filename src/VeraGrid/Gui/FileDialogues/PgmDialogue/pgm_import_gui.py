# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'pgm_import_gui.ui'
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
from PySide6.QtWidgets import (QApplication, QCheckBox, QDateTimeEdit, QDialog,
    QDoubleSpinBox, QFormLayout, QFrame, QHBoxLayout,
    QLabel, QLineEdit, QPushButton, QSizePolicy,
    QSpacerItem, QSpinBox, QVBoxLayout, QWidget)
from VeraGrid.Gui.Icons.icons_rc import *

class Ui_Form(object):
    def setupUi(self, Form):
        if not Form.objectName():
            Form.setObjectName(u"Form")
        icon = QIcon()
        icon.addFile(u":/Icons/icons/pgm.png", QSize(), QIcon.Mode.Normal, QIcon.State.Off)
        Form.setWindowIcon(icon)
        self.verticalLayout = QVBoxLayout(Form)
        self.verticalLayout.setSpacing(12)
        self.verticalLayout.setObjectName(u"verticalLayout")
        self.verticalLayout.setContentsMargins(16, 16, 16, 16)
        self.header_frame = QFrame(Form)
        self.header_frame.setObjectName(u"header_frame")
        self.header_frame.setFrameShape(QFrame.Shape.NoFrame)
        self.header_frame.setMinimumSize(QSize(0, 24))
        self.header_frame.setMaximumSize(QSize(16777215, 24))
        self.header_layout = QHBoxLayout(self.header_frame)
        self.header_layout.setSpacing(6)
        self.header_layout.setObjectName(u"header_layout")
        self.header_layout.setContentsMargins(0, 0, 0, 0)
        self.icon_label = QLabel(self.header_frame)
        self.icon_label.setObjectName(u"icon_label")
        self.icon_label.setMaximumSize(QSize(24, 24))
        self.icon_label.setMinimumSize(QSize(24, 24))
        self.icon_label.setPixmap(QPixmap(u":/Icons/icons/pgm.png"))
        self.icon_label.setScaledContents(True)

        self.header_layout.addWidget(self.icon_label)

        self.title_label = QLabel(self.header_frame)
        self.title_label.setObjectName(u"title_label")
        self.title_label.setAlignment(Qt.AlignmentFlag.AlignLeading|Qt.AlignmentFlag.AlignLeft|Qt.AlignmentFlag.AlignVCenter)
        font = QFont()
        font.setPointSize(13)
        font.setBold(True)
        self.title_label.setFont(font)

        self.header_layout.addWidget(self.title_label)


        self.verticalLayout.addWidget(self.header_frame)

        self.description_label = QLabel(Form)
        self.description_label.setObjectName(u"description_label")
        self.description_label.setWordWrap(True)

        self.verticalLayout.addWidget(self.description_label)

        self.selection_frame = QFrame(Form)
        self.selection_frame.setObjectName(u"selection_frame")
        self.selection_frame.setFrameShape(QFrame.Shape.NoFrame)
        self.path_layout = QHBoxLayout(self.selection_frame)
        self.path_layout.setObjectName(u"path_layout")
        self.path_edit = QLineEdit(self.selection_frame)
        self.path_edit.setObjectName(u"path_edit")

        self.path_layout.addWidget(self.path_edit)

        self.browse_button = QPushButton(self.selection_frame)
        self.browse_button.setObjectName(u"browse_button")
        icon1 = QIcon()
        icon1.addFile(u":/Icons/icons/magnifying_glass.png", QSize(), QIcon.Mode.Normal, QIcon.State.Off)
        self.browse_button.setIcon(icon1)

        self.path_layout.addWidget(self.browse_button)


        self.verticalLayout.addWidget(self.selection_frame)

        self.settings_frame = QFrame(Form)
        self.settings_frame.setObjectName(u"settings_frame")
        self.settings_frame.setFrameShape(QFrame.Shape.NoFrame)
        self.settings_layout = QFormLayout(self.settings_frame)
        self.settings_layout.setObjectName(u"settings_layout")
        self.base_label = QLabel(self.settings_frame)
        self.base_label.setObjectName(u"base_label")

        self.settings_layout.setWidget(0, QFormLayout.ItemRole.LabelRole, self.base_label)

        self.base_spin = QDoubleSpinBox(self.settings_frame)
        self.base_spin.setObjectName(u"base_spin")
        self.base_spin.setDecimals(3)
        self.base_spin.setMinimum(0.001000000000000)
        self.base_spin.setMaximum(1000000.000000000000000)
        self.base_spin.setValue(100.000000000000000)

        self.settings_layout.setWidget(0, QFormLayout.ItemRole.FieldRole, self.base_spin)

        self.frequency_label = QLabel(self.settings_frame)
        self.frequency_label.setObjectName(u"frequency_label")

        self.settings_layout.setWidget(1, QFormLayout.ItemRole.LabelRole, self.frequency_label)

        self.frequency_spin = QDoubleSpinBox(self.settings_frame)
        self.frequency_spin.setObjectName(u"frequency_spin")
        self.frequency_spin.setMinimum(0.010000000000000)
        self.frequency_spin.setMaximum(1000.000000000000000)
        self.frequency_spin.setValue(50.000000000000000)

        self.settings_layout.setWidget(1, QFormLayout.ItemRole.FieldRole, self.frequency_spin)

        self.start_label = QLabel(self.settings_frame)
        self.start_label.setObjectName(u"start_label")

        self.settings_layout.setWidget(2, QFormLayout.ItemRole.LabelRole, self.start_label)

        self.start_edit = QDateTimeEdit(self.settings_frame)
        self.start_edit.setObjectName(u"start_edit")
        self.start_edit.setCalendarPopup(True)
        self.start_edit.setDateTime(QDateTime(QDate(2000, 1, 1), QTime(0, 0, 0)))

        self.settings_layout.setWidget(2, QFormLayout.ItemRole.FieldRole, self.start_edit)

        self.interval_label = QLabel(self.settings_frame)
        self.interval_label.setObjectName(u"interval_label")

        self.settings_layout.setWidget(3, QFormLayout.ItemRole.LabelRole, self.interval_label)

        self.interval_spin = QSpinBox(self.settings_frame)
        self.interval_spin.setObjectName(u"interval_spin")
        self.interval_spin.setMinimum(1)
        self.interval_spin.setMaximum(525600)
        self.interval_spin.setValue(60)

        self.settings_layout.setWidget(3, QFormLayout.ItemRole.FieldRole, self.interval_spin)


        self.verticalLayout.addWidget(self.settings_frame)

        self.merge_checkbox = QCheckBox(Form)
        self.merge_checkbox.setObjectName(u"merge_checkbox")

        self.verticalLayout.addWidget(self.merge_checkbox)

        self.verticalSpacer = QSpacerItem(20, 40, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding)

        self.verticalLayout.addItem(self.verticalSpacer)

        self.button_frame = QFrame(Form)
        self.button_frame.setObjectName(u"button_frame")
        self.button_frame.setFrameShape(QFrame.Shape.NoFrame)
        self.button_layout = QHBoxLayout(self.button_frame)
        self.button_layout.setObjectName(u"button_layout")
        self.horizontalSpacer = QSpacerItem(40, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.button_layout.addItem(self.horizontalSpacer)

        self.import_button = QPushButton(self.button_frame)
        self.import_button.setObjectName(u"import_button")
        icon2 = QIcon()
        icon2.addFile(u":/Icons/icons/import.png", QSize(), QIcon.Mode.Normal, QIcon.State.Off)
        self.import_button.setIcon(icon2)

        self.button_layout.addWidget(self.import_button)


        self.verticalLayout.addWidget(self.button_frame)


        self.retranslateUi(Form)

        QMetaObject.connectSlotsByName(Form)
    # setupUi

    def retranslateUi(self, Form):
        Form.setWindowTitle(QCoreApplication.translate("Form", u"Power Grid Models Import", None))
        self.title_label.setText(QCoreApplication.translate("Form", u"Power Grid Models Import", None))
        self.description_label.setText(QCoreApplication.translate("Form", u"Import a VeraGrid-exported Power Grid Model file (.pgm). The file does not contain base power, frequency or profile timestamps; enter those values below.", None))
        self.browse_button.setText(QCoreApplication.translate("Form", u"Browse...", None))
        self.base_label.setText(QCoreApplication.translate("Form", u"Base power (MVA)", None))
        self.frequency_label.setText(QCoreApplication.translate("Form", u"Frequency (Hz)", None))
        self.start_label.setText(QCoreApplication.translate("Form", u"Profile start time", None))
        self.start_edit.setDisplayFormat(QCoreApplication.translate("Form", u"yyyy-MM-dd HH:mm:ss", None))
        self.interval_label.setText(QCoreApplication.translate("Form", u"Profile interval (minutes)", None))
        self.merge_checkbox.setText(QCoreApplication.translate("Form", u"Merge into current circuit instead of replacing it", None))
        self.import_button.setText(QCoreApplication.translate("Form", u"Import", None))
    # retranslateUi

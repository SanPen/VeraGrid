# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'veragrid_import_gui.ui'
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
from PySide6.QtWidgets import (QApplication, QCheckBox, QDialog, QFrame,
    QHBoxLayout, QLabel, QLineEdit, QPushButton,
    QSizePolicy, QSpacerItem, QVBoxLayout, QWidget)
from VeraGrid.Gui.Icons.icons_rc import *

class Ui_Form(object):
    def setupUi(self, Form):
        if not Form.objectName():
            Form.setObjectName(u"Form")
        Form.resize(471, 338)
        icon = QIcon()
        icon.addFile(u":/Icons/icons/veragrid_project.png", QSize(), QIcon.Mode.Normal, QIcon.State.Off)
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
        self.icon_label.setMinimumSize(QSize(24, 24))
        self.icon_label.setMaximumSize(QSize(24, 24))
        self.icon_label.setPixmap(QPixmap(u":/Icons/icons/veragrid_project.png"))
        self.icon_label.setScaledContents(True)

        self.header_layout.addWidget(self.icon_label)

        self.title_label = QLabel(self.header_frame)
        self.title_label.setObjectName(u"title_label")
        font = QFont()
        font.setPointSize(13)
        font.setBold(True)
        self.title_label.setFont(font)
        self.title_label.setAlignment(Qt.AlignmentFlag.AlignLeading|Qt.AlignmentFlag.AlignLeft|Qt.AlignmentFlag.AlignVCenter)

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
        Form.setWindowTitle(QCoreApplication.translate("Form", u"VeraGrid Project Import", None))
        self.title_label.setText(QCoreApplication.translate("Form", u"VeraGrid Project Import", None))
        self.description_label.setText(QCoreApplication.translate("Form", u"Import a VeraGrid or legacy GridCal project.", None))
        self.browse_button.setText(QCoreApplication.translate("Form", u"Browse...", None))
        self.merge_checkbox.setText(QCoreApplication.translate("Form", u"Merge into current circuit instead of replacing it", None))
        self.import_button.setText(QCoreApplication.translate("Form", u"Import", None))
    # retranslateUi

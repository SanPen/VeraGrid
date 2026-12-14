# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'ai_connection_settings_ui.ui'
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
from PySide6.QtWidgets import (QApplication, QFrame, QGroupBox, QHBoxLayout,
    QLabel, QPlainTextEdit, QPushButton, QSizePolicy,
    QSpacerItem, QVBoxLayout, QWidget)
from VeraGrid.Gui.Icons.icons_rc import *

class Ui_AiConnectionSettingsWidget(object):
    def setupUi(self, AiConnectionSettingsWidget):
        if not AiConnectionSettingsWidget.objectName():
            AiConnectionSettingsWidget.setObjectName(u"AiConnectionSettingsWidget")
        self.verticalLayout = QVBoxLayout(AiConnectionSettingsWidget)
        self.verticalLayout.setObjectName(u"verticalLayout")
        self.headerLayout = QHBoxLayout()
        self.headerLayout.setObjectName(u"headerLayout")
        self.header_icon = QLabel(AiConnectionSettingsWidget)
        self.header_icon.setObjectName(u"header_icon")
        self.header_icon.setMinimumSize(QSize(24, 24))
        self.header_icon.setMaximumSize(QSize(24, 24))
        self.header_icon.setPixmap(QPixmap(u":/Icons/icons/message.png"))

        self.headerLayout.addWidget(self.header_icon)

        self.header_title = QLabel(AiConnectionSettingsWidget)
        self.header_title.setObjectName(u"header_title")
        font = QFont()
        font.setPointSize(14)
        font.setBold(True)
        self.header_title.setFont(font)

        self.headerLayout.addWidget(self.header_title)

        self.headerSpacer = QSpacerItem(40, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.headerLayout.addItem(self.headerSpacer)


        self.verticalLayout.addLayout(self.headerLayout)

        self.connection_group = QGroupBox(AiConnectionSettingsWidget)
        self.connection_group.setObjectName(u"connection_group")
        self.connection_group.setStyleSheet(u"QGroupBox { border: none; }")
        self.connectionLayout = QVBoxLayout(self.connection_group)
        self.connectionLayout.setObjectName(u"connectionLayout")
        self.description_label = QLabel(self.connection_group)
        self.description_label.setObjectName(u"description_label")
        self.description_label.setWordWrap(True)

        self.connectionLayout.addWidget(self.description_label)

        self.status_label = QLabel(self.connection_group)
        self.status_label.setObjectName(u"status_label")

        self.connectionLayout.addWidget(self.status_label)

        self.buttonsLayout = QHBoxLayout()
        self.buttonsLayout.setObjectName(u"buttonsLayout")
        self.connect_button = QPushButton(self.connection_group)
        self.connect_button.setObjectName(u"connect_button")
        icon = QIcon()
        icon.addFile(u":/Icons/icons/run_cascade_step.png", QSize(), QIcon.Mode.Normal, QIcon.State.Off)
        self.connect_button.setIcon(icon)

        self.buttonsLayout.addWidget(self.connect_button)

        self.copy_button = QPushButton(self.connection_group)
        self.copy_button.setObjectName(u"copy_button")
        self.copy_button.setEnabled(False)
        icon1 = QIcon()
        icon1.addFile(u":/Icons/icons/copy.png", QSize(), QIcon.Mode.Normal, QIcon.State.Off)
        self.copy_button.setIcon(icon1)

        self.buttonsLayout.addWidget(self.copy_button)

        self.disconnect_button = QPushButton(self.connection_group)
        self.disconnect_button.setObjectName(u"disconnect_button")
        self.disconnect_button.setEnabled(False)
        icon2 = QIcon()
        icon2.addFile(u":/Icons/icons/uncheck_all.png", QSize(), QIcon.Mode.Normal, QIcon.State.Off)
        self.disconnect_button.setIcon(icon2)

        self.buttonsLayout.addWidget(self.disconnect_button)

        self.buttonsSpacer = QSpacerItem(40, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.buttonsLayout.addItem(self.buttonsSpacer)


        self.connectionLayout.addLayout(self.buttonsLayout)

        self.instructions_edit = QPlainTextEdit(self.connection_group)
        self.instructions_edit.setObjectName(u"instructions_edit")
        self.instructions_edit.setFrameShape(QFrame.Shape.NoFrame)
        self.instructions_edit.setReadOnly(True)

        self.connectionLayout.addWidget(self.instructions_edit)


        self.verticalLayout.addWidget(self.connection_group)

        self.verticalSpacer = QSpacerItem(20, 40, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding)

        self.verticalLayout.addItem(self.verticalSpacer)


        self.retranslateUi(AiConnectionSettingsWidget)

        QMetaObject.connectSlotsByName(AiConnectionSettingsWidget)
    # setupUi

    def retranslateUi(self, AiConnectionSettingsWidget):
        self.header_icon.setText("")
        self.header_title.setText(QCoreApplication.translate("AiConnectionSettingsWidget", u"AI connection", None))
        self.connection_group.setTitle(QCoreApplication.translate("AiConnectionSettingsWidget", u"Local agent access", None))
        self.description_label.setText(QCoreApplication.translate("AiConnectionSettingsWidget", u"Connect a trusted coding agent to this open VeraGrid window. The agent can run Python with your permissions and change the project and files.", None))
        self.status_label.setText(QCoreApplication.translate("AiConnectionSettingsWidget", u"Disconnected", None))
#if QT_CONFIG(tooltip)
        self.connect_button.setToolTip(QCoreApplication.translate("AiConnectionSettingsWidget", u"Enable AI agent connection", None))
#endif // QT_CONFIG(tooltip)
#if QT_CONFIG(accessibility)
        self.connect_button.setAccessibleName(QCoreApplication.translate("AiConnectionSettingsWidget", u"Enable AI agent connection", None))
#endif // QT_CONFIG(accessibility)
        self.connect_button.setText("")
#if QT_CONFIG(tooltip)
        self.copy_button.setToolTip(QCoreApplication.translate("AiConnectionSettingsWidget", u"Copy connection instructions", None))
#endif // QT_CONFIG(tooltip)
#if QT_CONFIG(accessibility)
        self.copy_button.setAccessibleName(QCoreApplication.translate("AiConnectionSettingsWidget", u"Copy connection instructions", None))
#endif // QT_CONFIG(accessibility)
        self.copy_button.setText("")
#if QT_CONFIG(tooltip)
        self.disconnect_button.setToolTip(QCoreApplication.translate("AiConnectionSettingsWidget", u"Disconnect AI agent", None))
#endif // QT_CONFIG(tooltip)
#if QT_CONFIG(accessibility)
        self.disconnect_button.setAccessibleName(QCoreApplication.translate("AiConnectionSettingsWidget", u"Disconnect AI agent", None))
#endif // QT_CONFIG(accessibility)
        self.disconnect_button.setText("")
        self.instructions_edit.setPlaceholderText(QCoreApplication.translate("AiConnectionSettingsWidget", u"Enable the connection to see instructions for your agent.", None))
        pass
    # retranslateUi

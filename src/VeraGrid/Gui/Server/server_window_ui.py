# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'server_window_ui.ui'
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
from PySide6.QtWidgets import (QApplication, QCheckBox, QFrame, QHBoxLayout,
    QHeaderView, QLabel, QLineEdit, QMainWindow,
    QSizePolicy, QSpacerItem, QSpinBox, QTableView,
    QVBoxLayout, QWidget)
from VeraGrid.Gui.Icons.icons_rc import *

class Ui_ServerWindow(object):
    def setupUi(self, ServerWindow):
        if not ServerWindow.objectName():
            ServerWindow.setObjectName(u"ServerWindow")
        ServerWindow.resize(800, 480)
        icon = QIcon()
        icon.addFile(u":/Icons/icons/server.png", QSize(), QIcon.Mode.Normal, QIcon.State.Off)
        ServerWindow.setWindowIcon(icon)
        self.centralwidget = QWidget(ServerWindow)
        self.centralwidget.setObjectName(u"centralwidget")
        self.verticalLayout_7 = QVBoxLayout(self.centralwidget)
        self.verticalLayout_7.setObjectName(u"verticalLayout_7")
        self.server_tableView = QTableView(self.centralwidget)
        self.server_tableView.setObjectName(u"server_tableView")

        self.verticalLayout_7.addWidget(self.server_tableView)

        self.frame_2 = QFrame(self.centralwidget)
        self.frame_2.setObjectName(u"frame_2")
        self.frame_2.setFrameShape(QFrame.Shape.NoFrame)
        self.frame_2.setFrameShadow(QFrame.Shadow.Raised)
        self.horizontalLayout_8 = QHBoxLayout(self.frame_2)
        self.horizontalLayout_8.setObjectName(u"horizontalLayout_8")
        self.horizontalLayout_8.setContentsMargins(0, 0, 0, 0)
        self.label_146 = QLabel(self.frame_2)
        self.label_146.setObjectName(u"label_146")

        self.horizontalLayout_8.addWidget(self.label_146)

        self.server_url_lineEdit = QLineEdit(self.frame_2)
        self.server_url_lineEdit.setObjectName(u"server_url_lineEdit")

        self.horizontalLayout_8.addWidget(self.server_url_lineEdit)

        self.label_147 = QLabel(self.frame_2)
        self.label_147.setObjectName(u"label_147")

        self.horizontalLayout_8.addWidget(self.label_147)

        self.server_port_spinBox = QSpinBox(self.frame_2)
        self.server_port_spinBox.setObjectName(u"server_port_spinBox")
        self.server_port_spinBox.setMaximum(9999999)
        self.server_port_spinBox.setValue(8000)

        self.horizontalLayout_8.addWidget(self.server_port_spinBox)

        self.label_148 = QLabel(self.frame_2)
        self.label_148.setObjectName(u"label_148")

        self.horizontalLayout_8.addWidget(self.label_148)

        self.server_pwd_lineEdit = QLineEdit(self.frame_2)
        self.server_pwd_lineEdit.setObjectName(u"server_pwd_lineEdit")
        self.server_pwd_lineEdit.setEchoMode(QLineEdit.EchoMode.Password)

        self.horizontalLayout_8.addWidget(self.server_pwd_lineEdit)

        self.secureServerConnectionCheckBox = QCheckBox(self.frame_2)
        self.secureServerConnectionCheckBox.setObjectName(u"secureServerConnectionCheckBox")

        self.horizontalLayout_8.addWidget(self.secureServerConnectionCheckBox)

        self.horizontalSpacer_7 = QSpacerItem(304, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.horizontalLayout_8.addItem(self.horizontalSpacer_7)

        self.server_status_label = QLabel(self.frame_2)
        self.server_status_label.setObjectName(u"server_status_label")

        self.horizontalLayout_8.addWidget(self.server_status_label)


        self.verticalLayout_7.addWidget(self.frame_2)

        ServerWindow.setCentralWidget(self.centralwidget)

        self.retranslateUi(ServerWindow)

        QMetaObject.connectSlotsByName(ServerWindow)
    # setupUi

    def retranslateUi(self, ServerWindow):
        ServerWindow.setWindowTitle(QCoreApplication.translate("ServerWindow", u"Server", None))
#if QT_CONFIG(tooltip)
        self.server_tableView.setToolTip(QCoreApplication.translate("ServerWindow", u"Server jobs currently on cue", None))
#endif // QT_CONFIG(tooltip)
        self.label_146.setText(QCoreApplication.translate("ServerWindow", u"Url", None))
#if QT_CONFIG(tooltip)
        self.server_url_lineEdit.setToolTip(QCoreApplication.translate("ServerWindow", u"Type here the VeraGrid server URL (ask your IT team)", None))
#endif // QT_CONFIG(tooltip)
        self.label_147.setText(QCoreApplication.translate("ServerWindow", u"Port", None))
#if QT_CONFIG(tooltip)
        self.server_port_spinBox.setToolTip(QCoreApplication.translate("ServerWindow", u"Type here the VeraGrid server Port (ask your IT team)", None))
#endif // QT_CONFIG(tooltip)
        self.label_148.setText(QCoreApplication.translate("ServerWindow", u"Password", None))
#if QT_CONFIG(tooltip)
        self.server_pwd_lineEdit.setToolTip(QCoreApplication.translate("ServerWindow", u"Type here the VeraGrid server password (ask your IT team)", None))
#endif // QT_CONFIG(tooltip)
        self.secureServerConnectionCheckBox.setText(QCoreApplication.translate("ServerWindow", u"Secure", None))
        self.server_status_label.setText(QCoreApplication.translate("ServerWindow", u"...", None))
    # retranslateUi


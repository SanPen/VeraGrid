# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'scripting_window.ui'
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
from PySide6.QtWidgets import (QApplication, QFrame, QHBoxLayout, QHeaderView,
    QLabel, QLineEdit, QPushButton, QSizePolicy,
    QSpacerItem, QSplitter, QTabWidget, QTreeView,
    QVBoxLayout, QWidget)
from VeraGrid.Gui.Icons.icons_rc import *

class Ui_ScriptingWindow(object):
    def setupUi(self, ScriptingWindow):
        if not ScriptingWindow.objectName():
            ScriptingWindow.setObjectName(u"ScriptingWindow")
        ScriptingWindow.resize(1100, 700)
        self.verticalLayout_22 = QVBoxLayout(ScriptingWindow)
        self.verticalLayout_22.setObjectName(u"verticalLayout_22")
        self.verticalLayout_22.setContentsMargins(0, 0, 0, 0)
        self.frame_10 = QFrame(ScriptingWindow)
        self.frame_10.setObjectName(u"frame_10")
        self.frame_10.setFrameShape(QFrame.Shape.NoFrame)
        self.frame_10.setFrameShadow(QFrame.Shadow.Raised)
        self.verticalLayout_34 = QVBoxLayout(self.frame_10)
        self.verticalLayout_34.setObjectName(u"verticalLayout_34")
        self.verticalLayout_34.setContentsMargins(0, 0, 0, 0)
        self.splitter_4 = QSplitter(self.frame_10)
        self.splitter_4.setObjectName(u"splitter_4")
        self.splitter_4.setOrientation(Qt.Orientation.Horizontal)
        self.frame_11 = QFrame(self.splitter_4)
        self.frame_11.setObjectName(u"frame_11")
        self.frame_11.setFrameShape(QFrame.Shape.NoFrame)
        self.frame_11.setFrameShadow(QFrame.Shadow.Raised)
        self.verticalLayout_35 = QVBoxLayout(self.frame_11)
        self.verticalLayout_35.setObjectName(u"verticalLayout_35")
        self.verticalLayout_35.setContentsMargins(6, 6, 6, 6)
        self.frame_55 = QFrame(self.frame_11)
        self.frame_55.setObjectName(u"frame_55")
        self.frame_55.setFrameShape(QFrame.Shape.NoFrame)
        self.frame_55.setFrameShadow(QFrame.Shadow.Raised)
        self.horizontalLayout_3 = QHBoxLayout(self.frame_55)
        self.horizontalLayout_3.setObjectName(u"horizontalLayout_3")
        self.horizontalLayout_3.setContentsMargins(0, 0, 0, 0)
        self.clearSourceCodeButton = QPushButton(self.frame_55)
        self.clearSourceCodeButton.setObjectName(u"clearSourceCodeButton")
        icon = QIcon()
        icon.addFile(u":/Icons/icons/new2c.png", QSize(), QIcon.Mode.Normal, QIcon.State.Off)
        self.clearSourceCodeButton.setIcon(icon)
        self.clearSourceCodeButton.setFlat(True)

        self.horizontalLayout_3.addWidget(self.clearSourceCodeButton)

        self.saveSourceCodeButton = QPushButton(self.frame_55)
        self.saveSourceCodeButton.setObjectName(u"saveSourceCodeButton")
        icon1 = QIcon()
        icon1.addFile(u":/Icons/icons/save.png", QSize(), QIcon.Mode.Normal, QIcon.State.Off)
        self.saveSourceCodeButton.setIcon(icon1)
        self.saveSourceCodeButton.setFlat(True)

        self.horizontalLayout_3.addWidget(self.saveSourceCodeButton)

        self.label_91 = QLabel(self.frame_55)
        self.label_91.setObjectName(u"label_91")

        self.horizontalLayout_3.addWidget(self.label_91)

        self.sourceCodeNameLineEdit = QLineEdit(self.frame_55)
        self.sourceCodeNameLineEdit.setObjectName(u"sourceCodeNameLineEdit")

        self.horizontalLayout_3.addWidget(self.sourceCodeNameLineEdit)

        self.label_98 = QLabel(self.frame_55)
        self.label_98.setObjectName(u"label_98")

        self.horizontalLayout_3.addWidget(self.label_98)

        self.runSourceCodeButton = QPushButton(self.frame_55)
        self.runSourceCodeButton.setObjectName(u"runSourceCodeButton")
        icon2 = QIcon()
        icon2.addFile(u":/Icons/icons/next.png", QSize(), QIcon.Mode.Normal, QIcon.State.Off)
        self.runSourceCodeButton.setIcon(icon2)
        self.runSourceCodeButton.setFlat(True)

        self.horizontalLayout_3.addWidget(self.runSourceCodeButton)


        self.verticalLayout_35.addWidget(self.frame_55)

        self.codeEditorLayout = QVBoxLayout()
        self.codeEditorLayout.setObjectName(u"codeEditorLayout")

        self.verticalLayout_35.addLayout(self.codeEditorLayout)

        self.splitter_4.addWidget(self.frame_11)
        self.console_splitter = QSplitter(self.splitter_4)
        self.console_splitter.setObjectName(u"console_splitter")
        self.console_splitter.setOrientation(Qt.Orientation.Vertical)
        self.frame_53 = QFrame(self.console_splitter)
        self.frame_53.setObjectName(u"frame_53")
        self.frame_53.setFrameShape(QFrame.Shape.NoFrame)
        self.frame_53.setFrameShadow(QFrame.Shadow.Raised)
        self.verticalLayout_32 = QVBoxLayout(self.frame_53)
        self.verticalLayout_32.setObjectName(u"verticalLayout_32")
        self.verticalLayout_32.setContentsMargins(6, 6, 6, 6)
        self.tabWidget_2 = QTabWidget(self.frame_53)
        self.tabWidget_2.setObjectName(u"tabWidget_2")
        self.tabWidget_2.setTabPosition(QTabWidget.TabPosition.East)
        self.tabWidget_2.setDocumentMode(True)
        self.tabWidget_2.setTabsClosable(False)
        self.tabWidget_2.setMovable(True)
        self.pythonConsoleTab = QWidget()
        self.pythonConsoleTab.setObjectName(u"pythonConsoleTab")
        self.verticalLayout_33 = QVBoxLayout(self.pythonConsoleTab)
        self.verticalLayout_33.setObjectName(u"verticalLayout_33")
        self.verticalLayout_33.setContentsMargins(0, 0, 0, 0)
        self.consoleFrame = QFrame(self.pythonConsoleTab)
        self.consoleFrame.setObjectName(u"consoleFrame")
        self.consoleFrame.setFrameShape(QFrame.Shape.NoFrame)
        self.consoleFrame.setFrameShadow(QFrame.Shadow.Plain)
        self.verticalLayout_16 = QVBoxLayout(self.consoleFrame)
        self.verticalLayout_16.setObjectName(u"verticalLayout_16")
        self.verticalLayout_16.setContentsMargins(0, 0, 0, 0)
        self.frame_57 = QFrame(self.consoleFrame)
        self.frame_57.setObjectName(u"frame_57")
        self.frame_57.setFrameShape(QFrame.Shape.NoFrame)
        self.frame_57.setFrameShadow(QFrame.Shadow.Raised)
        self.horizontalLayout_11 = QHBoxLayout(self.frame_57)
        self.horizontalLayout_11.setObjectName(u"horizontalLayout_11")
        self.horizontalLayout_11.setContentsMargins(0, 0, 0, 0)
        self.resetConsoleButton = QPushButton(self.frame_57)
        self.resetConsoleButton.setObjectName(u"resetConsoleButton")
        icon3 = QIcon()
        icon3.addFile(u":/Icons/icons/transform.png", QSize(), QIcon.Mode.Normal, QIcon.State.Off)
        self.resetConsoleButton.setIcon(icon3)
        self.resetConsoleButton.setFlat(True)

        self.horizontalLayout_11.addWidget(self.resetConsoleButton)

        self.horizontalSpacer_11 = QSpacerItem(40, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.horizontalLayout_11.addItem(self.horizontalSpacer_11)

        self.clearConsoleButton = QPushButton(self.frame_57)
        self.clearConsoleButton.setObjectName(u"clearConsoleButton")
        icon4 = QIcon()
        icon4.addFile(u":/Icons/icons/clear_runs.png", QSize(), QIcon.Mode.Normal, QIcon.State.Off)
        self.clearConsoleButton.setIcon(icon4)
        self.clearConsoleButton.setFlat(True)

        self.horizontalLayout_11.addWidget(self.clearConsoleButton)


        self.verticalLayout_16.addWidget(self.frame_57)

        self.consoleLayout = QVBoxLayout()
        self.consoleLayout.setObjectName(u"consoleLayout")

        self.verticalLayout_16.addLayout(self.consoleLayout)


        self.verticalLayout_33.addWidget(self.consoleFrame)

        icon5 = QIcon()
        icon5.addFile(u":/Icons/icons/console.png", QSize(), QIcon.Mode.Normal, QIcon.State.Off)
        self.tabWidget_2.addTab(self.pythonConsoleTab, icon5, "")
        self.sourceCodeTab = QWidget()
        self.sourceCodeTab.setObjectName(u"sourceCodeTab")
        self.verticalLayout_39 = QVBoxLayout(self.sourceCodeTab)
        self.verticalLayout_39.setObjectName(u"verticalLayout_39")
        self.verticalLayout_39.setContentsMargins(6, 0, 6, 0)
        self.sourceCodeTreeView = QTreeView(self.sourceCodeTab)
        self.sourceCodeTreeView.setObjectName(u"sourceCodeTreeView")
        self.sourceCodeTreeView.setFrameShape(QFrame.Shape.StyledPanel)

        self.verticalLayout_39.addWidget(self.sourceCodeTreeView)

        icon6 = QIcon()
        icon6.addFile(u":/Icons/icons/data.png", QSize(), QIcon.Mode.Normal, QIcon.State.Off)
        self.tabWidget_2.addTab(self.sourceCodeTab, icon6, "")

        self.verticalLayout_32.addWidget(self.tabWidget_2)

        self.console_splitter.addWidget(self.frame_53)
        self.splitter_4.addWidget(self.console_splitter)

        self.verticalLayout_34.addWidget(self.splitter_4)


        self.verticalLayout_22.addWidget(self.frame_10)


        self.retranslateUi(ScriptingWindow)

        self.tabWidget_2.setCurrentIndex(0)


        QMetaObject.connectSlotsByName(ScriptingWindow)
    # setupUi

    def retranslateUi(self, ScriptingWindow):
        ScriptingWindow.setWindowTitle(QCoreApplication.translate("ScriptingWindow", u"Scripting", None))
#if QT_CONFIG(tooltip)
        self.clearSourceCodeButton.setToolTip(QCoreApplication.translate("ScriptingWindow", u"New script, will delete the existing code.", None))
#endif // QT_CONFIG(tooltip)
        self.clearSourceCodeButton.setText("")
#if QT_CONFIG(tooltip)
        self.saveSourceCodeButton.setToolTip(QCoreApplication.translate("ScriptingWindow", u"Save the current source code", None))
#endif // QT_CONFIG(tooltip)
        self.saveSourceCodeButton.setText("")
        self.label_91.setText("")
#if QT_CONFIG(tooltip)
        self.sourceCodeNameLineEdit.setToolTip(QCoreApplication.translate("ScriptingWindow", u"Name of the source code file", None))
#endif // QT_CONFIG(tooltip)
        self.label_98.setText("")
#if QT_CONFIG(tooltip)
        self.runSourceCodeButton.setToolTip(QCoreApplication.translate("ScriptingWindow", u"Run the source code in the console", None))
#endif // QT_CONFIG(tooltip)
        self.runSourceCodeButton.setText("")
#if QT_CONFIG(tooltip)
        self.resetConsoleButton.setToolTip(QCoreApplication.translate("ScriptingWindow", u"Reset console", None))
#endif // QT_CONFIG(tooltip)
        self.resetConsoleButton.setText("")
#if QT_CONFIG(tooltip)
        self.clearConsoleButton.setToolTip(QCoreApplication.translate("ScriptingWindow", u"Clear the console", None))
#endif // QT_CONFIG(tooltip)
        self.clearConsoleButton.setText("")
        self.tabWidget_2.setTabText(self.tabWidget_2.indexOf(self.pythonConsoleTab), QCoreApplication.translate("ScriptingWindow", u"Python console", None))
        self.tabWidget_2.setTabText(self.tabWidget_2.indexOf(self.sourceCodeTab), QCoreApplication.translate("ScriptingWindow", u"Source code", None))
    # retranslateUi


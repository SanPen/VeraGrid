# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'diagrams_tab_ui.ui'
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
from PySide6.QtWidgets import (QAbstractItemView, QApplication, QFrame, QGridLayout,
    QHBoxLayout, QHeaderView, QLabel, QLineEdit,
    QPushButton, QSizePolicy, QSpacerItem, QSplitter,
    QToolBox, QTreeView, QVBoxLayout, QWidget)
from VeraGrid.Gui.Icons.icons_rc import *

class Ui_DiagramsTabWidget(object):
    def setupUi(self, DiagramsTabWidget):
        if not DiagramsTabWidget.objectName():
            DiagramsTabWidget.setObjectName(u"DiagramsTabWidget")
        self.verticalLayout_30 = QVBoxLayout(DiagramsTabWidget)
        self.verticalLayout_30.setObjectName(u"verticalLayout_30")
        self.verticalLayout_30.setContentsMargins(0, 0, 0, 0)
        self.frame_6 = QFrame(DiagramsTabWidget)
        self.frame_6.setObjectName(u"frame_6")
        self.frame_6.setFrameShape(QFrame.Shape.NoFrame)
        self.frame_6.setFrameShadow(QFrame.Shadow.Raised)
        self.verticalLayout_5 = QVBoxLayout(self.frame_6)
        self.verticalLayout_5.setObjectName(u"verticalLayout_5")
        self.verticalLayout_5.setContentsMargins(0, 0, 0, 0)
        self.diagram_selection_splitter = QSplitter(self.frame_6)
        self.diagram_selection_splitter.setObjectName(u"diagram_selection_splitter")
        self.diagram_selection_splitter.setOrientation(Qt.Orientation.Horizontal)
        self.schematic_frame = QFrame(self.diagram_selection_splitter)
        self.schematic_frame.setObjectName(u"schematic_frame")
        sizePolicy = QSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        sizePolicy.setHorizontalStretch(0)
        sizePolicy.setVerticalStretch(0)
        sizePolicy.setHeightForWidth(self.schematic_frame.sizePolicy().hasHeightForWidth())
        self.schematic_frame.setSizePolicy(sizePolicy)
        self.schematic_frame.setMinimumSize(QSize(500, 0))
        self.schematic_frame.setFrameShape(QFrame.Shape.NoFrame)
        self.schematic_frame.setFrameShadow(QFrame.Shadow.Raised)
        self.verticalLayout_3 = QVBoxLayout(self.schematic_frame)
        self.verticalLayout_3.setObjectName(u"verticalLayout_3")
        self.verticalLayout_3.setContentsMargins(0, 0, 0, 0)
        self.schematic_layout = QHBoxLayout()
        self.schematic_layout.setObjectName(u"schematic_layout")

        self.verticalLayout_3.addLayout(self.schematic_layout)

        self.diagram_selection_splitter.addWidget(self.schematic_frame)
        self.diagram_selection_frame = QFrame(self.diagram_selection_splitter)
        self.diagram_selection_frame.setObjectName(u"diagram_selection_frame")
        sizePolicy1 = QSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Preferred)
        sizePolicy1.setHorizontalStretch(0)
        sizePolicy1.setVerticalStretch(0)
        sizePolicy1.setHeightForWidth(self.diagram_selection_frame.sizePolicy().hasHeightForWidth())
        self.diagram_selection_frame.setSizePolicy(sizePolicy1)
        self.diagram_selection_frame.setMinimumSize(QSize(300, 0))
        self.diagram_selection_frame.setMaximumSize(QSize(16777215, 16777215))
        self.diagram_selection_frame.setFrameShape(QFrame.Shape.NoFrame)
        self.diagram_selection_frame.setFrameShadow(QFrame.Shadow.Raised)
        self.verticalLayout_2 = QVBoxLayout(self.diagram_selection_frame)
        self.verticalLayout_2.setObjectName(u"verticalLayout_2")
        self.verticalLayout_2.setContentsMargins(0, 0, 0, 0)
        self.tabWidget_6 = QToolBox(self.diagram_selection_frame)
        self.tabWidget_6.setObjectName(u"tabWidget_6")
        sizePolicy.setHeightForWidth(self.tabWidget_6.sizePolicy().hasHeightForWidth())
        self.tabWidget_6.setSizePolicy(sizePolicy)
        self.tab_4 = QWidget()
        self.tab_4.setObjectName(u"tab_4")
        self.tab_4.setGeometry(QRect(0, 0, 783, 502))
        self.verticalLayout_38 = QVBoxLayout(self.tab_4)
        self.verticalLayout_38.setObjectName(u"verticalLayout_38")
        self.verticalLayout_38.setContentsMargins(4, 4, 0, 4)
        self.frame_36 = QFrame(self.tab_4)
        self.frame_36.setObjectName(u"frame_36")
        self.frame_36.setFrameShape(QFrame.Shape.NoFrame)
        self.frame_36.setFrameShadow(QFrame.Shadow.Raised)
        self.horizontalLayout_26 = QHBoxLayout(self.frame_36)
        self.horizontalLayout_26.setObjectName(u"horizontalLayout_26")
        self.horizontalLayout_26.setContentsMargins(0, 3, 4, 3)
        self.diagramSearchLineEdit = QLineEdit(self.frame_36)
        self.diagramSearchLineEdit.setObjectName(u"diagramSearchLineEdit")
        self.diagramSearchLineEdit.setLocale(QLocale(QLocale.English, QLocale.Estonia))

        self.horizontalLayout_26.addWidget(self.diagramSearchLineEdit)

        self.diagramSearchButton = QPushButton(self.frame_36)
        self.diagramSearchButton.setObjectName(u"diagramSearchButton")
        icon = QIcon()
        icon.addFile(u":/Icons/icons/magnifying_glass.png", QSize(), QIcon.Mode.Normal, QIcon.State.Off)
        self.diagramSearchButton.setIcon(icon)
        self.diagramSearchButton.setFlat(True)

        self.horizontalLayout_26.addWidget(self.diagramSearchButton)


        self.verticalLayout_38.addWidget(self.frame_36)

        self.diagramsTreeView = QTreeView(self.tab_4)
        self.diagramsTreeView.setObjectName(u"diagramsTreeView")
        self.diagramsTreeView.setFrameShape(QFrame.Shape.NoFrame)
        self.diagramsTreeView.setDragEnabled(True)
        self.diagramsTreeView.setDragDropMode(QAbstractItemView.DragDropMode.DragDrop)
        self.diagramsTreeView.setDefaultDropAction(Qt.DropAction.MoveAction)
        self.diagramsTreeView.setHeaderHidden(True)

        self.verticalLayout_38.addWidget(self.diagramsTreeView)

        self.grid_colouring_frame = QFrame(self.tab_4)
        self.grid_colouring_frame.setObjectName(u"grid_colouring_frame")
        self.grid_colouring_frame.setFrameShape(QFrame.Shape.NoFrame)
        self.grid_colouring_frame.setFrameShadow(QFrame.Shadow.Raised)
        self.gridLayout_31 = QGridLayout(self.grid_colouring_frame)
        self.gridLayout_31.setObjectName(u"gridLayout_31")
        self.gridLayout_31.setContentsMargins(0, 0, 4, 0)

        self.verticalLayout_38.addWidget(self.grid_colouring_frame)

        icon1 = QIcon()
        icon1.addFile(u":/Icons/icons/map.png", QSize(), QIcon.Mode.Normal, QIcon.State.Off)
        self.tabWidget_6.addItem(self.tab_4, icon1, u"Diagrams")
        self.tab_17 = QWidget()
        self.tab_17.setObjectName(u"tab_17")
        self.tab_17.setGeometry(QRect(0, 0, 300, 502))
        self.verticalLayout_48 = QVBoxLayout(self.tab_17)
        self.verticalLayout_48.setObjectName(u"verticalLayout_48")
        self.verticalLayout_48.setContentsMargins(4, 1, 4, 0)
        self.multiverseTreeView = QTreeView(self.tab_17)
        self.multiverseTreeView.setObjectName(u"multiverseTreeView")
        self.multiverseTreeView.setFrameShape(QFrame.Shape.NoFrame)

        self.verticalLayout_48.addWidget(self.multiverseTreeView)

        self.frame_58 = QFrame(self.tab_17)
        self.frame_58.setObjectName(u"frame_58")
        self.frame_58.setFrameShape(QFrame.Shape.NoFrame)
        self.frame_58.setFrameShadow(QFrame.Shadow.Raised)
        self.horizontalLayout_18 = QHBoxLayout(self.frame_58)
        self.horizontalLayout_18.setObjectName(u"horizontalLayout_18")
        self.horizontalLayout_18.setContentsMargins(0, 0, 0, 0)
        self.horizontalSpacer_17 = QSpacerItem(735, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.horizontalLayout_18.addItem(self.horizontalSpacer_17)

        self.activeScenarioLabel = QLabel(self.frame_58)
        self.activeScenarioLabel.setObjectName(u"activeScenarioLabel")

        self.horizontalLayout_18.addWidget(self.activeScenarioLabel)


        self.verticalLayout_48.addWidget(self.frame_58)

        icon2 = QIcon()
        icon2.addFile(u":/Icons/icons/tree.png", QSize(), QIcon.Mode.Normal, QIcon.State.Off)
        self.tabWidget_6.addItem(self.tab_17, icon2, u"Multiverse")
        self.tab = QWidget()
        self.tab.setObjectName(u"tab")
        self.tab.setGeometry(QRect(0, 0, 300, 502))
        self.verticalLayout = QVBoxLayout(self.tab)
        self.verticalLayout.setObjectName(u"verticalLayout")
        self.verticalLayout.setContentsMargins(4, 1, 4, 1)
        self.combinationsTreeView = QTreeView(self.tab)
        self.combinationsTreeView.setObjectName(u"combinationsTreeView")
        self.combinationsTreeView.setFrameShape(QFrame.Shape.NoFrame)

        self.verticalLayout.addWidget(self.combinationsTreeView)

        icon3 = QIcon()
        icon3.addFile(u":/Icons/icons/data.png", QSize(), QIcon.Mode.Normal, QIcon.State.Off)
        self.tabWidget_6.addItem(self.tab, icon3, u"Results variations")

        self.verticalLayout_2.addWidget(self.tabWidget_6)

        self.diagram_selection_splitter.addWidget(self.diagram_selection_frame)

        self.verticalLayout_5.addWidget(self.diagram_selection_splitter)


        self.verticalLayout_30.addWidget(self.frame_6)


        self.retranslateUi(DiagramsTabWidget)

        self.tabWidget_6.setCurrentIndex(0)


        QMetaObject.connectSlotsByName(DiagramsTabWidget)
    # setupUi

    def retranslateUi(self, DiagramsTabWidget):
#if QT_CONFIG(tooltip)
        self.tab_4.setToolTip(QCoreApplication.translate("DiagramsTabWidget", u"Diagrams settings and control", None))
#endif // QT_CONFIG(tooltip)
        self.diagramSearchLineEdit.setInputMask("")
        self.diagramSearchLineEdit.setText("")
        self.diagramSearchLineEdit.setPlaceholderText(QCoreApplication.translate("DiagramsTabWidget", u"Search diagram by name", None))
        self.diagramSearchButton.setText("")
#if QT_CONFIG(tooltip)
        self.diagramsTreeView.setToolTip(QCoreApplication.translate("DiagramsTabWidget", u"Tree of available diagrams and categories", None))
#endif // QT_CONFIG(tooltip)
        self.tabWidget_6.setItemText(self.tabWidget_6.indexOf(self.tab_4), QCoreApplication.translate("DiagramsTabWidget", u"Diagrams", None))
#if QT_CONFIG(tooltip)
        self.tab_17.setToolTip(QCoreApplication.translate("DiagramsTabWidget", u"Scenarios selection and control", None))
#endif // QT_CONFIG(tooltip)
        self.activeScenarioLabel.setText(QCoreApplication.translate("DiagramsTabWidget", u"...", None))
        self.tabWidget_6.setItemText(self.tabWidget_6.indexOf(self.tab_17), QCoreApplication.translate("DiagramsTabWidget", u"Multiverse", None))
#if QT_CONFIG(tooltip)
        self.tab.setToolTip(QCoreApplication.translate("DiagramsTabWidget", u"Results variations control", None))
#endif // QT_CONFIG(tooltip)
        self.tabWidget_6.setItemText(self.tabWidget_6.indexOf(self.tab), QCoreApplication.translate("DiagramsTabWidget", u"Results variations", None))
        pass
    # retranslateUi


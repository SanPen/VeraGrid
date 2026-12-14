# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'results_tab_ui.ui'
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
from PySide6.QtWidgets import (QAbstractItemView, QApplication, QFrame, QHBoxLayout,
    QHeaderView, QLabel, QLayout, QLineEdit,
    QPushButton, QSizePolicy, QSpacerItem, QSplitter,
    QTabWidget, QTableView, QTextEdit, QToolBox,
    QToolButton, QTreeView, QVBoxLayout, QWidget)

from VeraGrid.Gui.Results.palette_combo_box import PaletteComboBox
from VeraGrid.Gui.Icons.icons_rc import *

class Ui_ResultsTabWidget(object):
    def setupUi(self, ResultsTabWidget):
        if not ResultsTabWidget.objectName():
            ResultsTabWidget.setObjectName(u"ResultsTabWidget")
        ResultsTabWidget.resize(1084, 617)
        self.verticalLayout_13 = QVBoxLayout(ResultsTabWidget)
        self.verticalLayout_13.setObjectName(u"verticalLayout_13")
        self.verticalLayout_13.setContentsMargins(0, 0, 0, 0)
        self.frame_33 = QFrame(ResultsTabWidget)
        self.frame_33.setObjectName(u"frame_33")
        self.frame_33.setFrameShape(QFrame.Shape.NoFrame)
        self.frame_33.setFrameShadow(QFrame.Shadow.Raised)
        self.verticalLayout_45 = QVBoxLayout(self.frame_33)
        self.verticalLayout_45.setObjectName(u"verticalLayout_45")
        self.verticalLayout_45.setContentsMargins(0, 0, 0, 0)
        self.results_splitter = QSplitter(self.frame_33)
        self.results_splitter.setObjectName(u"results_splitter")
        self.results_splitter.setOrientation(Qt.Orientation.Horizontal)
        self.toolBox_3 = QToolBox(self.results_splitter)
        self.toolBox_3.setObjectName(u"toolBox_3")
        self.toolBox_3.setMinimumSize(QSize(240, 0))
        self.toolBox_3Page1 = QWidget()
        self.toolBox_3Page1.setObjectName(u"toolBox_3Page1")
        self.toolBox_3Page1.setGeometry(QRect(0, 0, 242, 553))
        self.verticalLayout_28 = QVBoxLayout(self.toolBox_3Page1)
        self.verticalLayout_28.setObjectName(u"verticalLayout_28")
        self.verticalLayout_28.setContentsMargins(0, 0, 6, 0)
        self.frame_61 = QFrame(self.toolBox_3Page1)
        self.frame_61.setObjectName(u"frame_61")
        self.frame_61.setFrameShape(QFrame.Shape.NoFrame)
        self.frame_61.setFrameShadow(QFrame.Shadow.Raised)
        self.verticalLayout_10 = QVBoxLayout(self.frame_61)
        self.verticalLayout_10.setObjectName(u"verticalLayout_10")
        self.verticalLayout_10.setContentsMargins(-1, 6, 0, -1)
        self.results_treeView = QTreeView(self.frame_61)
        self.results_treeView.setObjectName(u"results_treeView")
        self.results_treeView.setAnimated(True)

        self.verticalLayout_10.addWidget(self.results_treeView)


        self.verticalLayout_28.addWidget(self.frame_61)

        icon = QIcon()
        icon.addFile(u":/Icons/icons/plot.png", QSize(), QIcon.Mode.Normal, QIcon.State.Off)
        self.toolBox_3.addItem(self.toolBox_3Page1, icon, u"Results")
        self.toolBox_3Page2 = QWidget()
        self.toolBox_3Page2.setObjectName(u"toolBox_3Page2")
        self.toolBox_3Page2.setGeometry(QRect(0, 0, 242, 553))
        self.verticalLayout_44 = QVBoxLayout(self.toolBox_3Page2)
        self.verticalLayout_44.setObjectName(u"verticalLayout_44")
        self.verticalLayout_44.setContentsMargins(0, 0, 6, 0)
        self.frame_14 = QFrame(self.toolBox_3Page2)
        self.frame_14.setObjectName(u"frame_14")
        self.frame_14.setFrameShape(QFrame.Shape.NoFrame)
        self.frame_14.setFrameShadow(QFrame.Shadow.Raised)
        self.verticalLayout_6 = QVBoxLayout(self.frame_14)
        self.verticalLayout_6.setObjectName(u"verticalLayout_6")
        self.verticalLayout_6.setContentsMargins(-1, -1, 0, -1)
        self.diskSessionsTreeView = QTreeView(self.frame_14)
        self.diskSessionsTreeView.setObjectName(u"diskSessionsTreeView")
        self.diskSessionsTreeView.setAnimated(True)

        self.verticalLayout_6.addWidget(self.diskSessionsTreeView)


        self.verticalLayout_44.addWidget(self.frame_14)

        icon1 = QIcon()
        icon1.addFile(u":/Icons/icons/load_add.png", QSize(), QIcon.Mode.Normal, QIcon.State.Off)
        self.toolBox_3.addItem(self.toolBox_3Page2, icon1, u"Saved results in this file")
        self.results_splitter.addWidget(self.toolBox_3)
        self.resultsTabWidget = QTabWidget(self.results_splitter)
        self.resultsTabWidget.setObjectName(u"resultsTabWidget")
        self.resultsTabWidget.setTabPosition(QTabWidget.TabPosition.South)
        self.resultsTabWidget.setDocumentMode(True)
        self.tab_7 = QWidget()
        self.tab_7.setObjectName(u"tab_7")
        self.verticalLayout_40 = QVBoxLayout(self.tab_7)
        self.verticalLayout_40.setObjectName(u"verticalLayout_40")
        self.verticalLayout_40.setContentsMargins(0, 0, 0, 0)
        self.frame_16 = QFrame(self.tab_7)
        self.frame_16.setObjectName(u"frame_16")
        self.frame_16.setFrameShape(QFrame.Shape.NoFrame)
        self.frame_16.setFrameShadow(QFrame.Shadow.Raised)
        self.verticalLayout_23 = QVBoxLayout(self.frame_16)
        self.verticalLayout_23.setObjectName(u"verticalLayout_23")
        self.verticalLayout_23.setContentsMargins(0, 0, 0, 0)

        self.verticalLayout_40.addWidget(self.frame_16)

        self.frame_5 = QFrame(self.tab_7)
        self.frame_5.setObjectName(u"frame_5")
        self.frame_5.setFrameShape(QFrame.Shape.NoFrame)
        self.frame_5.setFrameShadow(QFrame.Shadow.Raised)
        self.verticalLayout_24 = QVBoxLayout(self.frame_5)
        self.verticalLayout_24.setObjectName(u"verticalLayout_24")
        self.verticalLayout_24.setContentsMargins(6, 0, 8, 8)
        self.frame_8 = QFrame(self.frame_5)
        self.frame_8.setObjectName(u"frame_8")
        self.frame_8.setFrameShape(QFrame.Shape.NoFrame)
        self.frame_8.setFrameShadow(QFrame.Shadow.Raised)
        self.horizontalLayout_2 = QHBoxLayout(self.frame_8)
        self.horizontalLayout_2.setObjectName(u"horizontalLayout_2")
        self.horizontalLayout_2.setContentsMargins(0, 0, 0, 0)
        self.search_results_lineEdit = QLineEdit(self.frame_8)
        self.search_results_lineEdit.setObjectName(u"search_results_lineEdit")
        self.search_results_lineEdit.setMinimumSize(QSize(240, 0))
        self.search_results_lineEdit.setMaximumSize(QSize(240, 16777215))

        self.horizontalLayout_2.addWidget(self.search_results_lineEdit)

        self.search_results_Button = QPushButton(self.frame_8)
        self.search_results_Button.setObjectName(u"search_results_Button")
        self.search_results_Button.setMinimumSize(QSize(32, 0))
        self.search_results_Button.setMaximumSize(QSize(32, 16777215))
        icon2 = QIcon()
        icon2.addFile(u":/Icons/icons/magnifying_glass.png", QSize(), QIcon.Mode.Normal, QIcon.State.Off)
        self.search_results_Button.setIcon(icon2)
        self.search_results_Button.setFlat(True)

        self.horizontalLayout_2.addWidget(self.search_results_Button)

        self.horizontalSpacer_20 = QSpacerItem(40, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.horizontalLayout_2.addItem(self.horizontalSpacer_20)

        self.units_label = QLabel(self.frame_8)
        self.units_label.setObjectName(u"units_label")

        self.horizontalLayout_2.addWidget(self.units_label)

        self.colouringComboBox = PaletteComboBox(self.frame_8)
        self.colouringComboBox.setObjectName(u"colouringComboBox")

        self.horizontalLayout_2.addWidget(self.colouringComboBox)

        self.results_transpose_button = QPushButton(self.frame_8)
        self.results_transpose_button.setObjectName(u"results_transpose_button")
        icon3 = QIcon()
        icon3.addFile(u":/Icons/icons/transpose.png", QSize(), QIcon.Mode.Normal, QIcon.State.Off)
        self.results_transpose_button.setIcon(icon3)
        self.results_transpose_button.setCheckable(True)
        self.results_transpose_button.setFlat(True)

        self.horizontalLayout_2.addWidget(self.results_transpose_button)

        self.results_as_abs_button = QPushButton(self.frame_8)
        self.results_as_abs_button.setObjectName(u"results_as_abs_button")
        icon4 = QIcon()
        icon4.addFile(u":/Icons/icons/abs.png", QSize(), QIcon.Mode.Normal, QIcon.State.Off)
        self.results_as_abs_button.setIcon(icon4)
        self.results_as_abs_button.setCheckable(True)
        self.results_as_abs_button.setFlat(True)

        self.horizontalLayout_2.addWidget(self.results_as_abs_button)

        self.copy_results_pushButton = QPushButton(self.frame_8)
        self.copy_results_pushButton.setObjectName(u"copy_results_pushButton")
        icon5 = QIcon()
        icon5.addFile(u":/Icons/icons/copy.png", QSize(), QIcon.Mode.Normal, QIcon.State.Off)
        self.copy_results_pushButton.setIcon(icon5)
        self.copy_results_pushButton.setFlat(True)

        self.horizontalLayout_2.addWidget(self.copy_results_pushButton)

        self.copy_numpy_button = QPushButton(self.frame_8)
        self.copy_numpy_button.setObjectName(u"copy_numpy_button")
        icon6 = QIcon()
        icon6.addFile(u":/Icons/icons/array.png", QSize(), QIcon.Mode.Normal, QIcon.State.Off)
        self.copy_numpy_button.setIcon(icon6)
        self.copy_numpy_button.setFlat(True)

        self.horizontalLayout_2.addWidget(self.copy_numpy_button)

        self.saveResultsButton = QPushButton(self.frame_8)
        self.saveResultsButton.setObjectName(u"saveResultsButton")
        icon7 = QIcon()
        icon7.addFile(u":/Icons/icons/save.png", QSize(), QIcon.Mode.Normal, QIcon.State.Off)
        self.saveResultsButton.setIcon(icon7)
        self.saveResultsButton.setFlat(True)

        self.horizontalLayout_2.addWidget(self.saveResultsButton)

        self.plot_data_pushButton = QPushButton(self.frame_8)
        self.plot_data_pushButton.setObjectName(u"plot_data_pushButton")
        self.plot_data_pushButton.setIcon(icon)
        self.plot_data_pushButton.setFlat(True)

        self.horizontalLayout_2.addWidget(self.plot_data_pushButton)


        self.verticalLayout_24.addWidget(self.frame_8)

        self.resultsTableView = QTableView(self.frame_5)
        self.resultsTableView.setObjectName(u"resultsTableView")
        self.resultsTableView.setAlternatingRowColors(True)
        self.resultsTableView.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self.resultsTableView.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectItems)

        self.verticalLayout_24.addWidget(self.resultsTableView)


        self.verticalLayout_40.addWidget(self.frame_5)

        self.resultsTabWidget.addTab(self.tab_7, icon6, "")
        self.protectionResultsTab = QWidget()
        self.protectionResultsTab.setObjectName(u"protectionResultsTab")
        self.protectionResultsLayout = QVBoxLayout(self.protectionResultsTab)
        self.protectionResultsLayout.setObjectName(u"protectionResultsLayout")
        self.protectionResultsSplitter = QSplitter(self.protectionResultsTab)
        self.protectionResultsSplitter.setObjectName(u"protectionResultsSplitter")
        self.protectionResultsSplitter.setOrientation(Qt.Orientation.Horizontal)
        self.protectionResultsTreeView = QTreeView(self.protectionResultsSplitter)
        self.protectionResultsTreeView.setObjectName(u"protectionResultsTreeView")
        self.protectionResultsTreeView.setFrameShape(QFrame.Shape.NoFrame)
        self.protectionResultsTreeView.setHeaderHidden(True)
        self.protectionResultsSplitter.addWidget(self.protectionResultsTreeView)
        self.protectionDetailsSplitter = QSplitter(self.protectionResultsSplitter)
        self.protectionDetailsSplitter.setObjectName(u"protectionDetailsSplitter")
        self.protectionDetailsSplitter.setOrientation(Qt.Orientation.Vertical)
        self.protectionPlotPage = QWidget(self.protectionDetailsSplitter)
        self.protectionPlotPage.setObjectName(u"protectionPlotPage")
        self.protectionPlotLayout = QVBoxLayout(self.protectionPlotPage)
        self.protectionPlotLayout.setObjectName(u"protectionPlotLayout")
        self.protectionPlotLayout.setContentsMargins(0, 0, 0, 0)
        self.protectionPlotToolbarLayout = QHBoxLayout()
        self.protectionPlotToolbarLayout.setObjectName(u"protectionPlotToolbarLayout")
        self.protectionPlotSaveButton = QToolButton(self.protectionPlotPage)
        self.protectionPlotSaveButton.setObjectName(u"protectionPlotSaveButton")
        self.protectionPlotSaveButton.setIcon(icon7)

        self.protectionPlotToolbarLayout.addWidget(self.protectionPlotSaveButton)

        self.protectionPlotZoomInButton = QToolButton(self.protectionPlotPage)
        self.protectionPlotZoomInButton.setObjectName(u"protectionPlotZoomInButton")
        icon8 = QIcon()
        icon8.addFile(u":/Icons/icons/zoom_in.png", QSize(), QIcon.Mode.Normal, QIcon.State.Off)
        self.protectionPlotZoomInButton.setIcon(icon8)

        self.protectionPlotToolbarLayout.addWidget(self.protectionPlotZoomInButton)

        self.protectionPlotZoomOutButton = QToolButton(self.protectionPlotPage)
        self.protectionPlotZoomOutButton.setObjectName(u"protectionPlotZoomOutButton")
        icon9 = QIcon()
        icon9.addFile(u":/Icons/icons/zoom_out.png", QSize(), QIcon.Mode.Normal, QIcon.State.Off)
        self.protectionPlotZoomOutButton.setIcon(icon9)

        self.protectionPlotToolbarLayout.addWidget(self.protectionPlotZoomOutButton)

        self.protectionPlotResetButton = QToolButton(self.protectionPlotPage)
        self.protectionPlotResetButton.setObjectName(u"protectionPlotResetButton")
        icon10 = QIcon()
        icon10.addFile(u":/Icons/icons/redo.png", QSize(), QIcon.Mode.Normal, QIcon.State.Off)
        self.protectionPlotResetButton.setIcon(icon10)

        self.protectionPlotToolbarLayout.addWidget(self.protectionPlotResetButton)

        self.protectionPlotToolbarSpacer = QSpacerItem(40, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.protectionPlotToolbarLayout.addItem(self.protectionPlotToolbarSpacer)


        self.protectionPlotLayout.addLayout(self.protectionPlotToolbarLayout)

        self.frame_24 = QFrame(self.protectionPlotPage)
        self.frame_24.setObjectName(u"frame_24")
        self.frame_24.setFrameShape(QFrame.Shape.NoFrame)
        self.frame_24.setFrameShadow(QFrame.Shadow.Raised)
        self.verticalLayout_4 = QVBoxLayout(self.frame_24)
        self.verticalLayout_4.setObjectName(u"verticalLayout_4")
        self.verticalLayout_4.setContentsMargins(0, 0, 0, 0)
        self.protectionChartLayout = QVBoxLayout()
        self.protectionChartLayout.setObjectName(u"protectionChartLayout")
        self.protectionChartLayout.setContentsMargins(0, 0, 0, 0)

        self.verticalLayout_4.addLayout(self.protectionChartLayout)


        self.protectionPlotLayout.addWidget(self.frame_24)

        self.protectionDetailsSplitter.addWidget(self.protectionPlotPage)
        self.protectionResultsTableView = QTableView(self.protectionDetailsSplitter)
        self.protectionResultsTableView.setObjectName(u"protectionResultsTableView")
        self.protectionResultsTableView.setFrameShape(QFrame.Shape.NoFrame)
        self.protectionResultsTableView.setAlternatingRowColors(True)
        self.protectionDetailsSplitter.addWidget(self.protectionResultsTableView)
        self.protectionResultsSplitter.addWidget(self.protectionDetailsSplitter)

        self.protectionResultsLayout.addWidget(self.protectionResultsSplitter)

        icon11 = QIcon()
        icon11.addFile(u":/Icons/icons/protection.png", QSize(), QIcon.Mode.Normal, QIcon.State.Off)
        self.resultsTabWidget.addTab(self.protectionResultsTab, icon11, "")
        self.tab_5 = QWidget()
        self.tab_5.setObjectName(u"tab_5")
        self.verticalLayout_46 = QVBoxLayout(self.tab_5)
        self.verticalLayout_46.setObjectName(u"verticalLayout_46")
        self.frame_3 = QFrame(self.tab_5)
        self.frame_3.setObjectName(u"frame_3")
        sizePolicy = QSizePolicy(QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Minimum)
        sizePolicy.setHorizontalStretch(0)
        sizePolicy.setVerticalStretch(0)
        sizePolicy.setHeightForWidth(self.frame_3.sizePolicy().hasHeightForWidth())
        self.frame_3.setSizePolicy(sizePolicy)
        self.frame_3.setMaximumSize(QSize(16777215, 16777215))
        self.frame_3.setFrameShape(QFrame.Shape.NoFrame)
        self.frame_3.setFrameShadow(QFrame.Shadow.Raised)
        self.horizontalLayout_15 = QHBoxLayout(self.frame_3)
        self.horizontalLayout_15.setObjectName(u"horizontalLayout_15")
        self.horizontalLayout_15.setSizeConstraint(QLayout.SizeConstraint.SetDefaultConstraint)
        self.horizontalLayout_15.setContentsMargins(6, 0, 6, 0)
        self.search_dynamic_objects_lineEdit = QLineEdit(self.frame_3)
        self.search_dynamic_objects_lineEdit.setObjectName(u"search_dynamic_objects_lineEdit")
        self.search_dynamic_objects_lineEdit.setMinimumSize(QSize(240, 0))
        self.search_dynamic_objects_lineEdit.setMaximumSize(QSize(240, 16777215))

        self.horizontalLayout_15.addWidget(self.search_dynamic_objects_lineEdit)

        self.search_dynamic_objects_Button = QPushButton(self.frame_3)
        self.search_dynamic_objects_Button.setObjectName(u"search_dynamic_objects_Button")
        self.search_dynamic_objects_Button.setMinimumSize(QSize(32, 0))
        self.search_dynamic_objects_Button.setMaximumSize(QSize(32, 16777215))
        self.search_dynamic_objects_Button.setIcon(icon2)
        self.search_dynamic_objects_Button.setFlat(True)

        self.horizontalLayout_15.addWidget(self.search_dynamic_objects_Button)

        self.horizontalSpacer_15 = QSpacerItem(248, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.horizontalLayout_15.addItem(self.horizontalSpacer_15)

        self.addDynamicPlotButton = QPushButton(self.frame_3)
        self.addDynamicPlotButton.setObjectName(u"addDynamicPlotButton")
        icon12 = QIcon()
        icon12.addFile(u":/Icons/icons/plus (gray).png", QSize(), QIcon.Mode.Normal, QIcon.State.Off)
        self.addDynamicPlotButton.setIcon(icon12)
        self.addDynamicPlotButton.setFlat(True)

        self.horizontalLayout_15.addWidget(self.addDynamicPlotButton)

        self.deleteDynamicPlotButton = QPushButton(self.frame_3)
        self.deleteDynamicPlotButton.setObjectName(u"deleteDynamicPlotButton")
        icon13 = QIcon()
        icon13.addFile(u":/Icons/icons/minus (gray).png", QSize(), QIcon.Mode.Normal, QIcon.State.Off)
        self.deleteDynamicPlotButton.setIcon(icon13)
        self.deleteDynamicPlotButton.setFlat(True)

        self.horizontalLayout_15.addWidget(self.deleteDynamicPlotButton)

        self.dynamicsTablePlotButton = QPushButton(self.frame_3)
        self.dynamicsTablePlotButton.setObjectName(u"dynamicsTablePlotButton")
        self.dynamicsTablePlotButton.setIcon(icon)
        self.dynamicsTablePlotButton.setFlat(True)

        self.horizontalLayout_15.addWidget(self.dynamicsTablePlotButton)


        self.verticalLayout_46.addWidget(self.frame_3)

        self.splitter_3 = QSplitter(self.tab_5)
        self.splitter_3.setObjectName(u"splitter_3")
        sizePolicy1 = QSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        sizePolicy1.setHorizontalStretch(0)
        sizePolicy1.setVerticalStretch(0)
        sizePolicy1.setHeightForWidth(self.splitter_3.sizePolicy().hasHeightForWidth())
        self.splitter_3.setSizePolicy(sizePolicy1)
        self.splitter_3.setOrientation(Qt.Orientation.Horizontal)
        self.frame_22 = QFrame(self.splitter_3)
        self.frame_22.setObjectName(u"frame_22")
        self.frame_22.setFrameShape(QFrame.Shape.NoFrame)
        self.frame_22.setFrameShadow(QFrame.Shadow.Raised)
        self.verticalLayout_36 = QVBoxLayout(self.frame_22)
        self.verticalLayout_36.setObjectName(u"verticalLayout_36")
        self.verticalLayout_36.setContentsMargins(6, 0, -1, 0)
        self.dynamicsDeviceTreeView = QTreeView(self.frame_22)
        self.dynamicsDeviceTreeView.setObjectName(u"dynamicsDeviceTreeView")
        self.dynamicsDeviceTreeView.setFrameShape(QFrame.Shape.NoFrame)

        self.verticalLayout_36.addWidget(self.dynamicsDeviceTreeView)

        self.splitter_3.addWidget(self.frame_22)
        self.splitter = QSplitter(self.splitter_3)
        self.splitter.setObjectName(u"splitter")
        self.splitter.setOrientation(Qt.Orientation.Horizontal)
        self.frame_30 = QFrame(self.splitter)
        self.frame_30.setObjectName(u"frame_30")
        self.frame_30.setFrameShape(QFrame.Shape.NoFrame)
        self.frame_30.setFrameShadow(QFrame.Shadow.Raised)
        self.verticalLayout_17 = QVBoxLayout(self.frame_30)
        self.verticalLayout_17.setObjectName(u"verticalLayout_17")
        self.verticalLayout_17.setContentsMargins(6, 0, 6, 0)
        self.dynamicsPlotsTreeView = QTreeView(self.frame_30)
        self.dynamicsPlotsTreeView.setObjectName(u"dynamicsPlotsTreeView")
        self.dynamicsPlotsTreeView.setFrameShape(QFrame.Shape.NoFrame)

        self.verticalLayout_17.addWidget(self.dynamicsPlotsTreeView)

        self.splitter.addWidget(self.frame_30)
        self.frame_39 = QFrame(self.splitter)
        self.frame_39.setObjectName(u"frame_39")
        self.frame_39.setFrameShape(QFrame.Shape.NoFrame)
        self.frame_39.setFrameShadow(QFrame.Shadow.Raised)
        self.verticalLayout_43 = QVBoxLayout(self.frame_39)
        self.verticalLayout_43.setObjectName(u"verticalLayout_43")
        self.verticalLayout_43.setContentsMargins(6, 0, 6, 0)
        self.dynamicsTableView = QTableView(self.frame_39)
        self.dynamicsTableView.setObjectName(u"dynamicsTableView")
        self.dynamicsTableView.setFrameShape(QFrame.Shape.NoFrame)

        self.verticalLayout_43.addWidget(self.dynamicsTableView)

        self.splitter.addWidget(self.frame_39)
        self.splitter_3.addWidget(self.splitter)

        self.verticalLayout_46.addWidget(self.splitter_3)

        icon14 = QIcon()
        icon14.addFile(u":/Icons/icons/dyn_gray.png", QSize(), QIcon.Mode.Normal, QIcon.State.Off)
        self.resultsTabWidget.addTab(self.tab_5, icon14, "")
        self.tab_14 = QWidget()
        self.tab_14.setObjectName(u"tab_14")
        self.verticalLayout_41 = QVBoxLayout(self.tab_14)
        self.verticalLayout_41.setObjectName(u"verticalLayout_41")
        self.verticalLayout_41.setContentsMargins(-1, 6, -1, -1)
        self.frame_56 = QFrame(self.tab_14)
        self.frame_56.setObjectName(u"frame_56")
        self.frame_56.setFrameShape(QFrame.Shape.NoFrame)
        self.frame_56.setFrameShadow(QFrame.Shadow.Raised)
        self.horizontalLayout_5 = QHBoxLayout(self.frame_56)
        self.horizontalLayout_5.setObjectName(u"horizontalLayout_5")
        self.horizontalLayout_5.setContentsMargins(0, 0, 0, 0)
        self.horizontalSpacer_16 = QSpacerItem(866, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.horizontalLayout_5.addItem(self.horizontalSpacer_16)

        self.saveResultsLogsButton = QPushButton(self.frame_56)
        self.saveResultsLogsButton.setObjectName(u"saveResultsLogsButton")
        self.saveResultsLogsButton.setIcon(icon7)
        self.saveResultsLogsButton.setFlat(True)

        self.horizontalLayout_5.addWidget(self.saveResultsLogsButton)


        self.verticalLayout_41.addWidget(self.frame_56)

        self.resultsLogsTreeView = QTreeView(self.tab_14)
        self.resultsLogsTreeView.setObjectName(u"resultsLogsTreeView")
        self.resultsLogsTreeView.setFrameShape(QFrame.Shape.StyledPanel)

        self.verticalLayout_41.addWidget(self.resultsLogsTreeView)

        icon15 = QIcon()
        icon15.addFile(u":/Icons/icons/data.png", QSize(), QIcon.Mode.Normal, QIcon.State.Off)
        self.resultsTabWidget.addTab(self.tab_14, icon15, "")
        self.tab_6 = QWidget()
        self.tab_6.setObjectName(u"tab_6")
        self.verticalLayout_19 = QVBoxLayout(self.tab_6)
        self.verticalLayout_19.setObjectName(u"verticalLayout_19")
        self.verticalLayout_19.setContentsMargins(-1, 6, -1, -1)
        self.resultsReportTextEdit = QTextEdit(self.tab_6)
        self.resultsReportTextEdit.setObjectName(u"resultsReportTextEdit")

        self.verticalLayout_19.addWidget(self.resultsReportTextEdit)

        icon16 = QIcon()
        icon16.addFile(u":/Icons/icons/edit.png", QSize(), QIcon.Mode.Normal, QIcon.State.Off)
        self.resultsTabWidget.addTab(self.tab_6, icon16, "")
        self.results_splitter.addWidget(self.resultsTabWidget)

        self.verticalLayout_45.addWidget(self.results_splitter)


        self.verticalLayout_13.addWidget(self.frame_33)


        self.retranslateUi(ResultsTabWidget)

        self.resultsTabWidget.setCurrentIndex(0)


        QMetaObject.connectSlotsByName(ResultsTabWidget)
    # setupUi

    def retranslateUi(self, ResultsTabWidget):
#if QT_CONFIG(tooltip)
        self.toolBox_3.setToolTip("")
#endif // QT_CONFIG(tooltip)
        self.toolBox_3.setItemText(self.toolBox_3.indexOf(self.toolBox_3Page1), QCoreApplication.translate("ResultsTabWidget", u"Results", None))
        self.toolBox_3.setItemText(self.toolBox_3.indexOf(self.toolBox_3Page2), QCoreApplication.translate("ResultsTabWidget", u"Saved results in this file", None))
#if QT_CONFIG(tooltip)
        self.search_results_lineEdit.setToolTip(QCoreApplication.translate("ResultsTabWidget", u"<html><head/><body><p><span style=\" font-weight:700;\">Subjects:</span></p><p>col, idx, val, colobj, idxobj</p><p>colobj and idxobj allow accessing the objects that may be represented at the index or the columns. With these you can access their internal properties for filtering.</p><p><span style=\" font-weight:700;\">Operators:</span></p><p>&gt;, &lt;, &gt;=, &lt;=, !=, =, like, notlike, starts, ends</p><p><span style=\" font-weight:700;\">Examples:</span></p><p><span style=\" font-style:italic;\">The columns should not be column1 or column2, the values should be &gt; 5 and the index be like ab of mn</span></p><p>-&gt; <span style=\" font-style:italic;\">col != [column1, column2] and val &gt; 5 or idx like [ab, mn]</span></p><p><br/></p><p><span style=\" font-style:italic;\">Filter the table values that are between 0.5 and 20</span></p><p>-&gt; <span style=\" font-style:italic;\">val &gt; 0.5 and val &lt; 20.0</span></p></body></html>", None))
#endif // QT_CONFIG(tooltip)
        self.search_results_lineEdit.setPlaceholderText(QCoreApplication.translate("ResultsTabWidget", u"Results smart query", None))
#if QT_CONFIG(tooltip)
        self.search_results_Button.setToolTip(QCoreApplication.translate("ResultsTabWidget", u"Smart search", None))
#endif // QT_CONFIG(tooltip)
        self.search_results_Button.setText("")
        self.units_label.setText(QCoreApplication.translate("ResultsTabWidget", u"...", None))
#if QT_CONFIG(tooltip)
        self.results_transpose_button.setToolTip(QCoreApplication.translate("ResultsTabWidget", u"Transpose the results", None))
#endif // QT_CONFIG(tooltip)
        self.results_transpose_button.setText("")
#if QT_CONFIG(tooltip)
        self.results_as_abs_button.setToolTip(QCoreApplication.translate("ResultsTabWidget", u"Results as absolute values", None))
#endif // QT_CONFIG(tooltip)
#if QT_CONFIG(statustip)
        self.results_as_abs_button.setStatusTip("")
#endif // QT_CONFIG(statustip)
        self.results_as_abs_button.setText("")
#if QT_CONFIG(tooltip)
        self.copy_results_pushButton.setToolTip(QCoreApplication.translate("ResultsTabWidget", u"Copy to data frame to clipboard", None))
#endif // QT_CONFIG(tooltip)
        self.copy_results_pushButton.setText("")
#if QT_CONFIG(tooltip)
        self.copy_numpy_button.setToolTip(QCoreApplication.translate("ResultsTabWidget", u"Copy data in numpy format to clipboard", None))
#endif // QT_CONFIG(tooltip)
        self.copy_numpy_button.setText("")
#if QT_CONFIG(tooltip)
        self.saveResultsButton.setToolTip(QCoreApplication.translate("ResultsTabWidget", u"Export data", None))
#endif // QT_CONFIG(tooltip)
        self.saveResultsButton.setText("")
#if QT_CONFIG(tooltip)
        self.plot_data_pushButton.setToolTip(QCoreApplication.translate("ResultsTabWidget", u"Plot the data in a separated window", None))
#endif // QT_CONFIG(tooltip)
        self.plot_data_pushButton.setText("")
        self.resultsTabWidget.setTabText(self.resultsTabWidget.indexOf(self.tab_7), QCoreApplication.translate("ResultsTabWidget", u"Tables", None))
#if QT_CONFIG(tooltip)
        self.protectionResultsTreeView.setToolTip(QCoreApplication.translate("ResultsTabWidget", u"Select a case or report to inspect its results", None))
#endif // QT_CONFIG(tooltip)
#if QT_CONFIG(tooltip)
        self.protectionPlotSaveButton.setToolTip(QCoreApplication.translate("ResultsTabWidget", u"Save plot as PNG or SVG", None))
#endif // QT_CONFIG(tooltip)
#if QT_CONFIG(tooltip)
        self.protectionPlotZoomInButton.setToolTip(QCoreApplication.translate("ResultsTabWidget", u"Zoom in", None))
#endif // QT_CONFIG(tooltip)
#if QT_CONFIG(tooltip)
        self.protectionPlotZoomOutButton.setToolTip(QCoreApplication.translate("ResultsTabWidget", u"Zoom out", None))
#endif // QT_CONFIG(tooltip)
#if QT_CONFIG(tooltip)
        self.protectionPlotResetButton.setToolTip(QCoreApplication.translate("ResultsTabWidget", u"Reset zoom and show the full plot", None))
#endif // QT_CONFIG(tooltip)
#if QT_CONFIG(tooltip)
        self.protectionResultsTableView.setToolTip(QCoreApplication.translate("ResultsTabWidget", u"Details of the selected protection result", None))
#endif // QT_CONFIG(tooltip)
        self.resultsTabWidget.setTabText(self.resultsTabWidget.indexOf(self.protectionResultsTab), QCoreApplication.translate("ResultsTabWidget", u"Protections", None))
#if QT_CONFIG(tooltip)
        self.search_dynamic_objects_lineEdit.setToolTip(QCoreApplication.translate("ResultsTabWidget", u"Type the search term", None))
#endif // QT_CONFIG(tooltip)
#if QT_CONFIG(tooltip)
        self.search_dynamic_objects_Button.setToolTip(QCoreApplication.translate("ResultsTabWidget", u"Smart search", None))
#endif // QT_CONFIG(tooltip)
        self.search_dynamic_objects_Button.setText("")
#if QT_CONFIG(tooltip)
        self.addDynamicPlotButton.setToolTip(QCoreApplication.translate("ResultsTabWidget", u"Add new plot", None))
#endif // QT_CONFIG(tooltip)
        self.addDynamicPlotButton.setText("")
#if QT_CONFIG(tooltip)
        self.deleteDynamicPlotButton.setToolTip(QCoreApplication.translate("ResultsTabWidget", u"Remove selected plot", None))
#endif // QT_CONFIG(tooltip)
        self.deleteDynamicPlotButton.setText("")
#if QT_CONFIG(tooltip)
        self.dynamicsTablePlotButton.setToolTip(QCoreApplication.translate("ResultsTabWidget", u"Display selected plot", None))
#endif // QT_CONFIG(tooltip)
        self.dynamicsTablePlotButton.setText("")
#if QT_CONFIG(tooltip)
        self.dynamicsDeviceTreeView.setToolTip(QCoreApplication.translate("ResultsTabWidget", u"Drag and drop the Var to the desired plot. Double click to plot directly.", None))
#endif // QT_CONFIG(tooltip)
        self.resultsTabWidget.setTabText(self.resultsTabWidget.indexOf(self.tab_5), QCoreApplication.translate("ResultsTabWidget", u"Dynamics", None))
#if QT_CONFIG(tooltip)
        self.saveResultsLogsButton.setToolTip(QCoreApplication.translate("ResultsTabWidget", u"Save the logs to a file", None))
#endif // QT_CONFIG(tooltip)
        self.saveResultsLogsButton.setText("")
        self.resultsTabWidget.setTabText(self.resultsTabWidget.indexOf(self.tab_14), QCoreApplication.translate("ResultsTabWidget", u"Logs", None))
        self.resultsTabWidget.setTabText(self.resultsTabWidget.indexOf(self.tab_6), QCoreApplication.translate("ResultsTabWidget", u"Report", None))
        pass
    # retranslateUi


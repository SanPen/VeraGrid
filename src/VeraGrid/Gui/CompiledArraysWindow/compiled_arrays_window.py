# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'compiled_arrays_window.ui'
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
from PySide6.QtWidgets import (QApplication, QComboBox, QDialog, QHBoxLayout,
    QHeaderView, QLabel, QPushButton, QSizePolicy,
    QSlider, QSpacerItem, QSplitter, QTableView,
    QTreeView, QVBoxLayout, QWidget)

class Ui_CompiledArraysWindow(object):
    def setupUi(self, CompiledArraysWindow):
        if not CompiledArraysWindow.objectName():
            CompiledArraysWindow.setObjectName(u"CompiledArraysWindow")
        CompiledArraysWindow.resize(887, 538)
        self.verticalLayout = QVBoxLayout(CompiledArraysWindow)
        self.verticalLayout.setObjectName(u"verticalLayout")
        self.verticalLayout.setContentsMargins(6, 6, 6, 6)
        self.simulationDataSplitter = QSplitter(CompiledArraysWindow)
        self.simulationDataSplitter.setObjectName(u"simulationDataSplitter")
        self.simulationDataSplitter.setOrientation(Qt.Orientation.Horizontal)
        self.leftWidget = QWidget(self.simulationDataSplitter)
        self.leftWidget.setObjectName(u"leftWidget")
        self.leftLayout = QVBoxLayout(self.leftWidget)
        self.leftLayout.setSpacing(8)
        self.leftLayout.setObjectName(u"leftLayout")
        self.leftLayout.setContentsMargins(0, 8, 0, 8)
        self.islandLayout = QHBoxLayout()
        self.islandLayout.setObjectName(u"islandLayout")
        self.exportSimulationDataButton = QPushButton(self.leftWidget)
        self.exportSimulationDataButton.setObjectName(u"exportSimulationDataButton")
        self.exportSimulationDataButton.setMaximumSize(QSize(32, 16777215))
        icon = QIcon()
        icon.addFile(u":/Icons/icons/save.png", QSize(), QIcon.Mode.Normal, QIcon.State.Off)
        self.exportSimulationDataButton.setIcon(icon)

        self.islandLayout.addWidget(self.exportSimulationDataButton)

        self.simulation_data_island_comboBox = QComboBox(self.leftWidget)
        self.simulation_data_island_comboBox.setObjectName(u"simulation_data_island_comboBox")

        self.islandLayout.addWidget(self.simulation_data_island_comboBox)

        self.compute_simulation_data_pushButton = QPushButton(self.leftWidget)
        self.compute_simulation_data_pushButton.setObjectName(u"compute_simulation_data_pushButton")
        self.compute_simulation_data_pushButton.setMaximumSize(QSize(32, 16777215))
        icon1 = QIcon()
        icon1.addFile(u":/Icons/icons/calculator.png", QSize(), QIcon.Mode.Normal, QIcon.State.Off)
        self.compute_simulation_data_pushButton.setIcon(icon1)

        self.islandLayout.addWidget(self.compute_simulation_data_pushButton)


        self.leftLayout.addLayout(self.islandLayout)

        self.simulationDataStructuresTreeView = QTreeView(self.leftWidget)
        self.simulationDataStructuresTreeView.setObjectName(u"simulationDataStructuresTreeView")

        self.leftLayout.addWidget(self.simulationDataStructuresTreeView)

        self.compiled_arrays_step_label = QLabel(self.leftWidget)
        self.compiled_arrays_step_label.setObjectName(u"compiled_arrays_step_label")

        self.leftLayout.addWidget(self.compiled_arrays_step_label)

        self.compiled_arrays_step_slider = QSlider(self.leftWidget)
        self.compiled_arrays_step_slider.setObjectName(u"compiled_arrays_step_slider")
        self.compiled_arrays_step_slider.setOrientation(Qt.Orientation.Horizontal)

        self.leftLayout.addWidget(self.compiled_arrays_step_slider)

        self.simulationDataSplitter.addWidget(self.leftWidget)
        self.rightWidget = QWidget(self.simulationDataSplitter)
        self.rightWidget.setObjectName(u"rightWidget")
        self.rightLayout = QVBoxLayout(self.rightWidget)
        self.rightLayout.setSpacing(8)
        self.rightLayout.setObjectName(u"rightLayout")
        self.rightLayout.setContentsMargins(0, 8, 0, 0)
        self.arraysToolsLayout = QHBoxLayout()
        self.arraysToolsLayout.setObjectName(u"arraysToolsLayout")
        self.horizontalSpacer = QSpacerItem(300, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.arraysToolsLayout.addItem(self.horizontalSpacer)

        self.copyArraysToNumpyButton = QPushButton(self.rightWidget)
        self.copyArraysToNumpyButton.setObjectName(u"copyArraysToNumpyButton")
        icon2 = QIcon()
        icon2.addFile(u":/Icons/icons/array.png", QSize(), QIcon.Mode.Normal, QIcon.State.Off)
        self.copyArraysToNumpyButton.setIcon(icon2)

        self.arraysToolsLayout.addWidget(self.copyArraysToNumpyButton)

        self.copyArraysButton = QPushButton(self.rightWidget)
        self.copyArraysButton.setObjectName(u"copyArraysButton")
        self.copyArraysButton.setMinimumSize(QSize(32, 0))
        icon3 = QIcon()
        icon3.addFile(u":/Icons/icons/copy.png", QSize(), QIcon.Mode.Normal, QIcon.State.Off)
        self.copyArraysButton.setIcon(icon3)

        self.arraysToolsLayout.addWidget(self.copyArraysButton)

        self.arrayModeComboBox = QComboBox(self.rightWidget)
        self.arrayModeComboBox.setObjectName(u"arrayModeComboBox")

        self.arraysToolsLayout.addWidget(self.arrayModeComboBox)

        self.plotArraysButton = QPushButton(self.rightWidget)
        self.plotArraysButton.setObjectName(u"plotArraysButton")
        self.plotArraysButton.setMinimumSize(QSize(32, 0))
        icon4 = QIcon()
        icon4.addFile(u":/Icons/icons/plot.png", QSize(), QIcon.Mode.Normal, QIcon.State.Off)
        self.plotArraysButton.setIcon(icon4)

        self.arraysToolsLayout.addWidget(self.plotArraysButton)


        self.rightLayout.addLayout(self.arraysToolsLayout)

        self.simulationDataStructureTableView = QTableView(self.rightWidget)
        self.simulationDataStructureTableView.setObjectName(u"simulationDataStructureTableView")

        self.rightLayout.addWidget(self.simulationDataStructureTableView)

        self.simulationDataSplitter.addWidget(self.rightWidget)

        self.verticalLayout.addWidget(self.simulationDataSplitter)


        self.retranslateUi(CompiledArraysWindow)

        QMetaObject.connectSlotsByName(CompiledArraysWindow)
    # setupUi

    def retranslateUi(self, CompiledArraysWindow):
        CompiledArraysWindow.setWindowTitle(QCoreApplication.translate("CompiledArraysWindow", u"Compiled arrays", None))
#if QT_CONFIG(tooltip)
        self.exportSimulationDataButton.setToolTip(QCoreApplication.translate("CompiledArraysWindow", u"Export simulation data", None))
#endif // QT_CONFIG(tooltip)
        self.exportSimulationDataButton.setText("")
#if QT_CONFIG(tooltip)
        self.compute_simulation_data_pushButton.setToolTip(QCoreApplication.translate("CompiledArraysWindow", u"Update the islands dispayed", None))
#endif // QT_CONFIG(tooltip)
        self.compute_simulation_data_pushButton.setText("")
        self.compiled_arrays_step_label.setText(QCoreApplication.translate("CompiledArraysWindow", u"Snapshot", None))
#if QT_CONFIG(tooltip)
        self.compiled_arrays_step_slider.setToolTip(QCoreApplication.translate("CompiledArraysWindow", u"Time slider", None))
#endif // QT_CONFIG(tooltip)
#if QT_CONFIG(tooltip)
        self.copyArraysToNumpyButton.setToolTip(QCoreApplication.translate("CompiledArraysWindow", u"Copy to data frame to clipboard in array format", None))
#endif // QT_CONFIG(tooltip)
        self.copyArraysToNumpyButton.setText("")
#if QT_CONFIG(tooltip)
        self.copyArraysButton.setToolTip(QCoreApplication.translate("CompiledArraysWindow", u"Copy array to clipboard", None))
#endif // QT_CONFIG(tooltip)
        self.copyArraysButton.setText("")
#if QT_CONFIG(tooltip)
        self.plotArraysButton.setToolTip(QCoreApplication.translate("CompiledArraysWindow", u"Plot values", None))
#endif // QT_CONFIG(tooltip)
        self.plotArraysButton.setText("")
    # retranslateUi


# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'relay_device_editor_gui.ui'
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
from PySide6.QtWidgets import (QApplication, QComboBox, QFrame, QHBoxLayout,
    QHeaderView, QLabel, QPushButton, QSizePolicy,
    QSpacerItem, QSplitter, QStackedWidget, QTableWidget,
    QTableWidgetItem, QVBoxLayout, QWidget)
from VeraGrid.Gui.Icons.icons_rc import *

class Ui_RelayDeviceEditorForm(object):
    def setupUi(self, RelayDeviceEditorForm):
        if not RelayDeviceEditorForm.objectName():
            RelayDeviceEditorForm.setObjectName(u"RelayDeviceEditorForm")
        RelayDeviceEditorForm.resize(1133, 602)
        self.verticalLayout = QVBoxLayout(RelayDeviceEditorForm)
        self.verticalLayout.setObjectName(u"verticalLayout")
        self.verticalLayout.setContentsMargins(1, 1, 1, 1)
        self.curve_splitter = QSplitter(RelayDeviceEditorForm)
        self.curve_splitter.setObjectName(u"curve_splitter")
        sizePolicy = QSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        sizePolicy.setHorizontalStretch(0)
        sizePolicy.setVerticalStretch(0)
        sizePolicy.setHeightForWidth(self.curve_splitter.sizePolicy().hasHeightForWidth())
        self.curve_splitter.setSizePolicy(sizePolicy)
        self.curve_splitter.setOrientation(Qt.Orientation.Horizontal)
        self.plot_frame = QFrame(self.curve_splitter)
        self.plot_frame.setObjectName(u"plot_frame")
        self.plot_frame.setFrameShape(QFrame.Shape.NoFrame)
        self.plot_layout = QVBoxLayout(self.plot_frame)
        self.plot_layout.setObjectName(u"plot_layout")
        self.curve_splitter.addWidget(self.plot_frame)
        self.table_frame = QFrame(self.curve_splitter)
        self.table_frame.setObjectName(u"table_frame")
        self.table_frame.setFrameShape(QFrame.Shape.NoFrame)
        self.table_layout = QVBoxLayout(self.table_frame)
        self.table_layout.setObjectName(u"table_layout")
        self.curve_selector = QComboBox(self.table_frame)
        self.curve_selector.setObjectName(u"curve_selector")

        self.table_layout.addWidget(self.curve_selector)

        self.curve_stack = QStackedWidget(self.table_frame)
        self.curve_stack.setObjectName(u"curve_stack")
        self.phase_table = QTableWidget()
        self.phase_table.setObjectName(u"phase_table")
        self.curve_stack.addWidget(self.phase_table)
        self.ground_table = QTableWidget()
        self.ground_table.setObjectName(u"ground_table")
        self.curve_stack.addWidget(self.ground_table)
        self.phase_delayed_table = QTableWidget()
        self.phase_delayed_table.setObjectName(u"phase_delayed_table")
        self.curve_stack.addWidget(self.phase_delayed_table)
        self.ground_delayed_table = QTableWidget()
        self.ground_delayed_table.setObjectName(u"ground_delayed_table")
        self.curve_stack.addWidget(self.ground_delayed_table)
        self.directional_inner_table = QTableWidget()
        self.directional_inner_table.setObjectName(u"directional_inner_table")
        self.curve_stack.addWidget(self.directional_inner_table)
        self.phase_reset_table = QTableWidget()
        self.phase_reset_table.setObjectName(u"phase_reset_table")
        self.curve_stack.addWidget(self.phase_reset_table)
        self.ground_reset_table = QTableWidget()
        self.ground_reset_table.setObjectName(u"ground_reset_table")
        self.curve_stack.addWidget(self.ground_reset_table)
        self.undervoltage_table = QTableWidget()
        self.undervoltage_table.setObjectName(u"undervoltage_table")
        self.curve_stack.addWidget(self.undervoltage_table)
        self.overvoltage_table = QTableWidget()
        self.overvoltage_table.setObjectName(u"overvoltage_table")
        self.curve_stack.addWidget(self.overvoltage_table)

        self.table_layout.addWidget(self.curve_stack)

        self.controls = QHBoxLayout()
        self.controls.setObjectName(u"controls")
        self.add_button = QPushButton(self.table_frame)
        self.add_button.setObjectName(u"add_button")
        icon = QIcon()
        icon.addFile(u":/Icons/icons/plus.png", QSize(), QIcon.Mode.Normal, QIcon.State.Off)
        self.add_button.setIcon(icon)

        self.controls.addWidget(self.add_button)

        self.remove_button = QPushButton(self.table_frame)
        self.remove_button.setObjectName(u"remove_button")
        icon1 = QIcon()
        icon1.addFile(u":/Icons/icons/delete3.png", QSize(), QIcon.Mode.Normal, QIcon.State.Off)
        self.remove_button.setIcon(icon1)

        self.controls.addWidget(self.remove_button)

        self.preset_selector = QComboBox(self.table_frame)
        self.preset_selector.setObjectName(u"preset_selector")

        self.controls.addWidget(self.preset_selector)

        self.preset_button = QPushButton(self.table_frame)
        self.preset_button.setObjectName(u"preset_button")
        icon2 = QIcon()
        icon2.addFile(u":/Icons/icons/redo.png", QSize(), QIcon.Mode.Normal, QIcon.State.Off)
        self.preset_button.setIcon(icon2)

        self.controls.addWidget(self.preset_button)

        self.curve_error = QLabel(self.table_frame)
        self.curve_error.setObjectName(u"curve_error")
        self.curve_error.setWordWrap(True)

        self.controls.addWidget(self.curve_error)

        self.horizontalSpacer = QSpacerItem(40, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.controls.addItem(self.horizontalSpacer)

        self.apply_button = QPushButton(self.table_frame)
        self.apply_button.setObjectName(u"apply_button")
        icon3 = QIcon()
        icon3.addFile(u":/Icons/icons/accept.png", QSize(), QIcon.Mode.Normal, QIcon.State.Off)
        self.apply_button.setIcon(icon3)

        self.controls.addWidget(self.apply_button)


        self.table_layout.addLayout(self.controls)

        self.curve_splitter.addWidget(self.table_frame)

        self.verticalLayout.addWidget(self.curve_splitter)


        self.retranslateUi(RelayDeviceEditorForm)

        QMetaObject.connectSlotsByName(RelayDeviceEditorForm)
    # setupUi

    def retranslateUi(self, RelayDeviceEditorForm):
        RelayDeviceEditorForm.setWindowTitle(QCoreApplication.translate("RelayDeviceEditorForm", u"Protection curves", None))
#if QT_CONFIG(tooltip)
        self.curve_selector.setToolTip(QCoreApplication.translate("RelayDeviceEditorForm", u"Enter increasing pickup multiples and positive operating times in seconds. Presets are editable reference curves; check them against equipment data and apply after loading. Select inverse timing to use current tables, or an IEC/IEEE mode for analytical curves. Reset tables use current multiples below 1 and full-travel times; outside the table, the nearest endpoint is held until pickup. An empty table uses the zero-current reset time or the IEC/IEEE default. Voltage curves use stepped thresholds and override the voltage pickup and delay when populated.", None))
#endif // QT_CONFIG(tooltip)
#if QT_CONFIG(tooltip)
        self.add_button.setToolTip(QCoreApplication.translate("RelayDeviceEditorForm", u"Add point", None))
#endif // QT_CONFIG(tooltip)
        self.add_button.setText("")
#if QT_CONFIG(tooltip)
        self.remove_button.setToolTip(QCoreApplication.translate("RelayDeviceEditorForm", u"Remove selected", None))
#endif // QT_CONFIG(tooltip)
        self.remove_button.setText("")
#if QT_CONFIG(tooltip)
        self.preset_button.setToolTip(QCoreApplication.translate("RelayDeviceEditorForm", u"Replace selected curve with preset", None))
#endif // QT_CONFIG(tooltip)
        self.preset_button.setText("")
        self.curve_error.setText("")
#if QT_CONFIG(tooltip)
        self.apply_button.setToolTip(QCoreApplication.translate("RelayDeviceEditorForm", u"Apply curves", None))
#endif // QT_CONFIG(tooltip)
        self.apply_button.setText("")
    # retranslateUi

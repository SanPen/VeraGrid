# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'power_import_dialog.ui'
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
from PySide6.QtWidgets import (QApplication, QCheckBox, QComboBox, QDialog,
    QDoubleSpinBox, QFrame, QGridLayout, QLabel,
    QPushButton, QSizePolicy, QSpacerItem, QSpinBox,
    QVBoxLayout, QWidget)
from VeraGrid.Gui.Icons.icons_rc import *

class Ui_PowerImportDialog(object):
    def setupUi(self, PowerImportDialog):
        if not PowerImportDialog.objectName():
            PowerImportDialog.setObjectName(u"PowerImportDialog")
        PowerImportDialog.resize(560, 440)
        PowerImportDialog.setMinimumSize(QSize(560, 440))
        PowerImportDialog.setMaximumSize(QSize(560, 440))
        self.verticalLayout = QVBoxLayout(PowerImportDialog)
        self.verticalLayout.setObjectName(u"verticalLayout")
        self.verticalLayout.setContentsMargins(4, 4, 4, 4)
        self.settings_frame = QFrame(PowerImportDialog)
        self.settings_frame.setObjectName(u"settings_frame")
        self.settings_frame.setFrameShape(QFrame.Shape.NoFrame)
        self.gridLayout = QGridLayout(self.settings_frame)
        self.gridLayout.setObjectName(u"gridLayout")
        self.description_label = QLabel(self.settings_frame)
        self.description_label.setObjectName(u"description_label")
        self.description_label.setWordWrap(True)

        self.gridLayout.addWidget(self.description_label, 0, 0, 1, 6)

        self.area_label = QLabel(self.settings_frame)
        self.area_label.setObjectName(u"area_label")
        self.area_label.setWordWrap(True)

        self.gridLayout.addWidget(self.area_label, 1, 0, 1, 3)

        self.edit_area_button = QPushButton(self.settings_frame)
        self.edit_area_button.setObjectName(u"edit_area_button")
        icon = QIcon()
        icon.addFile(u":/Icons/icons/edit.png", QSize(), QIcon.Mode.Normal, QIcon.State.Off)
        self.edit_area_button.setIcon(icon)

        self.gridLayout.addWidget(self.edit_area_button, 1, 5, 1, 1)

        self.zoom_label = QLabel(self.settings_frame)
        self.zoom_label.setObjectName(u"zoom_label")

        self.gridLayout.addWidget(self.zoom_label, 2, 0, 1, 3)

        self.zoom_spinBox = QSpinBox(self.settings_frame)
        self.zoom_spinBox.setObjectName(u"zoom_spinBox")
        self.zoom_spinBox.setMaximum(17)

        self.gridLayout.addWidget(self.zoom_spinBox, 2, 5, 1, 1)

        self.waypoint_label = QLabel(self.settings_frame)
        self.waypoint_label.setObjectName(u"waypoint_label")

        self.gridLayout.addWidget(self.waypoint_label, 3, 0, 1, 3)

        self.waypoint_skip_spinBox = QSpinBox(self.settings_frame)
        self.waypoint_skip_spinBox.setObjectName(u"waypoint_skip_spinBox")
        self.waypoint_skip_spinBox.setMaximum(100)

        self.gridLayout.addWidget(self.waypoint_skip_spinBox, 3, 5, 1, 1)

        self.aggressiveness_label = QLabel(self.settings_frame)
        self.aggressiveness_label.setObjectName(u"aggressiveness_label")

        self.gridLayout.addWidget(self.aggressiveness_label, 4, 0, 1, 3)

        self.aggressiveness_comboBox = QComboBox(self.settings_frame)
        self.aggressiveness_comboBox.addItem("")
        self.aggressiveness_comboBox.addItem("")
        self.aggressiveness_comboBox.addItem("")
        self.aggressiveness_comboBox.setObjectName(u"aggressiveness_comboBox")

        self.gridLayout.addWidget(self.aggressiveness_comboBox, 4, 5, 1, 1)

        self.snap_label = QLabel(self.settings_frame)
        self.snap_label.setObjectName(u"snap_label")

        self.gridLayout.addWidget(self.snap_label, 5, 0, 1, 3)

        self.snap_distance_spinBox = QSpinBox(self.settings_frame)
        self.snap_distance_spinBox.setObjectName(u"snap_distance_spinBox")
        self.snap_distance_spinBox.setMaximum(10000)
        self.snap_distance_spinBox.setValue(50)

        self.gridLayout.addWidget(self.snap_distance_spinBox, 5, 5, 1, 1)

        self.assemble_check = QCheckBox(self.settings_frame)
        self.assemble_check.setObjectName(u"assemble_check")
        self.assemble_check.setChecked(True)

        self.gridLayout.addWidget(self.assemble_check, 6, 0, 1, 6)

        self.minimum_voltage_label = QLabel(self.settings_frame)
        self.minimum_voltage_label.setObjectName(u"minimum_voltage_label")

        self.gridLayout.addWidget(self.minimum_voltage_label, 7, 0, 1, 3)

        self.minimum_voltage = QDoubleSpinBox(self.settings_frame)
        self.minimum_voltage.setObjectName(u"minimum_voltage")
        self.minimum_voltage.setMinimum(0.100000000000000)
        self.minimum_voltage.setMaximum(1000.000000000000000)
        self.minimum_voltage.setValue(60.000000000000000)

        self.gridLayout.addWidget(self.minimum_voltage, 7, 5, 1, 1)

        self.maximum_gap_label = QLabel(self.settings_frame)
        self.maximum_gap_label.setObjectName(u"maximum_gap_label")

        self.gridLayout.addWidget(self.maximum_gap_label, 8, 0, 1, 3)

        self.maximum_gap = QDoubleSpinBox(self.settings_frame)
        self.maximum_gap.setObjectName(u"maximum_gap")
        self.maximum_gap.setMaximum(100.000000000000000)
        self.maximum_gap.setValue(5.000000000000000)

        self.gridLayout.addWidget(self.maximum_gap, 8, 5, 1, 1)

        self.verticalSpacer = QSpacerItem(20, 40, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding)

        self.gridLayout.addItem(self.verticalSpacer, 9, 2, 1, 1)

        self.accept_button = QPushButton(self.settings_frame)
        self.accept_button.setObjectName(u"accept_button")
        icon1 = QIcon()
        icon1.addFile(u":/Icons/icons/accept.png", QSize(), QIcon.Mode.Normal, QIcon.State.Off)
        self.accept_button.setIcon(icon1)

        self.gridLayout.addWidget(self.accept_button, 10, 5, 1, 1)


        self.verticalLayout.addWidget(self.settings_frame)

#if QT_CONFIG(shortcut)
        self.zoom_label.setBuddy(self.zoom_spinBox)
        self.waypoint_label.setBuddy(self.waypoint_skip_spinBox)
        self.aggressiveness_label.setBuddy(self.aggressiveness_comboBox)
        self.snap_label.setBuddy(self.snap_distance_spinBox)
        self.minimum_voltage_label.setBuddy(self.minimum_voltage)
        self.maximum_gap_label.setBuddy(self.maximum_gap)
#endif // QT_CONFIG(shortcut)
        QWidget.setTabOrder(self.zoom_spinBox, self.waypoint_skip_spinBox)
        QWidget.setTabOrder(self.waypoint_skip_spinBox, self.aggressiveness_comboBox)
        QWidget.setTabOrder(self.aggressiveness_comboBox, self.snap_distance_spinBox)
        QWidget.setTabOrder(self.snap_distance_spinBox, self.assemble_check)
        QWidget.setTabOrder(self.assemble_check, self.minimum_voltage)
        QWidget.setTabOrder(self.minimum_voltage, self.maximum_gap)
        QWidget.setTabOrder(self.maximum_gap, self.accept_button)

        self.retranslateUi(PowerImportDialog)
        self.accept_button.clicked.connect(PowerImportDialog.accept)

        self.aggressiveness_comboBox.setCurrentIndex(1)
        self.accept_button.setDefault(True)


        QMetaObject.connectSlotsByName(PowerImportDialog)
    # setupUi

    def retranslateUi(self, PowerImportDialog):
        PowerImportDialog.setWindowTitle(QCoreApplication.translate("PowerImportDialog", u"Import OSM power infrastructure", None))
        self.description_label.setText(QCoreApplication.translate("PowerImportDialog", u"Import OSM power infrastructure into the current circuit.", None))
        self.area_label.setText(QCoreApplication.translate("PowerImportDialog", u"Selected map area", None))
#if QT_CONFIG(tooltip)
        self.edit_area_button.setToolTip(QCoreApplication.translate("PowerImportDialog", u"Select the import area on the map.", None))
#endif // QT_CONFIG(tooltip)
        self.edit_area_button.setText(QCoreApplication.translate("PowerImportDialog", u"Select area", None))
        self.zoom_label.setText(QCoreApplication.translate("PowerImportDialog", u"Vector tile zoom:", None))
#if QT_CONFIG(tooltip)
        self.zoom_spinBox.setToolTip(QCoreApplication.translate("PowerImportDialog", u"Higher zoom levels include more detail and may require more tiles.", None))
#endif // QT_CONFIG(tooltip)
        self.waypoint_label.setText(QCoreApplication.translate("PowerImportDialog", u"Skip intermediate waypoints:", None))
        self.waypoint_skip_spinBox.setSuffix(QCoreApplication.translate("PowerImportDialog", u" %", None))
        self.aggressiveness_label.setText(QCoreApplication.translate("PowerImportDialog", u"Connection aggressiveness:", None))
        self.aggressiveness_comboBox.setItemText(0, QCoreApplication.translate("PowerImportDialog", u"Matching OSM lines only", None))
        self.aggressiveness_comboBox.setItemText(1, QCoreApplication.translate("PowerImportDialog", u"Conservative", None))
        self.aggressiveness_comboBox.setItemText(2, QCoreApplication.translate("PowerImportDialog", u"Nearest compatible endpoints", None))

#if QT_CONFIG(tooltip)
        self.aggressiveness_comboBox.setToolTip(QCoreApplication.translate("PowerImportDialog", u"Matching OSM lines: connect fragments sharing an ID. Conservative: also connect to a unique compatible substation. Nearest: connect to the nearest compatible station or line endpoint. Exact mapped connections are always kept.", None))
#endif // QT_CONFIG(tooltip)
        self.snap_label.setText(QCoreApplication.translate("PowerImportDialog", u"Maximum endpoint connection distance:", None))
#if QT_CONFIG(tooltip)
        self.snap_distance_spinBox.setToolTip(QCoreApplication.translate("PowerImportDialog", u"Maximum distance for the selected connection policy. Set to zero to disable proximity matching.", None))
#endif // QT_CONFIG(tooltip)
        self.snap_distance_spinBox.setSuffix(QCoreApplication.translate("PowerImportDialog", u" m", None))
#if QT_CONFIG(tooltip)
        self.assemble_check.setToolTip(QCoreApplication.translate("PowerImportDialog", u"Keep the largest transmission component, infer nearby connections and estimate electrical parameters. Mapped plants need review; demand is not included.", None))
#endif // QT_CONFIG(tooltip)
        self.assemble_check.setText(QCoreApplication.translate("PowerImportDialog", u"Assemble a connected transmission grid", None))
        self.minimum_voltage_label.setText(QCoreApplication.translate("PowerImportDialog", u"Minimum line voltage:", None))
        self.minimum_voltage.setSuffix(QCoreApplication.translate("PowerImportDialog", u" kV", None))
        self.maximum_gap_label.setText(QCoreApplication.translate("PowerImportDialog", u"Maximum inferred connection:", None))
        self.maximum_gap.setSuffix(QCoreApplication.translate("PowerImportDialog", u" km", None))
        self.accept_button.setText(QCoreApplication.translate("PowerImportDialog", u"Accept", None))
    # retranslateUi

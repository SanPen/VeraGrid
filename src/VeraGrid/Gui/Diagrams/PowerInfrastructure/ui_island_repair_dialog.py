# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'island_repair_dialog.ui'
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

class Ui_IslandRepairDialog(object):
    def setupUi(self, IslandRepairDialog):
        if not IslandRepairDialog.objectName():
            IslandRepairDialog.setObjectName(u"IslandRepairDialog")
        IslandRepairDialog.resize(480, 380)
        IslandRepairDialog.setMinimumSize(QSize(480, 380))
        IslandRepairDialog.setMaximumSize(QSize(480, 380))
        self.verticalLayout = QVBoxLayout(IslandRepairDialog)
        self.verticalLayout.setObjectName(u"verticalLayout")
        self.verticalLayout.setContentsMargins(4, 4, 4, 4)
        self.settings_frame = QFrame(IslandRepairDialog)
        self.settings_frame.setObjectName(u"settings_frame")
        self.settings_frame.setFrameShape(QFrame.Shape.NoFrame)
        self.gridLayout = QGridLayout(self.settings_frame)
        self.gridLayout.setObjectName(u"gridLayout")
        self.description_label = QLabel(self.settings_frame)
        self.description_label.setObjectName(u"description_label")
        self.description_label.setWordWrap(True)

        self.gridLayout.addWidget(self.description_label, 0, 0, 1, 2)

        self.distance_label = QLabel(self.settings_frame)
        self.distance_label.setObjectName(u"distance_label")

        self.gridLayout.addWidget(self.distance_label, 1, 0, 1, 1)

        self.distance_spinBox = QDoubleSpinBox(self.settings_frame)
        self.distance_spinBox.setObjectName(u"distance_spinBox")
        self.distance_spinBox.setDecimals(3)
        self.distance_spinBox.setMinimum(0.001000000000000)
        self.distance_spinBox.setMaximum(20015.000000000000000)
        self.distance_spinBox.setValue(25.000000000000000)

        self.gridLayout.addWidget(self.distance_spinBox, 1, 1, 1, 1)

        self.template_label = QLabel(self.settings_frame)
        self.template_label.setObjectName(u"template_label")

        self.gridLayout.addWidget(self.template_label, 2, 0, 1, 1)

        self.template_comboBox = QComboBox(self.settings_frame)
        self.template_comboBox.setObjectName(u"template_comboBox")

        self.gridLayout.addWidget(self.template_comboBox, 2, 1, 1, 1)

        self.remove_small_islands_checkBox = QCheckBox(self.settings_frame)
        self.remove_small_islands_checkBox.setObjectName(u"remove_small_islands_checkBox")
        self.remove_small_islands_checkBox.setChecked(True)

        self.gridLayout.addWidget(self.remove_small_islands_checkBox, 3, 0, 1, 2)

        self.min_island_buses_label = QLabel(self.settings_frame)
        self.min_island_buses_label.setObjectName(u"min_island_buses_label")

        self.gridLayout.addWidget(self.min_island_buses_label, 4, 0, 1, 1)

        self.min_island_buses_spinBox = QSpinBox(self.settings_frame)
        self.min_island_buses_spinBox.setObjectName(u"min_island_buses_spinBox")
        self.min_island_buses_spinBox.setMinimum(2)
        self.min_island_buses_spinBox.setMaximum(1000)
        self.min_island_buses_spinBox.setValue(10)

        self.gridLayout.addWidget(self.min_island_buses_spinBox, 4, 1, 1, 1)

        self.keep_compact_islands_checkBox = QCheckBox(self.settings_frame)
        self.keep_compact_islands_checkBox.setObjectName(u"keep_compact_islands_checkBox")
        self.keep_compact_islands_checkBox.setChecked(True)

        self.gridLayout.addWidget(self.keep_compact_islands_checkBox, 5, 0, 1, 2)

        self.include_inactive_checkBox = QCheckBox(self.settings_frame)
        self.include_inactive_checkBox.setObjectName(u"include_inactive_checkBox")
        self.include_inactive_checkBox.setChecked(True)

        self.gridLayout.addWidget(self.include_inactive_checkBox, 6, 0, 1, 2)

        self.include_links_checkBox = QCheckBox(self.settings_frame)
        self.include_links_checkBox.setObjectName(u"include_links_checkBox")
        self.include_links_checkBox.setChecked(True)

        self.gridLayout.addWidget(self.include_links_checkBox, 7, 0, 1, 2)

        self.note_label = QLabel(self.settings_frame)
        self.note_label.setObjectName(u"note_label")
        self.note_label.setWordWrap(True)

        self.gridLayout.addWidget(self.note_label, 8, 0, 1, 2)

        self.verticalSpacer = QSpacerItem(20, 20, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding)

        self.gridLayout.addItem(self.verticalSpacer, 9, 0, 1, 1)

        self.accept_button = QPushButton(self.settings_frame)
        self.accept_button.setObjectName(u"accept_button")
        icon = QIcon()
        icon.addFile(u":/Icons/icons/accept.png", QSize(), QIcon.Mode.Normal, QIcon.State.Off)
        self.accept_button.setIcon(icon)

        self.gridLayout.addWidget(self.accept_button, 10, 1, 1, 1)


        self.verticalLayout.addWidget(self.settings_frame)

#if QT_CONFIG(shortcut)
        self.distance_label.setBuddy(self.distance_spinBox)
        self.template_label.setBuddy(self.template_comboBox)
        self.min_island_buses_label.setBuddy(self.min_island_buses_spinBox)
#endif // QT_CONFIG(shortcut)
        QWidget.setTabOrder(self.distance_spinBox, self.template_comboBox)
        QWidget.setTabOrder(self.template_comboBox, self.remove_small_islands_checkBox)
        QWidget.setTabOrder(self.remove_small_islands_checkBox, self.min_island_buses_spinBox)
        QWidget.setTabOrder(self.min_island_buses_spinBox, self.include_inactive_checkBox)
        QWidget.setTabOrder(self.include_inactive_checkBox, self.include_links_checkBox)
        QWidget.setTabOrder(self.include_links_checkBox, self.accept_button)

        self.retranslateUi(IslandRepairDialog)
        self.accept_button.clicked.connect(IslandRepairDialog.accept)

        self.accept_button.setDefault(True)


        QMetaObject.connectSlotsByName(IslandRepairDialog)
    # setupUi

    def retranslateUi(self, IslandRepairDialog):
        IslandRepairDialog.setWindowTitle(QCoreApplication.translate("IslandRepairDialog", u"Connect geographic islands", None))
        self.description_label.setText(QCoreApplication.translate("IslandRepairDialog", u"Repair snapshot data, merge nearby fragments, and optionally remove unmerged small garbage islands while keeping compact independent systems.", None))
        self.distance_label.setText(QCoreApplication.translate("IslandRepairDialog", u"Maximum connection distance:", None))
        self.distance_spinBox.setSuffix(QCoreApplication.translate("IslandRepairDialog", u" km", None))
        self.template_label.setText(QCoreApplication.translate("IslandRepairDialog", u"Line / cable template:", None))
#if QT_CONFIG(tooltip)
        self.template_comboBox.setToolTip(QCoreApplication.translate("IslandRepairDialog", u"Only candidates compatible with the selected catalogue template can use it.", None))
#endif // QT_CONFIG(tooltip)
#if QT_CONFIG(tooltip)
        self.remove_small_islands_checkBox.setToolTip(QCoreApplication.translate("IslandRepairDialog", u"After merging nearby fragments, delete remaining tiny disconnected fragments while keeping compact independent power systems and the largest grid.", None))
#endif // QT_CONFIG(tooltip)
        self.remove_small_islands_checkBox.setText(QCoreApplication.translate("IslandRepairDialog", u"Remove remaining small islands (OSM garbage)", None))
        self.min_island_buses_label.setText(QCoreApplication.translate("IslandRepairDialog", u"Minimum buses to keep an island:", None))
#if QT_CONFIG(tooltip)
        self.min_island_buses_spinBox.setToolTip(QCoreApplication.translate("IslandRepairDialog", u"Disconnected components with fewer buses than this threshold are removed when pruning is enabled.", None))
#endif // QT_CONFIG(tooltip)
#if QT_CONFIG(tooltip)
        self.keep_compact_islands_checkBox.setToolTip(QCoreApplication.translate("IslandRepairDialog", u"Prevent separate power systems with at least the minimum bus count from being merged with each other.", None))
#endif // QT_CONFIG(tooltip)
        self.keep_compact_islands_checkBox.setText(QCoreApplication.translate("IslandRepairDialog", u"Keep compact power systems independent", None))
#if QT_CONFIG(tooltip)
        self.include_inactive_checkBox.setToolTip(QCoreApplication.translate("IslandRepairDialog", u"Useful for OSM imports, whose equipment is initially inactive.", None))
#endif // QT_CONFIG(tooltip)
        self.include_inactive_checkBox.setText(QCoreApplication.translate("IslandRepairDialog", u"Include inactive lines and substations", None))
#if QT_CONFIG(tooltip)
        self.include_links_checkBox.setToolTip(QCoreApplication.translate("IslandRepairDialog", u"Clear this to keep separate AC synchronous islands distinct across HVDC and VSC links.", None))
#endif // QT_CONFIG(tooltip)
        self.include_links_checkBox.setText(QCoreApplication.translate("IslandRepairDialog", u"Treat controllable links as connected", None))
        self.note_label.setText(QCoreApplication.translate("IslandRepairDialog", u"New lines and transformers remain inactive until reviewed.", None))
        self.accept_button.setText(QCoreApplication.translate("IslandRepairDialog", u"Accept", None))
    # retranslateUi

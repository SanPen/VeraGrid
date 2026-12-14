# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'harmonics_settings_ui.ui'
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
from PySide6.QtWidgets import (QAbstractItemView, QApplication, QCheckBox, QDoubleSpinBox,
    QFrame, QGridLayout, QHBoxLayout, QLabel,
    QListWidget, QListWidgetItem, QPushButton, QSizePolicy,
    QSpacerItem, QVBoxLayout, QWidget)
from VeraGrid.Gui.Icons.icons_rc import *

class Ui_HarmonicsSettingsWidget(object):
    def setupUi(self, HarmonicsSettingsWidget):
        if not HarmonicsSettingsWidget.objectName():
            HarmonicsSettingsWidget.setObjectName(u"HarmonicsSettingsWidget")
        HarmonicsSettingsWidget.resize(337, 388)
        self.gridLayout_HarmonicsSettingsWidget = QGridLayout(HarmonicsSettingsWidget)
        self.gridLayout_HarmonicsSettingsWidget.setObjectName(u"gridLayout_HarmonicsSettingsWidget")
        self.gridLayout_HarmonicsSettingsWidget.setContentsMargins(9, 9, 9, 9)
        self.label_76 = QLabel(HarmonicsSettingsWidget)
        self.label_76.setObjectName(u"label_76")
        self.label_76.setMinimumSize(QSize(24, 24))
        self.label_76.setMaximumSize(QSize(24, 24))
        self.label_76.setPixmap(QPixmap(u":/Icons/icons/harmonics_3ph.png"))
        self.label_76.setScaledContents(False)

        self.gridLayout_HarmonicsSettingsWidget.addWidget(self.label_76, 0, 0, 1, 1)

        self.label_83 = QLabel(HarmonicsSettingsWidget)
        self.label_83.setObjectName(u"label_83")
        palette = QPalette()
        brush = QBrush(QColor(85, 87, 83, 255))
        brush.setStyle(Qt.BrushStyle.SolidPattern)
        palette.setBrush(QPalette.ColorGroup.Active, QPalette.ColorRole.WindowText, brush)
        palette.setBrush(QPalette.ColorGroup.Inactive, QPalette.ColorRole.WindowText, brush)
        brush1 = QBrush(QColor(190, 190, 190, 255))
        brush1.setStyle(Qt.BrushStyle.SolidPattern)
        palette.setBrush(QPalette.ColorGroup.Disabled, QPalette.ColorRole.WindowText, brush1)
        self.label_83.setPalette(palette)
        font = QFont()
        font.setPointSize(16)
        self.label_83.setFont(font)
        self.label_83.setAlignment(Qt.AlignmentFlag.AlignBottom|Qt.AlignmentFlag.AlignLeading|Qt.AlignmentFlag.AlignLeft)

        self.gridLayout_HarmonicsSettingsWidget.addWidget(self.label_83, 0, 1, 1, 2)

        self.line_23 = QFrame(HarmonicsSettingsWidget)
        self.line_23.setObjectName(u"line_23")
        palette1 = QPalette()
        brush2 = QBrush(QColor(186, 189, 182, 255))
        brush2.setStyle(Qt.BrushStyle.SolidPattern)
        palette1.setBrush(QPalette.ColorGroup.Active, QPalette.ColorRole.WindowText, brush2)
        palette1.setBrush(QPalette.ColorGroup.Inactive, QPalette.ColorRole.WindowText, brush2)
        palette1.setBrush(QPalette.ColorGroup.Disabled, QPalette.ColorRole.WindowText, brush1)
        self.line_23.setPalette(palette1)
        self.line_23.setFrameShadow(QFrame.Shadow.Plain)
        self.line_23.setLineWidth(4)
        self.line_23.setFrameShape(QFrame.Shape.HLine)

        self.gridLayout_HarmonicsSettingsWidget.addWidget(self.line_23, 1, 0, 1, 4)

        self.harmonics_use_spectra_checkBox = QCheckBox(HarmonicsSettingsWidget)
        self.harmonics_use_spectra_checkBox.setObjectName(u"harmonics_use_spectra_checkBox")
        self.harmonics_use_spectra_checkBox.setChecked(True)

        self.gridLayout_HarmonicsSettingsWidget.addWidget(self.harmonics_use_spectra_checkBox, 2, 0, 1, 4)

        self.harmonics_selection_widget = QWidget(HarmonicsSettingsWidget)
        self.harmonics_selection_widget.setObjectName(u"harmonics_selection_widget")
        self.harmonics_selection_widget.setEnabled(False)
        self.harmonics_selection_layout = QVBoxLayout(self.harmonics_selection_widget)
        self.harmonics_selection_layout.setObjectName(u"harmonics_selection_layout")
        self.harmonics_selection_layout.setContentsMargins(0, 0, 0, 0)
        self.harmonics_orders_label = QLabel(self.harmonics_selection_widget)
        self.harmonics_orders_label.setObjectName(u"harmonics_orders_label")

        self.harmonics_selection_layout.addWidget(self.harmonics_orders_label)

        self.harmonics_orders_listWidget = QListWidget(self.harmonics_selection_widget)
        self.harmonics_orders_listWidget.setObjectName(u"harmonics_orders_listWidget")
        self.harmonics_orders_listWidget.setMinimumSize(QSize(0, 120))
        self.harmonics_orders_listWidget.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)

        self.harmonics_selection_layout.addWidget(self.harmonics_orders_listWidget)

        self.harmonics_order_buttons_layout = QHBoxLayout()
        self.harmonics_order_buttons_layout.setObjectName(u"harmonics_order_buttons_layout")
        self.horizontalSpacer_19 = QSpacerItem(40, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.harmonics_order_buttons_layout.addItem(self.horizontalSpacer_19)

        self.harmonics_order_doubleSpinBox = QDoubleSpinBox(self.harmonics_selection_widget)
        self.harmonics_order_doubleSpinBox.setObjectName(u"harmonics_order_doubleSpinBox")
        self.harmonics_order_doubleSpinBox.setDecimals(6)
        self.harmonics_order_doubleSpinBox.setMinimum(1.000001000000000)
        self.harmonics_order_doubleSpinBox.setMaximum(100000.000000000000000)
        self.harmonics_order_doubleSpinBox.setValue(3.000000000000000)

        self.harmonics_order_buttons_layout.addWidget(self.harmonics_order_doubleSpinBox)

        self.harmonics_add_order_pushButton = QPushButton(self.harmonics_selection_widget)
        self.harmonics_add_order_pushButton.setObjectName(u"harmonics_add_order_pushButton")
        icon = QIcon()
        icon.addFile(u":/Icons/icons/plus.png", QSize(), QIcon.Mode.Normal, QIcon.State.Off)
        self.harmonics_add_order_pushButton.setIcon(icon)

        self.harmonics_order_buttons_layout.addWidget(self.harmonics_add_order_pushButton)

        self.harmonics_remove_order_pushButton = QPushButton(self.harmonics_selection_widget)
        self.harmonics_remove_order_pushButton.setObjectName(u"harmonics_remove_order_pushButton")
        icon1 = QIcon()
        icon1.addFile(u":/Icons/icons/minus.png", QSize(), QIcon.Mode.Normal, QIcon.State.Off)
        self.harmonics_remove_order_pushButton.setIcon(icon1)

        self.harmonics_order_buttons_layout.addWidget(self.harmonics_remove_order_pushButton)


        self.harmonics_selection_layout.addLayout(self.harmonics_order_buttons_layout)


        self.gridLayout_HarmonicsSettingsWidget.addWidget(self.harmonics_selection_widget, 3, 0, 1, 4)

        self.vspacer_HarmonicsSettingsWidget = QSpacerItem(20, 40, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding)

        self.gridLayout_HarmonicsSettingsWidget.addItem(self.vspacer_HarmonicsSettingsWidget, 4, 0, 1, 1)

        self.hspacer_HarmonicsSettingsWidget = QSpacerItem(40, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.gridLayout_HarmonicsSettingsWidget.addItem(self.hspacer_HarmonicsSettingsWidget, 0, 4, 1, 1)


        self.retranslateUi(HarmonicsSettingsWidget)

        QMetaObject.connectSlotsByName(HarmonicsSettingsWidget)
    # setupUi

    def retranslateUi(self, HarmonicsSettingsWidget):
        self.label_76.setText("")
        self.label_83.setText(QCoreApplication.translate("HarmonicsSettingsWidget", u"Harmonics", None))
#if QT_CONFIG(tooltip)
        self.harmonics_use_spectra_checkBox.setToolTip(QCoreApplication.translate("HarmonicsSettingsWidget", u"If selected the harmonic orders will be taken from the harmonic spectra objects assigned to the devices", None))
#endif // QT_CONFIG(tooltip)
        self.harmonics_use_spectra_checkBox.setText(QCoreApplication.translate("HarmonicsSettingsWidget", u"Use orders from device spectra", None))
        self.harmonics_orders_label.setText(QCoreApplication.translate("HarmonicsSettingsWidget", u"Harmonic orders to simulate", None))
#if QT_CONFIG(tooltip)
        self.harmonics_add_order_pushButton.setToolTip(QCoreApplication.translate("HarmonicsSettingsWidget", u"Add", None))
#endif // QT_CONFIG(tooltip)
        self.harmonics_add_order_pushButton.setText("")
#if QT_CONFIG(tooltip)
        self.harmonics_remove_order_pushButton.setToolTip(QCoreApplication.translate("HarmonicsSettingsWidget", u"Remove selected", None))
#endif // QT_CONFIG(tooltip)
        self.harmonics_remove_order_pushButton.setText("")
        pass
    # retranslateUi

